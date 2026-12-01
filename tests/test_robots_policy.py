"""Política robots pura: grupos, especificidad, patrones y pausas adicionales."""

import pytest

from src.runtime.errors import FetchucciniRuntimeError
from src.runtime.robots_policy import RobotsPolicy


def test_exact_agent_groups_are_case_insensitive_merged_and_override_wildcard():
    policy = RobotsPolicy.parse("""User-agent: *
Disallow: /
User-agent: fetchuccini
Disallow: /private
User-agent: FETCHUCCINI
Disallow: /other
""")
    assert policy.allows("https://example.com/public")
    assert not policy.allows("https://example.com/private/x")
    assert not policy.allows("https://example.com/other")


def test_unmatched_agent_uses_wildcard_and_otherwise_has_no_rules():
    policy = RobotsPolicy.parse("User-agent: OtherBot\nDisallow: /\nUser-agent: *\nDisallow: /secret")
    assert policy.allows("https://example.com/public") and not policy.allows("https://example.com/secret")
    assert RobotsPolicy.parse("User-agent: OtherBot\nDisallow: /").allows("https://example.com/secret")


def test_longest_match_wins_and_allow_wins_equal_specificity():
    policy = RobotsPolicy.parse("User-agent: *\nDisallow: /a\nAllow: /a/public\nDisallow: /a/public/private\nAllow: /same\nDisallow: /same")
    assert not policy.allows("https://example.com/a/other")
    assert policy.allows("https://example.com/a/public/x")
    assert not policy.allows("https://example.com/a/public/private/x")
    assert policy.allows("https://example.com/same")


@pytest.mark.parametrize("url,allowed", [("/x/file.pdf", False), ("/x/file.pdf?download=1", True),
                                       ("/a/private/end", False), ("/a/end", False), ("/public", True)])
def test_wildcard_and_end_anchor_are_literal_path_aware(url, allowed):
    policy = RobotsPolicy.parse("User-agent: *\nDisallow: /*.pdf$\nDisallow: /a/*end$")
    assert policy.allows("https://example.com" + url) is allowed


def test_percent_encoded_unreserved_unicode_and_literal_special_characters():
    policy = RobotsPolicy.parse("User-agent: *\nDisallow: /área\nDisallow: /abc\nDisallow: /literal%2A.html\nDisallow: /price%24")
    for path in ["/%C3%A1rea", "/%61bc", "/literal*.html", "/price$"]:
        assert not policy.allows("https://example.com" + path)


def test_crawl_delay_and_request_rate_choose_the_most_restrictive_recognized_interval():
    policy = RobotsPolicy.parse("User-agent: Fetchuccini\nCrawl-delay: 2.5\nRequest-rate: 1/5\nDisallow:")
    assert policy.minimum_interval == 5 and policy.allows("https://example.com/")


@pytest.mark.parametrize("content", ["not a robots policy", "<html>forbidden</html>", "User-agent: *\nCrawl-delay: NaN",
                                          "User-agent: *\nCrawl-delay: -1", "User-agent: *\nRequest-rate: 0/1",
                                          "User-agent: *\nDisallow: /bad%XX", "User-agent: *\nDisallow: /bad$middle",
                                          "User-agent: *\nUnknown-rule: anything", "\x00"])
def test_uninterpretable_policy_is_conservatively_denied(content):
    with pytest.raises(FetchucciniRuntimeError) as error:
        RobotsPolicy.parse(content)
    assert error.value.code == "R01"


def test_sitemap_does_not_navigate_or_terminate_a_group():
    policy = RobotsPolicy.parse("User-agent: *\nSitemap: https://other.example/map.xml\nDisallow: /secret")
    assert not policy.allows("https://example.com/secret")


def test_repeated_wildcards_match_without_regex_backtracking():
    policy = RobotsPolicy.parse("User-agent: *\nDisallow: /" + "a*" * 100 + "z$")
    assert policy.allows("https://example.com/" + "a" * 5000 + "x")
