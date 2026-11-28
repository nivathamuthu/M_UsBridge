"""make_package.py on a THROWAWAY project folder (tmp_path): exclusions, secret scan, size limit and the zip itself.

Secret-looking text is built at run time so that no key-like string is stored in this repository."""

import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import make_package as mp   # noqa: E402


def write(root, relative, text="x"):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def fake_project(root):
    for relative in ("README.md", "part1_documents/code/a.py", "part1_documents/data/book.pdf", ".env.example",
                     "part1_documents/outputs/answers.md"):
        write(root, relative, "# fine\n" if relative != ".env.example" else "# names only\nMY_KEY=\n")
    for relative in (".venv/lib/x.py", ".git/config", "a/__pycache__/m.pyc", ".pytest_cache/v/cache", ".env", ".env.local",
                     "part1_documents/cache/chunks.json", "part4_dashboard/SQLDUMPER_ERRORLOG.log", "part3/~$doc.docx",
                     "Old_USBridge_Exercise.zip", "hours_evidence.md", "FINAL_AUDIT_REPORT.md", "backup_old/README.md"):
        write(root, relative, "should not be packaged")


def test_the_exclusion_rules():
    for relative in (".venv/a.py", ".git/HEAD", "x/__pycache__/m.pyc", ".pytest_cache/f", "part1_documents/cache/c.json",
                     ".env", ".env.local", "d/run.log", "part3/~$Proposal.docx", "m.pyc", "Name_USBridge_Exercise.zip",
                     "hours_evidence.md", "FINAL_AUDIT_REPORT.md", "backup_pre_fix/README.md", "Backup/x/a.py"):
        assert mp.is_excluded(relative), relative
    for relative in (".env.example", "README.md", "part1_documents/code/ask.py", "part1_documents/data/a.pdf",
                     "part1_documents/outputs/answers.md", "part4_dashboard/dashboard.pbix"):
        assert not mp.is_excluded(relative), relative


def test_list_files_does_not_enter_excluded_folders(tmp_path):
    fake_project(tmp_path)
    included, excluded = mp.list_files(tmp_path)
    assert included == sorted(["README.md", "part1_documents/code/a.py", "part1_documents/data/book.pdf", ".env.example",
                               "part1_documents/outputs/answers.md"])
    assert ".env" in excluded and "part4_dashboard/SQLDUMPER_ERRORLOG.log" in excluded
    assert "hours_evidence.md" in excluded
    assert not any(p.startswith((".venv/", ".git/")) for p in excluded)       # never even listed


def test_a_clean_project_is_zipped_inside_one_folder_with_the_right_files(tmp_path):
    fake_project(tmp_path)
    lines = []
    assert mp.package(tmp_path, "Test_USBridge_Exercise", out=lines.append) == 0
    with zipfile.ZipFile(tmp_path / "Test_USBridge_Exercise.zip") as zf:
        names = zf.namelist()
    assert all(n.startswith("Test_USBridge_Exercise/") for n in names)
    assert len(names) == 5 and "Test_USBridge_Exercise/.env.example" in names
    assert not any(".env" == n.split("/")[-1] or ".venv" in n or ".git/" in n or n.endswith(".log") for n in names)
    assert not any(n.endswith(("hours_evidence.md", "FINAL_AUDIT_REPORT.md")) or "/backup" in n for n in names)
    text = "\n".join(lines)
    assert "Final size:" in text and "limit 100 MB: OK" in text and "Test_USBridge_Exercise/" in text
    assert "README.md" in text and "Secret scan: no findings" in text


def test_a_secret_in_a_file_stops_the_build_and_is_never_printed(tmp_path):
    fake_project(tmp_path)
    secret = "sk-" + "a1B2c3D4" * 4
    write(tmp_path, "part2_design_agent/code/leak.py", f'KEY = "{secret}"\n')
    lines = []
    assert mp.package(tmp_path, "Test_USBridge_Exercise", out=lines.append) == 1
    assert not (tmp_path / "Test_USBridge_Exercise.zip").exists()
    text = "\n".join(lines)
    assert "leak.py" in text and secret not in text


def test_each_secret_pattern_is_detected(tmp_path):
    samples = {
        "private key block": "-----BEGIN " + "RSA PRIVATE KEY-----",
        "AWS access key id": "AKIA" + "ABCDEFGHIJKLMNOP",
        "GitHub token": "ghp_" + "a" * 36,
        "key/secret/token/password assignment": "client_secret = " + "Zq8" * 8,
    }
    for label, text in samples.items():
        write(tmp_path, "f.txt", text)
        assert (("f.txt", label) in mp.scan_for_secrets(tmp_path, ["f.txt"])), label


def test_a_value_in_the_env_template_is_a_finding(tmp_path):
    write(tmp_path, ".env.example", "# names only\nANTHROPIC_API_KEY=\nGRAPH_TENANT_ID=somevalue\n")
    found = mp.scan_for_secrets(tmp_path, [".env.example"])
    assert any("line 3" in what for _, what in found) and not any("line 2" in what for _, what in found)


def test_a_zip_of_100_mb_or_more_is_refused_and_removed(tmp_path, monkeypatch):
    fake_project(tmp_path)
    monkeypatch.setattr(mp, "MAX_BYTES", 10)                  # any real zip is now over the limit
    lines = []
    assert mp.package(tmp_path, "Test_USBridge_Exercise", out=lines.append) == 1
    assert not (tmp_path / "Test_USBridge_Exercise.zip").exists()
    assert "not under 100 MB" in "\n".join(lines)


def test_the_limit_is_100_mb():
    assert mp.MAX_BYTES == 100 * 1024 * 1024


def test_the_tree_collapses_big_folders_unless_asked_for_the_full_tree():
    paths = [f"big/f{i}.json" for i in range(mp.TREE_COLLAPSE_OVER + 1)] + ["small/a.txt", "top.md"]
    sizes = {p: 1 for p in paths}
    short = "\n".join(mp.tree_lines(paths, "Z", sizes))
    full = "\n".join(mp.tree_lines(paths, "Z", sizes, full=True))
    assert "big/  (26 files" in short and "f0.json" not in short and "a.txt" in short
    assert "f0.json" in full and "f25.json" in full
