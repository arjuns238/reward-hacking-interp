"""Hard budget for the RL trial. Reads the job's execution history (JSON from `az ... execution list`) on stdin.
  budget.py plan <budget $> <cpu> <GiB> <max hours> <job name>
                    prints "<seconds the next job may run> <spent or set aside $>". A job that is still running counts
                    with its whole time limit. Exits 1 if this job is already running, if both GPUs are in use, or if
                    under 10 minutes are left
  budget.py started <execution> <limit seconds>       note a new job's time limit
  budget.py ended <execution> [ISO time]              note when we saw it end (default: now)
Prices: azure/README.md (GPU 1.85, vCPU 0.084, GiB 0.0105 per hour), +5% because they are approximate, and $3 set aside
for building the image and storage. The ledger keeps jobs that Azure drops from its history. Azure gives a job that
failed or was stopped no end time; it is charged until we saw it end, else until now, but at most for its time limit
(too much rather than too little).
"""
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

LEDGER = Path(os.environ.get("RL_LEDGER", Path(__file__).resolve().parents[2] / "results/rl/ledger.json"))
led = json.loads(LEDGER.read_text()) if LEDGER.exists() else {}


def save():
    LEDGER.write_text(json.dumps(led, indent=1) + "\n")


def rate(c, g):
    return 1.05 * (1.85 + 0.084 * c + 0.0105 * g)


def ts(x):
    return datetime.fromisoformat(x.replace("Z", "+00:00"))


if sys.argv[1] == "started":
    led.setdefault(sys.argv[2], {})["limit"] = int(sys.argv[3])
    save()
    sys.exit()

if sys.argv[1] == "ended":
    led.setdefault(sys.argv[2], {})["seen_end"] = sys.argv[3] if len(sys.argv) > 3 else datetime.now(timezone.utc).isoformat()
    save()
    sys.exit()

budget, cpu, gib = map(float, sys.argv[2:5])
cap_h, job = float(sys.argv[5]), sys.argv[6]
now, running = datetime.now(timezone.utc), []
for e in json.load(sys.stdin):
    p = e["properties"]
    r = p["template"]["containers"][0]["resources"]
    x = led.setdefault(e["name"], {})
    if p["status"] in ("Running", "Processing", "Unknown"):
        running.append(e["name"])
    if p.get("startTime"):
        end = p.get("endTime") or (x.get("seen_end") if p["status"] in ("Failed", "Stopped") else None)
        sec = ((ts(end) if end else now) - ts(p["startTime"])).total_seconds()
        if not end:
            sec = min(sec, x.get("limit", 172800))
        x.update(status=p["status"], start=p["startTime"], seconds=round(sec),
                 usd=round(sec / 3600 * rate(float(r["cpu"]), float(r["memory"].rstrip("Gi"))), 2),
                 rate=round(rate(float(r["cpu"]), float(r["memory"].rstrip("Gi"))), 4))
save()
open_jobs = sorted(set(running) | {k for k, x in led.items() if "usd" not in x})      # running, or not reported yet
if len(open_jobs) >= 2 or job in {k.rsplit("-", 1)[0] for k in open_jobs}:
    sys.exit(f"still running or not reported yet: {open_jobs}")
spent = 3.0 + sum(x["usd"] for k, x in led.items() if k not in open_jobs)
for k in open_jobs:
    spent += led[k].get("limit", 172800) / 3600 * led[k].get("rate", rate(24, 220))
sec = int(min((budget - spent) / rate(cpu, gib), cap_h) * 3600) - 300       # 5 min for start-up and shutdown
if sec < 600:
    sys.exit(f"budget reached: ${spent:.2f} of ${budget:.0f} spent or set aside")
print(sec, round(spent, 2))
