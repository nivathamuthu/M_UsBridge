# U.S. Bridge: Agentic AI Developer Take-Home

A four-part take-home exercise. Each part lives in its own folder and can be run on its own.

## What this project does (in plain words)

| Part | Folder | What it does | Needs API key? |
|---|---|---|---|
| 1. Document search and comparison | `part1_documents/` | Answers questions from two Ohio DOT specification PDFs (2019 and 2023) with word-for-word quotes and page numbers, and lists what changed between the two editions. | No |
| 2. Bridge design assistant | `part2_design_agent/` | Takes a request such as "pedestrian Pratt pony truss, 100 ft span", runs engineering checks, writes a calculation summary, and asks a human to approve it. | Optional |
| 3. SharePoint proposal | `part3_sharepoint/` | A proposal document (Word and PDF) for organising documents in SharePoint, plus an optional read-only Microsoft Graph script. | Only for the optional script |
| 4. Operations dashboard | `part4_dashboard/` | Prepares data, defines KPI measures in DAX, and delivers a Power BI dashboard (`.pbix`) and a PDF export. | No |

## Folder layout

```
M_USBridge_Exercise/
├── part1_documents/       parse, search, compare, Streamlit app, tests
├── part2_design_agent/    CLI agent, guards, calculations, logs, tests
├── part3_sharepoint/      proposal docx/pdf, diagram, optional Graph script
├── part4_dashboard/       data prep, DAX measures, dashboard.pbix/pdf
├── requirements.txt       pinned Python packages
├── .env.example           names of the settings you may need (no secrets)
├── make_package.py        builds the zip to send
├── SUMMARY.md / .pdf      one-page summary
└── AI_USAGE_LOG.md        where AI coding assistants were used
```

## Setup (Windows)

```
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Use `.venv\Scripts\python.exe -m pip ...` if `pip.exe` is blocked. Below, `python` means `.venv\Scripts\python.exe`.

**API keys (optional):** copy `.env.example` to `.env` and fill in your values. Never commit `.env`. Only Part 2 (Claude) and the optional Part 3 Graph script use keys.

## Quick start: run each part

### Part 1: documents
```
python part1_documents/code/parse.py --rebuild
python part1_documents/code/scope_discovery.py
python part1_documents/code/compare.py
python part1_documents/code/generate_answers.py
python part1_documents/code/evaluate.py
python part1_documents/code/ask.py "What are the requirements for welding or weld inspection?"
python -m streamlit run part1_documents/code/app_part1.py
```
Run them in this order. Results go to `part1_documents/outputs/`.

### Part 2: design agent
```
python part2_design_agent/code/cli.py --offline "Pedestrian Pratt pony truss, 100 ft span, 12 ft wide, 90 psf live load"
python part2_design_agent/code/generate_examples.py
```
`--offline` works without a key. Without it, Claude is used for extraction when a key is set.

### Part 3: SharePoint proposal
```
python part3_sharepoint/make_diagram.py
python part3_sharepoint/build_proposal.py
powershell -File part3_sharepoint/export_pdf.ps1
```
The PDF export needs Microsoft Word.

### Part 4: dashboard
```
python part4_dashboard/prep_data.py
python part4_dashboard/make_fallback_pdf.py
```
Open `dashboard.pbix` in Power BI Desktop to see the real dashboard.

### Run all tests
```
python -m pytest part1_documents part2_design_agent part3_sharepoint part4_dashboard -q
```

## How each part works

**Part 1 (no LLM, fully offline)**
1. Both PDFs are parsed into sections and chunks, with each chunk remembering its PDF page.
2. A question is matched to chunks with BM25 search.
3. Answers are sentences copied word for word. Each is re-checked against the PDF page. A sentence that fails the check is dropped.
4. If the evidence is weak, or the question uses a word the document never uses, the tool says exactly: `Not found in the provided documents.`
5. "What changed" comes from `changes.csv` (179 verified rows), built by aligning sections of the two editions and comparing sentences.

**Part 2**
- Guards stop the run and flag an engineer if the request mentions vehicles, has missing information, or is out of range.
- Calculations and the report work offline.
- A person must approve the result before it is marked final, and the approver is written to the log.

**Part 4**
- `prep_data.py` computes every KPI in pandas and writes `validation.csv`.
- The DAX measures in `measures.dax` were checked against it in Power BI: 307 values, 0 differences.

## Key limits to know

- **Part 1 page numbers** are PDF page indexes of the provided files, not necessarily the printed page numbers.
- **Part 1 gold test set** was written by the same author as the tool, so it is not a blind test.
- **Part 2 vehicle check** is a keyword list and does not understand negation ("no vehicles" is still flagged). A false alarm is safer than a missed vehicle load.
- **Part 3 Graph script** is untested against a real tenant.
- **Part 4**: customer type and finish slicers and hover tooltips were not clicked through. Numbers were checked on one PC only. `dashboard_fallback.pdf` is a matplotlib image, not a Power BI export.
- **pydantic is pinned** to 2.13.4 because a newer build was blocked by a Windows Application Control policy on the author's machine.

## Packaging

```
python make_package.py
```
Builds `LastName_USBridge_Exercise.zip` (rename with `--name`). It excludes `.venv`, `.git`, `.env` files, caches and logs, scans for secrets, and refuses a zip of 100 MB or more.

## Still to do before sending

- Replace the placeholder in `DEMO.txt` with the screen-recording link.
- Fill in the hours in `SUMMARY.md`, then run `python make_summary_pdf.py` and rebuild the package.