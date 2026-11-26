"""ask.py - answer a question from the 2023 edition by QUOTING it. Offline, deterministic, no LLM, no network.

How an answer is made (each step is one function below):
  1. retrieve.py finds the best chunks with BM25 (keyword ranking).
  2. select_sentences() scores every sentence of those chunks with the same BM25 idea and keeps the best ones.
  3. verify_quote() checks every selected sentence: (a) it is word-for-word inside the chunk it was taken from,
     (b) its page is found by locating it in the chunk's per-page text, (c) the same words are found by an
     independent re-read of that PDF page. A sentence that fails any check is dropped.
  4. Three guards decide whether to answer at all:
       * the best chunk must reach ABSTAIN_SCORE (raw BM25), and
       * the quotes that survived must cover at least MIN_COVERAGE of the question's distinctive words
         (a synonym counts as the word) - a near-miss question that shares only a word or two is refused, and
       * the question must not contain a word (or synonym) that the edition never uses (unknown_words()).
     If any guard fails, or nothing verified, the answer is exactly: Not found in the provided documents.

The two thresholds are judgement values chosen from the three required questions and three absent topics. The third
guard was added AFTER the first gold-set scoring, so the abstention numbers in
outputs/evaluation.md are not a held-out test (see the README).

Which guard really refuses the Pratt truss question? Measured in evaluate.py (section "Which guard refuses the Pratt
truss question"): the best chunk scores 7.84 against 8.0, so the score guard also refuses it, but by only 0.16. With the
unknown-word guard and the score guard both switched off, the coverage guard (75%) lets the question through. So the
unknown-word guard ("pratt" never occurs) is the guard to rely on, not the score margin.

Scope: scope="steel" (the default for Questions 1 and 2 in generate_answers.py) returns only chunks of STEEL_SCOPE
(Items 513, 514 and the steel/weld/bolt sections of Item 711, scope_discovery.in_steel_scope). BM25 scores are still
computed over the whole edition, so the thresholds above mean the same thing in both scopes. scope="all" searches
the whole book.

Run from the project folder:
  python part1_documents/code/ask.py "What are the requirements for welding or weld inspection?"
"""

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import parse   # noqa: E402
import retrieve   # noqa: E402

NOT_FOUND = "Not found in the provided documents."

ABSTAIN_SCORE = 8.0          # best chunk must score at least this (raw BM25). Probes: required questions 19-27, absent topics <= 6.2
MIN_COVERAGE = 0.75          # quotes must cover at least this share of the question's distinctive words
TOP_CHUNKS = 8               # chunks looked at (scope "all")
CHUNK_SCORE_RATIO = 0.5      # only chunks scoring at least this share of the best chunk's score are used (scope "all")
MAX_QUOTES = 10              # sentences quoted at most
PER_CHUNK = 2                # sentences taken from one chunk at most
MAX_LEAD = 6                 # heading-lead sentences at most (scope "steel" only)
# The steel scope holds a small part of the book, so "the best 8 chunks" is a much stricter cut there than in the
# whole book (in the whole book 8 chunks are the top 0.3 %). For scope "steel" a wider pool is read and the opening
# sentence of every section whose title matches the question is also quoted. Per scope:
# (chunks looked at, share of the best chunk's score, heading-lead sentences, max quotes). The steel values were chosen after
# seeing that 513.06 (shop drawings) ranked 20th of the steel chunks for Question 2; judgement values, NOT held-out.
SCOPE_LIMITS = {"all": (TOP_CHUNKS, CHUNK_SCORE_RATIO, False, MAX_QUOTES),
                "steel": (25, 0.35, True, 18)}
MIN_SENTENCE_WORDS = 6
HEADING_RE = re.compile(r"^([A-Z]|\d{1,2})\.\s[^.]{1,80}\.$")     # 'A. Radiographic Inspection of Welds.' is a heading, not a requirement
MAX_SENTENCE_WORDS = 70      # longer 'sentences' are flattened tables or run-on lists; they are not quoted
SENTENCE_SCORE_RATIO = 0.3   # a sentence must score at least this share of the best sentence's score
GROUP_BONUS = 0.5            # +50% of the score for each extra distinct question word a sentence covers
K1, B = 1.5, 0.75            # the usual BM25 constants


LIST_ITEM_RE = re.compile(r"^(\(?[A-Za-z]|\d{1,2})[.)]\s|^\[")      # 'C. Gas metal-arc welding', '4. Verify ...', '[4] ...'
MIN_LEAD_WORDS = 8


def is_lead_sentence(sentence, title):
    """May this sentence be quoted as the opening sentence of a section whose title matches the question? It must be a
    real sentence: at least MIN_LEAD_WORDS words, not a list item or table fragment, and not a repeat of the title."""
    return (len(sentence.split()) >= MIN_LEAD_WORDS and not LIST_ITEM_RE.match(sentence)
            and sentence.rstrip(".").casefold() != title.rstrip(".").casefold())


def sentence_candidates(chunk):
    """[(sentence, offset_in_chunk)] of the quotable sentences of a chunk."""
    found = []
    for sentence, start, _ in parse.split_sentences(chunk["text"], chunk.get("breaks", ())):
        words = len(sentence.split())
        if MIN_SENTENCE_WORDS <= words <= MAX_SENTENCE_WORDS and not HEADING_RE.match(sentence):
            found.append((sentence, start))
    return found


def select_sentences(question, results, retriever, max_quotes=MAX_QUOTES, chunk_ratio=CHUNK_SCORE_RATIO,
                     heading_lead=False):
    """Pick the best sentences from the retrieved chunks. Returns a list of dicts (sentence, chunk, offset, score)."""
    top_score = results[0][0]
    query = set(retrieve.expand_tokens(retrieve.tokenize(question)))
    groups = retrieve.term_groups(question)
    pool = []
    for score, chunk in results:
        if score < chunk_ratio * top_score:
            continue
        for sentence, offset in sentence_candidates(chunk):
            pool.append({"sentence": sentence, "chunk": chunk, "offset": offset, "chunk_score": score,
                         "tokens": retrieve.tokenize(sentence)})
    if not pool:
        return []
    average = sum(len(p["tokens"]) for p in pool) / len(pool) or 1.0
    for p in pool:                       # BM25 at sentence level, using the chunk-level idf
        total = 0.0
        for term in query:
            tf = p["tokens"].count(term)
            if tf:
                total += retriever.idf(term) * tf * (K1 + 1) / (tf + K1 * (1 - B + B * len(p["tokens"]) / average))
        # a sentence that covers more of the question's distinct words (a synonym counts as the word) ranks higher
        covered = sum(1 for g in groups if g & set(p["tokens"]))
        p["score"] = total * (1 + GROUP_BONUS * max(covered - 1, 0))
    pool = [p for p in pool if p["score"] > 0]
    if not pool:
        return []
    pool.sort(key=lambda p: (-p["score"], p["chunk"]["chunk_id"], p["offset"]))
    best = pool[0]["score"]
    chosen, per_chunk = [], {}
    if heading_lead:
        # A section whose TITLE shares a word (or synonym) with the question is a strong hint (the retriever searches
        # titles for the same reason): quote its opening sentence, which usually states the requirement, even when
        # that sentence scored low (a long sentence is penalised by BM25). These come first so the cap on quotes does
        # not squeeze them out; at most MAX_LEAD of them, the best-ranked sections first.
        first = {}
        for p in sorted(pool, key=lambda p: (p["chunk"]["chunk_id"], p["offset"])):
            if is_lead_sentence(p["sentence"], p["chunk"]["title"]):
                first.setdefault(p["chunk"]["chunk_id"], p)
        for p in sorted(first.values(), key=lambda p: (-p["chunk_score"], p["chunk"]["chunk_id"])):
            title_tokens = set(retrieve.tokenize(p["chunk"]["title"]))
            if len(chosen) < MAX_LEAD and any(g & title_tokens for g in groups):
                per_chunk[p["chunk"]["chunk_id"]] = 1
                chosen.append(p)
    for p in pool:
        if p["score"] < SENTENCE_SCORE_RATIO * best or len(chosen) >= max_quotes:
            continue
        if p in chosen or per_chunk.get(p["chunk"]["chunk_id"], 0) >= PER_CHUNK:
            continue
        per_chunk[p["chunk"]["chunk_id"]] = per_chunk.get(p["chunk"]["chunk_id"], 0) + 1
        chosen.append(p)
    return chosen

def verify_quote(quote, chunk):
    """Check one quote against the chunk it claims to come from.
    Returns (ok, reason, start_page, end_page). ok is True only when the quote is word-for-word inside the chunk
    text (same normalisation) AND is found on the cited PDF page by an independent re-read of that page."""
    wanted = parse.normalize(quote)
    offset = chunk["text"].find(wanted)
    if not wanted or offset < 0:
        return False, "quote is not in the chunk text", None, None
    page = parse.page_at(chunk["page_map"], offset)
    end_page = parse.page_at(chunk["page_map"], offset + len(wanted) - 1)
    if not parse.quote_on_page(chunk["edition"], page, wanted):
        return False, f"quote not found on PDF page {page}", page, end_page
    return True, "verified", page, end_page


def coverage(question, quotes):
    """Share of the question's distinctive words (synonym groups) that appear in the quoted text."""
    groups = retrieve.term_groups(question)
    if not groups:
        return 0.0
    quoted = set(retrieve.tokenize(" ".join(q["quote"] for q in quotes)))
    return sum(1 for g in groups if g & quoted) / len(groups)


def unknown_words(question, retriever):
    """Question words (stems) that never occur in the edition, nor does any synonym of them. A question about something
    the document never mentions (solar, interpass ...) cannot be answered from it, however many other words match.
    Guard 3 of 3. It was ADDED AFTER the gold set was scored (see README and evaluation.md), so the abstention numbers
    are not a held-out test."""
    return sorted(min(group) for group in retrieve.term_groups(question)
                  if all(retriever.idf(token) == 0.0 for token in group))


def answer(question, edition=parse.NEW, max_quotes=MAX_QUOTES, retriever=None, scope="all"):
    """Answer one question. scope='steel' answers only from STEEL_SCOPE chunks (see scope_discovery.py); the default
    'all' uses the whole edition (the gold-set evaluation and the Streamlit page use 'all'). Returns a dict:
      found, reason, top_score, coverage, quotes [{quote, edition, section_id, title, item_title, page, end_page,
      chunk_id, score}], dropped [{quote, reason, chunk_id}]"""
    retriever = retriever or retrieve.get_retriever(edition)
    result = {"question": question, "edition": edition, "scope": scope, "found": False, "reason": "", "top_score": 0.0,
              "coverage": 0.0, "quotes": [], "dropped": []}
    top_chunks, chunk_ratio, heading_lead, scope_quotes = SCOPE_LIMITS[scope]
    if max_quotes == MAX_QUOTES:
        max_quotes = scope_quotes
    hits = retriever.search(question, top_chunks, scope=scope)
    if not hits:
        result["reason"] = "no chunk shares a word with the question"
        return result
    result["top_score"] = hits[0][0]
    unknown = unknown_words(question, retriever)
    if unknown:
        result["reason"] = "the document never uses: " + ", ".join(unknown)
        return result
    if hits[0][0] < ABSTAIN_SCORE:
        result["reason"] = f"best BM25 score {hits[0][0]:.2f} is below the threshold {ABSTAIN_SCORE}"
        return result
    for item in select_sentences(question, hits, retriever, max_quotes, chunk_ratio, heading_lead):
        ok, reason, page, end_page = verify_quote(item["sentence"], item["chunk"])
        if not ok:
            result["dropped"].append({"quote": item["sentence"], "reason": reason, "chunk_id": item["chunk"]["chunk_id"]})
            continue
        c = item["chunk"]
        result["quotes"].append({"quote": item["sentence"], "edition": c["edition"], "section_id": c["section_id"],
                                 "title": c["title"], "item_title": c["item_title"], "page": page, "end_page": end_page,
                                 "chunk_id": c["chunk_id"], "score": item["score"], "offset": item["offset"]})
    if not result["quotes"]:
        result["reason"] = "no sentence passed the quote checks"
        return result
    result["coverage"] = coverage(question, result["quotes"])
    if result["coverage"] < MIN_COVERAGE:
        result["reason"] = (f"the quotes cover only {result['coverage']:.0%} of the question's words "
                            f"(minimum {MIN_COVERAGE:.0%})")
        result["quotes"] = []
        return result
    result["found"] = True
    result["reason"] = "answered"
    return result


def sections_by_id(index):
    """{edition: {section_id: section}} for looking a cited section up."""
    return {edition: {s["section_id"]: s for s in sections} for edition, sections in index["sections"].items()}


def verify_change_row(row, detail, sections):
    """Check the evidence of one row of changes.csv. `detail` is the matching row of changes_detail.csv.
    For each side that has evidence text: the text must be word-for-word inside the cited section of that edition AND
    be found on the cited PDF page. Returns a list of problems (empty list = verified)."""
    problems = []
    for edition, section_key, page_key, evidence_key in ((parse.OLD, "old_section", "old_page", "old_evidence"),
                                                         (parse.NEW, "new_section", "new_page", "new_evidence")):
        evidence = detail.get(evidence_key, "")
        if not evidence:
            continue
        wanted = parse.normalize(evidence)
        section = sections[edition].get(row[section_key])
        if section is None or wanted not in section["text"]:
            problems.append(f"{edition}: the text is not inside section {row[section_key]}")
        elif not row[page_key] or not parse.quote_on_page(edition, int(row[page_key]), wanted):
            problems.append(f"{edition}: the text is not on PDF page {row[page_key]}")
    return problems


def page_text(quote):
    return f"p. {quote['page']}" if quote["page"] == quote["end_page"] else f"pp. {quote['page']}-{quote['end_page']}"


def citation_text(quote):
    return f"({quote['edition']} edition, Section {quote['section_id']}, {page_text(quote)})"


def group_by_section(quotes):
    """[(section_id, title, [quotes in reading order])], the section with the best sentence first."""
    groups = {}
    for q in quotes:
        groups.setdefault((q["section_id"], q["title"], q["chunk_id"].rsplit("-", 1)[0]), []).append(q)
    ordered = sorted(groups.items(), key=lambda kv: -max(q["score"] for q in kv[1]))
    return [(sid, title, sorted(qs, key=lambda q: (q["chunk_id"], q["offset"]))) for (sid, title, _), qs in ordered]


def format_answer(result):
    """The text shown to the user. A refusal is exactly NOT_FOUND and nothing else."""
    if not result["found"]:
        return NOT_FOUND
    lines = []
    for section_id, title, quotes in group_by_section(result["quotes"]):
        lines.append(f"Section {section_id} {title}")
        for q in quotes:
            lines.append(f'  "{q["quote"]}"')
            lines.append(f"  {citation_text(q)}")
        lines.append("")
    return "\n".join(lines).rstrip()


def main():
    parser = argparse.ArgumentParser(description="Answer a question by quoting the specification.")
    parser.add_argument("question", nargs="?", help="the question (or use --q)")
    parser.add_argument("--q", dest="q", help="the question")
    parser.add_argument("--edition", default=parse.NEW, choices=list(parse.EDITIONS))
    parser.add_argument("--debug", action="store_true", help="also print the scores and dropped quotes")
    parser.add_argument("--scope", default="all", choices=retrieve.SCOPES,
                        help="all = whole edition (default), steel = STEEL_SCOPE only (Items 513, 514, steel parts of 711)")
    args = parser.parse_args()
    question = args.q or args.question
    if not question:
        parser.error("give a question")
    result = answer(question, args.edition, scope=args.scope)
    print(format_answer(result))
    if args.debug:
        print(f"\n[top score {result['top_score']:.2f}; coverage {result['coverage']:.0%}; {result['reason']}; "
              f"dropped {len(result['dropped'])}]")


if __name__ == "__main__":
    main()
