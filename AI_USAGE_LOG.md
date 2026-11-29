## AI usage

Tools used: Cursor (AI coding assistant)

| Part | What I did | What AI did | My checks |
|---|---|---|---|
| 1 | Chose scope rules, thresholds and gold questions; decided which changes to keep or exclude | Wrote parsing, BM25 search and compare code; drafted tests | Read PDF pages, reviewed rows against both PDFs |
| 2 | Defined guards and approval flow | Drafted calculations and CLI | Ran tests and edge cases |
| 3 | Decided structure and content | Drafted proposal text and Graph script | Edited; checked against Microsoft docs; script untested on a real tenant |
| 4 | Built and refreshed the model in Power BI Desktop | Wrote prep script and DAX drafts | Compared 307 values with validation.csv, 0 differences |

**Split:** AI did most of the first-draft code and text. I set the requirements, made the judgement calls, and checked the results.

**Where AI was wrong and I corrected it:**
- The comparison script paired unrelated sentences in some sections (e.g. O003, O034). I found these by reading the PDFs and excluded them.
- The Streamlit page said a section did not exist when only one side of a change was blank. This was found in testing and fixed.
- Question 2 missed fabricator sections 513.05 and 513.06, so I widened the synonym groups and chunk pool.
- The first gold-set scoring showed the tool answering absent topics, so I added the unknown-word guard.
- Some questions are still wrongly answered (e.g. G26, post-weld heat treatment). I left them in and documented them.