from pathlib import Path

from pqcxr_harness.config import load_config


def test_default_config_required_mechanisms() -> None:
    config = load_config(Path("configs/default.yaml"))

    assert config.required_mechanisms("kem") == ["ML-KEM-512", "ML-KEM-768", "ML-KEM-1024"]
    assert config.required_mechanisms("sig") == ["ML-DSA-44", "ML-DSA-65", "ML-DSA-87"]
    assert config.raw["measurement"]["primitive_iterations_min"] >= 1000

