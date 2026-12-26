from pathlib import Path

from irislock.config import get_config_dir, get_data_dir


def test_xdg_directories_are_used() -> None:
    environ = {
        "XDG_CONFIG_HOME": "/tmp/test-config",
        "XDG_DATA_HOME": "/tmp/test-data",
    }

    assert get_config_dir(environ) == Path("/tmp/test-config/irislock")
    assert get_data_dir(environ) == Path("/tmp/test-data/irislock")


def test_relative_xdg_directories_use_defaults() -> None:
    environ = {
        "XDG_CONFIG_HOME": "relative-config",
        "XDG_DATA_HOME": "relative-data",
    }

    assert get_config_dir(environ) == Path.home() / ".config" / "irislock"
    assert get_data_dir(environ) == (
        Path.home() / ".local" / "share" / "irislock"
    )


def test_xdg_directories_are_not_created(tmp_path: Path) -> None:
    config_home = tmp_path / "config"
    data_home = tmp_path / "data"

    get_config_dir({"XDG_CONFIG_HOME": str(config_home)})
    get_data_dir({"XDG_DATA_HOME": str(data_home)})

    assert not config_home.exists()
    assert not data_home.exists()
