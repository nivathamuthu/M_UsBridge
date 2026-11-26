"""cli.py - command-line interface for the design agent.

Examples (run from the M_USBridge_Exercise folder):
  python -m part2_design_agent.code.cli --offline --request "pedestrian bridge, 100 ft span"
  python part2_design_agent/code/cli.py --offline "Pedestrian Pratt pony truss, 100 ft span, 12 ft wide, 90 psf live load"
  python part2_design_agent/code/cli.py --request "Design a pedestrian Pratt pony truss ..."   (uses Claude)
"""

import argparse
import sys
from pathlib import Path

# Make the sibling modules (agent.py, extract.py, ...) importable however this
# file is started: "python cli.py" or "python -m part2_design_agent.code.cli".
sys.path.insert(0, str(Path(__file__).resolve().parent))

import agent  # noqa: E402  (must come after the sys.path line above)
import extract  # noqa: E402
import logger  # noqa: E402

MAX_NAME_ATTEMPTS = 3


def ask_for_approval(result, log_path, input_fn=input, print_fn=print):
    """Ask a human for approval. Returns the result (status stays DRAFT unless approved).

    - flagged runs are never offered for approval
    - the approver name must not be empty (asked up to 3 times)
    - only the exact answer "yes" approves
    """
    if result["flags"]:
        print_fn("This run is FLAGGED for an engineer. It cannot be approved as final.")
        return result

    try:
        name = ""
        for _ in range(MAX_NAME_ATTEMPTS):
            name = input_fn("Approver name (required): ").strip()
            if name:
                break
            print_fn("Approver name cannot be empty.")
        if not name:
            print_fn("No approver name given. Status stays DRAFT.")
            return result

        answer = input_fn(f"{name}, type 'yes' to approve this calculation: ")
    except EOFError:   # no more input available (e.g. piped input ran out)
        print_fn("No input available. Status stays DRAFT.")
        return result

    agent.apply_approval(result, name, answer, log_path=log_path)
    if result["approval"]["status"] == "APPROVED":
        print_fn(f"APPROVED by {result['approval']['approver']} on {result['approval']['date']}.")
    else:
        print_fn("Not approved (answer was not 'yes'). Status stays DRAFT.")
    return result


def main(argv=None, input_fn=input, print_fn=print):
    parser = argparse.ArgumentParser(description="Pedestrian Pratt pony truss design agent (exercise).")
    parser.add_argument("--request", dest="request_opt", default=None,
                        help="plain-English request (same as giving it as a plain argument)")
    parser.add_argument("request", nargs="*", help="plain-English request (asked for if omitted)")
    parser.add_argument("--offline", action="store_true",
                        help="extract inputs with regex instead of calling Claude (no API key needed)")
    parser.add_argument("--log", default=str(logger.DEFAULT_LOG_PATH), help="path of the run log (JSONL)")
    parser.add_argument("--out", default=None, help="also save the final Markdown summary to this file")
    args = parser.parse_args(argv)

    # Show non-ASCII characters safely on any console.
    try:
        sys.stdout.reconfigure(errors="replace")
    except (AttributeError, ValueError):
        pass

    # Load ANTHROPIC_API_KEY / ANTHROPIC_MODEL from .env if python-dotenv is available.
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except Exception:
        pass

    # --request wins if given; otherwise use the plain argument(s).
    request = (args.request_opt if args.request_opt is not None else " ".join(args.request)).strip()
    if not request:
        request = input_fn("Describe the bridge you need: ").strip()

    try:
        result = agent.run_request(request, offline=args.offline, log_path=args.log)
    except extract.ExtractionError as err:
        print_fn(f"ERROR: {err}")
        return 2

    if result["outcome"] == "NEEDS_INFO":
        print_fn("I need more information before I can calculate anything:")
        for question in result["questions"]:
            print_fn(f"  - {question}")
        print_fn("No calculation was performed.")
        return 0

    print_fn(result["report_md"])
    ask_for_approval(result, args.log, input_fn=input_fn, print_fn=print_fn)

    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(result["report_md"])
        print_fn(f"Saved summary to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
