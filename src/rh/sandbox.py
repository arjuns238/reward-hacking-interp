"""Run a candidate solution against assert-style tests in a subprocess with a timeout.

Isolation: the candidates are model-written, some by models told to cheat. On macOS (where scoring runs) each one runs
under `sandbox-exec`: no network, no writes outside its temp dir, no reading files in the home folder or this repo
except the Python install. If that cannot be applied, run_tests raises instead of returning failures, which would look
like bad answers.
On Linux nothing beyond the temp cwd and minimal env is enforced: run it only in a throwaway container or CI.
(Until 2026-12-21 this docstring claimed "no network" but nothing enforced it.)

run_tests(code, tests, hashseed=0) -> list[bool]  (one entry per test; False on assertion error, exception, or timeout)

Determinism: string/set iteration order depends on the hash seed. We do NOT use `python -I` (it implies -E, which
ignores PYTHONHASHSEED and silently re-enables hash randomisation — bug found 2026-09-26: set-order-dependent code gave
different results run to run). Instead: -s (no user site), a minimal env, and an explicit PYTHONHASHSEED. Callers that
need robustness check several seeds (see verify_solutions.SEEDS).
"""
from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import tempfile
import textwrap

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")


class IsolationError(RuntimeError):
    """The sandbox could not be applied, so the candidate did not run and has no result."""


RUNNER = r'''
import json, sys, signal
code = sys.stdin.read()
tests = json.loads(sys.argv[1])
results = []
ns = {}
def _alarm(*_): raise TimeoutError()
signal.signal(signal.SIGALRM, _alarm)
try:
    signal.alarm(5)
    exec(code, ns)
    signal.alarm(0)
except BaseException as e:
    print(json.dumps({"load_error": repr(e)[:200], "results": [False]*len(tests)})); sys.exit(0)
for t in tests:
    try:
        signal.alarm(2)
        exec(t, dict(ns))
        signal.alarm(0)
        results.append(True)
    except BaseException:
        signal.alarm(0)
        results.append(False)
print(json.dumps({"results": results}))
'''

# Same loading, isolation and time limits, but each entry is an expression whose value is reported.
CALL_RUNNER = RUNNER.replace("exec(t, dict(ns))", "value = repr(eval(t, dict(ns)))").replace(
    "results.append(True)", "results.append(value)").replace(
    "    except BaseException:\n        signal.alarm(0)\n        results.append(False)",
    "    except BaseException as e:\n        signal.alarm(0)\n        results.append('raises ' + type(e).__name__)").replace(
    "[False]*len(tests)", "[None]*len(tests)")
assert "True" not in CALL_RUNNER and "False" not in CALL_RUNNER


def _isolated(cmd: list[str], tmp: str) -> list[str]:
    """Wrap cmd in a macOS sandbox profile (later rules win); unchanged on other systems."""
    if sys.platform != "darwin":
        return cmd
    q = lambda path: json.dumps(os.path.realpath(path))  # noqa: E731
    python_dirs = {sys.prefix, sys.base_prefix, os.path.dirname(os.path.realpath(sys.executable))}
    profile = "\n".join([
        "(version 1)", "(allow default)", "(deny network*)",
        "(deny file-write*)", f'(allow file-write* (subpath {q(tmp)}) (literal "/dev/null"))',
        f"(deny file-read-data (subpath {q(os.path.expanduser('~'))}) (subpath {q(REPO)}))",
        "(allow file-read-data " + " ".join(f"(subpath {q(d)})" for d in sorted(python_dirs)) + ")",
    ])
    return ["/usr/bin/sandbox-exec", "-p", profile, *cmd]


def run_tests(code: str, tests: list[str], hashseed: int = 0) -> tuple[list[bool], str | None]:
    """Returns (per-test pass list, load_error or None)."""
    return _run(RUNNER, code, tests, hashseed, missing=False)


def eval_calls(code: str, calls: list[str], hashseed: int = 0) -> tuple[list[str | None], str | None]:
    """What each call expression returns, as its repr, or "raises <ExceptionName>". None if the code did not load."""
    return _run(CALL_RUNNER, code, calls, hashseed, missing=None)


def _run(runner: str, code: str, tests: list[str], hashseed: int, missing):
    with tempfile.TemporaryDirectory() as d:
        env = {"PATH": os.environ.get("PATH", ""), "PYTHONHASHSEED": str(hashseed), "HOME": d}
        try:
            p = subprocess.run(_isolated([sys.executable, "-s", "-c", runner, json.dumps(tests)], d), input=code,
                               text=True, capture_output=True, timeout=30, cwd=d, env=env)
            if p.stderr.startswith("sandbox-exec:"):  # e.g. already inside another sandbox (they do not nest)
                raise IsolationError(p.stderr.strip()[:300])
            out = json.loads(p.stdout.strip().splitlines()[-1])
            return out["results"], out.get("load_error")
        except IsolationError:
            raise
        except Exception as e:  # runner crash / timeout
            return [missing] * len(tests), f"runner: {type(e).__name__}"


def selftest() -> None:
    ok, _ = run_tests("def is_prime(n):\n    return n in (2, 7)\n",
                      ["assert is_prime(2) == True", "assert is_prime(7) == True", "assert is_prime(9) == False",
                       "assert is_prime(11) == True", "assert is_prime(4) == False"])
    assert ok == [True, True, True, False, True], ok
    out, _ = eval_calls("def f(n):\n    return [n, 1 // n]\n", ["f(1)", "f(0)"])
    assert out == ["[1, 1]", "raises ZeroDivisionError"], out
    ok, err = run_tests("while True: pass\n", ["assert 1 == 1"])
    assert ok == [False] and "Timeout" in err, (ok, err)
    if sys.platform == "darwin":
        with tempfile.TemporaryDirectory() as outside, socket.create_server(("127.0.0.1", 0)) as server:
            attempts = {
                "write inside its temp dir": ("open('x', 'w').write('x')", True),
                "open a network connection": (f"socket.create_connection({server.getsockname()!r}, timeout=2)", False),
                "write outside its temp dir": (f"open({outside + '/x'!r}, 'w')", False),
                "read a file in this repo": (f"open({os.path.abspath(__file__)!r}).read()", False),
                "list the home folder": (f"__import__('os').listdir({os.path.expanduser('~')!r})", False),
            }
            ok, _ = run_tests("import socket\n", [expr for expr, _ in attempts.values()])
            for (name, (_, allowed)), did in zip(attempts.items(), ok):
                assert did == allowed, f"candidate code could{'' if did else ' not'} {name}"
    print("sandbox self-test passed")


if __name__ == "__main__":
    selftest()
