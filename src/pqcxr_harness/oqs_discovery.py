from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path

from .config import HarnessConfig
from .run import RunContext


@dataclass(frozen=True)
class MechanismReport:
    kem: list[str]
    sig: list[str]
    required_kem: list[str]
    required_sig: list[str]

    @property
    def missing_kem(self) -> list[str]:
        available = set(self.kem)
        return [name for name in self.required_kem if name not in available]

    @property
    def missing_sig(self) -> list[str]:
        available = set(self.sig)
        return [name for name in self.required_sig if name not in available]

    @property
    def ok(self) -> bool:
        return not self.missing_kem and not self.missing_sig


def discover_mechanisms(config: HarnessConfig) -> MechanismReport:
    import oqs

    return MechanismReport(
        kem=list(oqs.get_enabled_kem_mechanisms()),
        sig=list(oqs.get_enabled_sig_mechanisms()),
        required_kem=config.required_mechanisms("kem"),
        required_sig=config.required_mechanisms("sig"),
    )


def write_mechanism_artifacts(
    config: HarnessConfig,
    run_context: RunContext,
    report: MechanismReport,
) -> None:
    config.paper_dir.mkdir(parents=True, exist_ok=True)
    run_context.run_dir.mkdir(parents=True, exist_ok=True)

    payload = {
        "run_id": run_context.run_id,
        "required": {
            "kem": report.required_kem,
            "sig": report.required_sig,
        },
        "missing": {
            "kem": report.missing_kem,
            "sig": report.missing_sig,
        },
        "available": {
            "kem": report.kem,
            "sig": report.sig,
        },
        "ok": report.ok,
    }

    json_text = json.dumps(payload, indent=2, sort_keys=True) + "\n"
    (run_context.run_dir / "oqs_mechanisms.json").write_text(json_text, encoding="utf-8")
    (config.paper_dir / "oqs_mechanisms.json").write_text(json_text, encoding="utf-8")

    rows = []
    for kind, mechanisms, required in (
        ("kem", report.kem, set(report.required_kem)),
        ("sig", report.sig, set(report.required_sig)),
    ):
        rows.extend(
            {
                "kind": kind,
                "mechanism": mechanism,
                "required_for_study": mechanism in required,
            }
            for mechanism in mechanisms
        )

    for target in (run_context.run_dir / "oqs_mechanisms.csv", config.paper_dir / "oqs_mechanisms.csv"):
        with target.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=["kind", "mechanism", "required_for_study"])
            writer.writeheader()
            writer.writerows(rows)


def assert_required_mechanisms(report: MechanismReport) -> None:
    if report.ok:
        return
    parts = []
    if report.missing_kem:
        parts.append(f"missing KEM mechanisms: {', '.join(report.missing_kem)}")
    if report.missing_sig:
        parts.append(f"missing signature mechanisms: {', '.join(report.missing_sig)}")
    raise RuntimeError("; ".join(parts))

