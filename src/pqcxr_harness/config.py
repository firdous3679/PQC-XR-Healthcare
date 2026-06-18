from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass(frozen=True)
class HarnessConfig:
    raw: dict[str, Any]
    config_path: Path
    repo_root: Path

    @property
    def results_dir(self) -> Path:
        return self._path("paths", "results_dir")

    @property
    def paper_dir(self) -> Path:
        return self._path("paths", "paper_dir")

    @property
    def figures_dir(self) -> Path:
        return self._path("paths", "figures_dir")

    @property
    def oqs_install_path(self) -> Path:
        return self._path("paths", "oqs_install_path")

    @property
    def seed(self) -> int:
        return int(self.raw["run"]["seed"])

    def required_mechanisms(self, kind: str) -> list[str]:
        return list(self.raw["mechanisms"][kind]["required"])

    def _path(self, *keys: str) -> Path:
        value: Any = self.raw
        for key in keys:
            value = value[key]
        path = Path(str(value)).expanduser()
        if not path.is_absolute():
            path = self.repo_root / path
        return path


def load_config(path: str | Path) -> HarnessConfig:
    config_path = Path(path).expanduser().resolve()
    with config_path.open("r", encoding="utf-8") as handle:
        raw = yaml.safe_load(handle)
    if not isinstance(raw, dict):
        raise ValueError(f"Config {config_path} did not parse to a mapping.")
    repo_root = config_path.parent.parent.resolve()
    return HarnessConfig(raw=raw, config_path=config_path, repo_root=repo_root)

