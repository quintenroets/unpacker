import shutil
import string
from unittest.mock import MagicMock, patch

from hypothesis import given, strategies

from unpacker.main.main import Unpacker, find_unused
from unpacker.models import Path


@patch("cli.run")
@given(name=strategies.text(alphabet=string.ascii_letters))
def test_remove_duplicates(_: MagicMock, folder: Path, name: str) -> None:  # noqa: PT019
    create_duplicates(folder, name)
    unpacker = Unpacker(folder)
    unpacker.run()


def create_duplicates(folder: Path, name: str) -> None:
    path = folder / name
    path.touch()
    for _ in range(2):
        duplicate_path = find_unused(path)
        duplicate_path.touch()


def test_recursive_unpack(folder: Path, folder_on_disk: Path) -> None:
    path = folder / "a" / "b.txt"
    path.text = ""
    shutil.make_archive(str(path.parent), "gztar", folder, "a")
    shutil.make_archive(str(folder_on_disk / "a.tar.gz"), "zip", folder, "a.tar.gz")
    Unpacker(folder_on_disk).run()
    assert list(folder_on_disk.iterdir()) == [folder_on_disk / "a"]
    assert (folder_on_disk / "a" / "b.txt").exists()


@given(name=strategies.text(alphabet=string.ascii_letters, min_size=1))
def test_pdf_conversion(folder: Path, name: str) -> None:
    path = folder / name
    path = path.with_suffix(".docx")
    path.touch()
    unpacker = Unpacker(folder)
    with patch("cli.run") as mock_run:
        unpacker.run()
    mock_run.assert_called_once()
