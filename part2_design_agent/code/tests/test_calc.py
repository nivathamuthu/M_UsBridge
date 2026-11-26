"""Tests for calc.py - the pure engineering math (no LLM, no files)."""

import pytest

import calc


def test_check_case():
    """The brief's check case: L=100, width=12, LL=90, DL=35."""
    r = calc.calculate(span_ft=100, width_ft=12, live_load_psf=90, dead_load_psf=35)
    assert r["w_kips_per_ft"] == pytest.approx(0.75)
    assert r["moment_kip_ft"] == pytest.approx(937.5)
    assert r["height_ft"] == pytest.approx(10)
    assert r["chord_force_kips"] == pytest.approx(93.75)
    assert r["chord"] == "HSS 6x6x1/4"
    assert r["chord_capacity_kips"] == 120


def test_default_dead_load_is_35():
    """If no dead load is passed, 35 psf is used."""
    with_default = calc.calculate(100, 12, 90)
    explicit = calc.calculate(100, 12, 90, dead_load_psf=35)
    assert with_default == explicit
    assert calc.DEFAULT_DEAD_LOAD_PSF == 35


def test_custom_dead_load():
    """DL=50 -> w=(50+90)*12/2/1000=0.84, M=1050, h=10, P=105 -> still 6x6x1/4."""
    r = calc.calculate(100, 12, 90, dead_load_psf=50)
    assert r["w_kips_per_ft"] == pytest.approx(0.84)
    assert r["moment_kip_ft"] == pytest.approx(1050)
    assert r["chord_force_kips"] == pytest.approx(105)
    assert r["chord"] == "HSS 6x6x1/4"


def test_short_span_height_is_5():
    """L=30 -> L/10 = 3, so the minimum height 5 ft applies."""
    assert calc.calculate(30, 12, 90)["height_ft"] == 5
    assert calc.truss_height(30) == 5


@pytest.mark.parametrize("span, expected_h", [(40, 5), (50, 5), (60, 6), (200, 20)])
def test_height_rule(span, expected_h):
    """h = max(L/10, 5): 50 ft is the crossover point."""
    assert calc.truss_height(span) == pytest.approx(expected_h)


@pytest.mark.parametrize("force, expected", [
    (0.0, "HSS 6x6x1/4"),
    (120, "HSS 6x6x1/4"),        # exactly on the capacity -> OK (inclusive)
    (120.01, "HSS 6x6x3/8"),     # just over -> next chord up
    (175, "HSS 6x6x3/8"),
    (175.01, "HSS 8x8x3/8"),
    (240, "HSS 8x8x3/8"),
    (240.01, "HSS 8x8x1/2"),
    (315, "HSS 8x8x1/2"),
    (315.01, "HSS 10x10x1/2"),
    (400, "HSS 10x10x1/2"),
    (400.01, None),              # above the biggest chord -> none selected
])
def test_chord_boundaries(force, expected):
    name, capacity = calc.select_chord(force)
    assert name == expected
    assert (capacity is None) == (expected is None)


def test_chord_table_is_sorted_by_capacity():
    capacities = [capacity for _, capacity in calc.CHORDS]
    assert capacities == sorted(capacities)
    assert calc.MAX_CHORD_CAPACITY_KIPS == max(capacities) == 400


# The same chords as the brief, but in a scrambled order.
SCRAMBLED = [("HSS 10x10x1/2", 400), ("HSS 6x6x3/8", 175), ("HSS 8x8x1/2", 315),
             ("HSS 6x6x1/4", 120), ("HSS 8x8x3/8", 240)]


def test_sort_chords_orders_by_capacity():
    assert [name for name, _ in calc.sort_chords(SCRAMBLED)] == [
        "HSS 6x6x1/4", "HSS 6x6x3/8", "HSS 8x8x3/8", "HSS 8x8x1/2", "HSS 10x10x1/2"]
    assert SCRAMBLED[0][0] == "HSS 10x10x1/2"      # the input list itself is not changed


@pytest.mark.parametrize("force, expected", [
    (50, "HSS 6x6x1/4"), (120, "HSS 6x6x1/4"), (120.01, "HSS 6x6x3/8"),
    (240.01, "HSS 8x8x1/2"), (315.01, "HSS 10x10x1/2"), (400, "HSS 10x10x1/2"),
])
def test_selection_does_not_depend_on_list_order(force, expected):
    """A scrambled table must give the same answer as the sorted one."""
    assert calc.select_chord(force, chords=SCRAMBLED)[0] == expected
    assert calc.select_chord(force)[0] == expected


def test_scrambled_table_above_largest_capacity_selects_none():
    assert calc.select_chord(400.01, chords=SCRAMBLED) == (None, None)


def test_force_above_400_selects_no_chord():
    """Largest allowed inputs with a big dead load: P = 500 kips -> no chord."""
    r = calc.calculate(200, 16, 150, dead_load_psf=100)
    assert r["chord_force_kips"] == pytest.approx(500)
    assert r["chord"] is None
    assert r["chord_capacity_kips"] is None


@pytest.mark.parametrize("args", [(0, 12, 90), (100, 0, 90), (100, 12, 0), (-5, 12, 90)])
def test_non_positive_inputs_rejected(args):
    with pytest.raises(ValueError):
        calc.calculate(*args)


def test_negative_dead_load_rejected():
    with pytest.raises(ValueError):
        calc.calculate(100, 12, 90, dead_load_psf=-1)


def test_fmt_num():
    assert calc.fmt_num(0.75) == "0.75"
    assert calc.fmt_num(100.0) == "100"
    assert calc.fmt_num(937.5) == "937.5"
