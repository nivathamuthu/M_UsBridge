"""retrieve.py - BM25 keyword search over the chunks of one edition (the 2023 edition by default).

BM25 is a keyword-ranking formula: a chunk scores higher when it contains the question's words, especially rare
words, with a mild penalty for very long chunks. It does not "understand" meaning, so a question worded differently
from the document can score low. That is why the answer step (ask.py) also checks that the question's words are
really covered by the text it quotes, and says "Not found" otherwise.

Choices (kept simple so they can be explained):
  * Words are lower-cased, split on letters/digits, common filler words are dropped, and a very small suffix
    stripper makes "welds / welding / welded" all become "weld".
  * The chunk's title and its Item title are searched together with its text (a heading is a strong hint).
  * A small, documented synonym map (SYNONYM_GROUPS below) adds related words to the QUESTION. It is a keyword aid,
    not understanding. It was written from the three required questions BEFORE the gold set was scored.

Run from the project folder:
  python part1_documents/code/retrieve.py --q "weld inspection" [--edition 2023|2019] [--k 5]
"""

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import parse   # noqa: E402

DEFAULT_K = 8
DEFAULT_EDITION = parse.NEW
SCOPES = ("all", "steel")


def scope_filter(scope):
    """None for 'all'; for 'steel' the predicate scope_discovery.in_steel_scope (STEEL_SCOPE, defined once there)."""
    if scope == "all":
        return None
    if scope == "steel":
        import scope_discovery
        return scope_discovery.in_steel_scope
    raise ValueError(f"scope must be one of {SCOPES}, not {scope!r}")

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "does", "for", "from", "how",
    "in", "is", "it", "of", "on", "or", "shall", "that", "the", "their", "to", "what", "when",
    "which", "who", "with", "must", "should", "there", "this", "any", "all", "each", "required",
    "requirement", "requirements", "far", "much", "many", "where", "whose", "than", "per", "if", "into", "about",
    "between", "two", "editions", "edition", "specification", "specifications", "changed", "change",
}

# Query expansion: if the question contains any word of a group, the other words of the group are added to the
# question (after the same stemming as everything else). Documented here so every entry can be explained.
#   group 1: the verbs and nouns the specifications use for sending or supplying something.
#            ('submitted' and 'delivery' are listed because the stemmer turns them into different tokens)
#   group 2: weld / welding / welder (the stemmer already merges weld, welds, welding, welded; 'welder' is added)
#   group 3: the words for 'a paper or file the fabricator hands over'.
#   group 4: inspect / inspection / inspector.
#   ADDED AFTER the first STEEL_SCOPE run of Question 2 (so it is NOT held-out): 'furnish', 'supply' and 'notify' in
#   group 1 and 'drawing' in group 3. In the 2023 text the fabricator "shall notify the Office of Materials Management
#   and furnish a proposed fabrication schedule" (513.04) and must "Provide shop drawings" (513.06); neither sentence
#   uses 'submit' or 'document', so BM25 ranked them low. The README and evaluation.md say this too.
SYNONYM_GROUPS = [
    ("submit", "submitted", "submittal", "provide", "deliver", "delivery", "furnish", "supply", "notify"),
    ("weld", "welding", "welder"),
    ("document", "documentation", "record", "report", "certification", "certificate", "drawing", "drawings"),
    ("inspect", "inspection", "inspector"),
]


def stem(word):
    """Very small suffix stripper. Only strips when at least 4 letters remain."""
    for suffix in ("ing", "ed", "es", "s"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 4:
            return word[: -len(suffix)]
    return word


def tokenize(text):
    words = re.findall(r"[a-z0-9]+", text.lower())
    return [stem(w) for w in words if w not in STOPWORDS]


def expand_tokens(tokens):
    """Add the group-mates of any question word that belongs to a synonym group (no duplicates)."""
    expanded = list(tokens)
    for group in SYNONYM_GROUPS:
        stems = [stem(word) for word in group]
        if any(token in stems for token in tokens):
            expanded.extend(s for s in dict.fromkeys(stems) if s not in expanded)
    return expanded


def term_groups(question):
    """One set of stems per distinctive question word: the word itself plus its synonym-group mates.
    ask.py uses these to check that the quoted text covers the question."""
    groups, seen = [], set()
    for token in tokenize(question):
        if token in seen:
            continue
        seen.add(token)
        mates = {token}
        for group in SYNONYM_GROUPS:
            stems = {stem(word) for word in group}
            if token in stems:
                mates |= stems
        groups.append(mates)
    return groups


def chunk_tokens(chunk):
    return tokenize(chunk["item_title"] + " " + chunk["title"] + " " + chunk["text"])


class Retriever:
    """BM25 over the chunks of one edition. Build it once per edition and reuse it."""

    def __init__(self, chunks):
        from rank_bm25 import BM25Okapi
        self.chunks = chunks
        self.bm25 = BM25Okapi([chunk_tokens(c) for c in chunks])

    def idf(self, token):
        return self.bm25.idf.get(token, 0.0)

    def search(self, question, k=DEFAULT_K, expand=True, scope="all"):
        """The top-k (score, chunk) pairs, best first. Chunks that share no word with the question are left out.
        scope: 'all' (whole edition) or 'steel' (STEEL_SCOPE only). The BM25 scores are always computed over the whole
        edition, so a score means the same thing in both modes and the thresholds in ask.py stay valid; the scope only
        decides which chunks may be returned."""
        query = tokenize(question)
        scores = self.bm25.get_scores(expand_tokens(query) if expand else query)
        keep = scope_filter(scope)
        pairs = [(s, c) for s, c in zip(scores, self.chunks) if keep is None or keep(c)]
        ranked = sorted(pairs, key=lambda pair: (-pair[0], pair[1]["chunk_id"]))
        return [(float(s), c) for s, c in ranked[:k] if s > 0]


_CACHE = {}


def get_retriever(edition=DEFAULT_EDITION, index=None):
    """A Retriever for one edition (kept in memory after the first call)."""
    if edition not in _CACHE:
        index = index or parse.load_index()
        _CACHE[edition] = Retriever([c for c in index["chunks"] if c["edition"] == edition])
    return _CACHE[edition]


def citation(chunk, page=None):
    """'(2023, Section 513.21, p. 392)' - the page is the PDF page index (equal to the table-of-contents page)."""
    return f"({chunk['edition']}, Section {chunk['section_id']}, p. {chunk['start_page'] if page is None else page})"


def main():
    parser = argparse.ArgumentParser(description="BM25 search over the document chunks.")
    parser.add_argument("--q", required=True, help="the question")
    parser.add_argument("--edition", default=DEFAULT_EDITION, choices=list(parse.EDITIONS))
    parser.add_argument("--k", type=int, default=DEFAULT_K)
    parser.add_argument("--scope", default="all", choices=SCOPES, help="all = whole edition, steel = STEEL_SCOPE only")
    args = parser.parse_args()
    results = get_retriever(args.edition).search(args.q, args.k, scope=args.scope)
    if not results:
        print("(no chunk shares a word with the question)")
    for rank, (score, chunk) in enumerate(results, start=1):
        print(f"{rank}. score {score:.2f}  {citation(chunk)}  {chunk['title']}  [{chunk['chunk_id']}]")


if __name__ == "__main__":
    main()
