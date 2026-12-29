"""Non-sensitive JSON configuration store under %LOCALAPPDATA%\\ActionSnap."""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path

from pydantic import ValidationError

from actionsnap.models.settings import AppSettings

logger = logging.getLogger(__name__)


def get_app_data_dir() -> Path:
    """Return the local application data directory, creating it if needed."""
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        base = Path(local_app_data) / "ActionSnap"
    else:
        base = Path.home() / ".actionsnap"
    base.mkdir(parents=True, exist_ok=True)
    return base


class ConfigStore:
    """Reads and writes AppSettings to config.json atomically."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = path or (get_app_data_dir() / "config.json")

    def load(self) -> AppSettings:
        if not self.path.exists():
            return AppSettings()
        try:
            raw = self.path.read_text(encoding="utf-8")
            data = json.loads(raw)
            return AppSettings.model_validate(data)
        except (OSError, json.JSONDecodeError, ValidationError) as exc:
            logger.warning("Could not load config from %s (%s); using defaults.", self.path, exc)
            return AppSettings()

    def save(self, settings: AppSettings) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(settings.model_dump(mode="json"), indent=2)
        tmp_path = self.path.with_suffix(".tmp")
        tmp_path.write_text(payload, encoding="utf-8")
        tmp_path.replace(self.path)
