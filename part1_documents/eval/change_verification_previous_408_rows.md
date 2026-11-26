# Earlier AI check of 25 rows of the 408-row changes.csv (history only, details lost)

This file replaces `eval/change_verification.md`, which recorded an AI check (by the Cursor assistant, not by Nivetha) of 25
sampled rows of the EARLIER `changes.csv` (408 rows, Items 501-732). The totals recorded there were: 25 rows checked,
19 real changes, 4 formatting-only false positives, 2 wrong rows, 0 uncertain.

**The per-row detail file was deleted by mistake while splitting `changes.csv` (a command error by the assistant) and was not
recovered.** Only the totals above survive (copied from the README and the earlier report). The file cannot be rebuilt from
the current outputs, because `changes.csv` was rebuilt: it now holds STEEL_SCOPE rows only, fragments of one block are merged
and the change ids are new. So none of those results describe the current files and they must not be quoted as a check of them.

The rows of the current `changes.csv` are listed with full old and new text in `eval/steel_rows_to_verify.md`, to be checked by eye.