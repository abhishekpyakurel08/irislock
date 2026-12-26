import pytest
from typer.testing import CliRunner

from irislock import __version__
from irislock.cli import app


def test_version_option() -> None:
    result = CliRunner().invoke(app, ["--version"])

    assert result.exit_code == 0
    assert f"IrisLock {__version__}" in result.stdout


def test_default_command_discloses_current_scope() -> None:
    result = CliRunner().invoke(app)

    assert result.exit_code == 0
    assert "experimental" in result.stdout
    assert "authenticate Linux logins" in result.stdout


def test_help_lists_requested_commands() -> None:
    result = CliRunner().invoke(app, ["--help"])

    assert result.exit_code == 0
    for command in ("setup", "camera", "enroll", "test"):
        assert command in result.stdout


def test_setup_saves_a_working_camera(monkeypatch, tmp_path) -> None:
    pytest.importorskip("cv2")
    from irislock import camera, config

    monkeypatch.setattr(
        camera,
        "probe_camera",
        lambda device: camera.CameraInfo(str(device), 640, 480, 30.0),
    )
    monkeypatch.setattr(config, "get_settings_file", lambda: tmp_path / "config.json")

    result = CliRunner().invoke(app, ["setup", "--device", "/dev/video9"])

    assert result.exit_code == 0
    assert "Camera setting saved" in result.stdout
    assert config.load_config().camera_device == "/dev/video9"


def test_enrollment_requires_consent_before_creating_storage(
    monkeypatch,
    tmp_path,
) -> None:
    pytest.importorskip("cv2")
    from irislock import config

    monkeypatch.setattr(config, "get_runtime_data_dir", lambda: tmp_path / "data")

    result = CliRunner().invoke(app, ["enroll", "alice"], input="n\n")

    assert result.exit_code == 0
    assert "Enrollment cancelled" in result.stdout
    assert not (tmp_path / "data").exists()


def test_recognition_test_rejects_when_no_user_is_enrolled(
    monkeypatch,
    tmp_path,
) -> None:
    pytest.importorskip("cv2")
    from irislock import config

    monkeypatch.setattr(config, "get_runtime_data_dir", lambda: tmp_path / "data")

    result = CliRunner().invoke(app, ["test", "--timeout", "1"])

    assert result.exit_code == 1
    assert "No users are enrolled" in result.output
