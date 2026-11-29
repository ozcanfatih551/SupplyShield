import numpy as np
import pandas as pd

DEFAULT_WEIGHTS = {
    "climate_score": 0.35,
    "concentration_score": 0.25,
    "lead_time_score": 0.20,
    "substitution_difficulty_score": 0.20,
}

def calculate_supplier_risk(suppliers: pd.DataFrame, weights: dict | None = None) -> pd.DataFrame:
    """Calculate an illustrative, transparent 0–100 supplier risk score."""
    weights = DEFAULT_WEIGHTS.copy() if weights is None else weights
    if set(weights) != set(DEFAULT_WEIGHTS):
        raise ValueError(f"Weights must include exactly: {sorted(DEFAULT_WEIGHTS)}")
    try:
        weight_values = np.asarray(list(weights.values()), dtype=float)
    except (TypeError, ValueError) as exc:
        raise ValueError("Risk weights must be finite numeric values.") from exc
    if not np.isfinite(weight_values).all() or (weight_values < 0).any():
        raise ValueError("Risk weights must be finite and non-negative.")
    if not np.isclose(weight_values.sum(), 1.0):
        raise ValueError("Risk weights must sum to 1.0.")
    missing = set(DEFAULT_WEIGHTS).difference(suppliers.columns)
    if missing:
        raise ValueError(f"Missing risk columns: {sorted(missing)}")
    result = suppliers.copy()
    try:
        components = result[list(DEFAULT_WEIGHTS)].astype(float)
    except (TypeError, ValueError) as exc:
        raise ValueError("Risk component scores must be numeric.") from exc
    values = components.to_numpy()
    if not np.isfinite(values).all():
        raise ValueError("Risk component scores must be finite and cannot be missing.")
    if ((components < 0) | (components > 100)).any().any():
        raise ValueError("Risk component scores must be between 0 and 100.")
    result["risk_score"] = sum(result[col] * weights[col] for col in DEFAULT_WEIGHTS).round(1)
    result["risk_level"] = pd.cut(
        result["risk_score"], bins=[-0.01, 29.99, 49.99, 74.99, 100],
        labels=["Low", "Medium", "High", "Critical"]
    ).astype(str)
    return result
