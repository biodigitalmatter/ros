import subprocess
import sys
from importlib.metadata import version

from click.testing import CliRunner

import trail_seekers
from trail_seekers.cli import cli


def test_package_has_version() -> None:
    assert trail_seekers.__version__ == version("trail-seekers")


def test_cli_reports_help() -> None:
    result = CliRunner().invoke(cli, ["--help"])

    assert result.exit_code == 0


def test_module_reports_version() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "trail_seekers", "--version"],
        check=True,
        capture_output=True,
        text=True,
    )

    assert result.stdout.strip() == f"trail-seekers, version {version('trail-seekers')}"
