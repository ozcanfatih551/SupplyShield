"""Data-quality checks for supplier procurement shares."""

from collections.abc import Mapping

import numpy as np
import pandas as pd

SHARE_BASIS_VALUES = {"quantity", "spend", "other", "unknown"}
REQUIRED_COLUMNS = {"supplier_id", "commodity", "procurement_share_pct"}


def summarize_procurement_shares(
    suppliers: pd.DataFrame,
    share_basis: str | Mapping[str, str] = "unknown",
    tolerance_pct: float = 0.01,
) -> pd.DataFrame:
    """Summarize recorded shares without imputing missing supplier allocation.

    ``coverage_share_pct`` and ``unallocated_share_pct`` remain missing until
    the measurement basis is declared as quantity, spend, or other. No HHI is
    calculated here; incomplete or unverified shares are not a full-portfolio
    concentration input.
    """
    missing_columns = REQUIRED_COLUMNS.difference(suppliers.columns)
    if missing_columns:
        raise ValueError(f"Missing procurement share columns: {sorted(missing_columns)}")
    if not np.isfinite(tolerance_pct) or tolerance_pct < 0:
        raise ValueError("tolerance_pct must be finite and non-negative.")

    data = suppliers[list(REQUIRED_COLUMNS)].copy()
    if data[["supplier_id", "commodity"]].isna().any().any():
        raise ValueError("supplier_id and commodity cannot be missing.")
    if data["supplier_id"].astype(str).str.strip().eq("").any() or data["commodity"].astype(str).str.strip().eq("").any():
        raise ValueError("supplier_id and commodity cannot be blank.")
    if data.duplicated(["commodity", "supplier_id"]).any():
        raise ValueError("Supplier IDs must be unique within each commodity.")

    try:
        shares = pd.to_numeric(data["procurement_share_pct"], errors="raise").astype(float)
    except (TypeError, ValueError) as exc:
        raise ValueError("procurement_share_pct values must be numeric and non-missing.") from exc
    if not np.isfinite(shares.to_numpy()).all():
        raise ValueError("procurement_share_pct values must be finite and non-missing.")
    if ((shares < 0) | (shares > 100)).any():
        raise ValueError("procurement_share_pct values must be between 0 and 100.")
    data["procurement_share_pct"] = shares

    def basis_for(commodity: str) -> str:
        basis = share_basis.get(commodity, "unknown") if isinstance(share_basis, Mapping) else share_basis
        if not isinstance(basis, str) or basis not in SHARE_BASIS_VALUES:
            raise ValueError(
                f"share_basis for {commodity!r} must be one of {sorted(SHARE_BASIS_VALUES)}."
            )
        return basis

    summaries = []
    for commodity, group in data.groupby("commodity", sort=True):
        recorded_total = float(group["procurement_share_pct"].sum())
        if recorded_total > 100 + tolerance_pct:
            raise ValueError(f"Recorded procurement shares exceed 100% for {commodity!r}.")
        basis = basis_for(str(commodity))
        full_sum = abs(recorded_total - 100) <= tolerance_pct
        basis_verified = basis != "unknown"
        summaries.append(
            {
                "commodity": commodity,
                "recorded_share_total_pct": recorded_total,
                "share_basis": basis,
                "coverage_share_pct": recorded_total if full_sum and basis_verified else np.nan,
                "unallocated_share_pct": 0.0 if full_sum and basis_verified else np.nan,
                "coverage_status": (
                    "complete" if full_sum and basis_verified
                    else "basis_unverified" if full_sum
                    else "partial_scope_unresolved" if basis_verified
                    else "scope_and_basis_unresolved"
                ),
                "concentration_eligible": bool(full_sum and basis_verified),
            }
        )
    return pd.DataFrame(summaries)
