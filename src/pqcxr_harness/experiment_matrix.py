from __future__ import annotations

import csv
import gzip
import json
import logging
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .config import HarnessConfig
from .latex import booktabs_table
from .run import RunContext
from .xr_session import (
    _resolve_path,
    _sample_network_ms,
    _sample_render_ms,
    _stable_seed,
    aggregate_crypto_by_frame,
)

LOGGER = logging.getLogger(__name__)


def run_experiment_matrix(config: HarnessConfig, run_context: RunContext) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    matrix_config = config.raw["experiment_matrix"]
    raw_path = _resolve_path(config, matrix_config["crypto_raw_samples_csv"])
    if not raw_path.exists():
        raise FileNotFoundError(
            f"Missing Phase 2 crypto raw samples at {raw_path}. Run `python -m pqcxr_harness secure-channel --config configs/default.yaml` first."
        )
    crypto_raw = pd.read_csv(
        raw_path,
        usecols=[
            "condition",
            "security_level",
            "message_index",
            "scheduled_time_s",
            "payload_bytes",
            "total_ns",
        ],
    )

    session_df, aggregate_df, coverage_df, raw_trace_path = simulate_experiment_matrix(config, run_context, crypto_raw)
    write_experiment_matrix_artifacts(config, run_context, session_df, aggregate_df, coverage_df, raw_trace_path)
    return session_df, aggregate_df, coverage_df


def simulate_experiment_matrix(
    config: HarnessConfig,
    run_context: RunContext,
    crypto_raw: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, Path | None]:
    matrix_config = config.raw["experiment_matrix"]
    budget_config = config.raw["budget_model"]
    session_length_s = float(config.raw["workload"]["session_length_s"])
    display_tracking_const_ms = float(budget_config["display_tracking_const_ms"])
    threshold_ms = float(budget_config["threshold_ms"])
    repetitions = int(matrix_config["sessions_per_cell"])
    if repetitions < 30:
        raise ValueError("Phase 4 requires >= 30 sessions per condition x security level cell.")

    refresh_rates = [float(rate) for rate in matrix_config["refresh_rates_hz"]]
    profiles = matrix_config["network_profiles"]
    seed_base = int(matrix_config.get("seed", config.seed))
    write_raw = bool(matrix_config.get("write_raw_frame_traces", True))
    raw_trace_path = run_context.run_dir / "experiment_matrix_frame_traces.csv.gz" if write_raw else None
    raw_writer_context = _raw_writer(raw_trace_path) if raw_trace_path else None

    grouped_crypto = {
        key: group[["scheduled_time_s", "total_ns", "payload_bytes"]].copy()
        for key, group in crypto_raw.groupby(["condition", "security_level"], sort=True)
    }
    grouped_meta = {
        key: {
            "messages_per_session": len(group),
            "payload_bytes_per_session": int(group["payload_bytes"].sum()),
        }
        for key, group in grouped_crypto.items()
    }

    session_rows: list[dict[str, Any]] = []
    aggregate_values: dict[tuple[str, str, int, str], list[np.ndarray]] = defaultdict(list)
    aggregate_crypto: dict[tuple[str, str, int, str], list[np.ndarray]] = defaultdict(list)
    coverage: dict[tuple[str, str, int, str], dict[str, Any]] = {}

    try:
        raw_handle = raw_writer_context.__enter__() if raw_writer_context else None
        raw_writer = raw_handle[1] if raw_handle else None
        for refresh_rate_hz in refresh_rates:
            frame_count = int(np.floor(session_length_s * refresh_rate_hz))
            frame_index = np.arange(frame_count, dtype=np.int64)
            frame_time_s = frame_index / refresh_rate_hz
            crypto_cache = {
                key: aggregate_crypto_by_frame(group, frame_count, refresh_rate_hz)
                for key, group in grouped_crypto.items()
            }
            for profile_name, profile in profiles.items():
                for (condition, security_level), (crypto_ms, message_count) in crypto_cache.items():
                    cell_key = (condition, security_level, int(refresh_rate_hz), profile_name)
                    meta = grouped_meta[(condition, security_level)]
                    coverage[cell_key] = {
                        "condition": condition,
                        "security_level": security_level,
                        "refresh_rate_hz": int(refresh_rate_hz),
                        "network_profile": profile_name,
                        "sessions": repetitions,
                        "frames_per_session": frame_count,
                        "total_frames": frame_count * repetitions,
                        "messages_per_session": meta["messages_per_session"],
                        "total_messages": meta["messages_per_session"] * repetitions,
                        "payload_bytes_per_session": meta["payload_bytes_per_session"],
                        "total_payload_bytes": meta["payload_bytes_per_session"] * repetitions,
                    }
                    for session_index in range(repetitions):
                        session_seed = _stable_seed(seed_base, refresh_rate_hz, profile_name, f"{condition}:{security_level}:{session_index}")
                        rng = np.random.default_rng(session_seed)
                        render_ms = _sample_render_ms(rng, frame_count, matrix_config["render_time_model"])
                        network_ms = _sample_network_ms(rng, frame_count, profile)
                        modeled_ms = display_tracking_const_ms + render_ms + network_ms + crypto_ms
                        over_budget = modeled_ms > threshold_ms
                        session_rows.append(
                            _session_summary(
                                condition=condition,
                                security_level=security_level,
                                refresh_rate_hz=int(refresh_rate_hz),
                                network_profile=profile_name,
                                session_index=session_index,
                                session_seed=session_seed,
                                modeled_ms=modeled_ms,
                                crypto_ms=crypto_ms,
                                over_budget=over_budget,
                                threshold_ms=threshold_ms,
                                message_count=int(message_count.sum()),
                                payload_bytes=meta["payload_bytes_per_session"],
                            )
                        )
                        aggregate_values[cell_key].append(modeled_ms)
                        aggregate_crypto[cell_key].append(crypto_ms)
                        if raw_writer is not None:
                            _write_raw_session_rows(
                                raw_writer,
                                condition,
                                security_level,
                                int(refresh_rate_hz),
                                profile_name,
                                session_index,
                                session_seed,
                                frame_index,
                                frame_time_s,
                                render_ms,
                                network_ms,
                                crypto_ms,
                                modeled_ms,
                                over_budget,
                                message_count,
                            )
    finally:
        if raw_writer_context:
            raw_writer_context.__exit__(None, None, None)

    session_df = pd.DataFrame(session_rows)
    aggregate_df = pd.DataFrame(
        _aggregate_row(cell_key, aggregate_values[cell_key], aggregate_crypto[cell_key], threshold_ms)
        for cell_key in sorted(aggregate_values)
    )
    coverage_df = pd.DataFrame(coverage[key] for key in sorted(coverage))
    return session_df, aggregate_df, coverage_df, raw_trace_path


def write_experiment_matrix_artifacts(
    config: HarnessConfig,
    run_context: RunContext,
    session_df: pd.DataFrame,
    aggregate_df: pd.DataFrame,
    coverage_df: pd.DataFrame,
    raw_trace_path: Path | None,
) -> None:
    config.paper_dir.mkdir(parents=True, exist_ok=True)
    run_context.run_dir.mkdir(parents=True, exist_ok=True)

    outputs = {
        "experiment_matrix_session_summary.csv": session_df,
        "experiment_matrix_aggregate.csv": aggregate_df,
        "experiment_matrix_coverage.csv": coverage_df,
    }
    for filename, df in outputs.items():
        df.to_csv(config.paper_dir / filename, index=False)
        df.to_csv(run_context.run_dir / filename, index=False)

    (config.paper_dir / "experiment_matrix_aggregate.tex").write_text(_aggregate_latex(aggregate_df), encoding="utf-8")
    (config.paper_dir / "experiment_matrix_coverage.tex").write_text(_coverage_latex(coverage_df), encoding="utf-8")
    (run_context.run_dir / "experiment_matrix_aggregate.tex").write_text(_aggregate_latex(aggregate_df), encoding="utf-8")
    (run_context.run_dir / "experiment_matrix_coverage.tex").write_text(_coverage_latex(coverage_df), encoding="utf-8")

    matrix_md = _matrix_md(aggregate_df, coverage_df, raw_trace_path)
    (config.paper_dir / "EXPERIMENT_MATRIX.md").write_text(matrix_md, encoding="utf-8")
    (run_context.run_dir / "EXPERIMENT_MATRIX.md").write_text(matrix_md, encoding="utf-8")
    _append_phase4_results(config.paper_dir / "RESULTS.md", aggregate_df, coverage_df)

    manifest = {
        "run_id": run_context.run_id,
        "session_summary_csv": str(config.paper_dir / "experiment_matrix_session_summary.csv"),
        "aggregate_csv": str(config.paper_dir / "experiment_matrix_aggregate.csv"),
        "coverage_csv": str(config.paper_dir / "experiment_matrix_coverage.csv"),
        "raw_frame_trace_csv_gz": str(raw_trace_path) if raw_trace_path else None,
    }
    (run_context.run_dir / "experiment_matrix_manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def _session_summary(
    *,
    condition: str,
    security_level: str,
    refresh_rate_hz: int,
    network_profile: str,
    session_index: int,
    session_seed: int,
    modeled_ms: np.ndarray,
    crypto_ms: np.ndarray,
    over_budget: np.ndarray,
    threshold_ms: float,
    message_count: int,
    payload_bytes: int,
) -> dict[str, Any]:
    return {
        "condition": condition,
        "security_level": security_level,
        "refresh_rate_hz": refresh_rate_hz,
        "network_profile": network_profile,
        "session_index": session_index,
        "session_seed": session_seed,
        "frame_count": len(modeled_ms),
        "message_count": message_count,
        "payload_bytes": payload_bytes,
        "modeled_mtp_mean_ms": float(np.mean(modeled_ms)),
        "modeled_mtp_std_ms": float(np.std(modeled_ms, ddof=1)),
        "modeled_mtp_p50_ms": float(np.percentile(modeled_ms, 50)),
        "modeled_mtp_p95_ms": float(np.percentile(modeled_ms, 95)),
        "modeled_mtp_p99_ms": float(np.percentile(modeled_ms, 99)),
        "crypto_overhead_p99_ms": float(np.percentile(crypto_ms, 99)),
        "over_budget_frames": int(np.sum(over_budget)),
        "over_budget_percent": float(np.mean(over_budget) * 100.0),
        "threshold_ms": threshold_ms,
        "verdict": "over_20ms" if np.any(over_budget) else "under_20ms",
    }


def _aggregate_row(
    cell_key: tuple[str, str, int, str],
    modeled_arrays: list[np.ndarray],
    crypto_arrays: list[np.ndarray],
    threshold_ms: float,
) -> dict[str, Any]:
    condition, security_level, refresh_rate_hz, network_profile = cell_key
    modeled = np.concatenate(modeled_arrays)
    crypto = np.concatenate(crypto_arrays)
    over_budget = modeled > threshold_ms
    return {
        "condition": condition,
        "security_level": security_level,
        "refresh_rate_hz": refresh_rate_hz,
        "network_profile": network_profile,
        "sessions": len(modeled_arrays),
        "frame_count": len(modeled),
        "modeled_mtp_mean_ms": float(np.mean(modeled)),
        "modeled_mtp_std_ms": float(np.std(modeled, ddof=1)),
        "modeled_mtp_p50_ms": float(np.percentile(modeled, 50)),
        "modeled_mtp_p95_ms": float(np.percentile(modeled, 95)),
        "modeled_mtp_p99_ms": float(np.percentile(modeled, 99)),
        "crypto_overhead_p50_ms": float(np.percentile(crypto, 50)),
        "crypto_overhead_p95_ms": float(np.percentile(crypto, 95)),
        "crypto_overhead_p99_ms": float(np.percentile(crypto, 99)),
        "over_budget_frames": int(np.sum(over_budget)),
        "over_budget_percent": float(np.mean(over_budget) * 100.0),
        "threshold_ms": threshold_ms,
        "verdict": "over_20ms" if np.any(over_budget) else "under_20ms",
        "statistic_type": "modeled_motion_to_photon_latency_matrix",
        "unit": "ms",
    }


class _raw_writer:
    def __init__(self, path: Path):
        self.path = path
        self.file = None
        self.writer = None

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.file = gzip.open(self.path, "wt", newline="", encoding="utf-8")
        self.writer = csv.writer(self.file)
        self.writer.writerow(
            [
                "condition",
                "security_level",
                "refresh_rate_hz",
                "network_profile",
                "session_index",
                "session_seed",
                "frame_index",
                "frame_time_s",
                "render_time_ms",
                "network_latency_ms",
                "measured_crypto_overhead_ms",
                "modeled_motion_to_photon_ms",
                "over_budget",
                "frame_crypto_message_count",
            ]
        )
        return self.file, self.writer

    def __exit__(self, exc_type, exc, tb):
        if self.file is not None:
            self.file.close()


def _write_raw_session_rows(
    writer: csv.writer,
    condition: str,
    security_level: str,
    refresh_rate_hz: int,
    network_profile: str,
    session_index: int,
    session_seed: int,
    frame_index: np.ndarray,
    frame_time_s: np.ndarray,
    render_ms: np.ndarray,
    network_ms: np.ndarray,
    crypto_ms: np.ndarray,
    modeled_ms: np.ndarray,
    over_budget: np.ndarray,
    message_count: np.ndarray,
) -> None:
    for row in zip(frame_index, frame_time_s, render_ms, network_ms, crypto_ms, modeled_ms, over_budget, message_count):
        writer.writerow(
            [
                condition,
                security_level,
                refresh_rate_hz,
                network_profile,
                session_index,
                session_seed,
                int(row[0]),
                f"{float(row[1]):.9f}",
                f"{float(row[2]):.9f}",
                f"{float(row[3]):.9f}",
                f"{float(row[4]):.9f}",
                f"{float(row[5]):.9f}",
                bool(row[6]),
                int(row[7]),
            ]
        )


def _aggregate_latex(df: pd.DataFrame) -> str:
    rows = []
    for _, row in df.sort_values(["network_profile", "refresh_rate_hz", "condition", "security_level"]).iterrows():
        rows.append(
            [
                row["condition"],
                row["security_level"],
                int(row["refresh_rate_hz"]),
                row["network_profile"],
                int(row["sessions"]),
                int(row["frame_count"]),
                f"{row['modeled_mtp_p50_ms']:.3f}",
                f"{row['modeled_mtp_p99_ms']:.3f}",
                f"{row['over_budget_percent']:.3f}",
                row["verdict"],
            ]
        )
    return booktabs_table(
        ["Condition", "Level", "Hz", "Network", "Sessions", "Frames", "MTP p50", "MTP p99", "Over %", "Verdict"],
        rows,
    )


def _coverage_latex(df: pd.DataFrame) -> str:
    rows = []
    for _, row in df.sort_values(["network_profile", "refresh_rate_hz", "condition", "security_level"]).iterrows():
        rows.append(
            [
                row["condition"],
                row["security_level"],
                int(row["refresh_rate_hz"]),
                row["network_profile"],
                int(row["sessions"]),
                int(row["total_frames"]),
                int(row["total_messages"]),
                int(row["total_payload_bytes"]),
            ]
        )
    return booktabs_table(
        ["Condition", "Level", "Hz", "Network", "Sessions", "Frames", "Messages", "Payload B"],
        rows,
    )


def _matrix_md(aggregate_df: pd.DataFrame, coverage_df: pd.DataFrame, raw_trace_path: Path | None) -> str:
    total_sessions = int(coverage_df["sessions"].sum())
    total_frames = int(coverage_df["total_frames"].sum())
    total_messages = int(coverage_df["total_messages"].sum())
    lines = [
        "# Phase 4 Experiment Matrix",
        "",
        "The matrix runner repeats the modeled XR session budget calculation with logged seeds. It uses measured Phase 2 crypto samples and does not claim physical headset motion-to-photon measurement.",
        "",
        f"- Matrix cells: {len(coverage_df)}",
        f"- Total sessions: {total_sessions}",
        f"- Total frames: {total_frames}",
        f"- Total workload messages processed: {total_messages}",
        f"- Raw per-frame trace: `{raw_trace_path}`" if raw_trace_path else "- Raw per-frame trace: disabled",
        "",
        "| Condition | Level | Hz | Network | Sessions | Frames | Over-budget % | Verdict |",
        "|---|---|---:|---|---:|---:|---:|---|",
    ]
    for _, row in aggregate_df.sort_values(["network_profile", "refresh_rate_hz", "condition", "security_level"]).iterrows():
        lines.append(
            f"| {row['condition']} | {row['security_level']} | {int(row['refresh_rate_hz'])} | {row['network_profile']} | "
            f"{int(row['sessions'])} | {int(row['frame_count'])} | {row['over_budget_percent']:.3f} | {row['verdict']} |"
        )
    lines.append("")
    return "\n".join(lines)


def _append_phase4_results(results_path: Path, aggregate_df: pd.DataFrame, coverage_df: pd.DataFrame) -> None:
    existing = results_path.read_text(encoding="utf-8") if results_path.exists() else "# Results\n"
    existing = existing.split("\n## Phase 4 Experiment Matrix", 1)[0].rstrip()
    max_row = aggregate_df.loc[aggregate_df["modeled_mtp_p99_ms"].idxmax()]
    min_over = aggregate_df["over_budget_percent"].min()
    max_over = aggregate_df["over_budget_percent"].max()
    lines = [
        existing,
        "",
        "## Phase 4 Experiment Matrix",
        "",
        "Phase 4 repeats the modeled XR budget calculation across the configured condition/security/refresh/network matrix with logged session seeds. Values remain modeled budget outputs, not measured physical headset motion-to-photon latencies.",
        "",
        f"- Matrix coverage: {len(coverage_df)} cells, {int(coverage_df['sessions'].sum())} sessions, {int(coverage_df['total_frames'].sum())} frames, and {int(coverage_df['total_messages'].sum())} workload messages processed.",
        f"- Over-budget range across aggregate cells: {min_over:.3f}% to {max_over:.3f}%.",
        f"- Highest modeled p99 cell: {max_row['condition']} {max_row['security_level']} at {int(max_row['refresh_rate_hz'])} Hz/{max_row['network_profile']} with p99={max_row['modeled_mtp_p99_ms']:.3f} ms.",
        "",
    ]
    results_path.write_text("\n".join(lines), encoding="utf-8")

