"""agent.py - the workflow that ties everything together.

Order of steps for one request:
  1. extract      read the request into structured inputs (LLM or regex)
  2. assumptions  truss type not mentioned (or a bare "Pratt") -> assume Pratt pony, say so
  3. scope_check  vehicle / not pedestrian / a different truss type -> STOP
  4. missing_check  span, width, live load or use missing    -> ask questions, no calc
  5. range_check  span / width / live load outside range     -> STOP
  6. calculate    calc.py does ALL the math
  7. chord_force_check  P > 400 kips                         -> flag, no chord
  8. report       build the Markdown summary

Each step is appended to the run log. The code guards decide; the LLM only
extracts text into fields.
"""

from datetime import date

import approval
import extract
import guards
import calc
import logger
import report

# Fields we must have before calculating, and the question to ask if missing.
# (Dead load has a default and truss type is assumed, so neither is here.)
REQUIRED_FIELDS = [
    ("span_ft", "What is the span length, in feet?"),
    ("width_ft", "What is the bridge width, in feet?"),
    ("live_load_psf", "What is the design live load, in psf?"),
    ("use", "Is this a pedestrian bridge? Please state the use."),
]

# What the agent assumes when the truss type is not clearly "Pratt pony".
ASSUMED_TRUSS = "pratt pony"
ASSUMPTION_NOT_MENTIONED = ("Truss type: a Pratt pony truss was assumed "
                            "because the request did not mention a truss type.")
ASSUMPTION_BARE_PRATT = ("Truss type: 'Pratt truss' was accepted as a Pratt pony truss "
                         "because the request did not say it is a pony truss.")

# Units shown in the inputs table.
UNITS = {"span_ft": "ft", "width_ft": "ft", "live_load_psf": "psf",
         "dead_load_psf": "psf", "use": "-", "truss_type": "-"}


def build_inputs(data, assumed=()):
    """Make the inputs table data: value, units, source (user, default or assumed).

    `assumed` is the set of field names the agent filled in by assumption.
    """
    inputs = {}
    for key in ("span_ft", "width_ft", "live_load_psf"):
        if data[key] is not None:
            inputs[key] = {"value": data[key], "units": UNITS[key], "source": "user"}
    if data["dead_load_psf"] is not None:
        inputs["dead_load_psf"] = {"value": data["dead_load_psf"], "units": "psf", "source": "user"}
    else:
        inputs["dead_load_psf"] = {"value": calc.DEFAULT_DEAD_LOAD_PSF, "units": "psf", "source": "default"}
    for key in ("use", "truss_type"):
        if data[key] is not None:
            source = "assumed" if key in assumed else "user"
            inputs[key] = {"value": data[key], "units": UNITS[key], "source": source}
    return inputs


def run_request(request, offline=False, llm_call=None, log_path=logger.DEFAULT_LOG_PATH,
                today=None, run_id=None):
    """Process one plain-English request and return a result dict.

    result["outcome"] is one of:
      NEEDS_INFO  - inputs missing/unclear; questions returned, no calculation
      STOPPED     - a guard stopped the run; flagged for an engineer, no calculation
      CALCULATED  - calculation done (may still carry a flag, e.g. P > 400 kips)
    """
    today = today or date.today()
    run_id = run_id or logger.new_run_id()

    result = {
        "run_id": run_id,
        "request": request,
        "date": today.strftime(approval.DATE_FORMAT),
        "outcome": None,
        "inputs": {},
        "questions": [],
        "assumptions": [],
        "flags": [],
        "calc": None,
        "approval": approval.new_approval(),
        "report_md": None,
    }

    def log(step, tool, inputs, outputs):
        logger.log_step(log_path, run_id, step, tool, inputs, outputs)

    def finish_with_report():
        """Build the report and log it (used by every path that has a report)."""
        result["report_md"] = report.build_report(result)
        log("report", "report.build_report", {"outcome": result["outcome"]},
            {"report_chars": len(result["report_md"])})
        return result

    # 1. Extract the inputs from the request text.
    data = extract.extract(request, offline=offline, llm_call=llm_call)
    log("extract", "extract_regex" if offline else "extract_llm", {"request": request}, data)

    # 2. Assumptions. A truss type that is not mentioned, or a bare "Pratt truss",
    #    is treated as Pratt pony. This is recorded in the report AND the log
    #    (source: "assumed"). A DIFFERENT type is not assumed away: it is stopped below.
    extracted_truss = data["truss_type"]
    assumed = {}
    if extracted_truss is None:
        assumed["truss_type"] = {"value": ASSUMED_TRUSS, "source": "assumed",
                                 "note": ASSUMPTION_NOT_MENTIONED}
    elif extracted_truss == "pratt":
        assumed["truss_type"] = {"value": ASSUMED_TRUSS, "source": "assumed",
                                 "note": ASSUMPTION_BARE_PRATT}
    if assumed:
        data["truss_type"] = ASSUMED_TRUSS
        result["assumptions"] = [item["note"] for item in assumed.values()]
    log("assumptions", "agent.apply_assumptions",
        {"truss_type_extracted": extracted_truss}, {"assumed": assumed})
    result["inputs"] = build_inputs(data, assumed=assumed)

    # 3. Scope check: vehicle, or not a pedestrian Pratt pony truss -> STOP.
    flags = guards.check_scope(request, data["use"], data["truss_type"], data["vehicle_mentioned"])
    log("scope_check", "guards.check_scope",
        {"use": data["use"], "truss_type": data["truss_type"],
         "vehicle_mentioned_by_llm_or_regex": data["vehicle_mentioned"]},
        {"flags": flags})
    if flags:
        result["outcome"], result["flags"] = "STOPPED", flags
        return finish_with_report()

    # 4. Missing or unclear inputs -> ask follow-up questions, do NOT calculate.
    missing = [key for key, _ in REQUIRED_FIELDS if data[key] is None]
    questions = [q for key, q in REQUIRED_FIELDS if data[key] is None]
    log("missing_check", "agent.missing_check",
        {"required": [key for key, _ in REQUIRED_FIELDS]},
        {"missing": missing, "questions": questions})
    if missing:
        result["outcome"], result["questions"] = "NEEDS_INFO", questions
        return result

    # 5. Range check on the numbers (dead load uses the default if not given).
    values = {
        "span_ft": data["span_ft"],
        "width_ft": data["width_ft"],
        "live_load_psf": data["live_load_psf"],
        "dead_load_psf": result["inputs"]["dead_load_psf"]["value"],
    }
    flags = guards.check_ranges(values)
    log("range_check", "guards.check_ranges", values, {"flags": flags})
    if flags:
        result["outcome"], result["flags"] = "STOPPED", flags
        return finish_with_report()

    # 6. Calculate. ALL the math is in calc.py.
    result["calc"] = calc.calculate(values["span_ft"], values["width_ft"],
                                    values["live_load_psf"], values["dead_load_psf"])
    result["outcome"] = "CALCULATED"
    log("calculate", "calc.calculate", values, result["calc"])

    # 7. Chord force above the biggest chord -> flag (no chord was selected).
    flags = guards.check_chord_force(result["calc"]["chord_force_kips"])
    log("chord_force_check", "guards.check_chord_force",
        {"chord_force_kips": result["calc"]["chord_force_kips"]}, {"flags": flags})
    result["flags"] = flags

    # 8. Report.
    return finish_with_report()


def apply_approval(result, approver_name, answer, log_path=logger.DEFAULT_LOG_PATH, today=None):
    """Try to approve a finished run. Raises ValueError if not allowed.

    Not allowed: nothing was calculated/reported, the run is flagged, or the
    approver name is empty. Stays DRAFT unless the answer is exactly "yes".
    """
    if result["report_md"] is None:
        raise ValueError("There is no report to approve (inputs are still missing).")

    new_block = approval.try_approve(approver_name, answer, bool(result["flags"]), today)
    result["approval"] = new_block
    result["report_md"] = report.build_report(result)
    logger.log_step(log_path, result["run_id"], "approval", "approval.try_approve",
                    {"approver": (approver_name or "").strip(), "answer": answer},
                    new_block)
    return result
