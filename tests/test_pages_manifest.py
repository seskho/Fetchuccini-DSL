"""Manifiestos locales estrictos, entradas confinadas y lectura sin red."""

import json
import os
from pathlib import Path
import stat
from types import SimpleNamespace

import pytest

from src.runtime.errors import FetchucciniRuntimeError
from src.runtime.pages_manifest import (
    MAX_HTML_BYTES, MAX_MANIFEST_BYTES, MAX_MANIFEST_PAGES, ManifestPageProvider,
    _read_regular_file, load_pages_manifest,
)


URL = "https://example.com/catalogo/page-1.html"


def manifest(tmp_path, pages=None, *, payload=None):
    if pages is None:
        (tmp_path / "página uno.html").write_text('<h1>Catálogo á</h1>', encoding="utf-8")
        pages = {URL: "página uno.html"}
    file = tmp_path / "manifest.json"
    file.write_text(payload if payload is not None else json.dumps({"manifest_version": 1, "pages": pages}), encoding="utf-8")
    return file


def fail(path):
    with pytest.raises(FetchucciniRuntimeError) as caught:
        load_pages_manifest(path)
    assert caught.value.code == "R11" and caught.value.phase == "runtime"
    return caught.value


def test_valid_manifest_exposes_all_inputs_and_reports_zero_http(tmp_path):
    file = manifest(tmp_path)
    provider = load_pages_manifest(file)
    assert isinstance(provider, ManifestPageProvider) and provider.is_local
    assert provider.manifest_path == file.resolve()
    assert provider.paths == ((tmp_path / "página uno.html").resolve(),)
    assert provider.input_paths == (file.resolve(), *provider.paths)
    provider.validate_initial_urls([URL])
    document = provider.fetch_document(URL)
    assert document.requested_url == document.final_url == URL
    assert document.html == '<h1>Catálogo á</h1>'
    assert document.request_count == 0
    assert document.byte_count == len((tmp_path / "página uno.html").read_bytes())


def test_nested_paths_spaces_unicode_and_multiple_sources(tmp_path):
    (tmp_path / "catálogo con espacios").mkdir()
    (tmp_path / "catálogo con espacios" / "página.html").write_text('<p>Uno</p>', encoding="utf-8")
    (tmp_path / "stock.html").write_text('<p>Dos</p>', encoding="utf-8")
    pages = {URL: "catálogo con espacios/página.html", "https://other.example/stock": "stock.html"}
    provider = load_pages_manifest(manifest(tmp_path, pages))
    provider.validate_initial_urls(list(pages))
    assert len(provider.paths) == 2
    assert provider.fetch_page("https://other.example/stock").html == '<p>Dos</p>'


@pytest.mark.parametrize("root", [None, [], 1, True, "texto", {}, {"manifest_version": 1},
                                  {"manifest_version": 1, "pages": {}, "extra": True}])
def test_exact_manifest_root_schema(root, tmp_path):
    fail(manifest(tmp_path, {}, payload=json.dumps(root)))


@pytest.mark.parametrize("version", [0, 2, 99, True, 1.0, "1", None])
def test_manifest_version_is_exact_integer_one(version, tmp_path):
    fail(manifest(tmp_path, {}, payload=json.dumps({"manifest_version": version, "pages": {URL: "p.html"}})))


@pytest.mark.parametrize("pages", [[], None, True, "p.html", {}, {URL: None}, {URL: 1}])
def test_pages_mapping_and_paths_have_correct_types(pages, tmp_path):
    fail(manifest(tmp_path, {}, payload=json.dumps({"manifest_version": 1, "pages": pages})))


@pytest.mark.parametrize("payload", [
    '{', '{"manifest_version":1,"manifest_version":1,"pages":{}}',
    '{"manifest_version":1,"pages":{"https://example.com/":"a.html","https://example.com/":"b.html"}}',
    '{"manifest_version":NaN,"pages":{}}', '["x"]',
    '{"manifest_version":1,"pages":{"\\ud800":"x.html"}}',
])
def test_malformed_duplicate_and_nonstandard_json_is_controlled(payload, tmp_path):
    fail(manifest(tmp_path, {}, payload=payload))


@pytest.mark.parametrize("url", ["", "file:///secret", "ftp://example.com/", "javascript:alert(1)",
                                "https://", "https://user:secret@example.com/", "https://example.com/a\n"])
def test_invalid_urls_never_enable_fallback_network(url, tmp_path):
    fail(manifest(tmp_path, {url: "page.html"}))


@pytest.mark.parametrize("relative", ["", "/fuera.html", "../fuera.html", "sub/../../fuera.html",
                                     r"..\fuera.html", r"C:\fuera.html", r"C:fuera.html", r"\\host\share\p.html",
                                     "sub//p.html", "./p.html", "CON.html", "p.html:secreto",
                                     "p.html ", "p\x00.html", "p\n.html"])
def test_paths_are_relative_confined_and_portable(relative, tmp_path):
    fail(manifest(tmp_path, {URL: relative}))


def test_equivalent_url_identities_are_rejected(tmp_path):
    file = manifest(tmp_path)
    document = json.loads(file.read_text())
    document["pages"]["https://EXAMPLE.com:443/catalogo/page-1.html#otra"] = "página uno.html"
    file.write_text(json.dumps(document), encoding="utf-8")
    assert "normalizada" in fail(file).message


def test_query_parameter_order_is_preserved_in_identity(tmp_path):
    manifest(tmp_path)
    pages = {"https://example.com/?a=1&b=2": "página uno.html",
             "https://example.com/?b=2&a=1": "página uno.html"}
    provider = load_pages_manifest(manifest(tmp_path, pages))
    assert len(provider.urls) == 2
    assert provider.fetch_document("https://example.com/?b=2&a=1").final_url.endswith("?b=2&a=1")


def test_missing_initial_or_following_page_is_r11_without_network(tmp_path):
    provider = load_pages_manifest(manifest(tmp_path))
    for operation in [lambda: provider.validate_initial_urls(["https://example.com/ausente"]),
                      lambda: provider.fetch_document("https://example.com/ausente")]:
        with pytest.raises(FetchucciniRuntimeError) as caught:
            operation()
        assert caught.value.code == "R11"


def test_missing_html_or_directory_is_rejected_before_execution(tmp_path):
    fail(manifest(tmp_path, {URL: "missing.html"}))
    (tmp_path / "directorio").mkdir()
    fail(manifest(tmp_path, {URL: "directorio"}))


def test_all_registered_html_are_validated_even_if_not_initial(tmp_path):
    manifest(tmp_path)
    (tmp_path / "bad.html").write_bytes(b'\xff\xfe\x00')
    fail(manifest(tmp_path, {URL: "página uno.html", "https://example.com/otra": "bad.html"}))


def test_manifest_and_html_have_independent_size_bounds(tmp_path):
    file = manifest(tmp_path)
    file.write_bytes(b' ' * (MAX_MANIFEST_BYTES + 1))
    fail(file)
    huge = tmp_path / "huge.html"
    with huge.open("wb") as stream:
        stream.truncate(MAX_HTML_BYTES + 1)
    fail(manifest(tmp_path, {URL: "huge.html"}))


def test_manifest_entry_budget_is_bounded_before_file_reads(tmp_path):
    pages = {f"https://example.com/{i}": "p.html" for i in range(MAX_MANIFEST_PAGES + 1)}
    assert "100" in fail(manifest(tmp_path, pages)).message


def test_file_growth_is_detected_by_the_effective_read_limit():
    class GrowingFile:
        def stat(self):
            return SimpleNamespace(st_mode=stat.S_IFREG, st_size=1)
        def open(self, mode):
            from io import BytesIO
            return BytesIO(b'12345')
    with pytest.raises(FetchucciniRuntimeError, match="R11"):
        _read_regular_file(GrowingFile(), 4, "la entrada")


def test_special_file_is_rejected_before_opening():
    class SpecialFile:
        def stat(self):
            return SimpleNamespace(st_mode=stat.S_IFIFO, st_size=0)
        def open(self, mode):
            raise AssertionError("No debe abrir un archivo especial")
    with pytest.raises(FetchucciniRuntimeError, match="R11"):
        _read_regular_file(SpecialFile(), 100, "la entrada")


def test_junction_or_symlink_outside_authorized_manifest_directory_is_rejected(tmp_path):
    root = tmp_path / "fixture"
    root.mkdir()
    outside = tmp_path / "fuera"
    outside.mkdir()
    (outside / "p.html").write_text('<p>Fuera</p>', encoding="utf-8")
    if os.name == "nt":
        import _winapi
        _winapi.CreateJunction(str(outside), str(root / "escape"))
    else:
        (root / "escape").symlink_to(outside, target_is_directory=True)
    fail(manifest(root, {URL: "escape/p.html"}))


def test_replacing_a_validated_html_does_not_bypass_revalidation(tmp_path):
    file = manifest(tmp_path)
    provider = load_pages_manifest(file)
    page = provider.paths[0]
    page.write_bytes(b'\xff')
    with pytest.raises(FetchucciniRuntimeError, match="R11"):
        provider.fetch_page(URL)


def test_hardlinked_html_paths_are_exposed_for_caller_collision_checks(tmp_path):
    file = manifest(tmp_path)
    original = tmp_path / "página uno.html"
    alias = tmp_path / "alias.html"
    os.link(original, alias)
    provider = load_pages_manifest(manifest(tmp_path, {URL: "alias.html"}))
    assert provider.paths[0].samefile(original)


def test_deep_json_and_invalid_utf8_produce_r11_without_tracebacks(tmp_path):
    fail(manifest(tmp_path, {}, payload='[' * 1000 + '0' + ']' * 1000))
    file = manifest(tmp_path)
    file.write_bytes(b'\xff')
    fail(file)
