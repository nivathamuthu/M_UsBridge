"""Tests for approval.py - the human approval rules."""

from datetime import date

import pytest

import approval


def test_new_block_is_draft():
    assert approval.new_approval() == {"status": "DRAFT", "approver": None, "date": None}


def test_named_approver_typing_yes_approves():
    block = approval.try_approve("Demo Engineer", "yes", flagged=False, today=date(2026, 11, 24))
    assert block == {"status": "APPROVED", "approver": "Demo Engineer", "date": "24-11-2026"}


def test_yes_is_accepted_in_any_case_with_spaces():
    block = approval.try_approve("Jane", "  YES ", flagged=False)
    assert block["status"] == "APPROVED"


@pytest.mark.parametrize("name", ["", "   ", None])
def test_empty_approver_name_is_rejected(name):
    with pytest.raises(ValueError):
        approval.try_approve(name, "yes", flagged=False)


@pytest.mark.parametrize("answer", ["no", "y", "yes please", "", None])
def test_anything_but_yes_stays_draft(answer):
    block = approval.try_approve("Jane", answer, flagged=False)
    assert block["status"] == "DRAFT"
    assert block["approver"] is None


def test_flagged_run_can_never_be_approved():
    with pytest.raises(ValueError):
        approval.try_approve("Jane", "yes", flagged=True)
