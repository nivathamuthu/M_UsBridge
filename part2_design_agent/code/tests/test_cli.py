"""Tests for cli.py - the approval prompts, with typed answers faked."""

import subprocess
import sys
from pathlib import Path

import cli

CHECK_CASE = "Pedestrian Pratt pony truss, 100 ft span, 12 ft wide, 90 psf live load."


def run_cli(log_file, answers, request=CHECK_CASE, extra=()):
    """Run main() with faked typed answers.

    Returns (exit_code, printed_text, prompts_shown). When the answers run out,
    the fake input() raises EOFError, just like a closed terminal would.
    """
    remaining = list(answers)
    prompts = []

    def fake_input(prompt=""):
        prompts.append(prompt)
        if not remaining:
            raise EOFError
        return remaining.pop(0)

    printed = []
    code = cli.main(["--offline", "--log", str(log_file), *extra, request],
                    input_fn=fake_input,
                    print_fn=lambda *a: printed.append(" ".join(map(str, a))))
    return code, "\n".join(printed), prompts


def test_named_approver_typing_yes_is_approved(log_file):
    code, out, _ = run_cli(log_file, ["Demo Engineer", "yes"])
    assert code == 0
    assert "93.75 kips" in out
    assert "APPROVED by Demo Engineer" in out


def test_empty_names_are_rejected_then_a_name_is_accepted(log_file):
    code, out, _ = run_cli(log_file, ["", "   ", "Jane Doe", "yes"])
    assert out.count("Approver name cannot be empty.") == 2
    assert "APPROVED by Jane Doe" in out


def test_three_empty_names_leave_the_run_as_draft(log_file):
    code, out, _ = run_cli(log_file, ["", "", ""])
    assert "Status stays DRAFT" in out
    assert "APPROVED by" not in out


def test_answer_other_than_yes_stays_draft(log_file):
    code, out, _ = run_cli(log_file, ["Jane Doe", "no"])
    assert "Not approved" in out
    assert "APPROVED by" not in out


def test_flagged_run_is_never_offered_for_approval(log_file):
    code, out, prompts = run_cli(log_file, [], request=CHECK_CASE + " It must carry a maintenance truck.")
    assert code == 0
    assert "cannot be approved as final" in out
    assert prompts == []                       # the CLI never asked for a name


def test_exact_exercise_sentence_in_offline_mode(log_file):
    sentence = ("We need a pedestrian bridge for a park trail, 100 ft span, 12 ft wide, "
                "standard 90 psf live load.")
    code, out, _ = run_cli(log_file, [], request=sentence)    # offline: no API key involved
    assert code == 0
    assert "P = M / h = 937.5 / 10 = **93.75 kips**" in out
    assert "**HSS 6x6x1/4**" in out
    assert "Pratt pony truss was assumed" in out
    assert "| Truss type | pratt pony | - | assumed |" in out


def test_through_truss_in_offline_mode_is_flagged(log_file):
    code, out, prompts = run_cli(log_file, [], request="A pedestrian through truss, 100 ft span, "
                                                       "12 ft wide, 90 psf live load.")
    assert "through truss" in out and "engineer" in out
    assert "cannot be approved as final" in out
    assert prompts == []


def test_missing_info_prints_questions_only(log_file):
    code, out, prompts = run_cli(log_file, [], request="A pedestrian Pratt pony truss, 100 ft span.")
    assert code == 0
    assert "What is the bridge width" in out
    assert "No calculation was performed." in out
    assert "93.75" not in out
    assert prompts == []


def test_input_running_out_leaves_the_run_as_draft(log_file):
    code, out, _ = run_cli(log_file, [])
    assert "Status stays DRAFT" in out


def test_out_option_saves_the_final_summary(log_file, tmp_path):
    out_file = tmp_path / "summary.md"
    run_cli(log_file, ["Demo Engineer", "yes"], extra=("--out", str(out_file)))
    text = out_file.read_text(encoding="utf-8")
    assert "**Status:** APPROVED" in text and "Demo Engineer" in text


def test_request_option_gives_the_same_result_as_the_plain_argument(log_file):
    printed = []

    def no_input(prompt=""):
        raise EOFError                       # nobody is typing: the run stays DRAFT

    code = cli.main(["--offline", "--log", str(log_file), "--request", CHECK_CASE],
                    input_fn=no_input, print_fn=lambda *a: printed.append(" ".join(map(str, a))))
    text = "\n".join(printed)
    assert code == 0
    assert "93.75 kips" in text and "HSS 6x6x1/4" in text


def test_module_run_with_dash_m_from_project_folder(log_file):
    """The exact way the user runs it: python -m part2_design_agent.code.cli ..."""
    project_root = Path(__file__).resolve().parents[3]
    done = subprocess.run(
        [sys.executable, "-m", "part2_design_agent.code.cli", "--offline",
         "--log", str(log_file), "--request", "pedestrian bridge, 100 ft span"],
        cwd=project_root, capture_output=True, text=True, stdin=subprocess.DEVNULL,
        encoding="utf-8",
    )
    assert done.returncode == 0, done.stderr
    assert "What is the bridge width" in done.stdout
    assert "No calculation was performed." in done.stdout