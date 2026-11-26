"""build_pbip.py - write the Part 4 Power BI Project (PBIP) from the existing Part 4 files.

What it reads (nothing here is changed):
  data.csv                          the 16-project table, 17 columns
  measures.dax                      the 14 existing DAX measures
  measures_dashboard_extras.dax     extra calculated columns and helper measures

What it writes (into part4_dashboard/pbip/, safe to delete and rebuild):
  dashboard.pbip                    open this in Power BI Desktop
  dashboard.SemanticModel/          table `Projects`, calculated columns, measures (TMDL)
  dashboard.Report/                 6 pages, slicers and visuals (PBIR JSON)

The final deliverable is dashboard.pbix. It is made by opening dashboard.pbip in
Power BI Desktop, checking the numbers there, and using File > Save as.

Run:  python build_pbip.py
"""

import hashlib
import json
import re
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA_CSV = HERE / "data.csv"
OUT = HERE / "pbip"
NAME = "dashboard"
TABLE = "Projects"

SCHEMA_BASE = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition"
SCHEMA_VISUAL = f"{SCHEMA_BASE}/visualContainer/2.4.0/schema.json"
SCHEMA_PAGE = f"{SCHEMA_BASE}/page/2.0.0/schema.json"
SCHEMA_PAGES = f"{SCHEMA_BASE}/pagesMetadata/1.0.0/schema.json"
SCHEMA_REPORT = f"{SCHEMA_BASE}/report/3.0.0/schema.json"
SCHEMA_VERSION = f"{SCHEMA_BASE}/versionMetadata/1.0.0/schema.json"

# ---------------------------------------------------------------------------------------
# Model definition
# ---------------------------------------------------------------------------------------

# (column, dataType in the model, M type, format string or None)
SOURCE_COLUMNS = [
    ("project", "string", "type text", None),
    ("bridge_type", "string", "type text", None),
    ("scope", "string", "type text", None),
    ("span_ft", "int64", "Int64.Type", "0"),
    ("width_ft", "int64", "Int64.Type", "0"),
    ("deck", "string", "type text", None),
    ("finish", "string", "type text", None),
    ("customer_type", "string", "type text", None),
    ("state", "string", "type text", None),
    ("contract_usd", "int64", "Int64.Type", "$#,0"),
    ("est_weight_lb", "int64", "Int64.Type", "#,0"),
    ("actual_weight_lb", "int64", "Int64.Type", "#,0"),
    ("est_hours", "int64", "Int64.Type", "#,0"),
    ("actual_hours", "int64", "Int64.Type", "#,0"),
    ("promised_ship", "dateTime", "type date", "yyyy-MM-dd"),
    ("actual_ship", "dateTime", "type date", "yyyy-MM-dd"),
    ("ncrs", "int64", "Int64.Type", "0"),
]

PCT = "0.0%"
SIGNED_PCT = "+0.0%;-0.0%;0.0%"
DAYS = "0.00#"
MEASURE_FORMATS = {
    "On-Time %": PCT,
    "Hours Variance %": SIGNED_PCT,
    "Weight Variance %": SIGNED_PCT,
    "Fabrication Hours per Ton": "0.00",
    "NCR Count": "0",
    "NCRs per Project": "0.00",
    "Avg Days Late (late shipments only)": DAYS,
    "Avg Days Late (all projects, on time = 0)": DAYS,
    "Project Count": "0",
    "Late Shipments Count": "0",
    "Contract USD on Late Shipments": "$#,0",
    "Hours Variance % (simple avg)": SIGNED_PCT,
    "Weight Variance % (simple avg)": SIGNED_PCT,
    "Fabrication Hours per Ton (simple avg)": "0.00",
    "On-Time Count": "0",
    "Estimated Hours": "#,0",
    "Actual Hours": "#,0",
    "Estimated Weight (thousand lb)": "#,0.0",
    "Actual Weight (thousand lb)": "#,0.0",
    "Total Contract USD (thousand)": "$#,0\\K",
    "Contract USD on Late Shipments (thousand)": "$#,0\\K",
    "Actual Tons": "#,0.0",
    "Total Contract USD": "$#,0",
    "Late Contract Share": PCT,
}
COLUMN_FORMATS = {"days_late": "0", "ship_status_order": "0"}


def parse_dax(path):
    """Return [(kind, name, expression)] with kind 'measure' or 'column'.

    A block is a header line `Name =` (or `column Name =`) at the start of a line, followed
    by the expression lines up to the next blank line or `//` comment line.
    """
    items = []
    lines = path.read_text(encoding="utf-8").splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        match = None
        if line.strip() and not line.startswith("//") and not line.startswith((" ", "\t")):
            match = re.match(r"^(column\s+)?(.+?)\s*=\s*$", line)
        if not match:
            i += 1
            continue
        kind = "column" if match.group(1) else "measure"
        name = match.group(2).strip()
        body = []
        i += 1
        while i < len(lines) and lines[i].strip() and not lines[i].startswith("//"):
            body.append(lines[i].rstrip())
            i += 1
        items.append((kind, name, "\n".join(body)))
    return items


def tag(*parts):
    """Stable GUID, so rebuilding gives the same IDs."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "us-bridge-part4/" + "/".join(parts)))


def tmdl_name(name):
    return f"'{name}'" if re.search(r"[^A-Za-z0-9_]", name) else name


def indent_block(text, tabs):
    pad = "\t" * tabs
    return "\n".join(pad + line if line else line for line in text.splitlines())


def build_tmdl_table(measures, columns):
    out = [f"table {TABLE}", f"\tlineageTag: {tag('table')}", ""]
    for name, dtype, _mtype, fmt in SOURCE_COLUMNS:
        out.append(f"\tcolumn {name}")
        out.append(f"\t\tdataType: {dtype}")
        if fmt:
            out.append(f"\t\tformatString: {fmt}")
        out.append(f"\t\tlineageTag: {tag('col', name)}")
        out.append(f"\t\tsummarizeBy: {'sum' if dtype == 'int64' and name not in ('span_ft', 'width_ft') else 'none'}")
        out.append(f"\t\tsourceColumn: {name}")
        out.append("")
        out.append("\t\tannotation SummarizationSetBy = Automatic")
        out.append("")
    for _kind, name, expr in columns:
        dtype = "string" if name == "ship_status" else "int64"
        out.append(f"\tcolumn {name} = ```")
        out.append(indent_block(expr, 3))
        out.append("\t\t\t```")
        out.append(f"\t\tdataType: {dtype}")
        if name in COLUMN_FORMATS:
            out.append(f"\t\tformatString: {COLUMN_FORMATS[name]}")
        out.append(f"\t\tlineageTag: {tag('col', name)}")
        out.append("\t\tsummarizeBy: none")
        if name == "ship_status":
            out.append("\t\tsortByColumn: ship_status_order")
        out.append("")
        out.append("\t\tannotation SummarizationSetBy = Automatic")
        out.append("")
    for _kind, name, expr in measures:
        out.append(f"\tmeasure {tmdl_name(name)} = ```")
        out.append(indent_block(expr, 3))
        out.append("\t\t\t```")
        out.append(f"\t\tformatString: {MEASURE_FORMATS[name]}")
        out.append(f"\t\tlineageTag: {tag('measure', name)}")
        out.append("")
    # Power Query: read the CSV as text first, then set types. "None" in deck stays text.
    type_list = ",\n".join(f'\t\t\t\t\t{{"{n}", {m}}}' for n, _d, m, _f in SOURCE_COLUMNS)
    out.append(f"\tpartition {TABLE} = m")
    out.append("\t\tmode: import")
    out.append("\t\tsource =")
    out.append("\t\t\t\tlet")
    out.append(f'\t\t\t\t    Source = Csv.Document(File.Contents("{DATA_CSV}"), [Delimiter=",", Columns=17, Encoding=65001, QuoteStyle=QuoteStyle.None]),')
    out.append("\t\t\t\t    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),")
    out.append("\t\t\t\t    Typed = Table.TransformColumnTypes(Promoted, {")
    out.append(type_list.replace("\t\t\t\t\t", "\t\t\t\t\t    "))
    out.append('\t\t\t\t    }, "en-US")')
    out.append("\t\t\t\tin")
    out.append("\t\t\t\t    Typed")
    out.append("")
    out.append("\tannotation PBI_ResultType = Table")
    out.append("")
    return "\n".join(out)


# ---------------------------------------------------------------------------------------
# Report building blocks
# ---------------------------------------------------------------------------------------

NAVY = "#1F2A44"
BLUE = "#1F6FB2"
GREY = "#9AA5B1"
ORANGE = "#D9822B"
PAGE_BG = "#F2F4F8"


def lit(value):
    return {"expr": {"Literal": {"Value": value}}}


def s(text):
    return lit("'" + text.replace("'", "''") + "'")


def b(flag):
    return lit("true" if flag else "false")


def n(number):
    return lit(f"{number}D")


def color(hex_value):
    return {"solid": {"color": s(hex_value)}}


def col(name):
    return {"Column": {"Expression": {"SourceRef": {"Entity": TABLE}}, "Property": name}}


def mea(name):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": TABLE}}, "Property": name}}


def proj(field, display=None, active=None):
    kind = "Column" if "Column" in field else "Measure"
    prop = field[kind]["Property"]
    item = {"field": field, "queryRef": f"{TABLE}.{prop}", "nativeQueryRef": prop}
    if display:
        item["displayName"] = display
    if active:
        item["active"] = True
    return item


def short_id(*parts):
    return hashlib.md5("/".join(parts).encode()).hexdigest()[:20]


def container_objects(title=None, white=True):
    objs = {}
    if title:
        objs["title"] = [{"properties": {
            "show": b(True), "text": s(title), "fontSize": n(12), "bold": b(True),
            "fontColor": color(NAVY), "alignment": s("left")}}]
    if white:
        objs["background"] = [{"properties": {"show": b(True), "color": color("#FFFFFF"), "transparency": n(0)}}]
        objs["border"] = [{"properties": {"show": b(True), "color": color("#D9DEE5"), "radius": n(6)}}]
    return objs


class Page:
    def __init__(self, key, title, subtitle):
        self.key = key
        self.name = short_id("page", key)
        self.title = title
        self.visuals = []
        self.z = 0
        self.add_text("title", title, 20, 6, 560, 54, size=20, bold=True, tint=NAVY)
        self.add_text("subtitle", subtitle, 600, 14, 660, 40, size=10, bold=False, tint="#5B6678", align="right")

    def _position(self, x, y, w, h):
        pos = {"x": x, "y": y, "z": self.z, "height": h, "width": w, "tabOrder": self.z}
        self.z += 1
        return pos

    def _add(self, vid, x, y, w, h, visual, filters=None):
        item = {
            "$schema": SCHEMA_VISUAL,
            "name": short_id("visual", self.key, vid),
            "position": self._position(x, y, w, h),
            "visual": visual,
        }
        if filters:
            item["filterConfig"] = {"filters": filters}
        self.visuals.append(item)

    def add_text(self, vid, text, x, y, w, h, size=11, bold=False, tint="#333333", align="left"):
        run = {"value": text, "textStyle": {"fontSize": f"{size}pt", "color": tint}}
        if bold:
            run["textStyle"]["fontWeight"] = "bold"
        para = {"textRuns": [run], "horizontalTextAlignment": align}
        self._add(vid, x, y, w, h, {
            "visualType": "textbox",
            "objects": {"general": [{"properties": {"paragraphs": [para]}}]},
            "drillFilterOtherVisuals": True,
        })

    def add_note(self, vid, text, x, y, w, h):
        run = {"value": text, "textStyle": {"fontSize": "10pt", "color": "#333333"}}
        self._add(vid, x, y, w, h, {
            "visualType": "textbox",
            "objects": {"general": [{"properties": {"paragraphs": [{"textRuns": [run]}]}}]},
            "visualContainerObjects": container_objects(white=True),
            "drillFilterOtherVisuals": True,
        })

    def add_slicer(self, field_name, display, x, y, w=300, h=58):
        self._add(f"slicer_{field_name}", x, y, w, h, {
            "visualType": "slicer",
            "query": {"queryState": {"Values": {"projections": [proj(col(field_name), display=display, active=True)]}}},
            "objects": {
                "data": [{"properties": {"mode": s("Dropdown")}}],
                "header": [{"properties": {"show": b(True), "fontColor": color(NAVY), "bold": b(True), "textSize": n(10)}}],
                "selection": [{"properties": {"selectAllCheckboxEnabled": b(True)}}],
            },
            "visualContainerObjects": container_objects(white=True),
            "syncGroup": {"groupName": f"Slicer_{field_name}", "fieldChanges": True, "filterChanges": True},
            "drillFilterOtherVisuals": True,
        })

    def add_slicers(self, include_scope=True):
        wanted = [("bridge_type", "Bridge type"), ("scope", "Scope"),
                  ("customer_type", "Customer type"), ("finish", "Finish")]
        if not include_scope:
            wanted = [w for w in wanted if w[0] != "scope"]
        for i, (field_name, display) in enumerate(wanted):
            self.add_slicer(field_name, display, 20 + i * 313, 58)

    def add_card(self, vid, measure, display, x, y, w, h=82):
        self._add(vid, x, y, w, h, {
            "visualType": "card",
            "query": {"queryState": {"Values": {"projections": [proj(mea(measure), display=display)]}}},
            "objects": {
                "labels": [{"properties": {"fontSize": n(24), "color": color(BLUE), "bold": b(True),
                                           "labelDisplayUnits": n(1)}}],
                "categoryLabels": [{"properties": {"show": b(True), "fontSize": n(10), "color": color("#5B6678")}}],
            },
            "visualContainerObjects": container_objects(white=True),
            "drillFilterOtherVisuals": True,
        })

    def add_chart(self, vid, kind, title, category, values, x, y, w, h, sort_by=None,
                  descending=True, tint=BLUE, series_colors=None, legend=False, tooltip_counts=False):
        """kind: clusteredBarChart or clusteredColumnChart. values: list of (measure, display).

        tooltip_counts=True adds Project Count (and Late Shipments Count) to the hover tooltip,
        so small groups are visible next to every by-type figure.
        """
        cat_fields = category if isinstance(category, list) else [category]
        state = {
            "Category": {"projections": [proj(f, active=True) for f in cat_fields]},
            "Y": {"projections": [proj(mea(m), display=d) for m, d in values]},
        }
        if tooltip_counts:
            state["Tooltips"] = {"projections": [proj(mea("Project Count"), display="Projects in this group")]}
        query = {"queryState": state}
        if sort_by:
            query["sortDefinition"] = {"sort": [{"field": sort_by, "direction": "Descending" if descending else "Ascending"}],
                                       "isDefaultSort": False}
        objects = {
            "labels": [{"properties": {"show": b(True), "fontSize": n(10), "color": color("#333333"),
                                       "labelDisplayUnits": n(1)}}],
            "categoryAxis": [{"properties": {"showAxisTitle": b(False), "fontSize": n(10), "labelColor": color("#333333")}}],
            "valueAxis": [{"properties": {"showAxisTitle": b(False), "fontSize": n(10), "labelColor": color("#5B6678"),
                                          "labelDisplayUnits": n(1)}}],
            "legend": [{"properties": {"show": b(legend), "position": s("Top"), "fontSize": n(10)}}],
        }
        if series_colors:
            objects["dataPoint"] = [
                {"properties": {"fill": color(c)}, "selector": {"metadata": f"{TABLE}.{m}"}}
                for (m, _d), c in zip(values, series_colors)
            ]
        else:
            objects["dataPoint"] = [{"properties": {"fill": color(tint)}}]
        self._add(vid, x, y, w, h, {
            "visualType": kind,
            "query": query,
            "objects": objects,
            "visualContainerObjects": container_objects(title),
            "drillFilterOtherVisuals": True,
        })

    def add_table(self, vid, title, fields, x, y, w, h, sort_by=None, filters=None, widths=None):
        """fields: list of (field, display or None). Columns share the width evenly unless widths is given."""
        projections = [proj(f, display=d) for f, d in fields]
        query = {"queryState": {"Values": {"projections": projections}}}
        if sort_by:
            query["sortDefinition"] = {"sort": [{"field": sort_by, "direction": "Descending"}], "isDefaultSort": False}
        if widths is None:
            widths = [(w - 30) // len(fields)] * len(fields)
        assert len(widths) == len(fields)
        self._add(vid, x, y, w, h, {
            "visualType": "tableEx",
            "query": query,
            "objects": {
                "columnHeaders": [{"properties": {"fontColor": color("#FFFFFF"), "backColor": color(NAVY), "fontSize": n(10), "bold": b(True)}}],
                "values": [{"properties": {"fontSize": n(10)}}],
                "total": [{"properties": {"totals": b(True)}}],
                "columnWidth": [{"properties": {"value": n(width)}, "selector": {"metadata": item["queryRef"]}}
                                for item, width in zip(projections, widths)],
            },
            "visualContainerObjects": container_objects(title),
            "drillFilterOtherVisuals": True,
        }, filters=filters)


def filter_equals(name, column_name, text):
    return {
        "name": short_id("filter", name),
        "field": col(column_name),
        "type": "Categorical",
        "filter": {
            "Version": 2,
            "From": [{"Name": "p", "Entity": TABLE, "Type": 0}],
            "Where": [{"Condition": {"In": {
                "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "p"}}, "Property": column_name}}],
                "Values": [[{"Literal": {"Value": "'" + text + "'"}}]],
            }}}],
        },
    }


def filter_greater_than(name, column_name, number):
    return {
        "name": short_id("filter", name),
        "field": col(column_name),
        "type": "Advanced",
        "filter": {
            "Version": 2,
            "From": [{"Name": "p", "Entity": TABLE, "Type": 0}],
            "Where": [{"Condition": {"Comparison": {
                "ComparisonKind": 1,
                "Left": {"Column": {"Expression": {"SourceRef": {"Source": "p"}}, "Property": column_name}},
                "Right": {"Literal": {"Value": f"{number}L"}},
            }}}],
        },
    }


SUBTITLE = "Exercise data: 16 projects, P-2501 to P-2604, before any filter"
BAR = "clusteredBarChart"
COLUMN = "clusteredColumnChart"


def build_pages():
    pages = []

    # ---- 1. On-time shipping ---------------------------------------------------------
    p = Page("p1", "1. On-time shipping",
             "On time = shipped on or before the promised date. 16 projects, before any filter")
    p.add_slicers()
    for i, (m, d) in enumerate([("On-Time %", "On-time rate"),
                                ("On-Time Count", "Projects shipped on time or early"),
                                ("Late Shipments Count", "Late shipments"),
                                ("Project Count", "Projects")]):
        p.add_card(f"card{i}", m, d, 20 + i * 313, 126, 300)
    p.add_chart("ontime_type", BAR, "On-time rate by bridge type (hover for project count)", col("bridge_type"),
                [("On-Time %", "On-time rate")], 20, 218, 610, 250, sort_by=mea("On-Time %"), tooltip_counts=True)
    p.add_table("count_table", "Project counts by bridge type (small groups: read rates with the counts)",
                [(col("bridge_type"), "Bridge type"), (mea("Project Count"), "Projects"),
                 (mea("On-Time Count"), "On time or early"), (mea("Late Shipments Count"), "Late"),
                 (mea("On-Time %"), "On-time rate")], 20, 480, 610, 220, widths=[170, 80, 130, 80, 100])
    p.add_chart("status", COLUMN, "Early, on time and late shipments (number of projects)",
                col("ship_status"), [("Project Count", "Projects")], 642, 218, 618, 482,
                sort_by=col("ship_status_order"), descending=False)
    pages.append(p)

    # ---- 2. Hours variance -----------------------------------------------------------
    p = Page("p2", "2. Hours variance", SUBTITLE)
    p.add_slicers()
    for i, (m, d) in enumerate([("Estimated Hours", "Estimated hours"), ("Actual Hours", "Actual hours"),
                                ("Hours Variance %", "Hours variance (actual vs estimate)")]):
        p.add_card(f"card{i}", m, d, 20 + i * 419, 126, 402)
    p.add_chart("est_act_type", COLUMN, "Estimated vs actual hours by bridge type", col("bridge_type"),
                [("Estimated Hours", "Estimated hours"), ("Actual Hours", "Actual hours")],
                20, 218, 610, 240, series_colors=[GREY, BLUE], legend=True, tooltip_counts=True)
    p.add_chart("var_type", BAR, "Hours variance % by bridge type (hover for project count)", col("bridge_type"),
                [("Hours Variance %", "Hours variance")], 642, 218, 618, 240, sort_by=mea("Hours Variance %"), tint=ORANGE,
                tooltip_counts=True)
    p.add_chart("var_project", COLUMN, "Hours variance % by project (actual vs estimate, highest first)", col("project"),
                [("Hours Variance %", "Hours variance")], 20, 470, 1240, 230, sort_by=mea("Hours Variance %"), tint=ORANGE)
    pages.append(p)

    # ---- 3. Weight variance ----------------------------------------------------------
    p = Page("p3", "3. Weight variance", SUBTITLE)
    p.add_slicers()
    for i, (m, d) in enumerate([("Estimated Weight (thousand lb)", "Estimated weight (thousand lb)"),
                                ("Actual Weight (thousand lb)", "Actual weight (thousand lb)"),
                                ("Weight Variance %", "Weight variance (actual vs estimate)")]):
        p.add_card(f"card{i}", m, d, 20 + i * 419, 126, 402)
    p.add_chart("est_act_type", COLUMN, "Estimated vs actual weight (thousand lb) by bridge type", col("bridge_type"),
                [("Estimated Weight (thousand lb)", "Estimated weight (thousand lb)"),
                 ("Actual Weight (thousand lb)", "Actual weight (thousand lb)")],
                20, 218, 610, 240, series_colors=[GREY, BLUE], legend=True, tooltip_counts=True)
    p.add_chart("var_type", BAR, "Weight variance % by bridge type (hover for project count)", col("bridge_type"),
                [("Weight Variance %", "Weight variance")], 642, 218, 618, 240, sort_by=mea("Weight Variance %"), tint=ORANGE,
                tooltip_counts=True)
    p.add_chart("var_project", COLUMN, "Weight variance % by project (actual vs estimate, highest first)", col("project"),
                [("Weight Variance %", "Weight variance")], 20, 470, 1240, 230, sort_by=mea("Weight Variance %"), tint=ORANGE)
    pages.append(p)

    # ---- 4. Fabrication hours per ton ------------------------------------------------
    p = Page("p4", "4. Fabrication hours per ton", SUBTITLE)
    p.add_slicers(include_scope=False)   # the scope chart compares both scopes, so no scope slicer here
    for i, (m, d) in enumerate([("Fabrication Hours per Ton", "Hours per ton (weighted: total hours / total tons)"),
                                ("Fabrication Hours per Ton (simple avg)", "Hours per ton (simple average of projects)"),
                                ("Actual Tons", "Actual tons (1 ton = 2000 lb)")]):
        p.add_card(f"card{i}", m, d, 20 + i * 419, 126, 402)
    p.add_chart("hpt_type", BAR, "Hours per ton by bridge type (hover for project count)", col("bridge_type"),
                [("Fabrication Hours per Ton", "Hours per ton")], 20, 218, 610, 215, sort_by=mea("Fabrication Hours per Ton"),
                tooltip_counts=True)
    p.add_chart("hpt_scope", BAR, "Hours per ton by scope (hover for project count)", col("scope"),
                [("Fabrication Hours per Ton", "Hours per ton")], 642, 218, 618, 215, sort_by=mea("Fabrication Hours per Ton"),
                tint=ORANGE, tooltip_counts=True)
    p.add_table("scope_table", "Scope comparison",
                [(col("scope"), "Scope"), (mea("Project Count"), "Projects"), (mea("Actual Hours"), "Actual hours"),
                 (mea("Actual Tons"), "Actual tons"), (mea("Fabrication Hours per Ton"), "Hours per ton")],
                20, 443, 610, 170, widths=[130, 90, 110, 110, 130])
    p.add_table("fab_only_table", "Fabrication-only projects (deck = None)",
                [(col("project"), "Project"), (col("bridge_type"), "Bridge type"), (col("deck"), "Deck"),
                 (mea("Actual Hours"), "Actual hours"), (mea("Actual Tons"), "Actual tons"),
                 (mea("Fabrication Hours per Ton"), "Hours per ton")],
                642, 443, 618, 170, filters=[filter_equals("fab_only", "scope", "Fabrication only")],
                widths=[75, 140, 75, 100, 95, 95])
    p.add_note("context",
               "How to read this page: Fabrication-only projects (P-2506 and P-2511, deck = None) run at 68.9 hours per ton "
               "against 19.3 for Full bridge (whole data set, no filter). That is only 2 projects, so one project moves the "
               "figure a lot, and the two scopes may cover different work. Check what each scope includes before comparing "
               "them. Weighted = total actual hours / total tons; simple average = average of the project rates, so it gives "
               "small projects the same vote as large ones.",
               20, 623, 1240, 77)
    pages.append(p)

    # ---- 5. NCR / quality ------------------------------------------------------------
    p = Page("p5", "5. NCRs (quality)", SUBTITLE)
    p.add_slicers()
    for i, (m, d) in enumerate([("NCR Count", "Total NCRs"), ("NCRs per Project", "NCRs per project"),
                                ("Project Count", "Projects")]):
        p.add_card(f"card{i}", m, d, 20 + i * 419, 126, 402)
    p.add_chart("ncr_project", COLUMN, "NCRs by project (highest first)", col("project"),
                [("NCR Count", "NCRs")], 20, 218, 640, 290, sort_by=mea("NCR Count"))
    p.add_chart("ncr_type", BAR, "NCRs per project by bridge type (hover for project count)", col("bridge_type"),
                [("NCRs per Project", "NCRs per project")], 672, 218, 588, 290, sort_by=mea("NCRs per Project"), tint=ORANGE,
                tooltip_counts=True)
    p.add_table("ncr_table", "NCRs by bridge type (small groups: read rates with the counts)",
                [(col("bridge_type"), "Bridge type"), (mea("Project Count"), "Projects"),
                 (mea("NCR Count"), "NCRs"), (mea("NCRs per Project"), "NCRs per project")],
                20, 520, 1240, 180)
    pages.append(p)

    # ---- 6. President's overview -----------------------------------------------------
    p = Page("p6", "6. President's overview", SUBTITLE)
    p.add_slicers()
    row1 = [("On-Time %", "On-time shipping rate"), ("Hours Variance %", "Hours variance (actual vs estimate)"),
            ("Weight Variance %", "Weight variance (actual vs estimate)"), ("NCR Count", "Total NCRs"),
            ("Late Shipments Count", "Late projects")]
    for i, (m, d) in enumerate(row1):
        p.add_card(f"card_a{i}", m, d, 20 + i * 252, 126, 232)
    row2 = [("Contract USD on Late Shipments (thousand)", "Contract value on late projects"),
            ("Late Contract Share", "Share of contract value that shipped late"),
            ("Avg Days Late (late shipments only)", "Avg days late: late shipments only"),
            ("Avg Days Late (all projects, on time = 0)", "Avg days late: all projects (on time = 0)")]
    for i, (m, d) in enumerate(row2):
        p.add_card(f"card_b{i}", m, d, 20 + i * 315, 218, 295)
    p.add_table("scorecard", "Performance by bridge type (small groups: see project counts)",
                [(col("bridge_type"), "Bridge type"), (mea("Project Count"), "Projects"),
                 (mea("On-Time %"), "On-time rate"), (mea("Hours Variance %"), "Hours variance"),
                 (mea("Weight Variance %"), "Weight variance"), (mea("NCRs per Project"), "NCRs per project")],
                20, 304, 1240, 150)
    p.add_table("late_table", "Late projects (shipped after the promised date)",
                [(col("project"), "Project"), (col("bridge_type"), "Bridge type"), (col("customer_type"), "Customer type"),
                 (mea("Total Contract USD (thousand)"), "Contract value"), (col("promised_ship"), "Promised ship"),
                 (col("actual_ship"), "Actual ship"), (col("days_late"), "Days late")],
                20, 458, 1240, 258, sort_by=col("days_late"), widths=[110, 200, 190, 150, 190, 190, 150],
                filters=[filter_greater_than("late_only", "days_late", 0)])
    pages.append(p)
    return pages


# ---------------------------------------------------------------------------------------
# Writers
# ---------------------------------------------------------------------------------------

def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_text(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def main():
    items = parse_dax(HERE / "measures.dax") + parse_dax(HERE / "measures_dashboard_extras.dax")
    base_measures = parse_dax(HERE / "measures.dax")
    assert len(base_measures) == 14, f"expected 14 measures in measures.dax, found {len(base_measures)}"
    measures = [i for i in items if i[0] == "measure"]
    columns = [i for i in items if i[0] == "column"]
    missing = [m[1] for m in measures if m[1] not in MEASURE_FORMATS]
    assert not missing, f"no format string for: {missing}"

    model_dir = OUT / f"{NAME}.SemanticModel"
    report_dir = OUT / f"{NAME}.Report"

    write_json(OUT / f"{NAME}.pbip", {"version": "1.0", "artifacts": [{"report": {"path": f"{NAME}.Report"}}],
                                      "settings": {"enableAutoRecovery": True}})
    write_json(model_dir / "definition.pbism", {"version": "4.0", "settings": {}})
    write_text(model_dir / "definition" / "database.tmdl", "database\n\tcompatibilityLevel: 1600\n")
    write_text(model_dir / "definition" / "model.tmdl",
               "model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n"
               "\tsourceQueryCulture: en-US\n\nref table Projects\n")
    write_text(model_dir / "definition" / "tables" / f"{TABLE}.tmdl", build_tmdl_table(measures, columns))

    write_json(report_dir / "definition.pbir", {"version": "4.0", "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}}})
    definition = report_dir / "definition"
    write_json(definition / "version.json", {"$schema": SCHEMA_VERSION, "version": "2.0.0"})
    write_json(definition / "report.json", {
        "$schema": SCHEMA_REPORT,
        "themeCollection": {"baseTheme": {"name": "CY24SU10",
                                          "reportVersionAtImport": {"visual": "1.8.50", "report": "2.0.50", "page": "1.3.50"},
                                          "type": "SharedResources"}},
        "settings": {"useStylableVisualContainerHeader": True, "defaultDrillFilterOtherVisuals": True},
    })
    pages = build_pages()
    write_json(definition / "pages" / "pages.json", {"$schema": SCHEMA_PAGES, "pageOrder": [pg.name for pg in pages],
                                                    "activePageName": pages[0].name})
    visual_count = 0
    for pg in pages:
        write_json(definition / "pages" / pg.name / "page.json", {
            "$schema": SCHEMA_PAGE, "name": pg.name, "displayName": pg.title.split(". ", 1)[1],
            "displayOption": "FitToPage", "height": 720, "width": 1280,
            "objects": {"background": [{"properties": {"color": color(PAGE_BG), "transparency": n(0)}}]},
        })
        for v in pg.visuals:
            write_json(definition / "pages" / pg.name / "visuals" / v["name"] / "visual.json", v)
            visual_count += 1
    print(f"Wrote {OUT}")
    print(f"  measures: {len(measures)} ({len(base_measures)} from measures.dax + {len(measures) - len(base_measures)} extras), "
          f"calculated columns: {len(columns)}")
    print(f"  pages: {len(pages)}, visuals: {visual_count}")


if __name__ == "__main__":
    main()
