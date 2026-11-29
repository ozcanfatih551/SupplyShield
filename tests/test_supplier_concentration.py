import pandas as pd
import pytest

from supplyshield.analytics.supplier_concentration import (
    calculate_full_portfolio_hhi,
    calculate_observed_supplier_concentration,
)


def frame(shares=(60, 40)):
    return pd.DataFrame({"supplier_id": [chr(65 + i) for i in range(len(shares))],
                         "commodity": ["Potato"] * len(shares),
                         "procurement_share_pct": shares})


def test_two_supplier_observed_hhi():
    row = calculate_observed_supplier_concentration(frame()).iloc[0]
    assert row.observed_hhi == pytest.approx(5200)


def test_three_supplier_observed_hhi_and_cr_metrics():
    row = calculate_observed_supplier_concentration(frame((50, 30, 20))).iloc[0]
    assert row.observed_hhi == pytest.approx(3800)
    assert row.observed_cr1_pct == 50
    assert row.observed_cr3_pct == 100


def test_cr1_and_cr3_with_fewer_than_three_suppliers():
    row = calculate_observed_supplier_concentration(frame((35, 20))).iloc[0]
    assert row.observed_cr1_pct == 35
    assert row.observed_cr3_pct == 55
    assert "Only 2 supplier" in row.warning


def test_partial_scope_blocks_full_hhi_but_retains_observed():
    result = calculate_full_portfolio_hhi(frame((35, 20)), share_basis="quantity").iloc[0]
    assert pd.isna(result.full_portfolio_hhi)
    assert result.full_portfolio_hhi_status == "unavailable_incomplete_scope"
    assert pd.isna(result.coverage_share_pct)
    assert pd.isna(result.unallocated_share_pct)


def test_unknown_basis_blocks_full_hhi():
    result = calculate_full_portfolio_hhi(frame(), share_basis="unknown").iloc[0]
    assert pd.isna(result.full_portfolio_hhi)
    assert result.full_portfolio_hhi_status == "unavailable_basis_unverified"


def test_verified_complete_portfolio_hhi():
    result = calculate_full_portfolio_hhi(frame(), share_basis="quantity").iloc[0]
    assert result.full_portfolio_hhi == pytest.approx(5200)
    assert result.full_portfolio_hhi_status == "available"


@pytest.mark.parametrize("shares", [(-1, 101), (60, 45), (float("inf"), 0), ("x", 100), (None, 100)])
def test_invalid_shares_rejected(shares):
    with pytest.raises(ValueError):
        calculate_observed_supplier_concentration(frame(shares))


def test_missing_supplier_and_duplicate_supplier_rejected():
    data = frame((50, 50))
    data.loc[0, "supplier_id"] = None
    with pytest.raises(ValueError, match="missing"):
        calculate_observed_supplier_concentration(data)
    data = frame((50, 50))
    data.loc[1, "supplier_id"] = data.loc[0, "supplier_id"]
    with pytest.raises(ValueError, match="unique"):
        calculate_observed_supplier_concentration(data)


def test_zero_share_and_ties_are_deterministic():
    row = calculate_observed_supplier_concentration(frame((50, 50, 0))).iloc[0]
    assert row.observed_hhi == pytest.approx(5000)
    assert row.observed_cr1_pct == 50
    assert row.observed_cr3_pct == 100
    assert row.supplier_count == 3
