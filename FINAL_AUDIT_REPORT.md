# Final Audit Report — `M_USBridge_Exercise`

**Date:** 26-11-2026  
**Workspace:** `d:\GitHub\US_Bridge\M_USBridge_Exercise`  
**Preserved Pre-Fix Backup:** Git branch `backup-before-master-fix` (commit `d48947e`) and `d:\GitHub\US_Bridge\backup_pre_master_fix\` (`LastName_USBridge_Exercise_pre_master_fix.zip` and `dashboard_1030.pbix`).

---

## 1. Original Assignment PDF Limitation (Decision 1)

- **Status:** The original U.S. Bridge Candidate Exercise PDF was **not present** inside `d:\GitHub\US_Bridge\M_USBridge_Exercise\` (or parent `d:\GitHub\US_Bridge\`) during this audit.
- **Impact & Mitigation:** Every deliverable requirement was audited against the two real Ohio DOT specification PDFs (`part1_documents/data/2019_CMS_07192019_for_web_letter_size.pdf` and `2023_CMS_Final_to_Printer__1_.pdf`), existing project specifications (`README.md`, `SUMMARY.md`, `part2_design_agent`, `part3_sharepoint`, `part4_dashboard`), and all five test suites. Once you obtain/inspect the Candidate Exercise PDF, cross-check any submission-specific naming or formatting wording (especially `LastName_USBridge_Exercise.zip`, hours in `SUMMARY.md`, signature in `ORIGINALITY.txt`, and `DEMO.txt`).

---

## 2. Part 1 Document Comparison & Curation (Decision 2)

### 2.1 `changes.csv` & `changes_other_items.csv` Audit Summary

| Artifact | Scope & Role | Row Count | Source-PDF & Citation Status |
|---|---|---|---|
| `part1_documents/outputs/changes.csv` | Curated meaningful changes (`C001`–`C179`) | **179** (`14 added`, `7 removed`, `158 changed`) | `179/179` evidence/page verified (`verify_change_row`); `6/6` spot checks pass |
| — Preserved `STEEL_SCOPE` subset (`C001`–`C033`) | Items `513` (8), `514` (24), `711` steel sections (1) | **33** (all `changed`) | Preserved per Decision 2 Rule 1; AI PDF audit found 29 clear substantive changes + 4 borderline entries (`C005`, `C023`, `C025`, `C033`); human sign-off pending in `eval/steel_rows_to_verify.md` |
| — Merged non-steel subset (`C034`–`C179`) | Verified meaningful changes from `changes_other_items.csv` across 14 Items | **146** (`14 added`, `7 removed`, `125 changed`) | `146/146` verified directly against 2019 & 2023 PDFs (`eval/other_items_verification.csv` / `.md`) |
| `part1_documents/outputs/changes_other_items.csv` | Retained supplementary audit file (`O001`–`O226`) | **226** (`14 added`, `7 removed`, `205 changed`) | `226/226` text/page verified; `146 KEEP` + `80 EXCLUDE` audited row-by-row |
| `part1_documents/outputs/wording_only_review.csv` | Preserved near-miss editorial/cross-ref table | **30** | Preserved intact |

### 2.2 Detailed Breakdown of the 226 Audited Entries (`O001`–`O226`)

Every row of `changes_other_items.csv` was inspected directly against the raw 2019 and 2023 PDF pages (recorded in `part1_documents/eval/other_items_verification.csv` and `part1_documents/eval/other_items_verification.md`):

- **Merged into `changes.csv` (`VERIFIED_MEANINGFUL`: 146 rows):**
  - Item `501`: 6 | Item `509`: 29 | Item `512`: 10 | Item `515`: 15 | Item `516`: 7 | Item `602`: 3 | Item `611`: 39 | Item `706`: 1 | Item `707`: 7 | Item `709`: 10 | Item `710`: 1 | Item `725`: 6 | Item `730`: 1 | Item `732`: 11.
  - Note on `O008` (`509.07`): its 5 genuinely removed sentences (spiral exemption + connector rules moved/revised in `709.19`) were kept in `changes.csv`, while its broken 6-word trailing fragment (`"Splice Nos. 14 and 18 (Nos."` caused by a duplicate 2019 `"Nos."` split) was trimmed cleanly from the merged `changes.csv` row (`changes_other_items.csv` keeps the raw row intact).
- **Excluded from `changes.csv` (`80 rows` across 5 root-cause categories):**
  1. **`EXCLUDED_TABLE_ARTIFACT` (28 rows):** 25 `611.02` dot-leader table line-wraps where right-hand spec codes shifted onto the next pipe description (`O084`, `O112`, `O134`, `O135`, `O149`, `O168`, `O169`, `O174`, `O187`–`O196`, `O199`–`O202`, `O210`, `O215`, `O221` — e.g., `O169`/`O199`/`O200` mislabeling `SS 938`/`707.85` Steel Reinforced Thermoplastic Pipe as `Ductile iron pipe (sanitary)`), plus `O209` (`516.04` Unicode ellipsis dot-leader shift), `O220` (`512.02` dot-leader shift), and `O070` (`509.08` `"matt"`->`"mat"` typo merged with `TABLE 509.08-1`).
  2. **`EXCLUDED_FORMATTING_ONLY` (24 rows):** Missing periods in 2019 creating false split/add pairs (`512.03` `O096`/`O117`, `710.16` `O039`/`O171`, `732.01` `O065`/`O109`), `707.62` colon merge (`O091`), `706.13` missing period (`O138`), `706.05` prefix (`O137`), `709.00` split (`O140`), leading zeros `0.064 -> .064` (`O181`–`O183`), `509.04` metric-equivalent drops (`O066`, `O102`–`O105`), typo cleanup `"twelve and (12)" -> "12"` (`O172`), 2023 PDF typo `"70113"` (`O216`), line-break `"Table 710.03-"` (`O222`), and cross-reference punctuation (`O212`, `O225`, `O226`).
  3. **`EXCLUDED_WORDING_ONLY` (20 rows):** Pure terminology updates (`"reinforcing steel"` -> `"concrete reinforcement"`, `"approval"` -> `"acceptance"`, `"Epoxy Coated Reinforcing Steel."` -> `"Epoxy Coated Steel Reinforcement."`, `"American Wood Preservers Association"` -> `"American Wood Protection Association"`, parenthetical example drawing updates `O223`/`O224`, and editorial phrase tightening).
  4. **`EXCLUDED_INCORRECT_PAIRING` (4 rows):**
     - `O003` (`509.05`, `sim=0.013`): `pair_the_only_removed_and_added()` paired removed metric `TABLE 509.05-1M` with the added footnote `"Weight applies to steel only."` — confirmed wrong pairing and excluded.
     - `O034` (`710.12`, `sim=0.140`): `pair_the_only_removed_and_added()` paired unchanged Ponderosa Pine diameter text + removed cross-grain rule with an added AASHTO M 168 timber grade sentence — confirmed wrong pairing and excluded along with companion split artifacts `O060` and `O204`.
  5. **`EXCLUDED_QUESTIONABLE_FRAGMENT` (4 rows):** `O082` (mid-parenthesis `"45M and 55M)..."` truncated at `"Nos."`), `O094` (`"Splice Nos. 14 and 18 (Nos."`), `O123` (`516.08` clause relocated into `O038`), and `O178` (`602.03` isolated generic sentence already inside `O001`/`O002`).

### 2.3 Part 1 Questions, Verification & UI (`answers.md`, `evaluation.md`, `app_part1.py`)

- `compare.py` updated to preserve `C001`–`C033`, merge the 146 PDF-verified entries from `eval/other_items_verification.csv` as `C034`–`C179`, retain all 226 `changes_other_items.csv` rows and 30 `wording_only_review.csv` rows, and regenerate `compare_summary.md`.
- `generate_answers.py` updated and re-run: `Q1` and `Q2` remain verbatim 2023 `STEEL_SCOPE` quoted answers; `Q3` now draws from all 179 verified rows of `changes.csv` (**49 matching rows across 9 Items, 49/49 PDF-verified**); `Q4` refuses `"Pratt truss"` cleanly (`Not found in the provided documents.`).
- `evaluate.py` updated and re-run: `outputs/evaluation.md` reports `179/179` citation verification, `226/226` `changes_other_items.csv` audit breakdown, `33` `STEEL_SCOPE` audit summary, `6/6` spot checks pass, gold-set recall@3 = `100%`, citation correctness = `100%` (by construction), abstention recall = `70%`, and `eval/steel_rows_to_verify.md` lists all 33 `STEEL_SCOPE` rows cleanly with human sign-off left pending.
- `app_part1.py` updated to describe the curated 179-row `changes.csv` on the Compare tab; verified via Streamlit `AppTest` in `test_p1_compare.py`.

---

## 3. Parts 2, 3, and 4 Verification (Decisions 3 & 4)

### 3.1 Part 2 — Bridge Design Assistant (`part2_design_agent/`)
- Working implementations preserved (`extract.py`, `calc.py`, `guards.py`, `report.py`, `approval.py`, `logger.py`, `agent.py`, `cli.py`, `generate_examples.py`).
- All calculations (`w`, `M`, `h`, `P`, lightest chord selection) execute deterministically in Python (`calc.py`).
- Vehicle loads (`guards.check_scope`), out-of-range inputs (`guards.check_ranges`), missing parameters (`agent.missing_check`), and human approval gating (`approval.py`) + JSONL audit trails (`outputs/run_logs.jsonl`) and example calculation report (`outputs/calc_summary_example.md`) verified intact; **195/195 tests pass**.

### 3.2 Part 3 — SharePoint Governance Proposal (`part3_sharepoint/`)
- Working files preserved: `SharePoint_Proposal.docx`, `SharePoint_Proposal.pdf` (4 pages), `structure_diagram.png`, `make_diagram.py`, `build_proposal.py`, `export_pdf.ps1`, and `optional_script/read_library.py`.
- Covers SharePoint site/library architecture, metadata schema, Entra ID permission groups, retention schedules, and AI search readiness, explicitly marked as proposals (`[confirm]`) rather than unverified tenant facts.
- Mocked Graph client paging/retry/row tests verified; **20/20 tests pass**. Live Microsoft 365 tenant execution remains user-only (Decision 5).

### 3.3 Part 4 — Operations Dashboard (`part4_dashboard/`)
- Preserved all working files including `data.csv` (16 projects), `prep_data.py`, `validation.csv`, `measures.dax`, `measures_dashboard_extras.dax`, `build_pbip.py`, `insights.md`, `POWERBI_BUILD_STEPS.md`, `check_powerbi_measures.ps1`, `powerbi_validation_results.csv` (307/307 values matched against Power BI model), `dashboard_fallback.pdf` (6 pages), `dashboard.pdf` (6 pages), and the updated **`dashboard.pbix` (`139,326` bytes, modified `26-11-2026 10:30:44`)**.
- **Timestamp note for user review:** `dashboard.pbix` was modified at `10:30:44` on `26-11-2026`, after `dashboard.pdf` (`07:59:19`) and `powerbi_validation_results.csv` (`00:54:45`). If any visual or DAX edits were made at `10:30:44`, re-export `dashboard.pdf` and re-run `check_powerbi_measures.ps1` in Power BI Desktop before sending.
- **26/26 tests pass**.

---

## 4. Root Deliverables, Security Checks, and Test Results (Decisions 4, 5 & 6)

- **Root files verified:** `README.md`, `SUMMARY.md`, `SUMMARY.pdf` (regenerated, verified **1 page** at `9.5 pt`), `ORIGINALITY.txt` (`M Nivetha`, `Date: 24-11-2026`, signature blank), `DEMO.txt` (`Paste unlisted video link here` placeholder), `.env.example` (variable names only, zero values), `.gitignore`, `AI_USAGE_LOG.md`, `make_package.py`, `FINAL_AUDIT_REPORT.md`.
- **No fabricated user-only data (Decision 5):** Surname (`LastName` placeholder in package name), hours spent (`____ h` in `SUMMARY.md`), signature, demo recording URL, human engineer approval (`eval/steel_rows_to_verify.md`), and live M365 tenant test remain uninvented placeholders requiring user action.
- **Full test verification after all edits (`-p no:cacheprovider`, 0 failures, 0 skips):**
  - `part1_documents`: **68 passed** (`part1_documents/test_results.txt`)
  - `part2_design_agent`: **195 passed** (`part2_design_agent/outputs/test_results.txt`)
  - `part3_sharepoint`: **20 passed** (`part3_sharepoint/test_results.txt`)
  - `part4_dashboard`: **26 passed** (`part4_dashboard/test_results.txt`)
  - `tests_package`: **9 passed**
  - **Grand Total:** **318 passed, 0 failed, 0 skipped**.
- **Packaging & security (`make_package.py`):** Excludes `.venv`, `.git`, `__pycache__`, `.pytest_cache`, `part1_documents/cache`, `.env`, `*.log`, `~$*`, `*.pyc`, and prior ZIPs; runs raw-byte secret scan + `.env.example` empty-value check + ZIP integrity check (`testzip()`) + `< 100 MB` size guard; includes the updated `10:30:44` `dashboard.pbix`.

---

## 5. Actions Requiring Your Involvement Before Submission

1. **Candidate Exercise PDF check (if available):** Place/review the original U.S. Bridge Candidate Exercise PDF against this report to confirm no assignment-specific instructions were missed.
2. **Fill in `SUMMARY.md` hours & rebuild `SUMMARY.pdf`:** Replace the `____ h` lines in `SUMMARY.md`, then run `.venv\Scripts\python.exe make_summary_pdf.py`.
3. **Human review / sign-off on Part 1 `STEEL_SCOPE` (`eval/steel_rows_to_verify.md`):** Review the 33 preserved steel rows (especially borderline `C005`, `C023`, `C025`, `C033`) and fill in the verification table if required.
4. **Power BI final check (`part4_dashboard/dashboard.pbix`):** Open `dashboard.pbix` in Power BI Desktop, verify the customer type and finish slicers and hover tooltips, and re-export `dashboard.pdf` if you changed any visuals during your `10:30:44` edit (and re-run `check_powerbi_measures.ps1` if DAX/data changed).
5. **Record and add demo URL:** Record your walkthrough video and replace the placeholder in `DEMO.txt`.
6. **Sign `ORIGINALITY.txt` (if physical/named sign-off is needed) and name the final ZIP with your surname:** Run `.venv\Scripts\python.exe make_package.py --name <YourLastName>_USBridge_Exercise` after completing items 2–5.
7. **Optional M365 validation:** Run `part3_sharepoint/optional_script/read_library.py` only if you want to validate against a real SharePoint/Microsoft 365 tenant.
