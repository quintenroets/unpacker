from collections.abc import Iterator

import pytest

from unpacker.models import Path


@pytest.fixture
def disk_directory() -> Iterator[Path]:
    path = Path.tempdir(in_memory=False)
    with path:
        yield path


@pytest.fixture
def directory() -> Iterator[Path]:
    path = Path.tempdir()
    with path:
        yield path
