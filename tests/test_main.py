import shutil
from collections.abc import Iterator
from unittest.mock import patch

import pytest
from package_dev_utils.tests.args import cli_args
from superpathlib import Path

from unpacker.main import entry_point, unpack


@pytest.fixture
def directory() -> Iterator[Path]:
    with Path.tempdir() as path:
        yield path


def test_remove_duplicates(directory: Path) -> None:
    for name in ("a.pdf", "a (1) (1).pdf", "a (final).pdf", " (1).pdf"):
        (directory / name).touch()
    with patch("cli.run", autospec=True) as run:
        unpack(directory)
    run.assert_called_once()


def test_recursive_unpack(directory: Path) -> None:
    path = directory / "a" / "b.txt"
    path.text = ""
    shutil.make_archive(str(path.parent), "gztar", directory, "a")
    with Path.tempdir(in_memory=False) as disk:
        shutil.make_archive(str(disk / "a.tar.gz"), "zip", directory, "a.tar.gz")
        unpack(disk)
        assert list(disk.iterdir()) == [disk / "a"]
        assert (disk / "a" / "b.txt").exists()


def test_pdf_conversion(directory: Path) -> None:
    (directory / "a.docx").touch()
    with patch("cli.run", autospec=True) as run:
        unpack(directory)
    run.assert_called_once()


def test_entry_point(directory: Path) -> None:
    with cli_args("--directory", directory):
        entry_point()
