import contextlib
import itertools
import shutil
import sys
import tempfile
from dataclasses import dataclass, field
from functools import cache

import cli

from unpacker.models import Path


def extract_path() -> Path:
    return Path.cwd() if sys.stdin.isatty() else Path.docs


@dataclass
class Unpacker:
    folder: Path = field(default_factory=extract_path)

    def run(self) -> None:
        """
        Clean up working directory.
        """
        register_unpack_formats()
        for path in self.folder.iterdir():
            unpack_if_archive(path)
        self.remove_duplicate_files()

    def remove_duplicate_files(self) -> None:
        files = [path for path in self.folder.iterdir() if path.is_file()]
        oldest_first = sorted(files, key=lambda path: path.mtime)
        cleaned_name_to_newest = {path.with_clean_name: path for path in oldest_first}
        for path in set(files) - set(cleaned_name_to_newest.values()):
            cli.run("gio trash", path)
        for cleaned_name, newest in cleaned_name_to_newest.items():
            newest.rename(cleaned_name)


def unpack_if_archive(path: Path) -> None:
    names = (
        path.name.removesuffix(suffix)
        for _, suffixes, _ in shutil.get_unpack_formats()
        for suffix in suffixes
        if path.name.endswith(suffix)
    )
    if path.is_file() and not path.is_symlink() and (name := next(names, None)):
        with Path(tempfile.mkdtemp(prefix=".", dir=path.parent)) as staging:
            extracted = staging / name
            extracted.mkdir()
            shutil.unpack_archive(path, extracted)
            (extracted / "__MACOSX").rmtree(missing_ok=True)
            wrapper = extracted / name
            content = wrapper if list(extracted.iterdir()) == [wrapper] else extracted
            unpacked = content.rename(find_unused(path.with_name(name)))
        for item in reversed([unpacked, *unpacked.rglob("*")]):
            if not item.is_symlink():
                item.mtime = path.mtime
            unpack_if_archive(item)
        path.unlink()


def find_unused(path: Path) -> Path:
    numbered = (path.with_stem(f"{path.stem} ({n})") for n in itertools.count(1))
    return next(item for item in itertools.chain([path], numbered) if not item.exists())


@cache
def register_unpack_formats() -> None:
    shutil.register_unpack_format("office", [".docx", ".pptx"], convert_to_pdf)
    with contextlib.suppress(ImportError):
        from py7zr import unpack_7zarchive  # noqa: PLC0415

        shutil.register_unpack_format("7zip", [".7z"], unpack_7zarchive)


def convert_to_pdf(document: str, directory: str) -> None:
    cli.run("unoconv -f pdf", f"-o{directory}", document)
