"""Tests for extract.py - regex mode, LLM mode (with a fake LLM), and lazy import."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

import extract

CODE_DIR = Path(__file__).resolve().parents[1]


# ---- offline regex extraction --------------------------------------------

def test_regex_check_case():
    data = extract.extract_regex(
        "Pedestrian Pratt pony truss, 100 ft span, 12 ft wide, 90 psf live load.")
    assert data["span_ft"] == 100
    assert data["width_ft"] == 12
    assert data["live_load_psf"] == 90
    assert data["dead_load_psf"] is None          # not given -> default is applied later
    assert data["use"] == "pedestrian"
    assert data["truss_type"] == "pratt pony"
    assert data["vehicle_mentioned"] is False


@pytest.mark.parametrize("text, span, width, live", [
    ("span of 80 ft, width of 10 ft, live load of 75 psf", 80, 10, 75),
    ("a 120-foot span that is 8-foot wide with LL = 100", 120, 8, 100),
    ("100 ft span 12 ft wide 90 psf live", 100, 12, 90),     # span first, width second
    ("45.5 feet long, 9.5 feet wide, 85 psf live load", 45.5, 9.5, 85),
])
def test_regex_phrasings(text, span, width, live):
    data = extract.extract_regex(text)
    assert (data["span_ft"], data["width_ft"], data["live_load_psf"]) == (span, width, live)


def test_regex_custom_dead_load():
    data = extract.extract_regex("90 psf live load and a dead load of 50 psf")
    assert data["live_load_psf"] == 90
    assert data["dead_load_psf"] == 50


def test_regex_dead_and_live_listed_together():
    data = extract.extract_regex("35 psf dead load, 90 psf live load")
    assert data["dead_load_psf"] == 35
    assert data["live_load_psf"] == 90


def test_regex_missing_values_are_none():
    data = extract.extract_regex("I need a pedestrian Pratt pony truss")
    assert data["span_ft"] is None and data["width_ft"] is None and data["live_load_psf"] is None


def test_regex_lone_pratt_is_kept_as_pratt():
    """'Pratt' without 'pony' -> "pratt"; the agent accepts it as Pratt pony with a note."""
    assert extract.extract_regex("a pedestrian Pratt truss")["truss_type"] == "pratt"


def test_regex_no_truss_type_mentioned_is_none():
    """Nothing mentioned -> None; the agent assumes Pratt pony and says so."""
    assert extract.extract_regex("a pedestrian bridge, 100 ft span")["truss_type"] is None


@pytest.mark.parametrize("text, expected", [
    ("a pedestrian Warren truss", "warren"),
    ("a pedestrian through truss", "through truss"),
    ("a pedestrian Through-Truss bridge", "through truss"),
    ("a Pratt through truss", "through truss"),            # a different type wins over 'Pratt'
    ("a half-through truss", "half through"),
    ("a pedestrian bowstring bridge", "bowstring"),
    ("a pedestrian arch bridge", "arch"),
    ("a plate girder footbridge", "girder"),
])
def test_regex_other_truss_types(text, expected):
    assert extract.extract_regex(text)["truss_type"] == expected


def test_regex_the_word_through_alone_is_not_a_truss_type():
    assert extract.extract_regex("a path through the park")["truss_type"] is None


def test_regex_pratt_pony_wins_when_stated_in_full():
    assert extract.extract_regex("a Pratt pony truss")["truss_type"] == "pratt pony"


def test_regex_vehicle_detected():
    data = extract.extract_regex("pedestrian bridge that must carry a maintenance truck")
    assert data["vehicle_mentioned"] is True
    assert data["use"] == "pedestrian"       # pedestrian wording wins; the vehicle flag still stops it


# ---- LLM extraction with a fake LLM (no API key, no network) ---------------

def test_llm_extraction_with_fake_call():
    reply = json.dumps({"span_ft": 100, "width_ft": 12, "live_load_psf": 90, "dead_load_psf": None,
                        "use": "Pedestrian", "truss_type": "Pratt Pony", "vehicle_mentioned": False})
    data = extract.extract_llm("anything", call=lambda text: reply)
    assert data["span_ft"] == 100.0
    assert data["use"] == "pedestrian"           # lower-cased
    assert data["truss_type"] == "pratt pony"


def test_llm_reply_inside_code_fence_is_parsed():
    reply = '```json\n{"span_ft": "100", "width_ft": 12}\n```'
    data = extract.extract_llm("anything", call=lambda text: reply)
    assert data["span_ft"] == 100.0              # numeric string accepted
    assert data["live_load_psf"] is None         # missing keys become None


@pytest.mark.parametrize("llm_value, expected", [
    ("Pratt Pony", "pratt pony"),
    ("Pratt pony truss", "pratt pony"),
    ("Pratt", "pratt"),
    ("Pratt truss", "pratt"),
    ("Through Truss", "through truss"),
    ("pony truss", None),           # no type really named
    ("none", None),
    (None, None),
])
def test_llm_truss_type_is_cleaned_up(llm_value, expected):
    reply = json.dumps({"truss_type": llm_value})
    assert extract.extract_llm("x", call=lambda t: reply)["truss_type"] == expected


def test_llm_bad_values_become_none():
    reply = json.dumps({"span_ft": "about a hundred", "width_ft": True, "live_load_psf": "nan"})
    data = extract.extract_llm("anything", call=lambda text: reply)
    assert data["span_ft"] is None and data["width_ft"] is None and data["live_load_psf"] is None


@pytest.mark.parametrize("flag, expected", [(True, True), ("true", True), ("yes", True),
                                            (False, False), ("false", False), (None, False)])
def test_llm_vehicle_flag(flag, expected):
    reply = json.dumps({"vehicle_mentioned": flag})
    assert extract.extract_llm("x", call=lambda t: reply)["vehicle_mentioned"] is expected


@pytest.mark.parametrize("reply", ["no json here", "{not valid json}", "[1, 2, 3]"])
def test_llm_unusable_reply_raises(reply):
    with pytest.raises(extract.ExtractionError):
        extract.extract_llm("anything", call=lambda text: reply)


def test_extract_uses_fake_llm_when_online(fake_llm):
    data = extract.extract("anything", offline=False, llm_call=fake_llm(span_ft=55))
    assert data["span_ft"] == 55


# ---- lazy anthropic import --------------------------------------------------

def test_call_claude_reports_a_broken_anthropic_import(monkeypatch):
    """If `import anthropic` fails, call_claude raises a clear ExtractionError."""
    monkeypatch.setitem(sys.modules, "anthropic", None)   # makes `import anthropic` raise ImportError
    with pytest.raises(extract.ExtractionError, match="--offline"):
        extract.call_claude("anything")


def test_offline_mode_works_even_if_anthropic_import_fails(monkeypatch):
    monkeypatch.setitem(sys.modules, "anthropic", None)
    data = extract.extract("pedestrian Pratt pony truss, 100 ft span", offline=True)
    assert data["span_ft"] == 100


def test_missing_model_name_raises(monkeypatch):
    pytest.importorskip("anthropic")
    monkeypatch.delenv("ANTHROPIC_MODEL", raising=False)
    with pytest.raises(extract.ExtractionError, match="ANTHROPIC_MODEL"):
        extract.call_claude("anything")


def test_importing_project_modules_does_not_import_anthropic():
    """Run in a fresh Python so nothing else has imported anthropic first."""
    code = (
        "import sys; sys.path.insert(0, sys.argv[1]);"
        "import calc, guards, report, approval, logger, extract, agent, cli;"
        "assert 'anthropic' not in sys.modules, 'anthropic was imported at import time'"
    )
    done = subprocess.run([sys.executable, "-c", code, str(CODE_DIR)],
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
