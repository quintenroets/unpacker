import shutil
from unittest.mock import patch

from unpacker.main.main import unpack
from unpacker.models import Path


def test_remove_duplicates(directory: Path) -> None:
    for name in ("a.pdf", "a (1).pdf"):
        (directory / name).touch()
    with patch("cli.run", autospec=True) as run:
        unpack(directory)
    run.assert_called_once()


def test_recursive_unpack(directory: Path, disk_directory: Path) -> None:
    path = directory / "a" / "b.txt"
    path.text = ""
    shutil.make_archive(str(path.parent), "gztar", directory, "a")
    shutil.make_archive(str(disk_directory / "a.tar.gz"), "zip", directory, "a.tar.gz")
    unpack(disk_directory)
    assert list(disk_directory.iterdir()) == [disk_directory / "a"]
    assert (disk_directory / "a" / "b.txt").exists()


def test_pdf_conversion(directory: Path) -> None:
    (directory / "a.docx").touch()
    with patch("cli.run", autospec=True) as run:
        unpack(directory)
    run.assert_called_once()
