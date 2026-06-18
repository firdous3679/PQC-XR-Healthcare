from __future__ import annotations

from copy import deepcopy

import pytest

from pqcxr_harness.config import HarnessConfig, load_config
from pqcxr_harness.secure_channel import (
    ChannelSpec,
    _make_handshake_operation,
    _measure_workload_aead,
    channel_specs,
)
from pqcxr_harness.workload import iter_workload


def _tiny_config() -> HarnessConfig:
    config = load_config("configs/default.yaml")
    raw = deepcopy(config.raw)
    raw["workload"]["session_length_s"] = 0.25
    raw["workload"]["refresh_rate_hz"] = 10
    raw["workload"]["classes"]["interaction_event"]["rate_per_s"] = 1.0
    raw["workload"]["classes"]["twin_asset_delta"]["interval_s"] = 0.2
    raw["workload"]["classes"]["session_auth"]["reauth_interval_s"] = 1.0
    return HarnessConfig(raw=raw, config_path=config.config_path, repo_root=config.repo_root)


@pytest.mark.parametrize(
    "spec",
    [
        ChannelSpec("classical", "L3", None, "Ed25519"),
        ChannelSpec("pqc", "L3", "ML-KEM-768", "ML-DSA-65"),
        ChannelSpec("hybrid", "L3", "ML-KEM-768", "ML-DSA-65"),
    ],
)
def test_handshake_produces_aes_key_and_positive_bytes(spec: ChannelSpec) -> None:
    resources, operation = _make_handshake_operation(spec)
    try:
        outcome = operation()
    finally:
        for resource in resources:
            free = getattr(resource, "free", None)
            if callable(free):
                free()

    assert len(outcome.key) == 32
    assert outcome.handshake_bytes > 0
    assert outcome.auth_public_key_bytes > 0


def test_channel_specs_cover_condition_by_security_level_matrix() -> None:
    config = load_config("configs/default.yaml")
    specs = channel_specs(config)

    assert len(specs) == 9
    assert {(spec.condition, spec.security_level) for spec in specs} == {
        (condition, level)
        for condition in ("classical", "pqc", "hybrid")
        for level in ("L1_L2", "L3", "L5")
    }


def test_aead_consumes_workload_stream_without_payload_storage() -> None:
    config = _tiny_config()
    spec = ChannelSpec("classical", "L3", None, "Ed25519")
    _, operation = _make_handshake_operation(spec)
    outcome = operation()
    messages = list(iter_workload(config))

    summary, raw_rows = _measure_workload_aead(config, spec, outcome.key, messages)

    assert summary["message_count"] == len(messages)
    assert summary["overhead_bytes_per_message"] == 28.0
    assert summary["payload_bytes"] == sum(len(message.payload) for message in messages)
    assert len(raw_rows) == len(messages)
    assert all(row["overhead_bytes"] == 28 for row in raw_rows)

