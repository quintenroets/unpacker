import os
from collections.abc import Iterator

import pytest
from hypothesis import HealthCheck, settings

from unpacker.models import Path


def pytest_configure() -> None:
    profile = "function_scoped_fixtures"
    checks = (HealthCheck.function_scoped_fixture,)
    settings.register_profile(profile, suppress_health_check=checks)
    settings.load_profile(profile)


@pytest.fixture
def folder_on_disk() -> Iterator[Path]:
    path = Path.tempdir(in_memory=False)
    with path:
        yield path


@pytest.fixture
def folder() -> Iterator[Path]:
    path = Path.tempdir()
    with path:
        yield path


@pytest.fixture
def _working_directory(folder: Path) -> Iterator[None]:
    cwd = Path.cwd()
    os.chdir(folder)
    yield
    os.chdir(cwd)
