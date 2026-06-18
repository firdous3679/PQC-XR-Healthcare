from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np


def summarize_ns(samples_ns: Sequence[int]) -> dict[str, float | int]:
    if not samples_ns:
        raise ValueError("Cannot summarize an empty sample set.")
    samples_ms = np.asarray(samples_ns, dtype=np.float64) / 1_000_000.0
    mean = float(np.mean(samples_ms))
    std = float(np.std(samples_ms, ddof=1)) if samples_ms.size > 1 else 0.0
    return {
        "n": int(samples_ms.size),
        "mean_ms": mean,
        "std_ms": std,
        "cv": float(std / mean) if not math.isclose(mean, 0.0) else 0.0,
        "p50_ms": float(np.percentile(samples_ms, 50)),
        "p95_ms": float(np.percentile(samples_ms, 95)),
        "p99_ms": float(np.percentile(samples_ms, 99)),
    }

