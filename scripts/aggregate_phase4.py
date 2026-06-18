#!/usr/bin/env python
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from pqcxr_harness.experiment_matrix import _aggregate_latex, _coverage_latex


def main() -> int:
    parser = argparse.ArgumentParser(description="Aggregate Phase 4 experiment matrix session summaries.")
    parser.add_argument("run_dir", type=Path, help="Phase 4 run directory containing experiment_matrix_session_summary.csv")
    parser.add_argument("--out-dir", type=Path, default=None, help="Output directory; defaults to run_dir")
    args = parser.parse_args()

    run_dir = args.run_dir
    out_dir = args.out_dir or run_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    session_df = pd.read_csv(run_dir / "experiment_matrix_session_summary.csv")

    group_cols = ["condition", "security_level", "refresh_rate_hz", "network_profile"]
    aggregate_rows = []
    coverage_rows = []
    for keys, group in session_df.groupby(group_cols, sort=True):
        condition, security_level, refresh_rate_hz, network_profile = keys
        aggregate_rows.append(
            {
                "condition": condition,
                "security_level": security_level,
                "refresh_rate_hz": refresh_rate_hz,
                "network_profile": network_profile,
                "sessions": len(group),
                "frame_count": int(group["frame_count"].sum()),
                "modeled_mtp_p50_ms": float(group["modeled_mtp_p50_ms"].median()),
                "modeled_mtp_p95_ms": float(group["modeled_mtp_p95_ms"].median()),
                "modeled_mtp_p99_ms": float(group["modeled_mtp_p99_ms"].median()),
                "crypto_overhead_p99_ms": float(group["crypto_overhead_p99_ms"].median()),
                "over_budget_percent": float(group["over_budget_percent"].mean()),
                "threshold_ms": float(group["threshold_ms"].iloc[0]),
                "verdict": "over_20ms" if (group["verdict"] == "over_20ms").any() else "under_20ms",
                "statistic_type": "session_summary_reaggregation",
                "unit": "ms",
            }
        )
        coverage_rows.append(
            {
                "condition": condition,
                "security_level": security_level,
                "refresh_rate_hz": refresh_rate_hz,
                "network_profile": network_profile,
                "sessions": len(group),
                "frames_per_session": int(group["frame_count"].iloc[0]),
                "total_frames": int(group["frame_count"].sum()),
                "messages_per_session": int(group["message_count"].iloc[0]),
                "total_messages": int(group["message_count"].sum()),
                "payload_bytes_per_session": int(group["payload_bytes"].iloc[0]),
                "total_payload_bytes": int(group["payload_bytes"].sum()),
            }
        )

    aggregate_df = pd.DataFrame(aggregate_rows)
    coverage_df = pd.DataFrame(coverage_rows)
    aggregate_df.to_csv(out_dir / "experiment_matrix_aggregate_from_sessions.csv", index=False)
    coverage_df.to_csv(out_dir / "experiment_matrix_coverage_from_sessions.csv", index=False)
    (out_dir / "experiment_matrix_aggregate_from_sessions.tex").write_text(_aggregate_latex(aggregate_df), encoding="utf-8")
    (out_dir / "experiment_matrix_coverage_from_sessions.tex").write_text(_coverage_latex(coverage_df), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

