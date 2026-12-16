"""Check how strongly supplier scores and rankings depend on the chosen weights."""

import numpy as np
import pandas as pd

from supplyshield.analytics.risk_engine import DEFAULT_WEIGHTS, calculate_supplier_risk


def build_weight_scenarios(shift: float = 0.10) -> dict[str, dict[str, float]]:
    """Return the default weights plus each weight moved up and down by ``shift``.

    The other weights are rescaled proportionally so every scenario sums to 1.
    """
    lowest = min(DEFAULT_WEIGHTS.values())
    if not np.isfinite(shift) or not 0 < shift <= lowest:
        raise ValueError(f"shift must be greater than 0 and at most {lowest}.")
    scenarios = {"default": DEFAULT_WEIGHTS.copy()}
    for target, original in DEFAULT_WEIGHTS.items():
        for sign, label in ((1, "up"), (-1, "down")):
            changed = original + sign * shift
            rescale = (1 - changed) / (1 - original)
            scenarios[f"{target}_{label}"] = {
                name: changed if name == target else weight * rescale
                for name, weight in DEFAULT_WEIGHTS.items()
            }
    return scenarios


def calculate_weight_sensitivity(suppliers: pd.DataFrame, shift: float = 0.10) -> pd.DataFrame:
    """Summarize score, rank and level ranges across all weight scenarios.

    Rank 1 is the highest risk. Suppliers with equal scores share a rank.
    """
    if "supplier_id" not in suppliers.columns:
        raise ValueError("Missing sensitivity column: supplier_id")
    if suppliers["supplier_id"].isna().any() or suppliers["supplier_id"].duplicated().any():
        raise ValueError("supplier_id values must be present and unique.")
    runs = []
    for name, weights in build_weight_scenarios(shift).items():
        scored = calculate_supplier_risk(suppliers, weights)[
            ["supplier_id", "risk_score", "risk_level"]
        ]
        scored["scenario"] = name
        scored["rank"] = scored["risk_score"].rank(method="min", ascending=False).astype(int)
        runs.append(scored)
    all_runs = pd.concat(runs, ignore_index=True)
    ranges = all_runs.groupby("supplier_id", sort=False).agg(
        lowest_score=("risk_score", "min"),
        highest_score=("risk_score", "max"),
        lowest_risk_rank=("rank", "max"),
        highest_risk_rank=("rank", "min"),
        levels=("risk_level", "nunique"),
    )
    default = all_runs.loc[all_runs["scenario"].eq("default")].set_index("supplier_id")
    result = default[["risk_score", "rank", "risk_level"]].join(ranges)
    result["level_is_stable"] = result.pop("levels").eq(1)
    return result.sort_values("rank", kind="mergesort").reset_index()
