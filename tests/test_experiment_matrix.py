from __future__ import annotations

from copy import deepcopy

import pandas as pd

from pqcxr_harness.config import HarnessConfig, load_config
from pqcxr_harness.experiment_matrix import simulate_experiment_matrix
from pqcxr_harness.run import RunContext


def _matrix_test_config(tmp_path) -> tuple[HarnessConfig, RunContext]:
    config = load_config("configs/default.yaml")
    raw = deepcopy(config.raw)
    raw["workload"]["session_length_s"] = 0.2
    raw["experiment_matrix"]["sessions_per_cell"] = 30
    raw["experiment_matrix"]["refresh_rates_hz"] = [10]
    raw["experiment_matrix"]["write_raw_frame_traces"] = False
    raw["experiment_matrix"]["render_time_model"]["mean_ms"] = 5.0
    raw["experiment_matrix"]["render_time_model"]["std_ms"] = 0.0
    raw["experiment_matrix"]["render_time_model"]["min_ms"] = 5.0
    raw["experiment_matrix"]["render_time_model"]["max_ms"] = 5.0
    raw["experiment_matrix"]["network_profiles"] = {
        "unit_edge": {"rtt_ms": 4.0, "jitter_std_ms": 0.0, "min_one_way_ms": 0.0}
    }
    test_config = HarnessConfig(raw=raw, config_path=config.config_path, repo_root=config.repo_root)
    run_dir = tmp_path / "matrix-run"
    run_dir.mkdir()
    return test_config, RunContext("test-matrix", run_dir, run_dir / "run.jsonl")


def test_matrix_runner_records_coverage_and_session_seeds(tmp_path) -> None:
    config, run_context = _matrix_test_config(tmp_path)
    crypto_raw = pd.DataFrame(
        {
            "condition": ["pqc", "pqc"],
            "security_level": ["L3", "L3"],
            "message_index": [0, 1],
            "scheduled_time_s": [0.0, 0.1],
            "payload_bytes": [64, 64],
            "total_ns": [1_000_000, 2_000_000],
        }
    )

    session_df, aggregate_df, coverage_df, raw_path = simulate_experiment_matrix(config, run_context, crypto_raw)

    assert raw_path is None
    assert len(session_df) == 30
    assert session_df["session_seed"].nunique() == 30
    assert len(aggregate_df) == 1
    assert len(coverage_df) == 1
    assert coverage_df.iloc[0]["sessions"] == 30
    assert coverage_df.iloc[0]["total_frames"] == 60
    assert coverage_df.iloc[0]["total_messages"] == 60
    assert aggregate_df.iloc[0]["frame_count"] == 60

