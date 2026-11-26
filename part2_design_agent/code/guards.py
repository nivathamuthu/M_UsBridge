"""guards.py - code-based safety checks. These are AUTHORITATIVE over the LLM.

Each check returns a list of flag messages (plain text). An empty list means
"no problem found". The agent decides what to do with the flags.
"""

import re

from calc import MAX_CHORD_CAPACITY_KIPS, fmt_num

# Allowed input ranges (inclusive) from the exercise brief:
# key -> (label, units, minimum, maximum)
RANGES = {
    "span_ft": ("Span", "ft", 30, 200),
    "width_ft": ("Width", "ft", 6, 16),
    "live_load_psf": ("Live load", "psf", 60, 150),
}

# Words that suggest vehicle loading. Matched as whole words (so "car" does not
# match "carry"), and a plural "s"/"es" is allowed ("trucks", "buses").
# The check is deliberately cautious: it does not try to understand negation
# ("no vehicles"). A false alarm just sends the request to an engineer.
VEHICLE_WORDS = [
    "vehicle", "vehicular", "truck", "car", "bus", "trailer", "automobile",
    "lorry", "van", "pickup", "tractor", "forklift", "ambulance",
    "fire engine", "golf cart", "snowplow", "snow plow", "motorcycle",
    "highway", "roadway", "axle", "hl-93", "h-20", "hs-20",
]

_VEHICLE_REGEX = re.compile(
    r"\b(?:" + "|".join(re.escape(w) for w in VEHICLE_WORDS) + r")(?:s|es)?\b",
    re.IGNORECASE,
)


def find_vehicle_words(text):
    """Return the sorted, lower-case vehicle words found in the text."""
    return sorted({m.group(0).lower() for m in _VEHICLE_REGEX.finditer(text)})


def check_scope(request_text, use, truss_type, llm_vehicle_flag):
    """Stop conditions about WHAT is being designed.

    A vehicle is flagged if the keyword check finds a vehicle word in the
    request OR the LLM says a vehicle is mentioned OR the use is 'vehicle'.
    Either source alone is enough.
    """
    flags = []

    words = find_vehicle_words(request_text)
    if words or llm_vehicle_flag or use == "vehicle":
        found = ", ".join(words) if words else "none by keyword, flagged by LLM classification"
        flags.append(
            f"Vehicle bridge or vehicle load mentioned ({found}). "
            "This exercise method covers pedestrian loading only. STOP: engineer review required."
        )

    if use is not None and use not in ("pedestrian", "vehicle"):
        flags.append(
            f"Use is '{use}', not pedestrian. STOP: engineer review required."
        )

    if truss_type is not None and truss_type != "pratt pony":
        flags.append(
            f"Truss type is '{truss_type}', not a Pratt pony truss. STOP: engineer review required."
        )

    return flags


def check_ranges(inputs):
    """Check span, width and live load against the allowed ranges (inclusive).

    inputs is a dict with span_ft, width_ft, live_load_psf, dead_load_psf.
    Each flag names the input, its value and the allowed range.
    """
    flags = []
    for key, (label, units, low, high) in RANGES.items():
        value = inputs[key]
        if value < low or value > high:
            flags.append(
                f"{label} ({key}) = {fmt_num(value)} {units} is outside the allowed range "
                f"{low} to {high} {units} (inclusive). STOP: engineer review required."
            )

    # A negative dead load makes no physical sense (the brief gives no range for it).
    if inputs["dead_load_psf"] < 0:
        flags.append(
            f"Dead load (dead_load_psf) = {fmt_num(inputs['dead_load_psf'])} psf is negative. "
            "STOP: engineer review required."
        )
    return flags


def check_chord_force(force_kips):
    """Flag a chord force bigger than the largest chord we can choose."""
    if force_kips > MAX_CHORD_CAPACITY_KIPS:
        return [
            f"Chord force P = {fmt_num(force_kips)} kips exceeds the largest listed chord "
            f"capacity ({MAX_CHORD_CAPACITY_KIPS} kips). No chord selected. "
            "Engineer review required."
        ]
    return []
