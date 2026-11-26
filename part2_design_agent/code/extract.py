"""extract.py - turn a plain-English request into structured inputs.

Two ways to do it:
  * extract_llm   - ask Claude to return JSON (needs ANTHROPIC_API_KEY and ANTHROPIC_MODEL)
  * extract_regex - simple pattern matching, used with --offline (no API key needed)

The LLM only READS the request. It never calculates anything.
The anthropic package is imported lazily (inside call_claude) so everything
else in this project still works if that import fails on a machine.
"""

import json
import math
import os
import re

import guards

# The fields every extraction returns. None means "not stated / unclear".
FIELDS = ["span_ft", "width_ft", "live_load_psf", "dead_load_psf",
          "use", "truss_type", "vehicle_mentioned"]


class ExtractionError(Exception):
    """Raised when the LLM cannot be called or returns something unusable."""


# --------------------------------------------------------------------------
# Shared clean-up, used for both LLM and regex results
# --------------------------------------------------------------------------

def _to_number(value):
    """Return a finite float, or None if the value is not a usable number."""
    if isinstance(value, bool):          # True/False are not numbers here
        return None
    if isinstance(value, (int, float)):
        number = float(value)
    elif isinstance(value, str):
        try:
            number = float(value.strip())
        except ValueError:
            return None
    else:
        return None
    return number if math.isfinite(number) else None


def _to_text(value):
    """Lower-case stripped string, or None if empty / not a string."""
    if isinstance(value, str) and value.strip():
        return value.strip().lower()
    return None


# Answers that really mean "no truss type was mentioned".
_NO_TYPE_WORDS = ("unknown", "none", "not mentioned", "not stated", "unspecified", "n/a")


def _to_truss(value):
    """Clean up a truss type. The result is one of:
      None          - no type mentioned (the agent will ASSUME Pratt pony)
      "pratt"       - a bare "Pratt truss" (the agent will accept it as Pratt pony)
      "pratt pony"  - stated in full
      anything else - a DIFFERENT type was named (the agent will stop and flag it)
    """
    text = _to_text(value)
    if text is None or text in _NO_TYPE_WORDS or text in ("pony", "pony truss"):
        return None
    if "pratt" in text and "pony" in text:
        return "pratt pony"
    if text in ("pratt", "pratt truss"):
        return "pratt"
    return text


def _to_bool(value):
    """Interpret the LLM's vehicle flag. Only clear 'no' answers mean False."""
    if isinstance(value, str):
        return value.strip().lower() in ("true", "yes", "1")
    return bool(value)


def normalize(data):
    """Make sure the result has exactly the FIELDS, each with a clean type."""
    return {
        "span_ft": _to_number(data.get("span_ft")),
        "width_ft": _to_number(data.get("width_ft")),
        "live_load_psf": _to_number(data.get("live_load_psf")),
        "dead_load_psf": _to_number(data.get("dead_load_psf")),
        "use": _to_text(data.get("use")),
        "truss_type": _to_truss(data.get("truss_type")),
        "vehicle_mentioned": _to_bool(data.get("vehicle_mentioned")),
    }


# --------------------------------------------------------------------------
# LLM extraction (Claude)
# --------------------------------------------------------------------------

SYSTEM_PROMPT = """You extract inputs from a bridge design request.
Reply with ONLY one JSON object and no other text, with exactly these keys:
  span_ft           number or null  (span length in feet)
  width_ft          number or null  (bridge width in feet)
  live_load_psf     number or null  (live load in psf)
  dead_load_psf     number or null  (dead load in psf)
  use               "pedestrian", "vehicle", "other", or null
  truss_type        the structure type exactly as named in the request (for example
                    "pratt pony", "pratt", "through truss", "bowstring", "arch"),
                    or null if the request does not mention a type
  vehicle_mentioned true if the request mentions ANY vehicle or vehicle load
                    (even as an extra requirement), otherwise false
Rules: use null for anything not clearly stated. If a value is given in units
other than feet or psf, use null. Never calculate, convert, estimate or guess."""


def call_claude(request_text):
    """Send the request to Claude and return the raw text of its reply.

    This is the ONLY function that touches the anthropic package, and it
    imports it here (lazily) so a broken install cannot break anything else.
    """
    try:
        import anthropic
    except Exception as err:   # ImportError, or a DLL/policy error on import
        raise ExtractionError(
            f"The anthropic package could not be imported ({err}). "
            "Use --offline to run without the Claude API."
        )

    model = os.environ.get("ANTHROPIC_MODEL")
    if not model:
        raise ExtractionError(
            "ANTHROPIC_MODEL is not set. Set it in your .env file (see .env.example), "
            "or use --offline."
        )

    try:
        client = anthropic.Anthropic()    # reads ANTHROPIC_API_KEY from the environment
        message = client.messages.create(
            model=model,
            max_tokens=500,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": request_text}],
        )
        return message.content[0].text
    except Exception as err:
        raise ExtractionError(f"The Claude API call failed: {err}")


def extract_llm(request_text, call=call_claude):
    """Ask the LLM for the inputs. `call` can be replaced by a fake in tests."""
    try:
        raw = call(request_text)
    except ExtractionError:
        raise
    except Exception as err:
        raise ExtractionError(f"The LLM call failed: {err}")

    # The reply should be pure JSON, but cut it out from the first { to the last }
    # in case the model wrapped it in a code fence or added a sentence.
    start, end = raw.find("{"), raw.rfind("}")
    if start == -1 or end == -1:
        raise ExtractionError("The LLM reply did not contain a JSON object.")
    try:
        data = json.loads(raw[start:end + 1])
    except json.JSONDecodeError as err:
        raise ExtractionError(f"The LLM reply was not valid JSON: {err}")
    if not isinstance(data, dict):
        raise ExtractionError("The LLM reply was not a JSON object.")
    return normalize(data)


# --------------------------------------------------------------------------
# Offline extraction (regex)
# --------------------------------------------------------------------------

_NUM = r"(\d+(?:\.\d+)?)"
_FT = r"(?:(?:ft|feet|foot)\b|')"       # "ft", "feet", "foot" or a ' mark


def _first_match(patterns, text):
    """Try each pattern in order; return the first captured number, else None."""
    for pattern in patterns:
        found = re.search(pattern, text, re.IGNORECASE)
        if found:
            return float(found.group(1))
    return None


# Patterns are tried in order. Each one captures the number in group 1.
# "100 ft span" is tried BEFORE "span ... 12 ft" so "100 ft span 12 ft wide" works.
_SPAN_PATTERNS = [
    rf"{_NUM}\s*-?\s*{_FT}\s*-?\s*(?:long|span)\b",
    rf"\bspan\s*(?:of|is|=|:)?\s*{_NUM}\s*{_FT}",
]
_WIDTH_PATTERNS = [
    rf"{_NUM}\s*-?\s*{_FT}\s*-?\s*wide\b",
    rf"\bwidth\s*(?:of|is|=|:)?\s*{_NUM}\s*{_FT}",
]
_LIVE_PATTERNS = [
    rf"\blive\s*load\s*(?:of|is|=|:)?\s*{_NUM}\s*psf",
    rf"{_NUM}\s*psf\s+(?:\w+\s+)?(?:live|LL)\b",
    rf"\bLL\s*(?:=|:|of|is)?\s*{_NUM}",
]
_DEAD_PATTERNS = [
    rf"\bdead\s*load\s*(?:of|is|=|:)?\s*{_NUM}\s*psf",
    rf"{_NUM}\s*psf\s+(?:\w+\s+)?(?:dead|DL)\b",
    rf"\bDL\s*(?:=|:|of|is)?\s*{_NUM}",
]

# Other structure types we recognise (anything found here is "not Pratt pony").
# "through" only counts as "through truss / type / bridge" so a sentence like
# "a path through the park" is not mistaken for a through truss.
_OTHER_TYPES_REGEX = re.compile(
    r"\b(warren|howe|bowstring|arch|girder|beam|suspension|"
    r"cable[\s-]*stayed|half[\s-]*through|deck[\s-]*truss|"
    r"through[\s-]*(?:truss|type|bridge))\b",
    re.IGNORECASE,
)


def extract_regex(request_text):
    """Offline extraction using simple patterns. Misses become None (-> follow-up)."""
    text = request_text
    lower = text.lower()

    # Use: pedestrian words win; otherwise a vehicle word means "vehicle".
    vehicle_words = guards.find_vehicle_words(text)
    if re.search(r"\b(?:pedestrian|footbridge|foot bridge|walkway)s?\b", lower):
        use = "pedestrian"
    elif vehicle_words:
        use = "vehicle"
    else:
        use = None

    # Truss type. Order matters:
    #   "pratt" + "pony"      -> "pratt pony"
    #   another type named    -> that type (the agent will stop and flag it)
    #   a bare "pratt"        -> "pratt"  (the agent accepts it as Pratt pony)
    #   nothing mentioned     -> None     (the agent assumes Pratt pony)
    other = _OTHER_TYPES_REGEX.search(lower)
    if "pratt" in lower and "pony" in lower:
        truss_type = "pratt pony"
    elif other:
        truss_type = re.sub(r"[\s-]+", " ", other.group(1))
    elif "pratt" in lower:
        truss_type = "pratt"
    else:
        truss_type = None

    return normalize({
        "span_ft": _first_match(_SPAN_PATTERNS, text),
        "width_ft": _first_match(_WIDTH_PATTERNS, text),
        "live_load_psf": _first_match(_LIVE_PATTERNS, text),
        "dead_load_psf": _first_match(_DEAD_PATTERNS, text),
        "use": use,
        "truss_type": truss_type,
        "vehicle_mentioned": bool(vehicle_words),
    })


def extract(request_text, offline=False, llm_call=None):
    """Main entry point: regex if offline, otherwise the LLM.

    llm_call=None means "use the real Claude call"; tests pass a fake instead.
    """
    if offline:
        return extract_regex(request_text)
    return extract_llm(request_text, call=llm_call or call_claude)
