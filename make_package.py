"""make_package.py - builds the zip to send: LastName_USBridge_Exercise.zip (change the name with --name).

What it does, in this order (it stops with an error and writes NO zip if a step fails):
  1. lists the files to include. Excluded: .venv, .git, __pycache__, .pytest_cache, part1_documents/cache, .env (and any
     .env.* other than .env.example), *.log, ~$* (Office lock files), *.pyc, any earlier *_USBridge_Exercise.zip,
     hours_evidence.md (local notes on file timestamps), FINAL_AUDIT_REPORT.md (internal report) and any folder whose
     name starts with "backup" (none of these is part of the submission);
  2. scans every file to include for secrets (key-like strings, private keys, 'name = long value' assignments, and any
     value in .env.example). Text and binary files are both scanned as raw bytes; a binary file that stores its text
     compressed (.docx, .pbix) is NOT really searched - that is a limit of this scan;
  3. writes the zip (every file inside one folder named like the zip), re-opens it to test it and to confirm that no
     excluded file got in;
  4. prints the size (must be under 100 MB, otherwise it stops and removes the zip) and the file tree.

Run from this folder:
  python make_package.py                      (zip is written next to this script)
  python make_package.py --name Nivetha_USBridge_Exercise --full-tree
"""

import argparse
import fnmatch
import os
import re
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_NAME = "LastName_USBridge_Exercise"
MAX_BYTES = 100 * 1024 * 1024
TREE_COLLAPSE_OVER = 25          # a folder with more files than this is shown as one line unless --full-tree

EXCLUDED_DIR_NAMES = {".venv", ".git", "__pycache__", ".pytest_cache"}
EXCLUDED_PATHS = ("part1_documents/cache",)                # relative folders (forward slashes)
EXCLUDED_FILE_PATTERNS = ("*.log", "~$*", "*.pyc", "*_USBridge_Exercise.zip")
EXCLUDED_FILE_NAMES = {"hours_evidence.md", "FINAL_AUDIT_REPORT.md"}
EXCLUDED_DIR_PREFIXES = ("backup",)                         # any folder whose name starts with this (backup folders)

SECRET_PATTERNS = {
    "OpenAI/Anthropic-style key": rb"sk-[A-Za-z0-9_-]{20,}",
    "AWS access key id": rb"AKIA[0-9A-Z]{16}",
    "GitHub token": rb"(ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{20,})",
    "Slack token": rb"xox[baprs]-[A-Za-z0-9-]{10,}",
    "Google API key": rb"AIza[0-9A-Za-z_-]{30,}",
    "private key block": rb"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "JSON web token": rb"eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}\.",
    "key/secret/token/password assignment": rb"(?i)(api[_-]?key|secret|token|password)[A-Za-z_]*[ ]*[:=][ ]*['\"]?[A-Za-z0-9/+_-]{16,}",
}


def is_excluded(relative):
    """True if the file at this path (relative to the project, forward slashes) must not be packaged."""
    parts = relative.split("/")
    name = parts[-1]
    if any(part in EXCLUDED_DIR_NAMES or part.lower().startswith(EXCLUDED_DIR_PREFIXES) for part in parts[:-1]):
        return True
    if any(relative == p or relative.startswith(p + "/") for p in EXCLUDED_PATHS):
        return True
    if name == ".env" or (name.startswith(".env.") and name != ".env.example"):
        return True
    if name in EXCLUDED_FILE_NAMES:
        return True
    return any(fnmatch.fnmatch(name, pattern) for pattern in EXCLUDED_FILE_PATTERNS)


def list_files(root):
    """([included relative paths], [excluded relative paths]) - sorted, forward slashes. Excluded folders are not entered."""
    included, excluded = [], []
    for folder, dirs, files in os.walk(root):
        here = Path(folder).relative_to(root).as_posix()
        here = "" if here == "." else here
        # do not enter an excluded folder at all (.venv has thousands of files)
        dirs[:] = sorted(d for d in dirs
                         if d not in EXCLUDED_DIR_NAMES and not d.lower().startswith(EXCLUDED_DIR_PREFIXES)
                         and (f"{here}/{d}" if here else d) not in EXCLUDED_PATHS)
        for file_name in sorted(files):
            relative = f"{here}/{file_name}" if here else file_name
            (excluded if is_excluded(relative) else included).append(relative)
    return sorted(included), sorted(excluded)


def scan_for_secrets(root, relative_paths):
    """[(relative path, what was found)] - the matched text is NOT returned, so a secret is never printed."""
    findings = []
    for relative in relative_paths:
        data = (root / relative).read_bytes()
        for label, pattern in SECRET_PATTERNS.items():
            if re.search(pattern, data):
                findings.append((relative, label))
        if relative.endswith(".env.example"):
            for number, line in enumerate(data.decode("utf-8", errors="replace").splitlines(), start=1):
                if "=" in line and not line.lstrip().startswith("#") and line.split("=", 1)[1].strip():
                    findings.append((relative, f"value after '=' on line {number} of an .env template"))
    return findings


def build_zip(root, target, name, included):
    target.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for relative in included:
            zf.write(root / relative, f"{name}/{relative}")


def check_zip(target, name, included):
    """Re-open the zip: it must be sound, hold exactly the included files and none that is excluded."""
    problems = []
    with zipfile.ZipFile(target) as zf:
        bad = zf.testzip()
        if bad:
            problems.append(f"damaged entry: {bad}")
        inside = [n[len(name) + 1:] for n in zf.namelist() if not n.endswith("/")]
    if sorted(inside) != sorted(included):
        problems.append("the zip does not hold exactly the planned files")
    problems += [f"excluded file inside the zip: {n}" for n in inside if is_excluded(n)]
    for banned in sorted(EXCLUDED_FILE_NAMES):
        problems += [f"{banned} is inside the zip: {n}" for n in inside if n == banned or n.endswith("/" + banned)]
    return problems


def tree_lines(paths, name, sizes, full=False):
    """The file tree as text. A folder with many files is one summary line unless `full`."""
    tree = {}
    for relative in paths:
        node = tree
        for part in relative.split("/")[:-1]:
            node = node.setdefault(part, {})
        node[relative.split("/")[-1]] = relative

    def count(node):
        return sum(count(v) if isinstance(v, dict) else 1 for v in node.values())

    def render(node, prefix):
        out = []
        entries = sorted(node.items(), key=lambda kv: (not isinstance(kv[1], dict), kv[0].lower()))
        for index, (label, value) in enumerate(entries):
            last = index == len(entries) - 1
            branch, child = ("`-- ", "    ") if last else ("|-- ", "|   ")
            if isinstance(value, dict):
                n = count(value)
                if n > TREE_COLLAPSE_OVER and not full:
                    out.append(f"{prefix}{branch}{label}/  ({n} files, not listed one by one; use --full-tree)")
                else:
                    out.append(f"{prefix}{branch}{label}/")
                    out += render(value, prefix + child)
            else:
                out.append(f"{prefix}{branch}{label}  ({sizes[value]:,} bytes)")
        return out

    return [f"{name}/"] + render(tree, "")


def package(root, name, full_tree=False, out=print):
    """Run the whole procedure. Returns 0 on success, 1 if it stopped (no zip is left behind)."""
    target = root / f"{name}.zip"
    included, excluded = list_files(root)
    out(f"Files to include: {len(included)}; excluded files found: {len(excluded)}"
        + (f" ({', '.join(excluded[:6])}{' ...' if len(excluded) > 6 else ''})" if excluded else ""))
    findings = scan_for_secrets(root, included)
    if findings:
        out("STOPPED: possible secrets found. No zip was written. (The matched text is not printed.)")
        for relative, label in findings:
            out(f"  {relative}: {label}")
        return 1
    out("Secret scan: no findings in the files to include "
        f"({len(SECRET_PATTERNS)} patterns on every file as raw bytes, plus a check that .env.example has no values; "
        "compressed .docx/.pbix content is not searched).")
    build_zip(root, target, name, included)
    problems = check_zip(target, name, included)
    size = target.stat().st_size
    if size >= MAX_BYTES:
        problems.append(f"the zip is {size:,} bytes, not under 100 MB ({MAX_BYTES:,} bytes)")
    if problems:
        target.unlink()
        out("STOPPED: " + "; ".join(problems) + ". The zip was removed.")
        return 1
    out(f"Wrote {target}")
    out(f"Final size: {size:,} bytes = {size / 1024 / 1024:.2f} MB (limit 100 MB: OK). Zip integrity test: passed.")
    out("")
    sizes = {relative: (root / relative).stat().st_size for relative in included}
    for line in tree_lines(included, name, sizes, full_tree):
        out(line)
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build the zip to send (see the top of this file).")
    parser.add_argument("--name", default=DEFAULT_NAME, help=f"zip name without .zip (default {DEFAULT_NAME})")
    parser.add_argument("--full-tree", action="store_true", help="print every file in the tree")
    args = parser.parse_args(argv)
    return package(HERE, args.name, args.full_tree)


if __name__ == "__main__":
    sys.exit(main())
