from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .config import HarnessConfig
from .latex import booktabs_table
from .run import RunContext

CONDITION_ORDER = ["classical", "pqc", "hybrid"]
LEVEL_ORDER = ["L1_L2", "L3", "L5"]
CONDITION_COLORS = {"classical": "#0072B2", "pqc": "#009E73", "hybrid": "#D55E00"}
STAT_COLORS = {"p50": "#0072B2", "p95": "#009E73", "p99": "#D55E00"}


def run_phase5_analysis(config: HarnessConfig, run_context: RunContext) -> dict[str, Path]:
    inputs = _read_phase5_inputs(config.paper_dir)
    master_df = build_master_results_table(
        inputs["handshake"],
        inputs["per_message"],
        inputs["matrix"],
    )
    outputs = write_phase5_artifacts(config, run_context, master_df, inputs)
    return outputs


def build_master_results_table(
    handshake_df: pd.DataFrame,
    per_message_df: pd.DataFrame,
    matrix_df: pd.DataFrame,
) -> pd.DataFrame:
    handshake_cols = [
        "condition",
        "security_level",
        "n",
        "p50_ms",
        "p95_ms",
        "p99_ms",
        "handshake_bytes",
    ]
    per_message_cols = [
        "condition",
        "security_level",
        "roundtrip_n",
        "roundtrip_p50_ms",
        "roundtrip_p95_ms",
        "roundtrip_p99_ms",
        "overhead_bytes_per_message",
        "payload_bytes",
        "total_overhead_bytes",
        "transmitted_bytes",
    ]
    matrix_cols = [
        "condition",
        "security_level",
        "refresh_rate_hz",
        "network_profile",
        "sessions",
        "frame_count",
        "crypto_overhead_p50_ms",
        "crypto_overhead_p95_ms",
        "crypto_overhead_p99_ms",
        "modeled_mtp_p50_ms",
        "modeled_mtp_p95_ms",
        "modeled_mtp_p99_ms",
        "over_budget_percent",
        "threshold_ms",
        "verdict",
    ]

    merged = matrix_df[matrix_cols].merge(
        handshake_df[handshake_cols].rename(
            columns={
                "n": "handshake_n",
                "p50_ms": "handshake_p50_ms",
                "p95_ms": "handshake_p95_ms",
                "p99_ms": "handshake_p99_ms",
            }
        ),
        on=["condition", "security_level"],
        how="left",
        validate="many_to_one",
    )
    merged = merged.merge(
        per_message_df[per_message_cols].rename(
            columns={
                "roundtrip_n": "per_message_n",
                "roundtrip_p50_ms": "per_message_roundtrip_p50_ms",
                "roundtrip_p95_ms": "per_message_roundtrip_p95_ms",
                "roundtrip_p99_ms": "per_message_roundtrip_p99_ms",
            }
        ),
        on=["condition", "security_level"],
        how="left",
        validate="many_to_one",
    )
    merged["statistic_type"] = "phase5_master_results"
    merged["latency_unit"] = "ms"
    merged["byte_unit"] = "bytes"
    return _sort_conditions(merged)


def build_latency_tail_data(master_df: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    for _, row in master_df.iterrows():
        for component, columns in (
            (
                "modeled_motion_to_photon",
                {
                    "p50": "modeled_mtp_p50_ms",
                    "p95": "modeled_mtp_p95_ms",
                    "p99": "modeled_mtp_p99_ms",
                },
            ),
            (
                "measured_crypto_overhead_per_frame",
                {
                    "p50": "crypto_overhead_p50_ms",
                    "p95": "crypto_overhead_p95_ms",
                    "p99": "crypto_overhead_p99_ms",
                },
            ),
        ):
            for statistic, column in columns.items():
                if column is None:
                    continue
                rows.append(
                    {
                        "condition": row["condition"],
                        "security_level": row["security_level"],
                        "refresh_rate_hz": row["refresh_rate_hz"],
                        "network_profile": row["network_profile"],
                        "component": component,
                        "statistic": statistic,
                        "latency_ms": row[column],
                    }
                )
    return pd.DataFrame(rows)


def build_crypto_overhead_data(master_df: pd.DataFrame) -> pd.DataFrame:
    columns = [
        "condition",
        "security_level",
        "handshake_n",
        "handshake_p50_ms",
        "handshake_p95_ms",
        "handshake_p99_ms",
        "frame_count",
        "crypto_overhead_p50_ms",
        "crypto_overhead_p95_ms",
        "crypto_overhead_p99_ms",
        "per_message_n",
        "per_message_roundtrip_p50_ms",
        "per_message_roundtrip_p95_ms",
        "per_message_roundtrip_p99_ms",
    ]
    return master_df[columns].copy()


def build_over_budget_heatmap_data(master_df: pd.DataFrame) -> pd.DataFrame:
    return master_df[
        [
            "condition",
            "security_level",
            "refresh_rate_hz",
            "network_profile",
            "sessions",
            "frame_count",
            "over_budget_percent",
            "threshold_ms",
            "verdict",
        ]
    ].copy()


def build_payload_byte_overhead_data(master_df: pd.DataFrame) -> pd.DataFrame:
    data = master_df[
        [
            "condition",
            "security_level",
            "per_message_n",
            "payload_bytes",
            "total_overhead_bytes",
            "transmitted_bytes",
            "overhead_bytes_per_message",
            "handshake_bytes",
        ]
    ].copy()
    data["payload_mib"] = data["payload_bytes"] / (1024 * 1024)
    data["total_overhead_mib"] = data["total_overhead_bytes"] / (1024 * 1024)
    data["transmitted_mib"] = data["transmitted_bytes"] / (1024 * 1024)
    data["overhead_percent_of_payload"] = (data["total_overhead_bytes"] / data["payload_bytes"]) * 100.0
    return data


def write_phase5_artifacts(
    config: HarnessConfig,
    run_context: RunContext,
    master_df: pd.DataFrame,
    inputs: dict[str, pd.DataFrame],
) -> dict[str, Path]:
    config.paper_dir.mkdir(parents=True, exist_ok=True)
    config.figures_dir.mkdir(parents=True, exist_ok=True)
    run_context.run_dir.mkdir(parents=True, exist_ok=True)

    outputs: dict[str, Path] = {}
    outputs["master_csv"] = _write_df(master_df, config.paper_dir / "master_results_table.csv", run_context.run_dir / "master_results_table.csv")
    master_latex = _master_latex(master_df)
    outputs["master_tex"] = _write_text(master_latex, config.paper_dir / "master_results_table.tex", run_context.run_dir / "master_results_table.tex")

    latency_cdf_data = inputs["latency_cdf"].copy()
    outputs["latency_cdf_data"] = _write_df(
        latency_cdf_data,
        config.paper_dir / "latency_cdf_phase5_data.csv",
        run_context.run_dir / "latency_cdf_phase5_data.csv",
    )
    _write_latency_cdf_figure(config.paper_dir / "latency_cdf_phase5.pdf", latency_cdf_data)
    _write_latency_cdf_figure(config.figures_dir / "latency_cdf_phase5.pdf", latency_cdf_data)

    latency_tail_data = build_latency_tail_data(master_df)
    outputs["latency_tail_data"] = _write_df(
        latency_tail_data,
        config.paper_dir / "latency_tail_plot_data.csv",
        run_context.run_dir / "latency_tail_plot_data.csv",
    )
    _write_latency_tail_figure(config.paper_dir / "latency_tail_plot.pdf", latency_tail_data)
    _write_latency_tail_figure(config.figures_dir / "latency_tail_plot.pdf", latency_tail_data)

    crypto_data = build_crypto_overhead_data(master_df)
    outputs["crypto_overhead_data"] = _write_df(
        crypto_data,
        config.paper_dir / "crypto_overhead_by_level_data.csv",
        run_context.run_dir / "crypto_overhead_by_level_data.csv",
    )
    _write_crypto_overhead_figure(config.paper_dir / "crypto_overhead_by_level.pdf", crypto_data)
    _write_crypto_overhead_figure(config.figures_dir / "crypto_overhead_by_level.pdf", crypto_data)

    heatmap_data = build_over_budget_heatmap_data(master_df)
    outputs["over_budget_heatmap_data"] = _write_df(
        heatmap_data,
        config.paper_dir / "over_budget_heatmap_data.csv",
        run_context.run_dir / "over_budget_heatmap_data.csv",
    )
    _write_over_budget_heatmap(config.paper_dir / "over_budget_heatmap.pdf", heatmap_data)
    _write_over_budget_heatmap(config.figures_dir / "over_budget_heatmap.pdf", heatmap_data)

    payload_data = build_payload_byte_overhead_data(master_df)
    outputs["payload_overhead_data"] = _write_df(
        payload_data,
        config.paper_dir / "payload_byte_overhead_data.csv",
        run_context.run_dir / "payload_byte_overhead_data.csv",
    )
    _write_payload_overhead_figure(config.paper_dir / "payload_byte_overhead.pdf", payload_data)
    _write_payload_overhead_figure(config.figures_dir / "payload_byte_overhead.pdf", payload_data)

    _append_phase5_captions(config.paper_dir / "captions.md")
    _append_phase5_results(config.paper_dir / "RESULTS.md", master_df)
    manifest = {
        "run_id": run_context.run_id,
        "master_results_table": str(config.paper_dir / "master_results_table.csv"),
        "figures": {
            "latency_cdf": str(config.paper_dir / "latency_cdf_phase5.pdf"),
            "latency_tail": str(config.paper_dir / "latency_tail_plot.pdf"),
            "crypto_overhead": str(config.paper_dir / "crypto_overhead_by_level.pdf"),
            "over_budget_heatmap": str(config.paper_dir / "over_budget_heatmap.pdf"),
            "payload_byte_overhead": str(config.paper_dir / "payload_byte_overhead.pdf"),
        },
    }
    (run_context.run_dir / "phase5_analysis_manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return outputs


def _read_phase5_inputs(paper_dir: Path) -> dict[str, pd.DataFrame]:
    paths = {
        "handshake": paper_dir / "handshake_costs.csv",
        "per_message": paper_dir / "per_frame_crypto_costs.csv",
        "matrix": paper_dir / "experiment_matrix_aggregate.csv",
        "latency_cdf": paper_dir / "latency_cdf_data.csv",
    }
    missing = [str(path) for path in paths.values() if not path.exists()]
    if missing:
        raise FileNotFoundError("Phase 5 requires prior phase artifacts: " + ", ".join(missing))
    return {name: pd.read_csv(path) for name, path in paths.items()}


def _sort_conditions(df: pd.DataFrame) -> pd.DataFrame:
    sorted_df = df.copy()
    sorted_df["condition"] = pd.Categorical(sorted_df["condition"], CONDITION_ORDER, ordered=True)
    sorted_df["security_level"] = pd.Categorical(sorted_df["security_level"], LEVEL_ORDER, ordered=True)
    sort_columns = ["condition", "security_level"]
    for optional_column in ("refresh_rate_hz", "network_profile"):
        if optional_column in sorted_df.columns:
            sort_columns.append(optional_column)
    sorted_df = sorted_df.sort_values(sort_columns).reset_index(drop=True)
    sorted_df["condition"] = sorted_df["condition"].astype(str)
    sorted_df["security_level"] = sorted_df["security_level"].astype(str)
    return sorted_df


def _master_latex(df: pd.DataFrame) -> str:
    rows = []
    for _, row in _sort_conditions(df).iterrows():
        rows.append(
            [
                row["condition"],
                row["security_level"],
                int(row["handshake_n"]),
                f"{row['handshake_p99_ms']:.3f}",
                int(row["frame_count"]),
                f"{row['crypto_overhead_p50_ms']:.6f}",
                f"{row['crypto_overhead_p95_ms']:.6f}",
                f"{row['crypto_overhead_p99_ms']:.6f}",
                f"{row['overhead_bytes_per_message']:.2f}",
                f"{row['modeled_mtp_p50_ms']:.3f}",
                f"{row['modeled_mtp_p95_ms']:.3f}",
                f"{row['modeled_mtp_p99_ms']:.3f}",
                f"{row['over_budget_percent']:.3f}",
                row["verdict"],
            ]
        )
    return booktabs_table(
        [
            "Condition",
            "Level",
            "N hs",
            "Hs p99 ms",
            "N frames",
            "Crypto p50 ms",
            "Crypto p95 ms",
            "Crypto p99 ms",
            "B/msg",
            "MTP p50 ms",
            "MTP p95 ms",
            "MTP p99 ms",
            "Over %",
            "Verdict",
        ],
        rows,
    )


def _prepare_matplotlib(path: Path) -> None:
    local_dir = path.parent.parent / ".local"
    matplotlib_config_dir = local_dir / "matplotlib"
    xdg_cache_dir = local_dir / "cache"
    matplotlib_config_dir.mkdir(parents=True, exist_ok=True)
    xdg_cache_dir.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("MPLCONFIGDIR", str(matplotlib_config_dir))
    os.environ.setdefault("XDG_CACHE_HOME", str(xdg_cache_dir))


def _write_latency_cdf_figure(path: Path, cdf_df: pd.DataFrame) -> None:
    _prepare_matplotlib(path)
    import matplotlib

    matplotlib.use("pdf")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(3.5, 2.6))
    line_styles = {"L1_L2": "-", "L3": "--", "L5": ":"}
    for (condition, level), group in cdf_df.groupby(["condition", "security_level"], sort=False):
        ax.plot(
            group["modeled_motion_to_photon_ms"],
            group["cdf_probability"],
            color=CONDITION_COLORS.get(condition, "#000000"),
            linestyle=line_styles.get(level, "-"),
            linewidth=1.0,
            label=f"{condition} {level}",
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


def _write_latency_tail_figure(path: Path, tail_df: pd.DataFrame) -> None:
    _prepare_matplotlib(path)
    import matplotlib

    matplotlib.use("pdf")
    import matplotlib.pyplot as plt

    plot_df = tail_df[tail_df["component"] == "modeled_motion_to_photon"].copy()
    plot_df["label"] = plot_df["condition"] + " " + plot_df["security_level"]
    pivot = plot_df.pivot(index="label", columns="statistic", values="latency_ms")
    ordered_labels = [
        f"{condition} {level}"
        for condition in CONDITION_ORDER
        for level in LEVEL_ORDER
        if f"{condition} {level}" in pivot.index
    ]
    pivot = pivot.reindex(ordered_labels)

    fig, ax = plt.subplots(figsize=(7.16, 3.0))
    x = np.arange(len(pivot))
    width = 0.28
    for offset, stat in ((-width, "p50"), (0.0, "p95"), (width, "p99")):
        ax.bar(x + offset, pivot[stat], width=width, color=STAT_COLORS[stat], label=stat)
    ax.axhline(20.0, color="#000000", linewidth=0.8, linestyle="-.", label="20 ms")
    ax.set_ylabel("Modeled latency (ms)", fontsize=8)
    ax.set_xticks(x)
    ax.set_xticklabels(pivot.index, rotation=30, ha="right", fontsize=8)
    ax.tick_params(axis="y", labelsize=8)
    ax.grid(axis="y", linestyle=":", linewidth=0.5, alpha=0.7)
    ax.legend(fontsize=8, ncols=3, loc="upper left")
    fig.tight_layout()
    fig.savefig(path, format="pdf", bbox_inches="tight")
    plt.close(fig)


def _write_crypto_overhead_figure(path: Path, crypto_df: pd.DataFrame) -> None:
    _prepare_matplotlib(path)
    import matplotlib

    matplotlib.use("pdf")
    import matplotlib.pyplot as plt

    plot_df = _sort_conditions(crypto_df.copy())
    plot_df["label"] = plot_df["condition"] + " " + plot_df["security_level"]
    x = np.arange(len(plot_df))
    width = 0.28
    fig, axes = plt.subplots(1, 2, figsize=(7.16, 2.8), sharex=True)
    for ax, metric, title in (
        (axes[0], "handshake_p99_ms", "Handshake p99"),
        (axes[1], "crypto_overhead_p99_ms", "Per-frame crypto p99"),
    ):
        ax.bar(x, plot_df[metric], color=[CONDITION_COLORS.get(value, "#000000") for value in plot_df["condition"]])
        ax.set_title(title, fontsize=8)
        ax.set_ylabel("Latency (ms)", fontsize=8)
        ax.tick_params(axis="y", labelsize=8)
        ax.grid(axis="y", linestyle=":", linewidth=0.5, alpha=0.7)
        ax.set_xticks(x)
        ax.set_xticklabels(plot_df["label"], rotation=35, ha="right", fontsize=7)
    fig.tight_layout()
    fig.savefig(path, format="pdf", bbox_inches="tight")
    plt.close(fig)


def _write_over_budget_heatmap(path: Path, heatmap_df: pd.DataFrame) -> None:
    _prepare_matplotlib(path)
    import matplotlib

    matplotlib.use("pdf")
    import matplotlib.pyplot as plt

    conditions = [condition for condition in CONDITION_ORDER if condition in set(heatmap_df["condition"])]
    fig, axes = plt.subplots(1, len(conditions), figsize=(7.16, 2.6), squeeze=False)
    for ax, condition in zip(axes[0], conditions):
        group = heatmap_df[heatmap_df["condition"] == condition]
        pivot = group.pivot_table(
            index="security_level",
            columns="refresh_rate_hz",
            values="over_budget_percent",
            aggfunc="mean",
        ).reindex(LEVEL_ORDER)
        image = ax.imshow(pivot.to_numpy(dtype=float), aspect="auto", cmap="viridis", vmin=0, vmax=100)
        ax.set_title(condition, fontsize=8)
        ax.set_yticks(np.arange(len(pivot.index)))
        ax.set_yticklabels(pivot.index, fontsize=8)
        ax.set_xticks(np.arange(len(pivot.columns)))
        ax.set_xticklabels([str(int(value)) for value in pivot.columns], fontsize=8)
        ax.set_xlabel("Refresh Hz", fontsize=8)
        for i in range(len(pivot.index)):
            for j in range(len(pivot.columns)):
                value = pivot.iloc[i, j]
                if pd.notna(value):
                    ax.text(j, i, f"{value:.1f}", ha="center", va="center", fontsize=8, color="white")
    axes[0][0].set_ylabel("Security level", fontsize=8)
    cbar = fig.colorbar(image, ax=axes.ravel().tolist(), shrink=0.8)
    cbar.set_label("Over-budget frames (%)", fontsize=8)
    cbar.ax.tick_params(labelsize=8)
    fig.savefig(path, format="pdf", bbox_inches="tight")
    plt.close(fig)


def _write_payload_overhead_figure(path: Path, payload_df: pd.DataFrame) -> None:
    _prepare_matplotlib(path)
    import matplotlib

    matplotlib.use("pdf")
    import matplotlib.pyplot as plt

    plot_df = _sort_conditions(payload_df.copy())
    plot_df["label"] = plot_df["condition"] + " " + plot_df["security_level"]
    y = np.arange(len(plot_df))
    height = 0.24
    fig, ax = plt.subplots(figsize=(7.16, 3.4))
    ax.barh(y - height, plot_df["payload_bytes"], height=height, color="#0072B2", label="Payload bytes")
    ax.barh(y, plot_df["total_overhead_bytes"], height=height, color="#009E73", label="AEAD overhead bytes")
    ax.barh(y + height, plot_df["handshake_bytes"], height=height, color="#D55E00", label="Handshake bytes")
    ax.set_xscale("log")
    ax.set_xlabel("Bytes per 10 min session (log scale)", fontsize=8)
    ax.set_yticks(y)
    ax.set_yticklabels(plot_df["label"], fontsize=8)
    ax.tick_params(axis="x", labelsize=8)
    ax.grid(axis="x", linestyle=":", linewidth=0.5, alpha=0.7)
    ax.legend(fontsize=8, loc="lower right")
    fig.tight_layout()
    fig.savefig(path, format="pdf", bbox_inches="tight")
    plt.close(fig)


def _append_phase5_captions(captions_path: Path) -> None:
    existing = captions_path.read_text(encoding="utf-8") if captions_path.exists() else "# Figure Captions\n"
    existing = existing.split("\n## `latency_cdf_phase5.pdf`", 1)[0].rstrip()
    lines = [
        existing,
        "",
        "## `latency_cdf_phase5.pdf`",
        "",
        "CDF of modeled motion-to-photon budget values using the Phase 3 per-frame trace data. The vertical line marks the 20 ms threshold. Values combine configurable display/tracking, render, and network terms with measured crypto overhead; they are not physical headset motion-to-photon measurements.",
        "",
        "## `latency_tail_plot.pdf`",
        "",
        "Tail summary of modeled motion-to-photon latency by channel condition and NIST security level. Bars show p50, p95, and p99 over the configured Phase 4 matrix cells; the horizontal line marks the 20 ms budget.",
        "",
        "## `crypto_overhead_by_level.pdf`",
        "",
        "Measured cryptographic overhead by condition and security level. The left panel reports session-establishment p99 latency over N=1000 timed handshakes; the right panel reports per-frame measured crypto p99 after aggregating Phase 2 AEAD samples onto the simulated frame cadence.",
        "",
        "## `over_budget_heatmap.pdf`",
        "",
        "Over-budget frame percentage for each condition, security level, and refresh-rate cell in the configured Phase 4 experiment matrix. The metric is computed against the 20 ms modeled budget threshold.",
        "",
        "## `payload_byte_overhead.pdf`",
        "",
        "Payload and byte-overhead comparison for one regenerated 10 minute workload session per condition/security level. Bars compare payload bytes, AEAD nonce/tag overhead bytes, and one-time handshake bytes on a logarithmic axis.",
        "",
    ]
    captions_path.write_text("\n".join(lines), encoding="utf-8")


def _append_phase5_results(results_path: Path, master_df: pd.DataFrame) -> None:
    existing = results_path.read_text(encoding="utf-8") if results_path.exists() else "# Results\n"
    existing = existing.split("\n## Phase 5 IEEE-Ready Analysis", 1)[0].rstrip()
    max_handshake = master_df.loc[master_df["handshake_p99_ms"].idxmax()]
    max_crypto = master_df.loc[master_df["crypto_overhead_p99_ms"].idxmax()]
    max_mtp = master_df.loc[master_df["modeled_mtp_p99_ms"].idxmax()]
    min_over = master_df["over_budget_percent"].min()
    max_over = master_df["over_budget_percent"].max()
    l3_classical = _single_row(master_df, "classical", "L3")
    l3_pqc = _single_row(master_df, "pqc", "L3")
    l3_hybrid = _single_row(master_df, "hybrid", "L3")
    budget_ms = float(master_df["threshold_ms"].iloc[0])
    crypto_budget_percent = (max_crypto["crypto_overhead_p99_ms"] / budget_ms) * 100.0
    lines = [
        existing,
        "",
        "## Phase 5 IEEE-Ready Analysis",
        "",
        "Phase 5 derives the master table and figures from prior empirical CSV outputs. No new timing measurements are introduced in this phase.",
        "",
        f"- Master table coverage: {len(master_df)} rows across {master_df['condition'].nunique()} channel conditions and {master_df['security_level'].nunique()} security levels.",
        f"- Highest handshake p99: {max_handshake['condition']} {max_handshake['security_level']} at {max_handshake['handshake_p99_ms']:.6f} ms (N={int(max_handshake['handshake_n'])} handshakes, {int(max_handshake['handshake_bytes'])} bytes).",
        f"- Highest recurring per-frame crypto p99: {max_crypto['condition']} {max_crypto['security_level']} at {max_crypto['crypto_overhead_p99_ms']:.6f} ms (N={int(max_crypto['frame_count'])} frames), which is {crypto_budget_percent:.4f}% of the {budget_ms:.1f} ms budget.",
        f"- L3 modeled p99 values: classical={l3_classical['modeled_mtp_p99_ms']:.3f} ms, PQC={l3_pqc['modeled_mtp_p99_ms']:.3f} ms, hybrid={l3_hybrid['modeled_mtp_p99_ms']:.3f} ms.",
        f"- L3 per-frame crypto p99 values: classical={l3_classical['crypto_overhead_p99_ms']:.6f} ms, PQC={l3_pqc['crypto_overhead_p99_ms']:.6f} ms, hybrid={l3_hybrid['crypto_overhead_p99_ms']:.6f} ms.",
        f"- Over-budget range across Phase 5 master rows: {min_over:.3f}% to {max_over:.3f}%; the configured stress profile remains near the 20 ms threshold for all conditions.",
        f"- Largest modeled p99 row: {max_mtp['condition']} {max_mtp['security_level']} at {int(max_mtp['refresh_rate_hz'])} Hz/{max_mtp['network_profile']} with p99={max_mtp['modeled_mtp_p99_ms']:.3f} ms.",
        "",
    ]
    results_path.write_text("\n".join(lines), encoding="utf-8")


def _single_row(df: pd.DataFrame, condition: str, security_level: str) -> pd.Series:
    rows = df[(df["condition"] == condition) & (df["security_level"] == security_level)]
    if rows.empty:
        raise ValueError(f"Missing master row for {condition} {security_level}")
    return rows.iloc[0]


def _write_df(df: pd.DataFrame, *targets: Path) -> Path:
    for target in targets:
        df.to_csv(target, index=False)
    return targets[0]


def _write_text(text: str, *targets: Path) -> Path:
    for target in targets:
        target.write_text(text, encoding="utf-8")
    return targets[0]
