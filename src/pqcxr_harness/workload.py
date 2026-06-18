from __future__ import annotations

import csv
import hashlib
import json
import math
import struct
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

import numpy as np

from .config import HarnessConfig
from .latex import booktabs_table
from .run import RunContext


@dataclass(frozen=True)
class WorkloadMessage:
    message_class: str
    payload: bytes
    scheduled_time_s: float


@dataclass(frozen=True)
class WorkloadRecord:
    message_class: str
    scheduled_time_s: float
    size_bytes: int
    payload_sha256: str


def iter_workload(config: HarnessConfig) -> Iterable[WorkloadMessage]:
    workload = config.raw["workload"]
    seed = int(workload.get("seed", config.seed))
    rng = np.random.default_rng(seed)
    session_length_s = float(workload["session_length_s"])
    refresh_rate_hz = float(workload["refresh_rate_hz"])
    messages: list[tuple[float, int, str, bytes]] = []
    classes = workload["classes"]

    if classes["pose_tracking"].get("enabled", True):
        messages.extend(_pose_messages(rng, session_length_s, refresh_rate_hz, classes["pose_tracking"]))
    if classes["interaction_event"].get("enabled", True):
        messages.extend(_interaction_messages(rng, session_length_s, classes["interaction_event"]))
    if classes["twin_asset_delta"].get("enabled", True):
        messages.extend(_periodic_variable_messages(rng, session_length_s, classes["twin_asset_delta"], "twin_asset_delta", 2))
    if classes["imaging_payload"].get("enabled", False):
        messages.extend(_periodic_variable_messages(rng, session_length_s, classes["imaging_payload"], "imaging_payload", 3))
    if classes["session_auth"].get("enabled", True):
        messages.extend(_auth_messages(rng, session_length_s, classes["session_auth"]))

    for scheduled_time_s, priority, message_class, payload in sorted(messages, key=lambda item: (item[0], item[1], item[2])):
        yield WorkloadMessage(message_class=message_class, payload=payload, scheduled_time_s=scheduled_time_s)


def workload_records(config: HarnessConfig) -> list[WorkloadRecord]:
    return [
        WorkloadRecord(
            message_class=message.message_class,
            scheduled_time_s=message.scheduled_time_s,
            size_bytes=len(message.payload),
            payload_sha256=hashlib.sha256(message.payload).hexdigest(),
        )
        for message in iter_workload(config)
    ]


def build_workload_manifest(config: HarnessConfig, records: list[WorkloadRecord]) -> dict[str, Any]:
    workload = config.raw["workload"]
    class_counts = Counter(record.message_class for record in records)
    class_bytes = Counter()
    class_min: dict[str, int] = {}
    class_max: dict[str, int] = {}
    for record in records:
        class_bytes[record.message_class] += record.size_bytes
        class_min[record.message_class] = min(class_min.get(record.message_class, record.size_bytes), record.size_bytes)
        class_max[record.message_class] = max(class_max.get(record.message_class, record.size_bytes), record.size_bytes)

    per_class = []
    for message_class in sorted(class_counts):
        count = class_counts[message_class]
        total_bytes = class_bytes[message_class]
        per_class.append(
            {
                "message_class": message_class,
                "count": count,
                "total_bytes": total_bytes,
                "mean_size_bytes": total_bytes / count if count else 0.0,
                "min_size_bytes": class_min[message_class],
                "max_size_bytes": class_max[message_class],
                "parameters": workload["classes"][message_class],
            }
        )

    return {
        "seed": int(workload.get("seed", config.seed)),
        "session_length_s": float(workload["session_length_s"]),
        "refresh_rate_hz": float(workload["refresh_rate_hz"]),
        "total_message_count": len(records),
        "total_bytes": sum(record.size_bytes for record in records),
        "stored_payload_bytes": 0,
        "regeneration_note": "Payload bytes are generated procedurally from the seed and YAML parameters; generated payloads are not stored.",
        "configured_classes": workload["classes"],
        "per_class": per_class,
    }


def write_workload_artifacts(config: HarnessConfig, run_context: RunContext) -> dict[str, Any]:
    records = workload_records(config)
    manifest = build_workload_manifest(config, records)
    config.paper_dir.mkdir(parents=True, exist_ok=True)
    run_context.run_dir.mkdir(parents=True, exist_ok=True)

    json_text = json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    for target in (config.paper_dir / "WORKLOAD_MANIFEST.json", run_context.run_dir / "WORKLOAD_MANIFEST.json"):
        target.write_text(json_text, encoding="utf-8")

    rows = [
        {
            "message_class": item["message_class"],
            "count": item["count"],
            "total_bytes": item["total_bytes"],
            "mean_size_bytes": f"{item['mean_size_bytes']:.2f}",
            "min_size_bytes": item["min_size_bytes"],
            "max_size_bytes": item["max_size_bytes"],
        }
        for item in manifest["per_class"]
    ]
    for target in (config.paper_dir / "WORKLOAD_MANIFEST.csv", run_context.run_dir / "WORKLOAD_MANIFEST.csv"):
        with target.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(
                handle,
                fieldnames=[
                    "message_class",
                    "count",
                    "total_bytes",
                    "mean_size_bytes",
                    "min_size_bytes",
                    "max_size_bytes",
                ],
            )
            writer.writeheader()
            writer.writerows(rows)

    latex = booktabs_table(
        ["Class", "Count", "Total bytes", "Mean size B", "Min B", "Max B"],
        [
            [
                row["message_class"],
                row["count"],
                row["total_bytes"],
                row["mean_size_bytes"],
                row["min_size_bytes"],
                row["max_size_bytes"],
            ]
            for row in rows
        ],
    )
    for target in (config.paper_dir / "WORKLOAD_MANIFEST.tex", run_context.run_dir / "WORKLOAD_MANIFEST.tex"):
        target.write_text(latex, encoding="utf-8")

    workload_md = _build_workload_md(manifest)
    (config.paper_dir / "WORKLOAD.md").write_text(workload_md, encoding="utf-8")
    (run_context.run_dir / "WORKLOAD.md").write_text(workload_md, encoding="utf-8")
    return manifest


def _pose_messages(
    rng: np.random.Generator,
    session_length_s: float,
    refresh_rate_hz: float,
    params: dict[str, Any],
) -> list[tuple[float, int, str, bytes]]:
    target_size = int(params["target_size_bytes"])
    frame_count = int(math.floor(session_length_s * refresh_rate_hz))
    messages = []
    for frame_id in range(frame_count):
        scheduled_time_s = frame_id / refresh_rate_hz
        position = rng.normal(0.0, 1.0, size=3).astype(np.float32)
        quat = rng.normal(0.0, 1.0, size=4)
        quat = (quat / np.linalg.norm(quat)).astype(np.float32)
        header = struct.pack(
            "<d7fII",
            scheduled_time_s,
            float(position[0]),
            float(position[1]),
            float(position[2]),
            float(quat[0]),
            float(quat[1]),
            float(quat[2]),
            float(quat[3]),
            frame_id,
            1,
        )
        messages.append((scheduled_time_s, 0, "pose_tracking", _pad_payload(rng, header, target_size)))
    return messages


def _interaction_messages(
    rng: np.random.Generator,
    session_length_s: float,
    params: dict[str, Any],
) -> list[tuple[float, int, str, bytes]]:
    rate = float(params["rate_per_s"])
    if rate <= 0:
        return []
    messages = []
    t = float(rng.exponential(1.0 / rate))
    event_id = 0
    while t < session_length_s:
        size = _sample_size(rng, params["size_model"])
        event_type = int(rng.integers(1, 16))
        target_id = int(rng.integers(1, 2**31 - 1))
        header = struct.pack("<dIII", t, event_id, event_type, target_id)
        messages.append((t, 1, "interaction_event", _pad_payload(rng, header, size)))
        event_id += 1
        t += float(rng.exponential(1.0 / rate))
    return messages


def _periodic_variable_messages(
    rng: np.random.Generator,
    session_length_s: float,
    params: dict[str, Any],
    message_class: str,
    priority: int,
) -> list[tuple[float, int, str, bytes]]:
    interval_s = float(params["interval_s"])
    if interval_s <= 0:
        return []
    messages = []
    index = 0
    t = interval_s
    while t < session_length_s:
        size = _sample_size(rng, params["size_model"])
        object_id = int(rng.integers(1, 2**31 - 1))
        version = int(rng.integers(1, 2**31 - 1))
        header = struct.pack("<dIIQ", t, index, object_id, version)
        messages.append((t, priority, message_class, _pad_payload(rng, header, size)))
        index += 1
        t += interval_s
    return messages


def _auth_messages(
    rng: np.random.Generator,
    session_length_s: float,
    params: dict[str, Any],
) -> list[tuple[float, int, str, bytes]]:
    target_size = int(params["target_size_bytes"])
    reauth_interval_s = float(params["reauth_interval_s"])
    t = float(params.get("initial_time_s", 0.0))
    messages = []
    index = 0
    while t < session_length_s:
        nonce = int(rng.integers(0, 2**63 - 1))
        header = struct.pack("<dIQ", t, index, nonce)
        messages.append((t, -1, "session_auth", _pad_payload(rng, header, target_size)))
        index += 1
        if reauth_interval_s <= 0:
            break
        t += reauth_interval_s
    return messages


def _sample_size(rng: np.random.Generator, model: dict[str, Any]) -> int:
    distribution = model["distribution"]
    min_bytes = int(model["min_bytes"])
    max_bytes = int(model["max_bytes"])
    if distribution == "bounded_uniform_int":
        return int(rng.integers(min_bytes, max_bytes + 1))
    if distribution == "bounded_lognormal":
        median = float(model["median_bytes"])
        sigma = float(model["sigma"])
        size = int(round(rng.lognormal(mean=math.log(median), sigma=sigma)))
        return max(min_bytes, min(max_bytes, size))
    raise ValueError(f"Unsupported size distribution: {distribution}")


def _pad_payload(rng: np.random.Generator, header: bytes, target_size: int) -> bytes:
    if len(header) > target_size:
        raise ValueError(f"Header length {len(header)} exceeds target payload size {target_size}.")
    return header + rng.bytes(target_size - len(header))


def _build_workload_md(manifest: dict[str, Any]) -> str:
    stats_by_class = {item["message_class"]: item for item in manifest["per_class"]}
    configured_classes = manifest.get("configured_classes") or {
        item["message_class"]: item["parameters"] for item in manifest["per_class"]
    }
    lines = [
        "# Synthetic XR Workload",
        "",
        "This workload is a procedural, seed-driven emulation of an XR medical-training data stream. It stores the seed, YAML parameters, aggregate manifest, and per-class totals; generated payload bytes are regenerated on demand and are not stored. No PHI, patient data, or human-subject data are used.",
        "",
        "The workload models message size and cadence, not clinical semantics. Crypto overhead in this harness depends on payload size, message rate, channel condition, and enabled cryptographic operations, not on the medical meaning of the payload bytes.",
        "",
        "## Regeneration Inputs",
        "",
        f"- Seed: `{manifest['seed']}`",
        f"- Session length: {manifest['session_length_s']:.2f} s",
        f"- Refresh rate: {manifest['refresh_rate_hz']:.0f} Hz",
        f"- Total messages: {manifest['total_message_count']:,}",
        f"- Total bytes: {manifest['total_bytes']:,}",
        f"- Stored payload bytes: {manifest.get('stored_payload_bytes', 0):,}",
        "- Config source: `configs/default.yaml`",
        "- Manifest files: `paper/WORKLOAD_MANIFEST.json`, `paper/WORKLOAD_MANIFEST.csv`, `paper/WORKLOAD_MANIFEST.tex`",
        "",
        "Use this command to regenerate the manifest and workload description from the recorded seed and YAML parameters:",
        "",
        "```bash",
        'OQS_INSTALL_PATH="$(pwd)/.local/oqs" PATH="$(pwd)/.venv/bin:$PATH" \\',
        "  .venv/bin/python -m pqcxr_harness workload --config configs/default.yaml",
        "```",
        "",
        "Determinism is tested by comparing message class, scheduled time, payload size, and SHA-256 payload hash for repeated generation with the same seed.",
        "",
        "## Message Taxonomy",
        "",
        "| Class | Arrival model | Size model | Count | Total bytes | Mean B | Min B | Max B | Citation placeholder |",
        "|---|---|---|---:|---:|---:|---:|---:|---|",
    ]
    for message_class, params in configured_classes.items():
        item = stats_by_class.get(message_class)
        count = int(item["count"]) if item else 0
        total_bytes = int(item["total_bytes"]) if item else 0
        mean_size = f"{item['mean_size_bytes']:,.2f}" if item else "n/a"
        min_size = f"{int(item['min_size_bytes']):,}" if item else "n/a"
        max_size = f"{int(item['max_size_bytes']):,}" if item else "n/a"
        lines.append(
            f"| `{message_class}` | {_arrival_description(message_class, params, manifest)} | "
            f"{_size_description(message_class, params)} | {count:,} | {total_bytes:,} | {mean_size} | "
            f"{min_size} | {max_size} | {params.get('citation_placeholder', 'TBD')} |"
        )
    lines.extend(
        [
            "",
            "## Validity Statement",
            "",
            "This synthetic workload is intended for networking/QoS feasibility measurement. It captures configurable packet classes, rates, and size distributions for a simulated XR session, but it does not model full application semantics, real clinical content, user behavior, physical headset tracking, display scanout, rendering-engine internals, or a complete production network stack.",
            "",
            "The robust comparison target is relative cryptographic overhead across classical, PQC, and hybrid channel conditions under the same regenerated message stream. Absolute modeled latency values are platform- and configuration-dependent.",
            "",
        ]
    )
    return "\n".join(lines)


def _arrival_description(message_class: str, params: dict[str, Any], manifest: dict[str, Any]) -> str:
    arrival = params.get("arrival", "")
    if message_class == "pose_tracking":
        return f"Periodic at frame rate, {manifest['refresh_rate_hz']:.0f} Hz"
    if arrival == "poisson":
        return f"Poisson arrivals, lambda={float(params['rate_per_s']):.1f} events/s"
    if arrival == "periodic":
        return f"Periodic every {float(params['interval_s']):.1f} s"
    if arrival == "scheduled":
        return f"Scheduled at session start and every {float(params['reauth_interval_s']):.1f} s"
    return str(arrival or "configured")


def _size_description(message_class: str, params: dict[str, Any]) -> str:
    if params.get("enabled") is False:
        prefix = "Disabled in the default run; "
    else:
        prefix = ""
    if "target_size_bytes" in params:
        if message_class == "pose_tracking":
            return f"{prefix}Struct-packed timestamp, position[3], quaternion[4], frame id, user id, padded to {int(params['target_size_bytes'])} B"
        return f"{prefix}Struct-packed timestamp/auth id/nonce, padded to {int(params['target_size_bytes'])} B"
    model = params.get("size_model", {})
    distribution = model.get("distribution", "")
    if distribution == "bounded_uniform_int":
        return f"{prefix}Struct-packed timestamp/event ids plus bounded uniform padding, {int(model['min_bytes'])}-{int(model['max_bytes'])} B"
    if distribution == "bounded_lognormal":
        return (
            f"{prefix}Struct-packed object/version header plus bounded lognormal payload, "
            f"median={int(model['median_bytes'])} B, sigma={float(model['sigma']):.1f}, "
            f"range {int(model['min_bytes'])}-{int(model['max_bytes'])} B"
        )
    return prefix + "configured"
