# Pedestrian Pratt Pony Truss - Preliminary Calculation Summary

*Exercise only. Simplified method, not real design criteria.*

- **Request:** Pedestrian Pratt pony truss, 100 ft span, 12 ft wide, 90 psf live load.
- **Date:** 25-11-2026
- **Run ID:** ffd540aa

## Inputs

| Input | Value | Units | Source |
|---|---|---|---|
| Span (L) | 100 | ft | user |
| Bridge width (b) | 12 | ft | user |
| Live load (LL) | 90 | psf | user |
| Dead load (DL) | 35 | psf | default |
| Use | pedestrian | - | user |
| Truss type | pratt pony | - | user |

## Assumptions

- Exercise-only simplified method. These are NOT real design criteria and not for construction.
- Dead load is 35 psf unless the user gives another value.
- The line-load formula, the height rule and the chord capacities are taken as given in the exercise brief.
- Chord capacities: HSS 6x6x1/4 = 120 kips, HSS 6x6x3/8 = 175 kips, HSS 8x8x3/8 = 240 kips, HSS 8x8x1/2 = 315 kips, HSS 10x10x1/2 = 400 kips.
- 'Lightest' chord = the smallest-capacity chord with capacity >= P (the code sorts the table by capacity).
- Allowed input ranges (inclusive): span 30-200 ft; width 6-16 ft; live load 60-150 psf.
- All numbers are computed by Python code (calc.py), not by the LLM.

## Calculation steps

1. Line load: w = (DL + LL) x b / 2 / 1000 = (35 + 90) x 12 / 2 / 1000 = **0.75 kips/ft**
2. Maximum moment: M = w x L^2 / 8 = 0.75 x 100^2 / 8 = **937.5 kip-ft**
3. Truss height: h = max(L / 10, 5) = max(100 / 10, 5) = **10 ft**
4. Chord force: P = M / h = 937.5 / 10 = **93.75 kips**
5. Chord selection: lightest chord with capacity >= P (93.75 kips): **HSS 6x6x1/4** (capacity 120 kips)

## Selected chord

**HSS 6x6x1/4** (capacity 120 kips)

## Flags

None.

## Approval

- **Status:** APPROVED
- **Approver:** Demo Engineer
- **Date:** 25-11-2026
