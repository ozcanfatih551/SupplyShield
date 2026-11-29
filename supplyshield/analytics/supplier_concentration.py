"""Supplier concentration metrics with explicit portfolio coverage semantics."""

from collections.abc import Mapping

import pandas as pd

from supplyshield.analytics.procurement_data_quality import summarize_procurement_shares


def calculate_observed_supplier_concentration(
    suppliers: pd.DataFrame, tolerance_pct: float = 0.01
) -> pd.DataFrame:
    """Calculate concentration among recorded suppliers, without rescaling shares.

    HHI uses percentage points (0..10,000 for a complete portfolio); CR1/CR3
    are also returned in percentage points. These observed metrics do not
    describe unrecorded suppliers or the full portfolio.
    """
    quality = summarize_procurement_shares(suppliers, tolerance_pct=tolerance_pct)
    data = suppliers[["supplier_id", "commodity", "procurement_share_pct"]].copy()
    data["procurement_share_pct"] = pd.to_numeric(data["procurement_share_pct"]).astype(float)
    rows = []
    for commodity, group in data.groupby("commodity", sort=True):
        ordered = group.sort_values(
            ["procurement_share_pct", "supplier_id"], ascending=[False, True], kind="mergesort"
        )
        shares = ordered["procurement_share_pct"]
        supplier_count = len(ordered)
        rows.append({
            "commodity": commodity,
            "supplier_count": supplier_count,
            "recorded_share_total_pct": float(shares.sum()),
            "observed_hhi": float((shares ** 2).sum()),
            "observed_cr1_pct": float(shares.iloc[0]),
            "observed_cr3_pct": float(shares.iloc[:3].sum()),
            "observed_supplier_concentration_status": "observed_only",
            "warning": (
                f"Only {supplier_count} supplier(s) recorded; CR3 sums the available suppliers."
                if supplier_count < 3 else "Recorded suppliers only; portfolio coverage is not implied."
            ),
        })
    result = pd.DataFrame(rows)
    return result.merge(quality[["commodity", "coverage_status", "concentration_eligible"]],
                        on="commodity", how="left", validate="one_to_one")


def calculate_full_portfolio_hhi(
    suppliers: pd.DataFrame,
    share_basis: str | Mapping[str, str] = "unknown",
    tolerance_pct: float = 0.01,
) -> pd.DataFrame:
    """Return full-portfolio HHI only when coverage and share basis are verified."""
    quality = summarize_procurement_shares(
        suppliers, share_basis=share_basis, tolerance_pct=tolerance_pct
    )
    data = suppliers[["supplier_id", "commodity", "procurement_share_pct"]].copy()
    data["procurement_share_pct"] = pd.to_numeric(data["procurement_share_pct"]).astype(float)
    hhi = data.assign(_square=data["procurement_share_pct"] ** 2).groupby("commodity", sort=True)["_square"].sum()
    result = quality.copy()
    result["full_portfolio_hhi"] = result["commodity"].map(hhi)
    result["full_portfolio_hhi"] = result["full_portfolio_hhi"].where(result["concentration_eligible"])
    result["full_portfolio_hhi_status"] = result["coverage_status"].map(
        {"complete": "available", "basis_unverified": "unavailable_basis_unverified",
         "partial_scope_unresolved": "unavailable_incomplete_scope",
         "scope_and_basis_unresolved": "unavailable_scope_and_basis_unresolved"}
    )
    result["warning"] = result["full_portfolio_hhi_status"].map(
        {"available": "Full portfolio HHI is calculated from verified complete shares.",
         "unavailable_basis_unverified": "Full portfolio HHI unavailable: share basis is unknown.",
         "unavailable_incomplete_scope": "Full portfolio HHI unavailable: recorded shares do not cover 100%.",
         "unavailable_scope_and_basis_unresolved": "Full portfolio HHI unavailable: scope and share basis are unverified."}
    )
    return result
