"""Tests for prep_data.py.

The expected values in this file were worked out BY HAND from the 16 rows of
data.csv (see the comments next to each value). They are not copied from the
script's output.
"""

import sys
from pathlib import Path

import pandas as pd
import pytest

HERE = Path(__file__).resolve().parents[1]          # the part4_dashboard folder
sys.path.insert(0, str(HERE))

import prep_data as pdx  # noqa: E402  (must come after the sys.path line above)


@pytest.fixture(scope="module")
def projects():
    return pdx.add_project_metrics(pdx.load_projects())


def row_for(df, project_id):
    return df.loc[df["project"] == project_id].iloc[0]


# ---- row and column counts ----------------------------------------------------

def test_row_count_is_16(projects):
    assert len(projects) == 16


def test_column_count_is_17():
    raw = pdx.load_projects()
    assert raw.shape[1] == 17
    assert list(raw.columns) == pdx.EXPECTED_COLUMNS


def test_no_blank_cells():
    raw = pdx.load_projects()
    assert not raw.isna().any().any()


def test_deck_none_stays_as_text_not_missing():
    """pandas would read the text 'None' as missing by default. It must stay text."""
    raw = pdx.load_projects()
    assert raw.loc[raw["project"] == "P-2506", "deck"].iloc[0] == "None"
    assert raw.loc[raw["project"] == "P-2511", "deck"].iloc[0] == "None"
    assert raw["deck"].notna().all()


# ---- on-time count (hand-counted) -------------------------------------------------

# Late = actual_ship is AFTER promised_ship. Hand count from data.csv:
#   P-2502 (Apr 4 -> Apr 25), P-2504 (May 9 -> May 23), P-2505 (Jun 20 -> Jul 3),
#   P-2508 (Aug 15 -> Sep 5), P-2510 (Oct 3 -> Oct 10), P-2511 (Oct 31 -> Nov 14),
#   P-2602 (Feb 13 -> Mar 6), P-2603 (Mar 20 -> Mar 27)
HAND_LATE = {"P-2502", "P-2504", "P-2505", "P-2508", "P-2510", "P-2511", "P-2602", "P-2603"}


def test_on_time_count_is_8(projects):
    assert int(projects["on_time"].sum()) == 8


def test_late_projects_match_the_hand_list(projects):
    late = set(projects.loc[~projects["on_time"], "project"])
    assert late == HAND_LATE


def test_same_day_counts_as_on_time(projects):
    """P-2503 and P-2512 shipped on the promised day: on time (<=, not <)."""
    assert row_for(projects, "P-2503")["on_time"]
    assert row_for(projects, "P-2512")["on_time"]


def test_early_shipment_is_on_time_and_zero_days_late(projects):
    """P-2501 shipped Mar 12 against Mar 14 promised."""
    r = row_for(projects, "P-2501")
    assert r["on_time"]
    assert r["days_vs_promise"] == -2
    assert r["days_late"] == 0


# ---- hand-checked variances ---------------------------------------------------------

def test_hand_checked_hours_variance_P2502(projects):
    """P-2502: est 1900 h, actual 2240 h.  (2240 - 1900) / 1900 x 100 = 17.8947 %"""
    assert row_for(projects, "P-2502")["hours_var_pct"] == pytest.approx(340 / 1900 * 100, abs=1e-6)


def test_hand_checked_weight_variance_P2501(projects):
    """P-2501: est 30400 lb, actual 29500 lb.  (29500 - 30400) / 30400 x 100 = -2.9605 %"""
    assert row_for(projects, "P-2501")["weight_var_pct"] == pytest.approx(-900 / 30400 * 100, abs=1e-6)


def test_hand_checked_total_hours_variance_weighted(projects):
    """Sum of est hours = 18710, sum of actual hours = 19830.
    Weighted (sum/sum): (19830 - 18710) / 18710 x 100 = 5.9861 %"""
    summary = pdx.summarize(projects)
    assert summary.loc[0, "est_hours"] == 18710
    assert summary.loc[0, "actual_hours"] == 19830
    assert summary.loc[0, "hours_var_pct_weighted"] == pytest.approx(1120 / 18710 * 100, abs=1e-6)


def test_hand_checked_total_weight_variance_weighted(projects):
    """Sum est weight = 1,889,700 lb, sum actual = 1,959,000 lb.
    (1959000 - 1889700) / 1889700 x 100 = 3.6672 %"""
    summary = pdx.summarize(projects)
    assert summary.loc[0, "est_weight_lb"] == 1889700
    assert summary.loc[0, "actual_weight_lb"] == 1959000
    assert summary.loc[0, "weight_var_pct_weighted"] == pytest.approx(69300 / 1889700 * 100, abs=1e-4)


def test_hours_per_ton_uses_2000_lb_per_ton(projects):
    """Total actual hours 19830 over 1,959,000 lb = 979.5 tons -> 20.2450 h/ton."""
    summary = pdx.summarize(projects)
    assert summary.loc[0, "hours_per_ton_weighted"] == pytest.approx(19830 / 979.5, abs=1e-6)


def test_weighted_and_simple_averages_differ(projects):
    """Small projects count equally in the simple average, so the two numbers differ."""
    summary = pdx.summarize(projects)
    assert summary.loc[0, "hours_per_ton_weighted"] != pytest.approx(summary.loc[0, "hours_per_ton_simple"])


# ---- days late and contract value on late shipments ---------------------------------

def test_total_days_late_is_118(projects):
    """21 + 14 + 13 + 21 + 7 + 14 + 21 + 7 = 118 days late in total."""
    assert int(projects["days_late"].sum()) == 118
    assert int(pdx.summarize(projects).loc[0, "days_late_total"]) == 118


def test_headline_avg_days_late_is_over_late_shipments_only(projects):
    """HEADLINE: 118 days over the 8 late shipments = 14.75 days."""
    summary = pdx.summarize(projects)
    assert summary.loc[0, "late_shipments"] == 8
    assert summary.loc[0, "avg_days_late"] == pytest.approx(118 / 8)
    assert summary.loc[0, "avg_days_late"] == pytest.approx(14.75)


def test_secondary_avg_days_late_counts_on_time_projects_as_zero(projects):
    """SECONDARY: 118 days over all 16 projects = 7.375 days (always <= the headline)."""
    summary = pdx.summarize(projects)
    assert summary.loc[0, "avg_days_late_all_projects"] == pytest.approx(118 / 16)
    assert summary.loc[0, "avg_days_late_all_projects"] == pytest.approx(7.375)
    assert summary.loc[0, "avg_days_late_all_projects"] < summary.loc[0, "avg_days_late"]


def test_avg_days_late_by_type_hand_checked(projects):
    """Vehicle truss late projects: P-2502 21, P-2505 13, P-2603 7 = 41 days over 3 late
    (headline 13.667). Over all 5 vehicle projects: 41 / 5 = 8.2 (secondary)."""
    s = pdx.summarize(projects, "bridge_type").set_index("group")
    assert s.loc["Vehicle truss", "avg_days_late"] == pytest.approx(41 / 3)
    assert s.loc["Vehicle truss", "avg_days_late_all_projects"] == pytest.approx(41 / 5)


def test_group_with_no_late_shipment_gives_no_headline_number(projects):
    """P-2501 alone shipped early: no late shipment, so the headline is 'not a number',
    not a crash and not a made-up 0. The all-projects figure is 0."""
    only_on_time = projects[projects["project"] == "P-2501"]
    summary = pdx.summarize(only_on_time)
    assert summary.loc[0, "late_shipments"] == 0
    assert pd.isna(summary.loc[0, "avg_days_late"])
    assert summary.loc[0, "avg_days_late_all_projects"] == 0


def test_contract_value_on_late_shipments(projects):
    """640000 + 260000 + 1150000 + 340000 + 150000 + 295000 + 410000 + 430000 = 3,675,000"""
    assert int(projects["late_contract_usd"].sum()) == 3675000


# ---- type-level results (hand-counted) ----------------------------------------------

def test_vehicle_truss_on_time_is_2_of_5(projects):
    """Vehicle trusses on time: P-2509, P-2512 (2 of 5 = 40 %)."""
    s = pdx.summarize(projects, "bridge_type").set_index("group")
    assert s.loc["Vehicle truss", "on_time_count"] == 2
    assert s.loc["Vehicle truss", "on_time_pct_weighted"] == pytest.approx(40.0)


def test_total_ncrs_is_21_and_by_type_is_9_5_7(projects):
    s = pdx.summarize(projects, "bridge_type").set_index("group")
    assert int(pdx.summarize(projects)["ncrs_total"].iloc[0]) == 21
    assert s.loc["Vehicle truss", "ncrs_total"] == 9
    assert s.loc["Pedestrian truss", "ncrs_total"] == 5
    assert s.loc["Pedestrian bowstring", "ncrs_total"] == 7


# ---- validation.csv layout ---------------------------------------------------------

def test_validation_has_project_count_beside_every_group(projects):
    """n_projects sits right after 'group', and every by-type row has a count."""
    _, validation = pdx.build_outputs(projects)
    assert list(validation.columns) == ["level", "group", "n_projects", "metric", "method",
                                        "value", "numerator", "denominator"]
    assert validation["n_projects"].notna().all()
    by_type = validation[validation["level"] == "bridge_type"]
    counts = by_type.groupby("group")["n_projects"].first().to_dict()
    assert counts == {"Pedestrian bowstring": 3, "Pedestrian truss": 8, "Vehicle truss": 5}


def test_validation_has_both_avg_days_late_versions_with_clear_labels(projects):
    _, validation = pdx.build_outputs(projects)
    all_rows = validation[(validation["level"] == "all")].set_index("metric")
    headline = all_rows.loc["avg_days_late"]
    secondary = all_rows.loc["avg_days_late_all_projects"]
    assert headline["value"] == pytest.approx(14.75)
    assert headline["numerator"] == 118 and headline["denominator"] == 8
    assert "HEADLINE" in headline["method"] and "late shipments only" in headline["method"]
    assert secondary["value"] == pytest.approx(7.375)
    assert secondary["numerator"] == 118 and secondary["denominator"] == 16
    assert "SECONDARY" in secondary["method"]


# ---- input checks ----------------------------------------------------------------

def test_wrong_row_count_is_rejected(tmp_path):
    lines = (pdx.DATA_PATH).read_text(encoding="utf-8").splitlines()
    short = tmp_path / "short.csv"
    short.write_text("\n".join(lines[:-1]) + "\n", encoding="utf-8")   # drop one data row
    with pytest.raises(ValueError, match="Expected 16 rows"):
        pdx.load_projects(short)


def test_bad_date_is_rejected(tmp_path):
    text = pdx.DATA_PATH.read_text(encoding="utf-8").replace("2025-03-12", "2025-02-30")
    bad = tmp_path / "bad_date.csv"
    bad.write_text(text, encoding="utf-8")
    with pytest.raises(ValueError):
        pdx.load_projects(bad)
