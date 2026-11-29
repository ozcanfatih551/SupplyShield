def compare_scenarios(baseline_score: float, alternative_score: float) -> dict:
    """Compare two modelled scenario scores; this is not a realised financial outcome."""
    return {
        "baseline_score": round(float(baseline_score), 1),
        "alternative_score": round(float(alternative_score), 1),
        "modelled_change": round(float(alternative_score - baseline_score), 1),
    }
