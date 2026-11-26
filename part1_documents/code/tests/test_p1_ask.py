"""Part 1 - quote verification, abstention and answers on the REAL 2023 PDF (plus the retriever on SYNTHETIC fixtures)."""

import ask
import parse
import questions
import retrieve


# ---- quote verification --------------------------------------------------------------------------------

def chunk_of(sections, section_id="513.03"):
    """The first chunk of a real section."""
    index = parse.load_index()
    return next(c for c in index["chunks"] if c["edition"] == "2023" and c["section_id"] == section_id)


def test_a_real_quote_is_verified_with_its_page(sections):
    chunk = chunk_of(sections)
    ok, reason, page, end_page = ask.verify_quote("There are eight levels of fabricator qualification.", chunk)
    assert ok and reason == "verified"
    assert page == 382 == end_page


def test_an_altered_quote_is_rejected(sections):
    chunk = chunk_of(sections)
    ok, reason, _, _ = ask.verify_quote("There are nine levels of fabricator qualification.", chunk)
    assert not ok and "not in the chunk" in reason


def test_a_quote_that_is_in_the_chunk_but_cited_to_the_wrong_page_is_rejected(sections):
    chunk = dict(chunk_of(sections))
    chunk["page_map"] = [{"start": 0, "page": 400}]        # pretend the chunk is on page 400
    ok, reason, page, _ = ask.verify_quote("There are eight levels of fabricator qualification.", chunk)
    assert not ok and page == 400 and "not found on PDF page 400" in reason


def test_quote_on_page_checks_the_raw_pdf_page():
    assert parse.quote_on_page("2023", 382, "There are eight levels of fabricator qualification.")
    assert not parse.quote_on_page("2023", 381, "There are eight levels of fabricator qualification.")
    assert not parse.quote_on_page("2023", 382, "There are nine levels of fabricator qualification.")


def test_every_quote_of_the_required_answers_is_found_on_its_pdf_page(retriever):
    for question in (questions.Q1, questions.Q2):
        result = ask.answer(question, parse.NEW, retriever=retriever)
        assert result["found"] and result["quotes"]
        for q in result["quotes"]:
            assert q["edition"] == "2023"
            assert parse.quote_on_page("2023", q["page"], q["quote"])


# ---- abstention ------------------------------------------------------------------------------------------

def test_absent_topic_gives_exactly_the_not_found_text(retriever):
    result = ask.answer("What does the specification require for a Pratt truss bridge?", parse.NEW, retriever=retriever)
    assert not result["found"] and result["quotes"] == []
    assert ask.format_answer(result) == "Not found in the provided documents."
    assert ask.NOT_FOUND == "Not found in the provided documents."


def test_the_unknown_word_guard_names_the_missing_word(retriever):
    assert ask.unknown_words("What are the requirements for installing solar panels on a bridge?", retriever) == ["solar"]
    assert ask.unknown_words(questions.Q1, retriever) == []


def test_the_absent_topic_words_are_really_not_in_either_pdf():
    import evaluate
    for edition, term in evaluate.absence_proof(["pratt", "solar panel"]):
        assert evaluate.absence_proof([term])[(edition, term)] == 0


def test_question_with_no_matching_word_is_refused(retriever):
    result = ask.answer("zzqx qqwv", parse.NEW, retriever=retriever)
    assert not result["found"]


def test_answer_text_has_quote_edition_section_and_page(retriever):
    text = ask.format_answer(ask.answer(questions.Q1, parse.NEW, retriever=retriever))
    assert '"' in text and "(2023 edition, Section " in text and ", p. " in text


# ---- retriever on SYNTHETIC fixtures ---------------------------------------------------------------------

def test_retriever_ranks_the_matching_fixture_chunk_first(fixture_chunks):
    r = retrieve.Retriever(fixture_chunks)
    assert r.search("How must the fixture weld be inspected?", 3)[0][1]["chunk_id"] == "FIX-1-1"
    assert r.search("Paint the fixture", 3)[0][1]["chunk_id"] == "FIX-2-1"


def test_retriever_leaves_out_chunks_that_share_no_word(fixture_chunks):
    r = retrieve.Retriever(fixture_chunks)
    assert r.search("zzzz", 3) == []


def test_synonym_expansion_links_submit_and_provide():
    assert "submit" in retrieve.expand_tokens(retrieve.tokenize("provide"))
    assert any("weld" in group for group in retrieve.term_groups("welding"))


# ---- STEEL_SCOPE (Questions 1 and 2) -------------------------------------------------------------------------------

def _steel_sections(sections):
    import scope_discovery
    return {sid for sid, s in sections[parse.NEW].items() if scope_discovery.in_steel_scope(s)}


def test_steel_scope_answers_only_quote_steel_scope_sections(sections, retriever):
    steel = _steel_sections(sections)
    for question in (questions.Q1, questions.Q2):
        result = ask.answer(question, parse.NEW, retriever=retriever, scope="steel")
        assert result["found"] and result["scope"] == "steel"
        assert {q["section_id"] for q in result["quotes"]} <= steel


def test_q1_in_steel_scope_reaches_the_weld_inspection_sections(sections, retriever):
    result = ask.answer(questions.Q1, parse.NEW, retriever=retriever, scope="steel")
    cited = {q["section_id"] for q in result["quotes"]}
    assert {"513.21", "513.25"} <= cited


def test_q2_in_steel_scope_reaches_shop_drawings_documentation_and_notice(sections, retriever):
    result = ask.answer(questions.Q2, parse.NEW, retriever=retriever, scope="steel")
    cited = {q["section_id"] for q in result["quotes"]}
    assert {"513.05", "513.06"} <= cited
    notice = [q["quote"] for q in result["quotes"] if q["section_id"] == "513.04"]
    assert any("two weeks" in text for text in notice)


def test_scope_all_is_the_default_and_can_reach_outside_steel_scope(sections, retriever):
    steel = _steel_sections(sections)
    default = ask.answer(questions.Q2, parse.NEW, retriever=retriever)
    assert default["scope"] == "all"
    assert {q["section_id"] for q in default["quotes"]} - steel   # e.g. the general Submittals sections


def test_the_pratt_question_is_refused_by_the_unknown_word_guard(retriever):
    question = "What does the specification require for a Pratt truss bridge?"
    result = ask.answer(question, parse.NEW, retriever=retriever)
    assert not result["found"] and "pratt" in result["reason"]
    # With the unknown-word and score guards off, the coverage guard alone lets it through (the finding in evaluation.md).
    keep = (ask.unknown_words, ask.ABSTAIN_SCORE)
    try:
        ask.unknown_words, ask.ABSTAIN_SCORE = (lambda q, r: []), 0.0
        assert ask.answer(question, parse.NEW, retriever=retriever)["found"]
    finally:
        ask.unknown_words, ask.ABSTAIN_SCORE = keep