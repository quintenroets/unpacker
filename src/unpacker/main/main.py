import itertools
import shutil
import sys
import tempfile
from collections.abc import Iterator
from dataclasses import dataclass, field
from functools import cached_property

import cli

from unpacker.models import Path


@dataclass
class DuplicatedPaths:
    path: Path
    paths: list[Path] = field(default_factory=list)

    @cached_property
    def sorted_paths(self) -> list[Path]:
        return sorted(self.paths, key=lambda path: -path.mtime)

    def remove_duplicates(self) -> None:
        self.sorted_paths[0].rename(self.path)
        for path in self.sorted_paths[1:]:
            cli.run("gio trash", path)


@dataclass
class UnpackAction:
    command: str
    suffices: list[str]

    def run(self, path: Path) -> None:
        new_parent = path.parent / path.stem
        new_parent.mkdir(parents=True, exist_ok=True)
        new_path = new_parent / path.name
        path = path.rename(new_path)
        cli.run(self.command, path, cwd=new_parent)
        path.unlink()

    def check(self, path: Path) -> None:
        if path.suffix in self.suffices:
            self.run(path)


def extract_path() -> Path:
    return Path.cwd() if sys.stdin.isatty() else Path.docs


@dataclass
class Unpacker:
    folder: Path = field(default_factory=extract_path)

    def run(self) -> None:
        """
        Clean up working directory.
        """
        self.unpack_files()
        self.remove_duplicate_files()

    def unpack_files(self) -> None:
        unpack_actions = [
            UnpackAction("7za e", [".7z"]),
            UnpackAction("unoconv -f pdf", [".pptx", ".docx"]),
        ]
        for path in self.generate_files():
            unpack_if_archive(path)
            for unpack_action in unpack_actions:
                unpack_action.check(path)

    def remove_duplicate_files(self) -> None:
        paths_per_clean_path = self.calculate_paths_per_clean_path()
        for duplicated_paths in paths_per_clean_path.values():
            duplicated_paths.remove_duplicates()

    def calculate_paths_per_clean_path(self) -> dict[Path, DuplicatedPaths]:
        paths_per_clean_path = {}
        for path in self.generate_files():
            clean_path = path.with_clean_name
            if clean_path not in paths_per_clean_path:
                paths_per_clean_path[clean_path] = DuplicatedPaths(path.with_clean_name)
            paths_per_clean_path[clean_path].paths.append(path)
        return paths_per_clean_path

    def generate_files(self) -> Iterator[Path]:
        for path in self.folder.iterdir():
            if path.is_file():
                yield path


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
