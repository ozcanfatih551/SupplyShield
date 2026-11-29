import pandas as pd
import pytest

from supplyshield.analytics.procurement_data_quality import summarize_procurement_shares


def sample():
    return pd.DataFrame(
        [
            {"supplier_id": "A", "commodity": "Potato", "procurement_share_pct": 35},
            {"supplier_id": "B", "commodity": "Potato", "procurement_share_pct": 20},
            {"supplier_id": "C", "commodity": "Lettuce", "procurement_share_pct": 30},
            {"supplier_id": "D", "commodity": "Lettuce", "procurement_share_pct": 25},
        ]
    )


def test_partial_shares_are_reported_without_imputation():
    result = summarize_procurement_shares(sample()).set_index("commodity")

    assert result.loc["Potato", "recorded_share_total_pct"] == pytest.approx(55)
    assert result.loc["Lettuce", "recorded_share_total_pct"] == pytest.approx(55)
    assert pd.isna(result.loc["Potato", "coverage_share_pct"])
    assert pd.isna(result.loc["Potato", "unallocated_share_pct"])
    assert result.loc["Potato", "coverage_status"] == "scope_and_basis_unresolved"
    assert not result["concentration_eligible"].any()


def test_complete_shares_still_need_declared_basis():
    data = sample().iloc[:2].copy()
    data["procurement_share_pct"] = [60, 40]

    result = summarize_procurement_shares(data).iloc[0]

    assert result["recorded_share_total_pct"] == pytest.approx(100)
    assert result["coverage_status"] == "basis_unverified"
    assert pd.isna(result["coverage_share_pct"])
    assert not result["concentration_eligible"]


def test_declared_basis_allows_full_coverage_status():
    data = sample().iloc[:2].copy()
    data["procurement_share_pct"] = [60, 40]

    result = summarize_procurement_shares(data, share_basis="quantity").iloc[0]

    assert result["coverage_share_pct"] == pytest.approx(100)
    assert result["unallocated_share_pct"] == pytest.approx(0)
    assert result["coverage_status"] == "complete"
    assert result["concentration_eligible"]


@pytest.mark.parametrize("bad_share", [-1, 100.1, float("inf"), None, "abc"])
def test_invalid_share_values_are_rejected(bad_share):
    data = sample()
    # Keep pandas from raising during assignment; production validation must
    # receive the invalid value and be the code that rejects it.
    data["procurement_share_pct"] = data["procurement_share_pct"].astype(object)
    data.loc[0, "procurement_share_pct"] = bad_share

    with pytest.raises(ValueError, match="procurement_share_pct"):
        summarize_procurement_shares(data)


@pytest.mark.parametrize("share", [0, 100])
def test_valid_share_boundaries_are_accepted(share):
    data = sample().iloc[:1].copy()
    data["procurement_share_pct"] = share

    result = summarize_procurement_shares(data).iloc[0]

    assert result["recorded_share_total_pct"] == pytest.approx(share)


def test_overallocated_commodity_is_rejected():
    data = sample().iloc[:2].copy()
    data["procurement_share_pct"] = [60, 45]

    with pytest.raises(ValueError, match="exceed 100%"):
        summarize_procurement_shares(data, share_basis="spend")


def test_duplicate_supplier_in_commodity_is_rejected():
    data = sample()
    data.loc[1, "supplier_id"] = data.loc[0, "supplier_id"]

    with pytest.raises(ValueError, match="unique"):
        summarize_procurement_shares(data)


def test_invalid_basis_is_rejected():
    with pytest.raises(ValueError, match="share_basis"):
        summarize_procurement_shares(sample(), share_basis="estimated")
