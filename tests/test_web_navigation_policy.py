"""Transporte ampliado y política web real simulados sin DNS ni sockets."""

from types import SimpleNamespace

import pytest
import requests

from src.runtime import http_client as http
from src.runtime.errors import FetchucciniRuntimeError
from src.runtime.navigation_budget import NavigationBudget


class Clock:
    def __init__(self):
        self.now, self.waits = 0, []

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.waits.append(seconds)
        self.now += seconds


class Response:
    def __init__(self, status=200, body=b"<h1>OK</h1>", headers=None):
        self.status_code = status
        self.body = body
        self.headers = requests.structures.CaseInsensitiveDict(headers or {})
        self.closed = False

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.closed = True

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")

    def iter_content(self, chunk_size):
        assert chunk_size == 65536
        yield self.body


def transport(monkeypatch, responses):
    state = SimpleNamespace(responses=list(responses), calls=[], sessions=[])

    class Session:
        def __init__(self):
            self.headers = {}
            self.cookies = SimpleNamespace(clear=lambda: None)
            self.closed = False
            state.sessions.append(self)

        def __enter__(self):
            return self

        def __exit__(self, *_):
            self.closed = True

        def mount(self, *_):
            pass

        def get(self, url, **options):
            state.calls.append((url, options))
            response = state.responses.pop(0)
            if isinstance(response, Exception):
                raise response
            return response

    monkeypatch.setattr(http.requests, "Session", Session)
    return state


def budget():
    clock = Clock()
    return NavigationBudget(clock=clock, sleeper=clock.sleep), clock


def test_document_reports_effective_url_final_bytes_and_every_redirect_attempt(monkeypatch):
    state = transport(monkeypatch, [Response(302, b"redirect", {"Location": "/catalogue/page-1.html"}), Response()])
    limits, _ = budget()
    page = http.RequestsHttpClient().fetch_document("https://books.toscrape.com/catalogue", budget=limits)
    assert page.requested_url == "https://books.toscrape.com/catalogue"
    assert page.final_url == "https://books.toscrape.com/catalogue/page-1.html"
    assert page.byte_count == len(b"<h1>OK</h1>") and page.request_count == 2
    assert limits.total_http_requests == 2 and limits.total_downloaded_bytes == len(b"redirect<h1>OK</h1>")
    assert all(session.closed for session in state.sessions)


def test_subsequent_page_redirect_cannot_leave_pinned_origin_even_if_authorized(monkeypatch):
    state = transport(monkeypatch, [Response(302, headers={"Location": "https://other.example/page"})])
    client = http.RequestsHttpClient().with_allowed_origins(["https://other.example"])
    with pytest.raises(FetchucciniRuntimeError, match="origen de navegación"):
        client.fetch_document("https://books.toscrape.com/page-2", required_origin=http.normalize_origin("https://books.toscrape.com"))
    assert len(state.calls) == 1


def test_paginated_initial_download_also_rejects_https_downgrade_before_get(monkeypatch):
    state = transport(monkeypatch, [Response(302, headers={"Location": "http://books.toscrape.com/page"})])
    with pytest.raises(FetchucciniRuntimeError, match="degradar HTTPS"):
        http.RequestsHttpClient().fetch_document("https://books.toscrape.com/", forbid_downgrade=True)
    assert len(state.calls) == 1


@pytest.mark.parametrize("location", ["http://[invalid", "\n/second", "/bad path", r"\other.example\path", "/bad\x00path"])
def test_malformed_redirect_header_is_rejected_before_join_or_second_get(monkeypatch, location):
    state = transport(monkeypatch, [Response(302, headers={"Location": location})])
    with pytest.raises(FetchucciniRuntimeError) as error:
        http.RequestsHttpClient().fetch_document("https://books.toscrape.com/")
    assert error.value.code == "R01" and len(state.calls) == 1


@pytest.mark.parametrize("origin", ["https://*.example.com", "https://example.com/path", "https://example.com/?token=1",
                                      "https://example.com/#x", "https://example.com?", "https://example.com#",
                                      "http://localhost", "http://a.local", "http://metadata.google.internal",
                                      "http://127.0.0.1", "http://10.0.0.1", "http://[::1]", "file:///C:/x",
                                      "https://user:secret@example.com", "https://example.com:8443"])
def test_origin_permissions_cannot_contain_non_origins_or_unsafe_static_hosts(origin):
    with pytest.raises(FetchucciniRuntimeError):
        http.validate_allowed_origin(origin)


def test_permission_extension_preserves_existing_client_limits_and_exact_origins():
    original = http.RequestsHttpClient(timeout=(2, 4), max_bytes=1000, max_redirects=2, total_timeout=15)
    extended = original.with_allowed_origins(["https://QUOTES.toscrape.com:443/"])
    assert (extended.timeout, extended.max_bytes, extended.max_redirects, extended.total_timeout) == ((2, 4), 1000, 2, 15)
    assert original.allowed_origins < extended.allowed_origins
    assert ("https", "quotes.toscrape.com", 443) in extended.allowed_origins
    with pytest.raises(FetchucciniRuntimeError):
        extended._validate_destination("https://quotes.toscrape.com.evil.example/")


@pytest.mark.parametrize("configuration", [{"max_redirects": 4}, {"max_redirects": True},
                                            {"max_bytes": 5 * 1024 * 1024 + 1}, {"max_bytes": -1},
                                            {"total_timeout": 31}, {"total_timeout": float("nan")}])
def test_transport_configuration_can_only_tighten_per_document_limits(configuration):
    with pytest.raises(FetchucciniRuntimeError, match="límites por descarga"):
        http.RequestsHttpClient(**configuration)


@pytest.mark.parametrize("url,expected", [
    ("HTTPS://EXAMPLE.com:443#f", "https://example.com/"),
    ("https://example.com/a/%2e%2e/b?x=%41&y=2&x=3#f", "https://example.com/a/%2E%2E/b?x=%41&y=2&x=3"),
    ("https://example.com/a/%2f/%41", "https://example.com/a/%2F/%41"),
    ("https://example.com/a/../b", "https://example.com/a/../b"),
    ("https://münich.example/á?q=ñ&a=2", "https://xn--mnich-kva.example/%C3%A1?q=%C3%B1&a=2"),
])
def test_url_identity_preserves_encoded_paths_query_order_and_is_idempotent(url, expected):
    assert http.canonicalize_url(url) == expected
    assert http.canonicalize_url(expected) == expected


def test_real_requests_preparation_keeps_encoded_target_and_does_not_eagerly_read_redirect_content(monkeypatch):
    calls = []
    bodies = []

    class Raw:
        _original_response = None

        def __init__(self, content):
            self.content = content

        def stream(self, amount, decode_content=True):
            # Response.content usa 10240 y haría una lectura no acotada aquí.
            assert amount == 65536, "Requests intentó precargar response.content de una redirección."
            bodies.append(self.content)
            yield self.content

        def close(self):
            pass

        def release_conn(self):
            pass

    class Adapter(requests.adapters.BaseAdapter):
        def __init__(self, **kwargs):
            super().__init__()

        def send(self, request, **kwargs):
            calls.append(request.path_url)
            response = requests.Response()
            response.status_code = 302 if len(calls) == 1 else 200
            response.headers = requests.structures.CaseInsensitiveDict({"Content-Type": "text/html"})
            if len(calls) == 1:
                response.headers["Location"] = "/final/%41?z=%2f&z=2"
            response.url, response.request = request.url, request
            response.raw = Raw(b"redirect" if len(calls) == 1 else b"<h1>final</h1>")
            return response

        def close(self):
            pass

    monkeypatch.setattr(http, "PublicAddressAdapter", Adapter)
    page = http.RequestsHttpClient().fetch_document("https://books.toscrape.com/a/%2e%2e/b?x=%41&y=2")
    assert calls == ["/a/%2E%2E/b?x=%41&y=2", "/final/%41?z=%2F&z=2"]
    assert bodies == [b"redirect", b"<h1>final</h1>"] and page.request_count == 2


@pytest.mark.parametrize("content_type", ["application/json", "application/pdf", "image/png", "application/octet-stream"])
def test_non_html_media_types_are_rejected(monkeypatch, content_type):
    transport(monkeypatch, [Response(headers={"Content-Type": content_type})])
    with pytest.raises(FetchucciniRuntimeError, match="tipo de contenido"):
        http.RequestsHttpClient().fetch_document("https://books.toscrape.com/")


@pytest.mark.parametrize("content_type", ["text/html; charset=utf-8", "application/xhtml+xml"])
def test_html_and_xhtml_are_accepted(monkeypatch, content_type):
    transport(monkeypatch, [Response(headers={"Content-Type": content_type})])
    assert http.RequestsHttpClient().fetch_document("https://books.toscrape.com/").html == "<h1>OK</h1>"


@pytest.mark.parametrize("content", [b"%PDF-1.7", b"\x89PNG", b'{"binary":true}', b"x\x00y"])
def test_absent_content_type_does_not_accept_clearly_binary_or_json_data(monkeypatch, content):
    transport(monkeypatch, [Response(body=content)])
    with pytest.raises(FetchucciniRuntimeError, match="incompatible con HTML"):
        http.RequestsHttpClient().fetch_document("https://books.toscrape.com/")


@pytest.mark.parametrize("status", [404, 410])
def test_missing_robots_allows_pages_and_is_cached_with_all_requests_counted(monkeypatch, status):
    state = transport(monkeypatch, [Response(status, b"missing"), Response(), Response()])
    limits, clock = budget()
    provider = http.WebPageProvider(http.RequestsHttpClient(), limits)
    first = provider.fetch_page("https://books.toscrape.com/one")
    provider.fetch_page("https://books.toscrape.com/two")
    assert [url for url, _ in state.calls] == ["https://books.toscrape.com/robots.txt", "https://books.toscrape.com/one", "https://books.toscrape.com/two"]
    assert first.request_count == 1 and limits.total_http_requests == 3
    assert limits.total_downloaded_bytes == len(b"missing") + 2 * len(b"<h1>OK</h1>")
    assert limits.total_pages_processed == 0 and clock.waits == [1, 1]


def test_robots_denial_prevents_the_data_page_request(monkeypatch):
    state = transport(monkeypatch, [Response(body=b"User-agent: Fetchuccini\nDisallow: /private", headers={"Content-Type": "text/plain"})])
    limits, _ = budget()
    with pytest.raises(FetchucciniRuntimeError, match="robots.txt prohíbe"):
        http.WebPageProvider(http.RequestsHttpClient(), limits).fetch_page("https://books.toscrape.com/private")
    assert limits.total_http_requests == 1 and len(state.calls) == 1


@pytest.mark.parametrize("status", [401, 403, 429, 500, 503])
def test_problematic_robots_response_is_conservatively_denied_without_retry(monkeypatch, status):
    state = transport(monkeypatch, [Response(status)])
    limits, _ = budget()
    with pytest.raises(FetchucciniRuntimeError) as error:
        http.WebPageProvider(http.RequestsHttpClient(), limits).fetch_page("https://books.toscrape.com/")
    assert error.value.code == "R01" and limits.total_http_requests == len(state.calls) == 1


def test_failed_robot_attempt_consumes_request_budget(monkeypatch):
    transport(monkeypatch, [requests.ConnectionError("connection failed")])
    limits, _ = budget()
    with pytest.raises(FetchucciniRuntimeError):
        http.WebPageProvider(http.RequestsHttpClient(), limits).fetch_page("https://books.toscrape.com/")
    assert limits.total_http_requests == 1


def test_unread_response_body_is_not_falsely_counted_as_downloaded(monkeypatch):
    transport(monkeypatch, [Response(403, body=b"not read", headers={"Content-Length": "8"})])
    limits, _ = budget()
    with pytest.raises(FetchucciniRuntimeError):
        http.RequestsHttpClient().fetch_document("https://books.toscrape.com/", budget=limits)
    assert limits.total_http_requests == 1 and limits.total_downloaded_bytes == 0


def test_redirect_attempts_share_the_request_budget_and_stop_before_extra_get(monkeypatch):
    state = transport(monkeypatch, [Response(302, body=b"redirect", headers={"Location": "/two"})])
    limits = NavigationBudget(max_requests=1)
    with pytest.raises(FetchucciniRuntimeError) as error:
        http.RequestsHttpClient().fetch_document("https://books.toscrape.com/", budget=limits)
    assert error.value.code == "R10" and limits.total_http_requests == len(state.calls) == 1
    assert limits.total_downloaded_bytes == len(b"redirect")


def test_a_received_chunk_is_counted_even_when_it_expires_the_global_deadline(monkeypatch):
    limits, clock = budget()

    class SlowResponse(Response):
        def iter_content(self, chunk_size):
            clock.now = 121
            yield b"received"

    transport(monkeypatch, [SlowResponse()])
    with pytest.raises(FetchucciniRuntimeError) as error:
        http.RequestsHttpClient().fetch_document("https://books.toscrape.com/", budget=limits)
    assert error.value.code == "R10" and limits.total_downloaded_bytes == len(b"received")


def test_additional_origin_robots_are_checked_before_following_the_first_page_redirect(monkeypatch):
    state = transport(monkeypatch, [Response(404, b""), Response(302, headers={"Location": "https://other.example/private"}),
                                    Response(body=b"User-agent: *\nDisallow: /private", headers={"Content-Type": "text/plain"})])
    limits, _ = budget()
    client = http.RequestsHttpClient().with_allowed_origins(["https://other.example"])
    with pytest.raises(FetchucciniRuntimeError, match="robots.txt prohíbe"):
        http.WebPageProvider(client, limits).fetch_page("https://books.toscrape.com/")
    assert [url for url, _ in state.calls] == ["https://books.toscrape.com/robots.txt", "https://books.toscrape.com/", "https://other.example/robots.txt"]


def test_large_crawl_delay_uses_global_time_without_expiring_individual_download(monkeypatch):
    state = transport(monkeypatch, [Response(body=b"User-agent: *\nCrawl-delay: 40", headers={"Content-Type": "text/plain"}), Response()])
    limits, clock = budget()
    monkeypatch.setattr(http.time, "monotonic", clock)
    page = http.WebPageProvider(http.RequestsHttpClient(total_timeout=30), limits).fetch_page("https://books.toscrape.com/")
    assert page.html and clock.waits == [40] and limits.total_http_requests == 2 and len(state.calls) == 2


def test_impossible_robots_delay_fails_before_data_request(monkeypatch):
    state = transport(monkeypatch, [Response(body=b"User-agent: *\nCrawl-delay: 200", headers={"Content-Type": "text/plain"})])
    limits, clock = budget()
    with pytest.raises(FetchucciniRuntimeError) as error:
        http.WebPageProvider(http.RequestsHttpClient(), limits).fetch_page("https://books.toscrape.com/")
    assert error.value.code == "R10" and limits.total_http_requests == 1 and clock.waits == [] and len(state.calls) == 1


def test_initial_origin_preflight_has_no_network_and_rejects_unpermitted_origins(monkeypatch):
    state = transport(monkeypatch, [])
    limits, _ = budget()
    provider = http.WebPageProvider(http.RequestsHttpClient(), limits)
    with pytest.raises(FetchucciniRuntimeError):
        provider.validate_initial_urls(["https://books.toscrape.com/", "https://quotes.toscrape.com/"])
    assert state.calls == [] and limits.total_http_requests == 0


def test_transport_exception_does_not_disclose_query_or_credentials(monkeypatch):
    transport(monkeypatch, [requests.ConnectionError("Failed https://user:password@books.toscrape.com/?token=secret")])
    with pytest.raises(FetchucciniRuntimeError) as error:
        http.RequestsHttpClient().fetch("https://books.toscrape.com/?token=secret")
    assert "secret" not in str(error.value) and "password" not in str(error.value)
    assert "secret" not in error.value.message
