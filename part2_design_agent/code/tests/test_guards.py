"""Tests for guards.py - the code checks that override the LLM."""

import pytest

import guards


def inputs(span=100, width=12, live=90, dead=35):
    """A valid set of inputs; tests change one value at a time."""
    return {"span_ft": span, "width_ft": width, "live_load_psf": live, "dead_load_psf": dead}


# ---- ranges --------------------------------------------------------------

@pytest.mark.parametrize("change", [
    {"span": 30}, {"span": 200},      # span limits are inclusive
    {"width": 6}, {"width": 16},      # width limits are inclusive
    {"live": 60}, {"live": 150},      # live load limits are inclusive
])
def test_values_on_the_boundary_are_allowed(change):
    assert guards.check_ranges(inputs(**change)) == []


@pytest.mark.parametrize("change, name, value, low_high", [
    ({"span": 29.99}, "span_ft", "29.99", "30 to 200 ft"),
    ({"span": 200.01}, "span_ft", "200.01", "30 to 200 ft"),
    ({"width": 5.99}, "width_ft", "5.99", "6 to 16 ft"),
    ({"width": 16.01}, "width_ft", "16.01", "6 to 16 ft"),
    ({"live": 59.99}, "live_load_psf", "59.99", "60 to 150 psf"),
    ({"live": 150.01}, "live_load_psf", "150.01", "60 to 150 psf"),
])
def test_just_outside_each_bound_is_flagged(change, name, value, low_high):
    flags = guards.check_ranges(inputs(**change))
    assert len(flags) == 1
    # The flag must name the input, its value and the allowed range.
    assert name in flags[0]
    assert value in flags[0]
    assert low_high in flags[0]


def test_several_bad_inputs_give_several_flags():
    assert len(guards.check_ranges(inputs(span=10, width=1, live=500))) == 3


def test_negative_dead_load_flagged():
    assert len(guards.check_ranges(inputs(dead=-5))) == 1


# ---- chord force ---------------------------------------------------------

def test_force_over_400_is_flagged():
    assert len(guards.check_chord_force(400.01)) == 1


def test_force_of_exactly_400_is_not_flagged():
    assert guards.check_chord_force(400) == []


# ---- vehicle keywords ----------------------------------------------------

@pytest.mark.parametrize("text", [
    "pedestrian bridge that must carry a maintenance truck",
    "a bridge for vehicle traffic",
    "must carry cars",
    "HL-93 loading",
    "needs to support an ambulance",
    "Highway bridge",
    "two buses at once",
])
def test_vehicle_words_are_found(text):
    assert guards.find_vehicle_words(text) != []


@pytest.mark.parametrize("text", [
    "a pedestrian bridge with pedestrian traffic",
    "it must carry people safely",       # 'carry' must not match 'car'
    "a business park footbridge",        # 'business' must not match 'bus'
    "100 ft span, 12 ft wide",
])
def test_non_vehicle_text_is_not_flagged(text):
    assert guards.find_vehicle_words(text) == []


# ---- scope check (either source triggers the vehicle stop) ----------------

def test_keyword_alone_triggers_vehicle_stop():
    flags = guards.check_scope("must carry a maintenance truck", "pedestrian", "pratt pony", False)
    assert len(flags) == 1 and "Vehicle" in flags[0]


def test_llm_flag_alone_triggers_vehicle_stop():
    flags = guards.check_scope("a plain request with no keywords", "pedestrian", "pratt pony", True)
    assert len(flags) == 1 and "Vehicle" in flags[0]


def test_use_vehicle_triggers_vehicle_stop():
    flags = guards.check_scope("a plain request", "vehicle", "pratt pony", False)
    assert len(flags) == 1


def test_pedestrian_pratt_pony_is_in_scope():
    assert guards.check_scope("pedestrian Pratt pony truss", "pedestrian", "pratt pony", False) == []


def test_other_truss_type_is_stopped():
    flags = guards.check_scope("pedestrian Warren truss", "pedestrian", "warren", False)
    assert len(flags) == 1 and "warren" in flags[0]


def test_other_use_is_stopped():
    flags = guards.check_scope("a railway bridge", "other", "pratt pony", False)
    assert len(flags) == 1 and "other" in flags[0]
