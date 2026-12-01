"""Subconjunto conservador de robots, sin obtención de red autónoma.

Soporta grupos exactos Fetchuccini/*, Allow/Disallow con * y $ final,
mayor especificidad y Allow en empates. No proclama conformidad RFC completa.
"""

from dataclasses import dataclass
import math
import re
from urllib.parse import quote, unquote_to_bytes, urlsplit

from .errors import FetchucciniRuntimeError


PRODUCT_TOKEN = "Fetchuccini"
USER_AGENT = "Fetchuccini/1.0 (UPC; academic static HTML DSL)"
_UNRESERVED = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~")


def _octets(value):
    result = []
    index = 0
    while index < len(value):
        character = value[index]
        if character == "%":
            escaped = value[index + 1:index + 3]
            if len(escaped) != 2 or re.fullmatch("[0-9a-fA-F]{2}", escaped) is None:
                raise ValueError("Escape porcentual inválido en robots.txt.")
            byte = int(escaped, 16)
            decoded = chr(byte)
            result.append(decoded if decoded in _UNRESERVED else f"%{byte:02X}")
            index += 3
            continue
        result.append(quote(character, safe="") if ord(character) > 127 else character)
        index += 1
    return "".join(result)


@dataclass(frozen=True)
class RobotRule:
    allow: bool
    pattern: str
    specificity: int
    matcher: object


@dataclass(frozen=True)
class _Pattern:
    parts: tuple
    anchored: bool

    def match(self, path):
        """Glob por búsquedas literales sucesivas, sin regex con retroceso."""
        if not path.startswith(self.parts[0]):
            return False
        position = len(self.parts[0])
        if len(self.parts) == 1:
            return not self.anchored or position == len(path)
        for part in self.parts[1:-1]:
            found = path.find(part, position)
            if found < 0:
                return False
            position = found + len(part)
        final = self.parts[-1]
        if self.anchored:
            return path.endswith(final) and len(path) - len(final) >= position
        return path.find(final, position) >= 0


class RobotsPolicy:
    def __init__(self, rules=(), *, minimum_interval=0):
        self.rules = tuple(rules)
        self.minimum_interval = minimum_interval

    @classmethod
    def parse(cls, content, *, product_token=PRODUCT_TOKEN):
        """Recibe UTF-8 ya descargado por el transporte seguro; nunca llama read()."""
        try:
            if not isinstance(content, str) or any(ord(character) < 32 and character not in "\t\r\n" for character in content):
                raise ValueError("robots.txt no es texto interpretable.")
            groups = []
            agents, rules, intervals = [], [], []
            has_records = False
            for raw in content.lstrip("\ufeff").splitlines():
                line = raw.split("#", 1)[0].strip()
                if not line:
                    continue
                if ":" not in line:
                    raise ValueError("Línea robots.txt sin directiva válida.")
                name, value = (part.strip() for part in line.split(":", 1))
                name = name.lower()
                if name == "user-agent":
                    if has_records:
                        groups.append((agents, rules, intervals))
                        agents, rules, intervals = [], [], []
                        has_records = False
                    if value != "*" and re.fullmatch(r"[A-Za-z0-9_.-]+", value) is None:
                        raise ValueError("User-agent no interpretable en robots.txt.")
                    agents.append(value.lower())
                elif name in {"allow", "disallow"}:
                    if not agents:
                        continue  # Las reglas fuera de un grupo no son aplicables.
                    has_records = True
                    if not value:
                        continue
                    if not value.startswith(("/", "*")) or "$" in value[:-1] or any(character.isspace() for character in value):
                        raise ValueError("Patrón robots.txt fuera del subconjunto admitido.")
                    pattern = _octets(value)
                    anchored = pattern.endswith("$")
                    body = pattern[:-1] if anchored else pattern
                    specificity = len(unquote_to_bytes(body.replace("*", "")))
                    rules.append(RobotRule(name == "allow", pattern, specificity, _Pattern(tuple(body.split("*")), anchored)))
                elif name in {"crawl-delay", "request-rate"}:
                    if not agents:
                        continue
                    has_records = True
                    if name == "crawl-delay":
                        delay = float(value)
                    else:
                        match = re.fullmatch(r"([1-9][0-9]*)/([0-9]+(?:\.[0-9]+)?)", value)
                        if match is None or float(match[2]) <= 0:
                            raise ValueError("Request-rate no interpretable.")
                        delay = float(match[2]) / int(match[1])
                    if not math.isfinite(delay) or delay < 0:
                        raise ValueError("Intervalo robots.txt no válido.")
                    intervals.append(delay)
                elif name in {"sitemap", "host"}:
                    continue  # No se navegan sitemaps ni se cambia el origen.
                else:
                    raise ValueError("Directiva robots.txt no reconocida; navegación denegada.")
            if agents:
                groups.append((agents, rules, intervals))
            selected = [group for group in groups if product_token.lower() in group[0]]
            if not selected:
                selected = [group for group in groups if "*" in group[0]]
            return cls(
                tuple(rule for _, group_rules, _ in selected for rule in group_rules),
                minimum_interval=max((delay for _, _, delays in selected for delay in delays), default=0),
            )
        except (ValueError, OverflowError, UnicodeError, re.error) as error:
            raise FetchucciniRuntimeError(f"No se pudo interpretar robots.txt de forma fiable: {error}", "R01") from error

    def allows(self, url):
        try:
            parts = urlsplit(url)
            path = _octets((parts.path or "/") + ("?" + parts.query if parts.query else ""))
            path = path.replace("*", "%2A").replace("$", "%24")
        except ValueError as error:
            raise FetchucciniRuntimeError("URL no interpretable para robots.txt.", "R01") from error
        matched = [rule for rule in self.rules if rule.matcher.match(path)]
        return not matched or max(matched, key=lambda rule: (rule.specificity, rule.allow)).allow
