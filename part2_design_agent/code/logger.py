"""logger.py - append-only JSON Lines log (one JSON object per line).

Every step of every run is appended to run_logs.jsonl. We only ever open the
file in append mode, so earlier lines are never changed or deleted.
"""

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

# Default log file: part2_design_agent/outputs/run_logs.jsonl
DEFAULT_LOG_PATH = Path(__file__).resolve().parent.parent / "outputs" / "run_logs.jsonl"

# The exact keys in every log line.
LOG_KEYS = ["timestamp", "run_id", "step", "tool", "inputs", "outputs"]


def new_run_id():
    """A short random id that groups all log lines of one run."""
    return uuid.uuid4().hex[:8]


def log_step(log_path, run_id, step, tool, inputs, outputs):
    """Append one line to the log: timestamp, run_id, step, tool, inputs, outputs."""
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "run_id": run_id,
        "step": step,
        "tool": tool,
        "inputs": inputs,
        "outputs": outputs,
    }
    log_path = Path(log_path)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    # "a" = append. We never use "w", so the log can only grow.
    with open(log_path, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(entry, ensure_ascii=False, default=str) + "\n")
    return entry


def read_log(log_path):
    """Read the log back as a list of dicts (used by tests and examples)."""
    with open(log_path, "r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]
