from __future__ import annotations

import json
import logging
import os
import hashlib
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .config import HarnessConfig
from .latex import booktabs_table
from .run import RunContext

LOGGER = logging.getLogger(__name__)


def run_xr_session_simulation(config: HarnessConfig, run_context: RunContext) -> tuple[pd.DataFrame, pd.DataFrame]:
    raw_path = _resolve_path(config, config.raw["xr_session"]["crypto_raw_samples_csv"])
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
            "total_ns",
        ],
    )
    trace_df, summary_df = simulate_xr_session(config, crypto_raw)
    write_xr_session_artifacts(config, run_context, trace_df, summary_df)
    return trace_df, summary_df


def simulate_xr_session(config: HarnessConfig, crypto_raw: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    xr_config = config.raw["xr_session"]
    budget_config = config.raw["budget_model"]
    session_length_s = float(config.raw["workload"]["session_length_s"])
    display_tracking_const_ms = float(budget_config["display_tracking_const_ms"])
    threshold_ms = float(budget_config["threshold_ms"])
    seed = int(xr_config.get("seed", config.seed))
    refresh_rates = [float(rate) for rate in xr_config["refresh_rates_hz"]]
    profiles = xr_config["network_profiles"]

    trace_parts: list[pd.DataFrame] = []
    summary_rows: list[dict[str, Any]] = []
    grouped_crypto = {
        key: group[["scheduled_time_s", "total_ns"]].copy()
        for key, group in crypto_raw.groupby(["condition", "security_level"], sort=True)
    }

    for refresh_rate_hz in refresh_rates:
        frame_count = int(np.floor(session_length_s * refresh_rate_hz))
        frame_index = np.arange(frame_count, dtype=np.int64)
        frame_time_s = frame_index / refresh_rate_hz
        for profile_name, profile in profiles.items():
            base_rng = np.random.default_rng(_stable_seed(seed, refresh_rate_hz, profile_name, "base"))
            render_ms = _sample_render_ms(base_rng, frame_count, xr_config["render_time_model"])
            network_ms = _sample_network_ms(base_rng, frame_count, profile)

            for (condition, security_level), crypto_group in grouped_crypto.items():
                crypto_ms, message_count = aggregate_crypto_by_frame(crypto_group, frame_count, refresh_rate_hz)
                modeled_ms = display_tracking_const_ms + render_ms + network_ms + crypto_ms
                over_budget = modeled_ms > threshold_ms
                trace = pd.DataFrame(
                    {
                        "condition": condition,
                        "security_level": security_level,
                        "refresh_rate_hz": int(refresh_rate_hz),
                        "network_profile": profile_name,
                        "frame_index": frame_index,
                        "frame_time_s": frame_time_s,
                        "display_tracking_const_ms": display_tracking_const_ms,
                        "render_time_ms": render_ms,
                        "network_latency_ms": network_ms,
                        "measured_crypto_overhead_ms": crypto_ms,
                        "frame_crypto_message_count": message_count,
                        "modeled_motion_to_photon_ms": modeled_ms,
                        "threshold_ms": threshold_ms,
                        "over_budget": over_budget,
                    }
                )
                trace_parts.append(trace)
                summary_rows.append(_summary_row(trace, condition, security_level, refresh_rate_hz, profile_name))

    return pd.concat(trace_parts, ignore_index=True), pd.DataFrame(summary_rows)


def aggregate_crypto_by_frame(
    crypto_group: pd.DataFrame,
    frame_count: int,
    refresh_rate_hz: float,
) -> tuple[np.ndarray, np.ndarray]:
    frame_ids = np.floor(crypto_group["scheduled_time_s"].to_numpy(dtype=float) * refresh_rate_hz).astype(np.int64)
    frame_ids = np.clip(frame_ids, 0, frame_count - 1)
    crypto_ns = crypto_group["total_ns"].to_numpy(dtype=np.float64)
    summed_ns = np.bincount(frame_ids, weights=crypto_ns, minlength=frame_count)
    message_count = np.bincount(frame_ids, minlength=frame_count).astype(np.int64)
    return summed_ns / 1_000_000.0, message_count


def write_xr_session_artifacts(
    config: HarnessConfig,
    run_context: RunContext,
    trace_df: pd.DataFrame,
    summary_df: pd.DataFrame,
) -> None:
    config.paper_dir.mkdir(parents=True, exist_ok=True)
    config.figures_dir.mkdir(parents=True, exist_ok=True)
    run_context.run_dir.mkdir(parents=True, exist_ok=True)

    for target in (config.paper_dir / "frame_latency_traces.csv", run_context.run_dir / "frame_latency_traces.csv"):
        trace_df.to_csv(target, index=False)
    for target in (config.paper_dir / "over_budget_rates.csv", run_context.run_dir / "over_budget_rates.csv"):
        summary_df.to_csv(target, index=False)

    latex = _summary_latex(summary_df)
    (config.paper_dir / "over_budget_rates.tex").write_text(latex, encoding="utf-8")
    (run_context.run_dir / "over_budget_rates.tex").write_text(latex, encoding="utf-8")

    cdf_df = _cdf_data(trace_df)
    for target in (config.paper_dir / "latency_cdf_data.csv", run_context.run_dir / "latency_cdf_data.csv"):
        cdf_df.to_csv(target, index=False)
    _write_latency_cdf(config.paper_dir / "latency_cdf.pdf", cdf_df)
    _write_latency_cdf(config.figures_dir / "latency_cdf.pdf", cdf_df)

    _append_phase3_results(config.paper_dir / "RESULTS.md", summary_df)
    manifest = {
        "run_id": run_context.run_id,
        "trace_csv": str(config.paper_dir / "frame_latency_traces.csv"),
        "summary_csv": str(config.paper_dir / "over_budget_rates.csv"),
        "summary_latex": str(config.paper_dir / "over_budget_rates.tex"),
        "cdf_data_csv": str(config.paper_dir / "latency_cdf_data.csv"),
        "cdf_pdf": str(config.paper_dir / "latency_cdf.pdf"),
    }
    (run_context.run_dir / "xr_session_manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def _summary_row(
    trace: pd.DataFrame,
    condition: str,
    security_level: str,
    refresh_rate_hz: float,
    profile_name: str,
) -> dict[str, Any]:
    modeled = trace["modeled_motion_to_photon_ms"].to_numpy(dtype=float)
    crypto = trace["measured_crypto_overhead_ms"].to_numpy(dtype=float)
    over_budget = trace["over_budget"].to_numpy(dtype=bool)
    return {
        "condition": condition,
        "security_level": security_level,
        "refresh_rate_hz": int(refresh_rate_hz),
        "network_profile": profile_name,
        "frame_count": len(trace),
        "modeled_mtp_mean_ms": float(np.mean(modeled)),
        "modeled_mtp_std_ms": float(np.std(modeled, ddof=1)),
        "modeled_mtp_p50_ms": float(np.percentile(modeled, 50)),
        "modeled_mtp_p95_ms": float(np.percentile(modeled, 95)),
        "modeled_mtp_p99_ms": float(np.percentile(modeled, 99)),
        "crypto_overhead_p50_ms": float(np.percentile(crypto, 50)),
        "crypto_overhead_p95_ms": float(np.percentile(crypto, 95)),
        "crypto_overhead_p99_ms": float(np.percentile(crypto, 99)),
        "over_budget_frames": int(np.sum(over_budget)),
        "over_budget_fraction": float(np.mean(over_budget)),
        "over_budget_percent": float(np.mean(over_budget) * 100.0),
        "threshold_ms": float(trace["threshold_ms"].iloc[0]),
        "verdict": "over_20ms" if np.any(over_budget) else "under_20ms",
        "statistic_type": "modeled_motion_to_photon_latency",
        "unit": "ms",
    }


def _sample_render_ms(
    rng: np.random.Generator,
    frame_count: int,
    model: dict[str, Any],
) -> np.ndarray:
    if model["distribution"] != "clipped_normal":
        raise ValueError(f"Unsupported render model distribution: {model['distribution']}")
    samples = rng.normal(float(model["mean_ms"]), float(model["std_ms"]), size=frame_count)
    return np.clip(samples, float(model["min_ms"]), float(model["max_ms"]))


def _sample_network_ms(
    rng: np.random.Generator,
    frame_count: int,
    profile: dict[str, Any],
) -> np.ndarray:
    one_way_mean = float(profile["rtt_ms"]) / 2.0
    samples = one_way_mean + rng.normal(0.0, float(profile["jitter_std_ms"]), size=frame_count)
    return np.maximum(samples, float(profile.get("min_one_way_ms", 0.0)))


def _cdf_data(trace_df: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    group_cols = ["condition", "security_level", "refresh_rate_hz", "network_profile"]
    probabilities = np.linspace(0.0, 1.0, 101)
    for keys, group in trace_df.groupby(group_cols, sort=True):
        values = np.sort(group["modeled_motion_to_photon_ms"].to_numpy(dtype=float))
        quantiles = np.quantile(values, probabilities)
        condition, security_level, refresh_rate_hz, network_profile = keys
        for probability, latency_ms in zip(probabilities, quantiles):
            rows.append(
                {
                    "condition": condition,
                    "security_level": security_level,
                    "refresh_rate_hz": refresh_rate_hz,
                    "network_profile": network_profile,
                    "cdf_probability": probability,
                    "modeled_motion_to_photon_ms": latency_ms,
                }
            )
    return pd.DataFrame(rows)


def _summary_latex(summary_df: pd.DataFrame) -> str:
    rows = []
    for _, row in summary_df.sort_values(["network_profile", "refresh_rate_hz", "condition", "security_level"]).iterrows():
        rows.append(
            [
                row["condition"],
                row["security_level"],
                int(row["refresh_rate_hz"]),
                row["network_profile"],
                int(row["frame_count"]),
                f"{row['modeled_mtp_p50_ms']:.3f}",
                f"{row['modeled_mtp_p99_ms']:.3f}",
                f"{row['over_budget_percent']:.3f}",
                row["verdict"],
            ]
        )
    return booktabs_table(
        ["Condition", "Level", "Hz", "Network", "N frames", "MTP p50 ms", "MTP p99 ms", "Over budget %", "Verdict"],
        rows,
    )


def _write_latency_cdf(path: Path, cdf_df: pd.DataFrame) -> None:
    local_dir = path.parent.parent / ".local"
    matplotlib_config_dir = local_dir / "matplotlib"
    xdg_cache_dir = local_dir / "cache"
    matplotlib_config_dir.mkdir(parents=True, exist_ok=True)
    xdg_cache_dir.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("MPLCONFIGDIR", str(matplotlib_config_dir))
    os.environ.setdefault("XDG_CACHE_HOME", str(xdg_cache_dir))

    import matplotlib

    matplotlib.use("pdf")
    import matplotlib.pyplot as plt

    colors = {"classical": "#0072B2", "pqc": "#009E73", "hybrid": "#D55E00"}
    linestyles = {"L1_L2": "-", "L3": "--", "L5": ":"}
    fig, ax = plt.subplots(figsize=(3.5, 2.6))
    for (condition, security_level), group in cdf_df.groupby(["condition", "security_level"], sort=True):
        label = f"{condition} {security_level}"
        ax.plot(
            group["modeled_motion_to_photon_ms"],
            group["cdf_probability"],
            label=label,
            color=colors.get(condition, "#000000"),
            linestyle=linestyles.get(security_level, "-"),
            linewidth=1.0,
        )
    ax.axvline(20.0, color="#000000", linewidth=0.8, linestyle="-.", label="20 ms")
    ax.set_xlabel("Modeled motion-to-photon latency (ms)", fontsize=8)
    ax.set_ylabel("CDF", fontsize=8)
    ax.tick_params(axis="both", labelsize=8)
    ax.grid(True, linestyle=":", linewidth=0.5, alpha=0.7)
    ax.legend(fontsize=6, loc="lower right")
    fig.tight_layout()
    fig.savefig(path, format="pdf", bbox_inches="tight")
    plt.close(fig)


def _append_phase3_results(results_path: Path, summary_df: pd.DataFrame) -> None:
    existing = results_path.read_text(encoding="utf-8") if results_path.exists() else "# Results\n"
    existing = existing.split("\n## Phase 3 XR Session Budget Model", 1)[0].rstrip()
    lines = [
        existing,
        "",
        "## Phase 3 XR Session Budget Model",
        "",
        "Phase 3 reports modeled motion-to-photon budget values from configurable display/tracking, render, and network terms plus measured Phase 2 crypto overhead. These are not measured physical headset motion-to-photon latencies.",
        "",
    ]
    for _, row in summary_df.sort_values(["network_profile", "refresh_rate_hz", "condition", "security_level"]).iterrows():
        lines.append(
            f"- {row['condition']} {row['security_level']} at {int(row['refresh_rate_hz'])} Hz/{row['network_profile']}: "
            f"modeled p50={row['modeled_mtp_p50_ms']:.3f} ms, p99={row['modeled_mtp_p99_ms']:.3f} ms, "
            f"crypto p99={row['crypto_overhead_p99_ms']:.6f} ms, over-budget={row['over_budget_percent']:.3f}% "
            f"(N={int(row['frame_count'])} frames, threshold={row['threshold_ms']:.1f} ms, verdict={row['verdict']})."
        )
    lines.append("")
    results_path.write_text("\n".join(lines), encoding="utf-8")


def _resolve_path(config: HarnessConfig, value: str) -> Path:
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = config.repo_root / path
    return path


def _stable_seed(seed: int, refresh_rate_hz: float, profile_name: str, label: str) -> int:
    token = f"{seed}:{refresh_rate_hz}:{profile_name}:{label}".encode("utf-8")
    digest = hashlib.sha256(token).digest()
    return int.from_bytes(digest[:8], "little", signed=False)
