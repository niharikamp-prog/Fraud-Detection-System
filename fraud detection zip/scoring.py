"""Fuse module scores into one fraud-risk verdict."""

WEIGHTS = {"visual": 0.35, "fields": 0.35, "metadata": 0.30}


def fuse(scores):
    present = {k: v for k, v in scores.items() if v is not None}
    wsum = sum(WEIGHTS[k] for k in present)
    base = sum(WEIGHTS[k] * v for k, v in present.items()) / wsum if wsum else 0
    final = max(base, 0.8 * max(present.values(), default=0))  # one strong signal is enough
    final = round(min(100, final), 1)
    verdict = "LOW RISK (likely genuine)" if final < 30 else "MEDIUM RISK (manual review)" if final < 60 else "HIGH RISK (likely tampered)"
    return final, verdict
