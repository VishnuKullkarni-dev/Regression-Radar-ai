"""Command-line entry point smoke tests."""

from typer.testing import CliRunner

from regression_radar import __version__
from regression_radar.cli import app


def test_version_command_reports_package_version() -> None:
    result = CliRunner().invoke(app, ["version"])

    assert result.exit_code == 0
    assert f"v{__version__}" in result.stdout
