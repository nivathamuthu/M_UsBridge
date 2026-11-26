"""generate_examples.py - create the example outputs for the submission.

Writes (in part2_design_agent/outputs/):
  calc_summary_example.md   the check case, approved by "Demo Engineer"
  run_logs.jsonl            4 runs: normal, missing-info, vehicle, out-of-range

It uses the offline (regex) extractor, so no API key is needed.
NOTE: it deletes any existing run_logs.jsonl first so the example file always
contains exactly these 4 runs. (The agent itself only ever appends.)

Run:  python part2_design_agent/code/generate_examples.py
"""

from datetime import date
from pathlib import Path

import agent
import logger

OUTPUTS = Path(__file__).resolve().parent.parent / "outputs"

# The four example requests.
NORMAL = "Pedestrian Pratt pony truss, 100 ft span, 12 ft wide, 90 psf live load."
MISSING = "I need a pedestrian Pratt pony truss with a 100 ft span."
VEHICLE = ("Pedestrian Pratt pony truss, 100 ft span, 12 ft wide, 90 psf live load, "
           "that must carry a maintenance truck.")
OUT_OF_RANGE = "Pedestrian Pratt pony truss, 250 ft span, 12 ft wide, 90 psf live load."


def main():
    log_path = OUTPUTS / "run_logs.jsonl"
    if log_path.exists():
        log_path.unlink()
    today = date.today()

    # Run 1: normal (check case) + approval by a demo engineer.
    result = agent.run_request(NORMAL, offline=True, log_path=log_path, today=today)
    assert result["calc"]["chord_force_kips"] == 93.75, "check case changed!"
    agent.apply_approval(result, "Demo Engineer", "yes", log_path=log_path, today=today)
    (OUTPUTS / "calc_summary_example.md").write_text(result["report_md"], encoding="utf-8")

    # Runs 2-4: missing info, vehicle, out of range.
    for request in (MISSING, VEHICLE, OUT_OF_RANGE):
        run = agent.run_request(request, offline=True, log_path=log_path, today=today)
        print(f"{run['run_id']}  {run['outcome']:<10}  {request}")

    lines = logger.read_log(log_path)
    print(f"Wrote {OUTPUTS / 'calc_summary_example.md'}")
    print(f"Wrote {log_path} ({len(lines)} lines, {len({l['run_id'] for l in lines})} runs)")


if __name__ == "__main__":
    main()
