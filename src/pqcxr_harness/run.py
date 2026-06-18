from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from .config import HarnessConfig


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts_utc": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            payload["exc_info"] = self.formatException(record.exc_info)
        return json.dumps(payload, sort_keys=True)


@dataclass(frozen=True)
class RunContext:
    run_id: str
    run_dir: Path
    log_path: Path


def make_run_context(config: HarnessConfig, label: str | None = None) -> RunContext:
    prefix = str(config.raw["run"].get("run_id_prefix", "run"))
    suffix = f"-{label}" if label else ""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_id = f"{prefix}{suffix}-{stamp}-{uuid4().hex[:8]}"
    run_dir = config.results_dir / run_id
    run_dir.mkdir(parents=True, exist_ok=False)
    log_path = run_dir / str(config.raw["run"].get("structured_log_name", "run.jsonl"))
    return RunContext(run_id=run_id, run_dir=run_dir, log_path=log_path)


def configure_logging(log_path: Path) -> None:
    root = logging.getLogger()
    root.handlers.clear()
    root.setLevel(logging.INFO)

    log_path.parent.mkdir(parents=True, exist_ok=True)
    file_handler = logging.FileHandler(log_path, encoding="utf-8")
    file_handler.setFormatter(JsonFormatter())
    root.addHandler(file_handler)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(logging.Formatter("%(levelname)s %(message)s"))
    root.addHandler(console_handler)


def configure_oqs_environment(config: HarnessConfig) -> None:
    os.environ.setdefault("OQS_INSTALL_PATH", str(config.oqs_install_path))

