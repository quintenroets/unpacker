from package_dev_utils.tests.args import cli_args

from unpacker import cli
from unpacker.models import Path


def test_entry_point(folder: Path) -> None:
    with cli_args("--folder", folder):
        cli.entry_point()
