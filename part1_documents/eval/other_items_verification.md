# Audit & Verification of `changes_other_items.csv` (All 226 Entries)

Every row (`O001`–`O226`) in `part1_documents/outputs/changes_other_items.csv` was audited directly against the 2019 and 2023 Ohio DOT Construction and Material Specifications PDFs in `part1_documents/data/`. Only verified meaningful requirement, material, tolerance, test, standard, submittal, measurement, or payment changes (`KEEP`) are merged into `changes.csv` alongside the 33 preserved `STEEL_SCOPE` rows. `changes_other_items.csv` is retained intact (all 226 rows) as the supplementary audit file.

## Summary Counts

| Category | Verdict | Count |
|---|---|---|
| Verified meaningful changes (merged into `changes.csv`) | `KEEP` | **146** |
| Dot-leader table wrap / spec-column shift / merge artifacts | `EXCLUDE` | **28** |
| Formatting, punctuation, metric-only, typo, or line-wrap only | `EXCLUDE` | **24** |
| Purely editorial wording or terminology alignment | `EXCLUDE` | **20** |
| Incorrect pairings (`O003`, `O034`, `O060`, `O204`) | `EXCLUDE` | **4** |
| Broken or misleading sentence fragments (`O082`, `O094`, `O123`, `O178`) | `EXCLUDE` | **4** |
| **Total reviewed** | — | **226** (`146` kept + `80` excluded) |

## Breakdown by Item

| Item | Total in `changes_other_items.csv` | Verified meaningful (`KEEP`) | Excluded (`EXCLUDE`) |
|---|---|---|---|
| Item 501 | 8 | 6 | 2 |
| Item 509 | 48 | 29 | 19 |
| Item 512 | 15 | 10 | 5 |
| Item 515 | 15 | 15 | 0 |
| Item 516 | 9 | 7 | 2 |
| Item 602 | 4 | 3 | 1 |
| Item 611 | 67 | 39 | 28 |
| Item 706 | 4 | 1 | 3 |
| Item 707 | 11 | 7 | 4 |
| Item 709 | 12 | 10 | 2 |
| Item 710 | 7 | 1 | 6 |
| Item 725 | 8 | 6 | 2 |
| Item 730 | 1 | 1 | 0 |
| Item 732 | 17 | 11 | 6 |

## Key Root Causes Found During Source-PDF Audit

1. **Wrong pairings (`pair_the_only_removed_and_added`):** `O003` (`509.05`, similarity `0.013`) paired removed metric `TABLE 509.05-1M` with the added footnote `'Weight applies to steel only.'`. `O034` (`710.12`, similarity `0.140`) paired an unchanged Ponderosa Pine diameter sentence + removed cross-grain rule with an added AASHTO M 168 timber grade sentence (which also broke `O060` and split `O204`). All four are excluded from `changes.csv`.
2. **Dot-leader table parsing shifts (`611.02`, `512.02`, `516.04`):** In 25 `611.02` rows plus `O209` (`516.04`) and `O220` (`512.02`), dot-leader lines wrapped their right-hand spec number onto the next pipe/material line, falsely blaming unchanged pipe types (e.g., `O169`/`O199`/`O200` showing `Ductile iron pipe (sanitary)` changing from `SS 938` to `707.85`, when `SS 938`/`707.85` is actually `Steel Reinforced Thermoplastic Ribbed Pipe` — already captured cleanly by `O020` and `O203`). All 27 table-shift artifacts plus `O070` (typo `'matt'`->`'mat'` merged into `TABLE 509.08-1`) are excluded.
3. **Missing-period / abbreviation / leading-zero artifacts:** Missing periods in 2019 caused fake split/add pairs in `512.03` (`O096`/`O117`), `710.16` (`O039`/`O171`), and `732.01` (`O065`/`O109`); `'Nos.'` split created broken fragments `O082`/`O094` in `509.07` (note: in `changes.csv`, the merged copy of `O008` has its trailing broken fragment `'Splice Nos. 14 and 18 (Nos.'` trimmed cleanly); `'0.064'` -> `'.064'` in `707.18`–`707.20`, `'701.13'` -> `'70113'` typo in `706.051`, `'Table 710.03-'` wrap in `710.03`, and `509.04` metric drops (`O066`, `O102`–`O105`) are excluded.
4. **Pure terminology updates:** `509` replaced `'reinforcing steel'` with `'concrete reinforcement'` across unchanged placement/bending rules (`O142`, `O152`, `O156`, `O166`, `O177`, `O197`, `O205`–`O207`, `O213`) without changing requirements; these are excluded while genuine GFRP/Galvanized/Chromium/Stainless additions in `509` and `709` are kept.

## Full Row-by-Row Audit Table (`O001`–`O226`)

| ID | Item | Type | 2019 (Sec, p.) | 2023 (Sec, p.) | Verdict | Category | Audit Reason (PDF-Verified) |
|---|---|---|---|---|---|---|---|
| O001 | 602 | changed | 602.03 (p.424) | - | `KEEP` | `VERIFIED_MEANINGFUL` | 602.03.E items 2-8 pre-cast wingwalls/headwalls requirements deleted in 2023 (verified 2019 pp.424-426 vs 2023 pp.475-476). |
| O002 | 602 | changed | 602.03 (p.426) | - | `KEEP` | `VERIFIED_MEANINGFUL` | 602.03.E shop drawing requirements & Tables 602.03-1/602.03-2 deleted in 2023 (verified 2019 pp.426-427). |
| O003 | 509 | changed | 509.05 (p.307) | 509.05 (p.340) | `EXCLUDE` | `EXCLUDED_INCORRECT_PAIRING` | 509.05: pair_the_only_removed_and_added (sim=0.013) paired removed metric TABLE 509.05-1M with added footnote 'Weight applies to steel only.' |
| O004 | 509 | changed | 509.07 (p.308) | 509.07 (p.340) | `KEEP` | `VERIFIED_MEANINGFUL` | 509.07 added Table 509.07-1 with splice lengths for 6 reinforcement types incl. Chromium, Stainless, GFRP (#3-#20) and banned mechanical splices for GFRP (2023 pp.340-341). |
| O005 | 709 | added | - | 709.16 (p.815) | `KEEP` | `VERIFIED_MEANINGFUL` | 709.16 replaced spiral-only galvanized option with general Galvanized Steel Reinforcement (ASTM A767 Class 1 / ASTM A1094) (2023 p.815). |
| O006 | 509 | removed | 509.09 (p.308) | - | `KEEP` | `VERIFIED_MEANINGFUL` | 509.09 removed old Epoxy Coated Reinforcing Steel repair allowance (1/4-in/1/8-in thresholds), replaced by stricter 509.10 (2019 p.308). |
| O007 | 730 | added | - | 730.24 (p.866) | `KEEP` | `VERIFIED_MEANINGFUL` | 730.24 added new section Digital Printing (UV overlaminate, ASTM D4956, annual certification) (2023 p.866). |
| O008 | 509 | changed | 509.07 (p.308) | - | `KEEP` | `VERIFIED_MEANINGFUL` | 509.07 removed 30-in spiral exemption and old 125%/slip rules (replaced/moved to 709.19); trailing 'Splice Nos. 14 and 18 (Nos.' fragment trimmed in changes.csv (2019 p.308). |
| O009 | 709 | added | - | 709.19 (p.816) | `KEEP` | `VERIFIED_MEANINGFUL` | 709.19 added new section Mechanical Splice Systems (ASTM A1034, 125% Fy, 5%-50%-5% slip limits, Supp. 1134) (2023 p.816). |
| O010 | 732 | changed | 732.07 (p.799) | - | `KEEP` | `VERIFIED_MEANINGFUL` | 732.07.A removed NEMA TS-1 section 15 loop detector unit specification (2019 p.799). |
| O011 | 512 | changed | 512.03 (p.330) | 512.03 (p.368) | `KEEP` | `VERIFIED_MEANINGFUL` | 512.03 added cavity/defect repair procedure with prequalified trowelable mortar (SS 843) and 10-day cure/air dry rule (2023 p.368). |
| O012 | 509 | changed | 509.07 (p.308) | - | `KEEP` | `VERIFIED_MEANINGFUL` | 509.07 removed 2019 Table 509.07-1 / 509.07-1M (replaced by expanded 2023 Table 509.07-1 in O004) (2019 p.308). |
| O013 | 725 | added | - | 725.22 (p.860) | `KEEP` | `VERIFIED_MEANINGFUL` | 725.22 added Underground Warning / Marking Tape (ORC 3781.29 color codes, 3000 lb ASTM D6775 break strength) (2023 p.860). |
| O014 | 725 | removed | 725.20 (p.778) | - | `KEEP` | `VERIFIED_MEANINGFUL` | 725.20 removed Multiple Cell Conduit and Fittings section (2019 p.778). |
| O015 | 509 | added | - | 509.10 (p.342) | `KEEP` | `VERIFIED_MEANINGFUL` | 509.10 added stricter Epoxy Coated Steel Reinforcement repair rule (repair all exposed steel, bans aerosol spray) (2023 p.342). |
| O016 | 515 | changed | 515.15 (p.383) | 515.15 (p.430) | `KEEP` | `VERIFIED_MEANINGFUL` | 515.15 added SCC concrete testing criteria (VSI 0-1, J-Ring <= 2 in, Static/Column Segregation) (2023 p.430). |
| O017 | 709 | removed | 709.16 (p.745) | - | `KEEP` | `VERIFIED_MEANINGFUL` | 709.16 removed spiral-only Galvanized Reinforcing Steel Option (replaced by general 709.16 in O005) (2019 p.745). |
| O018 | 509 | changed | 509.02 (p.306) | - | `KEEP` | `VERIFIED_MEANINGFUL` | 509.02 removed spiral-cage-only ASTM A767 galvanized option (expanded across 509.02/509.12/709.16) (2019 p.306). |
| O019 | 732 | removed | 732.08 (p.800) | - | `KEEP` | `VERIFIED_MEANINGFUL` | 732.08 removed Loop Detector Units, Delay and Extension Type (2019 p.800). |
| O020 | 707 | added | - | 707.85 (p.807) | `KEEP` | `VERIFIED_MEANINGFUL` | 707.85 added Steel Reinforced Thermoplastic Ribbed Pipe (ASTM F2562, replacing SS 938) (2023 p.807). |
| O021 | 509 | added | - | 509.11 (p.342) | `KEEP` | `VERIFIED_MEANINGFUL` | 509.11 added GFRP Reinforcement field damage limit (<=2% area/ft, <=0.04 in depth) and no field bending/cutting (2023 p.342). |
| O022 | 732 | changed | 732.06 (p.799) | 732.06 (p.876) | `KEEP` | `VERIFIED_MEANINGFUL` | 732.06 lowered pushbutton max activation force from 5 lb to 3.5 lb (15.5 N), closed-fist, audible/visible indicators, ADA accessible type (2023 p.876). |
| O023 | 611 | changed | 611.04 (p.455) | - | `KEEP` | `VERIFIED_MEANINGFUL` | 611.04 removed conduit replacement penalty & 10-day manufacturer structural calculation submittal paragraph from 611.04.B (2019 p.455). |
| O024 | 509 | added | - | 509.12 (p.342) | `KEEP` | `VERIFIED_MEANINGFUL` | 509.12 added Galvanized Steel Reinforcement bar support, 1% max repair/ft, and 711.02 repair requirements (2023 p.342). |
| O025 | 706 | changed | 706.05 (p.710) | 706.05 (p.775) | `KEEP` | `VERIFIED_MEANINGFUL` | 706.05 added SS940 reference for larger box culvert spans 14-20 ft (2023 p.775). |
| O026 | 709 | added | - | 709.17 (p.816) | `KEEP` | `VERIFIED_MEANINGFUL` | 709.17 added Chromium Steel Reinforcement (ASTM A1035, Type CS, Grade 100, Supp. 1068) (2023 p.816). |
| O027 | 515 | changed | 515.18 (p.386) | - | `KEEP` | `VERIFIED_MEANINGFUL` | 515.18 removed PE evaluation/repair submittal paragraph for rejected prestressed members (2019 p.386). |
| O028 | 709 | added | - | 709.18 (p.816) | `KEEP` | `VERIFIED_MEANINGFUL` | 709.18 added Stainless Steel Reinforcement (ASTM A955, Grade 75, S31803/S32205/S32304, Supp. 1068) (2023 p.816). |
| O029 | 602 | changed | 602.03 (p.424) | - | `KEEP` | `VERIFIED_MEANINGFUL` | 602.03.E deleted Pre-cast wingwalls and headwalls subsection opening (2019 p.424). |
| O030 | 725 | removed | 725.22 (p.784) | - | `KEEP` | `VERIFIED_MEANINGFUL` | 725.22 removed Plastic Caution Tape section (replaced by Underground Warning / Marking Tape O013) (2019 p.784). |
| O031 | 509 | changed | 509.08 (p.308) | 509.08 (p.341) | `KEEP` | `VERIFIED_MEANINGFUL` | 509.08 added Table 509.08-1 Allowable Support Material matrix across all 6 reinforcement types (2023 p.341). |
| O032 | 611 | changed | 611.06 (p.457) | 611.06 (p.504) | `KEEP` | `VERIFIED_MEANINGFUL` | 611.06 added Supp. 1015 compaction testing, max 12-in lifts, and >=85% density rule for Type 3 / open-graded backfill (2023 p.504). |
| O033 | 707 | removed | 707.69 (p.737) | - | `KEEP` | `VERIFIED_MEANINGFUL` | 707.69 removed Polypropylene Triple Wall Pipe (ASTM F2764) (2019 p.737). |
| O034 | 710 | changed | 710.12 (p.751) | 710.12 (p.822) | `EXCLUDE` | `EXCLUDED_INCORRECT_PAIRING` | 710.12: pair_the_only_removed_and_added (sim=0.140) paired Ponderosa Pine diameter + square-sawed grain rule with added AASHTO M 168 timber grade sentence. |
| O035 | 509 | added | - | 509.09 (p.341) | `KEEP` | `VERIFIED_MEANINGFUL` | 509.09 added Reinforcement Ties section with Table 509.09-1 Allowable Reinforcement Tie Material matrix (2023 p.341). |
| O036 | 515 | changed | 515.17 (p.386) | 515.17 (p.434) | `KEEP` | `VERIFIED_MEANINGFUL` | 515.17 Table 515.16-1 updated camber tolerances (Box Beam +-1/2 in; I Beam added lower bound -1 in) (2019 p.386 vs 2023 p.434). |
| O037 | 501 | changed | 501.05 (p.283) | 501.05 (p.316) | `KEEP` | `VERIFIED_MEANINGFUL` | 501.05 added ODOT Bridge Design Manual and removed AASHTO Standard Specifications for temporary works/cofferdams (2019 p.283 vs 2023 p.316). |
| O038 | 516 | changed | 516.08 (p.391) | 516.08 (p.440) | `KEEP` | `VERIFIED_MEANINGFUL` | 516.08 added distinct measurement rule for Semi-Integral Abutment Expansion Joint Seal alongside Structural Steel Expansion joints (2023 p.440). |
| O039 | 710 | changed | 710.16 (p.752) | 710.16 (p.823) | `EXCLUDE` | `EXCLUDED_FORMATTING_ONLY` | 710.16: 2019 missing period merged preceding sentence (captured in O171); only '5 x 6-inch sawed square' -> 'sawed 5 by 6 in in cross section'. |
| O040 | 515 | changed | 515.18 (p.386) | 515.18 (p.434) | `KEEP` | `VERIFIED_MEANINGFUL` | 515.18 added -1 in lower camber rejection threshold & Extra Work payment provision for prestressed beams (2023 p.434). |
| O041 | 509 | changed | 509.02 (p.306) | 509.02 (p.338) | `KEEP` | `VERIFIED_MEANINGFUL` | 509.02 added material specs 705.28, 709.16-709.19, non-substitution rule, and QA sampling requirement (2023 p.338). |
| O042 | 515 | changed | 515.15 (p.383) | 515.15 (p.431) | `KEEP` | `VERIFIED_MEANINGFUL` | 515.15 added SCC slump flow (ASTM C1611, VSI 0/1) and ASTM C1758 test specimen rules (2023 p.431). |
| O043 | 611 | changed | 611.04 (p.455) | 611.04 (p.502) | `KEEP` | `VERIFIED_MEANINGFUL` | 611.04 updated manufacturer written confirmation to cover Bedding/Backfill & compaction on CA-P-1A form (2019 p.455 vs 2023 p.502). |
| O044 | 611 | changed | 611.02 (p.448) | 611.02 (p.494) | `KEEP` | `VERIFIED_MEANINGFUL` | 611.02 added Supplement 1086 structural design requirement for conduit & drainage structure Bedding and Structural Backfill (2023 p.494). |
| O045 | 707 | added | - | 707.65 (p.807) | `KEEP` | `VERIFIED_MEANINGFUL` | 707.65 added Corrugated Polypropylene Smooth Lined Pipe per AASHTO M 330 Type S/D (2023 p.807). |
| O046 | 707 | removed | 707.65 (p.737) | - | `KEEP` | `VERIFIED_MEANINGFUL` | 707.65 removed old Polypropylene Corrugated Double Wall Pipe per ASTM F 2881 (2019 p.737). |
| O047 | 509 | changed | 509.10 (p.309) | 509.15 (p.343) | `KEEP` | `VERIFIED_MEANINGFUL` | 509.15 added length recalculation rule in feet for GFRP reinforcement (2023 p.343). |
| O048 | 509 | changed | 509.03 (p.306) | 509.03 (p.338) | `KEEP` | `VERIFIED_MEANINGFUL` | 509.03 added canvas-tarp ground isolation and 24-hour opaque UV cover requirements (2023 p.338). |
| O049 | 509 | changed | 509.11 (p.309) | 509.16 (p.343) | `KEEP` | `VERIFIED_MEANINGFUL` | 509.16 expanded 509 pay items to Uncoated, Galvanized, Chromium, Stainless Steel (Pounds) and Deformed GFRP (Feet) (2019 p.309 vs 2023 p.343). |
| O050 | 515 | changed | 515.15 (p.384) | 515.15 (p.432) | `KEEP` | `VERIFIED_MEANINGFUL` | 515.15 added bug-hole/honeycomb-free finish and matching cement-sand mortar cavity fill rule (2023 p.432). |
| O051 | 611 | changed | 611.14 (p.467) | 611.14 (p.516) | `KEEP` | `VERIFIED_MEANINGFUL` | 611.14 added defect recording, structural/hydraulic evaluation, and written evaluation documentation rules for drainage structures (2023 p.516). |
| O052 | 611 | changed | 611.04 (p.455) | 611.04 (p.502) | `KEEP` | `VERIFIED_MEANINGFUL` | 611.04 added special structural design calculations to installation plan revision resubmittals (2019 p.455 vs 2023 p.502). |
| O053 | 515 | changed | 515.15 (p.383) | 515.15 (p.431) | `KEEP` | `VERIFIED_MEANINGFUL` | 515.15 added daily per-bed-line ASTM C1621 and C1712 testing before Table 515.15-1 (2019 p.383 vs 2023 p.431). |
| O054 | 509 | changed | 509.03 (p.306) | 509.03 (p.339) | `KEEP` | `VERIFIED_MEANINGFUL` | 509.03 added handling rules (multiple pickup points, no drop/drag, GFRP max 120 deg F storage) (2023 p.339). |
| O055 | 515 | changed | 515.06 (p.379) | 515.06 (p.426) | `KEEP` | `VERIFIED_MEANINGFUL` | 515.06 added galvanizing (711.02), 509.04 clearance, and prior mill certs for hardware added after Contract Sale (2023 p.426). |
| O056 | 707 | changed | 707.11 (p.728) | 707.11 (p.796) | `KEEP` | `VERIFIED_MEANINGFUL` | 707.11 reduced 54-in & 60-in polymer-precoated spiral rib steel pipe min wall thickness from 0.109 in to 0.079 in (2019 p.728 vs 2023 p.796). |
| O057 | 707 | changed | 707.12 (p.729) | 707.12 (p.797) | `KEEP` | `VERIFIED_MEANINGFUL` | 707.12 reduced 54-in & 60-in metallic coated spiral rib steel pipe min wall thickness from 0.109 in to 0.079 in (2019 p.729 vs 2023 p.797). |
| O058 | 611 | changed | 611.08 (p.460) | 611.08 (p.507) | `KEEP` | `VERIFIED_MEANINGFUL` | 611.08 widened box culvert exterior joint wrap from 9 in (unwaterproofed joints only) to 12 in on all exterior joints (2019 p.460 vs 2023 p.507). |
| O059 | 709 | changed | 709.00 (p.743) | 709.00 (p.813) | `KEEP` | `VERIFIED_MEANINGFUL` | 709.00 changed 12.1 QA sampling to 3x 30-in samples per bar size delivered to ODOT projects (2019 p.743 vs 2023 p.813). |
| O060 | 710 | changed | 710.12 (p.752) | 710.12 (p.822) | `EXCLUDE` | `EXCLUDED_INCORRECT_PAIRING` | 710.12: unchanged Ponderosa Pine diameter sentence merged onto unchanged White Pine table due to missing sentence break after '8-3/4 in.).'. |
| O061 | 509 | changed | 509.10 (p.309) | 509.15 (p.343) | `KEEP` | `VERIFIED_MEANINGFUL` | 509.15 added GFRP reinforcement measurement basis in feet (2023 p.343). |
| O062 | 512 | changed | 512.10 (p.340) | 512.10 (p.380) | `KEEP` | `VERIFIED_MEANINGFUL` | 512.10 made pavement marking removal incidental to pay item Removal of Existing Pavement Marking (2023 p.380). |
| O063 | 512 | changed | 512.03 (p.330) | 512.03 (p.368) | `KEEP` | `VERIFIED_MEANINGFUL` | 512.03 broadened 100-grit sandpaper surface profiling from Epoxy-Urethane sealers only (O071) to all sealers after curing/form removal (2023 p.368). |
| O064 | 732 | changed | 732.01 (p.793) | 732.01 (p.869) | `KEEP` | `VERIFIED_MEANINGFUL` | 732.01 required colored polycarbonate signal heads for specified span/tether/rigid installations (2023 p.869). |
| O065 | 732 | changed | 732.01 (p.793) | 732.01 (p.869) | `EXCLUDE` | `EXCLUDED_FORMATTING_ONLY` | 732.01: 2019 missing period merged 'Ensure that disconnect hangers...' (split into O109) + '3/4' fraction formatting; zero requirement change. |
| O066 | 509 | changed | 509.04 (p.306) | 509.04 (p.339) | `EXCLUDE` | `EXCLUDED_FORMATTING_ONLY` | 509.04: '3 inches' -> '3.0 inches' and metric equivalent '(75 mm [+-0 mm])' dropped; identical requirement. |
| O067 | 512 | changed | 512.09 (p.340) | 512.09 (p.379) | `KEEP` | `VERIFIED_MEANINGFUL` | 512.09 added measurement of pavement marking removal per Item 641 (2023 p.379). |
| O068 | 611 | changed | 611.02 (p.448) | 611.02 (p.494) | `KEEP` | `VERIFIED_MEANINGFUL` | 611.02 required unspecified conduit materials to meet Material Durability Design (2019 p.448 vs 2023 p.494). |
| O069 | 611 | changed | 611.06 (p.457) | - | `KEEP` | `VERIFIED_MEANINGFUL` | 611.06 removed manufacturer-determined compaction level clause (replaced by Supp. 1015 & 85% rule in O032) (2019 p.457). |
| O070 | 509 | changed | 509.08 (p.308) | - | `EXCLUDE` | `EXCLUDED_TABLE_ARTIFACT` | 509.08: typo fix ('matt'->'mat') + terminology change on sentence merged into TABLE 509.08-1 (O031); mortar block rule is still on 2023 p.341. |
| O071 | 512 | changed | 512.03 (p.330) | - | `KEEP` | `VERIFIED_MEANINGFUL` | 512.03 removed Epoxy-Urethane-only qualifier on 100-grit surface profile (broadened to all sealers in O063) (2019 p.330). |
| O072 | 709 | changed | 709.00 (p.743) | 709.00 (p.812) | `KEEP` | `VERIFIED_MEANINGFUL` | 709.00 added requirement that steel bars to be epoxy coated 'are deformed' and updated ASTM A 775 (2019 p.743 vs 2023 p.812). |
| O073 | 509 | changed | 509.10 (p.309) | 509.15 (p.343) | `KEEP` | `VERIFIED_MEANINGFUL` | 509.15 updated weight recalculation table reference from 509.05-1 to Table 509.07-1 and steel reinforcement types (2019 p.309 vs 2023 p.343). |
| O074 | 501 | changed | 501.03 (p.280) | 501.03 (p.312) | `KEEP` | `VERIFIED_MEANINGFUL` | 501.03 added 30-day payment hold (109.10) after OMM notification & documentation receipt (2023 p.312). |
| O075 | 509 | changed | 509.02 (p.306) | - | `KEEP` | `VERIFIED_MEANINGFUL` | 509.02 removed old 709.15 metal bar support options sentence (replaced by Table 509.08-1) (2019 p.306). |
| O076 | 611 | changed | 611.03 (p.454) | - | `KEEP` | `VERIFIED_MEANINGFUL` | 611.03 removed multiple-cell opening single-span aggregation sentence from Span definition (2019 p.454). |
| O077 | 611 | changed | 611.14 (p.467) | 611.14 (p.516) | `KEEP` | `VERIFIED_MEANINGFUL` | 611.14 required Registered Engineer written documentation of whether every Table 611.14 defect is present or not (2019 p.467 vs 2023 p.516). |
| O078 | 509 | changed | 509.10 (p.309) | 509.15 (p.343) | `KEEP` | `VERIFIED_MEANINGFUL` | 509.15 added measurement of GFRP Reinforcement by total length in feet per bar size (2023 p.343). |
| O079 | 611 | changed | 611.03 (p.453) | 611.03 (p.500) | `KEEP` | `VERIFIED_MEANINGFUL` | 611.03 added Material Durability Design (75-year empirical design life) definition (2023 p.500). |
| O080 | 509 | changed | 509.03 (p.306) | 509.03 (p.339) | `KEEP` | `VERIFIED_MEANINGFUL` | 509.03 updated storage rule to 'Keep the reinforcement covered...' (paired with tarp/cover rule in O048) (2019 p.306 vs 2023 p.339). |
| O081 | 732 | changed | 732.06 (p.799) | 732.06 (p.876) | `EXCLUDE` | `EXCLUDED_WORDING_ONLY` | 732.06: editorial rewording of 2-inch pushbutton dimension ('smallest dimension' -> 'across in at least one dimension'); substantive changes captured in O022/O093. |
| O082 | 509 | changed | 509.07 (p.308) | 509.07 (p.340) | `EXCLUDE` | `EXCLUDED_QUESTIONABLE_FRAGMENT` | 509.07: old_text truncated mid-parenthesis ('45M and 55M) reinforcing steel bars...') due to 'Nos.' period split; #14/#18/#20 mechanical splice rules covered by O004 & O009. |
| O083 | 516 | changed | 516.03 (p.389) | - | `KEEP` | `VERIFIED_MEANINGFUL` | 516.03 removed requirement to coat steel bearings attached to structural steel per Items 513 & 514 (replaced by O107) (2019 p.389). |
| O084 | 611 | changed | 611.02 (p.452) | 611.02 (p.498) | `EXCLUDE` | `EXCLUDED_TABLE_ARTIFACT` | 611.02: 2023 PDF typo '03.02.A' + dot-leader wrap merged lines 703.02.A and 703.17.A; no material requirement change. |
| O085 | 611 | changed | 611.02 (p.448) | - | `KEEP` | `VERIFIED_MEANINGFUL` | 611.02 removed old 'meets the performance requirements' sentence (replaced by Supp. 1086 & Material Durability Design) (2019 p.448). |
| O086 | 611 | changed | 611.06 (p.457) | - | `KEEP` | `VERIFIED_MEANINGFUL` | 611.06 removed manufacturer's-recommendation compaction sentence (replaced by O032) (2019 p.457). |
| O087 | 512 | changed | 512.10 (p.341) | 512.10 (p.380) | `KEEP` | `VERIFIED_MEANINGFUL` | 512.10 added pay item '512 Linear Feet of Removal of Existing Pavement Marking' (2019 p.341 vs 2023 p.380). |
| O088 | 732 | changed | 732.01 (p.793) | 732.01 (p.869) | `KEEP` | `VERIFIED_MEANINGFUL` | 732.01 added min wall thickness 0.11 in (2.79 mm) for polycarbonate signal heads (2023 p.869). |
| O089 | 611 | changed | 611.04 (p.456) | 611.04 (p.502) | `KEEP` | `VERIFIED_MEANINGFUL` | 611.04 added 14-day prior written notice to Engineer before work begins (2023 p.502). |
| O090 | 611 | changed | 611.13 (p.465) | 611.13 (p.513) | `KEEP` | `VERIFIED_MEANINGFUL` | 611.13 required Registered Engineer written documentation of whether Table 611.13 defects are present or not (2019 p.465 vs 2023 p.513). |
| O091 | 707 | changed | 707.62 (p.737) | 707.62 (p.806) | `EXCLUDE` | `EXCLUDED_FORMATTING_ONLY` | 707.62: period changed to colon after 'modification:' merged existing sentence 9.1 (already present on 2019 p.737); zero requirement change. |
| O092 | 725 | changed | 725.21 (p.779) | 725.21 (p.854) | `KEEP` | `VERIFIED_MEANINGFUL` | 725.21 specified AASHTO LTS-6 (2013) and exempted 40% hand-hole width criterion of 11.9.2 (2019 p.779 vs 2023 p.854). |
| O093 | 732 | changed | 732.06 (p.799) | - | `KEEP` | `VERIFIED_MEANINGFUL` | 732.06 removed old 5-lb (22.5 N) max pushbutton operating force limit (lowered to 3.5 lb in O022) (2019 p.799). |
| O094 | 509 | changed | 509.07 (p.308) | - | `EXCLUDE` | `EXCLUDED_QUESTIONABLE_FRAGMENT` | 509.07: broken fragment ('Splice Nos. 14 and 18 (Nos.') from duplicate 2019 sentence split at 'Nos.'. |
| O095 | 501 | changed | 501.05 (p.283) | 501.05 (p.317) | `EXCLUDE` | `EXCLUDED_WORDING_ONLY` | 501.05: editorial rephrasing ('public welfare, or life, health or property' -> 'property or the welfare, life, or health of any individual'). |
| O096 | 512 | changed | 512.03 (p.330) | 512.03 (p.369) | `EXCLUDE` | `EXCLUDED_FORMATTING_ONLY` | 512.03: 2019 missing period split abrasive-blasting sentence into O117 and O096; identical 48h and 6h rain rules. |
| O097 | 515 | changed | 515.10 (p.381) | 515.10 (p.427) | `KEEP` | `VERIFIED_MEANINGFUL` | 515.10 added annual casting bed loss verification & QCP update requirement (2023 p.427). |
| O098 | 611 | changed | 611.04 (p.455) | 611.04 (p.502) | `KEEP` | `VERIFIED_MEANINGFUL` | 611.04 added CA-P-1A conduit installation plan items 3 & 4 (Bedding/Backfill compaction, height of cover) (2023 p.502). |
| O099 | 611 | changed | 611.04 (p.455) | 611.04 (p.502) | `KEEP` | `VERIFIED_MEANINGFUL` | 611.04 prohibited conduit/drainage work without an updated, manufacturer-signed & accepted installation plan (2023 p.502). |
| O100 | 611 | changed | 611.05 (p.457) | 611.05 (p.504) | `KEEP` | `VERIFIED_MEANINGFUL` | 611.05 added full-width/length firm trench bed requirement for conduits & drainage structures (2023 p.504). |
| O101 | 509 | changed | 509.03 (p.306) | 509.03 (p.339) | `KEEP` | `VERIFIED_MEANINGFUL` | 509.03 added field repair cross-references for epoxy, galvanized (711.02), and GFRP reinforcement (2023 p.339). |
| O102 | 509 | changed | 509.04 (p.306) | 509.04 (p.339) | `EXCLUDE` | `EXCLUDED_FORMATTING_ONLY` | 509.04: '1 1/2' -> '1.5' and metric equivalent dropped; identical requirement. |
| O103 | 509 | changed | 509.04 (p.306) | 509.04 (p.339) | `EXCLUDE` | `EXCLUDED_FORMATTING_ONLY` | 509.04: '2 1/2' -> '2.5' and metric equivalent dropped; identical requirement. |
| O104 | 509 | changed | 509.04 (p.306) | 509.04 (p.339) | `EXCLUDE` | `EXCLUDED_FORMATTING_ONLY` | 509.04: '2 1/2' -> '2.5' and metric equivalent dropped; identical requirement. |
| O105 | 509 | changed | 509.04 (p.306) | 509.04 (p.339) | `EXCLUDE` | `EXCLUDED_FORMATTING_ONLY` | 509.04: '2' -> '2.0' and metric equivalent dropped; identical requirement. |
| O106 | 512 | changed | 512.03 (p.330) | 512.03 (p.369) | `KEEP` | `VERIFIED_MEANINGFUL` | 512.03 added 12-hour post-rain wait period before sealer application (2023 p.369). |
| O107 | 516 | changed | 516.03 (p.389) | 516.03 (p.437) | `KEEP` | `VERIFIED_MEANINGFUL` | 516.03 required coating exposed steel bearings attached to structural steel to match adjoining structural steel (2023 p.437). |
| O108 | 611 | changed | 611.04 (p.454) | 611.04 (p.500) | `KEEP` | `VERIFIED_MEANINGFUL` | 611.04 added shop drawing submittal limited to C&MS 706.051, 706.052, 706.053 (2023 p.500). |
| O109 | 732 | changed | 732.01 (p.793) | 732.01 (p.869) | `EXCLUDE` | `EXCLUDED_FORMATTING_ONLY` | 732.01: sentence already existed in 2019 p.793 (unpunctuated before 'Tethered heads'); period added in 2023 p.869. |
| O110 | 732 | changed | 732.01 (p.793) | - | `KEEP` | `VERIFIED_MEANINGFUL` | 732.01 removed conditional polycarbonate signal head coloring sentence (replaced by O064) (2019 p.793). |
| O111 | 611 | changed | 611.13 (p.465) | 611.13 (p.514) | `KEEP` | `VERIFIED_MEANINGFUL` | 611.13 added requirement for written documentation of evaluations performed of all defects and repairs (2023 p.514). |
| O112 | 611 | changed | 611.02 (p.450) | - | `EXCLUDE` | `EXCLUDED_TABLE_ARTIFACT` | 611.02: dot-leader line shift falsely pairs '706.05 Vitrified clay pipe', '706.08 Polymer-precoated...', '707.11 Bituminous lined...'. |
| O113 | 709 | changed | 709.00 (p.743) | 709.00 (p.812) | `KEEP` | `VERIFIED_MEANINGFUL` | 709.00 added requirement that mechanical splices of epoxy coated bars comply with 709.19 (2023 p.812). |
| O114 | 509 | added | - | 509.13 (p.342) | `KEEP` | `VERIFIED_MEANINGFUL` | 509.13 added Chromium Steel Reinforcement bar support & tie electrical isolation rule (2023 p.342). |
| O115 | 509 | added | - | 509.14 (p.342) | `KEEP` | `VERIFIED_MEANINGFUL` | 509.14 added Stainless Steel Reinforcement bar support & tie electrical isolation rule (2023 p.342). |
| O116 | 509 | changed | 509.10 (p.309) | 509.15 (p.342) | `KEEP` | `VERIFIED_MEANINGFUL` | 509.15 expanded pound measurement from Epoxy Coated only to include Galvanized, Chromium, and Stainless Steel (2019 p.309 vs 2023 p.342). |
| O117 | 512 | changed | 512.03 (p.330) | 512.03 (p.369) | `EXCLUDE` | `EXCLUDED_FORMATTING_ONLY` | 512.03: sentence already existed in 2019 p.330 (unpunctuated before 'Do not apply'); period added in 2023 p.369. |
| O118 | 611 | changed | 611.02 (p.448) | 611.02 (p.494) | `KEEP` | `VERIFIED_MEANINGFUL` | 611.02 broadened installation-procedure variation notice to drainage structures and Bedding/Backfill (2019 p.448 vs 2023 p.494). |
| O119 | 709 | changed | 709.00 (p.743) | - | `KEEP` | `VERIFIED_MEANINGFUL` | 709.00 removed 12.1 Director-specified test/sampling site sentence (replaced by O059) (2019 p.743). |
| O120 | 725 | changed | 725.21 (p.782) | 725.21 (p.857) | `KEEP` | `VERIFIED_MEANINGFUL` | 725.21 removed 20x galvanized cable sheave diameter rule (stainless steel 25x only remains) (2019 p.782 vs 2023 p.857). |
| O121 | 501 | changed | 501.05 (p.281) | 501.05 (p.314) | `KEEP` | `VERIFIED_MEANINGFUL` | 501.05 added 'Do not include calculations unless requested by the railroad or the Engineer' (2023 p.314). |
| O122 | 509 | changed | 509.01 (p.306) | 509.01 (p.338) | `KEEP` | `VERIFIED_MEANINGFUL` | 509.01 expanded Item 509 scope to uncoated, epoxy, galvanized, chromium, stainless, and GFRP reinforcement (2019 p.306 vs 2023 p.338). |
| O123 | 516 | changed | 516.08 (p.391) | 516.08 (p.440) | `EXCLUDE` | `EXCLUDED_QUESTIONABLE_FRAGMENT` | 516.08: horizontal measurement clause was not deleted, it moved into new sentence O038 alongside Semi-Integral Abutment seal measurement. |
| O124 | 611 | changed | 611.04 (p.455) | 611.04 (p.502) | `KEEP` | `VERIFIED_MEANINGFUL` | 611.04 required submitting installation plan deviations prior to commencing Work (replacing O125) (2023 p.502). |
| O125 | 611 | changed | 611.04 (p.455) | - | `KEEP` | `VERIFIED_MEANINGFUL` | 611.04 removed during-construction plan revision clause (replaced by pre-work submittal O124) (2019 p.455). |
| O126 | 725 | changed | 725.19 (p.778) | 725.19 (p.853) | `EXCLUDE` | `EXCLUDED_WORDING_ONLY` | 725.19: updated organization name 'American Wood Preservers Association' -> 'American Wood Protection Association' (same AWPA standard). |
| O127 | 515 | changed | 515.15 (p.384) | 515.15 (p.432) | `KEEP` | `VERIFIED_MEANINGFUL` | 515.15 added Item 512.03 requirement for beams sealed with epoxy urethane (2023 p.432). |
| O128 | 515 | changed | 515.15 (p.383) | 515.15 (p.430) | `KEEP` | `VERIFIED_MEANINGFUL` | 515.15 removed sets of two 6x12-in cylinders; requires three 4x8-in cylinders only (2019 p.383 vs 2023 p.430). |
| O129 | 515 | changed | 515.15 (p.384) | - | `KEEP` | `VERIFIED_MEANINGFUL` | 515.15 removed nonshrink grout cavity fill rule (replaced by matching mortar in O050) (2019 p.384). |
| O130 | 611 | changed | 611.04 (p.455) | - | `KEEP` | `VERIFIED_MEANINGFUL` | 611.04 removed 'Ensure the pipe material meets the durability design...' from 611.04.B (2019 p.455). |
| O131 | 611 | changed | 611.14 (p.467) | 611.14 (p.516) | `KEEP` | `VERIFIED_MEANINGFUL` | 611.14 added two new defects to Table 611.14 ('Conduit connections are not fully grouted per 611.10' and 'Conduits protrusions are present') (2023 p.516). |
| O132 | 501 | changed | 501.06 (p.286) | 501.06 (p.320) | `KEEP` | `VERIFIED_MEANINGFUL` | 501.06 added requirement that mill certs for Fracture Critical Materials include FCM statement (2023 p.320). |
| O133 | 512 | changed | 512.10 (p.340) | 512.10 (p.380) | `EXCLUDE` | `EXCLUDED_WORDING_ONLY` | 512.10: editorial clarification adding 'pay item' before 'Removal of Existing Coatings from Concrete'. |
| O134 | 611 | changed | 611.02 (p.449) | 611.02 (p.496) | `EXCLUDE` | `EXCLUDED_TABLE_ARTIFACT` | 611.02: dot-leader line wrap concatenated 706.08 and 707.11 onto one line; neither material was added. |
| O135 | 611 | changed | 611.02 (p.449) | 611.02 (p.495) | `EXCLUDE` | `EXCLUDED_TABLE_ARTIFACT` | 611.02: dot-leader line wrap concatenated 707.35 and 707.42 onto one line; neither material was added. |
| O136 | 611 | changed | 611.02 (p.448) | - | `KEEP` | `VERIFIED_MEANINGFUL` | 611.02 removed 'All listed materials for each conduit type can meet the performance requirements' (2019 p.448). |
| O137 | 706 | changed | 706.05 (p.710) | 706.05 (p.775) | `EXCLUDE` | `EXCLUDED_FORMATTING_ONLY` | 706.05: added 'refer to ASTM C1577:' prefix on box sizes list; ASTM C 1577 was already stated in 706.05 opening sentence. |
| O138 | 706 | changed | 706.13 (p.723) | 706.13 (p.790) | `EXCLUDE` | `EXCLUDED_FORMATTING_ONLY` | 706.13: Supplement 1073 certification sentence already existed on 2019 p.723; 2023 p.790 merely dropped the period after 1073. |
| O139 | 707 | changed | 707.01 (p.724) | 707.01 (p.791) | `KEEP` | `VERIFIED_MEANINGFUL` | 707.01 reduced 54-in metallic-coated steel pipe min wall thickness from 0.109 in to 0.079 in (2019 p.724 vs 2023 p.791). |
| O140 | 709 | changed | 709.00 (p.743) | 709.00 (p.812) | `EXCLUDE` | `EXCLUDED_FORMATTING_ONLY` | 709.00: sentence split from O072 ('ASTM A 775/A 775M' -> 'ASTM A 775' + period); requirement change is in O072. |
| O141 | 501 | changed | 501.05 (p.282) | 501.05 (p.315) | `KEEP` | `VERIFIED_MEANINGFUL` | 501.05 added 'Do not include calculations unless requested by the Engineer' (non-railroad structures) (2023 p.315). |
| O142 | 509 | changed | 509.02 (p.306) | 509.02 (p.338) | `EXCLUDE` | `EXCLUDED_WORDING_ONLY` | 509.02: terminology update 'reinforcing steel' -> 'concrete reinforcement' (substantive scope expansion is in O041 & O122). |
| O143 | 509 | changed | 509.08 (p.308) | 509.08 (p.341) | `KEEP` | `VERIFIED_MEANINGFUL` | 509.08 added mandatory reference to Table 509.08-1 for allowable support materials (2023 p.341). |
| O144 | 509 | changed | 509.08 (p.308) | 509.08 (p.341) | `KEEP` | `VERIFIED_MEANINGFUL` | 509.08 replaced generic 'metal supports' with explicit 'epoxy coated, galvanized, stainless steel' supports (2019 p.308 vs 2023 p.341). |
| O145 | 516 | changed | 516.03 (p.389) | 516.03 (p.437) | `KEEP` | `VERIFIED_MEANINGFUL` | 516.03 added option to metallize bearings with 100% zinc wire in addition to galvanizing per 711.02 (2019 p.389 vs 2023 p.437). |
| O146 | 611 | changed | 611.04 (p.455) | 611.04 (p.502) | `KEEP` | `VERIFIED_MEANINGFUL` | 611.04 added CA-P-3A drainage structure plan item 3 (Bedding/Backfill compaction density/depth) (2023 p.502). |
| O147 | 611 | changed | 611.13 (p.465) | - | `KEEP` | `VERIFIED_MEANINGFUL` | 611.13 removed 'Provide all recorded defects and the recommended repairs...' (replaced by written evaluations O111) (2019 p.465). |
| O148 | 732 | changed | 732.01 (p.793) | 732.01 (p.869) | `KEEP` | `VERIFIED_MEANINGFUL` | 732.01 required cutaway visors unless specified otherwise with all signal heads (2019 p.793 vs 2023 p.869). |
| O149 | 611 | changed | 611.02 (p.452) | - | `EXCLUDE` | `EXCLUDED_TABLE_ARTIFACT` | 611.02: dot-leader wrap merged 703.17.A into O084; 703.17.A for 304 aggregate is still present on 2023 p.498. |
| O150 | 611 | changed | 611.04 (p.454) | 611.04 (p.500) | `KEEP` | `VERIFIED_MEANINGFUL` | 611.04 updated calculation submittal scope to 'all conduit materials as required below' & dropped 706.02 shop drawings (2019 p.454 vs 2023 p.500). |
| O151 | 509 | changed | 509.07 (p.308) | 509.07 (p.340) | `EXCLUDE` | `EXCLUDED_WORDING_ONLY` | 509.07: editorial 'only as specified' -> 'as specified in the Plans'. |
| O152 | 509 | changed | 509.10 (p.309) | 509.15 (p.343) | `EXCLUDE` | `EXCLUDED_WORDING_ONLY` | 509.10->509.15: terminology 'reinforcing steel' -> 'respective steel reinforcement types' + dropped '(kilograms)'; substantive measurement expansion captured in O116/O047/O061/O078. |
| O153 | 611 | changed | 611.04 (p.455) | - | `KEEP` | `VERIFIED_MEANINGFUL` | 611.04 removed un-dated item '2. Completed CA-P-3A Drainage Structure Installation Plan Form 3.' (replaced by O162) (2019 p.455). |
| O154 | 611 | changed | 611.13 (p.465) | 611.13 (p.513) | `KEEP` | `VERIFIED_MEANINGFUL` | 611.13 added explicit requirement to record any other identified conduit defects (2023 p.513). |
| O155 | 516 | changed | 516.03 (p.389) | 516.03 (p.437) | `KEEP` | `VERIFIED_MEANINGFUL` | 516.03 added bearing coating repair requirement per 711.02 for metallized or galvanized bearings (2023 p.437). |
| O156 | 509 | changed | 509.08 (p.308) | 509.08 (p.341) | `EXCLUDE` | `EXCLUDED_WORDING_ONLY` | 509.08: terminology 'reinforcing steel' -> 'concrete reinforcement' + dropped '(1.2 m)'; identical 4-ft spacing. |
| O157 | 512 | changed | 512.03 (p.330) | 512.03 (p.369) | `KEEP` | `VERIFIED_MEANINGFUL` | 512.03 prohibited applying concrete sealer to surfaces with moisture (2023 p.369). |
| O158 | 512 | changed | 512.04 (p.333) | - | `KEEP` | `VERIFIED_MEANINGFUL` | 512.04 removed 'The cost of removal is incidental to the Work' for pavement markings (now paid under 512.10/641) (2019 p.333). |
| O159 | 512 | changed | 512.06 (p.336) | - | `KEEP` | `VERIFIED_MEANINGFUL` | 512.06 removed 'The cost of removal is incidental to the Work' for pavement markings (now paid under 512.10/641) (2019 p.336). |
| O160 | 516 | changed | 516.09 (p.392) | 516.09 (p.440) | `KEEP` | `VERIFIED_MEANINGFUL` | 516.09 removed pay item '516 Foot (Meter) Folder Copper Strip ___' (2019 p.392 vs 2023 p.440). |
| O161 | 611 | changed | 611.03 (p.453) | - | `KEEP` | `VERIFIED_MEANINGFUL` | 611.03 removed old 'Design Service Life' definition (replaced by Material Durability Design O079) (2019 p.453). |
| O162 | 611 | changed | 611.04 (p.455) | 611.04 (p.502) | `KEEP` | `VERIFIED_MEANINGFUL` | 611.04 added '1. Completed CA-P-3A Drainage Structure Installation Plan Form dated 07-16-21' (2023 p.502). |
| O163 | 709 | changed | 709.00 (p.743) | - | `KEEP` | `VERIFIED_MEANINGFUL` | 709.00 removed Director color approval sentence (replaced by inspection-facilitating color rule) (2019 p.743). |
| O164 | 725 | changed | 725.21 (p.781) | 725.21 (p.856) | `KEEP` | `VERIFIED_MEANINGFUL` | 725.21 removed galvanized steel hoisting cable option for light towers (stainless steel only) (2019 p.781 vs 2023 p.856). |
| O165 | 509 | changed | 509.03 (p.306) | 509.03 (p.339) | `KEEP` | `VERIFIED_MEANINGFUL` | 509.03 expanded cleanliness check before concrete placement from 'loose rust' to 'dirt, oil, grease, and rust' (2019 p.306 vs 2023 p.339). |
| O166 | 509 | changed | 509.06 (p.308) | 509.06 (p.340) | `EXCLUDE` | `EXCLUDED_WORDING_ONLY` | 509.06: terminology 'approval of reinforcing steel' -> 'acceptance of concrete reinforcement'. |
| O167 | 509 | changed | 509.10 (p.309) | 509.15 (p.343) | `KEEP` | `VERIFIED_MEANINGFUL` | 509.15 expanded Contractor pay dispute recalculation to cover weights or lengths (GFRP) (2019 p.309 vs 2023 p.343). |
| O168 | 611 | changed | 611.02 (p.449) | 611.02 (p.495) | `EXCLUDE` | `EXCLUDED_TABLE_ARTIFACT` | 611.02: dot-leader shift mislabels 707.65 Polypropylene as '707.35'; real change captured in O045/O046 (707.65). |
| O169 | 611 | changed | 611.02 (p.450) | - | `EXCLUDE` | `EXCLUDED_TABLE_ARTIFACT` | 611.02: dot-leader shift mislabels SS 938 Steel Reinforced Thermoplastic Pipe as 'SS 938 Ductile iron pipe (sanitary)'; real change in O020/O203. |
| O170 | 611 | changed | 611.04 (p.455) | 611.04 (p.501) | `KEEP` | `VERIFIED_MEANINGFUL` | 611.04 added '1. Completed CA-P-1A Conduit Installation Plan Form dated 07-16-21' (2023 p.501). |
| O171 | 710 | changed | 710.16 (p.752) | 710.16 (p.823) | `EXCLUDE` | `EXCLUDED_FORMATTING_ONLY` | 710.16: sentence already existed on 2019 p.752 (missing period before 'Furnish posts'); period added in 2023 p.823. |
| O172 | 512 | changed | 512.03 (p.330) | 512.03 (p.369) | `EXCLUDE` | `EXCLUDED_FORMATTING_ONLY` | 512.03: typo cleanup 'twelve and (12) hours' -> '12'; identical 12-to-48 hour window. |
| O173 | 515 | changed | 515.18 (p.386) | 515.18 (p.434) | `KEEP` | `VERIFIED_MEANINGFUL` | 515.18 added camber exception clause to prestressed member rejection rule (2019 p.386 vs 2023 p.434). |
| O174 | 611 | changed | 611.02 (p.449) | 611.02 (p.496) | `EXCLUDE` | `EXCLUDED_TABLE_ARTIFACT` | 611.02: dot-leader shift mispairs '707.42 Polyvinyl chloride profile wall pipe' with '707.43 Polyvinyl chloride solid wall pipe'; all three PVC items unchanged in Type D. |
| O175 | 611 | changed | 611.02 (p.448) | 611.02 (p.494) | `KEEP` | `VERIFIED_MEANINGFUL` | 611.02 replaced 'durability only' with 'the Material Durability Design' (2019 p.448 vs 2023 p.494). |
| O176 | 611 | changed | 611.04 (p.454) | 611.04 (p.501) | `EXCLUDE` | `EXCLUDED_WORDING_ONLY` | 611.04: editorial tightening removing trailing phrase 'to ensure the performance of this specification'. |
| O177 | 509 | changed | 509.04 (p.306) | 509.04 (p.339) | `EXCLUDE` | `EXCLUDED_WORDING_ONLY` | 509.04: terminology 'reinforcing steel' -> 'concrete reinforcement'. |
| O178 | 602 | changed | 602.03 (p.426) | - | `EXCLUDE` | `EXCLUDED_QUESTIONABLE_FRAGMENT` | 602.03: isolated generic sentence 'Department acceptance is not required.' from deleted 602.03.E.8 already represented by O001/O002/O029. |
| O179 | 611 | changed | 611.04 (p.454) | 611.04 (p.501) | `KEEP` | `VERIFIED_MEANINGFUL` | 611.04 changed 706.02 special design submittal from shop drawings + calculations to special structural design calculations (2019 p.454 vs 2023 p.501). |
| O180 | 611 | changed | 611.04 (p.455) | - | `KEEP` | `VERIFIED_MEANINGFUL` | 611.04 removed un-dated '2. Completed CA-P-1A Conduit Installation Plan Form.' (replaced by O170) (2019 p.455). |
| O181 | 707 | changed | 707.18 (p.731) | 707.18 (p.799) | `EXCLUDE` | `EXCLUDED_FORMATTING_ONLY` | 707.18: leading zero dropped ('0.064 inch' -> '.064 inch'). |
| O182 | 707 | changed | 707.19 (p.731) | 707.19 (p.799) | `EXCLUDE` | `EXCLUDED_FORMATTING_ONLY` | 707.19: leading zero dropped ('0.064 inch' -> '.064 inch'). |
| O183 | 707 | changed | 707.20 (p.731) | 707.20 (p.799) | `EXCLUDE` | `EXCLUDED_FORMATTING_ONLY` | 707.20: leading zero dropped ('0.064 inch' -> '.064 inch'). |
| O184 | 710 | changed | 710.14 (p.752) | 710.14 (p.823) | `KEEP` | `VERIFIED_MEANINGFUL` | 710.14 changed pressure-treated post standard from AASHTO M 168 to AASHTO M 133 (2019 p.752 vs 2023 p.823). |
| O185 | 732 | changed | 732.01 (p.793) | 732.01 (p.869) | `EXCLUDE` | `EXCLUDED_WORDING_ONLY` | 732.01: editorial removal of ', as specified in the plans' with identical color codes. |
| O186 | 732 | changed | 732.06 (p.799) | 732.06 (p.876) | `KEEP` | `VERIFIED_MEANINGFUL` | 732.06 added black Color 17038 option alongside yellow Color 13655 for pushbutton housings (2019 p.799 vs 2023 p.876). |
| O187 | 611 | changed | 611.02 (p.449) | 611.02 (p.496) | `EXCLUDE` | `EXCLUDED_TABLE_ARTIFACT` | 611.02: dot-leader shift glued preceding line spec '707.51' onto 'Corrugated Polypropylene Smooth Lined Pipe' (actually 707.65). |
| O188 | 611 | changed | 611.02 (p.449) | 611.02 (p.495) | `EXCLUDE` | `EXCLUDED_TABLE_ARTIFACT` | 611.02: dot-leader wrap merged 706.08 and 707.11; no requirement change. |
| O189 | 611 | changed | 611.02 (p.449) | 611.02 (p.496) | `EXCLUDE` | `EXCLUDED_TABLE_ARTIFACT` | 611.02: dot-leader wrap merged 707.35 and 707.42 (Type B); no requirement change. |
| O190 | 611 | changed | 611.02 (p.450) | 611.02 (p.497) | `EXCLUDE` | `EXCLUDED_TABLE_ARTIFACT` | 611.02: dot-leader wrap merged 707.33 and 707.42 (Type C); no requirement change. |
| O191 | 611 | changed | 611.02 (p.451) | 611.02 (p.497) | `EXCLUDE` | `EXCLUDED_TABLE_ARTIFACT` | 611.02: dot-leader wrap merged 707.41 and 707.42 (Type E); no requirement change. |
| O192 | 611 | changed | 611.02 (p.449) | - | `EXCLUDE` | `EXCLUDED_TABLE_ARTIFACT` | 611.02: false removal of 707.11 caused by dot-leader merge in O188; 707.11 is unchanged on 2023 p.495-496. |
| O193 | 611 | changed | 611.02 (p.450) | - | `EXCLUDE` | `EXCLUDED_TABLE_ARTIFACT` | 611.02: false removal of 707.42 (Type B) caused by dot-leader merge in O189; 707.42 is unchanged on 2023 p.496. |
| O194 | 611 | changed | 611.02 (p.450) | - | `EXCLUDE` | `EXCLUDED_TABLE_ARTIFACT` | 611.02: false removal of 707.42 (Type C) caused by dot-leader merge in O190; 707.42 is unchanged on 2023 p.496. |
| O195 | 611 | changed | 611.02 (p.451) | - | `EXCLUDE` | `EXCLUDED_TABLE_ARTIFACT` | 611.02: false removal of 707.42 (Type E) caused by dot-leader merge in O191; 707.42 is unchanged on 2023 p.497. |
| O196 | 611 | changed | 611.02 (p.449) | - | `EXCLUDE` | `EXCLUDED_TABLE_ARTIFACT` | 611.02: dot-leader shift mislabels removed 707.69 Triple Wall Pipe as '707.65' (Type A); real removal captured in O033. |
| O197 | 509 | changed | 509.05 (p.307) | 509.05 (p.339) | `EXCLUDE` | `EXCLUDED_WORDING_ONLY` | 509.05: terminology 'reinforcing steel' -> 'concrete reinforcement' and dropped '(509.05-1M)' metric table reference. |
| O198 | 516 | changed | 516.03 (p.389) | 516.03 (p.437) | `KEEP` | `VERIFIED_MEANINGFUL` | 516.03 added option to galvanize expansion joint metal parts per 711.02 in addition to zinc metallizing (2019 p.389 vs 2023 p.437). |
| O199 | 611 | changed | 611.02 (p.449) | 611.02 (p.496) | `EXCLUDE` | `EXCLUDED_TABLE_ARTIFACT` | 611.02: dot-leader shift mislabels 707.85 Steel Reinforced Thermoplastic Pipe as '707.85 Ductile iron pipe (sanitary)' (Type B); real change in O020/O203. |
| O200 | 611 | changed | 611.02 (p.449) | 611.02 (p.496) | `EXCLUDE` | `EXCLUDED_TABLE_ARTIFACT` | 611.02: dot-leader shift mislabels SS 938->707.85 change on 'Ductile iron pipe (sanitary)' (actually Steel Reinforced Thermoplastic Pipe); real change in O020/O203. |
| O201 | 611 | changed | 611.02 (p.449) | - | `EXCLUDE` | `EXCLUDED_TABLE_ARTIFACT` | 611.02: dot-leader shift mislabels removed 707.69 Triple Wall Pipe as '707.65' (Type B); real removal captured in O033. |
| O202 | 611 | changed | 611.02 (p.450) | - | `EXCLUDE` | `EXCLUDED_TABLE_ARTIFACT` | 611.02: dot-leader shift mislabels removed 707.69 Triple Wall Pipe as '707.65' (Type C); real removal captured in O033. |
| O203 | 611 | changed | 611.03 (p.453) | 611.03 (p.500) | `KEEP` | `VERIFIED_MEANINGFUL` | 611.03 updated Plastic Conduit material list: replaced SS 938 with 707.85 (2019 p.453 vs 2023 p.500). |
| O204 | 710 | changed | 710.12 (p.751) | 710.12 (p.822) | `EXCLUDE` | `EXCLUDED_INCORRECT_PAIRING` | 710.12: partial split where 'square-sawed' moved into new AASHTO M 168 sentence captured incorrectly inside O034; standalone row misleads by omitting sawed posts. |
| O205 | 509 | changed | 509.04 (p.306) | 509.04 (p.339) | `EXCLUDE` | `EXCLUDED_WORDING_ONLY` | 509.04: terminology 'reinforcing steel' -> 'concrete reinforcement'. |
| O206 | 509 | changed | 509.04 (p.306) | 509.04 (p.339) | `EXCLUDE` | `EXCLUDED_WORDING_ONLY` | 509.04: terminology 'reinforcing steel' -> 'concrete reinforcement'. |
| O207 | 509 | changed | 509.05 (p.307) | 509.05 (p.339) | `EXCLUDE` | `EXCLUDED_WORDING_ONLY` | 509.05: terminology 'reinforcing steel' -> 'concrete reinforcement'. |
| O208 | 515 | changed | 515.06 (p.380) | 515.06 (p.426) | `KEEP` | `VERIFIED_MEANINGFUL` | 515.06 added 'including Contractor supplied hardware' to prestressed member shop drawing requirements (2019 p.380 vs 2023 p.426). |
| O209 | 516 | changed | 516.04 (p.389) | 516.04 (p.437) | `EXCLUDE` | `EXCLUDED_TABLE_ARTIFACT` | 516.04: Unicode ellipsis dot-leader merged '711.10' and 'Non-Shrink,Non-Metallic Grout ... 705.20' into '* Fabricated...'; 705.20 unchanged on 2023 p.437. |
| O210 | 611 | changed | 611.02 (p.451) | 611.02 (p.497) | `EXCLUDE` | `EXCLUDED_TABLE_ARTIFACT` | 611.02: dot-leader shift mislabels Vitrified clay pipe (706.08) with spec '706.07' (Concrete drain tile). |
| O211 | 611 | changed | 611.02 (p.448) | 611.02 (p.494) | `EXCLUDE` | `EXCLUDED_WORDING_ONLY` | 611.02: terminology 'pipe ... size' -> 'conduit material ... conduit size'. |
| O212 | 611 | changed | 611.13 (p.465) | 611.13 (p.514) | `EXCLUDE` | `EXCLUDED_FORMATTING_ONLY` | 611.13: cross-reference notation 'SS902' -> '902' (same Supplemental Specification 902). |
| O213 | 709 | changed | 709.00 (p.743) | 709.00 (p.812) | `EXCLUDE` | `EXCLUDED_WORDING_ONLY` | 709.00: title wording 'Epoxy Coated Reinforcing Steel.' -> 'Epoxy Coated Steel Reinforcement.'. |
| O214 | 732 | changed | 732.04 (p.795) | 732.04 (p.871) | `KEEP` | `VERIFIED_MEANINGFUL` | 732.04 made optical assembly mandatory on LED arrow modules as well as ball modules (2019 p.795 vs 2023 p.871). |
| O215 | 611 | changed | 611.02 (p.448) | 611.02 (p.495) | `EXCLUDE` | `EXCLUDED_TABLE_ARTIFACT` | 611.02: dot-leader shift falsely reads '706.08 Corrugated steel conduits' -> '706.053 Corrugated steel conduits' (Corrugated steel is 707.01/02; 706.08 Vitrified clay was removed from Type A). |
| O216 | 706 | changed | 706.05 (p.711) | 706.05 (p.776) | `EXCLUDE` | `EXCLUDED_FORMATTING_ONLY` | 706.051: 2023 PDF typo ('701.13' -> '70113'); no requirement change. |
| O217 | 501 | changed | 501.03 (p.280) | 501.03 (p.312) | `KEEP` | `VERIFIED_MEANINGFUL` | 501.03 updated fabricator written notification recipients from 'DCA and OMM' to 'DCE, DET and OMM' (2019 p.280 vs 2023 p.312). |
| O218 | 515 | changed | 515.06 (p.380) | 515.06 (p.426) | `KEEP` | `VERIFIED_MEANINGFUL` | 515.06 added 'contractor supplied items' to required prestressed member shop drawing details (2019 p.380 vs 2023 p.426). |
| O219 | 732 | changed | 732.21 (p.803) | 732.21 (p.881) | `KEEP` | `VERIFIED_MEANINGFUL` | 732.21 changed signal material approval list reference from 'TAP List' to 'QPL' (2019 p.803 vs 2023 p.881). |
| O220 | 512 | changed | 512.02 (p.329) | 512.02 (p.366) | `EXCLUDE` | `EXCLUDED_TABLE_ARTIFACT` | 512.02: dot-leader shift merged 705.15 / 705.23.A / Non-epoxy Sealer lines; 512.02 sealer spec numbers unchanged on 2023 p.366. |
| O221 | 611 | changed | 611.02 (p.451) | 611.02 (p.497) | `EXCLUDE` | `EXCLUDED_TABLE_ARTIFACT` | 611.02: dot-leader shift dropped '(underdrain outlets)' tag on 707.33 under Type F (whose heading already restricts Type F to underdrain outlets). |
| O222 | 710 | changed | 710.03 (p.746) | 710.03 (p.817) | `EXCLUDE` | `EXCLUDED_FORMATTING_ONLY` | 710.03: line-wrap split at 'Table 710.03-' / '1.' on 2023 p.817; identical text. |
| O223 | 732 | changed | 732.11 (p.800) | 732.11 (p.877) | `EXCLUDE` | `EXCLUDED_WORDING_ONLY` | 732.11: parenthetical example drawing number update '(e.g., TC-81.21, DES.' -> '(e.g., TC-81.22, DES.' truncated mid-example. |
| O224 | 732 | changed | 732.12 (p.801) | 732.12 (p.878) | `EXCLUDE` | `EXCLUDED_WORDING_ONLY` | 732.12: parenthetical example drawing number update '(e.g., TC-81.21, DES.' -> '(e.g., TC-81.22, DES.' truncated mid-example. |
| O225 | 501 | changed | 501.05 (p.286) | 501.05 (p.320) | `EXCLUDE` | `EXCLUDED_FORMATTING_ONLY` | 501.05: cross-reference punctuation '108.06.E.' -> '108.06E.'. |
| O226 | 725 | changed | 725.08 (p.771) | 725.08 (p.845) | `EXCLUDE` | `EXCLUDED_FORMATTING_ONLY` | 725.08: cross-reference punctuation '725.08.B' -> '725.08B'. |
