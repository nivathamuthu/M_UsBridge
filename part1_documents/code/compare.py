"""compare.py - what changed between the 2019 and the 2023 edition, inside the scope chosen by scope_discovery.py.

Everything is deterministic and offline: no LLM, no network, no random numbers.

The steps (each one is a function below, in this order):
  1. align_sections   Pair every 2019 section with its 2023 counterpart. Section NUMBERS are not used for pairing
                      (the editions were restructured). Pairing is by TITLE similarity first, TEXT similarity second,
                      then split / merged sections are detected by shared sentences. Result: outputs/alignment_log.csv
  2. diff_group       Compare the paired text sentence by sentence. Differences that are only formatting (spaces,
                      hyphenation, case, punctuation, list markers, '1 1/2' vs '1-1/2', 'Item' vs 'ITEM' ...) are
                      ignored. Near-miss rewordings go to outputs/wording_only_review.csv with their similarity score.
  3. run              Group the differences into one row per requirement, weight them (numbers, units, shall/must/may,
                      dates count more) and rank them. Result: outputs/changes.csv (+ changes_detail.csv)

Run from the project folder:
  python part1_documents/code/compare.py
"""

import csv
import re
import sys
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import parse   # noqa: E402
import scope_discovery   # noqa: E402
from parse import OLD, NEW   # noqa: E402

CHANGES_COLUMNS = ["change_id", "change_type", "topic", "old_section", "old_page", "new_section", "new_page", "summary"]
CHANGE_TYPES = ("added", "removed", "changed")
VERIFICATION_CSV = parse.PART1 / "eval" / "other_items_verification.csv"

# ---- thresholds. All of them are JUDGEMENT values, set before looking at any gold question (see the README) ----
ITEM_TITLE_SIM = 0.80      # two Items are 'the same Item' for cross-Item pairing when their titles are this similar
TITLE_SIM = 0.85           # section titles at least this similar count as the same title (phase A of the alignment)
GENERIC_TEXT_SIM = 0.50    # a GENERIC title ('Description', 'Basis of Payment' ...) also needs this much text similarity
TEXT_SIM = 0.60            # phase B: sections with different titles are paired if their text is this similar
REWRITTEN_TEXT_SIM = 0.25  # phase B2: same Item, identical title, at least this much text in common
GENERIC_ITEM_COUNT = 5     # a title that occurs in at least this many different Items is 'generic'
SPLIT_COVER = 0.60         # split/merge: the pieces must hold at least this share of the sentences of the other section
SENTENCE_PAIR_SIM = 0.50   # inside a section, two sentences are 'the same requirement, edited' above this similarity
OPENING_WORDS = 5          # a removed and an added sentence at the same position that share this many opening words are paired
WORDING_SIM = 0.90         # a pair this similar, with the same numbers/units/modal verbs, is a wording-only rewording ...
MAX_WORDING_DIFF_WORDS = 2 # ... but only if at most this many words differ in total (removed + added) and none has a digit
MOVED_SENTENCE_SIM = 0.90  # for split/merge and 'moved' checks, sentences this similar count as the same sentence
SUMMARY_QUOTE_WORDS = 24   # a quote in the summary is shorter than 25 words
CONTEXT_WORDS = 2          # words of context shown around each edit in the summary
MIN_EVIDENCE_CHARS = 40    # an edit shown with fewer characters than this gets more context words
MIN_ROW_TOKENS = 4         # an added/removed sentence shorter than this ('Show:', 'SS 938') is a list fragment, not a requirement
MERGE_GAP = 4              # edits closer than this many words are shown as one edit

GENERIC_FALLBACK = {"description", "general", "materials", "method of measurement", "basis of payment", "reserved"}

# ---- weights (judgement) ----
W_NUMBER, W_MODAL, W_UNIT, W_DATE, W_THRESHOLD, W_WORD, W_XREF = 3.0, 3.0, 2.0, 3.0, 2.0, 1.0, 0.5
MODALS = {"shall", "must", "may", "should", "will"}
THRESHOLD_WORDS = {"not", "no", "never", "only", "except", "unless", "minimum", "maximum", "within", "before",
                   "after", "prior", "until", "least", "most", "exceed", "exceeds", "less", "more", "than"}
UNITS = {"in", "inch", "inches", "ft", "feet", "foot", "yd", "yard", "yards", "mm", "cm", "m", "km", "lb", "lbs",
         "psi", "ksi", "kpa", "mpa", "kg", "gal", "hr", "hrs", "hour", "hours", "min", "minutes", "day", "days",
         "week", "weeks", "mil", "mils", "percent", "%", "\u00b0f", "\u00b0c", "\u00b0", "\u00b5m", "sq", "cu", "ton",
         "tons", "pcf"}
MONTHS = {"january", "february", "march", "april", "june", "july", "august", "september", "october",
          "november", "december"}       # 'may' is a modal verb, so it is not listed as a month
NUMBER_RE = re.compile(r"^\d+(\.\d+)?(/\d+)?(-\d+/\d+)?%?$")
XREF_RE = re.compile(r"^\d{3}\.\d{2}(\.[a-z0-9]+)*$")      # '513.21' or '451.08.b' (keys are lower case)
YEAR_RE = re.compile(r"^(19|20)\d\d$")
TOKEN_RE = re.compile(r"\d+[ -]\d+/\d+|\S+")      # a mixed fraction ('1 1/2' or '1-1/2') is ONE token
MARKER_RE = re.compile(r"^\(?([A-Za-z]|[ivxIVX]{2,4}|\d{1,2})[.)]$")


# ---------------------------------------------------------------------------------------------------
# Comparison keys: two pieces of text that differ only in formatting get the same key.
# ---------------------------------------------------------------------------------------------------

def token_key(token):
    """The formatting-free form of one word: lower case, no outer punctuation, no thousands comma, '1 1/2' as
    '1-1/2', no hyphen between letters, degree/micro signs unified. '' means 'nothing to compare' (dot leaders)."""
    t = token.casefold().replace("\u00ba", "\u00b0").replace("\u03bc", "\u00b5")
    t = t.replace("\u2013", "-").replace("\u2014", "-").replace("\u2010", "-")
    t = re.sub(r"(\d+)\s+(\d+/\d+)", r"\1-\2", t)
    t = re.sub(r"(?<=\d),(?=\d{3}\b)", "", t)
    if re.fullmatch(r"[.\u2026_\-]+", t):
        return ""
    t = t.strip(".,;:()[]\"'*")
    t = re.sub(r"(?<=[a-z])-(?=[a-z])", "", t)
    return t


def tokenize(sentence):
    """[(original_word, key, start, end)] for the words of a sentence that have a key. Offsets are inside `sentence`."""
    tokens = []
    for i, m in enumerate(TOKEN_RE.finditer(sentence)):
        word = m.group(0)
        key = token_key(word)
        if i == 0 and MARKER_RE.match(word):
            key = ""                     # a leading list marker ('A.', '1.') is formatting
        elif re.fullmatch(r"\(([a-z]|\d{1,2})\)", word.lower()):
            key = ""                     # '(a)' '(1)' list markers
        if key:
            tokens.append((word, key, m.start(), m.end()))
    return tokens


def squeeze_key(tokens):
    """One string for a whole sentence; equal strings mean 'same up to formatting'."""
    return re.sub(r"[^0-9a-z/%\u00b0\u00b1\u2264\u2265<>\u00d7.\u00b5]", "", " ".join(k for _, k, _, _ in tokens))


def word_similarity(a_tokens, b_tokens):
    return SequenceMatcher(None, [k for _, k, _, _ in a_tokens], [k for _, k, _, _ in b_tokens], autojunk=False).ratio()


def title_key(title):
    return re.sub(r"[^a-z0-9 ]+", "", title.casefold()).strip()


def title_similarity(a, b):
    return SequenceMatcher(None, title_key(a), title_key(b)).ratio()


def text_tokens(section):
    return [k for _, k, _, _ in tokenize(section["text"])]


def dice(a_tokens, b_tokens):
    """Overlap of the word pairs of two texts (0..1). A cheap similarity used for pairing whole sections."""
    def grams(tokens):
        n = 2 if len(tokens) >= 2 else 1
        return Counter(tuple(tokens[i:i + n]) for i in range(max(len(tokens) - n + 1, 1)))
    a, b = grams(a_tokens), grams(b_tokens)
    if not a or not b:
        return 0.0
    return 2 * sum((a & b).values()) / (sum(a.values()) + sum(b.values()))


# ---------------------------------------------------------------------------------------------------
# Step 1: alignment
# ---------------------------------------------------------------------------------------------------

def generic_titles(index):
    """Section titles that occur in many different Items ('Description', 'Basis of Payment' ...). Found from the data."""
    items_per_title = {}
    for sections in index["sections"].values():
        for s in sections:
            items_per_title.setdefault(title_key(s["title"]), set()).add(s["item"])
    found = {t for t, items in items_per_title.items() if len(items) >= GENERIC_ITEM_COUNT}
    return found | GENERIC_FALLBACK


_ITEM_SIM_CACHE = {}


def item_ok(o, n):
    """Same Item number, or Items whose titles are very alike (an Item that was renumbered)."""
    if o["item"] == n["item"]:
        return True
    pair = (o["item_title"], n["item_title"])
    if pair not in _ITEM_SIM_CACHE:
        _ITEM_SIM_CACHE[pair] = title_similarity(*pair) >= ITEM_TITLE_SIM
    return _ITEM_SIM_CACHE[pair]


_RECORD_CACHE = {}      # id(section) -> its sentence records (sections are never changed while comparing)


def sentence_records(sections):
    """The sentences of a group of sections in reading order: dicts with text, section, offsets and tokens."""
    records = []
    for sec in sections:
        if id(sec) not in _RECORD_CACHE:
            found = []
            for sentence, start, end in parse.split_sentences(sec["text"], sec.get("breaks", ())):
                tokens = tokenize(sentence)
                if tokens:
                    found.append({"text": sentence, "sec": sec, "start": start, "end": end, "tokens": tokens,
                                  "key": squeeze_key(tokens)})
            _RECORD_CACHE[id(sec)] = found
        records.extend(_RECORD_CACHE[id(sec)])
    return records


def align_sections(old_sections, new_sections, generic):
    """List of alignment groups: {'old': [sections], 'new': [sections], 'method': ..., 'title_sim', 'text_sim'}.
    Every section of both lists is in exactly one group (orphans have an empty side)."""
    tok_old = {id(s): text_tokens(s) for s in old_sections}
    tok_new = {id(s): text_tokens(s) for s in new_sections}
    pairs = []
    for o in old_sections:
        for n in new_sections:
            if not item_ok(o, n):
                continue
            pairs.append((title_similarity(o["title"], n["title"]), dice(tok_old[id(o)], tok_new[id(n)]), o, n))
    groups, used = [], set()

    def take(o, n, method, tsim, xsim):
        used.add(id(o))
        used.add(id(n))
        groups.append({"old": [o], "new": [n], "method": method, "title_sim": tsim, "text_sim": xsim})

    # phase A: same title (generic titles also need similar text); best pairs first
    for tsim, xsim, o, n in sorted(pairs, key=lambda p: (-p[0], -p[1], p[2]["section_id"], p[3]["section_id"])):
        if id(o) in used or id(n) in used or tsim < TITLE_SIM:
            continue
        if title_key(o["title"]) in generic and xsim < GENERIC_TEXT_SIM:
            continue
        take(o, n, "title", tsim, xsim)
    # phase B: different titles, similar text
    for tsim, xsim, o, n in sorted(pairs, key=lambda p: (-p[1], p[2]["section_id"], p[3]["section_id"])):
        if id(o) in used or id(n) in used or xsim < TEXT_SIM:
            continue
        take(o, n, "text", tsim, xsim)
    # phase B2: the same Item and the very same title (even a generic one such as 'Materials'), text only a little alike:
    # a section that was rewritten. Reported as a changed section rather than as one removed plus one added.
    for tsim, xsim, o, n in sorted(pairs, key=lambda p: (-p[1], p[2]["section_id"], p[3]["section_id"])):
        if id(o) in used or id(n) in used or o["item"] != n["item"] or tsim < 1.0 or xsim < REWRITTEN_TEXT_SIM:
            continue
        take(o, n, "title+item", tsim, xsim)
    # split / merge: a section whose sentences are found in two or more sections of the other edition
    for one_side, other_side, method in ((old_sections, new_sections, "split"), (new_sections, old_sections, "merged")):
        for sec in one_side:
            if id(sec) in used:
                continue
            recs = sentence_records([sec])
            if len(recs) < 2:
                continue
            owners = []
            for other in other_side:
                if id(other) in used:
                    continue
                if not (item_ok(sec, other) if sec["edition"] == OLD else item_ok(other, sec)):
                    continue
                other_keys = section_key_index(other)
                hit = sum(1 for r in recs if other_keys.has_similar(r["key"]))
                if hit:
                    owners.append((hit, other))
            covered = sum(h for h, _ in owners)
            pieces = [o for h, o in owners if h >= max(1, 0.2 * len(recs))]
            if len(pieces) >= 2 and covered / len(recs) >= SPLIT_COVER:
                pieces.sort(key=lambda s: (s["start_page"], s["section_id"]))
                groups.append({"old": [sec] if method == "split" else pieces,
                               "new": pieces if method == "split" else [sec],
                               "method": method, "title_sim": 0.0, "text_sim": covered / len(recs)})
                used.add(id(sec))
                used.update(id(p) for p in pieces)
    for s in old_sections:
        if id(s) not in used:
            groups.append({"old": [s], "new": [], "method": "orphan", "title_sim": 0.0, "text_sim": 0.0})
    for s in new_sections:
        if id(s) not in used:
            groups.append({"old": [], "new": [s], "method": "orphan", "title_sim": 0.0, "text_sim": 0.0})
    return groups


class KeyIndex:
    """A set of sentence keys that answers 'is a (nearly) identical sentence in here?' quickly."""

    def __init__(self, keys):
        self.exact = set(keys)
        self.by_length = {}
        for k in self.exact:
            self.by_length.setdefault(len(k), []).append(k)

    def has_similar(self, key):
        """Exact match, or a difflib ratio of at least MOVED_SENTENCE_SIM (only same-length-ish keys are tried)."""
        if key in self.exact:
            return True
        if len(key) < 30:
            return False
        slack = int(0.1 * len(key)) + 1
        for length in range(len(key) - slack, len(key) + slack + 1):
            for other in self.by_length.get(length, ()):
                m = SequenceMatcher(None, key, other, autojunk=False)
                if m.real_quick_ratio() >= MOVED_SENTENCE_SIM and m.quick_ratio() >= MOVED_SENTENCE_SIM \
                        and m.ratio() >= MOVED_SENTENCE_SIM:
                    return True
        return False


_SECTION_INDEX_CACHE = {}


def section_key_index(section):
    if id(section) not in _SECTION_INDEX_CACHE:
        _SECTION_INDEX_CACHE[id(section)] = KeyIndex(r["key"] for r in sentence_records([section]))
    return _SECTION_INDEX_CACHE[id(section)]


# ---------------------------------------------------------------------------------------------------
# Step 2: sentence-level diff of one aligned group
# ---------------------------------------------------------------------------------------------------

def token_weight(key):
    if key in MODALS:
        return W_MODAL
    if XREF_RE.match(key):
        return W_XREF
    if YEAR_RE.match(key) or key in MONTHS:
        return W_DATE
    if NUMBER_RE.match(key):
        return W_NUMBER
    if key in UNITS or "\u00b0" in key:
        return W_UNIT
    if key in THRESHOLD_WORDS:
        return W_THRESHOLD
    return W_WORD


def requirement_tokens(tokens):
    """The tokens that carry a requirement: numbers, units, modal verbs, thresholds, dates, section references."""
    return Counter(k for _, k, _, _ in tokens if token_weight(k) != W_WORD)


def quote(text):
    """Verbatim text, at most SUMMARY_QUOTE_WORDS words (shortened with ' ...' when longer)."""
    words = text.split()
    if len(words) <= SUMMARY_QUOTE_WORDS:
        return " ".join(words)
    return " ".join(words[:SUMMARY_QUOTE_WORDS]) + " ..."


def clip(text):
    """The first SUMMARY_QUOTE_WORDS words of `text`, verbatim, with no ellipsis (used as evidence that can be checked)."""
    return " ".join(text.split()[:SUMMARY_QUOTE_WORDS])


def edit_hunks(old_tokens, new_tokens):
    """Word-level edits between two sentences, close edits merged: [(i1, i2, j1, j2)] in token indexes."""
    ops = SequenceMatcher(None, [k for _, k, _, _ in old_tokens], [k for _, k, _, _ in new_tokens],
                          autojunk=False).get_opcodes()
    hunks = []
    for tag, i1, i2, j1, j2 in ops:
        if tag == "equal":
            continue
        if hunks and i1 - hunks[-1][1] <= MERGE_GAP:
            hunks[-1] = (hunks[-1][0], i2, hunks[-1][2], j2)
        else:
            hunks.append((i1, i2, j1, j2))
    return hunks


def differing_words(old_tokens, new_tokens):
    """The words that were removed or added between two sentences (formatting-free keys)."""
    old_keys, new_keys = [k for _, k, _, _ in old_tokens], [k for _, k, _, _ in new_tokens]
    words = []
    for tag, i1, i2, j1, j2 in SequenceMatcher(None, old_keys, new_keys, autojunk=False).get_opcodes():
        if tag != "equal":
            words += old_keys[i1:i2] + new_keys[j1:j2]
    return words


def hunk_span(tokens, a, b):
    """(lo, hi): the token range of the edit tokens[a:b] with CONTEXT_WORDS of context each side. The context grows
    when the text would be under MIN_EVIDENCE_CHARS characters, so that it can be found on a page."""
    context = CONTEXT_WORDS
    while True:
        lo, hi = max(a - context, 0), min(b + context, len(tokens))
        if lo >= hi:
            return lo, hi
        if tokens[hi - 1][3] - tokens[lo][2] >= MIN_EVIDENCE_CHARS or (lo == 0 and hi == len(tokens)):
            return lo, hi
        context += 1


def hunk_text(sentence, tokens, a, b):
    """The verbatim text of the edit tokens[a:b] with its context ('' if the sentence has no tokens there)."""
    lo, hi = hunk_span(tokens, a, b)
    return sentence[tokens[lo][2]:tokens[hi - 1][3]] if lo < hi else ""


def sentence_evidence(rec):
    """The first words of a sentence, verbatim, starting at its first word (a leading list marker is skipped)."""
    return clip(rec["text"][rec["tokens"][0][2]:])


def pair_summary(old_rec, new_rec):
    """(summary, weight, old_start_token, new_start_token, old_evidence, new_evidence) for two edited sentences.
    The evidence is the verbatim text (context included) of the first edit on each side; it starts at the token
    whose page is cited."""
    hunks = edit_hunks(old_rec["tokens"], new_rec["tokens"])
    parts, weight = [], 0.0
    for i1, i2, j1, j2 in hunks[:3]:
        parts.append(f"'{quote(hunk_text(old_rec['text'], old_rec['tokens'], i1, i2))}' -> "
                     f"'{quote(hunk_text(new_rec['text'], new_rec['tokens'], j1, j2))}'")
    for i1, i2, j1, j2 in hunks:
        weight += sum(token_weight(k) for _, k, _, _ in old_rec["tokens"][i1:i2])
        weight += sum(token_weight(k) for _, k, _, _ in new_rec["tokens"][j1:j2])
    summary = "Changed: " + "; ".join(parts) + (f" (+{len(hunks) - 3} more edits)" if len(hunks) > 3 else "")
    i1, i2, j1, j2 = hunks[0]
    old_ev = clip(hunk_text(old_rec["text"], old_rec["tokens"], i1, i2))
    new_ev = clip(hunk_text(new_rec["text"], new_rec["tokens"], j1, j2))
    return summary, weight, hunk_span(old_rec["tokens"], i1, i2)[0], hunk_span(new_rec["tokens"], j1, j2)[0], old_ev, new_ev


def page_of(rec, token_index):
    """The PDF page on which token number `token_index` of a sentence record sits."""
    tokens = rec["tokens"]
    index = min(max(token_index, 0), len(tokens) - 1)
    return parse.page_at(rec["sec"]["page_map"], rec["start"] + tokens[index][2])


def topic_of(sec, generic):
    title = sec["title"].rstrip(".")
    if title_key(title) in generic:
        return f"{sec['item_title']} - {title}"
    return title


def is_row_candidate(rec, other_keys):
    """True for a sentence that would get a row of its own: long enough, and not found elsewhere in the other edition."""
    return len(rec["tokens"]) >= MIN_ROW_TOKENS and not other_keys.has_similar(rec["key"])


def same_opening(old_rec, new_rec, words=OPENING_WORDS):
    """The first `words` words (formatting-free keys) are the same, and both sentences have that many words."""
    old_open = [k for _, k, _, _ in old_rec["tokens"][:words]]
    new_open = [k for _, k, _, _ in new_rec["tokens"][:words]]
    return len(old_open) == words and old_open == new_open


def pair_by_position_and_opening(blocks, old_all_keys, new_all_keys, stats):
    """Rule 1. Inside one differing stretch, a removed sentence and an added sentence at the SAME POSITION that start with
    the same words are one edited sentence, however little else they share (sentence similarity alone missed them)."""
    for block in blocks:
        for position, item in enumerate(block["paired"]):
            old_rec, new_rec = item[0], item[1]
            if new_rec is not None or position >= len(block["news"]) or position in block["used_new"]:
                continue
            candidate = block["news"][position]
            if (is_row_candidate(old_rec, new_all_keys) and is_row_candidate(candidate, old_all_keys)
                    and same_opening(old_rec, candidate)):
                item[1], item[2] = candidate, word_similarity(old_rec["tokens"], candidate["tokens"])
                block["used_new"].add(position)
                stats["paired_same_position_and_opening"] += 1


def pair_the_only_removed_and_added(blocks, group, old_all_keys, new_all_keys, stats):
    """Rule 2. A section pair left with exactly ONE removed and ONE added sentence (after rule 1): they are one edit."""
    if len(group["old"]) != 1 or len(group["new"]) != 1:
        return
    removed = [(item, block) for block in blocks for item in block["paired"]
               if item[1] is None and is_row_candidate(item[0], new_all_keys)]
    added = [(position, block) for block in blocks for position, rec in enumerate(block["news"])
             if position not in block["used_new"] and is_row_candidate(rec, old_all_keys)]
    if len(removed) == 1 and len(added) == 1:
        (item, _), (position, block) = removed[0], added[0]
        rec = block["news"][position]
        item[1], item[2] = rec, word_similarity(item[0]["tokens"], rec["tokens"])
        block["used_new"].add(position)
        stats["paired_only_removed_and_added"] += 1


def diff_group(group, generic, old_all_keys, new_all_keys, stats, wording_rows):
    """Rows (dicts) for one aligned group. Rows are not yet ranked or numbered."""
    old_recs, new_recs = sentence_records(group["old"]), sentence_records(group["new"])
    rows = []
    if group["method"] == "orphan":
        sec = (group["old"] or group["new"])[0]
        recs = old_recs or new_recs
        keys_other = new_all_keys if group["old"] else old_all_keys
        moved = [r for r in recs if keys_other.has_similar(r["key"])]
        if recs and len(moved) / len(recs) >= 0.8:
            stats["orphan_moved"] += 1
            group["method"] = "moved"
            group["notes"] = "content found elsewhere in the other edition; not reported"
            return rows
        first_words = quote(" ".join(r["text"] for r in recs)) if recs else quote(sec["text"])
        weight = sum(token_weight(k) for r in recs for _, k, _, _ in r["tokens"])
        added = bool(group["new"])
        rows.append({"change_type": "added" if added else "removed", "topic": topic_of(sec, generic),
                     "old_section": "" if added else sec["section_id"], "old_page": "" if added else sec["start_page"],
                     "new_section": sec["section_id"] if added else "", "new_page": sec["start_page"] if added else "",
                     "summary": ("Added section: '" if added else "Removed section: '") + first_words + "'",
                     "weight": weight, "old_text": "" if added else sec["text"],
                     "new_text": sec["text"] if added else "", "method": "section",
                     "old_evidence": "" if added else clip(sec["text"]), "new_evidence": clip(sec["text"]) if added else ""})
        return rows

    old_keys, new_keys = [r["key"] for r in old_recs], [r["key"] for r in new_recs]
    if old_keys == new_keys:
        same = [r["text"] for r in old_recs] == [r["text"] for r in new_recs]
        stats["identical_text" if same else "formatting_only"] += 1
        return rows
    blocks = []                                           # the differing stretches of this section pair
    for tag, i1, i2, j1, j2 in SequenceMatcher(None, old_keys, new_keys, autojunk=False).get_opcodes():
        if tag == "equal":
            stats["sentences_equal"] += i2 - i1
            continue
        olds, news = old_recs[i1:i2], new_recs[j1:j2]
        paired, used_new = [], set()
        for o in olds:                                    # pair each old sentence with its most similar new one
            best = max(((word_similarity(o["tokens"], n["tokens"]), j) for j, n in enumerate(news)
                        if j not in used_new), default=(0, None))
            if best[1] is not None and best[0] >= SENTENCE_PAIR_SIM:
                used_new.add(best[1])
                paired.append([o, news[best[1]], best[0]])
            else:
                paired.append([o, None, 0.0])
        blocks.append({"i1": i1, "olds": olds, "news": news, "paired": paired, "used_new": used_new})
    pair_by_position_and_opening(blocks, old_all_keys, new_all_keys, stats)
    pair_the_only_removed_and_added(blocks, group, old_all_keys, new_all_keys, stats)
    for block in blocks:
        i1, olds, news, paired, used_new = (block["i1"], block["olds"], block["news"], block["paired"],
                                            block["used_new"])
        # A "run" is removed (or added) sentences that follow each other with no matched sentence between them: one
        # block of text that was removed (or added). Rows of one run are merged into one row by merge_runs().
        run_no, removed_run, added_run = 0, None, None
        for o, n, sim in paired:
            if n is None:
                if len(o["tokens"]) < MIN_ROW_TOKENS:
                    stats["fragments_ignored"] += 1
                elif new_all_keys.has_similar(o["key"]):
                    stats["sentence_moved"] += 1
                    removed_run = None                    # a moved sentence ends the run
                else:
                    if removed_run is None:
                        removed_run, run_no = (id(group), i1, "removed", run_no), run_no + 1
                    row = _sentence_row("Removed sentence", o, None, generic)
                    row["run"] = removed_run
                    rows.append(row)
                continue
            removed_run = None                            # a matched pair ends the run of removed sentences
            wording = {"old_section": o["sec"]["section_id"], "old_page": page_of(o, 0),
                       "new_section": n["sec"]["section_id"], "new_page": page_of(n, 0),
                       "similarity": f"{sim:.3f}", "old_text": o["text"], "new_text": n["text"]}
            changed_words = differing_words(o["tokens"], n["tokens"])
            if (requirement_tokens(o["tokens"]) == requirement_tokens(n["tokens"]) and sim >= WORDING_SIM
                    and len(changed_words) <= MAX_WORDING_DIFF_WORDS
                    and not any(any(c.isdigit() for c in w) for w in changed_words)):
                stats["wording_only"] += 1
                wording_rows.append(dict(wording, reason="same numbers, units and modal verbs; at most 2 words differ"))
                continue
            if [k for _, k, _, _ in o["tokens"] if not XREF_RE.match(k)] == \
                    [k for _, k, _, _ in n["tokens"] if not XREF_RE.match(k)]:
                stats["cross_reference_only"] += 1
                wording_rows.append(dict(wording, reason="only a section cross-reference differs"))
                continue
            summary, weight, ti, tj, old_ev, new_ev = pair_summary(o, n)
            rows.append({"change_type": "changed", "topic": topic_of(o["sec"], generic),
                         "old_section": o["sec"]["section_id"], "old_page": page_of(o, ti),
                         "new_section": n["sec"]["section_id"], "new_page": page_of(n, tj),
                         "summary": summary, "weight": weight, "old_text": o["text"], "new_text": n["text"],
                         "old_evidence": old_ev, "new_evidence": new_ev, "method": "sentence"})
        for j, n in enumerate(news):
            if j in used_new:
                added_run = None                          # a matched pair ends the run of added sentences
                continue
            if len(n["tokens"]) < MIN_ROW_TOKENS:
                stats["fragments_ignored"] += 1
                continue
            if old_all_keys.has_similar(n["key"]):
                stats["sentence_moved"] += 1
                added_run = None                          # a moved sentence ends the run
                continue
            anchor = old_recs[i1 - 1] if i1 > 0 else (old_recs[i1] if i1 < len(old_recs) else None)
            if added_run is None:
                added_run, run_no = (id(group), i1, "added", run_no), run_no + 1
            row = _sentence_row("Added sentence", None, n, generic, anchor)
            row["run"] = added_run
            rows.append(row)
    return rows


def _sentence_row(prefix, old, new, generic, anchor=None):
    """A row for a sentence that exists in only one edition (inside a section that exists in both)."""
    rec = old or new
    weight = sum(token_weight(k) for _, k, _, _ in rec["tokens"])
    row = {"change_type": "changed", "topic": topic_of(rec["sec"], generic), "weight": weight,
           "summary": f"{prefix}: '{quote(rec['text'])}'", "method": "sentence",
           "old_text": old["text"] if old else "", "new_text": new["text"] if new else "",
           "old_evidence": sentence_evidence(old) if old else "", "new_evidence": sentence_evidence(new) if new else ""}
    if old:
        row.update(old_section=old["sec"]["section_id"], old_page=page_of(old, 0), new_section="", new_page="")
    else:
        row.update(new_section=new["sec"]["section_id"], new_page=page_of(new, 0), old_section="", old_page="")
        if anchor:       # where the sentence was added: the sentence just before it in the old edition
            row.update(old_section=anchor["sec"]["section_id"], old_page=page_of(anchor, len(anchor["tokens"]) - 1))
    return row


# ---------------------------------------------------------------------------------------------------
# Step 3: run everything and write the files
# ---------------------------------------------------------------------------------------------------

def merge_runs(rows, stats):
    """One row per run of removed (or added) sentences of one section: the fragments of one block become one row.

    The merged row keeps the first sentence's section, page and evidence (so it is checked against the PDF exactly
    like any other row); its old_text/new_text holds every sentence of the block; its summary says how many
    sentences and which pages."""
    out, runs = [], {}
    for row in rows:
        key = row.pop("run", None)
        if key is None:
            out.append(row)
            continue
        side = "old" if key[2] == "removed" else "new"
        full_key = key + (row[f"{side}_section"],)
        if full_key in runs:
            runs[full_key].append(row)
        else:
            runs[full_key] = [row]
            out.append(runs[full_key])           # placeholder, replaced below (keeps the reading order)
    merged = []
    for item in out:
        if not isinstance(item, list):
            merged.append(item)
            continue
        if len(item) == 1:
            merged.append(item[0])
            continue
        first, last = item[0], item[-1]
        side, word = ("old", "Removed") if first["summary"].startswith("Removed") else ("new", "Added")
        pages = (f"PDF page {first[side + '_page']}" if first[side + "_page"] == last[side + "_page"]
                 else f"PDF pages {first[side + '_page']}-{last[side + '_page']}")
        first_quote = first["summary"].split(": ", 1)[1]
        row = dict(first)
        row["summary"] = f"{word} block of {len(item)} sentences ({pages}): {first_quote}"
        row["weight"] = sum(r["weight"] for r in item)
        row[side + "_text"] = " ".join(r[side + "_text"] for r in item)
        stats["fragments_merged"] += len(item) - 1
        merged.append(row)
    return merged


def item_of(row, old_by_id, new_by_id):
    """The Item number a row belongs to: the Item of its 2023 section, or of its 2019 section if it has no 2023 one."""
    if row["new_section"]:
        return new_by_id[row["new_section"]]["item"]
    return old_by_id[row["old_section"]]["item"]


def rank_and_number(rows, prefix):
    rows.sort(key=lambda r: (-r["weight"], str(r["new_section"] or r["old_section"]), r["summary"]))
    for i, r in enumerate(rows, start=1):
        r["change_id"] = f"{prefix}{i:03d}"
    return rows


def load_other_verification(path=None):
    """{other_id: audit row} from eval/other_items_verification.csv, or {} if absent."""
    path = Path(path) if path is not None else VERIFICATION_CSV
    if not path.exists():
        return {}
    with open(path, encoding="utf-8", newline="") as f:
        return {row["other_id"]: row for row in csv.DictReader(f)}


def curate_verified_other_rows(other_rows, verification_path=VERIFICATION_CSV):
    """Keep ONLY rows verified as meaningful changes in other_items_verification.csv, preserving audit trace."""
    audit = load_other_verification(verification_path)
    if not audit:
        return []
    kept = []
    for row in other_rows:
        rec = audit.get(row["change_id"])
        if not rec or rec["verdict"] != "KEEP":
            continue
        merged_row = dict(row)
        merged_row["source_id"] = row["change_id"]
        # O008 had a broken trailing 6-word fragment from 2019 duplicate 'Nos.' line; clean the merged copy in changes.csv
        # while keeping changes_other_items.csv intact as the raw supplementary audit file.
        if row["change_id"] == "O008" and merged_row.get("old_text", "").endswith(" Splice Nos. 14 and 18 (Nos."):
            merged_row["old_text"] = merged_row["old_text"].removesuffix(" Splice Nos. 14 and 18 (Nos.")
            merged_row["summary"] = merged_row["summary"].replace("Removed block of 6 sentences", "Removed block of 5 sentences")
        kept.append(merged_row)
    return kept


def run(index=None, verification_path=VERIFICATION_CSV):
    """Returns a dict with the rows, alignment groups, wording rows and counts.

    Sections of all compared Items are aligned and compared (so that text moved between Items is still seen).
    `steel_rows` (33 preserved STEEL_SCOPE rows, C001-C033) + verified meaningful `other_rows` (curated via
    other_items_verification.csv, numbered C034+) form `rows` (changes.csv). All 226 uncurated non-steel rows remain
    in `other_rows` (changes_other_items.csv, O001-O226) as a supplementary audit file."""
    index = index or parse.load_index()
    scope = scope_discovery.choose_scope(index)[0]
    old_all = [s for s in index["sections"][OLD] if scope_discovery.in_scope(s, scope)]
    new_all = [s for s in index["sections"][NEW] if scope_discovery.in_scope(s, scope)]
    generic = generic_titles(index)
    groups = align_sections(old_all, new_all, generic)
    old_keys = KeyIndex(r["key"] for r in sentence_records(old_all))
    new_keys = KeyIndex(r["key"] for r in sentence_records(new_all))
    stats, wording_rows, all_rows = Counter(), [], []
    for g in groups:
        g.setdefault("notes", "")
        all_rows.extend(diff_group(g, generic, old_keys, new_keys, stats, wording_rows))
    stats["rows_before_merge"] = len(all_rows)
    all_rows = merge_runs(all_rows, stats)
    old_by_id = {s["section_id"]: s for s in old_all}
    new_by_id = {s["section_id"]: s for s in new_all}
    steel_old = {sid for sid, s in old_by_id.items() if scope_discovery.in_steel_scope(s)}
    steel_new = {sid for sid, s in new_by_id.items() if scope_discovery.in_steel_scope(s)}
    steel_rows, other_rows = [], []
    for r in all_rows:
        old_in, new_in = r["old_section"] in steel_old, r["new_section"] in steel_new
        r["item"] = item_of(r, old_by_id, new_by_id)
        if old_in != new_in and r["old_section"] and r["new_section"]:
            stats["rows_crossing_the_scope_edge"] += 1      # one side inside STEEL_SCOPE, the other outside
        (steel_rows if (old_in or new_in) else other_rows).append(r)
    rank_and_number(steel_rows, "C")
    rank_and_number(other_rows, "O")
    verified_other = curate_verified_other_rows(other_rows, verification_path)
    for idx, row in enumerate(verified_other, start=len(steel_rows) + 1):
        row["change_id"] = f"C{idx:03d}"
    rows = steel_rows + verified_other
    return {"rows": rows, "steel_rows": steel_rows, "verified_other_rows": verified_other,
            "other_rows": other_rows, "groups": groups, "wording": wording_rows, "stats": stats,
            "scope": scope, "old_sections": old_all, "new_sections": new_all}


def write_csv(path, columns, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def read_changes(path=None):
    path = path or parse.OUT_DIR / "changes.csv"
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def read_details(path=None):
    """changes_detail.csv as {change_id: row}."""
    path = path or parse.OUT_DIR / "changes_detail.csv"
    with open(path, encoding="utf-8", newline="") as f:
        return {row["change_id"]: row for row in csv.DictReader(f)}


def read_other_changes():
    """changes_other_items.csv (every compared Item outside STEEL_SCOPE)."""
    return read_changes(parse.OUT_DIR / "changes_other_items.csv")


def read_other_details():
    return read_details(parse.OUT_DIR / "changes_other_items_detail.csv")


def write_outputs(result, out_dir=None):
    out = out_dir or parse.OUT_DIR
    out.mkdir(exist_ok=True)
    for csv_name, detail_name, rows in (("changes.csv", "changes_detail.csv", result["rows"]),
                                        ("changes_other_items.csv", "changes_other_items_detail.csv",
                                         result["other_rows"])):
        write_csv(out / csv_name, CHANGES_COLUMNS, rows)
        write_csv(out / detail_name,
                  ["change_id", "weight", "method", "old_section", "old_page", "new_section", "new_page",
                   "old_evidence", "new_evidence", "old_text", "new_text"],
                  [dict(r, weight=f"{r['weight']:.1f}") for r in rows])
    write_csv(out / "wording_only_review.csv",
              ["old_section", "old_page", "new_section", "new_page", "similarity", "reason", "old_text", "new_text"],
              sorted(result["wording"], key=lambda r: (float(r["similarity"]), r["old_section"])))
    log = []
    ordered = sorted(result["groups"], key=lambda g: ((g["old"] or g["new"])[0]["item"],
                                                      (g["old"] or g["new"])[0]["section_id"], g["method"]))
    for n, g in enumerate(ordered, start=1):
        log.append({"align_id": f"A{n:04d}", "method": g["method"],
                    "old_sections": ";".join(s["section_id"] for s in g["old"]),
                    "old_titles": " | ".join(s["title"] for s in g["old"]),
                    "old_pages": ";".join(str(s["start_page"]) for s in g["old"]),
                    "new_sections": ";".join(s["section_id"] for s in g["new"]),
                    "new_titles": " | ".join(s["title"] for s in g["new"]),
                    "new_pages": ";".join(str(s["start_page"]) for s in g["new"]),
                    "title_similarity": f"{g['title_sim']:.3f}", "text_similarity": f"{g['text_sim']:.3f}",
                    "notes": g.get("notes", "")})
    write_csv(out / "alignment_log.csv",
              ["align_id", "method", "old_sections", "old_titles", "old_pages", "new_sections", "new_titles",
               "new_pages", "title_similarity", "text_similarity", "notes"], log)
    (out / "compare_summary.md").write_text(render_summary(result), encoding="utf-8")


def counts(result):
    """The numbers quoted in the README and the final report."""
    methods = Counter(g["method"] for g in result["groups"])
    types = Counter(r["change_type"] for r in result["rows"])
    kinds = Counter(sentence_kind(r) for r in result["rows"] if r["method"] == "sentence")
    steel_n = len(result.get("steel_rows", result["rows"]))
    merged_other_n = len(result.get("verified_other_rows", []))
    excluded_n = len(result["other_rows"]) - merged_other_n
    return {"sections_old": len(result["old_sections"]), "sections_new": len(result["new_sections"]),
            "aligned_pairs": sum(1 for g in result["groups"] if g["old"] and g["new"]), "methods": dict(methods),
            "rows": len(result["rows"]), "steel_rows": steel_n, "merged_other_rows": merged_other_n,
            "excluded_other_rows": excluded_n, "types": dict(types), "sentence_kinds": dict(kinds),
            "other_rows": len(result["other_rows"]),
            "other_types": dict(Counter(r["change_type"] for r in result["other_rows"])),
            "rows_per_item": dict(sorted(Counter(r["item"] for r in result["rows"]).items())),
            "other_rows_per_item": dict(sorted(Counter(r["item"] for r in result["other_rows"]).items())),
            "wording_only_rows": len(result["wording"]), "stats": dict(result["stats"])}


def sentence_kind(row):
    """Removed sentence / Added sentence / Removed block / Added block / Changed (a merged block says how many sentences)."""
    return " ".join(row["summary"].split(" of ")[0].split(":")[0].split()[:2]) if " block of " in row["summary"] else row["summary"].split(":")[0]


def render_summary(result):
    c = counts(result)
    return "\n".join(["# Comparison summary (generated by compare.py)", "",
                      f"- Items in scope: {', '.join(result['scope'])}",
                      f"- Sections compared: {c['sections_old']} (2019 edition), {c['sections_new']} (2023 edition)",
                      f"- Aligned groups (an old and a new side): {c['aligned_pairs']}",
                      f"- Alignment methods: {c['methods']}",
                      f"- Rows in changes.csv (verified meaningful changes): {c['rows']} "
                      f"({c['steel_rows']} preserved STEEL_SCOPE C001-C033 + {c['merged_other_rows']} verified other-Item changes); "
                      f"{c['types']}; per Item {c['rows_per_item']}",
                      f"- Rows in changes_other_items.csv (supplementary audit file): {c['other_rows']} {c['other_types']}; "
                      f"per Item {c['other_rows_per_item']} ({c['merged_other_rows']} verified & merged into changes.csv; "
                      f"{c['excluded_other_rows']} excluded per eval/other_items_verification.csv)",
                      f"- Of the 'changed' rows: {c['sentence_kinds']}",
                      f"- Rows in wording_only_review.csv: {c['wording_only_rows']}",
                      f"- Other counters: {c['stats']}", ""])


def main():
    result = run()
    write_outputs(result)
    c = counts(result)
    print("Items in scope:", ", ".join(result["scope"]))
    for key, value in c.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()
