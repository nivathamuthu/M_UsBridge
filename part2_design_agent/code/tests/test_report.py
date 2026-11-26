"""Tests for report.py - the Markdown summary."""

from datetime import date

import agent

CHECK_CASE = "Pedestrian Pratt pony truss, 100 ft span, 12 ft wide, 90 psf live load."


def make_result(log_file, text=CHECK_CASE):
    return agent.run_request(text, offline=True, log_path=log_file, today=date(2026, 11, 24))


def test_report_has_all_sections(log_file):
    md = make_result(log_file)["report_md"]
    for heading in ("## Inputs", "## Assumptions", "## Calculation steps",
                    "## Selected chord", "## Flags", "## Approval"):
        assert heading in md
    assert CHECK_CASE in md                  # header shows the request
    assert "24-11-2026" in md                # and the date


def test_report_shows_every_step_with_formula_values_and_units(log_file):
    md = make_result(log_file)["report_md"]
    assert "w = (DL + LL) x b / 2 / 1000 = (35 + 90) x 12 / 2 / 1000 = **0.75 kips/ft**" in md
    assert "M = w x L^2 / 8 = 0.75 x 100^2 / 8 = **937.5 kip-ft**" in md
    assert "h = max(L / 10, 5) = max(100 / 10, 5) = **10 ft**" in md
    assert "P = M / h = 937.5 / 10 = **93.75 kips**" in md
    assert "**HSS 6x6x1/4** (capacity 120 kips)" in md


def test_inputs_table_shows_source_user_or_default(log_file):
    md = make_result(log_file)["report_md"]
    assert "| Span (L) | 100 | ft | user |" in md
    assert "| Dead load (DL) | 35 | psf | default |" in md


def test_custom_dead_load_is_marked_as_user(log_file):
    md = make_result(log_file, CHECK_CASE + " Dead load of 50 psf.")["report_md"]
    assert "| Dead load (DL) | 50 | psf | user |" in md


def test_new_report_is_draft_with_no_approver(log_file):
    md = make_result(log_file)["report_md"]
    assert "**Status:** DRAFT" in md
    assert "**Approver:** (none)" in md


def test_approved_report_shows_name_and_date(log_file):
    result = make_result(log_file)
    agent.apply_approval(result, "Demo Engineer", "yes", log_path=log_file, today=date(2026, 11, 25))
    md = result["report_md"]
    assert "**Status:** APPROVED" in md
    assert "**Approver:** Demo Engineer" in md
    assert "**Date:** 25-11-2026" in md


def test_stopped_report_says_no_calculation(log_file):
    md = make_result(log_file, CHECK_CASE + " It must carry a maintenance truck.")["report_md"]
    assert "No calculation was performed" in md
    assert "None selected." in md
    assert "never be approved as final" in md
