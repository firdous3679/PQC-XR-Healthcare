from __future__ import annotations

import argparse
import logging
from pathlib import Path

from .analysis import run_phase5_analysis
from .config import load_config
from .environment import capture_environment, write_environment_artifacts
from .experiment_matrix import run_experiment_matrix
from .microbench import run_microbenchmark
from .oqs_discovery import assert_required_mechanisms, discover_mechanisms, write_mechanism_artifacts
from .run import configure_logging, configure_oqs_environment, make_run_context
from .secure_channel import run_secure_channel_benchmark
from .workload import write_workload_artifacts
from .xr_session import run_xr_session_simulation


def _common_setup(config_path: str, label: str):
    config = load_config(config_path)
    config.results_dir.mkdir(parents=True, exist_ok=True)
    config.paper_dir.mkdir(parents=True, exist_ok=True)
    config.figures_dir.mkdir(parents=True, exist_ok=True)
    configure_oqs_environment(config)
    run_context = make_run_context(config, label=label)
    configure_logging(run_context.log_path)
    logging.info("created run context %s at %s", run_context.run_id, run_context.run_dir)
    return config, run_context


def cmd_env(args: argparse.Namespace) -> int:
    config, run_context = _common_setup(args.config, "env")
    environment = capture_environment(config, run_context)
    write_environment_artifacts(config, run_context, environment)
    print(f"wrote {Path(config.paper_dir / 'ENVIRONMENT.md')}")
    print(f"run_id={run_context.run_id}")
    return 0


def cmd_mechanisms(args: argparse.Namespace) -> int:
    config, run_context = _common_setup(args.config, "mechanisms")
    environment = capture_environment(config, run_context)
    write_environment_artifacts(config, run_context, environment)

    report = discover_mechanisms(config)
    write_mechanism_artifacts(config, run_context, report)
    assert_required_mechanisms(report)

    print(f"liboqs={environment['libraries']['liboqs']} oqs-python={environment['libraries']['liboqs_python']}")
    print(f"enabled_kem_count={len(report.kem)} enabled_sig_count={len(report.sig)}")
    print("required_kem=" + ", ".join(report.required_kem))
    print("required_sig=" + ", ".join(report.required_sig))
    print(f"wrote {Path(config.paper_dir / 'ENVIRONMENT.md')}")
    print(f"wrote {Path(config.paper_dir / 'oqs_mechanisms.csv')}")
    print(f"run_id={run_context.run_id}")
    return 0


def cmd_microbench(args: argparse.Namespace) -> int:
    config, run_context = _common_setup(args.config, "microbench")
    environment = capture_environment(config, run_context)
    write_environment_artifacts(config, run_context, environment)

    report = discover_mechanisms(config)
    write_mechanism_artifacts(config, run_context, report)
    assert_required_mechanisms(report)

    df = run_microbenchmark(
        config,
        run_context,
        iterations=args.iterations,
        warmup=args.warmup,
    )
    print(f"benchmarked_rows={len(df)}")
    print(f"wrote {Path(config.paper_dir / 'microbench_primitives.csv')}")
    print(f"wrote {Path(config.paper_dir / 'microbench_primitives.tex')}")
    print(f"wrote {Path(config.paper_dir / 'RESULTS.md')}")
    print(f"wrote {Path(config.paper_dir / 'primitive_costs.pdf')}")
    print(f"run_id={run_context.run_id}")
    return 0


def cmd_workload(args: argparse.Namespace) -> int:
    config, run_context = _common_setup(args.config, "workload")
    environment = capture_environment(config, run_context)
    write_environment_artifacts(config, run_context, environment)
    manifest = write_workload_artifacts(config, run_context)
    print(f"workload_messages={manifest['total_message_count']}")
    print(f"workload_bytes={manifest['total_bytes']}")
    print(f"wrote {Path(config.paper_dir / 'WORKLOAD_MANIFEST.json')}")
    print(f"wrote {Path(config.paper_dir / 'WORKLOAD_MANIFEST.csv')}")
    print(f"wrote {Path(config.paper_dir / 'WORKLOAD_MANIFEST.tex')}")
    print(f"wrote {Path(config.paper_dir / 'WORKLOAD.md')}")
    print(f"run_id={run_context.run_id}")
    return 0


def cmd_secure_channel(args: argparse.Namespace) -> int:
    config, run_context = _common_setup(args.config, "secure-channel")
    environment = capture_environment(config, run_context)
    write_environment_artifacts(config, run_context, environment)
    handshake_df, frame_df = run_secure_channel_benchmark(
        config,
        run_context,
        handshake_iterations=args.handshake_iterations,
        handshake_warmup=args.handshake_warmup,
    )
    print(f"handshake_rows={len(handshake_df)}")
    print(f"per_frame_rows={len(frame_df)}")
    print(f"wrote {Path(config.paper_dir / 'handshake_costs.csv')}")
    print(f"wrote {Path(config.paper_dir / 'handshake_costs.tex')}")
    print(f"wrote {Path(config.paper_dir / 'per_frame_crypto_costs.csv')}")
    print(f"wrote {Path(config.paper_dir / 'per_frame_crypto_costs.tex')}")
    print(f"wrote {Path(config.paper_dir / 'RESULTS.md')}")
    print(f"run_id={run_context.run_id}")
    return 0


def cmd_xr_session(args: argparse.Namespace) -> int:
    config, run_context = _common_setup(args.config, "xr-session")
    environment = capture_environment(config, run_context)
    write_environment_artifacts(config, run_context, environment)
    trace_df, summary_df = run_xr_session_simulation(config, run_context)
    print(f"frame_trace_rows={len(trace_df)}")
    print(f"summary_rows={len(summary_df)}")
    print(f"wrote {Path(config.paper_dir / 'frame_latency_traces.csv')}")
    print(f"wrote {Path(config.paper_dir / 'over_budget_rates.csv')}")
    print(f"wrote {Path(config.paper_dir / 'over_budget_rates.tex')}")
    print(f"wrote {Path(config.paper_dir / 'latency_cdf.pdf')}")
    print(f"wrote {Path(config.paper_dir / 'RESULTS.md')}")
    print(f"run_id={run_context.run_id}")
    return 0


def cmd_matrix(args: argparse.Namespace) -> int:
    config, run_context = _common_setup(args.config, "matrix")
    environment = capture_environment(config, run_context)
    write_environment_artifacts(config, run_context, environment)
    session_df, aggregate_df, coverage_df = run_experiment_matrix(config, run_context)
    print(f"matrix_session_rows={len(session_df)}")
    print(f"matrix_aggregate_rows={len(aggregate_df)}")
    print(f"matrix_coverage_rows={len(coverage_df)}")
    print(f"wrote {Path(config.paper_dir / 'experiment_matrix_session_summary.csv')}")
    print(f"wrote {Path(config.paper_dir / 'experiment_matrix_aggregate.csv')}")
    print(f"wrote {Path(config.paper_dir / 'experiment_matrix_coverage.csv')}")
    print(f"wrote {Path(config.paper_dir / 'EXPERIMENT_MATRIX.md')}")
    print(f"run_id={run_context.run_id}")
    return 0


def cmd_analysis(args: argparse.Namespace) -> int:
    config, run_context = _common_setup(args.config, "analysis")
    environment = capture_environment(config, run_context)
    write_environment_artifacts(config, run_context, environment)
    outputs = run_phase5_analysis(config, run_context)
    print(f"wrote {outputs['master_csv']}")
    print(f"wrote {outputs['master_tex']}")
    print(f"wrote {Path(config.paper_dir / 'latency_cdf_phase5.pdf')}")
    print(f"wrote {Path(config.paper_dir / 'latency_tail_plot.pdf')}")
    print(f"wrote {Path(config.paper_dir / 'crypto_overhead_by_level.pdf')}")
    print(f"wrote {Path(config.paper_dir / 'over_budget_heatmap.pdf')}")
    print(f"wrote {Path(config.paper_dir / 'payload_byte_overhead.pdf')}")
    print(f"run_id={run_context.run_id}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="PQC XR healthcare measurement harness")
    parent = argparse.ArgumentParser(add_help=False)
    parent.add_argument("--config", default="configs/default.yaml", help="Path to YAML config")
    subparsers = parser.add_subparsers(dest="command", required=True)

    env_parser = subparsers.add_parser(
        "env",
        parents=[parent],
        help="Capture environment and write paper/ENVIRONMENT.md",
    )
    env_parser.set_defaults(func=cmd_env)

    mechanisms_parser = subparsers.add_parser(
        "mechanisms",
        parents=[parent],
        help="Print and persist enabled OQS mechanisms required by the study",
    )
    mechanisms_parser.set_defaults(func=cmd_mechanisms)

    microbench_parser = subparsers.add_parser(
        "microbench",
        parents=[parent],
        help="Run Phase 1 primitive microbenchmarks and write paper artifacts",
    )
    microbench_parser.add_argument("--iterations", type=int, default=None, help="Timed iterations per operation; must be >= 1000")
    microbench_parser.add_argument("--warmup", type=int, default=None, help="Warmup iterations discarded before timing")
    microbench_parser.set_defaults(func=cmd_microbench)

    workload_parser = subparsers.add_parser(
        "workload",
        parents=[parent],
        help="Generate Phase 2a synthetic workload manifest without storing payload bytes",
    )
    workload_parser.set_defaults(func=cmd_workload)

    secure_channel_parser = subparsers.add_parser(
        "secure-channel",
        parents=[parent],
        help="Run Phase 2 session-establishment and AEAD workload measurements",
    )
    secure_channel_parser.add_argument(
        "--handshake-iterations",
        type=int,
        default=None,
        help="Timed handshakes per condition/security level; must be >= 1000",
    )
    secure_channel_parser.add_argument(
        "--handshake-warmup",
        type=int,
        default=None,
        help="Warmup handshakes discarded before timing",
    )
    secure_channel_parser.set_defaults(func=cmd_secure_channel)

    xr_session_parser = subparsers.add_parser(
        "xr-session",
        parents=[parent],
        help="Run Phase 3 simulated XR session budget model using measured crypto overhead",
    )
    xr_session_parser.set_defaults(func=cmd_xr_session)

    matrix_parser = subparsers.add_parser(
        "matrix",
        parents=[parent],
        help="Run Phase 4 repeated experiment matrix and coverage aggregation",
    )
    matrix_parser.set_defaults(func=cmd_matrix)

    analysis_parser = subparsers.add_parser(
        "analysis",
        parents=[parent],
        help="Run Phase 5 derived analysis, master table, and IEEE-sized figures",
    )
    analysis_parser.set_defaults(func=cmd_analysis)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))
