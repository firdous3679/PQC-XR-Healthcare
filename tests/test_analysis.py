from __future__ import annotations

import pytest
import pandas as pd

from pqcxr_harness.analysis import (
    build_crypto_overhead_data,
    build_latency_tail_data,
    build_master_results_table,
    build_over_budget_heatmap_data,
    build_payload_byte_overhead_data,
)


def _phase5_inputs() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    handshake = pd.DataFrame(
        {
            "condition": ["classical", "pqc"],
            "security_level": ["L3", "L3"],
            "n": [1000, 1000],
            "p50_ms": [0.5, 0.2],
            "p95_ms": [0.7, 0.4],
            "p99_ms": [0.8, 0.5],
            "handshake_bytes": [128, 5581],
        }
    )
    per_message = pd.DataFrame(
        {
            "condition": ["classical", "pqc"],
            "security_level": ["L3", "L3"],
            "roundtrip_n": [10, 10],
            "roundtrip_p50_ms": [0.001, 0.002],
            "roundtrip_p95_ms": [0.003, 0.004],
            "roundtrip_p99_ms": [0.005, 0.006],
            "overhead_bytes_per_message": [28.0, 28.0],
            "payload_bytes": [1000, 1000],
            "total_overhead_bytes": [280, 280],
            "transmitted_bytes": [1280, 1280],
        }
    )
    matrix = pd.DataFrame(
        {
            "condition": ["classical", "pqc"],
            "security_level": ["L3", "L3"],
            "refresh_rate_hz": [90, 90],
            "network_profile": ["edge", "edge"],
            "sessions": [30, 30],
            "frame_count": [300, 300],
            "crypto_overhead_p50_ms": [0.001, 0.002],
            "crypto_overhead_p95_ms": [0.003, 0.004],
            "crypto_overhead_p99_ms": [0.005, 0.006],
            "modeled_mtp_p50_ms": [19.9, 20.1],
            "modeled_mtp_p95_ms": [22.0, 22.2],
            "modeled_mtp_p99_ms": [23.0, 23.2],
            "over_budget_percent": [49.0, 51.0],
            "threshold_ms": [20.0, 20.0],
            "verdict": ["over_20ms", "over_20ms"],
        }
    )
    return handshake, per_message, matrix


def test_master_results_table_joins_required_phase_outputs() -> None:
    handshake, per_message, matrix = _phase5_inputs()

    master = build_master_results_table(handshake, per_message, matrix)

    assert len(master) == 2
    assert master.iloc[0]["condition"] == "classical"
    assert master.iloc[0]["handshake_n"] == 1000
    assert master.iloc[0]["frame_count"] == 300
    assert master.iloc[1]["handshake_bytes"] == 5581
    assert master.iloc[1]["crypto_overhead_p99_ms"] == pytest.approx(0.006)
    assert master.iloc[1]["modeled_mtp_p95_ms"] == pytest.approx(22.2)
    assert master.iloc[1]["overhead_bytes_per_message"] == 28.0
    assert master.iloc[1]["statistic_type"] == "phase5_master_results"


def test_phase5_figure_data_builders_preserve_units_and_counts() -> None:
    handshake, per_message, matrix = _phase5_inputs()
    master = build_master_results_table(handshake, per_message, matrix)

    tail = build_latency_tail_data(master)
    crypto = build_crypto_overhead_data(master)
    heatmap = build_over_budget_heatmap_data(master)
    payload = build_payload_byte_overhead_data(master)

    assert set(tail["component"]) == {
        "modeled_motion_to_photon",
        "measured_crypto_overhead_per_frame",
    }
    assert set(crypto["handshake_n"]) == {1000}
    assert heatmap["sessions"].sum() == 60
    assert payload.iloc[0]["overhead_percent_of_payload"] == pytest.approx(28.0)
    assert payload.iloc[1]["handshake_bytes"] == 5581
    assert crypto["condition"].tolist() == ["classical", "pqc"]
