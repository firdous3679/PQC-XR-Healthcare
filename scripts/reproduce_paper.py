#!/usr/bin/env python
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="Reproduce PQC-XR paper artifacts from the repository root.")
    parser.add_argument("--config", default="configs/default.yaml", help="YAML config path")
    parser.add_argument(
        "--full-rerun",
        action="store_true",
        help="Rerun empirical timing phases before rebuilding derived paper artifacts.",
    )
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parent.parent
    python = repo_root / ".venv" / "bin" / "python"
    if not python.exists():
        python = Path(sys.executable)

    env = os.environ.copy()
    env.setdefault("OQS_INSTALL_PATH", str(repo_root / ".local" / "oqs"))
    env["PATH"] = f"{repo_root / '.venv' / 'bin'}:{env.get('PATH', '')}"

    commands = []
    if args.full_rerun:
        commands.extend(
            [
                [str(python), "-m", "pytest"],
                [str(python), "-m", "pqcxr_harness", "mechanisms", "--config", args.config],
                [str(python), "-m", "pqcxr_harness", "microbench", "--config", args.config],
                [str(python), "-m", "pqcxr_harness", "workload", "--config", args.config],
                [str(python), "-m", "pqcxr_harness", "secure-channel", "--config", args.config],
                [str(python), "-m", "pqcxr_harness", "xr-session", "--config", args.config],
                [str(python), "-m", "pqcxr_harness", "matrix", "--config", args.config],
            ]
        )
    else:
        commands.extend(
            [
                [str(python), "-m", "pytest"],
                [str(python), "-m", "pqcxr_harness", "workload", "--config", args.config],
                [str(python), "-m", "pqcxr_harness", "xr-session", "--config", args.config],
                [str(python), "-m", "pqcxr_harness", "matrix", "--config", args.config],
            ]
        )
    commands.append([str(python), "-m", "pqcxr_harness", "analysis", "--config", args.config])

    for command in commands:
        print("+ " + " ".join(command), flush=True)
        subprocess.run(command, cwd=repo_root, env=env, check=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
