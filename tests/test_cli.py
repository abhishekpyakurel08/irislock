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
    assert "Phase 1 package foundation" in result.stdout
    assert "not available yet" in result.stdout
