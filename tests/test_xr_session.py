from __future__ import annotations

from copy import deepcopy

import pandas as pd
import pytest

from pqcxr_harness.config import HarnessConfig, load_config
from pqcxr_harness.xr_session import aggregate_crypto_by_frame, simulate_xr_session


def _tiny_budget_config() -> HarnessConfig:
    config = load_config("configs/default.yaml")
    raw = deepcopy(config.raw)
    raw["workload"]["session_length_s"] = 0.3
    raw["budget_model"]["display_tracking_const_ms"] = 10.0
    raw["budget_model"]["threshold_ms"] = 20.0
    raw["xr_session"]["refresh_rates_hz"] = [10]
    raw["xr_session"]["render_time_model"]["mean_ms"] = 5.0
    raw["xr_session"]["render_time_model"]["std_ms"] = 0.0
    raw["xr_session"]["render_time_model"]["min_ms"] = 5.0
    raw["xr_session"]["render_time_model"]["max_ms"] = 5.0
    raw["xr_session"]["network_profiles"] = {
        "test_edge": {
            "rtt_ms": 4.0,
            "jitter_std_ms": 0.0,
            "min_one_way_ms": 0.0,
        }
    }
    return HarnessConfig(raw=raw, config_path=config.config_path, repo_root=config.repo_root)


def test_aggregate_crypto_by_frame_sums_message_costs() -> None:
    raw = pd.DataFrame(
        {
            "scheduled_time_s": [0.0, 0.01, 0.11, 0.29],
            "total_ns": [1_000_000, 2_000_000, 3_000_000, 4_000_000],
        }
    )

    crypto_ms, counts = aggregate_crypto_by_frame(raw, frame_count=3, refresh_rate_hz=10)

    assert crypto_ms.tolist() == [3.0, 3.0, 4.0]
    assert counts.tolist() == [2, 1, 1]


def test_simulated_budget_uses_configured_terms_and_flags_threshold() -> None:
    config = _tiny_budget_config()
    raw = pd.DataFrame(
        {
            "condition": ["pqc", "pqc", "pqc"],
            "security_level": ["L3", "L3", "L3"],
            "message_index": [0, 1, 2],
            "scheduled_time_s": [0.0, 0.1, 0.2],
            "total_ns": [1_000_000, 2_000_000, 4_000_000],
        }
    )

    trace_df, summary_df = simulate_xr_session(config, raw)

    assert trace_df["modeled_motion_to_photon_ms"].round(6).tolist() == [18.0, 19.0, 21.0]
    assert trace_df["over_budget"].tolist() == [False, False, True]
    assert summary_df.iloc[0]["over_budget_frames"] == 1
    assert summary_df.iloc[0]["over_budget_percent"] == pytest.approx(100.0 / 3.0)
