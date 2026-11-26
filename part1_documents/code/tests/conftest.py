"""Shared fixtures for the Part 1 tests.

Real-data tests use the REAL exercise PDFs (parsed index in cache/, outputs/changes.csv). The only synthetic data is in
tests/fixtures/ and is labelled as such there. No API key, no network.
"""

import csv
import json
import sys
from pathlib import Path

import pytest

CODE = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).resolve().parent / "fixtures"
sys.path.insert(0, str(CODE))

import ask   # noqa: E402
import compare   # noqa: E402
import parse   # noqa: E402


@pytest.fixture(scope="session")
def index():
    return parse.load_index()


@pytest.fixture(scope="session")
def sections(index):
    return ask.sections_by_id(index)


@pytest.fixture(scope="session")
def retriever(index):
    import retrieve
    return retrieve.get_retriever(parse.NEW, index)


@pytest.fixture(scope="session")
def changes():
    return compare.read_changes()


@pytest.fixture(scope="session")
def details():
    return compare.read_details()


@pytest.fixture(scope="session")
def data(index, sections, retriever, changes, details):
    return {"index": index, "sections": sections, "retriever": retriever, "changes": changes, "details": details}


@pytest.fixture
def fixture_chunks():
    """SYNTHETIC chunks (tests/fixtures/synthetic_chunks.json)."""
    return json.loads((FIXTURES / "synthetic_chunks.json").read_text(encoding="utf-8"))


@pytest.fixture
def fixture_changes():
    """SYNTHETIC change rows (tests/fixtures/synthetic_changes.csv)."""
    with open(FIXTURES / "synthetic_changes.csv", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))
