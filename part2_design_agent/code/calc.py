"""calc.py - ALL the engineering math lives here.

Principle: the LLM never computes numbers. Every number in the report comes
from these small, pure functions (same inputs -> same outputs, no I/O).

Simplified method for the exercise only. It is NOT real design criteria.
Formulas, the height rule and the chord list are taken from the exercise brief.
"""

# Dead load used when the user does not give one (psf = pounds per square foot).
DEFAULT_DEAD_LOAD_PSF = 35.0

# Chord sizes and capacities (kips) as given in the exercise brief.
_CHORDS_AS_GIVEN = [
    ("HSS 6x6x1/4", 120),
    ("HSS 6x6x3/8", 175),
    ("HSS 8x8x3/8", 240),
    ("HSS 8x8x1/2", 315),
    ("HSS 10x10x1/2", 400),
]


def sort_chords(chords):
    """Return the chords sorted by capacity, smallest first.

    "Lightest" = the smallest capacity that is still strong enough, so the
    code sorts by capacity itself instead of trusting the order of the list.
    """
    return sorted(chords, key=lambda chord: chord[1])


# The table the rest of the code uses: always sorted by capacity.
CHORDS = sort_chords(_CHORDS_AS_GIVEN)

# The biggest chord we can choose. A chord force above this gets flagged.
MAX_CHORD_CAPACITY_KIPS = CHORDS[-1][1]

# Minimum truss height in feet (the "5" in h = max(L/10, 5)).
MIN_HEIGHT_FT = 5


def fmt_num(x):
    """Format a number for text: up to 6 decimals, trailing zeros removed.

    Examples: 0.75 -> '0.75', 100.0 -> '100', 937.5 -> '937.5'.
    """
    return f"{x:.6f}".rstrip("0").rstrip(".")


def line_load(dead_load_psf, live_load_psf, width_ft):
    """w (kips/ft) = (DL + LL) * width / 2 / 1000"""
    return (dead_load_psf + live_load_psf) * width_ft / 2 / 1000


def max_moment(w_kips_per_ft, span_ft):
    """M (kip-ft) = w * L^2 / 8"""
    return w_kips_per_ft * span_ft ** 2 / 8


def truss_height(span_ft):
    """h (ft) = max(L / 10, 5)"""
    return max(span_ft / 10, MIN_HEIGHT_FT)


def chord_force(moment_kip_ft, height_ft):
    """P (kips) = M / h"""
    return moment_kip_ft / height_ft


def select_chord(force_kips, chords=CHORDS):
    """Return (name, capacity) of the lightest chord with capacity >= force.

    The chords are sorted by capacity here, before selecting, so the answer
    never depends on the order of the list that was passed in.
    Returns (None, None) if even the biggest chord is too weak.
    The comparison is inclusive: a force equal to the capacity is OK.
    """
    for name, capacity in sort_chords(chords):
        if capacity >= force_kips:
            return name, capacity
    return None, None


def calculate(span_ft, width_ft, live_load_psf, dead_load_psf=DEFAULT_DEAD_LOAD_PSF):
    """Run the whole simplified method and return every intermediate value.

    This function does NOT check the allowed ranges - that is guards.py's job.
    It only refuses values that would make the math meaningless.
    """
    for name, value in (("span_ft", span_ft), ("width_ft", width_ft),
                        ("live_load_psf", live_load_psf)):
        if value <= 0:
            raise ValueError(f"{name} must be greater than 0 (got {value})")
    if dead_load_psf < 0:
        raise ValueError(f"dead_load_psf must not be negative (got {dead_load_psf})")

    w = line_load(dead_load_psf, live_load_psf, width_ft)
    m = max_moment(w, span_ft)
    h = truss_height(span_ft)
    p = chord_force(m, h)
    chord_name, chord_capacity = select_chord(p)

    return {
        "span_ft": span_ft,
        "width_ft": width_ft,
        "live_load_psf": live_load_psf,
        "dead_load_psf": dead_load_psf,
        "w_kips_per_ft": w,
        "moment_kip_ft": m,
        "height_ft": h,
        "chord_force_kips": p,
        "chord": chord_name,
        "chord_capacity_kips": chord_capacity,
    }
