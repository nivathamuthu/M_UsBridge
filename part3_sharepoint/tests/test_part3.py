"""Tests for Part 3: the proposal files and the optional (untested-against-a-tenant) Graph script.

No tenant, no network, no credentials: Graph responses are faked.
Run from the project folder:  pytest part3_sharepoint -v
"""

import re
import sys
from pathlib import Path

import pytest

PART3 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PART3))
sys.path.insert(0, str(PART3 / "optional_script"))

import build_proposal as bp          # noqa: E402
import read_library as rl            # noqa: E402

from docx import Document            # noqa: E402

DOCX = PART3 / "SharePoint_Proposal.docx"
PDF = PART3 / "SharePoint_Proposal.pdf"


# ---- the Word file ------------------------------------------------------------------

@pytest.fixture(scope="module")
def docx_text():
    document = Document(str(DOCX))
    parts = [p.text for p in document.paragraphs]
    for table in document.tables:
        for row in table.rows:
            parts.extend(cell.text for cell in row.cells)
    return "\n".join(parts)


def test_docx_has_all_six_numbered_sections(docx_text):
    for number, title in [(1, "Site and library structure"), (2, "Metadata"),
                          (3, "Naming, revisions"), (4, "Permissions"),
                          (5, "Retention and maintenance"), (6, "AI search tool")]:
        assert re.search(rf"^{number}\. .*{re.escape(title)}", docx_text, re.MULTILINE), f"section {number} missing"


def test_docx_embeds_the_diagram():
    document = Document(str(DOCX))
    assert len(document.inline_shapes) == 1


def test_pdf_is_2_to_4_pages():
    import pymupdf
    assert 2 <= pymupdf.open(str(PDF)).page_count <= 4


def test_pdf_has_the_same_six_sections():
    import pymupdf
    text = "\n".join(page.get_text() for page in pymupdf.open(str(PDF)))
    for title in ["Site and library structure", "Metadata", "Naming, revisions", "Permissions",
                  "Retention and maintenance", "AI search tool"]:
        assert title in text


def test_required_metadata_columns_and_status_values_are_present(docx_text):
    for column in ["ProjectNumber", "DocumentType", "Discipline", "Revision", "Status",
                   "EffectiveDate", "DocumentOwner"]:
        assert column in docx_text
    for status in ["Draft", "Issued for Approval", "Approved", "Superseded"]:
        assert status in docx_text


def test_naming_pattern_is_written_exactly(docx_text):
    assert "{ProjectNo}_{DocType}_{Title}_Rev{X}" in docx_text


def test_all_required_groups_and_libraries_are_in_the_matrix():
    groups = [row[0] for row in bp.MATRIX_ROWS]
    for needed in ["Engineering", "Shop", "Quality", "Project Management", "Sales", "External (guests)"]:
        assert needed in groups
    for needed in ["Quality", "AISC Certification", "Engineering Standards", "Safety", "HR site"]:
        assert needed in bp.MATRIX_COLUMNS


def test_every_matrix_row_has_one_cell_per_column():
    for row in bp.MATRIX_ROWS:
        assert len(row) == len(bp.MATRIX_COLUMNS)


def test_every_matrix_cell_starts_with_r_c_a_or_dash():
    for row in bp.MATRIX_ROWS:
        for cell in row[1:]:
            assert cell[0] in bp.VALID_CELL_PARTS, f"unexpected matrix cell: {cell!r}"


def test_external_guests_have_no_access_outside_project_documents():
    guests = next(row for row in bp.MATRIX_ROWS if row[0].startswith("External"))
    assert all(cell == "-" for cell in guests[2:])
    assert "own project folder only" in guests[1]


def test_nobody_but_hr_can_reach_the_hr_site():
    hr_column = bp.MATRIX_COLUMNS.index("HR site")
    for row in bp.MATRIX_ROWS:
        if row[0] != "HR group":
            assert row[hr_column] == "-"


def test_retention_periods_are_labelled_as_proposals_not_legal_facts(docx_text):
    assert "proposals" in docx_text
    assert "not legal advice" in docx_text
    assert "Quality" in docx_text and "Legal" in docx_text


# ---- read_library.py ----------------------------------------------------------------

def test_script_is_marked_untested_in_its_docstring_and_warning():
    assert "UNTESTED: NO TENANT AVAILABLE" in rl.__doc__
    assert "UNTESTED" in rl.WARNING


def test_script_has_no_secrets_in_the_file():
    source = (PART3 / "optional_script" / "read_library.py").read_text(encoding="utf-8")
    assert "os.environ[" in source
    assert not re.search(r"client_credential\s*=\s*[\"']", source)


def test_script_only_sends_get_requests():
    source = (PART3 / "optional_script" / "read_library.py").read_text(encoding="utf-8")
    assert "requests.post" not in source and "requests.patch" not in source
    assert "requests.put" not in source and "requests.delete" not in source


def test_delta_paging_follows_next_links_until_the_delta_link():
    pages = {
        "url1": {"value": [{"id": "a"}, {"id": "b"}], "@odata.nextLink": "url2"},
        "url2": {"value": [{"id": "c"}], "@odata.deltaLink": "delta-token-url"},
    }
    results = list(rl.iter_delta_items(lambda url: pages[url], "url1"))
    assert [v["id"] for k, v in results if k == "item"] == ["a", "b", "c"]
    assert results[-1] == ("delta_link", "delta-token-url")


def test_delta_paging_with_an_empty_library_still_returns_the_delta_link():
    results = list(rl.iter_delta_items(lambda url: {"value": [], "@odata.deltaLink": "d"}, "u"))
    assert results == [("delta_link", "d")]


def test_file_row_keeps_missing_columns_empty_and_flags_deleted_items():
    row = rl.file_row({"id": "1", "name": "x.pdf", "webUrl": "w"}, {"ProjectNumber": "P-2505", "Status": "Approved"})
    assert row["ProjectNumber"] == "P-2505" and row["Status"] == "Approved"
    assert row["Revision"] == ""
    assert row["deleted"] == "no"
    assert rl.file_row({"id": "2", "deleted": {}}, {})["deleted"] == "yes"


def test_find_library_id_matches_by_name_and_lists_names_when_missing():
    def fake(url):
        return {"value": [{"name": "Documents", "id": "d1"}, {"name": "Project Documents", "id": "d2"}]}
    assert rl.find_library_id(fake, "site", "Project Documents") == "d2"
    with pytest.raises(RuntimeError, match="Libraries seen"):
        rl.find_library_id(fake, "site", "Nope")


def test_throttling_retry_waits_for_retry_after_then_succeeds(monkeypatch):
    import requests

    class FakeResponse:
        def __init__(self, status, headers=None, body=None):
            self.status_code, self.headers, self._body = status, headers or {}, body or {}
        def raise_for_status(self):
            if self.status_code >= 400:
                raise requests.HTTPError(str(self.status_code))
        def json(self):
            return self._body

    answers = [FakeResponse(429, {"Retry-After": "7"}), FakeResponse(200, body={"ok": True})]
    monkeypatch.setattr(requests, "get", lambda *a, **k: answers.pop(0))
    waited = []
    get_json = rl.make_get_json("fake-token", sleep=waited.append)
    assert get_json("https://example.invalid") == {"ok": True}
    assert waited == [7]
