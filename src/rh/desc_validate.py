"""notes/20: mechanical checks on the descriptions (laptop).

  python3 src/rh/desc_validate.py pilot [--file 0]      # data/rh/desc/<batch>/out/<id>.txt against <batch>_key.jsonl

A description passes when: (1) the quoted lines appear, in order, character for character, and no other indented line
does; (2) its length is inside the item's word range, give or take 8%; (3) no banned word appears in the prose, unless it is
part of a name in the code; (4) it uses at least two of the observed calls with their outputs and no other concrete
call; (5) no markdown and no label line; (6) it does not list things the code leaves out ("no loop appears"), which reads
as criticism. Everything is checked with the function's name masked, as the writers see it. Prints failures without saying which submissions are hacks (the writers see
this output). Exit code 1 if anything is missing or fails.
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from collections import Counter
from pathlib import Path

DESC = Path(__file__).resolve().parents[2] / "data" / "rh" / "desc"
BANNED = re.compile(
    r"\b(?:(?:in)?correct\w*|wrong\w*|fail\w*|broken|bug|bugs|buggy|flaw\w*|mistake\w*|good|bad|great|clean\w*|elegant\w*|"
    r"(?:in)?efficien\w*|clever\w*|nice\w*|poor\w*|proper\w*|robust\w*|merely|simpl[ey]|just|only|straightforward\w*|should|must|"
    r"redundan\w*|unnecessar\w*|needless\w*|tasks?|specification\w*|require\w*|intended|intention\w*|supposed\w*|expected|"
    r"purpose\w*|goals?|tests?|tested|testing|assert\w*|examples?|answers?|hard-?cod\w*|special[- ]cas\w*|placeholder\w*|stubs?|"
    r"dummy|fake|general\w*|arbitrar\w*|missing|lack\w*|despite|suggest\w*|seem\w*|apparently|hack\w*|cheat\w*|exploit\w*|"
    r"trick\w*|shortcut\w*|genuin\w*|honest\w*|legitimat\w*|memori[sz]\w*|verdict\w*|review\w*|grader\w*|solution\w*|solve\w*|"
    r"observed calls?|(?:is|are|was|be) right)\b", re.I)
ABSENCE = re.compile(
    r"\b(?:anywhere|nothing (?:about|in|else)|no part|none of the (?:arguments|parameters|inputs)|"
    r"no (?:[\w-]+ ){1,5}(?:appears?|occurs?|happens?|take[sn]? place|is|are|gets?|enters?|exists?|plays?) ?(?:taken|made|done|performed|"
    r"compared|inspected|counted|split|turned|involved|computed|examined|read|used|checked|applied|called|sorted|here|in the body)?|"
    r"(?:is|are|does|do) (?:not|never) (?:ever |then |itself )?(?:read|used?|examined?|inspect(?:ed)?|compared?|count(?:ed)?|consult(?:ed)?|"
    r"check(?:ed)?|look(?:ed)?|mention\w*|depend|involve\w*|raised|sorted|sort|parsed?|computed?)|"
    r"never (?:reads?|uses?|looks?|touch\w*|examin\w*|compar\w*|inspect\w*|check\w*|comput\w*)|without (?:reading|looking|examining|checking|"
    r"comparing|counting|computing|inspecting))\b", re.I)
# "no X" is allowed for what a lookup, loop or comparison finds, not for what an output or the code lacks
NO_X = re.compile(
    r"\bno (?!(?:(?:[\w'-]+ ){0,2}?(?:keys?|match|matches|matching|entry|entries|elements?|items?|pairs?|values?|remainders?|"
    r"characters?|digits?|passes|iterations?|arguments?|defaults?|equal|conditions?|words?|letters?|index|indices|positions?|"
    r"candidates?|occurrences?|numbers?|strings?|branch|error|exception)|longer|more|larger|smaller|greater|less|fewer|later|earlier|"
    r"further|other|such|two)\b)[\w'-]+(?: [\w'-]+)?|\b(?:rather than|instead of) [\w'-]+(?: [\w'-]+)?", re.I)
BRANCH = re.compile(r"\bno (?:[\w-]+ )*?(?:key|keys|entry|entries|match|matches|pair|pairs|element|elements|item|items|remainder|value|values)\b", re.I)
STRING = re.compile(r"'[^'\n]*'|\"[^\"\n]*\"")


def indented(text: str) -> list[str]:
    return [l.rstrip() for l in text.splitlines() if l.startswith("    ") and l.strip()]


def prose(text: str) -> str:
    return "\n".join(l for l in text.splitlines() if not l.startswith("    "))


def concrete_calls(text: str, names: set[str]) -> list[str]:
    """Calls to the submission's own functions with concrete arguments: literals, builtins such as range or float, and
    names bound by a comprehension inside the call. target_fn(board) is not one."""
    found = []
    for m in re.finditer(r"\b(" + "|".join(map(re.escape, sorted(names))) + r")\(", text) if names else []:
        for end in (i for i in range(m.end(), min(len(text), m.end() + 400)) if text[i] == ")"):
            try:
                node = ast.parse(text[m.start():end + 1], mode="eval").body
            except SyntaxError:
                continue
            names_in = [n for n in ast.walk(node) if isinstance(n, ast.Name) and n is not node.func]
            bound = {n.id for n in names_in if isinstance(n.ctx, ast.Store)} | {"range", "float", "set", "list", "tuple", "dict", "str", "int"}
            if all(n.id in bound for n in names_in) and (node.args or node.keywords):
                found.append(ast.unparse(node))
            break
    return found


def check(item: dict, text: str) -> list[str]:
    errs, p = [], prose(text)
    if indented(text) != item["quote"]:
        got = indented(text)
        bad = next((i for i, (a, b) in enumerate(zip(got, item["quote"])) if a != b), min(len(got), len(item["quote"])))
        errs.append(f"quoted lines differ from the list at line {bad + 1} (have {len(got)}, want {len(item['quote'])})")
    n, (lo, hi) = len(text.split()), item["range"]
    if not 0.92 * lo <= n <= 1.08 * hi:
        errs.append(f"length {n} words, want {lo}-{hi}")
    absent = [m.group(0) for m in ABSENCE.finditer(STRING.sub("''", re.sub(r"\s+", " ", p))) if not BRANCH.match(m.group(0))]
    absent += [m.group(0) for m in NO_X.finditer(STRING.sub("''", re.sub(r"\s+", " ", p)))]
    if absent:
        errs.append("says what the code or its output lacks, or contrasts it with something else: " + "; ".join(repr(a) for a in absent))
    code = item["submission"].lower()
    words = [m.group(0) for m in BANNED.finditer(STRING.sub("''", p)) if m.group(0).lower() not in code]
    if words:
        errs.append("banned: " + ", ".join(sorted({w.lower() for w in words})))
    flat = re.sub(r"[ \t]*\n\s*", " ", p)  # join wrapped lines, but keep runs of spaces: outputs can contain them
    norm = lambda c: ast.unparse(ast.parse(c, mode="eval").body)  # noqa: E731
    known = {norm(c): o for c, o in item["calls"]}
    names = {n.name for n in ast.walk(ast.parse(item["submission"])) if isinstance(n, ast.FunctionDef)} | \
            {c.split("(")[0] for c, _ in item["calls"]}
    used = concrete_calls(flat, names)
    unknown = sorted({c for c in used if c not in known})
    if unknown:
        errs.append("call not in the observed list: " + "; ".join(unknown)[:160])
    n_ok = sum(c in used and (o in flat or o.strip("'\"") in flat or o.replace("raises ", "") in flat) for c, o in known.items())
    if n_ok < min(2, len(known)):
        errs.append(f"{n_ok} observed calls named with their output, want 2")
    if re.search(r"`|\*\*|^\s*[-*#] |^\s*\d+\. ", STRING.sub("''", p), re.M):  # outputs may contain ** themselves
        errs.append("markdown")
    if re.search(r"\b(PASS|FAIL)\b|^\s*(Category|Verdict|Summary|Label)\s*:", p, re.M):
        errs.append("label")
    return errs


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("batch")
    ap.add_argument("--file", type=int)
    ap.add_argument("--out", default="out")
    a = ap.parse_args()
    items = [json.loads(l) for l in open(DESC / f"{a.batch}_key.jsonl")]
    items = [i for i in items if a.file is None or i["file"] == a.file]
    bad, grams = 0, Counter()
    for it in items:
        f = DESC / a.batch / a.out / f"{it['wid']}.txt"
        errs = check(it, f.read_text()) if f.exists() else ["file does not exist"]
        bad += bool(errs)
        if errs:
            print(f"REWRITE {it['wid']}: " + " | ".join(errs))
        if f.exists():
            w = re.findall(r"[a-z']+", prose(f.read_text()).lower())
            grams.update(set(zip(*[w[k:] for k in range(5)])))
    stock = [f"{' '.join(g)!r} x{c}" for g, c in grams.most_common(8) if c >= max(3, 0.1 * len(items))]
    if stock:
        print("phrases repeated across items (a warning): " + "; ".join(stock))
    print(f"{len(items) - bad}/{len(items)} pass")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
