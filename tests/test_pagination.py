"""Paginación de documentos: secuencia, ciclos, URL efectiva y presupuestos."""

from dataclasses import replace

import pytest

from src.ir.models import PaginationPlan
from src.runtime.errors import FetchucciniRuntimeError
from src.runtime.http_client import PageDocument, canonicalize_url, normalize_origin
from src.runtime.navigation_budget import NavigationBudget
from src.runtime.pagination import MAX_DOCUMENT_BYTES, PaginationTraversal


START = "https://example.com/catalogo/page-1.html"


def document(url, html, final=None):
    return PageDocument(canonicalize_url(url), final or canonicalize_url(url), html, len(html.encode("utf-8")), 0)


class Provider:
    is_local = True

    def __init__(self, pages):
        self.pages = {canonicalize_url(url): page for url, page in pages.items()}
        self.calls = []

    def fetch_page(self, url, *, required_origin=None, forbid_downgrade=False):
        self.calls.append((url, required_origin, forbid_downgrade))
        page = self.pages[url]
        if isinstance(page, Exception):
            raise page
        return page


def traversal(pages, *, pagination=None, maximum=5, budget=None, source="FETCH"):
    provider = Provider(pages)
    selected = PaginationPlan("a.next", maximum, 2, 0) if pagination is None else pagination
    return PaginationTraversal(START, selected, provider, budget=budget, source=source), provider


def test_single_page_without_pagination_does_not_inspect_next():
    provider = Provider({START: document(START, '<a class="next">Sin href</a>')})
    navigation = PaginationTraversal(START, None, provider)
    assert len(list(navigation)) == 1
    assert navigation.stop_reason == "single_page" and navigation.pages_processed == 1
    assert provider.calls == [(START, None, False)]


def test_max_pages_includes_initial_and_never_fetches_an_extra_page():
    navigation, provider = traversal({START: document(START, '<a class="next">Sin href</a>')}, maximum=1)
    assert len(list(navigation)) == 1
    assert navigation.stop_reason == "max_pages_reached"
    assert len(provider.calls) == 1


def test_multiple_pages_use_full_document_and_keep_order_without_deduplication():
    second = "https://example.com/catalogo/page-2.html"
    third = "https://example.com/catalogo/page-3.html"
    navigation, provider = traversal({
        START: document(START, '<article>Igual</article><footer><a class="next" href="page-2.html">Siguiente</a></footer>'),
        second: document(second, '<article>Igual</article><a class="next" href="page-3.html">Siguiente</a>'),
        third: document(third, '<article>Igual</article>'),
    })
    pages = list(navigation)
    assert [page.final_url for page in pages] == [START, second, third]
    assert len(pages) == 3 and navigation.stop_reason == "no_next_link"
    assert [url for url, _, _ in provider.calls] == [START, second, third]
    assert provider.calls[1][1] == normalize_origin(START)
    assert all(forbid for _, _, forbid in provider.calls)


@pytest.mark.parametrize("href,expected", [
    ("page-2.html", "https://example.com/catalogo/page-2.html"),
    ("./page-2.html", "https://example.com/catalogo/page-2.html"),
    ("../page-2.html", "https://example.com/page-2.html"),
    ("/page-2.html", "https://example.com/page-2.html"),
    ("?page=2&sort=asc", "https://example.com/catalogo/page-1.html?page=2&sort=asc"),
    ("https://EXAMPLE.com:443/page-2.html#fragmento", "https://example.com/page-2.html"),
])
def test_relative_absolute_query_fragment_and_default_port_resolution(href, expected):
    navigation, provider = traversal({
        START: document(START, f'<a class="next" href="{href}">Siguiente</a>'),
        expected: document(expected, '<p>Final</p>'),
    })
    assert [page.final_url for page in navigation] == [START, expected]
    assert provider.calls[-1][0] == expected


def test_resolves_next_from_effective_redirected_url_and_ignores_base_href():
    final = "https://example.com/redirigido/index.html"
    second = "https://example.com/redirigido/page-2.html"
    navigation, provider = traversal({
        START: document(START, '<base href="https://evil.example/"><a class="next" href="page-2.html">Ir</a>', final),
        second: document(second, '<p>Final</p>'),
    })
    assert len(list(navigation)) == 2
    assert provider.calls[-1][0] == second


def test_first_authorized_redirect_can_fix_another_origin_once():
    final = "https://otro.example/catalogo/index.html"
    second = "https://otro.example/catalogo/segundo.html"
    navigation, provider = traversal({
        START: document(START, '<a class="next" href="segundo.html">Ir</a>', final),
        second: document(second, '<p>Final</p>'),
    })
    assert len(list(navigation)) == 2
    assert provider.calls[0][1] is None
    assert provider.calls[1][1] == normalize_origin(final)


def test_empty_page_still_continues_when_next_exists():
    second = "https://example.com/catalogo/page-2.html"
    navigation, _ = traversal({START: document(START, '<a class="next" href="page-2.html">Ir</a>'),
                               second: document(second, '<article>Un registro</article>')})
    assert len(list(navigation)) == 2
    assert navigation.stop_reason == "no_next_link"


@pytest.mark.parametrize("html", ['<a class="next">Ir</a>', '<a class="next" href="">Ir</a>',
                                  '<a class="next" href=" ">Ir</a>',
                                  '<a class="next" data-url="page-2.html">Ir</a>',
                                  '<a class="next" onclick="location.href=2">Ir</a>',
                                  '<a class="next" href="javascript:alert(1)">Ir</a>',
                                  '<a class="next" href="https://user:secret@example.com/">Ir</a>'])
def test_invalid_first_next_href_is_a_navigation_error(html):
    navigation, provider = traversal({START: document(START, html)})
    with pytest.raises(FetchucciniRuntimeError) as caught:
        list(navigation)
    assert caught.value.code == "R09" and caught.value.source == "FETCH"
    assert caught.value.line == 2
    assert caught.value.page in {1, 2}
    assert navigation.stop_reason is None and len(provider.calls) == 1
    assert "secret" not in str(caught.value)


def test_only_first_matching_next_is_used_even_when_a_later_one_has_href():
    html = '<a class="next">Inválido</a><a class="next" href="page-2.html">Válido</a>'
    navigation, provider = traversal({START: document(START, html)})
    with pytest.raises(FetchucciniRuntimeError, match="R09"):
        list(navigation)
    assert len(provider.calls) == 1


@pytest.mark.parametrize("href", ["#fragmento", "./page-1.html", "https://EXAMPLE.com:443/catalogo/page-1.html#otra"])
def test_direct_normalized_cycles_stop_without_an_extra_request(href):
    navigation, provider = traversal({START: document(START, f'<a class="next" href="{href}">Ir</a>')})
    assert len(list(navigation)) == 1
    assert navigation.stop_reason == "cycle_detected" and len(provider.calls) == 1


def test_multiple_page_cycle_stops_after_unique_documents():
    second = "https://example.com/catalogo/page-2.html"
    navigation, provider = traversal({START: document(START, '<a class="next" href="page-2.html">Ir</a>'),
                                     second: document(second, '<a class="next" href="page-1.html">Ir</a>')})
    assert len(list(navigation)) == 2
    assert navigation.stop_reason == "cycle_detected" and len(provider.calls) == 2


def test_new_url_redirecting_to_a_processed_page_is_not_yielded_twice():
    alias = "https://example.com/catalogo/alias.html"
    navigation, provider = traversal({START: document(START, '<a class="next" href="alias.html">Ir</a>'),
                                     alias: document(alias, '<article>Duplicado</article>', START)})
    assert len(list(navigation)) == 1
    assert len(provider.calls) == 2 and navigation.pages_processed == 1
    assert navigation.stop_reason == "cycle_detected"
    assert navigation.budget.total_local_bytes == sum(page.byte_count for page in provider.pages.values())


@pytest.mark.parametrize("href", ["https://otro.example/page", "https://sub.example.com/page",
                                  "http://example.com/page", "https://example.com:80/page",
                                  "file:///secret.html", "data:text/html,secret"])
def test_next_outside_origin_is_blocked_before_provider_fetch(href):
    navigation, provider = traversal({START: document(START, f'<a class="next" href="{href}">Ir</a>')})
    with pytest.raises(FetchucciniRuntimeError, match="R09"):
        list(navigation)
    assert len(provider.calls) == 1


def test_later_redirect_outside_locked_origin_is_rejected_and_policies_were_supplied():
    second = "https://example.com/catalogo/page-2.html"
    navigation, provider = traversal({START: document(START, '<a class="next" href="page-2.html">Ir</a>'),
                                     second: document(second, '<p>Otra</p>', 'https://other.example/final')})
    with pytest.raises(FetchucciniRuntimeError, match="R09"):
        list(navigation)
    assert provider.calls[1] == (second, normalize_origin(START), True)
    assert navigation.pages_processed == 1


def test_initial_https_to_http_downgrade_is_rejected():
    navigation, provider = traversal({START: document(START, '<p>Otra</p>', 'http://example.com/final')})
    with pytest.raises(FetchucciniRuntimeError, match="R09"):
        list(navigation)
    assert provider.calls[0] == (START, None, True)
    assert navigation.pages_processed == 0


def test_transport_error_has_source_page_url_without_query_secrets():
    start = START + '?token=secret'
    provider = Provider({start: FetchucciniRuntimeError("Fallo de prueba", "R01")})
    navigation = PaginationTraversal(start, PaginationPlan('a.next', 3, 7, 0), provider, source="productos")
    with pytest.raises(FetchucciniRuntimeError) as caught:
        list(navigation)
    error = caught.value
    assert error.code == "R01" and error.source == "productos" and error.page == 1
    assert error.line == 7 and error.url == start
    assert "secret" not in str(error) and "token=" not in error.message
    assert navigation.stop_reason is None


def test_provider_messages_redact_embedded_credentials_queries_and_fragments():
    provider = Provider({START: FetchucciniRuntimeError(
        'Falló https://user:secret@example.com/pagina?token=secret#secreto', "R01")})
    with pytest.raises(FetchucciniRuntimeError) as caught:
        list(PaginationTraversal(START, PaginationPlan('a.next', 3), provider))
    assert 'secret' not in str(caught.value)
    assert 'token=' not in caught.value.message
    assert 'https://example.com/pagina' in caught.value.message
    assert 'secret' not in repr(caught.value)


@pytest.mark.parametrize("href", ["https://[malformado]/", "//[malformado]/"])
def test_invalid_ipv6_href_is_r09_before_any_followup_request(href):
    navigation, provider = traversal({START: document(START, f'<a class="next" href="{href}">Ir</a>')})
    with pytest.raises(FetchucciniRuntimeError) as caught:
        list(navigation)
    assert caught.value.code == "R09" and caught.value.page == 1
    assert caught.value.url == START
    assert len(provider.calls) == 1


def test_fetch_document_only_provider_is_called_once_with_one_positional_url():
    class MetadataProvider:
        is_local = True
        def fetch_document(self, url):
            self.url = url
            return document(url, '<p>Final</p>')
    provider = MetadataProvider()
    navigation = PaginationTraversal(START, PaginationPlan('a.next', 2), provider)
    assert len(list(navigation)) == 1 and provider.url == START


def test_fetch_only_or_html_without_effective_url_is_not_a_pagination_provider():
    class Legacy:
        def fetch(self, url):
            raise AssertionError("No debe inventar la URL final")
    navigation = PaginationTraversal(START, PaginationPlan('a.next', 2), Legacy())
    with pytest.raises(FetchucciniRuntimeError, match="R09"):
        list(navigation)
    class Wrong:
        def fetch_document(self, url):
            return '<p>HTML sin metadatos</p>'
    with pytest.raises(FetchucciniRuntimeError, match="R09"):
        list(PaginationTraversal(START, PaginationPlan('a.next', 2), Wrong()))


@pytest.mark.parametrize("maximum", [0, 21, True, 2.0, -1])
def test_invalid_pagination_config_is_rejected_before_fetch(maximum):
    navigation, provider = traversal({}, maximum=maximum)
    with pytest.raises(FetchucciniRuntimeError, match="R09"):
        list(navigation)
    assert provider.calls == []


def test_global_page_limit_stops_before_an_additional_fetch():
    second = "https://example.com/catalogo/page-2.html"
    budget = NavigationBudget(max_pages=1)
    navigation, provider = traversal({START: document(START, '<a class="next" href="page-2.html">Ir</a>'),
                                     second: document(second, '<p>Final</p>')}, budget=budget)
    with pytest.raises(FetchucciniRuntimeError) as caught:
        list(navigation)
    assert caught.value.code == "R10" and caught.value.page == 2
    assert len(provider.calls) == 1


def test_shared_budget_does_not_reset_between_sources():
    budget = NavigationBudget(max_pages=1)
    first = PaginationTraversal(START, None, Provider({START: document(START, '<p>Uno</p>')}), budget=budget)
    assert len(list(first)) == 1
    provider = Provider({START: document(START, '<p>Dos</p>')})
    with pytest.raises(FetchucciniRuntimeError, match="R10"):
        list(PaginationTraversal(START, None, provider, budget=budget, source="stock"))
    assert provider.calls == []


def test_local_bytes_count_for_global_data_without_becoming_http_bytes():
    budget = NavigationBudget(max_bytes=3)
    navigation, provider = traversal({START: document(START, '1234')}, budget=budget)
    with pytest.raises(FetchucciniRuntimeError, match="R10"):
        list(navigation)
    assert budget.total_local_bytes == 4 and budget.total_downloaded_bytes == 0
    assert navigation.pages_processed == 0


@pytest.mark.parametrize("local", [False, True])
def test_cooperative_web_deadline_is_rechecked_after_provider_returns(local):
    now = [0.0]
    budget = NavigationBudget(clock=lambda: now[0], total_timeout=2)

    class Slow:
        is_local = local

        def fetch_document(self, url):
            now[0] = 3.0
            return document(url, '<p>Después del plazo</p>')

    traversal = PaginationTraversal(START, None, Slow(), budget=budget)
    if local:
        assert len(list(traversal)) == 1
    else:
        with pytest.raises(FetchucciniRuntimeError, match="R10"):
            list(traversal)


@pytest.mark.parametrize("page", [
    PageDocument(START, START, '', MAX_DOCUMENT_BYTES + 1, 0),
    PageDocument(START, START, 'x' * (MAX_DOCUMENT_BYTES + 1), 0, 0),
    PageDocument(START, START, '\ud800', 1, 0),
    PageDocument(START, START, '', True, 0),
    PageDocument(START, START, '', 0, -1),
])
def test_simulated_page_providers_cannot_bypass_document_limits(page):
    navigation, _ = traversal({START: page})
    with pytest.raises(FetchucciniRuntimeError, match="R09"):
        list(navigation)


def test_navigation_is_one_shot_to_avoid_accidental_network_reexecution():
    navigation, provider = traversal({START: document(START, '<p>Final</p>')})
    assert len(list(navigation)) == 1
    with pytest.raises(FetchucciniRuntimeError, match="R09"):
        list(navigation)
    assert len(provider.calls) == 1
