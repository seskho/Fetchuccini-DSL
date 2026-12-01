"""Presupuestos acumulados y pausas con reloj virtual, sin esperas reales."""

import pytest

from src.runtime.errors import FetchucciniRuntimeError
from src.runtime.navigation_budget import NavigationBudget


class Clock:
    def __init__(self):
        self.now = 0
        self.waits = []

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.waits.append(seconds)
        self.now += seconds


def test_same_origin_requests_are_sequential_and_respect_additional_delay():
    clock = Clock()
    budget = NavigationBudget(clock=clock, sleeper=clock.sleep)
    budget.before_request(("https", "a.example", 443))
    budget.before_request(("https", "a.example", 443))
    budget.before_request(("https", "a.example", 443), delay=3)
    budget.before_request(("https", "b.example", 443))
    assert clock.waits == [1, 3]
    assert budget.total_http_requests == 4


def test_request_limit_prevents_the_extra_attempt_before_waiting():
    clock = Clock()
    budget = NavigationBudget(clock=clock, sleeper=clock.sleep, max_requests=1)
    budget.before_request("origin")
    with pytest.raises(FetchucciniRuntimeError) as error:
        budget.before_request("origin")
    assert error.value.code == "R10" and budget.total_http_requests == 1 and clock.waits == []


def test_local_and_http_bytes_share_one_limit_but_counters_remain_separate():
    budget = NavigationBudget(max_bytes=10)
    budget.consume_local_bytes(4)
    budget.consume_bytes(6)
    assert (budget.total_local_bytes, budget.total_downloaded_bytes, budget.total_data_bytes) == (4, 6, 10)
    with pytest.raises(FetchucciniRuntimeError, match="bytes"):
        budget.consume_bytes(1)
    assert budget.total_downloaded_bytes == 7  # El bloque ya se recibió.


def test_page_availability_does_not_count_a_document_until_processed():
    budget = NavigationBudget(max_pages=1)
    budget.check_page_available()
    assert budget.total_pages_processed == 0
    budget.consume_page()
    with pytest.raises(FetchucciniRuntimeError, match="páginas"):
        budget.check_page_available()
    assert budget.total_pages_processed == 1


def test_rows_are_shared_across_pages_and_sources_without_silent_truncation():
    budget = NavigationBudget(max_rows=5)
    budget.consume_rows(2)
    budget.consume_rows(3)
    with pytest.raises(FetchucciniRuntimeError, match="filas"):
        budget.consume_rows(1)
    assert budget.total_rows == 5


def test_global_deadline_and_impossible_pause_fail_before_an_attempt():
    clock = Clock()
    budget = NavigationBudget(clock=clock, sleeper=clock.sleep, total_timeout=5)
    budget.before_request("origin")
    with pytest.raises(FetchucciniRuntimeError, match="pausa"):
        budget.before_request("origin", delay=5)
    assert budget.total_http_requests == 1 and clock.waits == []
    clock.now = 5
    with pytest.raises(FetchucciniRuntimeError, match="plazo global"):
        budget.check_deadline()


def test_local_pages_rows_and_data_do_not_inherit_the_web_only_deadline():
    clock = Clock()
    budget = NavigationBudget(clock=clock, sleeper=clock.sleep)
    clock.now = 121
    budget.consume_page()
    budget.consume_rows(1)
    budget.consume_local_bytes(10)
    assert budget.total_pages_processed == budget.total_rows == 1 and budget.total_local_bytes == 10
    with pytest.raises(FetchucciniRuntimeError, match="plazo global"):
        budget.before_request("origin")


@pytest.mark.parametrize("options", [{"max_pages": 51}, {"max_requests": 101}, {"max_rows": 100001},
                                      {"max_bytes": 50 * 1024 * 1024 + 1}, {"total_timeout": 121},
                                      {"min_interval": 0}, {"max_pages": True}])
def test_configuration_cannot_weaken_global_default_limits(options):
    with pytest.raises(ValueError):
        NavigationBudget(**options)


@pytest.mark.parametrize("method", ["consume_bytes", "consume_local_bytes", "consume_rows"])
@pytest.mark.parametrize("amount", [-1, True, 1.5])
def test_accounting_requires_nonnegative_integer_counts(method, amount):
    with pytest.raises(ValueError):
        getattr(NavigationBudget(), method)(amount)
