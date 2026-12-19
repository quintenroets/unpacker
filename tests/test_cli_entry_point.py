from package_dev_utils.tests.args import cli_args

from unpacker import cli
from unpacker.models import Path


def test_entry_point(directory: Path) -> None:
    with cli_args("--directory", directory):
        cli.entry_point()
