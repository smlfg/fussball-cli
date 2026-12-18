"""Pytest-Fixtures für die Akzeptanztests von fussball-cli."""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path
from typing import Iterator

import pytest

from helpers import SCRATCH_TMP, load_ux_spec


@pytest.fixture
def workspace() -> Iterator[Path]:
    SCRATCH_TMP.mkdir(parents=True, exist_ok=True)
    path = Path(tempfile.mkdtemp(prefix="acceptance-", dir=SCRATCH_TMP))
    try:
        yield path
    finally:
        shutil.rmtree(path, ignore_errors=True)


@pytest.fixture
def ux_spec():
    return load_ux_spec()
