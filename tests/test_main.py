import shutil
import string
from unittest.mock import MagicMock, patch

from hypothesis import given, strategies

from unpacker.main.main import Unpacker, find_unused
from unpacker.models import Path


@patch("cli.run")
@given(name=strategies.text(alphabet=string.ascii_letters))
def test_remove_duplicates(_: MagicMock, directory: Path, name: str) -> None:  # noqa: PT019
    create_duplicates(directory, name)
    unpacker = Unpacker(directory)
    unpacker.run()


def create_duplicates(directory: Path, name: str) -> None:
    path = directory / name
    path.touch()
    for _ in range(2):
        duplicate_path = find_unused(path)
        duplicate_path.touch()


def test_recursive_unpack(directory: Path, disk_directory: Path) -> None:
    path = directory / "a" / "b.txt"
    path.text = ""
    shutil.make_archive(str(path.parent), "gztar", directory, "a")
    shutil.make_archive(str(disk_directory / "a.tar.gz"), "zip", directory, "a.tar.gz")
    Unpacker(disk_directory).run()
    assert list(disk_directory.iterdir()) == [disk_directory / "a"]
    assert (disk_directory / "a" / "b.txt").exists()


def test_pdf_conversion(directory: Path) -> None:
    (directory / "a.docx").touch()
    with patch("cli.run", autospec=True) as mock_run:
        Unpacker(directory).run()
    mock_run.assert_called_once()
