"""Part 1 - parse.py on the REAL PDFs: page checks, section counts and text normalisation."""

import pytest

import parse


def test_toc_pages_are_asserted_for_both_editions():
    # The verified facts: item 513 starts on 342 (2019) and 381 (2023); item 514 on 358 and 399.
    assert parse.TOC_PAGES["2019"]["513"] == 342 and parse.TOC_PAGES["2019"]["514"] == 358
    assert parse.TOC_PAGES["2023"]["513"] == 381 and parse.TOC_PAGES["2023"]["514"] == 399


def test_pdf_page_index_equals_toc_page_in_the_real_pdfs():
    # Read the headings straight from the raw PDF text (independent of the section parser).
    for edition in parse.EDITIONS:
        found = parse._raw_heading_pages(parse.EDITIONS[edition]["pdf"])
        for item, page in parse.TOC_PAGES[edition].items():
            assert found[item] == page, f"{edition} item {item}"


def test_startup_check_stops_with_a_clear_error_when_a_page_is_wrong():
    wrong = dict(parse.TOC_PAGES["2023"])
    wrong["513"] += 1
    with pytest.raises(parse.ParseError, match="Page check failed"):
        parse.check_toc_pages("2023", {}, wrong)


def test_startup_check_accepts_the_right_pages():
    parse.check_toc_pages("2023", {}, dict(parse.TOC_PAGES["2023"]))


def test_section_513_01_is_on_pdf_page_342_in_2019_and_381_in_2023(sections):
    assert sections["2019"]["513.01"]["start_page"] == 342
    assert sections["2023"]["513.01"]["start_page"] == 381
    assert sections["2019"]["513.01"]["title"] == "Description"
    assert sections["2023"]["513.01"]["title"] == "Description"


def test_513_02_is_not_new_in_2023(sections):
    # The premise "2023 adds 513.02 Fabricator Approval Procedure" is false: the 2019 edition already has it.
    assert sections["2019"]["513.02"]["title"] == "Fabricator Approval Procedure"
    assert sections["2019"]["513.02"]["start_page"] == 342
    assert sections["2023"]["513.02"]["start_page"] == 382


def test_both_editions_were_parsed_completely(index):
    assert set(index["sections"]) == {"2019", "2023"}
    assert len(index["sections"]["2019"]) > 1000 and len(index["sections"]["2023"]) > 1000
    for edition, sections in index["sections"].items():
        ids = [(s["section_id"], s["duplicate_index"]) for s in sections]
        assert len(ids) == len(set(ids)), f"duplicate section ids in {edition}"
        assert all(1 <= s["start_page"] <= s["end_page"] <= parse.EDITIONS[edition]["pages"] for s in sections)


def test_every_chunk_has_a_page_range_inside_the_document(index):
    for chunk in index["chunks"]:
        assert 1 <= chunk["start_page"] <= chunk["end_page"] <= parse.EDITIONS[chunk["edition"]]["pages"]
        assert chunk["text"].strip()


def test_long_sections_are_split_at_sub_headings(index):
    parts = [c for c in index["chunks"] if c["parts"] > 1]
    assert parts, "no section was split"
    assert all(c["section_id"] for c in parts)


def test_2023_index_pages_and_running_headers_are_not_in_the_section_text(sections):
    text = sections["2023"]["513.01"]["text"]
    assert "513.01 Description" not in text          # the index line / running header is removed
    assert "Item 513" not in text.split(". ")[0]


def test_normalize_fixes_known_glyph_problems():
    assert parse.normalize("\u201cquoted\u201d") == '"quoted"'
    assert parse.normalize("50\x03F") == "50\u00b0F"
    assert parse.normalize("a\u00a0 b\n c") == "a b c"


def test_squeeze_ignores_spaces_hyphens_and_case():
    assert parse.squeeze("Turn-of-Nut  Method.") == "turnofnutmethod"


def test_sentence_splitter_does_not_split_after_an_abbreviation():
    sentences = [s for s, _, _ in parse.split_sentences("Use No. 4 bars. Do not weld them.")]
    assert sentences == ["Use No. 4 bars.", "Do not weld them."]
