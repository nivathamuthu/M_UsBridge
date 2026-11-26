"""Tests for logger.py - the append-only run log."""

import json
from datetime import datetime

import logger


def test_log_line_has_the_required_keys(log_file):
    logger.log_step(log_file, "abc123", "calculate", "calc.calculate", {"a": 1}, {"b": 2})
    lines = log_file.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    entry = json.loads(lines[0])
    assert list(entry.keys()) == ["timestamp", "run_id", "step", "tool", "inputs", "outputs"]
    assert entry["run_id"] == "abc123"
    assert entry["step"] == "calculate"
    assert entry["tool"] == "calc.calculate"
    assert entry["inputs"] == {"a": 1}
    assert entry["outputs"] == {"b": 2}
    datetime.fromisoformat(entry["timestamp"])      # must be a valid ISO timestamp


def test_log_is_append_only(log_file):
    logger.log_step(log_file, "r1", "one", "t", {}, {})
    first_line = log_file.read_text(encoding="utf-8").splitlines()[0]
    logger.log_step(log_file, "r1", "two", "t", {}, {})
    lines = log_file.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    assert lines[0] == first_line          # the earlier line was not changed
    assert json.loads(lines[1])["step"] == "two"


def test_each_line_is_valid_json_even_with_unicode(log_file):
    logger.log_step(log_file, "r1", "extract", "t", {"request": "span 100 ft \u00b2"}, {})
    assert logger.read_log(log_file)[0]["inputs"]["request"] == "span 100 ft \u00b2"


def test_run_ids_are_unique():
    assert logger.new_run_id() != logger.new_run_id()
