"""XDG locations and validated IrisLock settings."""

import json
import os
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from pathlib import Path
import stat
import tempfile

from .errors import ConfigurationError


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


@dataclass(frozen=True)
class IrisLockConfig:
    camera_device: str = "/dev/video0"
    sample_count: int = 8
    match_threshold: float = 75.0


def get_settings_file() -> Path:
    return get_config_dir() / "config.json"


def get_runtime_data_dir() -> Path:
    override = os.environ.get("IRISLOCK_DATA_DIR")
    if override:
        path = Path(override)
        if not path.is_absolute():
            raise ConfigurationError("IRISLOCK_DATA_DIR must be an absolute path.")
        return path
    installed_data = Path("/var/lib/irislock")
    if installed_data.exists() or installed_data.is_symlink():
        return installed_data
    return get_data_dir()


def _read_settings(path: Path) -> dict[str, object]:
    if path.is_symlink():
        raise ConfigurationError(f"Settings file must not be a symbolic link: {path}")
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ConfigurationError(f"Could not read settings at {path}: {exc}") from exc
    if not isinstance(raw, dict):
        raise ConfigurationError(f"Settings in {path} must be a JSON object.")
    return raw


def _validate_config(values: dict[str, object]) -> IrisLockConfig:
    known_keys = {"camera_device", "sample_count", "match_threshold"}
    unknown_keys = values.keys() - known_keys
    if unknown_keys:
        raise ConfigurationError(
            "Unknown configuration setting(s): " + ", ".join(sorted(unknown_keys))
        )
    device = values.get("camera_device", "/dev/video0")
    sample_count = values.get("sample_count", 8)
    threshold = values.get("match_threshold", 75.0)
    if not isinstance(device, str) or not device:
        raise ConfigurationError("camera_device must be a non-empty device path or index.")
    if type(sample_count) is not int or not 3 <= sample_count <= 30:
        raise ConfigurationError("sample_count must be an integer from 3 to 30.")
    if isinstance(threshold, bool) or not isinstance(threshold, (int, float)):
        raise ConfigurationError("match_threshold must be a number from 1 to 200.")
    if not 1 <= threshold <= 200:
        raise ConfigurationError("match_threshold must be a number from 1 to 200.")
    return IrisLockConfig(device, sample_count, float(threshold))


def load_config() -> IrisLockConfig:
    """Load system defaults and then the current user's settings."""
    values: dict[str, object] = {}
    system_file = Path("/etc/irislock/config.json")
    user_file = get_settings_file()
    for path in (system_file, user_file):
        if path.exists() or path.is_symlink():
            values.update(_read_settings(path))
    return _validate_config(values)


def save_config(config: IrisLockConfig) -> Path:
    """Atomically save settings in the current user's private config directory."""
    path = get_settings_file()
    directory = path.parent
    if directory.is_symlink():
        raise ConfigurationError("IrisLock config directory must not be a symbolic link.")
    try:
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        info = directory.stat()
        if info.st_uid != os.getuid():
            raise ConfigurationError(
                f"Config directory is owned by uid {info.st_uid}, "
                f"not the current uid {os.getuid()}."
            )
        directory.chmod(0o700)
        if path.is_symlink():
            raise ConfigurationError("IrisLock settings file must not be a symbolic link.")
        descriptor, temporary_name = tempfile.mkstemp(
            prefix=".config-",
            suffix=".json",
            dir=directory,
        )
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8") as temporary:
                json.dump(asdict(config), temporary, indent=2, sort_keys=True)
                temporary.write("\n")
                temporary.flush()
                os.fsync(temporary.fileno())
            os.chmod(temporary_name, stat.S_IRUSR | stat.S_IWUSR)
            os.replace(temporary_name, path)
        finally:
            Path(temporary_name).unlink(missing_ok=True)
    except OSError as exc:
        raise ConfigurationError(f"Could not save settings at {path}: {exc}") from exc
    return path
