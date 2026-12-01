"""HTTP acotado a orígenes permitidos y sockets fijados a IP públicas.

El adaptador usa el punto de extensión ConnectionCls de urllib3 2.8.0.
Cada socket resuelve una sola vez y conecta al sockaddr validado, manteniendo
el hostname original para Host, SNI y verificación de certificado TLS.
"""

import ipaddress
from dataclasses import dataclass
import re
import socket
import time
from urllib.parse import quote, urljoin, urlsplit

import requests
from requests.adapters import HTTPAdapter
from urllib3.connection import HTTPConnection, HTTPSConnection
from urllib3.connectionpool import HTTPConnectionPool, HTTPSConnectionPool
from urllib3.exceptions import NewConnectionError

from src.domain_validation import validate_source_url
from .errors import FetchucciniRuntimeError
from .robots_policy import RobotsPolicy, USER_AGENT


DEFAULT_ALLOWED_ORIGINS = (
    "http://books.toscrape.com", "https://books.toscrape.com",
)
REDIRECT_STATUSES = {301, 302, 303, 307, 308}


def _public_ip(value):
    try:
        address = ipaddress.ip_address(value)
    except ValueError:
        return False
    if isinstance(address, ipaddress.IPv6Address):
        # IPv6 site-local está obsoleto, pero is_global puede devolver True.
        if address.is_site_local:
            return False
        if address.ipv4_mapped is not None:
            return _public_ip(str(address.ipv4_mapped))
        if address.sixtofour is not None and not _public_ip(str(address.sixtofour)):
            return False
        # Teredo incluye direcciones encapsuladas que complican la política.
        if address.teredo is not None:
            return False
    return address.is_global and not (
        address.is_multicast or address.is_unspecified or address.is_reserved
        or address.is_loopback or address.is_private or address.is_link_local
    )


def normalize_origin(url):
    """Origen sintáctico para identidades locales y web; no realiza DNS."""
    try:
        validate_source_url(url)
        parsed = urlsplit(url)
        hostname = parsed.hostname.rstrip(".").encode("idna").decode("ascii").lower()
        try:
            hostname = ipaddress.ip_address(hostname).compressed
        except ValueError:
            pass
        if "%" in hostname or "\\" in hostname:
            raise ValueError("hostname no admitido")
        port = parsed.port if parsed.port is not None else (443 if parsed.scheme == "https" else 80)
        if port not in {80, 443}:
            raise ValueError("solo se admiten los puertos 80 y 443")
        return parsed.scheme, hostname, port
    except (ValueError, TypeError, UnicodeError) as error:
        raise FetchucciniRuntimeError(f"URL HTTP no admitida: {error}", "R01") from error


def origin_url(origin):
    scheme, hostname, port = origin
    host = f"[{hostname}]" if ":" in hostname else hostname
    authority = host if port == (443 if scheme == "https" else 80) else f"{host}:{port}"
    return f"{scheme}://{authority}"


def canonicalize_url(url):
    """Identidad de petición que conserva escapes, ruta y orden de la consulta."""
    origin = normalize_origin(url)
    parts = urlsplit(url)
    def component(value, *, query=False):
        if re.search(r"%(?![0-9a-fA-F]{2})", value):
            raise FetchucciniRuntimeError("La URL contiene un escape porcentual no válido.", "R01")
        value = re.sub(r"%[0-9a-fA-F]{2}", lambda match: match[0].upper(), value)
        return quote(value, safe="/%:@!$&'()*+,;=-._~" + ("?" if query else ""))
    return origin_url(origin) + component(parts.path or "/") + (
        "?" + component(parts.query, query=True) if parts.query else ""
    )


def _origin(url):
    """Origen utilizable en red; autorizarlo nunca elude DNS/IP efectiva."""
    origin = normalize_origin(url)
    hostname = origin[1]
    try:
        address = ipaddress.ip_address(hostname)
    except ValueError:
        if "." not in hostname or hostname.endswith((".localhost", ".local", ".internal", ".lan", ".home", ".localdomain")):
            raise FetchucciniRuntimeError("El hostname local no está permitido para HTTP.", "R01")
    else:
        if not _public_ip(str(address)):
            raise FetchucciniRuntimeError("El destino no es una IP pública.", "R01")
    return origin


def validate_allowed_origin(value):
    if isinstance(value, tuple):
        value = origin_url(value)
    origin = _origin(value)
    parsed = urlsplit(value)
    if parsed.path not in {"", "/"} or "?" in value or "#" in value:
        raise FetchucciniRuntimeError("Un origen autorizado no admite rutas, consultas ni fragmentos.", "R01")
    return origin


def _redirect_url(base_url, location):
    # urljoin puede descartar controles o fallar con autoridades mal formadas;
    # el encabezado se comprueba antes de interpretarlo.
    if not isinstance(location, str) or not location or "\\" in location or any(
        character.isspace() or ord(character) < 32 or ord(character) == 127 for character in location
    ):
        raise FetchucciniRuntimeError("Location contiene un destino de redirección no válido.", "R01")
    try:
        return canonicalize_url(urljoin(base_url, location))
    except ValueError as error:
        raise FetchucciniRuntimeError("Location contiene una URL de redirección no válida.", "R01") from error


@dataclass(frozen=True)
class PageDocument:
    requested_url: str
    final_url: str
    html: str
    byte_count: int
    request_count: int
    status_code: int = 200


def _connect_public(connection):
    """Conectar directamente a una IP validada, sin una segunda resolución."""
    try:
        addresses = socket.getaddrinfo(
            connection._dns_host, connection.port, socket.AF_UNSPEC, socket.SOCK_STREAM,
        )
    except OSError as error:
        raise NewConnectionError(connection, f"No se pudo resolver el hostname: {error}") from error
    if not addresses or any(not _public_ip(item[4][0]) for item in addresses):
        raise FetchucciniRuntimeError(
            "DNS resolvió un destino no público; conexión bloqueada antes de abrir el socket.", "R01",
        )
    last_error = None
    for family, socktype, protocol, _, sockaddr in addresses:
        sock = None
        try:
            sock = socket.socket(family, socktype, protocol)
            timeout = connection.timeout
            if timeout is not None and not isinstance(timeout, (int, float)):
                timeout = socket.getdefaulttimeout()
            sock.settimeout(timeout)
            for option in connection.socket_options or ():
                sock.setsockopt(*option)
            if connection.source_address:
                sock.bind(connection.source_address)
            # sockaddr contiene una IP numérica proveniente de la única resolución.
            sock.connect(sockaddr)
            peer = sock.getpeername()[0]
            if not _public_ip(peer) or ipaddress.ip_address(peer) != ipaddress.ip_address(sockaddr[0]):
                raise FetchucciniRuntimeError("La IP efectiva no coincide con la IP pública aprobada.", "R01")
            return sock
        except FetchucciniRuntimeError:
            if sock is not None:
                sock.close()
            raise
        except OSError as error:
            last_error = error
            if sock is not None:
                sock.close()
    raise NewConnectionError(connection, f"No se pudo conectar: {last_error}") from last_error


class PublicHTTPConnection(HTTPConnection):
    def _new_conn(self):
        return _connect_public(self)


class PublicHTTPSConnection(HTTPSConnection):
    def _new_conn(self):
        return _connect_public(self)


class PublicHTTPConnectionPool(HTTPConnectionPool):
    ConnectionCls = PublicHTTPConnection


class PublicHTTPSConnectionPool(HTTPSConnectionPool):
    ConnectionCls = PublicHTTPSConnection


class PublicAddressAdapter(HTTPAdapter):
    def init_poolmanager(self, connections, maxsize, block=False, **pool_kwargs):
        super().init_poolmanager(connections, maxsize, block=block, **pool_kwargs)
        # Copia por instancia: no modificar los pools globales de otras aplicaciones.
        self.poolmanager.pool_classes_by_scheme = {
            "http": PublicHTTPConnectionPool, "https": PublicHTTPSConnectionPool,
        }

    def proxy_manager_for(self, proxy, **proxy_kwargs):
        raise FetchucciniRuntimeError("No se permiten proxies en el cliente HTTP de Fetchuccini.", "R01")


class RequestsHttpClient:
    """Cliente reemplazable; fetch(url) devuelve HTML y nunca exporta archivos.

    total_timeout es un plazo cooperativo comprobado entre operaciones; no
    interrumpe getaddrinfo del sistema ni reemplaza los timeouts de socket.
    """

    def __init__(
        self, *, allowed_origins=DEFAULT_ALLOWED_ORIGINS, timeout=(5, 10),
        max_bytes=5 * 1024 * 1024, max_redirects=3, total_timeout=30,
    ):
        if (
            type(max_bytes) is not int or not 0 <= max_bytes <= 5 * 1024 * 1024
            or type(max_redirects) is not int or not 0 <= max_redirects <= 3
            or type(total_timeout) not in {int, float} or not 0 < total_timeout <= 30
        ):
            raise FetchucciniRuntimeError("Configuración HTTP fuera de los límites por descarga.", "R01")
        self.allowed_origins = frozenset(validate_allowed_origin(url) for url in allowed_origins)
        self.timeout = timeout
        self.max_bytes = max_bytes
        self.max_redirects = max_redirects
        self.total_timeout = total_timeout

    def with_allowed_origins(self, additional_origins):
        return RequestsHttpClient(
            allowed_origins=(*self.allowed_origins, *(validate_allowed_origin(value) for value in additional_origins)),
            timeout=self.timeout, max_bytes=self.max_bytes, max_redirects=self.max_redirects,
            total_timeout=self.total_timeout,
        )

    def _validate_destination(self, url):
        if _origin(url) not in self.allowed_origins:
            raise FetchucciniRuntimeError(
                "El origen no está autorizado. Por defecto solo se permite Books to Scrape; "
                "otro origen requiere --allow-origin en la CLI o allowed_origins explícito en la API.", "R01",
            )

    def fetch(self, url):
        return self.fetch_document(url).html

    def fetch_document(self, url, *, required_origin=None, forbid_downgrade=False,
                       budget=None, before_request=None, kind="html", allow_statuses=()):
        """Transporte compartido; robots y pausas se activan mediante WebPageProvider."""
        started = time.monotonic()
        request_count = 0
        required = (normalize_origin(required_origin) if isinstance(required_origin, str) else required_origin)
        with requests.Session() as session:
            # Ignora proxies de entorno y .netrc; nunca importa sesiones privadas.
            session.trust_env = False
            if isinstance(session, requests.sessions.Session):
                prepare = session.prepare_request
                def prepare_preserving_url(request):
                    prepared = prepare(request)
                    # Requests decodifica %2E/%41 al preparar. Restituir la URL
                    # evita cambiar recursos y mantiene identidad/request-target.
                    prepared.url = canonicalize_url(request.url)
                    return prepared
                session.prepare_request = prepare_preserving_url
                # Incluso allow_redirects=False prepara Response._next usando
                # resolve_redirects, que accede a response.content sin límite.
                # Toda redirección se procesa exclusivamente en nuestro bucle.
                session.resolve_redirects = lambda *args, **kwargs: iter(())
            adapter = PublicAddressAdapter(max_retries=0)
            session.mount("http://", adapter)
            session.mount("https://", adapter)
            session.headers.update({
                "User-Agent": USER_AGENT,
                "Accept": "text/plain" if kind == "robots" else "text/html,application/xhtml+xml",
                "Accept-Encoding": "identity",
                "Connection": "close",
            })
            requested = canonicalize_url(url)
            current = requested
            seen_https = normalize_origin(current)[0] == "https"
            for redirect_count in range(self.max_redirects + 1):
                if time.monotonic() - started > self.total_timeout:
                    raise FetchucciniRuntimeError("Se superó el plazo total de descarga.", "R01")
                self._validate_destination(current)
                current_origin = normalize_origin(current)
                if required is not None and current_origin != required:
                    raise FetchucciniRuntimeError("La redirección o página sale del origen de navegación.", "R01", url=current)
                if forbid_downgrade and seen_https and current_origin[0] != "https":
                    raise FetchucciniRuntimeError("La navegación no permite degradar HTTPS a HTTP.", "R01", url=current)
                seen_https = seen_https or current_origin[0] == "https"
                if before_request is not None or budget is not None:
                    policy_started = time.monotonic()
                    delay = before_request(current) if before_request is not None else 1
                    if budget is not None:
                        budget.before_request(current_origin, delay=1 if delay is None else delay)
                    # Pausas deliberadas y robots tienen presupuesto global; no
                    # consumen el plazo de la descarga de datos propiamente tal.
                    started += max(0, time.monotonic() - policy_started)
                request_count += 1
                try:
                    # Los redirects se procesan manualmente para validar cada destino.
                    with session.get(current, timeout=self.timeout, stream=True, allow_redirects=False) as response:
                        redirect = response.status_code in REDIRECT_STATUSES
                        allowed_status = response.status_code in allow_statuses
                        if redirect:
                            location = response.headers.get("Location")
                            if not location:
                                raise FetchucciniRuntimeError("Redirección sin cabecera Location.", "R01")
                            if redirect_count >= self.max_redirects:
                                raise FetchucciniRuntimeError("Se superó el límite de redirecciones.", "R01")
                            following = _redirect_url(current, location)
                            self._validate_destination(following)
                            following_origin = normalize_origin(following)
                            if required is not None and following_origin != required:
                                raise FetchucciniRuntimeError("La redirección sale del origen de navegación.", "R01", url=following)
                            if forbid_downgrade and seen_https and following_origin[0] != "https":
                                raise FetchucciniRuntimeError("La navegación no permite degradar HTTPS a HTTP.", "R01", url=following)
                        elif not allowed_status:
                            response.raise_for_status()
                        if not redirect and not allowed_status and not 200 <= response.status_code < 300:
                            raise FetchucciniRuntimeError(f"Respuesta HTTP no exitosa: {response.status_code}.", "R01")
                        content_type = response.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
                        if not redirect and not allowed_status:
                            accepted = {"text/plain"} if kind == "robots" else {"text/html", "application/xhtml+xml"}
                            if content_type and content_type not in accepted:
                                raise FetchucciniRuntimeError("El tipo de contenido no corresponde al documento esperado.", "R01", url=current)
                        limit = min(self.max_bytes, 512 * 1024) if kind == "robots" else self.max_bytes
                        declared_length = response.headers.get("Content-Length")
                        if declared_length:
                            try:
                                excessive = int(declared_length) > limit
                            except ValueError:
                                excessive = False
                            if excessive:
                                raise FetchucciniRuntimeError("El HTML supera el tamaño máximo permitido.", "R01")
                        chunks = []
                        size = 0
                        for chunk in response.iter_content(chunk_size=65536):
                            size += len(chunk)
                            if budget is not None:
                                budget.consume_bytes(len(chunk))
                            if size > limit:
                                raise FetchucciniRuntimeError("El HTML supera el tamaño máximo permitido.", "R01")
                            if time.monotonic() - started > self.total_timeout:
                                raise FetchucciniRuntimeError("Se superó el plazo total de descarga.", "R01")
                            chunks.append(chunk)
                        if time.monotonic() - started > self.total_timeout:
                            raise FetchucciniRuntimeError("Se superó el plazo total de descarga.", "R01")
                        if budget is not None:
                            budget.check_deadline()
                        content = b"".join(chunks)
                        if redirect:
                            current = following
                            session.cookies.clear()
                            continue
                        if allowed_status:
                            return PageDocument(requested, current, "", size, request_count, response.status_code)
                        if kind == "robots":
                            text = content.decode("utf-8-sig", errors="strict")
                            return PageDocument(requested, current, text, size, request_count, response.status_code)
                        if not content_type and (
                            b"\x00" in content or content.lstrip().startswith((b"%PDF-", b"\x89PNG", b"GIF8", b"PK\x03\x04", b"{", b"["))
                        ):
                            raise FetchucciniRuntimeError("Contenido sin Content-Type claramente incompatible con HTML.", "R01", url=current)
                        # Beautiful Soup detecta meta charset cuando no hay charset HTTP.
                        encoding = requests.utils.get_encoding_from_headers(response.headers)
                        if not encoding or (
                            encoding.lower() == "iso-8859-1"
                            and "charset=" not in response.headers.get("Content-Type", "").lower()
                        ):
                            from bs4 import UnicodeDammit
                            text = UnicodeDammit(content, is_html=True).unicode_markup or ""
                        else:
                            text = content.decode(encoding, errors="replace")
                        return PageDocument(requested, current, text, size, request_count, response.status_code)
                except FetchucciniRuntimeError:
                    raise
                except (requests.RequestException, OSError, LookupError, UnicodeError) as error:
                    detail = str(error)
                    if any(marker in detail for marker in ("://", "?", "@")):
                        detail = type(error).__name__
                    raise FetchucciniRuntimeError(f"No se pudo obtener el HTML: {detail}", "R01", url=current) from error
        raise FetchucciniRuntimeError("No se obtuvo una respuesta HTML.", "R01")


class WebPageProvider:
    """Política de ejecución web real, con caché robots por origen y presupuesto global."""

    is_local = False

    def __init__(self, client, budget):
        self.client = client
        self.budget = budget
        self._robots = {}

    def validate_initial_urls(self, urls):
        for url in urls:
            self.client._validate_destination(canonicalize_url(url))

    def _policy_for(self, url):
        origin = normalize_origin(url)
        if origin not in self._robots:
            document = self.client.fetch_document(
                origin_url(origin) + "/robots.txt", required_origin=origin,
                budget=self.budget, kind="robots", allow_statuses=(404, 410),
            )
            self._robots[origin] = RobotsPolicy() if document.status_code in {404, 410} else RobotsPolicy.parse(document.html)
        return self._robots[origin]

    def _before_page_request(self, url):
        policy = self._policy_for(url)
        if not policy.allows(url):
            raise FetchucciniRuntimeError("robots.txt prohíbe acceder a esta página.", "R01", url=url)
        return policy.minimum_interval

    def fetch_page(self, url, *, required_origin=None, forbid_downgrade=False):
        self.client._validate_destination(canonicalize_url(url))
        return self.client.fetch_document(
            url, required_origin=required_origin, forbid_downgrade=forbid_downgrade,
            budget=self.budget, before_request=self._before_page_request,
        )

    def fetch_document(self, url, **kwargs):
        return self.fetch_page(url, **kwargs)
