# U.S. Bridge exercise - summary (M Nivetha)

## Main design decisions
- Part 1 is fully offline: BM25 search over one chunk per section (long sections split at sub-headings). Answers are sentences copied word for word from the 2023 PDF. Each quote is checked inside its chunk and again on the cited PDF page, and dropped if either check fails. If nothing relevant is found the tool says "Not found in the provided documents." Page numbers are PDF pages (they equal the table-of-contents pages; checked at start-up).
- Part 1 compares 18 Items chosen by a stated rule, but `changes.csv` holds only the structural-steel scope (Items 513 and 514 and the steel parts of 711): 33 rows (513: 9, 514: 23, 711: 1). The other 228 rows are in `changes_other_items.csv`. Consecutive removed or added sentences of one block are merged into one row (147 fragments merged); wording-only pairs go to a review file instead of being dropped.
- Part 2 does every calculation in ordinary code. The language model only extracts inputs; vehicle bridges and out-of-range inputs stop for an engineer; a person approves before a result is final, and every run is logged.
- Part 3 proposes SharePoint sites, libraries, metadata, Entra ID groups and retention as proposals to confirm, not as facts about U.S. Bridge.
- Part 4 computes every KPI in pandas (validated against the exercise data) and gives matching DAX measures. Average days late is shown two ways, labelled, because they answer different questions.

## Known limitations
- Part 1: the gold set is small (27 questions) and was written by the same author as the tool, so it is not a blind test. One abstention rule and the steel-scope retrieval settings were changed after seeing results, so those numbers are optimistic. The 33 rows of changes.csv have not yet been checked by anyone for being real changes (`eval/steel_rows_to_verify.md` is the sheet to check them by eye); an earlier AI check of 25 rows of the old 408-row file no longer applies. Some rows are noisy (flattened tables, unit-conversion changes).
- Part 1 page numbers are PDF pages; the 2019 file says its online numbers differ from the official printed specification. Section 513.02 is not new in 2023 (it is already in the 2019 edition).
- Part 3: the optional Graph script has never run against a real tenant.
- Part 4: the Power BI file and its 6-page PDF export are built, and the DAX measures matched my pandas numbers (307 values) on my PC. I have not clicked through the customer type and finish slicers or the hover tooltips, and `dashboard_fallback.pdf` is a separate matplotlib version, not the Power BI export.

## What I would do with more time
- Check the 33 steel rows of changes.csv by eye against the PDFs and build a hand-confirmed list of changes to measure recall.
- Build the Power BI report, compare its numbers with validation.csv, and export every page.
- Test the SharePoint script on a Microsoft 365 developer tenant, and add a blind test set for Part 1 questions.

## Where I used AI coding assistants
I used the Cursor agent (model: Auto) to write and edit code, tests, documents and drafts for all four parts. AI_USAGE_LOG.md lists every file it generated or edited. I run the tests and check the results, and I can explain every part.

## Hours spent (fill in before sending)
- Part 1: ____ h
- Part 2: ____ h
- Part 3: ____ h
- Part 4: ____ h
- Total: ____ h
