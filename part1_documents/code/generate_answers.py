"""generate_answers.py - writes outputs/answers.md. Every word of the file comes from code: the questions from
questions.py, the quotes and citations from ask.py (Q1, Q2) or from the verified rows of changes.csv (Q3), and the
'unanswerable' question's response is whatever the tool really printed.

Run from the project folder (after parse.py, scope_discovery.py and compare.py):
  python part1_documents/code/generate_answers.py                 (default: --scope steel)
  python part1_documents/code/generate_answers.py --scope all     (Questions 1, 2 and 4 from the whole 2023 book)

--scope steel answers Questions 1 and 2 only from STEEL_SCOPE chunks: Items 513 and 514 and the steel, welding and bolt
sections of Item 711 (scope_discovery.in_steel_scope). --scope all uses every section of the book.
"""

import argparse

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import ask   # noqa: E402
import compare   # noqa: E402
import parse   # noqa: E402
import questions   # noqa: E402

Q3_ROWS_PER_ITEM = 3        # the answer shows the first rows of each Item; changes.csv has them all

# Topics that should NOT be in a bridge-steel specification. The first one that is absent from BOTH PDFs (proved by
# searching every page) is used for the unanswerable question. 'must_be_absent' are the words that are searched for.
UNANSWERABLE_CANDIDATES = [
    ("Pratt truss", ["pratt"], "What does the specification require for a Pratt truss bridge?"),
    ("pony truss", ["pony"], "What does the specification require for a pony truss bridge?"),
    ("steel price", ["price of steel", "steel price"], "What is the price of structural steel per ton?"),
]


def count_word(edition, word):
    """How many times `word` (whole word, any case) occurs in the raw text of every page of an edition."""
    doc = parse._open(parse.EDITIONS[edition]["pdf"])
    pattern = re.compile(r"\b" + re.escape(word) + r"\b", re.I)
    return sum(len(pattern.findall(page.get_text())) for page in doc)


def choose_unanswerable():
    """(topic, question, proof_lines). Proof: the search words and their counts in both editions."""
    for topic, words, question in UNANSWERABLE_CANDIDATES:
        counts = {(e, w): count_word(e, w) for e in parse.EDITIONS for w in words}
        proof = [f"'{w}' occurs {counts[(e, w)]} times in the {e} edition ({parse.EDITIONS[e]['pages']} pages)"
                 for e in parse.EDITIONS for w in words]
        if all(n == 0 for n in counts.values()):
            return topic, question, proof
    raise SystemExit("None of the unanswerable candidates is absent from both documents; add another candidate.")


def citations_table(quotes):
    lines = ["| Edition | Section | Page | Section title |", "|---|---|---|---|"]
    seen = set()
    for q in quotes:
        key = (q["section_id"], q["page"], q["end_page"])
        if key in seen:
            continue
        seen.add(key)
        lines.append(f"| {q['edition']} | {q['section_id']} | {ask.page_text(q).replace('p. ', '').replace('pp. ', '')} "
                     f"| {q['title']} |")
    return lines


SCOPE_TEXT = {"steel": "STEEL_SCOPE only (Items 513 and 514, and the steel, welding and bolt sections of Item 711)",
              "all": "the whole book (every Item)"}


def render_extractive(number, question, result):
    lines = [f"## Question {number}", "", f"**{question}**", "", "**Answer** (sentences copied word for word from the "
             f"{parse.NEW} edition; nothing is paraphrased; searched in {SCOPE_TEXT[result['scope']]}):", ""]
    lines += ["```text", ask.format_answer(result), "```", ""]
    if result["found"]:
        lines += ["**Citations** (edition, section, PDF page; each quote was checked inside its chunk and on its page):",
                  ""] + citations_table(result["quotes"]) + [""]
    lines += [f"Checks: best BM25 chunk score {result['top_score']:.2f} (threshold {ask.ABSTAIN_SCORE}); the quotes cover "
              f"{result['coverage']:.0%} of the question's words (minimum {ask.MIN_COVERAGE:.0%}); quotes dropped by the "
              f"verification: {len(result['dropped'])}.", ""]
    return lines


def render_q3(change_rows, details, index):
    sections = ask.sections_by_id(index)
    matched = questions.q3_rows(change_rows, details)
    verified, failed = [], []
    for row in matched:
        problems = ask.verify_change_row(row, details[row["change_id"]], sections)
        (failed if problems else verified).append((row, problems))
    lines = ["## Question 3", "", f"**{questions.Q3}**", "",
             f"Answered from the verified rows of `changes.csv` ({len(change_rows)} curated rows across the compared "
             f"specifications: 33 preserved STEEL_SCOPE rows plus {max(len(change_rows) - 33, 0)} PDF-verified "
             f"meaningful rows merged from `changes_other_items.csv`, excluding formatting-only, artifact, wording-only, "
             f"and incorrect pairings; `changes_other_items.csv` is retained as a supplementary audit file), not from retrieval. "
             f"Rows about coating, galvanizing or surface preparation (keywords: {', '.join(questions.Q3_KEYWORDS)}): "
             f"{len(matched)}; verified (their text is inside the cited section and on the cited PDF page of each edition): "
             f"{len(verified)}.", ""]
    if not verified:
        lines += ["```text", ask.NOT_FOUND, "```", ""]
        return lines
    by_item = {}
    for row, _ in verified:
        item = (row["new_section"] or row["old_section"])[:3]
        by_item.setdefault(item, []).append(row)
    titles = {s["item"]: s["item_title"] for e in index["sections"] for s in index["sections"][e]}
    ordered = sorted(by_item.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    lines += ["Verified rows per Item (the answer lists the first "
              f"{Q3_ROWS_PER_ITEM} of each Item; rows whose section title names the topic come first, then the heaviest "
              "change first; all rows are in `changes.csv`):", "", "| Item | Title | Rows |", "|---|---|---|"]
    lines += [f"| {item} | {titles.get(item, '')} | {len(rows)} |" for item, rows in ordered]
    lines += [""]
    for item, rows in ordered:
        lines += [f"### Item {item} {titles.get(item, '')}", ""]
        for row in rows[:Q3_ROWS_PER_ITEM]:
            d = details[row["change_id"]]
            old = (f"{parse.OLD} edition, Section {row['old_section']}, p. {row['old_page']}" if row["old_section"]
                   else f"{parse.OLD} edition: not present")
            new = (f"{parse.NEW} edition, Section {row['new_section']}, p. {row['new_page']}" if row["new_section"]
                   else f"{parse.NEW} edition: not present")
            lines += [f"- **{row['change_id']}** ({row['change_type']}) *{row['topic']}*: {row['summary']}",
                      f"  - Old: ({old})" + (f' "{d["old_evidence"]}"' if d["old_evidence"] else ""),
                      f"  - New: ({new})" + (f' "{d["new_evidence"]}"' if d["new_evidence"] else "")]
        lines += [""]
    lines += [f"Rows that matched but failed verification: {len(failed)}."
              + (" " + "; ".join(f"{r['change_id']}: {', '.join(p)}" for r, p in failed) if failed else ""), ""]
    return lines


def build(scope="steel"):
    index = parse.load_index()
    change_rows, details = compare.read_changes(), compare.read_details()
    lines = ["# Part 1 - answers", "",
             "Generated by `part1_documents/code/generate_answers.py`. Questions 1 and 2 are answered from the 2023 "
             "edition by `ask.py` (extractive: quoted sentences), searching " + SCOPE_TEXT[scope] + ". Question 3 is answered from the verified rows of "
             "`changes.csv`. Pages are PDF page numbers, which equal the table-of-contents page numbers of the provided "
             "files (for the 2019 file they differ from the printed pages of the official specification; see the README).",
             ""]
    lines += render_extractive(1, questions.Q1, ask.answer(questions.Q1, scope=scope))
    lines += render_extractive(2, questions.Q2, ask.answer(questions.Q2, scope=scope))
    lines += render_q3(change_rows, details, index)
    topic, question, proof = choose_unanswerable()
    result = ask.answer(question, scope=scope)
    lines += ["## Question 4 (unanswerable on purpose)", "", f"**{question}**", "",
              f"Why it is unanswerable: the topic '{topic}' is not in either document. Proof (search of the raw text of "
              "every page):", ""] + [f"- {p}" for p in proof]
    lines += ["", "**The tool's real response:**", "", "```text", ask.format_answer(result), "```", "",
              f"Checks: best BM25 chunk score {result['top_score']:.2f}; coverage {result['coverage']:.0%}; reason: "
              f"{result['reason']}.", ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Write outputs/answers.md.")
    parser.add_argument("--scope", default="steel", choices=["steel", "all"],
                        help="steel (default) = STEEL_SCOPE only for Questions 1, 2 and 4; all = the whole book")
    args = parser.parse_args()
    path = parse.OUT_DIR / "answers.md"
    parse.OUT_DIR.mkdir(exist_ok=True)
    path.write_text(build(args.scope), encoding="utf-8")
    print(f"Wrote {path}")


if __name__ == "__main__":
    main()
