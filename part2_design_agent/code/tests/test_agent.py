"""End-to-end tests of the workflow in agent.py.

No API key is needed: the LLM is replaced by the `fake_llm` fixture (see
conftest.py) or we use --offline style extraction.
"""

from datetime import date

import pytest

import agent
import logger

TODAY = date(2026, 11, 24)
CHECK_CASE = "Pedestrian Pratt pony truss, 100 ft span, 12 ft wide, 90 psf live load."


def run(text, log_file, **kwargs):
    """Run a request in offline mode with a temporary log file."""
    return agent.run_request(text, offline=True, log_path=log_file, today=TODAY, **kwargs)


def steps_of(log_file):
    return [line["step"] for line in logger.read_log(log_file)]


# ---- normal runs ----------------------------------------------------------

def test_check_case_offline(log_file):
    r = run(CHECK_CASE, log_file)
    assert r["outcome"] == "CALCULATED"
    assert r["flags"] == []
    assert r["calc"]["w_kips_per_ft"] == pytest.approx(0.75)
    assert r["calc"]["moment_kip_ft"] == pytest.approx(937.5)
    assert r["calc"]["height_ft"] == pytest.approx(10)
    assert r["calc"]["chord_force_kips"] == pytest.approx(93.75)
    assert r["calc"]["chord"] == "HSS 6x6x1/4"
    assert r["approval"]["status"] == "DRAFT"
    assert r["inputs"]["dead_load_psf"] == {"value": 35.0, "units": "psf", "source": "default"}


def test_check_case_with_mocked_llm(log_file, fake_llm):
    """Same answer when the (fake) LLM does the extraction."""
    llm = fake_llm(span_ft=100, width_ft=12, live_load_psf=90, use="pedestrian", truss_type="pratt pony")
    r = agent.run_request("any text", offline=False, llm_call=llm, log_path=log_file, today=TODAY)
    assert r["outcome"] == "CALCULATED"
    assert r["calc"]["chord_force_kips"] == pytest.approx(93.75)
    assert logger.read_log(log_file)[0]["tool"] == "extract_llm"


def test_custom_dead_load_from_user(log_file):
    r = run(CHECK_CASE + " Dead load of 50 psf.", log_file)
    assert r["inputs"]["dead_load_psf"]["source"] == "user"
    assert r["calc"]["w_kips_per_ft"] == pytest.approx(0.84)
    assert r["calc"]["chord_force_kips"] == pytest.approx(105)


def test_short_span_uses_minimum_height(log_file):
    r = run("Pedestrian Pratt pony truss, 30 ft span, 12 ft wide, 90 psf live load.", log_file)
    assert r["outcome"] == "CALCULATED"
    assert r["calc"]["height_ft"] == 5


@pytest.mark.parametrize("span, width, live", [(30, 6, 60), (200, 16, 150), (30, 16, 150), (200, 6, 60)])
def test_boundary_values_are_calculated(log_file, span, width, live):
    r = run(f"Pedestrian Pratt pony truss, {span} ft span, {width} ft wide, {live} psf live load.", log_file)
    assert r["outcome"] == "CALCULATED"
    assert r["flags"] == []


# ---- chord force above 400 kips ----------------------------------------------

def test_force_over_400_is_flagged_and_no_chord(log_file):
    r = run("Pedestrian Pratt pony truss, 200 ft span, 16 ft wide, 150 psf live load, "
            "dead load of 100 psf.", log_file)
    assert r["outcome"] == "CALCULATED"
    assert r["calc"]["chord_force_kips"] == pytest.approx(500)
    assert r["calc"]["chord"] is None
    assert len(r["flags"]) == 1 and "500" in r["flags"][0]
    assert "None selected." in r["report_md"]


def test_flagged_run_cannot_be_approved(log_file):
    r = run("Pedestrian Pratt pony truss, 200 ft span, 16 ft wide, 150 psf live load, "
            "dead load of 100 psf.", log_file)
    with pytest.raises(ValueError):
        agent.apply_approval(r, "Jane", "yes", log_path=log_file)
    assert r["approval"]["status"] == "DRAFT"


# ---- missing information -----------------------------------------------------------

def test_missing_info_asks_questions_and_does_not_calculate(log_file):
    r = run("I need a pedestrian Pratt pony truss with a 100 ft span.", log_file)
    assert r["outcome"] == "NEEDS_INFO"
    assert r["calc"] is None
    assert r["report_md"] is None
    assert len(r["questions"]) == 2                      # width and live load
    assert any("width" in q for q in r["questions"])
    assert any("live load" in q for q in r["questions"])
    assert "calculate" not in steps_of(log_file)


def test_nothing_given_asks_for_everything_required(log_file):
    """Span, width, live load and pedestrian use are required. Truss type is NOT (it is assumed)."""
    r = run("Please design me a bridge.", log_file)
    assert r["outcome"] == "NEEDS_INFO"
    assert len(r["questions"]) == 4
    assert not any("truss" in q.lower() for q in r["questions"])


def test_pedestrian_use_is_still_required(log_file):
    r = run("A Pratt pony truss, 100 ft span, 12 ft wide, 90 psf live load.", log_file)
    assert r["outcome"] == "NEEDS_INFO"
    assert r["calc"] is None
    assert len(r["questions"]) == 1 and "pedestrian" in r["questions"][0]


def test_unclear_values_from_llm_are_treated_as_missing(log_file, fake_llm):
    llm = fake_llm(span_ft="about a hundred", width_ft=12, live_load_psf=90,
                   use="pedestrian", truss_type="pratt pony")
    r = agent.run_request("x", offline=False, llm_call=llm, log_path=log_file, today=TODAY)
    assert r["outcome"] == "NEEDS_INFO"
    assert any("span" in q for q in r["questions"])


def test_cannot_approve_when_info_is_missing(log_file):
    r = run("I need a pedestrian Pratt pony truss with a 100 ft span.", log_file)
    with pytest.raises(ValueError):
        agent.apply_approval(r, "Jane", "yes", log_path=log_file)


# ---- vehicles and wrong structure type ---------------------------------------------------

@pytest.mark.parametrize("text", [
    "Pedestrian Pratt pony truss, 100 ft span, 12 ft wide, 90 psf live load, "
    "a pedestrian bridge that must carry a maintenance truck.",
    "Vehicle bridge, Pratt pony truss, 100 ft span, 12 ft wide, 90 psf live load.",
    "Pedestrian Pratt pony truss, 100 ft span, 12 ft wide, 90 psf live load, plus occasional cars.",
    "A pedestrian bridge that must carry a maintenance truck.",       # also missing info: vehicle wins
])
def test_vehicle_requests_are_stopped(log_file, text):
    r = run(text, log_file)
    assert r["outcome"] == "STOPPED"
    assert r["calc"] is None
    assert any("Vehicle" in flag for flag in r["flags"])
    assert "calculate" not in steps_of(log_file)


def test_llm_classification_alone_stops_a_vehicle_request(log_file, fake_llm):
    """No vehicle keyword in the text, but the (fake) LLM says a vehicle is mentioned."""
    llm = fake_llm(span_ft=100, width_ft=12, live_load_psf=90, use="pedestrian",
                   truss_type="pratt pony", vehicle_mentioned=True)
    r = agent.run_request("a plain request with no keywords", offline=False, llm_call=llm,
                          log_path=log_file, today=TODAY)
    assert r["outcome"] == "STOPPED"
    assert r["calc"] is None


def test_keyword_alone_stops_even_if_llm_says_no_vehicle(log_file, fake_llm):
    """The LLM says no vehicle, but the keyword check still triggers (code is authoritative)."""
    llm = fake_llm(span_ft=100, width_ft=12, live_load_psf=90, use="pedestrian",
                   truss_type="pratt pony", vehicle_mentioned=False)
    r = agent.run_request("carry a maintenance truck", offline=False, llm_call=llm,
                          log_path=log_file, today=TODAY)
    assert r["outcome"] == "STOPPED"


def test_non_pratt_pony_truss_is_stopped(log_file):
    r = run("Pedestrian Warren truss, 100 ft span, 12 ft wide, 90 psf live load.", log_file)
    assert r["outcome"] == "STOPPED"
    assert "warren" in r["flags"][0]


@pytest.mark.parametrize("type_phrase, shown_type", [
    ("through truss", "through truss"),
    ("Pratt through truss", "through truss"),
    ("bowstring truss", "bowstring"),
    ("arch", "arch"),
    ("girder", "girder"),
])
def test_other_truss_types_are_flagged_for_an_engineer(log_file, type_phrase, shown_type):
    r = run(f"A pedestrian {type_phrase} bridge, 100 ft span, 12 ft wide, 90 psf live load.", log_file)
    assert r["outcome"] == "STOPPED"
    assert r["calc"] is None
    assert len(r["flags"]) == 1
    assert shown_type in r["flags"][0] and "engineer" in r["flags"][0]
    assert r["assumptions"] == []                  # a different type is never assumed away
    assert "calculate" not in steps_of(log_file)
    with pytest.raises(ValueError):                # and it can never be approved
        agent.apply_approval(r, "Jane", "yes", log_path=log_file)


def test_through_truss_flagged_with_mocked_llm(log_file, fake_llm):
    llm = fake_llm(span_ft=100, width_ft=12, live_load_psf=90, use="pedestrian", truss_type="through truss")
    r = agent.run_request("x", offline=False, llm_call=llm, log_path=log_file, today=TODAY)
    assert r["outcome"] == "STOPPED"


# ---- assumed truss type ---------------------------------------------------------------------

EXACT_SENTENCE = ("We need a pedestrian bridge for a park trail, 100 ft span, 12 ft wide, "
                  "standard 90 psf live load.")


def assumptions_section(markdown):
    """The text between the '## Assumptions' and '## Calculation steps' headings."""
    return markdown.split("## Assumptions")[1].split("## Calculation steps")[0]


def test_exact_exercise_sentence_end_to_end_offline(log_file):
    r = run(EXACT_SENTENCE, log_file)
    assert r["outcome"] == "CALCULATED"
    assert r["flags"] == []
    assert r["calc"]["chord_force_kips"] == pytest.approx(93.75)
    assert r["calc"]["chord"] == "HSS 6x6x1/4"
    # The truss type was not mentioned, so it is ASSUMED and listed as an assumption:
    assert r["inputs"]["truss_type"] == {"value": "pratt pony", "units": "-", "source": "assumed"}
    assert len(r["assumptions"]) == 1 and "Pratt pony truss" in r["assumptions"][0]
    section = assumptions_section(r["report_md"])
    assert "Pratt pony truss was assumed" in section and "(source: assumed)." in section
    assert ". (source" not in section                     # no stray period before the bracket
    assert "| Truss type | pratt pony | - | assumed |" in r["report_md"]
    assert r["approval"]["status"] == "DRAFT"


def test_the_assumption_is_recorded_in_the_log_as_assumed(log_file):
    run(EXACT_SENTENCE, log_file)
    lines = logger.read_log(log_file)
    step = next(line for line in lines if line["step"] == "assumptions")
    assert step["inputs"] == {"truss_type_extracted": None}
    assert step["outputs"]["assumed"]["truss_type"]["value"] == "pratt pony"
    assert step["outputs"]["assumed"]["truss_type"]["source"] == "assumed"


def test_bare_pratt_truss_is_accepted_with_an_assumption_note(log_file):
    r = run("A pedestrian Pratt truss, 100 ft span, 12 ft wide, 90 psf live load.", log_file)
    assert r["outcome"] == "CALCULATED"
    assert r["calc"]["chord"] == "HSS 6x6x1/4"
    assert r["inputs"]["truss_type"]["source"] == "assumed"
    assert "accepted as a Pratt pony truss" in assumptions_section(r["report_md"])
    step = next(l for l in logger.read_log(log_file) if l["step"] == "assumptions")
    assert step["inputs"] == {"truss_type_extracted": "pratt"}


def test_truss_type_stated_in_full_is_not_an_assumption(log_file):
    r = run(CHECK_CASE, log_file)
    assert r["inputs"]["truss_type"]["source"] == "user"
    assert r["assumptions"] == []
    assert "was assumed" not in r["report_md"]


def test_assumption_with_mocked_llm_when_truss_type_is_null(log_file, fake_llm):
    llm = fake_llm(span_ft=100, width_ft=12, live_load_psf=90, use="pedestrian", truss_type=None)
    r = agent.run_request("x", offline=False, llm_call=llm, log_path=log_file, today=TODAY)
    assert r["outcome"] == "CALCULATED"
    assert r["inputs"]["truss_type"]["source"] == "assumed"


def test_a_vehicle_request_is_still_stopped_when_the_truss_is_assumed(log_file):
    r = run("A pedestrian bridge for a park trail that must carry a maintenance truck, "
            "100 ft span, 12 ft wide, 90 psf live load.", log_file)
    assert r["outcome"] == "STOPPED"


def test_non_pedestrian_use_is_stopped(log_file, fake_llm):
    llm = fake_llm(span_ft=100, width_ft=12, live_load_psf=90, use="other", truss_type="pratt pony")
    r = agent.run_request("a railway bridge", offline=False, llm_call=llm, log_path=log_file, today=TODAY)
    assert r["outcome"] == "STOPPED"


# ---- out of range ----------------------------------------------------------------------------------

@pytest.mark.parametrize("span, width, live, name, value", [
    (29.99, 12, 90, "span_ft", "29.99"),
    (200.01, 12, 90, "span_ft", "200.01"),
    (100, 5.99, 90, "width_ft", "5.99"),
    (100, 16.01, 90, "width_ft", "16.01"),
    (100, 12, 59.99, "live_load_psf", "59.99"),
    (100, 12, 150.01, "live_load_psf", "150.01"),
])
def test_just_outside_each_bound_is_stopped(log_file, span, width, live, name, value):
    r = run(f"Pedestrian Pratt pony truss, {span} ft span, {width} ft wide, {live} psf live load.", log_file)
    assert r["outcome"] == "STOPPED"
    assert r["calc"] is None
    assert len(r["flags"]) == 1
    assert name in r["flags"][0] and value in r["flags"][0]      # names the input and its value
    assert "allowed range" in r["flags"][0]
    assert "calculate" not in steps_of(log_file)


# ---- approval through the agent -------------------------------------------------------------------------

def test_approval_flow(log_file):
    r = run(CHECK_CASE, log_file)
    agent.apply_approval(r, "Demo Engineer", "no", log_path=log_file, today=TODAY)
    assert r["approval"]["status"] == "DRAFT"
    agent.apply_approval(r, "Demo Engineer", "yes", log_path=log_file, today=TODAY)
    assert r["approval"] == {"status": "APPROVED", "approver": "Demo Engineer", "date": "24-11-2026"}


def test_empty_approver_is_rejected_by_the_agent(log_file):
    r = run(CHECK_CASE, log_file)
    with pytest.raises(ValueError):
        agent.apply_approval(r, "   ", "yes", log_path=log_file)
    assert r["approval"]["status"] == "DRAFT"


# ---- run log -------------------------------------------------------------------------------------------------

def test_log_schema_and_steps_for_a_normal_run(log_file):
    r = run(CHECK_CASE, log_file)
    agent.apply_approval(r, "Demo Engineer", "yes", log_path=log_file, today=TODAY)
    lines = logger.read_log(log_file)
    assert [l["step"] for l in lines] == ["extract", "assumptions", "scope_check", "missing_check",
                                           "range_check", "calculate", "chord_force_check",
                                           "report", "approval"]
    for line in lines:
        assert list(line.keys()) == ["timestamp", "run_id", "step", "tool", "inputs", "outputs"]
        assert line["run_id"] == r["run_id"]
    calc_line = lines[5]
    assert calc_line["tool"] == "calc.calculate"
    assert calc_line["outputs"]["chord_force_kips"] == pytest.approx(93.75)


def test_log_steps_for_stopped_and_missing_runs(log_file):
    run("I need a pedestrian Pratt pony truss with a 100 ft span.", log_file)
    assert steps_of(log_file) == ["extract", "assumptions", "scope_check", "missing_check"]


def test_two_runs_share_one_log_with_different_run_ids(log_file):
    a, b = run(CHECK_CASE, log_file), run(CHECK_CASE, log_file)
    ids = {line["run_id"] for line in logger.read_log(log_file)}
    assert ids == {a["run_id"], b["run_id"]} and len(ids) == 2
