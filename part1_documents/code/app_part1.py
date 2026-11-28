"""app_part1.py - Streamlit page for Part 1 (Ohio DOT specification, 2019 vs 2023). Offline: no API key, no network.

Run from the project folder:
  .venv\\Scripts\\python.exe -m streamlit run part1_documents/code/app_part1.py

Page numbers are PDF page numbers of the provided files (equal to the table-of-contents page). The 2019 file says its
online page numbers do not match the official printed specification, so cite these PDF pages, not printed ones.
"""

import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))

import part1_view as view   # noqa: E402


@st.cache_resource(show_spinner="Loading the parsed documents...")
def get_data():
    return view.load_data()


def show_answer(question, data):
    found, rows, note = view.answer_rows(question, data)
    if not found:
        st.warning(note)          # exactly: Not found in the provided documents.
        return
    st.caption(note)
    for row in rows:
        st.markdown(f"> {row['quote']}")
        st.caption(f"{row['edition']} edition | Section {row['section']} {row['title']} | page {row['page']}")


def ask_tab(data):
    st.write("Answers are quotes from the specification with their edition, section and page. "
             "If nothing relevant is found the tool says so instead of guessing.")
    columns = st.columns(len(view.BUTTON_QUESTIONS) + 1)
    for column, (label, question) in zip(columns, view.BUTTON_QUESTIONS):
        if column.button(label, help=question, width="stretch"):
            st.session_state["question"] = question
    if columns[-1].button("Unanswerable example", width="stretch"):
        st.session_state["question"] = view.UNANSWERABLE_EXAMPLE
    question = st.text_input("Your question", key="question")
    if question.strip():
        st.subheader("Answer")
        show_answer(question.strip(), data)


def compare_tab(data):
    rows = data["changes"]
    other_n = max(len(rows) - 33, 0)
    st.write(f"{len(rows)} verified changes between the 2019 and 2023 editions (33 preserved STEEL_SCOPE rows + "
             f"{other_n} verified other-Item changes; changes.csv). Select a row to see the old and new text.")
    left, right = st.columns(2)
    types = left.multiselect("Change type", ["added", "removed", "changed"], default=[])
    topic = right.selectbox("Topic", [view.ALL] + view.topics(rows))
    shown = view.filter_changes(rows, types, topic)
    st.write(f"{len(shown)} rows shown")
    st.download_button("Download these rows as CSV", view.csv_text(shown), file_name="changes_filtered.csv", mime="text/csv")
    if not shown:
        return
    event = st.dataframe(shown, width="stretch", hide_index=True, on_select="rerun", selection_mode="single-row")
    selected = event.selection.rows
    row = shown[selected[0]] if selected else shown[0]
    st.subheader(f"{row['change_id']} ({row['change_type']}): {row['topic']}")
    st.write(row["summary"])
    old, new = st.columns(2)
    for column, (edition, section_id, pages, evidence, text) in zip((old, new), view.section_pair(row, data)):
        column.markdown(f"**{edition} edition** - Section {section_id or '-'}" + (f" - {pages}" if pages else ""))
        if not text:
            column.info("This section does not exist in this edition.")
            continue
        column.markdown(f"Evidence: {evidence}" if evidence else "No differing text on this side.")
        with column.expander("Whole section text"):
            st.write(text)


def main():
    st.set_page_config(page_title="Part 1 - Ohio DOT CMS 2019 vs 2023", layout="wide")
    st.title("Part 1 - Ohio DOT Construction and Material Specifications")
    st.caption("2019 edition (online version 07/19/2019) vs 2023 edition (January 1, 2023). Page numbers are PDF pages of the provided files.")
    data = get_data()
    tab_ask, tab_compare = st.tabs(["Ask", "Compare"])
    with tab_ask:
        ask_tab(data)
    with tab_compare:
        compare_tab(data)


main()
