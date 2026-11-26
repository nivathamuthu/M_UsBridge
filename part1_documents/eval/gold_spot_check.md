# Gold spot check: G01-G10 against the 2023 PDF

File checked: `part1_documents/data/2023_CMS_Final_to_Printer__1_.pdf` (928 pages; SHA-256 `2383602aba217aac391195277ebbe4e7b8be38805fac3530848a09078d81550b`). It is byte-identical to the 2023 file in Nivetha's Downloads folder; whether that came from HR cannot be proven from the workspace.

Which items: G01 to G10 in `gold_set.yaml` file order (chosen before running, not picked by result).

## Two checks, done by the AI assistant (Cursor), not yet by Nivetha

1. **Text-layer check.** The gold phrase must appear word for word (whitespace normalised only, no letter squeezing) on the gold PDF page, and the gold section number must appear on that page.
2. **Visual check.** Each gold page was rendered to an image with the phrase highlighted (the highlight is drawn in memory only; the PDF file is never saved or changed), and the AI looked at the image at full page width. For each item it confirmed that the highlighted words are the gold phrase, are in the gold section, and that the sentence says what the gold question asks. The images were kept outside the project (temporary folder) and are not part of the deliverable.

"Visual" here means the AI viewed rendered page images. It is not a substitute for Nivetha opening the PDF herself; that check is still pending.

## Result

| Item | Gold section | Gold PDF page | Phrase exact in text layer | Section number on page | Visual check: phrase and section seen on rendered page |
|---|---|---|---|---|---|
| G01 | 513.21 | 392 | yes | yes | yes: heading "513.21 Welding." followed by the phrase |
| G02 | 513.03 | 382 | yes | yes | yes: heading "513.03 Levels of Fabricator Qualification." followed by the phrase |
| G03 | 513.02 | 382 | yes | yes | yes: sentence is in the body of 513.02 (the page header reads 513.02) |
| G04 | 513.07 | 384 | yes | yes | yes: heading "513.07 Levels 1 through 6, Prefabrication Meeting." and the phrase in its first sentence |
| G05 | 513.11 | 385 | yes | yes | yes: heading "513.11 Workmanship and Straightening."; the sentence continues "...exceed 1150 F (620 C)" |
| G06 | 513.25 | 395 | yes | yes | yes: page header 513.25; "The Contractor or fabricator shall notify the Department at least 48 hours before performing nondestructive testing." |
| G07 | 513.22 | 393 | yes | yes | yes: heading "513.22 Stud Shear Connectors." (on this page); phrase in the second paragraph |
| G08 | 513.25 | 395 | yes | yes | yes: "...and a minimum film size of 4 1/2 x 10 inches"; printed page number 395 seen at the foot of this page |
| G09 | 514.06 | 405 | yes | yes | yes: heading "514.06 Work Limitations."; the sentence continues "unless otherwise approved by the Engineer" |
| G10 | 514.06 | 405 | yes | yes | yes: under "A. Temperature" in 514.06; the sentence continues "40 F (4 C)" |

Result: **10 of 10 gold pages and phrases confirmed in the text layer and on the rendered page images.**

Observations (no change made to the gold set):
- G09: the gold phrase stops at "October 31"; the sentence continues "unless otherwise approved by the Engineer". The months in the gold answer are right, but an answer quoting only the phrase leaves out that condition.
- G05 and G10: the gold phrase stops before the unit; the numbers 1150 and 40 are followed by degrees F on the page.
- G03 and G02 are on the same page (382); G06 and G08 on page 395; G09 and G10 on page 405.
- Printed page numbers were seen only where the foot of the page was in the image (G08: 395). For the other items the page is identified by the PDF page index, which the startup check `parse.check_toc_pages` ties to the contents pages.

Manual check by Nivetha: not done. Pending.
