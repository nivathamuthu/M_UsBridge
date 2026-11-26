"""part1_view.py - the logic behind the Streamlit page (app_part1.py), kept here so it can be tested without Streamlit.
Offline: it only reads the parsed index (cache/*.json) and outputs/changes.csv, changes_detail.csv.
"""

import csv
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import ask   # noqa: E402
import compare   # noqa: E402
import parse   # noqa: E402
import questions   # noqa: E402
import retrieve   # noqa: E402

# The example of an unanswerable question shown on the page. It is proven absent from both PDFs in outputs/answers.md.
UNANSWERABLE_EXAMPLE = "What does the specification require for a Pratt truss bridge?"

BUTTON_QUESTIONS = [("Q1", questions.Q1), ("Q2", questions.Q2), ("Q3", questions.Q3)]
ALL = "(all)"


def load_data():
    """Everything the page needs: the index, the sections by id, the 2023 retriever, the change rows and their details."""
    index = parse.load_index()
    return {"index": index, "sections": ask.sections_by_id(index), "retriever": retrieve.get_retriever(parse.NEW, index),
            "changes": compare.read_changes(), "details": compare.read_details()}


def answer_rows(question, data):
    """Ask a question of the 2023 edition. Returns (found, [row dicts with quote, edition, section, title, page], note).
    Q3 is a comparison question: it is answered from the verified rows of changes.csv, never by retrieval."""
    if question == questions.Q3:
        rows = verified_q3_rows(data)
        return bool(rows), [{"quote": r["summary"], "edition": "2019 vs 2023", "section": f"{r['old_section'] or '-'} / {r['new_section'] or '-'}",
                             "title": r["topic"], "page": f"{r['old_page'] or '-'} / {r['new_page'] or '-'}"} for r in rows], \
            f"{len(rows)} verified rows of changes.csv about coating, galvanizing or surface preparation"
    result = ask.answer(question, parse.NEW, retriever=data["retriever"])
    if not result["found"]:
        return False, [], ask.NOT_FOUND
    return True, [{"quote": q["quote"], "edition": q["edition"], "section": q["section_id"], "title": q["title"],
                   "page": ask.page_text(q).replace("pp. ", "").replace("p. ", "")} for q in result["quotes"]], result["reason"]


def verified_q3_rows(data):
    """Rows of changes.csv about coating, galvanizing or surface preparation whose evidence passes the quote check."""
    rows = questions.q3_rows(data["changes"], data["details"])
    return [r for r in rows if not ask.verify_change_row(r, data["details"][r["change_id"]], data["sections"])]


def topics(rows):
    return sorted({r["topic"] for r in rows if r["topic"]})


def filter_changes(rows, change_types=None, topic=None):
    """Rows whose change_type is in `change_types` (None or empty = all) and whose topic is `topic` (None or ALL = all)."""
    selected = []
    for row in rows:
        if change_types and row["change_type"] not in change_types:
            continue
        if topic and topic != ALL and row["topic"] != topic:
            continue
        selected.append(row)
    return selected


def section_pair(row, data):
    """Old and new side of one row: [(edition, section_id, 'p. 365' or 'pp. 365-366', evidence text, whole section text)]."""
    detail = data["details"][row["change_id"]]
    sides = []
    for edition, section_key, other_key, page_key, evidence_key in ((parse.OLD, "old_section", "new_section", "old_page", "old_evidence"),
                                                                    (parse.NEW, "new_section", "old_section", "new_page", "new_evidence")):
        section_id = row[section_key]
        if not section_id and row["change_type"] == "changed":
            # A sentence-level change (for example a removed sentence) leaves one side's section blank in changes.csv
            # because that side has no differing text. The section itself is the aligned one with the same number
            # (true for all such rows in alignment_log.csv), so show it instead of "does not exist".
            section_id = row[other_key]
        section = data["sections"][edition].get(section_id) if section_id else None
        if section is None:
            sides.append((edition, section_id, "", "", ""))
            continue
        pages = (f"p. {section['start_page']}" if section["start_page"] == section["end_page"]
                 else f"pp. {section['start_page']}-{section['end_page']}")
        sides.append((edition, section_id, f"{pages} (change on p. {row[page_key]})" if row[page_key] else pages,
                      detail[evidence_key], section["text"]))
    return sides


def csv_text(rows):
    """The given rows as CSV text with the exact columns of changes.csv (for the download button)."""
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=compare.CHANGES_COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows([{c: r[c] for c in compare.CHANGES_COLUMNS} for r in rows])
    return out.getvalue()
