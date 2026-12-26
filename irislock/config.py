"""XDG-compliant locations for IrisLock's per-user files."""

import os
from collections.abc import Mapping
from pathlib import Path


def _xdg_directory(
    variable: str,
    fallback: Path,
    environ: Mapping[str, str] | None,
) -> Path:
    environment = os.environ if environ is None else environ
    value = environment.get(variable)
    base = Path(value) if value else fallback
    if not base.is_absolute():
        base = fallback
    return base / "irislock"


def get_config_dir(environ: Mapping[str, str] | None = None) -> Path:
    """Return the user configuration directory without creating it."""
    return _xdg_directory(
        "XDG_CONFIG_HOME",
        Path.home() / ".config",
        environ,
    )


def get_data_dir(environ: Mapping[str, str] | None = None) -> Path:
    """Return the user data directory without creating it."""
    return _xdg_directory(
        "XDG_DATA_HOME",
        Path.home() / ".local" / "share",
        environ,
    )
