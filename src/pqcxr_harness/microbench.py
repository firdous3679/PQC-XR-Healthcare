from __future__ import annotations

import json
import logging
import os
import time
from collections.abc import Callable
from dataclasses import asdict
from pathlib import Path
from typing import Any

import pandas as pd
import psutil

from .config import HarnessConfig
from .latex import booktabs_table
from .primitives import PrimitiveSpec, classical_specs, make_operation, pqc_kem_specs, pqc_sig_specs
from .run import RunContext
from .stats import summarize_ns

LOGGER = logging.getLogger(__name__)


def attempt_cpu_pin(core: int | None) -> str:
    if core is None:
        return "not_requested"
    process = psutil.Process()
    try:
        process.cpu_affinity([core])
    except AttributeError:
        return "unsupported_by_psutil_on_this_os"
    except (OSError, ValueError, psutil.Error) as exc:
        return f"failed:{exc}"
    return f"pinned_to_core_{core}"


def run_microbenchmark(
    config: HarnessConfig,
    run_context: RunContext,
    iterations: int | None = None,
    warmup: int | None = None,
) -> pd.DataFrame:
    iteration_count = int(iterations or config.raw["measurement"]["primitive_iterations_min"])
    warmup_count = int(warmup if warmup is not None else config.raw["measurement"]["warmup_iterations"])
    if iteration_count < 1000:
        raise ValueError("Phase 1 timing requires N >= 1000 iterations.")
    if warmup_count < 0:
        raise ValueError("Warmup iterations must be non-negative.")

    pin_status = attempt_cpu_pin(config.raw.get("environment", {}).get("pin_cpu_core"))
    LOGGER.info("cpu pin status: %s", pin_status)

    specs = (
        pqc_kem_specs(config.required_mechanisms("kem"))
        + pqc_sig_specs(config.required_mechanisms("sig"))
        + classical_specs()
    )

    rows: list[dict[str, Any]] = []
    raw_rows: list[dict[str, Any]] = []
    for spec in specs:
        LOGGER.info("benchmarking %s %s %s", spec.variant, spec.primitive, spec.operation)
        samples = _time_operation(spec, iteration_count, warmup_count)
        summary = summarize_ns(samples)
        row = {
            **asdict(spec),
            **summary,
            "unit": "ms",
            "statistic_type": "per_operation_latency",
            "warmup_n": warmup_count,
            "clock": "time.perf_counter_ns",
            "cpu_pin_status": pin_status,
        }
        rows.append(row)
        raw_rows.extend(
            {
                "family": spec.family,
                "primitive": spec.primitive,
                "variant": spec.variant,
                "operation": spec.operation,
                "sample_index": index,
                "elapsed_ns": elapsed_ns,
                "elapsed_ms": elapsed_ns / 1_000_000.0,
            }
            for index, elapsed_ns in enumerate(samples)
        )

    df = pd.DataFrame(rows)
    raw_df = pd.DataFrame(raw_rows)
    write_microbenchmark_artifacts(config, run_context, df, raw_df)
    return df


def _time_operation(spec: PrimitiveSpec, iterations: int, warmup: int) -> list[int]:
    resource, operation = make_operation(spec)
    try:
        return _time_callable(operation, iterations, warmup)
    finally:
        free = getattr(resource, "free", None)
        if callable(free):
            free()


def _time_callable(operation: Callable[[], None], iterations: int, warmup: int) -> list[int]:
    samples: list[int] = []
    total = warmup + iterations
    for index in range(total):
        start = time.perf_counter_ns()
        operation()
        elapsed = time.perf_counter_ns() - start
        if index >= warmup:
            samples.append(elapsed)
    return samples


def write_microbenchmark_artifacts(
    config: HarnessConfig,
    run_context: RunContext,
    df: pd.DataFrame,
    raw_df: pd.DataFrame,
) -> None:
    config.paper_dir.mkdir(parents=True, exist_ok=True)
    config.figures_dir.mkdir(parents=True, exist_ok=True)
    run_context.run_dir.mkdir(parents=True, exist_ok=True)

    csv_targets = [
        run_context.run_dir / "microbench_primitives.csv",
        config.paper_dir / "microbench_primitives.csv",
    ]
    for target in csv_targets:
        df.to_csv(target, index=False)
    for target in (
        run_context.run_dir / "microbench_raw_samples.csv",
        config.paper_dir / "microbench_raw_samples.csv",
    ):
        raw_df.to_csv(target, index=False)

    table_df = df[
        [
            "family",
            "variant",
            "operation",
            "n",
            "mean_ms",
            "std_ms",
            "cv",
            "p50_ms",
            "p95_ms",
            "p99_ms",
            "public_key_bytes",
            "ciphertext_bytes",
            "signature_bytes",
        ]
    ].copy()
    for column in ("mean_ms", "std_ms", "cv", "p50_ms", "p95_ms", "p99_ms"):
        table_df[column] = table_df[column].map(lambda value: f"{value:.6f}")
    for column in ("public_key_bytes", "ciphertext_bytes", "signature_bytes"):
        table_df[column] = table_df[column].fillna("").map(lambda value: "" if value == "" else f"{int(value)}")
    headers = [
        "Family",
        "Variant",
        "Operation",
        "N",
        "Mean ms",
        "Std ms",
        "CV",
        "p50 ms",
        "p95 ms",
        "p99 ms",
        "PK B",
        "CT B",
        "Sig B",
    ]
    rows = table_df.values.tolist()
    latex = booktabs_table(headers, rows)
    (config.paper_dir / "microbench_primitives.tex").write_text(latex, encoding="utf-8")
    (run_context.run_dir / "microbench_primitives.tex").write_text(latex, encoding="utf-8")

    figure_data = df[["family", "primitive", "variant", "operation", "n", "p50_ms", "p95_ms", "p99_ms"]].copy()
    figure_data.to_csv(config.paper_dir / "primitive_cost_figure_data.csv", index=False)
    figure_data.to_csv(run_context.run_dir / "primitive_cost_figure_data.csv", index=False)
    _write_primitive_cost_figure(config.paper_dir / "primitive_costs.pdf", figure_data)
    _write_primitive_cost_figure(config.figures_dir / "primitive_costs.pdf", figure_data)

    results_md = _build_results_md(df)
    (config.paper_dir / "RESULTS.md").write_text(results_md, encoding="utf-8")
    manifest = {
        "run_id": run_context.run_id,
        "microbenchmark_csv": str(config.paper_dir / "microbench_primitives.csv"),
        "microbenchmark_latex": str(config.paper_dir / "microbench_primitives.tex"),
        "raw_samples_csv": str(config.paper_dir / "microbench_raw_samples.csv"),
        "figure_pdf": str(config.paper_dir / "primitive_costs.pdf"),
        "figure_data": str(config.paper_dir / "primitive_cost_figure_data.csv"),
    }
    (run_context.run_dir / "microbench_manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def _write_primitive_cost_figure(path: Path, figure_data: pd.DataFrame) -> None:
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

    plot_df = figure_data.copy()
    plot_df["label"] = plot_df["variant"] + " " + plot_df["operation"]
    plot_df = plot_df.sort_values(["family", "primitive", "variant", "operation"])

    colors = {"p50_ms": "#0072B2", "p95_ms": "#009E73", "p99_ms": "#D55E00"}
    fig, ax = plt.subplots(figsize=(7.16, 4.4))
    y_positions = range(len(plot_df))
    height = 0.24
    offsets = {"p50_ms": -height, "p95_ms": 0.0, "p99_ms": height}
    for stat, label in (("p50_ms", "p50"), ("p95_ms", "p95"), ("p99_ms", "p99")):
        ax.barh(
            [y + offsets[stat] for y in y_positions],
            plot_df[stat],
            height=height,
            label=label,
            color=colors[stat],
        )
    ax.set_yticks(list(y_positions))
    ax.set_yticklabels(plot_df["label"], fontsize=8)
    ax.set_xlabel("Per-operation latency (ms)", fontsize=8)
    ax.set_xscale("log")
    ax.tick_params(axis="x", labelsize=8)
    ax.grid(axis="x", linestyle=":", linewidth=0.6, alpha=0.7)
    ax.legend(fontsize=8, loc="lower right")
    fig.tight_layout()
    fig.savefig(path, format="pdf", bbox_inches="tight")
    plt.close(fig)


def _build_results_md(df: pd.DataFrame) -> str:
    lines = [
        "# Results",
        "",
        "## Phase 1 Primitive Microbenchmark",
        "",
        "All Phase 1 timing values are empirical per-operation primitive costs measured with `time.perf_counter_ns`; they are not physical headset motion-to-photon measurements.",
        "",
    ]
    for _, row in df.sort_values(["family", "primitive", "variant", "operation"]).iterrows():
        variant = row["variant"]
        operation = row["operation"]
        n = int(row["n"])
        lines.append(
            f"- {variant} {operation}: p50={row['p50_ms']:.6f} ms, "
            f"p95={row['p95_ms']:.6f} ms, p99={row['p99_ms']:.6f} ms "
            f"(N={n}, mean={row['mean_ms']:.6f} ms, std={row['std_ms']:.6f} ms, CV={row['cv']:.4f})."
        )
    lines.append("")
    return "\n".join(lines)
