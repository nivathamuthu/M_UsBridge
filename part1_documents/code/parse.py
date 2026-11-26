"""parse.py - read the two REAL ODOT Construction and Material Specifications PDFs and split them into
sections and chunks. Fully offline and deterministic: no API key, no network, no LLM.

Documents (in part1_documents/data/):
  2019  2019_CMS_07192019_for_web_letter_size.pdf   845 pages, online version 07/19/2019
  2023  2023_CMS_Final_to_Printer__1_.pdf           928 pages, January 1, 2023

PAGE NUMBERS. Every page number in Part 1 is the PDF PAGE INDEX (1-based) of the provided file. For both files
this equals the page number in the table of contents (checked at start-up by check_toc_pages()). The 2019
file says that its online page numbers do not match the official printed specification, and it has no printed
footer number; the 2023 file prints a footer number, which is the same as the PDF index. So: "page 342" always
means page 342 of the file you were given.

What this file does:
  1. read_pages(): extract text per page with PyMuPDF; drop the 2023 running header (section id at the top)
     and footer (page number at the bottom); skip the 2023 item-level index blocks ("513.01 Description /
     513.02 ..." with no sentences); fix hyphenation across line breaks; normalise whitespace and curly quotes.
  2. build_sections(): one section per numbered heading such as "513.07 Levels 1 through 6, ...". A heading is a
     BOLD line that starts with three digits, a dot and two digits. Each section keeps its full text, its start
     and end page, and a page_map of character ranges so the page of any quote can be found.
  3. build_chunks(): one chunk per section; a section over about 400 words is split at sub-headings
     (A., B., 1., 2.) but keeps its parent section_id and gets an order index.
  4. Parsed output is cached as JSON in part1_documents/cache/ (gitignored).

Run from the project folder (Windows install: .venv\\Scripts\\python.exe -m pip install pymupdf):
    python part1_documents/code/parse.py [--rebuild]
"""

import argparse
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

PART1 = Path(__file__).resolve().parents[1]
DATA_DIR = PART1 / "data"
CACHE_DIR = PART1 / "cache"
OUT_DIR = PART1 / "outputs"

PARSER_VERSION = 11          # bump when the parsing rules change, so old caches are not reused

EDITIONS = {
    "2019": {"pdf": DATA_DIR / "2019_CMS_07192019_for_web_letter_size.pdf", "pages": 845,
             "label": "2019 edition (online version 07/19/2019)"},
    "2023": {"pdf": DATA_DIR / "2023_CMS_Final_to_Printer__1_.pdf", "pages": 928,
             "label": "2023 edition (January 1, 2023)"},
}
OLD, NEW = "2019", "2023"

MAX_CHUNK_WORDS = 400       # sections longer than this are split at sub-headings

# Facts verified by hand about the documents (asserted again by check_toc_pages and the tests).
TOC_PAGES = {"2019": {"513": 342, "514": 358, "711": 753, "101": 8},
             "2023": {"513": 381, "514": 399, "711": 824, "101": 7}}

SECTION_ID_RE = re.compile(r"^(\d{3})\.(\d{2})\b")
ITEM_HEADING_RE = re.compile(r"^ITEM\s+(\d{3})\s+(\S.*)$")
GROUP_HEADING_RE = re.compile(r"^(\d{3})\s+([A-Z][A-Z ,&'/()\-]+)$")     # e.g. "101 DEFINITIONS AND TERMS"
MARKER_ONLY_RE = re.compile(r"^(\d{3}\.\d{2}|[A-Z]|\d{1,2})\.?\s*$")
SUBHEADING_RE = re.compile(r"^([A-Z]|\d{1,2})\.\s+\S")
RUNNING_HEADER_RE = re.compile(r"^\d{3}(\.\d{2})?(\s*[-\u2013]\s*\d{3}\.\d{2})?$")     # 2023: "513.02" at the top
PAGE_NUMBER_RE = re.compile(r"^\d{1,3}$")                                               # 2023: "382" at the bottom
SENTENCE_LIKE_RE = re.compile(r"\.\s+[A-Z(]")

CHAR_MAP = {
    "\u2018": "'", "\u2019": "'", "\u201a": "'", "\u201b": "'", "\u201c": '"', "\u201d": '"', "\u201e": '"',
    "\u00a0": " ", "\u2009": " ", "\u200a": " ", "\u2002": " ", "\u2003": " ", "\u202f": " ",
    "\u00ad": "", "\u200b": "",
    "\ufb01": "fi", "\ufb02": "fl", "\ufb00": "ff", "\ufb03": "ffi", "\ufb04": "ffl",
    # The 2019 file writes some symbols with the Symbol font, which PyMuPDF returns as private-use characters
    # (U+F0xx = byte xx of the Symbol font). The 2023 file uses the normal characters. Mapped so the same symbol
    # is the same text in both editions.
    "\uf0b0": "\u00b0", "\uf0b1": "\u00b1", "\uf0b4": "\u00d7", "\uf0d7": "\u00d7", "\uf06d": "\u00b5",
    "\uf064": "\u03b4", "\uf0a3": "\u2264", "\uf0b3": "\u2265",
    # The 2023 file uses a font whose symbols come out as look-alike letters. Each mapping below was confirmed by
    # reading the SAME table in the 2019 file: 'sieve (75 ûm)' is 'µm', 'AOS č 0.6 mm' is 'AOS ≤ 0.6 mm' (712.09)
    # and 'G*/ sin è' is 'G*/ sin δ' (443.03). The Greek mu and the ring above are the same symbols as the micro sign
    # and the degree sign.
    # The 2023 file's SymbolMT font gives glyph numbers as control characters. Context confirmed against the 2019 file:
    # '50 \x03F' is '50 °F', 'RAF \x05 ARA' is 'RAF × ARA', 'lbf\x04ft' is 'lbf×ft' (109.02), '\x022 feet' is '±2 feet'
    # (105.07). U+F0C6 (2019) is the phase sign in '1Ø 120 volt' (632.05).
    "\x03": "\u00b0", "\x04": "\u00d7", "\x05": "\u00d7", "\x02": "\u00b1", "\uf0c6": "\u00d8",
    "\u00fb": "\u00b5", "\u010d": "\u2264", "\u00e8": "\u03b4", "\u02da": "\u00b0", "\u03bc": "\u00b5",
}
_CHAR_TABLE = {ord(k): v for k, v in CHAR_MAP.items()}


class ParseError(Exception):
    """The documents do not look the way the parser expects. Stop rather than guess."""


# ---- text normalisation -------------------------------------------------------------------------

def normalize(text):
    """Curly quotes to straight, odd spaces, ligatures and Symbol-font characters fixed, math-italic letters turned
    into plain letters, whitespace collapsed. Used for chunk text AND for quotes, so a quote is compared with the
    chunk text in the same form."""
    text = text.translate(_CHAR_TABLE)
    text = re.sub(r"(?<=\d)\x10(?=\s?\d)", "\u00d8", text)       # 2023 '1<glyph 16> 120 volt' = '1Ø 120 volt'
    if any("\U0001d400" <= c <= "\U0001d7ff" for c in text):
        text = "".join(unicodedata.normalize("NFKC", c) if "\U0001d400" <= c <= "\U0001d7ff" else c for c in text)
    return re.sub(r"\s+", " ", text).strip()


def squeeze(text):
    """Letters and digits only, lower case. A deliberately forgiving form used to look for a quote on a raw PDF page
    (it ignores spaces, hyphens, quote style and line breaks)."""
    return re.sub(r"[^0-9a-z]+", "", normalize(text).lower())


# ---- step 1: pages --------------------------------------------------------------------------------

def _open(pdf_path):
    import pymupdf          # imported here so that importing parse.py never needs the package
    return pymupdf.open(str(pdf_path))


def _is_bold(span):
    return bool(span["flags"] & 16) or "bold" in span["font"].lower()


def _line_record(line):
    spans = [s for s in line["spans"] if s["text"].strip() or s["text"]]
    text = "".join(s["text"] for s in spans)
    bold_prefix = ""
    for span in spans:
        if not span["text"].strip():
            bold_prefix += span["text"]
            continue
        if _is_bold(span):
            bold_prefix += span["text"]
        else:
            break
    return {"text": normalize(text), "bold_prefix": normalize(bold_prefix),
            "x0": line["bbox"][0], "y0": line["bbox"][1]}


INDEX_LINE_RE = re.compile(r"^\d{3}\.\d{2}\s+(\S.*)$")


def _is_index_line(line):
    """A line of an item-level index in the 2023 file: a section number and a title with no full stop
    ('513.02 Fabricator Approval Procedure'). A real heading line always has a full stop after its title."""
    m = INDEX_LINE_RE.match(line["text"])
    return bool(m) and "." not in m.group(1).rstrip(".")      # one trailing full stop is allowed


def _is_continuation(line):
    """A wrapped title in an index ('Documentation' after '514.12 Quality Control Point ... and')."""
    return (line["text"][:1].isalpha() and len(line["text"]) <= 70 and "." not in line["text"] and bool(line["bold_prefix"]))


def drop_index_lines(lines):
    """Remove the item-level index lines. An index line counts only if it sits in a run: next to another index
    line, or right after an 'ITEM nnn' heading. Returns (kept lines, number of runs removed)."""
    keep, in_run, runs = [], False, 0
    for i, line in enumerate(lines):
        # The tail of an index that started on the previous page: the very first line of the page is an index-style
        # line (no full stop at all) and the next line is a real heading ('421.01  Description. ...').
        if (i == 0 and _is_index_line(line) and not line["text"].rstrip().endswith(".") and i + 1 < len(lines)
                and SECTION_ID_RE.match(lines[i + 1]["text"]) and not _is_index_line(lines[i + 1])):
            runs += 1
            continue
        if ITEM_HEADING_RE.match(line["text"]):
            in_run = "anchor"
            keep.append(line)
            continue
        if _is_index_line(line):
            j = i + 1
            while j < len(lines) and _is_continuation(lines[j]):
                j += 1
            followed = j < len(lines) and _is_index_line(lines[j])
            if in_run or followed:
                if not in_run or in_run == "anchor":
                    runs += 1
                in_run = True
                continue
        elif in_run is True and _is_continuation(line):
            continue
        in_run = False
        keep.append(line)
    return keep, runs


def _merge_markers(lines):
    """A marker alone on a line ('513.01', 'A.', '1.') belongs to the text next to it on the same row."""
    out, i = [], 0
    while i < len(lines):
        line = lines[i]
        nxt = lines[i + 1] if i + 1 < len(lines) else None
        if (MARKER_ONLY_RE.match(line["text"]) and nxt and abs(nxt["y0"] - line["y0"]) <= 3 and nxt["x0"] > line["x0"]):
            merged = {"text": normalize(line["text"] + " " + nxt["text"]),
                      "bold_prefix": normalize(line["bold_prefix"] + " " + nxt["bold_prefix"]) if line["bold_prefix"] else "",
                      "x0": line["x0"], "y0": line["y0"]}
            out.append(merged)
            i += 2
        else:
            out.append(line)
            i += 1
    return out


def read_pages(pdf_path):
    """List of page dicts: {"page": 1-based PDF page, "lines": [...], "dropped": {...}}. Lines are in reading order."""
    doc = _open(pdf_path)
    pages = []
    for number, page in enumerate(doc, start=1):
        height = page.rect.height
        dropped = Counter()
        lines = []
        for block in page.get_text("dict")["blocks"]:
            if block["type"] != 0:
                continue
            recs = [_line_record(l) for l in block["lines"]]
            recs = [r for r in recs if r["text"]]
            if not recs:
                continue
            text = normalize(" ".join(r["text"] for r in recs))
            x0, y0, x1, y1 = block["bbox"]
            if y1 < 0.075 * height and RUNNING_HEADER_RE.match(text):
                dropped["running header"] += 1
                continue
            if y0 > 0.93 * height and PAGE_NUMBER_RE.match(text):
                dropped["footer page number"] += 1
                continue
            lines.extend(recs)
        lines, runs = drop_index_lines(_merge_markers(lines))
        if runs:
            dropped["item index"] += runs
        pages.append({"page": number, "lines": lines, "dropped": dict(dropped)})
    return pages


# ---- step 2: sections ----------------------------------------------------------------------------

def hyphen_vocabulary(pages):
    """Words that occur INSIDE lines (not at a line start or end). Used to decide how to join 'pre-' + 'qualified'."""
    vocab = Counter()
    for page in pages:
        for line in page["lines"]:
            words = line["text"].lower().split()
            for w in words[1:-1]:
                vocab[re.sub(r"^\W+|\W+$", "", w)] += 1
    return vocab


def join_lines(texts, vocab):
    """Join lines with a space. A line ending in a hyphen is joined to the next one without a space; the hyphen is
    kept when the hyphenated word occurs inside lines elsewhere at least as often as the unhyphenated word
    (so 'cold-weather' keeps its hyphen), and dropped when the unhyphenated word is the commoner form."""
    out = ""
    for i, text in enumerate(texts):
        if i == 0:
            out = text
            continue
        prev = out
        if prev.endswith("-") and len(prev) > 1 and prev[-2].isalnum() and text[:1].isalnum() and not text[:1].islower():
            out = prev + text           # a real hyphen before a capital or digit ('Department-' / 'Owned', '17-' / '07')
        elif prev.endswith("-") and len(prev) > 1 and prev[-2].isdigit() and text[:1].islower():
            out = prev + text           # '2-' / 'inch' -> '2-inch'
        elif prev.endswith("-") and len(prev) > 1 and prev[-2].isalpha() and text[:1].islower():
            left = re.sub(r"^\W+", "", prev.split()[-1][:-1]).lower()
            right = re.sub(r"\W+$", "", text.split()[0]).lower()
            if vocab.get(left + right, 0) > vocab.get(f"{left}-{right}", 0):
                out = prev[:-1] + text
            else:
                out = prev + text
        else:
            out = prev + " " + text
    return out


def _item_title(raw):
    """'STRUCTURAL STEEL MEMBERS' -> 'Structural Steel Members'."""
    small = {"and", "of", "for", "to", "the", "in", "on", "or", "a", "an"}
    words = raw.strip().lower().split()
    return " ".join(w if (i and w in small) else w[:1].upper() + w[1:] for i, w in enumerate(words))


def _heading_title(line_text, bold_prefix, section_id):
    """The title of a section heading. It is the bold text after the number ('Description.'); if that is empty, the
    words up to the first full stop."""
    title = bold_prefix[len(section_id):].strip() if bold_prefix.startswith(section_id) else (
        bold_prefix.strip() if not section_id else "")
    if not title:
        title = line_text[len(section_id):].strip()
        title = title.split(". ")[0]
    title = title.strip()
    if len(title.split()) > 18 and ". " in title:
        title = title.split(". ")[0]
    return title.lstrip(". ").rstrip(". ").strip()


def build_sections(edition, pages):
    """Sections in document order. A section: edition, item, item_title, section_id, title, text, start_page,
    end_page, page_map, markers (character offsets of sub-headings), words."""
    vocab = hyphen_vocabulary(pages)
    sections, item_titles, seen_ids = [], {}, Counter()
    current, pending = None, []          # pending: (page, text, is_marker)

    def close():
        nonlocal current, pending
        if current is None:
            return
        built, starts = "", []
        for page, text, is_marker in pending:             # join the lines, noting where each one starts
            joined = join_lines([built, text], vocab) if built else text
            starts.append((page, len(joined) - len(text), is_marker, text))
            built = joined
        page_map, markers = [], []
        for page, start, is_marker, text in starts:
            if not page_map or page_map[-1]["page"] != page:
                page_map.append({"page": page, "start": 0 if not page_map else start, "end": len(built)})
                if len(page_map) > 1:
                    page_map[-2]["end"] = start
            if is_marker:
                markers.append({"offset": start, "marker": text.split()[0]})
        current["breaks"] = list_item_starts([(start, text) for _, start, _, text in starts[1:]])
        current["text"] = built
        current["page_map"] = page_map
        current["markers"] = markers
        current["start_page"] = page_map[0]["page"] if page_map else current["start_page"]
        current["end_page"] = page_map[-1]["page"] if page_map else current["start_page"]
        current["words"] = len(built.split())
        sections.append(current)
        current, pending = None, []

    title_item, raw_titles, title_open = None, {}, False
    for page in pages:
        for line in page["lines"]:
            text, bold = line["text"], line["bold_prefix"]
            item_match = ITEM_HEADING_RE.match(text) if bold else None
            group_match = GROUP_HEADING_RE.match(text) if bold else None
            id_match = SECTION_ID_RE.match(text) if (bold and bold.startswith(text[:6])) else None
            if title_item and bold and text.upper() == text and not SECTION_ID_RE.match(text) and not item_match:
                # the item title wrapped onto a second line ('ITEM 611 PIPE CULVERTS, SEWERS, DRAINS,' / 'AND ...')
                item_titles[title_item] = _item_title(raw_titles[title_item] + " " + text)
                raw_titles[title_item] += " " + text
                title_item = None
                continue
            title_item = None
            if item_match:
                close()
                title_item = item_match.group(1)
                raw_titles[title_item] = item_match.group(2)
                item_titles[title_item] = _item_title(item_match.group(2))
                continue
            if group_match and not id_match:
                close()
                item_titles.setdefault(group_match.group(1), _item_title(group_match.group(2)))
                continue
            if id_match:
                close()
                section_id = f"{id_match.group(1)}.{id_match.group(2)}"
                seen_ids[section_id] += 1
                current = {"edition": edition, "item": id_match.group(1), "section_id": section_id,
                           "title": _heading_title(text, bold, section_id), "start_page": page["page"],
                           "duplicate_index": seen_ids[section_id]}
                pending = [(page["page"], text[len(section_id):].strip() or text, False)]
                rest = text[len(section_id):].strip()
                # a long title can wrap onto a second bold line; it is complete when it ends with a full stop
                title_open = bool(bold[len(section_id):].strip()) and not re.search(r"\.(\s|$)", rest)
                continue
            if current is not None and title_open:
                title_open = False
                first = bold.split()[0] if bold else ""
                if bold and not MARKER_ONLY_RE.match(first) and not SUBHEADING_RE.match(text):
                    current["title"] = _heading_title("", (current["title"] + " " + bold).strip(), "")
                    title_open = not re.search(r"\.(\s|$)", text)
            if current is not None:
                is_marker = bool(SUBHEADING_RE.match(text) and bold and bold.startswith(text.split()[0]))
                pending.append((page["page"], text, is_marker))
    close()
    for s in sections:
        s["item_title"] = item_titles.get(s["item"], "")
    return sections


# ---- sentences (used by ask.py and compare.py) -----------------------------------------------------

TAIL_MARKER_RE = re.compile(r"^(\(?[a-z]|[ivx]{2,4}|\d{1,2})[.)]$")      # 'a.' 'iv.' '12.' at the end of a sentence
LIST_START_RE = re.compile(r"^(\d{1,2}|[A-Z])\.\s+\S")


def list_item_starts(lines):
    """Offsets of the lines that start a list item ('A. ...', '1. ...') in a section. A marker counts only when it
    continues the sequence (1, 2, 3 ... or A, B, C ...), so a wrapped line that merely starts with 'A.' is not taken.
    Used by split_sentences: a list item is a sentence of its own even when it has no full stop."""
    offsets, last_number, last_letter = [], 0, None
    for start, text in lines:
        m = LIST_START_RE.match(text)
        if not m:
            continue
        marker = m.group(1)
        if marker.isdigit():
            if int(marker) == last_number + 1:
                last_number = int(marker)
                offsets.append(start)
        elif (last_letter is None and marker == "A") or (last_letter is not None and ord(marker) == ord(last_letter) + 1):
            last_letter, last_number = marker, 0
            offsets.append(start)
    return offsets


ABBREVIATIONS = {"no", "nos", "sec", "secs", "fig", "figs", "eq", "approx", "min", "max", "vs", "etc", "inc", "co",
                 "dr", "mr", "st", "ft", "in", "lb", "lbs", "oz", "gal", "dia", "sq", "cu", "al", "e.g", "i.e", "u.s"}


def split_sentences(text, breaks=()):
    """[(sentence, start, end)] with offsets into `text`. A boundary is . ! ? followed by a space and a capital
    letter, digit, quote or bracket; but not after a known abbreviation, and not after a lone list marker. Offsets
    in `breaks` (the starts of list items, from list_item_starts) are boundaries too."""
    spans, start = [], 0
    boundaries = {m.end(): m for m in re.finditer(r"[.!?][\"')\]]*\s+(?=[A-Z0-9\"(\[])", text)}
    for b in breaks:
        boundaries.setdefault(b, None)
    for end_at in sorted(boundaries):
        m = boundaries[end_at]
        if m is None:                                   # a list-item start: the sentence so far ends here
            sentence = text[start:end_at].strip()
            if sentence and end_at > start:
                spans.append((sentence, start + (len(text[start:end_at]) - len(text[start:end_at].lstrip())), end_at))
                start = end_at
            continue
        end = m.start() + 1 + len(re.match(r"[\"')\]]*", text[m.start() + 1:]).group(0))
        sentence = text[start:end].strip()
        prev = sentence.split()[-1].lower().rstrip(".!?\"')]") if sentence.split() else ""
        only_marker = len(sentence.split()) == 1 and re.match(r"^([a-z]|\d{1,2})$", prev)
        if prev in ABBREVIATIONS or only_marker:
            continue
        words = sentence.split()
        if len(words) >= 3 and TAIL_MARKER_RE.match(words[-1]) and words[-2][-1] in ".:;!?)":
            # 'Location of all section views. iv.' - 'iv.' is the marker of the NEXT list item, not part of this sentence
            cut = start + len(text[start:end].rstrip()) - len(words[-1])
            spans.append((text[start:cut].strip(), start + (len(text[start:cut]) - len(text[start:cut].lstrip())), cut))
            start = cut
            continue
        spans.append((sentence, start + (len(text[start:end]) - len(text[start:end].lstrip())), end))
        start = m.end()
    tail = text[start:].strip()
    if tail:
        spans.append((tail, start + (len(text[start:]) - len(text[start:].lstrip())), len(text)))
    return spans


# ---- step 3: chunks ---------------------------------------------------------------------------------

def slice_page_map(page_map, start, end):
    """The page_map entries of a section that overlap [start, end), with offsets relative to `start`."""
    out = []
    for entry in page_map:
        lo, hi = max(entry["start"], start), min(entry["end"], end)
        if lo < hi or (start == end and entry["start"] <= start < entry["end"]):
            out.append({"page": entry["page"], "start": lo - start, "end": hi - start})
    if not out and page_map:
        entry = min(page_map, key=lambda e: abs(e["start"] - start))
        out = [{"page": entry["page"], "start": 0, "end": end - start}]
    return out


def page_at(page_map, offset):
    """The page that holds character `offset` of a section/chunk text."""
    best = page_map[0]["page"] if page_map else None
    for entry in page_map:
        if entry["start"] <= offset:
            best = entry["page"]
    return best


def build_chunks(sections, edition):
    """One chunk per section; a section over MAX_CHUNK_WORDS words is split at its sub-headings."""
    chunks = []
    for s in sections:
        text, cuts = s["text"], [0]
        if s["words"] > MAX_CHUNK_WORDS:
            # Cut at a sub-heading when the piece so far plus the next sub-section would pass the limit.
            previous = None
            for offset in [m["offset"] for m in s["markers"] if m["offset"] > 0] + [len(text)]:
                if len(text[cuts[-1]:offset].split()) > MAX_CHUNK_WORDS and previous is not None and previous > cuts[-1]:
                    cuts.append(previous)
                previous = offset
            if len(cuts) > 1 and len(text[cuts[-1]:].split()) < MAX_CHUNK_WORDS * 0.2:
                cuts.pop()                                 # do not leave a tiny last piece
        bounds = cuts + [len(text)]
        for order, (a, b) in enumerate(zip(bounds, bounds[1:])):
            piece = text[a:b].strip()
            lead = len(text[a:b]) - len(text[a:b].lstrip())
            a2 = a + lead
            suffix = "" if s["duplicate_index"] == 1 else f"~{s['duplicate_index']}"
            page_map = slice_page_map(s["page_map"], a2, a2 + len(piece))
            chunks.append({
                "chunk_id": f"{edition}-{s['section_id']}{suffix}-{order}", "edition": edition, "item": s["item"],
                "item_title": s["item_title"], "section_id": s["section_id"], "title": s["title"], "order": order,
                "parts": len(bounds) - 1, "text": piece, "start_page": page_map[0]["page"] if page_map else s["start_page"],
                "end_page": page_map[-1]["page"] if page_map else s["end_page"], "page_map": page_map,
                "breaks": [b - a2 for b in s["breaks"] if a2 <= b < a2 + len(piece)]})
    return chunks


# ---- start-up check against the table of contents --------------------------------------------------

def parse_toc(pages):
    """{item number: page} from the table of contents lines ('Item 513 Structural Steel Members 342' or with dot
    leaders '... 381'). Only the first pages of the file are read."""
    toc = {}
    for page in pages[:10]:
        for line in page["lines"]:
            m = re.match(r"^(?:Item\s+)?(\d{3})\s+(.+?)\s*(?:\.{2,}\s*)?\s(\d{1,3})\s*$", line["text"])
            if m and m.group(1) not in toc:
                toc[m.group(1)] = int(m.group(3))
    return toc


def check_toc_pages(edition, toc_pages_by_item, heading_pages):
    """Stop with a clear error if the detected heading page of a known item differs from its table-of-contents page."""
    problems = []
    for item, toc_page in TOC_PAGES[edition].items():
        detected = heading_pages.get(item)
        if detected != toc_page:
            problems.append(f"item {item}: table of contents says page {toc_page}, detected heading on page {detected}")
        listed = toc_pages_by_item.get(item)
        if listed is not None and listed != toc_page:
            problems.append(f"item {item}: parsed table of contents says page {listed}, expected {toc_page}")
    if problems:
        raise ParseError(f"Page check failed for the {edition} edition: " + "; ".join(problems) +
                         ". The PDF page index no longer equals the table-of-contents page; do not trust the page numbers.")


# ---- independent page check (used by ask.py and the tests) ---------------------------------------------

_RAW_DOCS, _RAW_PAGES = {}, {}


def raw_page_text(edition, page):
    """The text of one PDF page as PyMuPDF returns it (plain get_text, no section parsing), normalised and squeezed.
    Independent of build_sections, so it can confirm a quote the parser located."""
    key = (edition, page)
    if key not in _RAW_PAGES:
        if edition not in _RAW_DOCS:
            _RAW_DOCS[edition] = _open(EDITIONS[edition]["pdf"])
        doc = _RAW_DOCS[edition]
        _RAW_PAGES[key] = squeeze(doc[page - 1].get_text()) if 1 <= page <= len(doc) else ""
    return _RAW_PAGES[key]


def quote_on_page(edition, page, quote, tail_limit=60):
    """Is `quote` on PDF page `page`? The comparison ignores case, spaces, hyphens and punctuation (squeeze). A quote
    that runs over the end of the page counts when its first part is at the end of the page (apart from a footer of
    at most `tail_limit` characters) and the rest is at the start of the next page (after a running header)."""
    wanted = squeeze(quote)
    if len(wanted) < 8:
        return False
    here = raw_page_text(edition, page)
    if wanted in here:
        return True
    following = raw_page_text(edition, page + 1)
    for cut in range(len(wanted) - 8, 2, -1):          # the rest (at least 8 characters) is on the next page
        pos = here.rfind(wanted[:cut])
        if pos >= 0 and len(here) - (pos + cut) <= tail_limit:
            rest = wanted[cut:]
            return rest in following[: len(rest) + tail_limit]
    return False


# ---- running it --------------------------------------------------------------------------------------

def _raw_heading_pages(pdf_path):
    """First page on which each item heading appears, read from the raw PDF text (independent of the section parser)."""
    doc = _open(pdf_path)
    found = {}
    for number, page in enumerate(doc, start=1):
        for line in page.get_text().splitlines():
            line = normalize(line)
            m = ITEM_HEADING_RE.match(line) or GROUP_HEADING_RE.match(line)
            if m and m.group(1) not in found:
                found[m.group(1)] = number
    return found


def parse_edition(edition):
    """Parse one edition from the PDF (no cache). Returns a dict with sections, chunks and a report."""
    info = EDITIONS[edition]
    if not info["pdf"].exists():
        raise ParseError(f"{info['pdf']} is missing. Copy the real PDFs into part1_documents/data/.")
    pages = read_pages(info["pdf"])
    if len(pages) != info["pages"]:
        raise ParseError(f"{info['pdf'].name} has {len(pages)} pages; expected {info['pages']}.")
    check_toc_pages(edition, parse_toc(pages), _raw_heading_pages(info["pdf"]))
    sections = build_sections(edition, pages)
    chunks = build_chunks(sections, edition)
    dropped = Counter()
    for p in pages:
        dropped.update(p["dropped"])
    report = {"pages": len(pages), "sections": len(sections), "chunks": len(chunks), "dropped": dict(dropped),
              "duplicate_section_ids": sorted({s["section_id"] for s in sections if s["duplicate_index"] > 1})}
    return {"version": PARSER_VERSION, "edition": edition, "label": info["label"], "sections": sections,
            "chunks": chunks, "report": report}


def cache_path(edition):
    return CACHE_DIR / f"{edition}.json"


def load_edition(edition, rebuild=False):
    """The parsed edition, from the JSON cache when it is current, otherwise parsed from the PDF and cached."""
    path = cache_path(edition)
    pdf = EDITIONS[edition]["pdf"]
    if path.exists() and not rebuild and path.stat().st_mtime >= pdf.stat().st_mtime:
        data = json.loads(path.read_text(encoding="utf-8"))
        if data.get("version") == PARSER_VERSION:
            return data
    data = parse_edition(edition)
    CACHE_DIR.mkdir(exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return data


def load_index(rebuild=False):
    """Both editions in the shape retrieve.py expects: {'editions': {...}, 'chunks': [...], 'sections': {...}}."""
    parsed = {e: load_edition(e, rebuild) for e in EDITIONS}
    return {"editions": {e: parsed[e]["label"] for e in parsed},
            "chunks": [c for e in parsed for c in parsed[e]["chunks"]],
            "sections": {e: parsed[e]["sections"] for e in parsed},
            "reports": {e: parsed[e]["report"] for e in parsed}}


def main():
    parser = argparse.ArgumentParser(description="Parse the two real PDFs into sections and chunks.")
    parser.add_argument("--rebuild", action="store_true", help="ignore the cache")
    args = parser.parse_args()
    try:
        index = load_index(rebuild=args.rebuild)
    except ParseError as err:
        print(f"Error: {err}", file=sys.stderr)
        return 2
    for edition, report in index["reports"].items():
        print(f"{edition}: {report['pages']} pages, {report['sections']} sections, {report['chunks']} chunks; "
              f"dropped {report['dropped']}; duplicate section ids: {len(report['duplicate_section_ids'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
