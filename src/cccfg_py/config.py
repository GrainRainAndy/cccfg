"""Read/Write ~/.cccfg.json configuration."""

import json
from pathlib import Path


def _config_path() -> Path:
    return Path.home() / ".cccfg.json"


def load_config() -> dict:
    """Load the full configuration dict from ~/.cccfg.json."""
    path = _config_path()
    if not path.exists():
        return {"profiles": {}, "active": None}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_config(data: dict) -> None:
    """Write the configuration dict to ~/.cccfg.json."""
    path = _config_path()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def get_profile(name: str) -> dict | None:
    """Get a single profile by name, or None if it doesn't exist."""
    config = load_config()
    return config.get("profiles", {}).get(name)


def set_profile(name: str, key: str, url: str, model: str) -> None:
    """Create or update a profile."""
    config = load_config()
    config["profiles"][name] = {
        "key": key,
        "url": url,
        "model": model,
    }
    save_config(config)


def remove_profile(name: str) -> bool:
    """Remove a profile. Returns True if it existed."""
    config = load_config()
    if name not in config.get("profiles", {}):
        return False
    del config["profiles"][name]
    if config.get("active") == name:
        config["active"] = None
    save_config(config)
    return True


def set_active(name: str) -> bool:
    """Set the active profile. Returns False if profile doesn't exist."""
    config = load_config()
    if name not in config.get("profiles", {}):
        return False
    config["active"] = name
    save_config(config)
    return True


def get_active_profile() -> str | None:
    """Get the name of the currently active profile."""
    config = load_config()
    return config.get("active")


def profile_exists(name: str) -> bool:
    """Check if a profile exists."""
    config = load_config()
    return name in config.get("profiles", {})


def list_profiles() -> tuple[dict, str | None]:
    """Return (profiles_dict, active_profile_name)."""
    config = load_config()
    return config.get("profiles", {}), config.get("active")
