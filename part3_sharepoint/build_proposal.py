"""build_proposal.py - builds SharePoint_Proposal.docx (the PDF is exported from it by export_pdf.ps1).

The text lives in this file so it can be reviewed and tested. python-docx writes the Word file.
Rules followed: no facts about U.S. Bridge are stated (only the exercise brief and general
Microsoft behaviour); retention periods and names are marked as proposals to confirm.

Run: python part3_sharepoint/build_proposal.py
"""

from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

HERE = Path(__file__).resolve().parent
DOCX_PATH = HERE / "SharePoint_Proposal.docx"
DIAGRAM_PATH = HERE / "structure_diagram.png"

NAVY = RGBColor(0x1F, 0x3A, 0x5F)
BODY_PT = 10
TABLE_PT = 9

# ---- the permission matrix is data, so a test can check every cell ---------------
# R = read, C = contribute (read + add/edit), A = approve (contribute + approve items), - = no access
# "*" = limited, see the note under the matrix.
MATRIX_COLUMNS = ["Group", "Project Documents", "Quality", "AISC Certification",
                  "Engineering Standards", "Safety", "HR site"]
MATRIX_ROWS = [
    ["Engineering",        "C, A (engineering documents)*", "R",   "R",   "C, A*", "R", "-"],
    ["Shop",               "R",                             "R",   "R",   "R",     "R", "-"],
    ["Quality",            "C, A (inspection records)*",    "C, A*", "C, A*", "R",  "R", "-"],
    ["Project Management", "C, A (submittals)*",            "R",   "R",   "R",     "R", "-"],
    ["Sales",              "R (selected subfolders)*",      "-",   "R",   "-",     "-", "-"],
    ["External (guests)",  "R on their own project folder only; C on one upload subfolder*", "-", "-", "-", "-", "-"],
    ["HR group",           "-",                             "-",   "-",   "-",     "-", "C, A"],
]
VALID_CELL_PARTS = {"R", "C", "A", "-"}   # the first letters a test accepts in a matrix cell


# ---- small helpers around python-docx -------------------------------------------

def shade(cell, hex_fill):
    """Fill a table cell with a background colour."""
    props = cell._tc.get_or_add_tcPr()
    shading = OxmlElement("w:shd")
    shading.set(qn("w:val"), "clear")
    shading.set(qn("w:color"), "auto")
    shading.set(qn("w:fill"), hex_fill)
    props.append(shading)


def set_cell_margins(table, top=25, bottom=25, left=60, right=60):
    """Tighter padding so tables stay compact (values in twentieths of a point)."""
    props = table._tbl.tblPr
    margins = OxmlElement("w:tblCellMar")
    for side, value in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")
        margins.append(node)
    props.append(margins)


def keep_row_together(row):
    props = row._tr.get_or_add_trPr()
    node = OxmlElement("w:cantSplit")
    props.append(node)


def repeat_header(row):
    props = row._tr.get_or_add_trPr()
    node = OxmlElement("w:tblHeader")
    props.append(node)


def write_runs(paragraph, text, size, bold=False, italic=False, colour=None):
    """Write text into a paragraph. Segments wrapped in ** ** are bold."""
    parts = text.split("**")
    for index, part in enumerate(parts):
        if not part:
            continue
        run = paragraph.add_run(part)
        run.font.size = Pt(size)
        run.bold = bold or (index % 2 == 1)
        run.italic = italic
        if colour is not None:
            run.font.color.rgb = colour


def tighten(paragraph, before=0, after=2):
    paragraph.paragraph_format.space_before = Pt(before)
    paragraph.paragraph_format.space_after = Pt(after)
    paragraph.paragraph_format.line_spacing = 1.0


def heading(doc, text):
    paragraph = doc.add_paragraph()
    write_runs(paragraph, text, 12, bold=True, colour=NAVY)
    tighten(paragraph, before=7, after=2)
    paragraph.paragraph_format.keep_with_next = True
    return paragraph


def subheading(doc, text):
    paragraph = doc.add_paragraph()
    write_runs(paragraph, text, 9.5, bold=True, colour=NAVY)
    tighten(paragraph, before=3, after=1)
    paragraph.paragraph_format.keep_with_next = True


def para(doc, text, italic=False, size=BODY_PT, after=2):
    paragraph = doc.add_paragraph()
    write_runs(paragraph, text, size, italic=italic)
    tighten(paragraph, after=after)
    return paragraph


def bullets(doc, items, style="List Bullet"):
    for item in items:
        paragraph = doc.add_paragraph(style=style)
        write_runs(paragraph, item, BODY_PT)
        tighten(paragraph, after=1)
        paragraph.paragraph_format.left_indent = Inches(0.2)


def table(doc, header, rows, widths, first_col_bold=True, font_pt=TABLE_PT, keep_together=True):
    """A compact grid table with a shaded header row and fixed column widths (inches)."""
    grid = doc.add_table(rows=1, cols=len(header))
    grid.style = "Table Grid"
    grid.alignment = WD_TABLE_ALIGNMENT.CENTER
    grid.autofit = False
    set_cell_margins(grid)
    for i, text in enumerate(header):
        cell = grid.rows[0].cells[i]
        cell.text = ""
        write_runs(cell.paragraphs[0], text, font_pt, bold=True, colour=RGBColor(0xFF, 0xFF, 0xFF))
        tighten(cell.paragraphs[0], after=0)
        shade(cell, "1F3A5F")
    repeat_header(grid.rows[0])
    for row_values in rows:
        row = grid.add_row()
        keep_row_together(row)
        for i, text in enumerate(row_values):
            cell = row.cells[i]
            cell.text = ""
            write_runs(cell.paragraphs[0], text, font_pt, bold=(first_col_bold and i == 0))
            tighten(cell.paragraphs[0], after=0)
            if i == 0:
                shade(cell, "E8EEF5")
    for row in grid.rows:
        for i, width in enumerate(widths):
            row.cells[i].width = Inches(width)
    for row in (grid.rows[:-1] if keep_together else []):
        for cell in row.cells:
            for cell_paragraph in cell.paragraphs:
                cell_paragraph.paragraph_format.keep_with_next = True
    spacer = doc.add_paragraph()
    tighten(spacer, after=0)
    spacer.paragraph_format.space_before = Pt(0)
    for run in spacer.runs:
        run.font.size = Pt(2)
    return grid


def add_page_number_footer(doc):
    footer = doc.sections[0].footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = footer.add_run("SharePoint proposal (exercise) - M Nivetha - page ")
    run.font.size = Pt(8)
    page_run = footer.add_run()
    page_run.font.size = Pt(8)
    for kind, text in (("begin", None), (None, "PAGE"), ("end", None)):
        if kind:
            node = OxmlElement("w:fldChar")
            node.set(qn("w:fldCharType"), kind)
        else:
            node = OxmlElement("w:instrText")
            node.set(qn("xml:space"), "preserve")
            node.text = text
        page_run._r.append(node)


# ---- the document -----------------------------------------------------------------

def build():
    doc = Document()
    section = doc.sections[0]
    section.left_margin = section.right_margin = Inches(0.7)
    section.top_margin = Inches(0.6)
    section.bottom_margin = Inches(0.6)

    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
    normal.font.size = Pt(BODY_PT)
    add_page_number_footer(doc)

    # Title block
    title = doc.add_paragraph()
    write_runs(title, "SharePoint Online proposal: controlled document management for a bridge fabricator",
               15, bold=True, colour=NAVY)
    tighten(title, after=1)
    para(doc, "Prepared by M Nivetha for the U.S. Bridge take-home exercise. Date: 25-11-2026. "
              "A proposal for discussion, not a record of anything built.", size=8.5, after=2)
    para(doc, "**Basis and assumptions.** This is based only on the exercise brief and general Microsoft "
              "SharePoint, Entra ID, Power Automate and Purview behaviour. It says nothing about U.S. Bridge's "
              "current systems, volumes, licences or people. Items marked **[confirm]** are proposals for "
              "U.S. Bridge to decide (document types, project number format, retention periods, role holders, "
              "licences). Microsoft limits and feature names change, so check Microsoft's current documentation "
              "before building.", size=8.5, after=3)

    # ---------------- 1 Structure ----------------
    heading(doc, "1. Site and library structure")
    doc.add_picture(str(DIAGRAM_PATH), width=Inches(6.0))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    tighten(doc.paragraphs[-1], after=2)
    bullets(doc, [
        "**Hub site (\"Document Hub\"):** shared navigation and one search scope across the sites. "
        "Joining a hub does not change a site's permissions.",
        "**Project Documents site:** one library, \"Project Documents\". Folders by project number (for example "
        "P-2505), subfolders by document type (for example Contract, Drawings, Calculations, Submittals, "
        "Inspection records [confirm list]). Folders are for navigation and for scoping external access; "
        "the metadata in section 2 is what people filter and search on.",
        "**Company Documents site:** separate libraries for Quality, AISC Certification, Engineering Standards "
        "and Safety, each with its own owner, content types and retention label.",
        "**HR site:** a separate site restricted to the HR group, not in the hub navigation, and left out of "
        "the AI index unless HR and Legal agree.",
    ])
    subheading(doc, "Why one library with project folders, not a library per project")
    table(doc, ["Concern", "One library, folders by project number (proposed)", "A library per project"], [
        ["5,000-item view threshold",
         "The threshold limits how many items one view or query may scan, not how many items a library can "
         "hold. Index ProjectNumber, DocumentType and Status while the library is still small, and make every "
         "view filter on an indexed column first. Project folders also keep each folder small.",
         "Each library stays small, so the threshold is rarely reached. The same indexing is still "
         "needed for large projects."],
        ["Search and reporting",
         "One set of columns, content types and views. Cross-project views are simple.",
         "Columns and views are repeated per project. Cross-project views need search or a roll-up."],
        ["Admin effort",
         "Set up once. One change updates every project.",
         "Set up for every new project, and libraries drift apart over time."],
        ["Permissions",
         "Staff groups are set once at library level. Only projects with outside parties need unique "
         "permissions on their project folder. Many unique permissions are harder to audit, so keep them "
         "few and review them quarterly. If a customer needs hard separation, give that one project its own "
         "site as an exception.",
         "Clean isolation for one customer, but many more places to review."],
    ], widths=[1.05, 3.5, 2.55], keep_together=False)

    # ---------------- 2 Metadata ----------------
    heading(doc, "2. Metadata")
    table(doc, ["Column", "Type", "Values / rule", "Indexed"], [
        ["ProjectNumber", "Text, required", "Must match the project list, e.g. P-2505 as in the exercise data [confirm format]", "Yes"],
        ["DocumentType", "Managed metadata", "Controlled list, e.g. Drawing, Calculation, Submittal, Inspection Record, Procedure, Certificate [confirm]", "Yes"],
        ["Discipline", "Managed metadata", "Controlled list, e.g. Structural, Welding, Coating, Quality [confirm]", "No"],
        ["Revision", "Single line of text, required", "One scheme company-wide, e.g. A, B, C or 0, 1, 2 [confirm]", "No"],
        ["Status", "Choice, required", "Draft, Issued for Approval, Approved, Superseded", "Yes"],
        ["EffectiveDate", "Date", "The date this revision may be used", "Yes"],
        ["DocumentOwner", "Person", "One named person, not a group", "No"],
    ], widths=[1.1, 1.45, 3.9, 0.65])
    bullets(doc, [
        "**Managed metadata for controlled lists** (DocumentType, Discipline): the Term Store holds one list "
        "that every library reuses, so \"Drawing\" and \"Drawings\" cannot both exist, and a renamed term "
        "updates every file. **Status** is a Choice column on purpose: the approval flow depends on exactly "
        "four fixed values.",
        "**Content types per document class** (Drawing, Calculation, Submittal, Inspection or Test Record, "
        "Procedure or Standard, Certificate [confirm]). Each has its own template and required columns "
        "(for example a Certificate content type could add an expiry date). They are defined once in the "
        "content type gallery and used by every library, so definitions do not drift.",
    ])

    # ---------------- 3 Naming and revisions ----------------
    heading(doc, "3. Naming, revisions and the default view")
    para(doc, "**File name:** {ProjectNo}_{DocType}_{Title}_Rev{X}. Illustrative example: "
              "P-2505_DWG_Main-Truss-Layout_RevB.pdf. DocType is the short code from the term list, the title "
              "uses hyphens, and X equals the Revision column. SharePoint has no built-in rule that rejects a "
              "non-matching file name, so the flow below checks that the name starts with the project number and "
              "type code and ends with the revision, and emails the uploader if not.")
    bullets(doc, [
        "**Versioning:** major and minor versions on. Saves are minor versions (0.1, 0.2); publishing makes a "
        "major version (1.0). **Content approval** on, with draft item security limited to the author and "
        "people who can approve, so unapproved drafts are not seen by others. Version history is kept; the "
        "number of minor versions to keep is a storage decision [confirm].",
        "**Revision is not the SharePoint version.** Revision (Rev B) is the issued engineering revision, and "
        "each issued revision is its own file. SharePoint versions are every save of one file.",
        "**Status path:** Draft, then Issued for Approval when approval is requested, then Approved when the "
        "approver publishes it. Superseded is set only by the flow.",
        "**Default view \"Current Approved\":** Status = Approved AND EffectiveDate is on or before [Today]. "
        "Other views: \"All revisions\", \"Archive (Superseded)\", \"My drafts\", and \"Missing metadata\".",
    ])
    subheading(doc, "Power Automate flow: supersede the previous revision")
    bullets(doc, [
        "**Trigger:** a file's properties are modified and Status becomes Approved.",
        "**Find:** other files with the same ProjectNumber, DocumentType and base title and Status = Approved "
        "(filter on the indexed columns first), excluding the triggering file.",
        "**Act:** set each one's Status to Superseded and email its DocumentOwner. The file is **not moved or "
        "deleted**: it leaves the default view and appears in the Archive view, still retrievable, with its "
        "links, version history and audit trail intact.",
        "**Safeguards:** the flow does not guess which revision letter is higher; if the wrong revision is "
        "approved, Document Control corrects it by hand. Failures email Document Control. The flow has "
        "co-owners (not one person) and is tested on a copy of the library first.",
    ])

    # ---------------- 4 Permissions ----------------
    heading(doc, "4. Permissions")
    bullets(doc, [
        "**Least privilege through Entra ID security groups, never individuals.** Engineering, Shop, Quality, "
        "Project Management, Sales, External (guests), plus an HR group for the HR site. Group owners manage "
        "membership; people move groups when their role changes.",
        "**Approve is a small named subgroup** of Engineering, Quality or Project Management (a custom "
        "permission level that adds Approve Items to Contribute), not the whole group.",
        "**External customers and contractors** are invited as guests and belong to one Entra group per "
        "project they work on, granted access only to that project's folder. External sharing is allowed on "
        "the Project Documents site only; Company Documents and HR allow no external sharing and no "
        "\"anyone\" links. Guests are reviewed quarterly and removed at project close-out.",
    ])
    table(doc, MATRIX_COLUMNS, MATRIX_ROWS,
          widths=[1.1, 1.75, 0.75, 0.9, 0.95, 0.65, 0.6], font_pt=8.5)
    para(doc, "R = read. C = contribute (read, add, edit). A = approve (contribute plus approve items). - = no "
              "access. * = limited: A is held only by a small approver subgroup; Sales sees only subfolders "
              "such as contract and proposal documents; the external upload subfolder is for submittals the "
              "customer or contractor must send. This matrix is a proposal to confirm with the department "
              "heads [confirm].", size=8)

    # ---------------- 5 Retention and maintenance ----------------
    heading(doc, "5. Retention and maintenance")
    para(doc, "**Retention labels** (Microsoft Purview) are applied per record type. The periods below are "
              "**proposals as a starting point for Quality and Legal to confirm. They are not legal "
              "advice or legal requirements.** Customer contracts and any applicable rules may require longer.")
    table(doc, ["Record type", "Proposed label", "Proposed period (to confirm)", "Confirm with"], [
        ["Approved project documents (drawings, calculations, submittals)", "Project Record",
         "Keep 10 years after project close-out, then review before disposal", "Quality, Legal"],
        ["Inspection, NCR, welding and material records", "Quality Record",
         "Keep 10 years after project close-out, or longer if the contract says so", "Quality, Legal"],
        ["Superseded revisions", "Same label as the project record", "Same as the approved record; never shorter", "Quality"],
        ["AISC certification documents", "Certification Record",
         "Keep while current, plus a period after replacement (proposal: 7 years)", "Quality, Legal"],
        ["Safety records", "Safety Record", "Period set by Safety and Legal", "Safety, Legal"],
        ["Working drafts", "No label", "Reviewed at project close-out", "Quality"],
        ["HR records", "Set by HR", "Set by HR and Legal on the HR site", "HR, Legal"],
    ], widths=[2.3, 1.35, 2.35, 1.1])
    bullets(doc, [
        "**Disposal** is by review, not silent deletion. Retention starts at project close-out (event-based "
        "retention, or the close-out step applies the label).",
        "**Named owners (roles; names to be assigned by U.S. Bridge):** Document Control Lead (hub, libraries, "
        "views, flow); Quality Manager (Quality library, retention labels, the Quality and AISC approver "
        "subgroup); Engineering Standards owner; Safety lead; HR lead (HR site); Project Manager for each "
        "project (close-out); IT / Microsoft 365 administrator (tenant, Entra ID, Purview, app registrations).",
        "**Project close-out checklist:** (1) no files left in Draft or Issued for Approval; (2) no blank "
        "metadata (\"Missing metadata\" view is empty); (3) Archive view holds every superseded revision; "
        "(4) guest access removed; (5) retention label applied and close-out date recorded; (6) project folder "
        "set to read-only for everyone except Document Control; (7) Project Manager and Quality sign off.",
        "**Quarterly access reviews:** Entra access reviews for each group and all guests, plus a review of "
        "folders with unique permissions. Document Control records the outcome and any removals.",
        "**Requests for new columns, content types or libraries:** a short request form, then Document Control "
        "checks it against the existing columns, the owner approves, it is tried on a test site, then rolled "
        "out and added to a change log. No one adds columns on their own.",
    ])

    # ---------------- 6 AI search ----------------
    heading(doc, "6. How the Part 1 AI search tool would use this library")
    bullets(doc, [
        "**Access:** the tool is an app registration that reads through Microsoft Graph with the "
        "**Sites.Selected** permission. An admin grants it read access to only the Project Documents and Company "
        "Documents sites. It has no access to the HR site. It never writes.",
        "**Initial crawl:** list the library's files with the drive delta endpoint, download each file, and "
        "index its text together with its metadata (ProjectNumber, DocumentType, Discipline, Revision, Status, "
        "EffectiveDate, DocumentOwner, file ID, version tag and link).",
        "**Staying current:** keep the delta link from the crawl. Subscribe to change notifications on the "
        "library; a notification only says that something changed, so the tool then calls delta to learn "
        "what. Handle edits, moves, renames and deletes (deleted files lose their chunks). A Status change "
        "updates metadata only, with no re-reading of the file. Subscriptions expire, so renew them, and run "
        "a scheduled delta as a safety net.",
        "**Default filter:** Status = Approved AND current, matching the default view. A user can choose to "
        "include superseded revisions; those results are then labelled SUPERSEDED.",
        "**Permission trimming at query time, with the user's identity:** the user signs in with Entra ID "
        "and the tool calls Graph on their behalf for the files behind the top results. A file the user "
        "cannot open is dropped before any text, title or citation is returned, and the tool fails closed "
        "if the check errors. Faster option: store each file's group IDs at crawl time as a pre-filter, but "
        "keep the live check as the final step, because stored lists go stale. Reading item permissions may "
        "need a higher per-site role than read, so confirm in a pilot.",
        "**Audit logging:** for every query, log who asked, when, the filters used, the files retrieved, which "
        "were dropped by permission trimming, the files cited, and whether the tool abstained. Logs are "
        "append-only and kept in a location only IT and Document Control can read. How long they are kept, "
        "and whether question text is stored, are decisions for Legal and HR [confirm].",
    ])

    doc.save(DOCX_PATH)
    print(f"Wrote {DOCX_PATH}")


if __name__ == "__main__":
    build()
