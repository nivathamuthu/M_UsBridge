# M_USBridge_Exercise - U.S. Bridge Agentic AI Developer take-home

Four parts, one folder each. Run every command from this folder (`M_USBridge_Exercise`). AI coding assistant use is listed in `AI_USAGE_LOG.md` and `SUMMARY.md`.

| Part | Folder | Status |
|---|---|---|
| 1 Document search and comparison | `part1_documents/` | Done. Runs offline on the two real Ohio DOT PDFs. |
| 2 Bridge design assistant agent | `part2_design_agent/` | Done. Works offline; Claude is used only when a key is set. |
| 3 SharePoint proposal | `part3_sharepoint/` | Done. The optional Graph script is untested (no tenant). |
| 4 Operations dashboard | `part4_dashboard/` | Data preparation, DAX measures, insights, `dashboard.pbix` (6 pages, built and refreshed in Power BI Desktop 2.160) and `dashboard.pdf` (its 6-page export) are done. The DAX measures were checked against `validation.csv` in Power BI (307 values, 0 differences). Not done: the customer type and finish slicers and the hover tooltips were not clicked through (see Part 4 notes). |

## Software and versions

Tested on Windows 11 with Python 3.14.3 and these package versions (from `requirements.txt`): anthropic 2.13.0, python-dotenv 1.2.4, pytest 9.2.0, pandas 3.1.1, pymupdf 2.1, rank-bm25 0.2.2, reportlab 5.1.1, matplotlib 3.11.2, python-docx 1.2.0, msal 1.39.0, requests 2.34.2, pydantic 2.13.4 (pinned, see Known issues), PyYAML 6.0.4, streamlit 1.67.0. Microsoft Word is needed only to re-export the Part 3 PDF; Power BI Desktop is needed only for the Part 4 `.pbix`.

## Install

```
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

If `pip.exe` is blocked on your machine, always use `.venv\Scripts\python.exe -m pip ...` as above. In the commands below, `python` means `.venv\Scripts\python.exe`.

## API keys

Only Part 2 can use one (Claude, for extraction), and it is optional. Copy `.env.example` to `.env` and fill in the values locally; never commit `.env`. Key and setting names: `ANTHROPIC_API_KEY`, `ANTHROPIC_MODEL` (Part 2); `GRAPH_TENANT_ID`, `GRAPH_CLIENT_ID`, `GRAPH_CLIENT_SECRET`, `SHAREPOINT_HOSTNAME`, `SHAREPOINT_SITE_PATH`, `SHAREPOINT_LIBRARY_NAME` (optional Part 3 script). Parts 1 and 4 need no key. Part 1 uses no LLM at all.

## Commands for each part

**Part 1** (details, limits and the order to run them are in the Part 1 section below):

```
python part1_documents/code/parse.py --rebuild
python part1_documents/code/scope_discovery.py
python part1_documents/code/compare.py
python part1_documents/code/generate_answers.py
python part1_documents/code/evaluate.py
python part1_documents/code/ask.py "What are the requirements for welding or weld inspection?"
python -m streamlit run part1_documents/code/app_part1.py
python -m pytest part1_documents -v
```

**Part 2** (add `--offline` to run without an API key; the example outputs were made offline):

```
python part2_design_agent/code/cli.py --offline "Pedestrian Pratt pony truss, 100 ft span, 12 ft wide, 90 psf live load"
python part2_design_agent/code/cli.py --request "Design a pedestrian Pratt pony truss ..."
python part2_design_agent/code/generate_examples.py
python -m pytest part2_design_agent -v
```

`generate_examples.py` rewrites `part2_design_agent/outputs/calc_summary_example.md` and `run_logs.jsonl` (4 runs: normal, missing information, vehicle bridge, out of range). `cli.py` asks for approval before a result is marked final and records the approver in the log.

**Part 3**:

```
python part3_sharepoint/make_diagram.py
python part3_sharepoint/build_proposal.py
powershell -File part3_sharepoint/export_pdf.ps1
python -m pytest part3_sharepoint -v
python part3_sharepoint/optional_script/read_library.py     (optional; needs the GRAPH_* and SHAREPOINT_* variables and a test tenant)
```

**Part 4**:

```
python part4_dashboard/prep_data.py
python part4_dashboard/make_fallback_pdf.py
python part4_dashboard/build_pbip.py                                   (writes part4_dashboard/pbip/; delete that folder first if Power BI has saved into it)
powershell -File part4_dashboard/check_powerbi_measures.ps1            (needs Power BI Desktop open on pbip/dashboard.pbip with the data refreshed)
python -m pytest part4_dashboard -v
```

Part 4 Power BI files: `dashboard.pbix` and `dashboard.pdf` (Power BI export, 6 pages); `measures.dax` (14 KPI measures) and `measures_dashboard_extras.dax` (display measures and 3 calculated columns for the visuals); `build_pbip.py` (generates the Power BI Project in `pbip/` from `data.csv` and the two DAX files); `check_powerbi_measures.ps1` and its output `powerbi_validation_results.csv` (live check of the Power BI model against `validation.csv` and `data.csv`: 307 values, 0 differences on the last run on this PC). The `.pbix` was produced by opening the generated project in Power BI Desktop, refreshing, and using File > Save as and File > Export > Export to PDF; the PDF was copied from the folder where Power BI wrote it.

`prep_data.py` computes every KPI in pandas and writes `validation.csv`, which is what the Power BI measures in `measures.dax` must be compared with. `data.csv` was checked character by character (ignoring whitespace and page footers) against the data table in the exercise PDF, and the numbers quoted in `insights.md` were recomputed independently with plain Python.

**All tests together:** `python -m pytest part1_documents part2_design_agent part3_sharepoint part4_dashboard -q` (309 tests passed on the last run: Part 1: 68, Part 2: 195, Part 3: 20, Part 4: 26). The package script has 9 more: `python -m pytest tests_package -q` (318 tests total).

**Package to send:** `python make_package.py` builds `LastName_USBridge_Exercise.zip` (change the name with `--name`). It leaves out `.venv`, `.git`, `__pycache__`, `.pytest_cache`, `.env` and other `.env.*` files (but not `.env.example`), `part1_documents/cache`, `*.log` and `~$*`; scans every file to include for secrets and stops without writing a zip if it finds one (compressed `.docx`/`.pbix` content is not really searched); checks the zip; refuses a zip of 100 MB or more; and prints the size and the file tree (`--full-tree` lists every file). See `FINAL_AUDIT_REPORT.md` for the latest build verification.

## Not done yet (please read)

- Part 4 is built (`dashboard.pbix`, `dashboard.pdf`), but not everything was tested: the customer type and finish slicers and the hover tooltips were never clicked; the bridge type and scope slicers were tested on an earlier build of the same file. Numbers were checked on my PC (Indian regional settings, Power BI Desktop 2.160) only. `dashboard_fallback.pdf` is made with matplotlib and is NOT a Power BI export. You should open `dashboard.pbix` once and click through the slicers yourself.
- `part4_dashboard/POWERBI_BUILD_STEPS.md` now starts with how the file was actually built; the manual steps below it were not followed.
- `DEMO.txt` still holds a placeholder instead of the screen-recording link.
- `SUMMARY.pdf` (one page) is built from `SUMMARY.md` with `python make_summary_pdf.py`. The hours in `SUMMARY.md` are still blank (`____ h`): fill them in, then run the script again and rebuild the package.


## Known issues

- **pydantic pin (Windows Application Control).** On my Windows machine, the newest `pydantic-core` build (2.50.5, installed with `pydantic` 2.14.4) was blocked at import time with the error "An Application Control policy has blocked this file". The `anthropic` SDK needs pydantic, so it failed to import. I pinned `pydantic==2.13.4` in `requirements.txt` (which uses `pydantic-core` 2.46.4), and that version loads fine. If you install on a machine without this restriction, the pin is harmless.
- **Negation still stops the run (deliberately conservative).** In Part 2, the vehicle check looks for vehicle words and does not understand negation. A request such as "pedestrian bridge, no vehicles" is still stopped and flagged for an engineer. A false alarm is safer than a missed vehicle load.
- **The vehicle keyword list is my own and not exhaustive.** The list in `part2_design_agent/code/guards.py` (`VEHICLE_WORDS`) is not taken from any standard. A vehicle described with a word that is not in the list is only caught by the LLM classification, and not at all in `--offline` mode.
- **Part 2 still works without the SDK.** In `part2_design_agent`, `anthropic` is imported lazily, only inside the function that calls the Claude API. If the import fails on any machine, the calculations, guards, report, approval, logging, `--offline` mode and all tests still run.

## Part 3: SharePoint proposal (`part3_sharepoint/`)

- `SharePoint_Proposal.docx` and `SharePoint_Proposal.pdf`: the proposal (4 pages including a diagram). Rebuild with `python part3_sharepoint/make_diagram.py`, then `python part3_sharepoint/build_proposal.py`, then `powershell -File part3_sharepoint/export_pdf.ps1` (needs Microsoft Word).
- `optional_script/read_library.py`: a read-only Microsoft Graph example. Environment variable names are in `.env.example`.
- Tests: `pytest part3_sharepoint -v`.

## Known issues (Part 3)

- **`read_library.py` is untested against a real tenant: no tenant available.** Only its paging, retry and row-building helpers are tested, with fake responses. The Graph URLs and column names follow public Microsoft documentation and must be checked on a test tenant.
- **The proposal says nothing about U.S. Bridge's real systems.** Document types, project number format, retention periods and role holders are marked [confirm]. The retention periods are proposals for Quality and Legal, not legal facts.
- **PDF export depends on Word.** On my PC, starting Word invisibly through automation hung, so `export_pdf.ps1` opens Word normally and attaches to it. If it times out, open the .docx and use File > Export > PDF.

## Part 1: documents (`part1_documents/`) - Ohio DOT specification, 2019 vs 2023

Part 1 runs on the two REAL exercise PDFs in `part1_documents/data/` (text-layer PDFs, no OCR):

- `2019_CMS_07192019_for_web_letter_size.pdf` - 845 pages, online version 07/19/2019.
- `2023_CMS_Final_to_Printer__1_.pdf` - 928 pages, January 1, 2023. (A duplicate copy of this file was deleted; this is the one used.)

It is fully **offline and deterministic**: no API key, no LLM, no network. Answers are sentences copied word for word from the PDF.

### Commands (run from the project folder, in this order)

```
.venv\Scripts\python.exe -m pip install -r requirements.txt            (once; pymupdf, rank-bm25, pyyaml, streamlit)
.venv\Scripts\python.exe part1_documents/code/parse.py --rebuild       1. parse both PDFs, build chunks (cache/*.json), startup page check
.venv\Scripts\python.exe part1_documents/code/scope_discovery.py       2. outputs/scope_discovery.md (which Items are in scope)
.venv\Scripts\python.exe part1_documents/code/compare.py               3. outputs/changes.csv (179 verified changes: 33 preserved STEEL_SCOPE + 146 verified other-Item changes), changes_other_items.csv (all 226 uncurated other-Item rows kept for audit) (+ *_detail.csv, wording_only_review.csv, alignment_log.csv, compare_summary.md)
.venv\Scripts\python.exe part1_documents/code/generate_answers.py      4. outputs/answers.md (add --scope all to search the whole book instead of STEEL_SCOPE)
.venv\Scripts\python.exe part1_documents/code/evaluate.py              5. outputs/evaluation.md and eval/steel_rows_to_verify.md
.venv\Scripts\python.exe part1_documents/code/ask.py "your question"   ask one question (add --debug to see scores)
.venv\Scripts\python.exe -m streamlit run part1_documents/code/app_part1.py     the Streamlit page (Ask and Compare tabs)
.venv\Scripts\python.exe -m pytest part1_documents -v                  tests (saved in part1_documents/test_results.txt)
```

If `pip install -r requirements.txt` fails on a Windows machine with Application Control, install the packages one at a time with `.venv\Scripts\python.exe -m pip install pymupdf rank-bm25 pyyaml streamlit` (pip.exe itself may be blocked; `python -m pip` works).

### Page numbers (important)

Citations use the **PDF page index of the provided file**, which equals the table-of-contents page (the check below proves it). The 2019 file says that its online page numbers do not match the official printed specification, and it has no printed footer, so a 2019 page cited here is a page of THIS PDF and may differ from the printed 2019 specification. The 2023 file has a printed footer; the PDF page index is used for it too, for consistency.

**Start-up check:** `parse.py` stops with a clear error (`ParseError: Page check failed ...`) unless item 513 starts on PDF page 342 (2019) / 381 (2023) and item 514 on 358 / 399 (also 711 on 753 / 824 and 101 on 8 / 7), read from the raw PDF text. The tests repeat this.

### How the documents are split

- Every page is read with PyMuPDF (`get_text("dict")`). In 2023 the running header and the page-number footer are removed by position and pattern; the 2023 item-level index pages ("513.01 Description ...") are removed. Characters the PDFs encode badly (curly quotes, ligatures, the 2019 Symbol-font characters, and in 2023 look-alike glyphs for degrees, times, plus-minus and mu) are mapped to the right character; each mapping was confirmed against the 2019 text. Hyphenated line breaks are re-joined with a word list taken from the document itself.
- A **section** starts at a bold line beginning with a section number (for example `513.01 Description`). Item headings (`ITEM 513 STRUCTURAL STEEL MEMBERS`, also when the title wraps over two lines) give the Item title. Result: **1516 sections (2019) and 1502 sections (2023)**.
- A **chunk** is one section. A section of more than 400 words is split at its bold sub-headings (e.g. "A. Radiographic Inspection"), giving **1776 chunks (2019) and 1767 (2023)**; 121 and 129 sections were split. Every chunk keeps its edition, Item, section, title, order, and a page map (which character is on which PDF page), so a quote can be given its page.
- **Known limit:** about 180 chunks per edition are still over 400 words, because they have no sub-headings (tables and definition lists). They are kept whole rather than cut at an arbitrary place.
- The editions were restructured (sections were renumbered, merged and split), so section numbers are not matched blindly (see comparison).

### How citations are verified

Retrieval is BM25 (`rank-bm25`) over the chunks of the 2023 edition, with a small documented stop-word list, a tiny stemmer and four synonym groups (submit/provide/furnish/notify..., weld/welding/welder, document/record/report/certification/drawing..., inspect/inspection/inspector). Questions 1 and 2 are answered from **STEEL_SCOPE only** (Items 513 and 514 and the structural-steel parts of Item 711; `generate_answers.py --scope steel`, the default; `--scope all` searches the whole book). BM25 scores are still computed over the whole edition and the scope only filters the chunks that are returned, so the thresholds below mean the same in both scopes. In STEEL_SCOPE a section whose title shares a question word (for example "Shop Drawings" for "submittals or documents") gets its opening sentence quoted (the "heading-lead" rule). `ask.py` then:

1. ranks the sentences of the best chunks with the same BM25 idea;
2. checks every selected sentence: it must be **word for word inside the chunk** it came from, its page is found with the chunk's page map, and the same words must be found on that PDF page by an **independent re-read of the page** (letters and digits only, so spacing and hyphenation do not matter; a sentence that runs over a page break is allowed). A sentence that fails is dropped, never shown;
3. refuses with exactly `Not found in the provided documents.` if (a) the best chunk's BM25 score is below 8.0, (b) the question contains a word that the edition never uses (guard added after the first gold-set scoring, see below), (c) the quotes cover less than 75% of the question's distinctive words, or (d) nothing passes the quote check. **The Pratt truss question (Question 4) is refused by the unknown-word guard, not by luck of the score:** its best score is 7.84 against 8.0 (a margin of only 0.16), and with the unknown-word and score guards both switched off, the coverage guard lets it through (measured in `outputs/evaluation.md`, "Which guard refuses the Pratt truss question"). Rely on the unknown-word guard for absent topics named by one rare word.

Question 3 (what changed) is **not** answered by retrieval, because retrieval sees one edition at a time. It is answered from the verified rows of `changes.csv` (179 curated rows: 33 preserved `STEEL_SCOPE` rows plus 146 PDF-verified meaningful changes from `changes_other_items.csv`) about coating, galvanizing or surface preparation, after each row's old and new text passed the same two checks (49 of 49 matching rows verified across 9 Items, led by Item 514: 17, Item 509: 12, Item 709: 7, Item 516: 5).

### Scope decision

`outputs/scope_discovery.md` (generated, nothing typed by hand) searches both editions for weld, welding, inspection, nondestructive, submittal, shop drawings, galvaniz, coating, painting, surface preparation and blast. The rule: Items 513 and 514 are always in scope; Item 711 only for its structural-steel parts (titles with steel, weld or bolt); any other Item is in scope if, in at least one edition, it touches at least 4 of the 11 terms and has at least 20 matches. That gives 18 Items: 501, 509, 512, 513, 514, 515, 516, 602, 611, 706, 707, 708, 709, 710, 711, 725, 730, 732 (**280 sections of 2019 and 288 of 2023 compared**). The thresholds 4 and 20 are my judgement. All 18 Items are aligned and compared; `changes.csv` preserves all 33 `STEEL_SCOPE` rows (`C001`–`C033`) and merges the 146 PDF-verified meaningful changes (`C034`–`C179`) from the 226 non-steel candidates, while `changes_other_items.csv` retains all 226 uncurated rows (`O001`–`O226`) as a supplementary audit file.

### Comparison (`compare.py`)

Sections are aligned in phases: same title (similarity 0.85; generic titles such as "Description" also need 0.50 text similarity), then same text under a different title (0.60), then same Item and title with rewritten text (0.25), then split, merged and moved sections by shared sentences. Inside each aligned pair, sentences are matched and each remaining difference becomes one row. A pair that only differs by wording (same numbers, units and modal verbs, at most 2 words differing, none with a digit) goes to `wording_only_review.csv` instead of `changes.csv`, so it is never silently dropped.

All 18 Items are aligned and compared (so that text moved between Items is still recognised). Result (`outputs/compare_summary.md`): 273 aligned groups. Inside a section, a removed and an added sentence are paired into ONE `changed` row in three cases: their words are at least 50% similar (the original rule); or they sit at the same position of a differing stretch and start with the same 5 words, however little else they share; or the section pair has exactly one removed and one added sentence left. That gave 404 raw rows; **145 fragments were then merged** into the row of their block (consecutive removed, or consecutive added, sentences of one section with no matched sentence between them), yielding 33 `STEEL_SCOPE` rows and 226 non-steel candidate rows (`changes_other_items.csv`). Every one of the 226 non-steel rows was audited against the 2019 and 2023 PDFs (`eval/other_items_verification.csv` / `.md`), excluding 80 rows (28 dot-leader table/merge artifacts, 24 formatting/punctuation/metric-only rows, 20 wording-only updates, 4 incorrect pairings incl. `O003` and `O034`, and 4 broken/misleading fragments) and merging the **146 verified meaningful changes** into `changes.csv`:

| File | Rows | By Item |
|---|---|---|
| `changes.csv` (33 preserved `STEEL_SCOPE` `C001–C033` + 146 verified meaningful `C034–C179`) | **179** (14 added, 7 removed, 158 changed) | 501: 6, 509: 29, 512: 10, 513: 8, 514: 24, 515: 15, 516: 7, 602: 3, 611: 39, 706: 1, 707: 7, 709: 10, 710: 1, 711: 1, 725: 6, 730: 1, 732: 11 |
| `changes_other_items.csv` (supplementary audit file; ids `O001–O226`) | **226** (14 added, 7 removed, 205 changed; 146 kept + 80 excluded) | 501: 8, 509: 48, 512: 15, 515: 15, 516: 9, 602: 4, 611: 67, 706: 4, 707: 11, 709: 12, 710: 7, 725: 8, 730: 1, 732: 17 |

The two heuristic pairing rules were directly audited against the PDFs: in `changes_other_items.csv`, `O003` (`509.05`, `sim=0.013` pairing removed metric `TABLE 509.05-1M` with `'Weight applies to steel only.'`) and `O034` (`710.12`, `sim=0.140` pairing Ponderosa Pine / cross-grain with AASHTO M 168 timber grade) were both confirmed incorrect and excluded from `changes.csv`, along with 25 `611.02` dot-leader line-shift misattributions, formatting-only diffs, and pure terminology updates. In `STEEL_SCOPE`, all 33 entries (`C001`–`C033`) are preserved (including `513.15` and `514.04` valid heuristic pairs, plus 4 borderline layout/unit/designation entries `C005`, `C023`, `C025`, `C033`), with human bridge-engineer sign-off tracked in `eval/steel_rows_to_verify.md`.

Both CSV files have the exact columns `change_id, change_type, topic, old_section, old_page, new_section, new_page, summary`; `change_type` is `added`, `removed` or `changed`. A merged row says "Removed block of N sentences" or "Added block of N sentences" and gives the PDF pages; it keeps the first sentence as its checkable evidence, and the full block is in the `old_text` / `new_text` columns of the detail file. 30 wording-only pairs of all compared Items are preserved in `wording_only_review.csv`. Every row's old and new evidence is checked against the cited section and PDF page (179 of 179 and 226 of 226 pass). `changes_detail.csv` and `changes_other_items_detail.csv` hold that evidence text. `eval/steel_rows_to_verify.md` lists all 33 `STEEL_SCOPE` rows for human sign-off, and `eval/other_items_verification.md` documents the full 226-row non-steel audit.

**A premise that is false:** the claim that "2023 adds section 513.02 Fabricator Approval Procedure" is wrong. 513.02 is already in the 2019 edition on PDF page 342 (it is on page 382 in 2023) and its text is identical in both. It is not in `changes.csv` as added, and a test checks this.

### Source PDFs (identity)

| File in `part1_documents/data/` | Pages | Bytes | SHA-256 |
|---|---|---|---|
| `2019_CMS_07192019_for_web_letter_size.pdf` (2019 edition, online version 07/19/2019) | 845 | 9,597,326 | `e207a18fead281b2d30f947c28515fcc8b23e8fb0d067b11223a9585a9a4b2da` |
| `2023_CMS_Final_to_Printer__1_.pdf` (2023 edition, January 1, 2023) | 928 | 5,803,342 | `2383602aba217aac391195277ebbe4e7b8be38805fac3530848a09078d81550b` |

The hashes were recalculated and match. Both files are byte-identical to the files of the same content in Nivetha's Downloads folder (the 2023 file also to `2023_CMS_Final_to_Printer.pdf` there). **Whether they are the HR-provided originals is NOT confirmed**: no HR copy or HR hash exists in the workspace, so only HR (or Nivetha, from the original email) can confirm it. The files were never modified, renamed or regenerated by the assistant.

### How accuracy was tested

- `eval/gold_set.yaml`: 27 questions about the 2023 edition: 17 answerable (each with a gold section, gold page and a gold phrase copied from the PDF page) and 10 unanswerable (4 clear-absent and 6 near-misses that share ordinary words such as welding, fabricator or painting with the specification). G26 (post-weld heat treatment) and G27 (intumescent paint) were added in the final-fix round, after the guards existed; G26 is answered wrongly by the tool (a real miss, left in on purpose), G27 is refused by the unknown-word guard. I wrote the answerable items by reading the PDF pages; every gold phrase is re-checked by code against its page and section, and every unanswerable topic is proven absent by counting its words on every page of both PDFs.
- `evaluate.py` measures recall@k, whether the answer quotes the gold section, page and phrase, citation correctness (100% **by construction**, since failing quotes are removed first), the quote drop rate, and abstention precision and recall, and writes `outputs/evaluation.md`. Read that file for the numbers.
- `changes.csv` rows: all 179 (and the 226 of `changes_other_items.csv`) are checked for existence of the text and page (by construction). Six known changes (found by reading both PDFs, text checked first) are looked up as a spot check (6 of 6 pass; for a merged block the spot check searches the block's full text, not only its first 24 words). Every one of the 226 rows in `changes_other_items.csv` was verified directly against the 2019 and 2023 PDFs (`eval/other_items_verification.csv` / `.md`): 146 verified meaningful changes were merged into `changes.csv`, and 80 non-meaningful entries (formatting, dot-leader table shifts, wording-only updates, incorrect pairings like `O003` and `O034`, and broken fragments) were excluded. For the 33 preserved `STEEL_SCOPE` rows (`C001`–`C033`), AI source-PDF verification found 29 clear substantive engineering/QC changes plus 4 borderline unit/layout/designation entries (`C005`, `C023`, `C025`, `C033`), while formal human bridge-engineer sign-off in `eval/steel_rows_to_verify.md` remains pending. Recall of changes is not reported until a gold list of changes is confirmed by hand.
- Gold items G01-G10 were checked against the 2023 PDF (`eval/gold_spot_check.md`): 10 of 10 phrases, sections and pages confirmed in the text layer and on rendered page images (viewed by the AI, not yet by Nivetha).
- **Limits (also in `evaluation.md`):** the gold set is small (one question = 4%); it was written from the same documents by the same author who built the tool, so it is **not a blind test**.
- **Judgement thresholds (not tuned on the gold set):** abstain score 8.0 and coverage 0.75 (from the 3 required questions and absent topics); all `compare.py` thresholds (0.80, 0.85, 0.50, 0.60, 0.25, 5, 0.60, 0.50, 0.90, 2, 0.90, 4, 2, 40, 4, 24); the scope rule 4 and 20.
- **Tuned on the gold set:** one change was made after seeing the first scoring: the unknown-word guard (a question with a word the edition never uses, such as "solar" or "interpass", is refused). Before it, abstention recall was 3 of 8 unanswerable questions (answered wrongly: solar panels, cable-stayed bridge, interpass temperature, fireproofing, colour samples) and the tool answered 16 of 17 answerable questions. After it, abstention recall was 6 of 8 (25-question set); with the two near-misses added it is 7 of 10 (G20, G24 and G26 are answered wrongly). So the abstention numbers are **optimistic and not a held-out test**. A stop-word change tried at the same time was reverted because it fixed one question and broke another, which also shows that the 0.75 coverage guard is brittle on short questions.
- **Also tuned after looking at results (final-fix round):** when Question 2 was run on STEEL_SCOPE it missed the fabricator sections 513.05 and 513.06. I then widened the synonym groups (submit/notify, document/drawing), enlarged the steel-scope chunk pool (25 chunks, ratio 0.35, 18 quotes) and added the heading-lead rule. Nothing about 513.05, 513.06, 513.21 or 513.25 is hard-coded, but the tuning was done after seeing those results, so Question 1 and 2 are **not** a held-out test. Question 1 in STEEL_SCOPE is also somewhat noisier than before (it adds a few lines from 513.20, 513.24 and 711.08).
- Gold-set recall figures were produced after the synonym change; the answerable-question numbers are in `outputs/evaluation.md` (G07 is refused by the coverage guard, as before).

### Known limits of Part 1

- The extractive answers are quotes, not summaries. With `--scope all`, Question 2 also quotes unrelated "Submittals" sections (for example 205 and 206, soil stabilisation) because the question is general; in the default STEEL_SCOPE answer only Items 513, 514 and the steel parts of 711 are searched.
- The unknown-word guard looks at single words only: "cable-stayed" is not refused because "cable" and "stayed" each occur in the document; "colour samples" (both words occur) is not refused. A near-miss question whose words all occur in the document can get quotes that do not answer it. G26 ("post-weld heat treatment of welded girders") is a real example: the tool answers it with weld-related quotes although the specification has no such requirement.
- Of the 33 preserved `STEEL_SCOPE` rows (`C001`–`C033`), 4 entries (`C005` metric table removal, `C023` metric `(40 to 90 µm)` drop, `C025` table-header text on row 8, `C033` `AASHTO/AWS` -> `AWS D1.5`) are borderline layout/unit/designation items retained per submission rules; meanwhile all 226 rows of `changes_other_items.csv` were source-PDF audited (`eval/other_items_verification.md`), keeping 146 verified meaningful changes and excluding 80 formatting, dot-leader, wording-only, incorrect pairing (`O003`, `O034`), and fragment entries. Note that an un-paired removed/added sentence pair in 513.15 (`C010`/`C021` on heat-curving) or a merged block may hold adjacent sentences; check the full text in `eval/steel_rows_to_verify.md` or `changes_detail.csv`.
- The "A. Radiographic Inspection of Welds." style headings are skipped in quotes (they are headings, not requirements).
- Tests: 68 Part 1 tests, all passed, 0 failed, 0 skipped (`part1_documents/test_results.txt`). The only synthetic data is in `part1_documents/code/tests/fixtures/` and is labelled there as fixtures.
- Streamlit page (`code/app_part1.py`, logic in `code/part1_view.py`). Tested with Streamlit's AppTest (both tabs, the three question buttons, the unanswerable example, and filters/panels across all 179 rows of `changes.csv`) and earlier in the IDE browser (Ask and Compare tabs).
  - Compare tab filters: earlier browser test checked 376 filter combinations; the updated `AppTest` verifies filtering (`added`, `removed`, `changed`, `topic`) and side-by-side panels directly on the current 179-row `changes.csv`.
  - **Bug found and fixed:** for sentence-level changes one section is blank in `changes.csv`, and the page previously said that the section does not exist. The page now shows the aligned section with the same number (verified for all blank-side `changed` rows in `changes.csv`).
  - Not done: the results table is a canvas grid, so its column layout was checked by screenshot only on a narrow window; the CSV download button is covered by a unit test but was not clicked in the browser; I did not test other browsers or screen sizes.
#   M _ U s B r i d g e  
 