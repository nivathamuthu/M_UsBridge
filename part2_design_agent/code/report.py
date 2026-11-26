"""report.py - build the Markdown calculation summary.

This file only FORMATS numbers that calc.py already computed. It never
does engineering math itself. The text is plain ASCII so it prints safely
on any console.
"""

from calc import CHORDS, DEFAULT_DEAD_LOAD_PSF, MAX_CHORD_CAPACITY_KIPS, MIN_HEIGHT_FT, fmt_num
from guards import RANGES

# Row order and labels for the inputs table.
INPUT_LABELS = {
    "span_ft": "Span (L)",
    "width_ft": "Bridge width (b)",
    "live_load_psf": "Live load (LL)",
    "dead_load_psf": "Dead load (DL)",
    "use": "Use",
    "truss_type": "Truss type",
}


def _inputs_table(inputs):
    lines = ["| Input | Value | Units | Source |", "|---|---|---|---|"]
    for key, label in INPUT_LABELS.items():
        if key not in inputs:
            continue
        item = inputs[key]
        value = item["value"]
        shown = fmt_num(value) if isinstance(value, (int, float)) else str(value)
        lines.append(f"| {label} | {shown} | {item['units']} | {item['source']} |")
    return lines


def _assumptions(run_assumptions):
    """Static assumptions plus any assumptions made for THIS run (e.g. truss type)."""
    chord_list = ", ".join(f"{name} = {cap} kips" for name, cap in CHORDS)
    ranges = "; ".join(f"{label.lower()} {low}-{high} {units}"
                       for label, units, low, high in RANGES.values())
    return [f"- {note.rstrip('.')} (source: assumed)." for note in run_assumptions] + [
        "- Exercise-only simplified method. These are NOT real design criteria and not for construction.",
        f"- Dead load is {fmt_num(DEFAULT_DEAD_LOAD_PSF)} psf unless the user gives another value.",
        "- The line-load formula, the height rule and the chord capacities are taken as given in the exercise brief.",
        f"- Chord capacities: {chord_list}.",
        "- 'Lightest' chord = the smallest-capacity chord with capacity >= P (the code sorts the table by capacity).",
        f"- Allowed input ranges (inclusive): {ranges}.",
        "- All numbers are computed by Python code (calc.py), not by the LLM.",
    ]


def _steps(calc):
    """Every step with its formula, the values plugged in, and the result with units."""
    L, b = fmt_num(calc["span_ft"]), fmt_num(calc["width_ft"])
    ll, dl = fmt_num(calc["live_load_psf"]), fmt_num(calc["dead_load_psf"])
    w, m = fmt_num(calc["w_kips_per_ft"]), fmt_num(calc["moment_kip_ft"])
    h, p = fmt_num(calc["height_ft"]), fmt_num(calc["chord_force_kips"])

    lines = [
        f"1. Line load: w = (DL + LL) x b / 2 / 1000 = ({dl} + {ll}) x {b} / 2 / 1000 = **{w} kips/ft**",
        f"2. Maximum moment: M = w x L^2 / 8 = {w} x {L}^2 / 8 = **{m} kip-ft**",
        f"3. Truss height: h = max(L / 10, {MIN_HEIGHT_FT}) = max({L} / 10, {MIN_HEIGHT_FT}) = **{h} ft**",
        f"4. Chord force: P = M / h = {m} / {h} = **{p} kips**",
    ]
    if calc["chord"]:
        lines.append(
            f"5. Chord selection: lightest chord with capacity >= P ({p} kips): "
            f"**{calc['chord']}** (capacity {calc['chord_capacity_kips']} kips)"
        )
    else:
        lines.append(
            f"5. Chord selection: no chord selected, P ({p} kips) is above the largest "
            f"listed capacity ({MAX_CHORD_CAPACITY_KIPS} kips)"
        )
    return lines


def build_report(result):
    """Return the full Markdown summary for one run (a dict made by agent.py)."""
    calc = result["calc"]
    approval = result["approval"]
    flags = result["flags"]

    lines = [
        "# Pedestrian Pratt Pony Truss - Preliminary Calculation Summary",
        "",
        "*Exercise only. Simplified method, not real design criteria.*",
        "",
        f"- **Request:** {result['request']}",
        f"- **Date:** {result['date']}",
        f"- **Run ID:** {result['run_id']}",
        "",
        "## Inputs",
        "",
        *_inputs_table(result["inputs"]),
        "",
        "## Assumptions",
        "",
        *_assumptions(result["assumptions"]),
        "",
        "## Calculation steps",
        "",
    ]

    if calc:
        lines += _steps(calc)
    else:
        lines.append("No calculation was performed because the request was stopped. See the flags below.")

    lines += ["", "## Selected chord", ""]
    if calc and calc["chord"]:
        lines.append(f"**{calc['chord']}** (capacity {calc['chord_capacity_kips']} kips)")
    else:
        lines.append("None selected.")

    lines += ["", "## Flags", ""]
    if flags:
        lines += [f"- {flag}" for flag in flags]
    else:
        lines.append("None.")

    lines += [
        "",
        "## Approval",
        "",
        f"- **Status:** {approval['status']}",
        f"- **Approver:** {approval['approver'] or '(none)'}",
        f"- **Date:** {approval['date'] or '(none)'}",
    ]
    if flags:
        lines.append("- This run is flagged: it can never be approved as final. Send it to an engineer.")

    return "\n".join(lines) + "\n"
