"""Use calculated climate exposure as the climate input of the risk score."""

import pandas as pd


def apply_climate_exposure(
    suppliers: pd.DataFrame, exposure_scores: pd.DataFrame
) -> tuple[pd.DataFrame, list[str]]:
    """Replace the synthetic ``climate_score`` with calculated exposure scores.

    Returns the suppliers that have a usable exposure score, plus the IDs of
    those that do not. Missing exposure is never filled with the synthetic value.
    The original value is kept in ``synthetic_climate_score``.
    """
    missing = {"supplier_id", "climate_score"}.difference(suppliers.columns)
    if missing:
        raise ValueError(f"Missing supplier columns: {sorted(missing)}")
    missing = {"supplier_id", "climate_exposure_score", "score_status"}.difference(
        exposure_scores.columns
    )
    if missing:
        raise ValueError(f"Missing climate exposure columns: {sorted(missing)}")
    if suppliers["supplier_id"].duplicated().any() or exposure_scores["supplier_id"].duplicated().any():
        raise ValueError("supplier_id values must be unique.")

    usable = exposure_scores.loc[
        exposure_scores["score_status"].eq("provisional")
        & exposure_scores["climate_exposure_score"].between(0, 100)
    ].set_index("supplier_id")["climate_exposure_score"]
    result = suppliers.rename(columns={"climate_score": "synthetic_climate_score"})
    result["climate_score"] = result["supplier_id"].map(usable).astype(float)
    unavailable = result.loc[result["climate_score"].isna(), "supplier_id"].tolist()
    return result.dropna(subset=["climate_score"]).reset_index(drop=True), unavailable
