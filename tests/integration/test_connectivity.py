"""Network checks against external data sources (run with: pytest -m network)."""

import pytest

from quantfin.diagnostics import check_fred, check_ken_french, check_yahoo

pytestmark = pytest.mark.network


def test_yahoo_finance_reachable():
    result = check_yahoo("SPY")
    assert result.status == "PASS", result.detail


def test_ken_french_reachable():
    result = check_ken_french()
    assert result.status == "PASS", result.detail


def test_fred_api():
    result = check_fred()
    if result.status == "SKIP":
        pytest.skip(result.detail)
    assert result.status == "PASS", result.detail
