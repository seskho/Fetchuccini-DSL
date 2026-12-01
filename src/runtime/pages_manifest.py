"""Manifiestos locales explícitos: URLs HTTP(S) asociadas a HTML sin usar red."""

from pathlib import Path, PurePosixPath, PureWindowsPath
import json
import re
import stat
from types import MappingProxyType

from .errors import FetchucciniRuntimeError
from .http_client import PageDocument, canonicalize_url, normalize_origin


MANIFEST_VERSION = 1
MAX_MANIFEST_BYTES = 1024 * 1024
MAX_MANIFEST_PAGES = 100
MAX_HTML_BYTES = 5 * 1024 * 1024
_WINDOWS_DEVICES = {"CON", "PRN", "AUX", "NUL"} | {
    f"{prefix}{number}" for prefix in ("COM", "LPT") for number in range(1, 10)
}


def _error(message):
    return FetchucciniRuntimeError(message, "R11")


def _read_regular_file(path, limit, label):
    """Comprueba tipo y tamaño, y acota también la lectura si el archivo crece."""
    try:
        information = path.stat()
        if not stat.S_ISREG(information.st_mode):
            raise _error(f"{label} debe ser un archivo regular.")
        if information.st_size > limit:
            raise _error(f"{label} supera el tamaño máximo de {limit} bytes.")
        with path.open("rb") as stream:
            content = stream.read(limit + 1)
        if len(content) > limit:
            raise _error(f"{label} supera el tamaño máximo de {limit} bytes.")
        return content
    except FetchucciniRuntimeError:
        raise
    except (OSError, ValueError, TypeError) as error:
        raise _error(f"No se pudo leer {label}: {error}") from error


def _decode_utf8(content, label):
    try:
        return content.decode("utf-8-sig")
    except UnicodeError as error:
        raise _error(f"{label} debe contener texto UTF-8 válido.") from error


def _object_pairs(pairs):
    result = {}
    for key, value in pairs:
        try:
            key.encode("utf-8")
        except UnicodeError as error:
            raise _error("El manifiesto contiene una clave Unicode inválida.") from error
        if key in result:
            raise _error("El manifiesto contiene claves JSON duplicadas.")
        result[key] = value
    return result


def _reject_constant(value):
    raise _error("Constante JSON no admitida en el manifiesto.")


def _canonical_url(value):
    if type(value) is not str:
        raise _error("Cada URL del manifiesto debe ser una cadena HTTP(S).")
    try:
        value.encode("utf-8")
        return canonicalize_url(value)
    except (FetchucciniRuntimeError, ValueError, UnicodeError, TypeError) as error:
        # No repetir una URL inválida que pudiera contener credenciales.
        raise _error("El manifiesto contiene una URL HTTP(S) inválida.") from error


def _relative_parts(value):
    if type(value) is not str or not value:
        raise _error("Cada página debe indicar una ruta relativa no vacía.")
    try:
        value.encode("utf-8")
    except UnicodeError as error:
        raise _error("Una ruta de página contiene Unicode inválido.") from error
    normalized = value.replace("\\", "/")
    windows = PureWindowsPath(value)
    if windows.drive or windows.root or PurePosixPath(normalized).is_absolute():
        raise _error("Las rutas HTML del manifiesto deben ser relativas a su directorio.")
    parts = normalized.split("/")
    for part in parts:
        if part in {"", ".", ".."}:
            raise _error("Las rutas HTML no admiten traversal ni segmentos vacíos o '.'.")
        if part.endswith((" ", ".")) or re.search(r'[<>:"|?*\x00-\x1f\x7f]', part):
            raise _error("La ruta HTML contiene caracteres o terminaciones no admitidos.")
        if part.split(".", 1)[0].upper() in _WINDOWS_DEVICES:
            raise _error("La ruta HTML utiliza un nombre reservado de Windows.")
    return tuple(parts)


class ManifestPageProvider:
    """Proveedor sin HTTP, DNS ni robots. Vuelve a comprobar archivos al leerlos.

    paths contiene todos los HTML, incluso los no visitados, para que workflow
    y la API puedan proteger las entradas frente a colisiones con las salidas.
    """

    is_local = True

    def __init__(self, manifest_path, pages):
        self.manifest_path = Path(manifest_path).resolve()
        self.root = self.manifest_path.parent
        self._entries = MappingProxyType(dict(pages))
        resolved = []
        for relative_parts in self._entries.values():
            path = self._resolve_html(relative_parts)
            # La configuración completa se comprueba antes de execute --emit-ir.
            _decode_utf8(_read_regular_file(path, MAX_HTML_BYTES, "el HTML del manifiesto"), "El HTML")
            resolved.append(path)
        self.paths = tuple(dict.fromkeys(resolved))

    @property
    def input_paths(self):
        return (self.manifest_path, *self.paths)

    @property
    def urls(self):
        return tuple(self._entries)

    def _resolve_html(self, relative_parts):
        try:
            path = self.root.joinpath(*relative_parts).resolve(strict=True)
            if not path.is_relative_to(self.root):
                raise _error("Un enlace o junction del manifiesto sale de su directorio autorizado.")
            return path
        except FetchucciniRuntimeError:
            raise
        except (OSError, ValueError, RuntimeError) as error:
            raise _error(f"No se pudo resolver un HTML del manifiesto: {error}") from error

    def validate_initial_urls(self, urls):
        if isinstance(urls, (str, bytes)):
            raise _error("Se requiere una colección de URL iniciales.")
        for url in urls:
            identity = _canonical_url(url)
            if identity not in self._entries:
                raise _error("El manifiesto no registra una de las URL iniciales requeridas.")

    def fetch_page(self, url, *, required_origin=None, forbid_downgrade=False):
        identity = _canonical_url(url)
        if required_origin is not None:
            expected = normalize_origin(required_origin) if isinstance(required_origin, str) else required_origin
            if normalize_origin(identity) != expected:
                raise _error("La URL local sale del origen de navegación de su fuente.")
        if identity not in self._entries:
            raise _error("La página solicitada no está registrada en el manifiesto. No se utiliza internet como alternativa.")
        path = self._resolve_html(self._entries[identity])
        content = _read_regular_file(path, MAX_HTML_BYTES, "el HTML del manifiesto")
        html = _decode_utf8(content, "El HTML")
        return PageDocument(identity, identity, html, len(content), 0)

    def fetch_document(self, url, *, required_origin=None, forbid_downgrade=False):
        return self.fetch_page(url, required_origin=required_origin, forbid_downgrade=forbid_downgrade)


def load_pages_manifest(file_path):
    """Carga y valida completamente un manifiesto v1 y sus asociaciones HTML."""
    try:
        path = Path(file_path).resolve(strict=True)
    except (OSError, ValueError, TypeError, RuntimeError) as error:
        raise _error(f"No se pudo resolver el manifiesto: {error}") from error
    text = _decode_utf8(_read_regular_file(path, MAX_MANIFEST_BYTES, "el manifiesto"), "El manifiesto")
    try:
        document = json.loads(text, object_pairs_hook=_object_pairs, parse_constant=_reject_constant)
    except FetchucciniRuntimeError:
        raise
    except (json.JSONDecodeError, ValueError, RecursionError) as error:
        raise _error("El manifiesto no contiene un documento JSON válido o supera el anidamiento permitido.") from error
    if type(document) is not dict or set(document) != {"manifest_version", "pages"}:
        raise _error("El manifiesto requiere exactamente manifest_version y pages.")
    if type(document["manifest_version"]) is not int or document["manifest_version"] != MANIFEST_VERSION:
        raise _error("La versión de manifiesto admitida es el entero 1.")
    pages = document["pages"]
    if type(pages) is not dict or not 1 <= len(pages) <= MAX_MANIFEST_PAGES:
        raise _error(f"pages debe contener de 1 a {MAX_MANIFEST_PAGES} asociaciones URL/HTML.")
    entries = {}
    for url, local_path in pages.items():
        identity = _canonical_url(url)
        if identity in entries:
            raise _error("El manifiesto repite una identidad de URL normalizada.")
        entries[identity] = _relative_parts(local_path)
    return ManifestPageProvider(path, entries)
