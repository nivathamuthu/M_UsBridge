"""questions.py - the three required exercise questions, in ONE place.

Every script that needs the questions (generate_answers.py, evaluate.py, the Streamlit page) imports them from
here, so the wording is never retyped. The wording is exactly as given in the exercise.
"""

Q1 = "What are the requirements for welding or weld inspection?"
Q2 = "What submittals or documents must the fabricator provide, and when?"
Q3 = "What changed about coating, galvanizing, or surface preparation between the two editions?"

REQUIRED_QUESTIONS = [Q1, Q2, Q3]

# Q1 and Q2 are answered from the 2023 edition by ask.py (extractive: quoted sentences).
# Q3 is a comparison question. It is answered from the comparison output (outputs/changes.csv), restricted to the rows
# about coating, galvanizing or surface preparation. It is NOT answered from retrieval, because retrieval sees one
# edition at a time and cannot say what changed.
Q3_KEYWORDS = ("coat", "galvaniz", "surface prep", "paint", "blast")      # 'coat' also finds coating, coated, coatings


def q3_rows(change_rows, details=None):
    """The rows of changes.csv (dicts) about coating, galvanizing or surface preparation.
    A row matches when a keyword is in its topic or its summary (both lower-cased), or in the verbatim evidence text of
    its old or new side when `details` (a dict change_id -> row of changes_detail.csv) is given.
    Order: rows whose TOPIC (section title) has a keyword come first, then the others; inside each group the order of
    changes.csv (heaviest change first) is kept."""
    selected = []
    for row in change_rows:
        topic = row["topic"].casefold()
        text = f"{topic} {row['summary']}"
        if details and row["change_id"] in details:
            text += f" {details[row['change_id']].get('old_evidence', '')} {details[row['change_id']].get('new_evidence', '')}"
        text = text.casefold()
        if any(word in text for word in Q3_KEYWORDS):
            selected.append((0 if any(word in topic for word in Q3_KEYWORDS) else 1, row))
    selected.sort(key=lambda pair: pair[0])
    return [row for _, row in selected]
