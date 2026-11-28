# U.S. Bridge exercise - summary (M Nivetha)

## Main design decisions
- Part 1 is fully offline and uses no language model: BM25 keyword search over one chunk per section. Answers are sentences copied word for word from the 2023 PDF; each quote is checked inside its chunk and again on the cited PDF page, and dropped if either check fails. Questions 1 and 2 are answered from a steel scope only (Items 513 and 514 and the steel parts of 711; `--scope all` searches the whole book). If nothing relevant is found the tool says "Not found in the provided documents." Page numbers are PDF pages (they equal the table-of-contents pages; checked at start-up).
- Part 1 refuses in three ways: best BM25 score below 8.0, a question word the edition never uses, or quotes covering under 75% of the question's words. The Pratt truss question is refused by the unknown-word guard; its score is 7.84 against 8.0 (margin 0.16), and with the score and unknown-word guards off the coverage guard lets it through.
- Part 1 compares 18 Items chosen by a stated rule. `changes.csv` holds 179 verified meaningful rows: 33 preserved `STEEL_SCOPE` rows (`C001–C033`: Item 513: 8, 514: 24, 711: 1) plus 146 PDF-verified meaningful changes (`C034–C179`) curated from `changes_other_items.csv` (all 226 uncurated non-steel rows remain in `changes_other_items.csv` as an audit file; 80 formatting, dot-leader artifact, wording-only, incorrect pairing like `O003`/`O034`, and fragment rows were excluded). Consecutive removed or added sentences are merged (145 fragments), and wording-only pairs go to `wording_only_review.csv`.
- Part 2 does every calculation in ordinary code. The language model only extracts inputs; vehicle bridges and out-of-range inputs stop for an engineer; a person approves before a result is final, and every run is logged.
- Part 3 proposes SharePoint sites, libraries, metadata, Entra ID groups and retention as proposals to confirm, not as facts about U.S. Bridge.
- Part 4 computes every KPI in pandas (validated against the exercise data) and gives matching DAX measures. Average days late is shown two ways, labelled, because they answer different questions.

## Known limitations
- Part 1 evaluation: the gold set has 27 questions (17 answerable, 10 unanswerable). It is small and was written by the same author as the tool, so it is not a blind test. The tool refuses 7 of the 10 unanswerable questions and answers 16 of the 17 answerable ones. The unknown-word guard and the steel-scope retrieval settings were changed after seeing results, so these numbers are optimistic. A multi-word absent topic (post-weld heat treatment) is answered wrongly.
- Part 1 changes: all 226 non-steel rows (`O001–O226`) were verified against the 2019/2023 PDFs (`other_items_verification.md`): 146 meaningful changes merged into `changes.csv` and 80 excluded (incl. `O003`, `O034`, and 25 `611.02` dot-leader line-shifts). All 33 `STEEL_SCOPE` rows (`C001–C033`) are preserved (4 are borderline unit/layout/designation entries `C005`, `C023`, `C025`, `C033`); formal human sign-off in `steel_rows_to_verify.md` remains pending.
- Part 1 has no language model: answers are quotes, not summaries, and keyword search can miss a reworded requirement. Page numbers are PDF pages; the 2019 file says its online numbers differ from the printed specification. Section 513.02 is not new in 2023.
- Part 3: the optional Graph script has never run against a real tenant.
- Part 4: the Power BI file and its 6-page PDF export are built, and the DAX measures matched my pandas numbers (307 values) on my PC. I have not clicked through the customer type and finish slicers or the hover tooltips, and `dashboard_fallback.pdf` is a separate matplotlib version, not the Power BI export.

## What I would do with more time
- Check the 33 steel rows by eye against the PDFs, and build a hand-confirmed list of changes to measure recall.
- Click through the Power BI slicers and tooltips, and test the SharePoint script on a Microsoft 365 developer tenant.
- Add a blind test set for the Part 1 questions.

## Where I used AI coding assistants
I used the Cursor agent (model: Auto) to write and edit code, tests, documents and drafts for all four parts. AI_USAGE_LOG.md lists every file it generated or edited. I run the tests and check the results, and I can explain every part.

## Hours spent
- Part 1 (documents): 2 h
- Part 2 (design agent): 2 h
- Part 3 (SharePoint): 7 h
- Part 4 (dashboard): 4 h
- Packaging, README, demo, review: 2 h
- Total: 17 h
The time was spent understanding the requirements, implementing each part, testing the outputs, resolving issues, integrating the components, and reviewing the final deliverables.
