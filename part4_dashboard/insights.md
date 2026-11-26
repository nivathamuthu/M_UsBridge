# Insights: fabrication KPIs (exercise data, 16 projects)

Source: `data.csv` (P-2501 to P-2604), computed by `prep_data.py`. Every number below is in `validation.csv`. Numbers are rounded to two decimals here; the file has the full values. This is exercise data, so these are observations about the sample, not conclusions about U.S. Bridge.

Definitions used:
- **Weighted** = sum / sum (for example, total actual hours / total estimated hours).
- **Simple** = average of the project values, with each project counting equally.
- **On time** = actual ship date on or before the promised date.
- **Days late** = max(0, actual ship minus promised ship), in calendar days.

## Findings

**1. Half the shipments were late, and the late ones carry most of the contract value on the list.**
8 of 16 projects (50.0 %) shipped on or before the promised date. The 8 late projects have 3,675,000 USD of contract value, out of 6,031,000 USD on the whole list. P-2505 alone is 1,150,000 USD of that. **Headline: average days late is 14.75, over the 8 late shipments only** (118 days in total). Secondary figure: 7.375 over all 16 projects, where on-time projects count as 0 days. The two answer different questions; see the first pitfall below.

**2. Hours overran estimates more than weight did.**
Weighted hours variance is +5.99 % (19,830 actual against 18,710 estimated hours). Weighted weight variance is +3.67 % (1,959,000 lb actual against 1,889,700 lb estimated). Hours were over estimate on 9 of 16 projects. Weighted fabrication hours per ton is 20.25.

**3. Bridge types differ on on-time and NCRs, but the groups are small.**
- On time: pedestrian truss 6 of 8 (75.0 %), vehicle truss 2 of 5 (40.0 %), pedestrian bowstring 0 of 3 (0.0 %).
- NCRs per project: vehicle truss 1.80 (9 NCRs over 5 projects), pedestrian bowstring 2.33 (7 over 3), pedestrian truss 0.625 (5 over 8).
With 3 to 8 projects per type, one shipment or one NCR moves a type's rate a lot. Treat this as a question to ask, not as a verdict.

## Misleading-average pitfalls

- **"Average days late" has two honest answers, 14.75 and 7.375.** Both use the same 118 days. Dividing by the 8 late shipments gives 14.75 ("when we are late, how late?"). Dividing by all 16 projects gives 7.375, because the 8 on-time projects count as 0 days ("how late is the average project?"). A reader who sees only 7.375 may think late shipments are about a week late, when the late ones average nearly 15 days. A reader who sees only 14.75 may forget that half the projects were on time. Always label which one a chart shows. The gap also changes by type: pedestrian truss is 10.50 over its 2 late shipments but 2.625 over all 8 projects, while pedestrian bowstring is 18.67 either way because all 3 of its projects were late. Vehicle truss is 13.67 over 3 late shipments and 8.20 over 5 projects.
- **Small samples per type.** Pedestrian bowstring has 3 projects, so one late shipment moves its on-time rate by 33.3 points. Fabrication only has 2 projects, so one NCR moves its NCRs per project by 0.5. The late-only average is even thinner: pedestrian truss's 10.50 rests on just 2 late shipments. That is why `validation.csv` now has an `n_projects` column beside every group, and why the PDF page labels show n and the late count. Show the count next to any by-type figure.
- **Weighted and simple averages disagree.** Overall fabrication hours per ton is 20.25 weighted but 38.33 simple. The simple average gives the two Fabrication-only projects the same vote as the 14 Full-bridge projects, and those two have high rates: P-2506 at 100.00 hours per ton and P-2511 at 63.16. Hours variance shows the same effect: +5.99 % weighted against +5.20 % simple.
- **Outliers.** P-2506 has the highest hours per ton (100.00). It is also small: 280 hours for 2.8 tons. One such project changes the simple average much more than the weighted one.
- **Fabrication-only projects are not like Full-bridge projects.** Their weighted hours per ton is 68.89, against 19.33 for Full bridge. The scope may cover different work, so do not put the two on one line without checking what each scope includes.
- **Vehicle and pedestrian scale differ.** Vehicle-truss spans in the data run from 80 to 160 ft, and pedestrian-truss spans from 40 to 120 ft. Vehicle trusses also have the heaviest actual weights (for example P-2505, 559,100 lb). Vehicle weighted hours per ton is 14.86 against 45.77 for pedestrian truss. Size may explain part of that gap, and five projects cannot separate size from type.
- **One big project dominates the totals, but not the ratios.** P-2505 has 3,480 of the 19,830 actual hours and 1,150,000 of the 3,675,000 late contract value. Its own hours variance is +5.45 %, close to the overall +5.99 %. Totals move with it; the ratio barely does.

## The Power BI dashboard (what was built and what was checked)

`dashboard.pbix` has six pages: (1) on-time shipping, (2) hours variance, (3) weight variance, (4) fabrication hours per ton, (5) NCRs (quality), (6) president's overview. `dashboard.pdf` is the Power BI export of all six pages. `dashboard_fallback.pdf` is the earlier matplotlib version and is NOT a Power BI export.

- Four slicers (bridge type, scope, customer type, finish) are synced across the pages. Page 4 has no scope slicer because its second chart compares the two scopes. There is no map: the state column includes PR, which is not a US state.
- Page 6 shows the on-time rate, hours variance, weight variance, total NCRs, the late-project count, contract value on late projects ($3,675K, 60.9 % of the list), both average-days-late figures with their labels (14.75 over late shipments only, 7.375 over all projects), a by-type scorecard and the table of the 8 late projects.
- Page 4 shows the weighted figure (20.25) next to the simple average (38.33), and lists the two Fabrication-only projects (P-2506 and P-2511, deck = None) beside the Full-bridge comparison, with the scope warning from the pitfalls above.
- Contract value and weights are shown in thousands ("$3,675K", "1,889.7 thousand lb"), scaled in DAX. The Power BI number-format scaling did not apply on this PC, and the PC's Indian regional settings group digits as lakh (for example $1,85,000 in the data view); the charts and tables avoid that grouping.

Checks run in Power BI Desktop (not only in pandas): the data loaded as 16 rows and 17 source columns, with `None` in `deck` kept as text (2 rows, none blank). `check_powerbi_measures.ps1` queried the live Power BI model and compared 307 values with `validation.csv` and `data.csv` (whole data set, each bridge type, scope and customer type, each project, totals): 307 matched, 0 differed (`powerbi_validation_results.csv`). That check found one defect, now fixed: for a group with no on-time project, `On-Time %`, `Late Shipments Count` and `Contract USD on Late Shipments` returned blank instead of 0 (Pedestrian bowstring). `COALESCE( ..., 0 )` fixes it.

Looked at by eye in Power BI Desktop and in the exported PDF: all six pages. Slicers tested by clicking: bridge type (set to Vehicle truss on page 1; the choice carried over to pages 2 and 4 and the cards matched `validation.csv`) and scope (set to Fabrication only on page 1: 2 projects, 50.0 %, matching `validation.csv`). NOT clicked through: the customer type and finish slicers, and the hover tooltips. The slicer test was done on an earlier build with the same slicer definitions; the final build was checked for values and layout, not re-tested slicer by slicer. With a filter on, the "Fabrication-only projects" table on page 4 is empty when the filter excludes those two projects; that is expected.

## Automatic refresh

To keep the dashboard current without manual copying, put the project list in a SharePoint Online list (or an Excel table in a SharePoint document library) and connect Power BI Desktop to it with the SharePoint Online list or SharePoint folder connector. Build the report on that connection, publish it to the Power BI service, and set a scheduled refresh on the dataset there. The number of refreshes per day depends on your licence, so check Microsoft's current limits before you promise a schedule. This paragraph is a general outline, not a tested setup: connector names, gateway rules and refresh limits change, so check Microsoft's current Power BI documentation before relying on any step here. A gateway is needed only for on-premises sources, such as a file on a company file server; a SharePoint Online source does not need one. Turn on refresh-failure notifications for the dataset owner, and check the refresh history after the first few runs. Keep the 17 column names exactly as they are: renaming or reordering a column in the source will break the refresh, and `prep_data.py` will stop with a clear message when the columns differ from its list. The scheduled refresh runs under the owner's sign-in, so if that account changes or its password expires, refresh fails until someone signs in again. Remember that Power BI does not run `prep_data.py`: the DAX measures in `measures.dax` repeat its formulas, so if the data layout changes, update both and compare the results with `validation.csv`.
