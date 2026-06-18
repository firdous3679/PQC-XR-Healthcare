from __future__ import annotations

import importlib.metadata
import csv
import json
import platform
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import psutil

from .config import HarnessConfig
from .run import RunContext


def _run_text(args: list[str], cwd: Path | None = None) -> str | None:
    try:
        completed = subprocess.run(
            args,
            cwd=cwd,
            check=False,
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if completed.returncode != 0:
        return None
    return completed.stdout.strip()


def _mac_cpu_brand() -> str | None:
    if platform.system() != "Darwin":
        return None
    brand = _run_text(["sysctl", "-n", "machdep.cpu.brand_string"])
    if brand:
        return brand

    profile = _run_text(["system_profiler", "SPHardwareDataType"])
    if not profile:
        return None
    values = _parse_system_profiler_hardware(profile)
    chip = values.get("Chip")
    model = values.get("Model Name")
    if chip and model:
        return f"{chip} ({model})"
    return chip or model


def _parse_system_profiler_hardware(text: str) -> dict[str, str]:
    allowed_keys = {"Model Name", "Model Identifier", "Chip", "Total Number of Cores", "Memory"}
    values: dict[str, str] = {}
    for line in text.splitlines():
        stripped = line.strip()
        if ":" not in stripped:
            continue
        key, value = stripped.split(":", 1)
        if key in allowed_keys:
            values[key] = value.strip()
    return values


def _openssl_version() -> str | None:
    openssl = shutil.which("openssl")
    if openssl is None:
        return None
    return _run_text([openssl, "version"])


def _package_version(name: str) -> str | None:
    try:
        return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return None


def capture_environment(config: HarnessConfig, run_context: RunContext) -> dict[str, Any]:
    import oqs

    cpu_brand = _mac_cpu_brand() or platform.processor() or platform.machine()
    ram_gib = psutil.virtual_memory().total / (1024**3)
    git_commit = _run_text(["git", "rev-parse", "HEAD"], cwd=config.repo_root)
    git_dirty = _run_text(["git", "status", "--short"], cwd=config.repo_root)

    payload: dict[str, Any] = {
        "captured_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": run_context.run_id,
        "host": platform.node(),
        "os": {
            "system": platform.system(),
            "release": platform.release(),
            "version": platform.version(),
            "machine": platform.machine(),
        },
        "cpu": {
            "model": cpu_brand,
            "logical_cores": psutil.cpu_count(logical=True),
            "physical_cores": psutil.cpu_count(logical=False),
        },
        "ram_gib": round(ram_gib, 2),
        "python": sys.version.replace("\n", " "),
        "libraries": {
            "liboqs": oqs.oqs_version(),
            "liboqs_python": oqs.oqs_python_version(),
            "openssl": _openssl_version(),
            "cryptography": _package_version("cryptography"),
            "numpy": _package_version("numpy"),
            "pandas": _package_version("pandas"),
            "scipy": _package_version("scipy"),
            "matplotlib": _package_version("matplotlib"),
        },
        "oqs_install_path": str(config.oqs_install_path),
        "git": {
            "commit": git_commit or "unavailable",
            "dirty": bool(git_dirty),
        },
        "caveats": list(config.raw.get("environment", {}).get("notes", [])),
    }
    return payload


def write_environment_artifacts(
    config: HarnessConfig,
    run_context: RunContext,
    environment: dict[str, Any],
) -> None:
    run_context.run_dir.mkdir(parents=True, exist_ok=True)
    config.paper_dir.mkdir(parents=True, exist_ok=True)

    env_json = run_context.run_dir / "environment.json"
    env_json.write_text(json.dumps(environment, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    table_rows = [
        ("Run ID", f"`{environment['run_id']}`"),
        ("Captured at (UTC)", environment["captured_at_utc"]),
        ("CPU", environment["cpu"]["model"]),
        (
            "Physical / logical cores",
            f"{environment['cpu']['physical_cores']} / {environment['cpu']['logical_cores']}",
        ),
        ("RAM", f"{environment['ram_gib']:.2f} GiB"),
        ("OS", f"{environment['os']['system']} {environment['os']['release']} ({environment['os']['machine']})"),
        ("Python", environment["python"]),
        ("liboqs", environment["libraries"]["liboqs"]),
        ("oqs-python", environment["libraries"]["liboqs_python"]),
        ("OpenSSL", environment["libraries"]["openssl"]),
        ("cryptography", environment["libraries"]["cryptography"]),
        (
            "numpy / pandas / scipy",
            f"{environment['libraries']['numpy']} / {environment['libraries']['pandas']} / {environment['libraries']['scipy']}",
        ),
        ("matplotlib", environment["libraries"]["matplotlib"]),
        ("Git commit", f"`{environment['git']['commit']}`"),
        ("Git dirty at capture", str(environment["git"]["dirty"])),
        ("OQS install path", f"`{environment['oqs_install_path']}`"),
    ]

    lines = [
        "# Experimental Environment",
        "",
        "This table is generated by the Phase 0 environment-capture command. Absolute latencies are platform-dependent; the robust study claim is relative overhead across cryptographic conditions.",
        "",
        "| Field | Value |",
        "|---|---|",
    ]
    lines.extend(f"| {field} | {value} |" for field, value in table_rows)
    lines.extend(["", "## Caveats", ""])
    for caveat in environment["caveats"]:
        lines.append(f"- {caveat}")
    lines.append("")
    (config.paper_dir / "ENVIRONMENT.md").write_text("\n".join(lines), encoding="utf-8")

    for target in (run_context.run_dir / "environment.csv", config.paper_dir / "environment.csv"):
        with target.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(["field", "value"])
            writer.writerows((field, value.replace("`", "")) for field, value in table_rows)

    latex_lines = [
        "\\begin{tabular}{ll}",
        "\\toprule",
        "Field & Value \\\\",
        "\\midrule",
    ]
    latex_lines.extend(f"{_latex_escape(field)} & {_latex_escape(value.replace('`', ''))} \\\\" for field, value in table_rows)
    latex_lines.extend(["\\bottomrule", "\\end{tabular}", ""])
    (config.paper_dir / "environment.tex").write_text("\n".join(latex_lines), encoding="utf-8")


def _latex_escape(value: str) -> str:
    replacements = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }
    return "".join(replacements.get(char, char) for char in value)
