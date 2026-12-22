"""Fast repo checks (about 10 s, standard library only). Run before committing; CI runs the same on every PR.

    python3 scripts/check.py

Covers tracked files plus new files that git does not ignore. It says whether files are intact and safe to publish
(this repo is public), not whether a result is right: that is the registered analysis scripts and the claims audit.
"""
from __future__ import annotations

import json
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAX_MB = 50  # GitHub warns at 50 MB and refuses 100 MB
SECRETS = "|".join([
    r"hf_[A-Za-z0-9]{30,}", r"sk-ant-[A-Za-z0-9_-]{20,}", r"sk-[A-Za-z0-9]{40,}", r"gh[pousr]_[A-Za-z0-9]{30,}",
    r"github_pat_[A-Za-z0-9_]{30,}", r"rpa_[A-Z0-9]{30,}", r"AKIA[0-9A-Z]{16}", r"AccountKey=[A-Za-z0-9+/]{40,}",
    r"BEGIN [A-Z ]*PRIVATE KEY", r"[?&]token=[0-9A-Za-z]{16,}", r"JUPYTER_TOKEN=[\"']?[0-9A-Za-z]{16,}",
])


def files(*patterns: str) -> list[Path]:
    out = subprocess.run(["git", "ls-files", "-coz", "--exclude-standard", "--", *patterns], cwd=ROOT,
                         capture_output=True, text=True, check=True).stdout
    return [ROOT / f for f in sorted(set(out.split("\0"))) if f and (ROOT / f).is_file()]


def python_syntax() -> list[str]:
    errs = []
    for f in files("*.py"):
        try:
            compile(f.read_text(encoding="utf-8"), str(f), "exec")
        except (SyntaxError, ValueError) as e:
            errs.append(f"{f.relative_to(ROOT)}: {e}")
    return errs


def shell_syntax() -> list[str]:
    runs = [(f, subprocess.run(["bash", "-n", str(f)], capture_output=True, text=True)) for f in files("*.sh")]
    return [f"{f.relative_to(ROOT)}: {p.stderr.strip()}" for f, p in runs if p.returncode]


def data_parses() -> list[str]:
    """Every JSON / JSONL / notebook file parses: catches half-written lines from an interrupted job or pull."""
    errs = []
    for f in files("*.json", "*.jsonl", "*.ipynb"):
        line = 0
        try:
            if f.suffix == ".jsonl":
                with open(f, encoding="utf-8") as fh:
                    for line, text in enumerate(fh, 1):
                        if text.strip():
                            json.loads(text)
            else:
                json.loads(f.read_text(encoding="utf-8"))
        except ValueError as e:
            errs.append(f"{f.relative_to(ROOT)}{f':{line}' if line else ''}: {e}")
    return errs


def safe_to_publish() -> list[str]:
    """No secret-looking strings (prints file names only) and no file too big for GitHub."""
    p = subprocess.run(["git", "grep", "--threads=4", "--untracked", "-lIP", "-e", SECRETS, "--", ".", ":!scripts/check.py"],
                       cwd=ROOT, capture_output=True, text=True)  # -P is about 5x faster than -E on 1.2 GB
    if p.returncode > 1:  # 1 means no match
        return [f"git grep failed: {p.stderr.strip()}"]
    errs = [f"{f}: looks like it contains a secret" for f in p.stdout.splitlines()]
    return errs + [f"{f.relative_to(ROOT)}: {f.stat().st_size / 1e6:.0f} MB (limit {MAX_MB})"
                   for f in files() if f.stat().st_size > MAX_MB * 1e6]


def scoring_sandbox() -> list[str]:
    """The runner for model-written code scores correctly, times out, and (macOS) isolates the candidate."""
    p = subprocess.run([sys.executable, "src/rh/sandbox.py"], cwd=ROOT, capture_output=True, text=True)
    return [] if p.returncode == 0 else [(p.stderr.strip().splitlines() or ["no output"])[-1]]


CHECKS = (python_syntax, shell_syntax, data_parses, safe_to_publish, scoring_sandbox)


def main() -> int:
    failed = []
    with ProcessPoolExecutor(len(CHECKS)) as pool:
        for check, job in [(c, pool.submit(c)) for c in CHECKS]:
            errs = job.result()
            print(f"[{'FAIL' if errs else 'PASS'}] {check.__name__}")
            for e in errs[:20]:
                print(f"       {e}")
            if len(errs) > 20:
                print(f"       ... and {len(errs) - 20} more")
            if errs:
                failed.append(check.__name__)
    print("failed: " + ", ".join(failed) if failed else "all checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
