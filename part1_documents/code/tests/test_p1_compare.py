"""Part 1 - outputs/changes.csv from the REAL PDFs, the scope rule, the exact questions and the Streamlit helpers."""

import csv

import ask
import compare
import evaluate
import part1_view as view
import parse
import questions
import scope_discovery

EXPECTED_COLUMNS = ["change_id", "change_type", "topic", "old_section", "old_page", "new_section", "new_page", "summary"]


# ---- changes.csv -----------------------------------------------------------------------------------------

def test_changes_csv_has_the_exact_columns():
    with open(parse.OUT_DIR / "changes.csv", encoding="utf-8", newline="") as f:
        assert next(csv.reader(f)) == EXPECTED_COLUMNS
    assert compare.CHANGES_COLUMNS == EXPECTED_COLUMNS


def test_change_types_are_valid_and_ids_unique(changes):
    assert changes
    assert {r["change_type"] for r in changes} <= {"added", "removed", "changed"}
    assert compare.CHANGE_TYPES == ("added", "removed", "changed")
    ids = [r["change_id"] for r in changes]
    assert len(ids) == len(set(ids))


def test_added_rows_have_no_old_side_and_removed_rows_no_new_side(changes):
    for r in changes:
        if r["change_type"] == "added":
            assert not r["old_section"] and r["new_section"] and r["new_page"]
        if r["change_type"] == "removed":
            assert r["old_section"] and r["old_page"] and not r["new_section"]


def test_every_row_has_a_page_for_each_section_it_names(changes):
    for r in changes:
        assert bool(r["old_section"]) == bool(r["old_page"])
        assert bool(r["new_section"]) == bool(r["new_page"])


def test_every_change_row_is_verified_against_the_pdfs(changes, details, sections):
    for r in changes:
        assert ask.verify_change_row(r, details[r["change_id"]], sections) == [], r["change_id"]


def test_513_02_is_not_reported_as_an_added_section(changes):
    assert not [r for r in changes if r["change_type"] == "added" and r["new_section"] == "513.02"]


def test_a_known_change_is_in_changes_csv(changes):
    # 514.21: one location per 150 linear feet (2019, p. 375) became one per 300 (2023, p. 421).
    rows = [r for r in changes if r["old_section"] == "514.21" and r["new_page"] == "421" and r["old_page"] == "375"]
    assert any("150" in r["summary"] and "300" in r["summary"] for r in rows)


def test_the_six_known_change_spot_checks_pass(changes, details, sections):
    for check in evaluate.SPOT_CHECKS:
        results = evaluate.run_spot_check(check, changes, details, sections)
        assert all(ok for _, ok in results), (check["id"], [t for t, ok in results if not ok])


def test_wording_only_rows_are_kept_out_of_changes_csv(changes):
    reviewed = parse.OUT_DIR / "wording_only_review.csv"
    assert reviewed.exists()
    with open(reviewed, encoding="utf-8", newline="") as f:
        assert len(list(csv.DictReader(f))) > 0
    assert not any(r["summary"].startswith("Wording") for r in changes)


# ---- scope ----------------------------------------------------------------------------------------------

def test_scope_includes_the_required_items_and_the_steel_parts_of_711(index):
    scope = scope_discovery.choose_scope(index)[0]
    assert {"513", "514", "711"} <= set(scope)
    assert scope_discovery.steel_section_of_711("Structural Steel")
    assert not scope_discovery.steel_section_of_711("Prestressing Strand and Steel")


# ---- exact question wording and the Q3 filter (SYNTHETIC rows) -------------------------------------------

def test_the_three_required_questions_are_word_for_word():
    assert questions.Q1 == "What are the requirements for welding or weld inspection?"
    assert questions.Q2 == "What submittals or documents must the fabricator provide, and when?"
    assert questions.Q3 == "What changed about coating, galvanizing, or surface preparation between the two editions?"
    assert questions.REQUIRED_QUESTIONS == [questions.Q1, questions.Q2, questions.Q3]


def test_q3_filter_keeps_only_coating_galvanizing_and_surface_preparation_rows(fixture_changes):
    chosen = [r["change_id"] for r in questions.q3_rows(fixture_changes)]
    assert chosen == ["F4", "F1"] or set(chosen) == {"F1", "F4"}      # 'Paint' topic and 'blast' summary
    assert "F5" not in chosen and "F3" not in chosen


# ---- helpers of the Streamlit page ------------------------------------------------------------------------

def test_filter_changes_by_type_and_topic(fixture_changes):
    assert [r["change_id"] for r in view.filter_changes(fixture_changes, ["added"], None)] == ["F2"]
    assert [r["change_id"] for r in view.filter_changes(fixture_changes, None, "Fixture Paint")] == ["F4"]
    assert len(view.filter_changes(fixture_changes, [], view.ALL)) == len(fixture_changes)
    assert view.topics(fixture_changes)[0] == "Fixture Inspection"


def test_csv_download_has_the_changes_columns(fixture_changes):
    lines = view.csv_text(fixture_changes).splitlines()
    assert lines[0] == ",".join(EXPECTED_COLUMNS)
    assert len(lines) == len(fixture_changes) + 1


def test_page_answers_q1_with_citations_and_refuses_the_unanswerable_example(data):
    found, rows, _ = view.answer_rows(questions.Q1, data)
    assert found and all(r["edition"] == "2023" and r["section"] and r["page"] for r in rows)
    found, rows, note = view.answer_rows(view.UNANSWERABLE_EXAMPLE, data)
    assert not found and rows == [] and note == "Not found in the provided documents."


def test_page_answers_q3_from_verified_change_rows(data):
    found, rows, _ = view.answer_rows(questions.Q3, data)
    assert found and rows
    assert all(("coat" in (r["quote"] + r["title"]).lower() or "galvaniz" in (r["quote"] + r["title"]).lower()
                or "surface" in (r["quote"] + r["title"]).lower() or "paint" in (r["quote"] + r["title"]).lower()
                or "blast" in (r["quote"] + r["title"]).lower()) for r in rows)


def test_page_shows_old_and_new_text_with_pages_for_a_selected_row(data):
    row = next(r for r in data["changes"] if r["old_section"] == "514.21" and r["new_section"] == "514.21")
    (old_edition, old_section, old_pages, _, old_text), (new_edition, new_section, new_pages, _, new_text) = view.section_pair(row, data)
    assert (old_edition, new_edition) == ("2019", "2023") and old_section == new_section == "514.21"
    assert "p. " in old_pages and "p. " in new_pages and old_text and new_text


def test_page_shows_the_aligned_section_when_a_changed_row_has_no_text_on_one_side(data):
    """A removed or added sentence leaves one section blank in changes.csv, but the section exists in both editions."""
    rows = [r for r in data["changes"] if r["change_type"] == "changed" and (not r["old_section"] or not r["new_section"])]
    assert rows                                                     # the real data has such rows (C001 for one)
    for row in rows:
        (_, old_id, _, _, old_text), (_, new_id, _, _, new_text) = view.section_pair(row, data)
        assert old_id == new_id and old_text and new_text, row["change_id"]
    # whole sections added or removed keep the message that the section is missing in the other edition
    # (STEEL_SCOPE has no whole-section additions, so the example comes from changes_other_items.csv)
    added = next(r for r in compare.read_other_changes() if r["change_type"] == "added" and not r["old_section"])
    other_data = dict(data, details=compare.read_other_details())
    assert view.section_pair(added, other_data)[0][4] == ""


def test_compare_tab_filters_and_panels_work_in_the_running_page(changes):
    """The real page (Streamlit AppTest): filters give the right counts, panels follow the first row, no error."""
    import re
    from pathlib import Path
    from streamlit.testing.v1 import AppTest

    page = AppTest.from_file(str(Path(view.__file__).with_name("app_part1.py")), default_timeout=120).run()
    assert not page.exception

    def apply(types, topic):
        next(w for w in page.multiselect if w.label == "Change type").set_value(types)
        next(w for w in page.selectbox if w.label == "Topic").set_value(topic)
        page.run()
        assert not page.exception
        shown = [m.value for m in page.markdown if m.value.endswith(" rows shown")][-1]
        heads = [s.value for s in page.subheader if re.match(r"C\d+ \(", s.value)]
        return int(shown.split()[0]), (heads[-1] if heads else None), len(page.info)

    n, head, missing = apply([], view.ALL)
    assert n == len(changes) and head.startswith("C001 (changed)") and missing == 0   # C001: both panels have text
    added = [r for r in changes if r["change_type"] == "added"]
    n, head, missing = apply(["added"], view.ALL)
    assert n == len(added)
    if added:
        assert head.startswith(added[0]["change_id"]) and missing == 1                 # only the old side is missing
    else:                                                                              # STEEL_SCOPE has no added rows
        assert head is None
    n, head, _ = apply(["removed", "changed"], view.ALL)
    assert n == sum(1 for r in changes if r["change_type"] != "added")
    topic = next(r["topic"] for r in changes if r["change_type"] == "changed")
    n, head, _ = apply(["removed"], topic)                                              # a combination with no rows
    assert n == sum(1 for r in changes if r["change_type"] == "removed" and r["topic"] == topic)
    if n == 0:
        assert head is None


# ---- evaluation helpers -----------------------------------------------------------------------------------

def test_gold_set_is_valid_and_every_gold_phrase_is_on_its_page(sections):
    gold = evaluate.load_gold()
    assert evaluate.check_gold(gold, sections) == []
    assert len(gold) >= 20
    assert sum(1 for g in gold if g["kind"] != "answerable") >= 6
    assert sum(1 for g in gold if g["kind"] == "near-miss") >= 3


def test_the_by_eye_sheet_lists_every_steel_row_once(changes, details):
    steel_changes = [r for r in changes if _item(r) in ("513", "514", "711")]
    text = evaluate.render_verification(changes, details)
    assert text == evaluate.render_verification(list(reversed(changes)), details)          # fixed order
    for r in steel_changes:
        assert text.count(f" - {r['change_id']} (") == 1, r["change_id"]
    sheet = (evaluate.EVAL_DIR / "steel_rows_to_verify.md").read_text(encoding="utf-8")
    assert all(f" - {r['change_id']} (" in sheet for r in steel_changes)


# ---- preservation of 33 STEEL_SCOPE rows, curated merge into changes.csv, and supplementary audit files ----

def _item(row):
    return (row["new_section"] or row["old_section"])[:3]


def test_changes_other_items_csv_has_the_same_exact_columns():
    with open(parse.OUT_DIR / "changes_other_items.csv", encoding="utf-8", newline="") as f:
        assert next(csv.reader(f)) == EXPECTED_COLUMNS


def test_other_items_verification_covers_all_226_audit_rows():
    others = compare.read_other_changes()
    audit = compare.load_other_verification()
    assert len(others) == 226
    assert set(audit) == {r["change_id"] for r in others}
    assert sum(1 for v in audit.values() if v["verdict"] == "KEEP") == 146
    assert sum(1 for v in audit.values() if v["verdict"] == "EXCLUDE") == 80
    # Specific questionable pairings & artifacts must be marked EXCLUDE
    for bad_id in ("O003", "O034", "O060", "O070", "O082", "O094", "O169", "O199", "O200", "O209", "O216", "O220"):
        assert audit[bad_id]["verdict"] == "EXCLUDE", bad_id


def test_changes_csv_preserves_33_steel_rows_and_merges_only_verified_other_items(changes, sections):
    steel = {e: {sid for sid, s in sections[e].items() if scope_discovery.in_steel_scope(s)} for e in sections}
    steel_rows = [r for r in changes if r["old_section"] in steel[parse.OLD] or r["new_section"] in steel[parse.NEW]]
    assert len(steel_rows) == 33
    assert [r["change_id"] for r in steel_rows] == [f"C{i:03d}" for i in range(1, 34)]
    assert len(changes) == 33 + 146
    # Excluded bad pairings and formatting/dot-leader artifacts must NOT appear in changes.csv
    summaries = " ".join(r["summary"] for r in changes)
    assert "TABLE 509.05-1M" not in summaries
    assert "Ductile iron pipe (sanitary)" not in summaries
    assert "70113" not in summaries
    assert "Splice Nos. 14 and 18 (Nos." not in summaries
    assert not any(r["old_section"] == "710.12" or r["new_section"] == "710.12" for r in changes)


def test_no_steel_scope_row_is_in_the_other_items_file(sections):
    steel = {e: {sid for sid, s in sections[e].items() if scope_discovery.in_steel_scope(s)} for e in sections}
    others = compare.read_other_changes()
    assert others and not {_item(r) for r in others} & {"513", "514"}
    for r in others:
        assert r["old_section"] not in steel[parse.OLD] and r["new_section"] not in steel[parse.NEW], r["change_id"]


def test_the_two_files_use_different_id_ranges_and_all_rows_are_verified(changes, sections):
    others, other_details = compare.read_other_changes(), compare.read_other_details()
    assert all(r["change_id"].startswith("C") for r in changes)
    assert all(r["change_id"].startswith("O") for r in others)
    for r in others:
        assert ask.verify_change_row(r, other_details[r["change_id"]], sections) == [], r["change_id"]


def test_wording_only_review_is_still_written_for_all_compared_items():
    with open(parse.OUT_DIR / "wording_only_review.csv", encoding="utf-8", newline="") as f:
        assert len(list(csv.DictReader(f))) >= 1


def test_q3_is_built_from_verified_changes_csv_rows(changes, details):
    rows = questions.q3_rows(changes, details)
    assert rows and {"513", "514"} <= {_item(r) for r in rows}
    answers = (parse.OUT_DIR / "answers.md").read_text(encoding="utf-8")
    q3 = answers.split("## Question 3")[1].split("## Question 4")[0]
    assert "changes.csv" in q3 and "supplementary audit file" in q3
    assert "### Item 514 " in q3 and "### Item 509 " in q3


# ---- merging fragments of one block (synthetic rows, no PDF) ---------------------------------------------------

def _frag(change_id, run, text, page, section="999.01", prefix="Removed sentence"):
    side = "old" if prefix.startswith("Removed") else "new"
    row = {"change_id": change_id, "change_type": "changed", "topic": "T", "old_section": "", "old_page": "",
           "new_section": "", "new_page": "", "summary": f"{prefix}: '{text}'", "weight": 1.0, "method": "sentence",
           "old_text": "", "new_text": "", "old_evidence": "", "new_evidence": "", "run": run}
    row.update({f"{side}_section": section, f"{side}_page": page, f"{side}_text": text, f"{side}_evidence": text})
    return row


def test_fragments_of_one_removed_block_become_one_row():
    from collections import Counter
    stats = Counter()
    rows = [_frag("a", ("g", 0, "removed", 0), "First sentence of the block.", 10),
            _frag("b", ("g", 0, "removed", 0), "Second sentence of the block.", 10),
            _frag("c", ("g", 0, "removed", 0), "Third sentence of the block.", 11),
            _frag("d", ("g", 5, "removed", 1), "A separate removed sentence.", 12)]
    merged = compare.merge_runs(rows, stats)
    assert len(merged) == 2 and stats["fragments_merged"] == 2
    block = merged[0]
    assert block["summary"].startswith("Removed block of 3 sentences (PDF pages 10-11): 'First sentence")
    assert block["old_text"] == "First sentence of the block. Second sentence of the block. Third sentence of the block."
    assert block["old_evidence"] == "First sentence of the block." and block["old_page"] == 10
    assert merged[1]["summary"] == "Removed sentence: 'A separate removed sentence.'"


def test_fragments_of_different_sections_or_sides_are_not_merged():
    from collections import Counter
    rows = [_frag("a", ("g", 0, "removed", 0), "One.", 10, section="999.01"),
            _frag("b", ("g", 0, "removed", 0), "Two.", 10, section="999.02"),
            _frag("c", ("g", 0, "added", 1), "Three.", 20, prefix="Added sentence")]
    assert len(compare.merge_runs(rows, Counter())) == 3


def test_real_merged_blocks_are_checked_like_any_other_row(changes, details, sections):
    blocks = [r for r in changes if " block of " in r["summary"]]
    assert blocks
    for r in blocks:
        detail = details[r["change_id"]]
        assert len(detail["old_text"] + detail["new_text"]) > len(detail["old_evidence"] + detail["new_evidence"])
        assert ask.verify_change_row(r, detail, sections) == []


# ---- pairing a removed and an added sentence of one section (synthetic sentences, no PDF) ----------------------

class _NoKeys:
    """Stands in for the KeyIndex of the other edition: no sentence is found elsewhere."""
    def has_similar(self, key):
        return False


def _rec(text, section="999.01"):
    tokens = compare.tokenize(text)
    return {"text": text, "tokens": tokens, "key": compare.squeeze_key(tokens), "sec": {"section_id": section}}


def _block(olds, news):
    return {"i1": 0, "olds": olds, "news": news, "paired": [[o, None, 0.0] for o in olds], "used_new": set()}


def test_same_position_and_same_opening_pairs_sentences_with_low_overall_similarity():
    from collections import Counter
    old = _rec("Curve beams and girders using heat according to the oldest published standard for highway bridges.")
    new = _rec("Curve beams and girders using vacuum equipment whenever modern construction supplement permits.")
    assert compare.word_similarity(old["tokens"], new["tokens"]) < compare.SENTENCE_PAIR_SIM   # too different for the old rule
    block, stats = _block([old], [new]), Counter()
    compare.pair_by_position_and_opening([block], _NoKeys(), _NoKeys(), stats)
    assert block["paired"][0][1] is new and block["used_new"] == {0}
    assert stats["paired_same_position_and_opening"] == 1


def test_a_section_with_exactly_one_removed_and_one_added_sentence_pairs_them():
    from collections import Counter
    old = _rec("Remove the temporary supports after erection is complete and approved.")
    new = _rec("Submit certified mill test reports to the Laboratory before shipment.")
    block, stats = _block([old], [new]), Counter()
    compare.pair_by_position_and_opening([block], _NoKeys(), _NoKeys(), stats)
    assert block["paired"][0][1] is None                                   # rule 1 does not apply: different opening
    compare.pair_the_only_removed_and_added([block], {"old": [object()], "new": [object()]}, _NoKeys(), _NoKeys(), stats)
    assert block["paired"][0][1] is new and stats["paired_only_removed_and_added"] == 1


def test_unrelated_removed_and_added_sentences_stay_separate():
    from collections import Counter
    olds = [_rec("Remove the temporary supports after erection is complete and approved."),
            _rec("Store all bearing assemblies indoors until the Engineer authorizes installation.")]
    news = [_rec("Submit certified mill test reports to the Laboratory before shipment."),
            _rec("Provide written notice of fabrication start to the Office of Materials Management.")]
    block, stats = _block(olds, news), Counter()
    compare.pair_by_position_and_opening([block], _NoKeys(), _NoKeys(), stats)
    compare.pair_the_only_removed_and_added([block], {"old": [object()], "new": [object()]}, _NoKeys(), _NoKeys(), stats)
    assert [item[1] for item in block["paired"]] == [None, None] and not block["used_new"]
    assert not stats


def test_the_only_removed_and_added_rule_needs_one_section_on_each_side():
    from collections import Counter
    old = _rec("Remove the temporary supports after erection is complete and approved.")
    new = _rec("Submit certified mill test reports to the Laboratory before shipment.")
    block = _block([old], [new])
    compare.pair_the_only_removed_and_added([block], {"old": [object(), object()], "new": [object()]},
                                            _NoKeys(), _NoKeys(), Counter())
    assert block["paired"][0][1] is None


def test_a_same_opening_at_a_different_position_is_not_paired():
    from collections import Counter
    shared = "Curve beams and girders using"
    olds = [_rec(f"{shared} heat according to the oldest published standard for highway bridges.")]
    news = [_rec("Submit certified mill test reports to the Laboratory before shipment."),
            _rec(f"{shared} vacuum equipment whenever modern construction supplement permits.")]
    block = _block(olds, news)
    compare.pair_by_position_and_opening([block], _NoKeys(), _NoKeys(), Counter())
    assert block["paired"][0][1] is None


def test_513_15_heat_curving_is_one_changed_row(changes, details):
    rows = [r for r in changes if "513.15" in (r["old_section"], r["new_section"])]
    assert len(rows) == 1 and rows[0]["change_type"] == "changed"
    assert rows[0]["old_section"] == rows[0]["new_section"] == "513.15" and rows[0]["old_page"] != rows[0]["new_page"]
    text = details[rows[0]["change_id"]]
    assert "AASHTO Standard Specifications" in text["old_text"] and "AASHTO-LRFD" in text["new_text"]