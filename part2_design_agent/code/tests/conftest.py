"""Shared test setup: make the modules in part2_design_agent/code importable,
and provide a fake LLM so no test ever needs an API key or network access."""

import json
import sys
from pathlib import Path

import pytest

CODE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE_DIR))


@pytest.fixture
def fake_llm():
    """Build a fake `llm_call`: it ignores the request and returns the given fields as JSON.

    Usage: llm = fake_llm(span_ft=100, width_ft=12, ...)
    Missing fields are filled with None / False, like a real "not stated" answer.
    """
    def make(**fields):
        reply = {
            "span_ft": None, "width_ft": None, "live_load_psf": None, "dead_load_psf": None,
            "use": None, "truss_type": None, "vehicle_mentioned": False,
        }
        reply.update(fields)
        return lambda request_text: json.dumps(reply)
    return make


@pytest.fixture
def log_file(tmp_path):
    """A fresh log file path for each test (never touches the real outputs folder)."""
    return tmp_path / "run_logs.jsonl"
