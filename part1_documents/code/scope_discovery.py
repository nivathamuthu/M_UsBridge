"""scope_discovery.py - which Items of the two specifications deal with steel fabrication, welding, inspection,
submittals and coatings? The answer is written to outputs/scope_discovery.md BEFORE the comparison is run, and
compare.py takes its list of Items from choose_scope() below, so the choice is based on this evidence.

How it works (no judgement hidden in the code):
  1. For each search term (list below) and each edition, count the matches in every section and note the PDF page
     where each match is.
  2. Rule for the compared scope (written out again in the README):
       a. Items 513 (Structural Steel Members) and 514 (Painting of Structural Steel): always in scope.
       b. Item 711 (Structural Steel and Structure Incidentals): only the sections about steel, welding or bolts
          (see steel_section_of_711). Other 711 sections cover bronze, aluminium, bearing pads and waterproofing.
       c. Any other Item whose text matches at least MIN_TERMS_HIT of the search terms and at least MIN_TOTAL_HITS
          matches in total, in at least one edition. The two numbers were chosen by judgement (looking at the
          counts, not tuned on any question set): they keep the Items that clearly carry weld, coating,
          galvanizing, inspection or submittal requirements and drop Items that only mention a term in passing.

Run from the project folder:
  python part1_documents/code/scope_discovery.py
"""

import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import parse   # noqa: E402

# term -> regular expression (case-insensitive). Written so that 'weld' also finds 'welded', 'welder', 'welds'.
TERMS = {
    "weld": r"\bweld",
    "welding": r"\bwelding\b",
    "inspection": r"\binspection",
    "nondestructive": r"\bnon-?destructive",
    "submittal": r"\bsubmittals?\b",
    "shop drawings": r"\bshop drawings?\b",
    "galvaniz": r"\bgalvaniz",
    "coating": r"\bcoat(?:ing|ings)\b",
    "painting": r"\bpaint(?:ing|ed)?\b",
    "surface preparation": r"\bsurface preparation\b",
    "blast": r"\bblast",
}

ALWAYS_IN_SCOPE = {"513": "required: structural steel members", "514": "required: painting of structural steel"}
ITEM_711 = "711"
MIN_TERMS_HIT = 4          # judgement: an Item must touch at least this many of the 11 terms ...
MIN_TOTAL_HITS = 20        # ... and have at least this many matches in total, in at least one edition
PAGE_LIST_LIMIT = 14       # the markdown shows at most this many pages per line, then '+n more'


def steel_section_of_711(title):
    """True for the sections of Item 711 about steel, welding or bolts. Prestressing strand belongs to prestressed
    concrete (Item 515), so it is left out."""
    t = title.casefold()
    return any(w in t for w in ("steel", "weld", "bolt")) and "prestress" not in t


# STEEL_SCOPE: the ONE definition of "the structural-steel part of the book". Items 513 (Structural Steel Members) and
# 514 (Painting of Structural Steel), plus the steel, welding and bolt sections of Item 711 (steel_section_of_711).
# Questions 1 and 2 are answered from these chunks by default (generate_answers.py --scope steel), and changes.csv
# holds only the changes inside it. It is NARROWER than the evidence-based compared scope chosen by choose_scope()
# below, which also adds Items such as 501, 515 or 611 whose text merely mentions welds or coatings.
STEEL_ITEMS = ("513", "514")
STEEL_ITEM_711 = ITEM_711


def in_steel_scope(section_or_chunk):
    """Is this section (or chunk) inside STEEL_SCOPE? Both dicts have 'item' and 'title' (the section title)."""
    item = section_or_chunk["item"]
    if item in STEEL_ITEMS:
        return True
    return item == STEEL_ITEM_711 and steel_section_of_711(section_or_chunk["title"])


def term_hits(sections_by_edition):
    """{edition: {term: {item: {'sections': n, 'hits': n, 'pages': set}}}}."""
    result = {e: {t: defaultdict(lambda: {"sections": 0, "hits": 0, "pages": set()}) for t in TERMS}
              for e in sections_by_edition}
    for edition, sections in sections_by_edition.items():
        for s in sections:
            for term, rx in TERMS.items():
                found = [m.start() for m in re.finditer(rx, s["text"], re.I)]
                if not found:
                    continue
                cell = result[edition][term][s["item"]]
                cell["sections"] += 1
                cell["hits"] += len(found)
                cell["pages"].update(parse.page_at(s["page_map"], off) for off in found)
    return result


def item_summary(hits, editions):
    """{item: {edition: (terms_hit, total_hits)}}"""
    out = defaultdict(dict)
    for e in editions:
        terms, total = defaultdict(int), defaultdict(int)
        for term in TERMS:
            for item, cell in hits[e][term].items():
                terms[item] += 1
                total[item] += cell["hits"]
        for item in terms:
            out[item][e] = (terms[item], total[item])
    return out


def choose_scope(index):
    """The compared scope: {item: reason} plus the 711 section ids per edition, both from the rule above."""
    sections = index["sections"]
    hits = term_hits(sections)
    summary = item_summary(hits, sections)
    scope = dict(ALWAYS_IN_SCOPE)
    scope[ITEM_711] = "required: only the sections whose title has steel, weld or bolt"
    for item, per_edition in summary.items():
        if item in scope:
            continue
        if any(t >= MIN_TERMS_HIT and n >= MIN_TOTAL_HITS for t, n in per_edition.values()):
            best = max(per_edition.values(), key=lambda tn: tn[1])
            scope[item] = f"evidence: {best[0]} of {len(TERMS)} terms, {best[1]} matches"
    return dict(sorted(scope.items())), hits, summary


def in_scope(section, scope):
    """Is this section (a dict from parse.py) inside the compared scope?"""
    if section["item"] not in scope:
        return False
    if section["item"] == ITEM_711:
        return steel_section_of_711(section["title"])
    return True


def page_ranges(pages):
    """{342, 343, 344, 349} -> '342-344, 349' (limited to PAGE_LIST_LIMIT groups)."""
    pages = sorted(pages)
    groups = []
    for p in pages:
        if groups and p == groups[-1][1] + 1:
            groups[-1][1] = p
        else:
            groups.append([p, p])
    text = [f"{a}" if a == b else f"{a}-{b}" for a, b in groups[:PAGE_LIST_LIMIT]]
    if len(groups) > PAGE_LIST_LIMIT:
        text.append(f"+{len(groups) - PAGE_LIST_LIMIT} more")
    return ", ".join(text)


def item_titles(sections_by_edition):
    titles = {}
    for sections in sections_by_edition.values():
        for s in sections:
            titles.setdefault(s["item"], s["item_title"])
    return titles


def render(index):
    scope, hits, summary = choose_scope(index)
    sections = index["sections"]
    titles = item_titles(sections)
    editions = list(sections)
    lines = ["# Scope discovery - which Items carry steel, weld, coating and submittal requirements",
             "",
             "Generated by `part1_documents/code/scope_discovery.py` from the two real PDFs (page = PDF page index = "
             "table-of-contents page). Nothing here is typed by hand.",
             "",
             "## Method",
             "",
             "Every section of both editions was searched, case-insensitively, for the terms below. A match is counted "
             "once per occurrence; the page is the PDF page on which the matched text actually sits.",
             "",
             "| Term | Regular expression |", "|---|---|"]
    lines += [f"| {t} | `{rx}` |" for t, rx in TERMS.items()]
    lines += ["", "## Matches per term and edition", "",
              "Columns: Item, Item title, sections with a match, total matches, pages (PDF page index)."]
    for term in TERMS:
        for e in editions:
            cells = hits[e][term]
            total = sum(c["hits"] for c in cells.values())
            lines += ["", f"### `{term}` - {e} edition: {total} matches in {len(cells)} Items", "",
                      "| Item | Title | Sections | Matches | Pages |", "|---|---|---|---|---|"]
            for item, c in sorted(cells.items(), key=lambda kv: (-kv[1]["hits"], kv[0])):
                lines.append(f"| {item} | {titles[item]} | {c['sections']} | {c['hits']} | {page_ranges(c['pages'])} |")
    lines += ["", "## Items ranked by how many of the 11 terms they touch", "",
              "| Item | Title | " + " | ".join(f"{e}: terms / matches" for e in editions) + " | In scope? |",
              "|---|---|" + "---|" * len(editions) + "---|"]
    ranked = sorted(summary, key=lambda i: (-max(t for t, _ in summary[i].values()),
                                            -max(n for _, n in summary[i].values()), i))
    for item in ranked:
        cols = [f"{summary[item][e][0]} / {summary[item][e][1]}" if e in summary[item] else "-" for e in editions]
        lines.append(f"| {item} | {titles[item]} | " + " | ".join(cols) + f" | {'yes' if item in scope else 'no'} |")
    lines += ["", "## Decision", "",
              f"Rule: Items 513 and 514 are required. Item 711 is included for its steel, welding and bolt sections "
              f"only. Any other Item is included when, in at least one edition, it touches at least {MIN_TERMS_HIT} "
              f"of the {len(TERMS)} terms AND has at least {MIN_TOTAL_HITS} matches in total. "
              f"These two numbers are a judgement (chosen after looking at the table above, not tuned on questions).",
              "", "| Item | Title | Why in scope |", "|---|---|---|"]
    lines += [f"| {i} | {titles[i]} | {why} |" for i, why in scope.items()]
    for e in editions:
        pages = sorted((s["section_id"], s["title"], s["start_page"]) for s in sections[e]
                       if s["item"] == ITEM_711 and steel_section_of_711(s["title"]))
        lines += ["", f"Item 711 sections compared in the {e} edition: "
                  + "; ".join(f"{sid} {title} (p. {page})" for sid, title, page in pages)]
    count = Counter(s["edition"] for e in editions for s in sections[e] if in_scope(s, scope))
    lines += ["", "Sections inside the scope: " + ", ".join(f"{e}: {count[e]}" for e in editions) + ".", ""]
    steel = Counter(s["edition"] for e in editions for s in sections[e] if in_steel_scope(s))
    lines += ["## STEEL_SCOPE (used for Questions 1 and 2 and for changes.csv)", "",
              f"Items {', '.join(STEEL_ITEMS)} and the steel, welding and bolt sections of Item {STEEL_ITEM_711} "
              "(the same Item 711 sections as above). This is narrower than the evidence-based scope above, which also "
              "contains Items whose text only mentions welds or coatings. Sections inside STEEL_SCOPE: "
              + ", ".join(f"{e}: {steel[e]}" for e in editions) + ".", ""]
    return "\n".join(lines)


def main():
    index = parse.load_index()
    parse.OUT_DIR.mkdir(exist_ok=True)
    path = parse.OUT_DIR / "scope_discovery.md"
    path.write_text(render(index), encoding="utf-8")
    scope = choose_scope(index)[0]
    print(f"Wrote {path}")
    print("Items in scope:", ", ".join(scope))


if __name__ == "__main__":
    main()
