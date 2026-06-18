from __future__ import annotations

from copy import deepcopy

from pqcxr_harness.config import HarnessConfig, load_config
from pqcxr_harness.workload import build_workload_manifest, workload_records


def _small_workload_config() -> HarnessConfig:
    config = load_config("configs/default.yaml")
    raw = deepcopy(config.raw)
    raw["workload"]["session_length_s"] = 2.0
    raw["workload"]["refresh_rate_hz"] = 10
    raw["workload"]["seed"] = 12345
    raw["workload"]["classes"]["interaction_event"]["rate_per_s"] = 2.0
    raw["workload"]["classes"]["twin_asset_delta"]["interval_s"] = 1.0
    raw["workload"]["classes"]["imaging_payload"]["enabled"] = True
    raw["workload"]["classes"]["imaging_payload"]["interval_s"] = 1.0
    raw["workload"]["classes"]["session_auth"]["reauth_interval_s"] = 1.0
    return HarnessConfig(raw=raw, config_path=config.config_path, repo_root=config.repo_root)


def test_workload_is_deterministic_for_same_seed() -> None:
    config = _small_workload_config()

    first = workload_records(config)
    second = workload_records(config)

    assert first == second
    assert len(first) > 0


def test_workload_manifest_counts_and_does_not_store_payloads() -> None:
    config = _small_workload_config()
    records = workload_records(config)
    manifest = build_workload_manifest(config, records)

    assert manifest["seed"] == 12345
    assert manifest["stored_payload_bytes"] == 0
    assert manifest["total_message_count"] == len(records)
    assert manifest["total_bytes"] == sum(record.size_bytes for record in records)
    assert {item["message_class"] for item in manifest["per_class"]} >= {
        "pose_tracking",
        "session_auth",
        "twin_asset_delta",
    }


def test_pose_tracking_cadence_and_payload_size() -> None:
    config = _small_workload_config()
    records = [record for record in workload_records(config) if record.message_class == "pose_tracking"]

    assert len(records) == 20
    assert {record.size_bytes for record in records} == {64}
    assert records[0].scheduled_time_s == 0.0
    assert records[-1].scheduled_time_s == 1.9
