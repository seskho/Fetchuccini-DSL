"""Integración optativa. Las expectativas se calculan con los documentos reales observados."""

import csv
import json
import math
import re
from collections import defaultdict
from pathlib import Path
from urllib.parse import urljoin

import pytest
from bs4 import BeautifulSoup

from src.compiler import compile_file
from src.runtime.errors import FetchucciniRuntimeError
from src.runtime.execution_engine import execute_plan
from src.runtime.http_client import RequestsHttpClient, WebPageProvider, canonicalize_url, normalize_origin
from src.runtime.navigation_budget import NavigationBudget


pytestmark = pytest.mark.integration
EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def _plan(file):
    compiled = compile_file(EXAMPLES / file)
    assert compiled.success, compiled.diagnostics
    return compiled.plan


def _check_navigation(plan, result, pages):
    assert 1 <= len(pages) == result.total_pages_processed <= plan.pagination.max_pages
    assert result.total_http_requests > result.total_pages_processed  # Incluye robots.txt.
    assert result.total_downloaded_bytes >= sum(page.byte_count for page in pages) > 0
    assert pages[0].requested_url == canonicalize_url(plan.source_url)
    origin = normalize_origin(pages[0].final_url)
    assert origin == normalize_origin(plan.source_url)
    documents = [BeautifulSoup(page.html, "html.parser") for page in pages]
    for page, document, following in zip(pages, documents, pages[1:]):
        link = document.select_one("li.next a")
        assert link is not None and link.get("href")
        expected = canonicalize_url(urljoin(page.final_url, link["href"]))
        assert following.requested_url == expected
        assert normalize_origin(following.final_url) == origin
    first_link = documents[0].select_one("li.next a[href]")
    if first_link and canonicalize_url(urljoin(pages[0].final_url, first_link["href"])) != pages[0].final_url:
        assert len(pages) > 1 or result.navigation_stop_reasons["FETCH"] == "cycle_detected"
    return documents


def _books(documents):
    return [document.select("article.product_pod") for document in documents]


def _price(book):
    element = book.select_one(".price_color")
    match = re.search(r"[0-9.]+", element.get_text()) if element is not None else None
    return float(match.group()) if match else None


def test_books_pagination_applies_global_order_and_limit(tmp_path, run_live_query):
    plan = _plan("books_pagination.wf")
    result, pages = run_live_query(plan, tmp_path)
    products = _books(_check_navigation(plan, result, pages))
    counts = [len(items) for items in products]
    assert [page.records_extracted for page in result.page_statistics["FETCH"]] == counts
    assert result.found_count == sum(counts) > 0
    expected = []
    for items in products:
        for book in items:
            price = _price(book)
            if price is not None and 10 <= price <= 40:
                heading = book.select_one("h3 a")
                title = heading.get("title") if heading is not None else None
                expected.append({"titulo": title.strip().upper() if title is not None else None,
                                 "precio": price, "oferta": round(price * 0.90, 2)})
    expected.sort(key=lambda row: row["oferta"])
    assert result.filtered_count == len(expected)
    assert result.records == expected[:10]
    with result.output_path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        assert reader.fieldnames == ["titulo", "precio", "oferta"]
        assert [{"titulo": row["titulo"] or None, "precio": float(row["precio"]), "oferta": float(row["oferta"])}
                for row in reader] == expected[:10]


def test_books_pagination_global_aggregates_match_observed_prices(tmp_path, run_live_query):
    plan = _plan("books_pagination_statistics.wf")
    result, pages = run_live_query(plan, tmp_path)
    products = _books(_check_navigation(plan, result, pages))
    prices = [price for items in products for book in items if (price := _price(book)) is not None]
    assert prices and result.found_count == sum(map(len, products))
    assert result.filtered_count == len(prices) and result.grouped_count == result.exported_count == 1
    recorded, = json.loads(result.output_path.read_text(encoding="utf-8"))
    assert recorded["cantidad"] == len(prices)
    assert math.isclose(recorded["total"], math.fsum(prices))
    assert math.isclose(recorded["promedio"], math.fsum(prices) / len(prices))
    assert recorded["minimo"] == min(prices) and recorded["maximo"] == max(prices)
    print(f"Agregaciones Books sobre {len(prices)} precios: {recorded}")


def test_quotes_pagination_requires_explicit_origin_and_groups_authors(tmp_path, run_live_query):
    plan = _plan("quotes_pagination.wf")
    budget = NavigationBudget()
    provider = WebPageProvider(RequestsHttpClient(), budget)
    with pytest.raises(FetchucciniRuntimeError, match="origen") as blocked:
        execute_plan(plan, tmp_path, page_provider=provider)
    assert blocked.value.code == "R01" and budget.total_http_requests == 0
    assert not list(tmp_path.iterdir())

    result, pages = run_live_query(plan, tmp_path, allowed_origins=("https://quotes.toscrape.com",))
    groups = defaultdict(list)
    quotes_found = 0
    for document in _check_navigation(plan, result, pages):
        for entry in document.select(".quote"):
            quotes_found += 1
            author = entry.select_one(".author")
            quote = entry.select_one(".text")
            if author is not None and quote is not None:
                name = " ".join(author.get_text(" ", strip=True).split())
                text = " ".join(quote.get_text(" ", strip=True).split())
                groups[name].append(len(text))
    assert groups and result.found_count == quotes_found
    assert result.filtered_count == sum(map(len, groups.values()))
    expected = [
        {"autor": name, "cantidad": len(lengths), "longitud_promedio": sum(lengths) / len(lengths)}
        for name, lengths in sorted(groups.items(), key=lambda item: (-len(item[1]), item[0]))
    ]
    assert json.loads(result.output_path.read_text(encoding="utf-8")) == expected
    print(f"Quotes: {quotes_found} citas encontradas, {len(groups)} grupos de autores.")
