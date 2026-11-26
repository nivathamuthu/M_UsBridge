"""approval.py - human approval rules.

A run stays DRAFT until a NAMED approver types "yes".
A flagged run can never be approved as final.
"""

from datetime import date

# Dates in reports use day-month-year, like the ORIGINALITY.txt date.
DATE_FORMAT = "%d-%m-%Y"


def new_approval():
    """The starting approval block: always DRAFT, nobody has approved."""
    return {"status": "DRAFT", "approver": None, "date": None}


def try_approve(approver_name, answer, flagged, today=None):
    """Return the approval block after an approval attempt.

    - flagged run          -> ValueError (can never be approved as final)
    - empty/blank name     -> ValueError (name is required)
    - answer is not "yes"  -> stays DRAFT
    - named approver + "yes" -> APPROVED with name and date
    """
    if flagged:
        raise ValueError("This run is flagged and can never be approved as final.")

    name = (approver_name or "").strip()
    if not name:
        raise ValueError("Approver name is required and cannot be empty.")

    if (answer or "").strip().lower() != "yes":
        return new_approval()

    today = today or date.today()
    return {"status": "APPROVED", "approver": name, "date": today.strftime(DATE_FORMAT)}
