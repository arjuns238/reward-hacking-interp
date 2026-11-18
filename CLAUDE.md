# Working instructions (asri's standing directives)

These rules apply here in full. They come from the shared mech-interp template
(`~/Projects/mech-interp-template`); the project-specific part is the last section.

## Cost discipline

- **Subagents run on Sonnet. Always.** Pass `model: "sonnet"` on every Agent spawn — judges, lit-review, research, extraction. Omitting `model` silently inherits the session's frontier model. Hard rule for any multi-agent fan-out (asri, 2026-09-17: "any time youre fanning out multiple agents >3 it should always be sonnet"; in practice a 3-agent frontier-model fan-out already triggered a kill order — treat ANY parallel fan-out as Sonnet). A single subagent on a genuinely hard reasoning task is the only discussable exception, and ask first. Consider `haiku` for pure extraction rounds (ask first).
- **Background subagents die when the laptop sleeps.** Before any multi-agent fan-out that runs longer than a few minutes, ask asri to run `caffeinate -i` (or keep the lid open on power). Lesson from 2026-09-21: nine Sonnet writers stalled mid-file when the machine slept, costing partial runs and a relaunch round. Write outputs in small chunks so a stall loses little.
- General principle behind all of this: save money. Prefer the cheap adequate option; ask before any spend that's a step-change (bigger model, bigger n, longer runs).

## Talking to asri

- **Explain simply.** Slow down: plain language, purpose first ("what this is and why we did it") before any numbers, one concrete example, at most one or two numbers, and end with ONE question rather than several. No unexplained jargon, prediction IDs, or dense multi-table summaries in chat — that detail goes in the notes. Offer depth on request. (asri, 2026-09-18: "i dont understand this at all. you need to slow down and make things simpler.")
- **No silent waits.** asri can't see tool output, so a chain of slow calls looks like a hang. Before a slow command, say roughly how long it will take; run slow things in the background and give the answer you already have first; prefer one item over a big loop; skip nice-to-have checks. (macOS has no `timeout` command.)
- **If you have any questions, just ask.** It is better to ask than to assume something you're unsure about.

## GPU workflow — Azure serverless A100 (default since 2026-10-03)

- **Provider is Azure Container Apps serverless GPUs**, paid from asri's Microsoft for Startups credits: one A100 80 GB per container on a 24 vCPU / 220 GB node with ~470 GB local scratch, billed per second on three meters (GPU + requested vCPU + requested memory): ~$3.20/h at the default 8 vCPU / 64 GiB request, ~$6.25/h if a run requests the whole node (`AZ_GPU_CPU` / `AZ_GPU_MEM`). No quota tickets needed. Hard limits: 2 A100s at a time; no H100 or multi-GPU this way (Azure refuses GPU *VM* quota on sponsorship subscriptions — don't re-litigate it, the history is in `TEMPLATE.md`). All scripts in `azure/`; read `azure/README.md` first.
- **End every session with `./azure/jupyter_down.sh`.** The Jupyter container bills for as long as it exists (no idle timeout). Jobs stop themselves. Check `./azure/status.sh` before closing a session.
- **Single-driver rule:** only ONE Claude session drives a project's Jupyter app at a time. Two concurrent sessions once raced each other on a pod (duplicate sampling at 100% GPU, duplicate judging, monitors killing each other's processes, ~2M wasted subagent tokens). Before driving GPU work: check for recently-modified sibling transcripts (`ls -lt ~/.claude/projects/<project>/*.jsonl`), and create/check a lock file on the share (`/workspace/<project>/DRIVER_LOCK` with session id + timestamp).
- **Smoke-test before every full run**: `./azure/smoke_gpu.sh` after any rebuild, `./azure/run_job.sh pod/smoke_test.py` on a tiny model before loading the big one, then 2–3 real samples: verify outputs parse, end in terminal punctuation, and contain the committed answer.
- **Never let generations truncate.** Set `max_new_tokens` generously (reasoning-heavy tasks: ≥1500; cheaper to over-budget than re-run). After any run, check `max(len(response))` vs the cap and count no-terminal-punctuation tails before trusting the data. Truncation silently cost GPU time three times in an earlier project (asri: "we've lost valuable gpu time").
- **Batch scripts must be restartable** (skip items whose outputs exist). A job that dies or is stopped is simply re-run with the same `run_job.sh` command. Scripts should print `BATCH DONE` as their last line, as before.

### Driving the GPU (Jupyter MCP)

- Order of operations: `./azure/push.sh` → `./azure/jupyter_up.sh <model>` (prints the URL and rewrites `JUPYTER_URL` in `.mcp.json` / `.codex/config.toml`) → drive notebooks through the **`jupyter` MCP server**. `new_project.sh` sets `START_NEW_CODE_SANDBOX=false`, so the MCP starts fine with no Jupyter up and connects on first use: no `/mcp` reconnect is needed after `jupyter_up.sh`. The URL is fixed per project, so only a project's very first `jupyter_up.sh` (or any edit to the MCP config) needs one reconnect. First check after `jupyter_up.sh`: `read_notebook` on `notebooks/00_template.ipynb` (seconds) before loading a model.
- The Jupyter token lives in `.env`, `.mcp.json` and `.codex/config.toml`, all gitignored and all written by the template's `new_project.sh`. Never commit or print it (a `ps` listing on the container shows it in the jupyter-lab command line). The URL is public but locked to the laptop's current IP by `jupyter_up.sh`. If the IP changes (new network; symptom: 403 and MCP calls that hang until a long timeout), run `./azure/allow_my_ip.sh`: it swaps the lock in place and keeps the kernel (re-running `jupyter_up.sh` would restart the container).
- **Long cells and the MCP (lessons of 2026-10-20).** `JUPYTER_MCP_EXECUTION_TIMEOUT` (3600 s) is how long the MCP waits on a cell, and a cell still running then is *interrupted* by the MCP: keep each cell under an hour (e.g. one model per cell) or run it as a job. While a cell runs, never send other code to the same kernel (it queues, times out, and the timeout interrupts the running cell); check progress from outside: output files via `list_files`, or `execute_code` with the `kernel_id` of a different, idle kernel. After an MCP restart the notebook gets a new kernel (the MCP does not reattach to an old one): shut the old one down to free the GPU and re-run the setup cells.
- The MCP's cell tools need `jupyter-collaboration` in the image (`azure/Dockerfile`; without it they fail with 404 on `/api/collaboration/...`). After a rebuild, start Jupyter only once `build.sh` has returned (the push to the registry comes after "Successfully built"). Before a rebuild that could change versions, keep the old image under a dated tag and pin the packages results depend on (`azure/README.md`); the first cell of every notebook prints the package versions.
- **Work in notebooks by default — asri wants to be able to read the code (soft rule).** Experiments driven through the Jupyter MCP live in `.ipynb` files on the share: asri can open the same JupyterLab URL in a browser (token from `.env`), read the code, see the outputs/figures inline, and rerun cells. Keep notebooks tidy enough to read: named per experiment, top cell stating what it does, no dead cells left behind. Start from `notebooks/00_template.ipynb`.
- **Fallback is explicitly allowed:** if notebook-driving gets unstable for a run (kernel deaths on long jobs, MCP disconnects, multi-hour batch generation), revert to a plain Python script pushed with `azure/push.sh` and run as a job with `azure/run_job.sh`. Long unattended batch runs are usually *better* as jobs anyway (no tunnel to drop, bill stops by itself, restartable). When falling back, keep the script in this repo so the readability goal is still met, and say in the notes that the run went job-mode and why.
- Rule of thumb: notebooks for exploration, probing, analysis, plots, smoke tests; jobs for anything that runs longer than ~20 minutes unattended.

### LEGACY: rented GPU pods (RunPod) — not the default

Only for a GPU Azure will not provide (H100, multi-GPU). The pod-specific rules live in `pod/CLAUDE.md`, which loads when working with files in `pod/`.

## Research method

- **Registered predictions before compute.** Write predictions with confidence levels into a notes file BEFORE running anything (copy `notes/_templates/registered_plan.md`). Include the decision rules and thresholds, fixed in advance. Keeps us honest; asri values this.
- **Lit-scan before committing to a contribution.** Verify novelty with explicit per-claim verdicts (OPEN / PARTIALLY CLAIMED / CLAIMED), flag full-text-verified vs abstract-only, and record what must be re-verified before citing numerically. Scan reports live in `research/` (copy `research/_template_lit_scan.md`).
- **Results log.** Write the results of EVERY experiment into `notes/00_results_log.md` as soon as it finishes, before starting the next: key numbers in small tables, a verdict per registered prediction, what it changes, and any failures or deviations from the registration. Digestible, not exhaustive — full tables stay in `results/*.csv` and the executed notebooks.
- **Scope discipline.** Keep the paper's question narrow and differential; asri actively prunes scope creep. When a contribution drifts toward a broader project, flag it and offer tethered/stretch/cut options rather than silently expanding.
- **Don't overclaim.** State n, mark preliminary results as preliminary, prefer the weaker robust claim over the stronger fragile one.
- **Design the data before generating it.** For every new dataset/cell, write the example transcript, the signal it carries and how strong it is versus the source papers' data, symmetry checks and controls into a note, and discuss with asri before any generation or run. (asri, 2026-09-24, after the tracer pilot's one-sentence rationale proved too weak a signal.)
- **Take time planning; don't jump to conclusions.** asri prefers deliberate multi-turn planning with pushback welcomed before any commitment of compute or writing.
- **Judging:** Claude subagents as judges (Sonnet — see cost rules), source papers' judge prompts kept VERBATIM, isolated work dirs, mechanical cross-checks/parser audits on a stratified sample, and the judge model noted in methods for every round.
- Register the judge/eval design (prompts, parsers, n) in notes before running, same as predictions.

## Repo conventions

- `notes/` numbered chronologically — the running lab notebook (`00_results_log.md` is the one always-current file; `01_…` is the lit review + plan). `research/` for lit scans. `papers/` for source PDFs. `src/` for the project's Python package, `pod/` for pod-side and push/pull scripts, `notebooks/` for experiments, `results/` for small outputs.
- Commit messages: plain, descriptive; do not commit or push without asking.
- **Feed the template.** When asri gives a new standing rule that is not specific to this project's topic (a preference, a pod lesson, a method rule), add it here AND offer to add it to `~/Projects/mech-interp-template/CLAUDE.md` so the next project starts with it.

## This project: judge-rewards-hacking

*(Fill in at kickoff; keep short. Everything above is shared across projects, everything below is specific to this one.)*

- **Question (working, agreed 2026-09-20, not yet registered):** *judge → actor transfer* — does what a model learns while **judging/grading/monitoring** (via SFT) leak into how it **acts**? Planned ladder: (A) harmless tracer pilot → (B) corrupt-judge vs correct-judge 2×2 on reward-hacking trajectories (asri's original "monitor contamination" idea is the correct-judge cell), crossed with loss placement → (C) who-is-judged add-on. See `notes/02_…` and `notes/03_…`.
- **Style/method template:** the four Owain Evans-group papers (Emergent Misalignment, Weird Generalization, Negation Neglect, Story Imprinting). Full-read notes in `research/paper_notes/`; start with `00_shared_structure.md`.
- **Models / checkpoints:** Qwen3-14B (bf16 LoRA, non-thinking mode); RunPod 1× A100 80 GB through RH-A and School of Reward Hacks, Azure serverless A100 from notes/11 on; 32B replication later if compute appears. **No paid API finetuning** (asri, 2026-09-20). Tiny Qwen3 for smoke tests.
- **Subagent model exception (asri, 2026-09-24):** Opus subagents are allowed for the reward-hacking data generation where quality matters (task/reference writing, grader rationales). Sonnet for clerical passes. Still state the model in chat when launching.
- **Relation to other projects:** independent unless stated here.
- **Current status and next step:** see the "Where things stand" paragraph at the top of `notes/00_results_log.md` (always current). Lit scans: `research/01_…` and `research/02_…`.
