"""Configuration management for Teamcraft CLI."""

import os
from pathlib import Path
from typing import Any

import yaml
from appdirs import user_config_dir, user_data_dir

APP_NAME = "teamcraft-cli"
APP_AUTHOR = "ffxiv-teamcraft"

# Default configuration
DEFAULT_CONFIG = {
    "language": "en",
    "datacenter": None,
    "world": None,
    "default_format": "table",
    "api": {
        "teamcraft_base": "https://api.ffxivteamcraft.com",
        "universalis_base": "https://universalis.app/api/v2",
        "xivapi_base": "https://xivapi.com",
    },
    "cache": {
        "enabled": True,
        "ttl_seconds": 3600,
    },
    "display": {
        "max_results": 25,
        "show_icons": False,
        "compact": False,
    },
}

SUPPORTED_LANGUAGES = ["en", "de", "fr", "ja", "ko", "zh", "tw"]


class Config:
    """Manages CLI configuration with file-based persistence."""

    def __init__(self):
        self._config_dir = Path(user_config_dir(APP_NAME, APP_AUTHOR))
        self._data_dir = Path(user_data_dir(APP_NAME, APP_AUTHOR))
        self._config_file = self._config_dir / "config.yaml"
        self._config: dict = {}
        self._load()

    def _load(self) -> None:
        """Load configuration from file or create default."""
        if self._config_file.exists():
            with open(self._config_file, "r", encoding="utf-8") as f:
                loaded = yaml.safe_load(f) or {}
                self._config = self._merge_config(DEFAULT_CONFIG.copy(), loaded)
        else:
            self._config = DEFAULT_CONFIG.copy()

    def _merge_config(self, base: dict, override: dict) -> dict:
        """Deep merge override into base config."""
        result = base.copy()
        for key, value in override.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._merge_config(result[key], value)
            else:
                result[key] = value
        return result

    def save(self) -> None:
        """Save current configuration to file."""
        self._config_dir.mkdir(parents=True, exist_ok=True)
        with open(self._config_file, "w", encoding="utf-8") as f:
            yaml.dump(self._config, f, default_flow_style=False, allow_unicode=True)

    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value by dot-notation key."""
        keys = key.split(".")
        value = self._config
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        return value

    def set(self, key: str, value: Any) -> None:
        """Set configuration value by dot-notation key."""
        keys = key.split(".")
        config = self._config
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        config[keys[-1]] = value

    @property
    def language(self) -> str:
        return self.get("language", "en")

    @language.setter
    def language(self, value: str) -> None:
        if value not in SUPPORTED_LANGUAGES:
            raise ValueError(f"Unsupported language: {value}. Supported: {SUPPORTED_LANGUAGES}")
        self.set("language", value)

    @property
    def datacenter(self) -> str | None:
        return self.get("datacenter")

    @datacenter.setter
    def datacenter(self, value: str | None) -> None:
        self.set("datacenter", value)

    @property
    def world(self) -> str | None:
        return self.get("world")

    @world.setter
    def world(self, value: str | None) -> None:
        self.set("world", value)

    @property
    def config_dir(self) -> Path:
        return self._config_dir

    @property
    def data_dir(self) -> Path:
        self._data_dir.mkdir(parents=True, exist_ok=True)
        return self._data_dir

    @property
    def cache_dir(self) -> Path:
        cache_dir = self._data_dir / "cache"
        cache_dir.mkdir(parents=True, exist_ok=True)
        return cache_dir

    def to_dict(self) -> dict:
        """Return full configuration as dictionary."""
        return self._config.copy()


# Global configuration instance
_config: Config | None = None


def get_config() -> Config:
    """Get the global configuration instance."""
    global _config
    if _config is None:
        _config = Config()
    return _config
