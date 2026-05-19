"""Shared test fixtures."""
from pathlib import Path
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def repo_root():
    return REPO_ROOT


@pytest.fixture
def themes_dir(repo_root):
    return repo_root / "themes"


@pytest.fixture
def samples_dir(repo_root):
    return repo_root / "samples"
