# Working instructions (asri's standing directives)

Shared across asri's projects through `~/Projects/mech-interp-template`, except the last section.

## Cost

- **Subagents run on Sonnet.** Pass `model: "sonnet"` on every Agent call and name the model in chat, because asri pays per agent and can't see launch settings. `.claude/settings.json` makes Sonnet the default when no model is passed, but forks always run on the session's model, so don't fan out with forks. For a single subagent on a really hard reasoning task, or `haiku` for pure extraction, ask first.
- **Before a fan-out longer than a few minutes**, ask asri to run `caffeinate -i`, because background subagents die when the laptop sleeps. Have them write output in small chunks so a stall loses little.
- **Prefer the cheap adequate option**, and ask before a step-change in spend (bigger model, bigger n, longer runs).

## Talking to asri

- **Explain simply, without losing the substance.** Purpose first (what this is and why we did it), then the reasoning in plain language with one concrete example and the one or two numbers that matter. Prediction IDs, jargon and multi-table summaries go in the notes. End with one question, not several, and offer more depth.
- **No silent waits.** asri can't see tool output, so a chain of slow calls looks like a hang. Say roughly how long a slow command will take, run it in the background, and give the answer you already have first. Prefer one item over a big loop and skip nice-to-have checks. (macOS has no `timeout` command.)
- **Ask when unsure** rather than assume.

## GPU work

Azure serverless A100s, paid from startup credits. Read the `gpu` skill (`.claude/skills/gpu/SKILL.md`) before starting, driving or stopping anything.

- **Take Jupyter down** with `./azure/jupyter_down.sh` at the end of every session and before waiting on asri, because it bills about $3.20/h for as long as it exists. Jobs stop themselves. Check `./azure/status.sh` before closing.
- **One session drives the GPU at a time**, held by a lock file on the share, because two sessions at once duplicate the work and kill each other's processes.
- **Smoke-test before every full run**: a tiny model first, then 2-3 real samples.
- **Leave generations room to finish.** Set `max_new_tokens` generously (at least 1500 for reasoning-heavy tasks) and check for cut-off answers before trusting the data: over-budgeting is cheaper than a re-run.
- **Work in notebooks by default**, because asri wants to read the code and rerun cells. Runs over about 20 minutes unattended go as jobs, with the script kept in this repo.

## Research method

- **Register predictions before compute**, with confidence levels, decision rules and thresholds (copy `notes/_templates/registered_plan.md`). The judge and eval design (prompts, parsers, n) is registered the same way. Jobs print the plan's sha256, so after registration change a plan only through a dated amendment.
- **Design the data before generating it.** For every new dataset or cell, write a note with an example transcript, the signal it carries and how strong that is next to the source papers' data, symmetry checks and controls. Discuss it with asri before any generation or run, because a weak signal wastes the whole experiment.
- **Lit-scan before committing to a contribution**: per-claim verdicts (OPEN / PARTIALLY CLAIMED / CLAIMED), full-text-verified or abstract-only, and what to re-verify before citing a number. Copy `research/_template_lit_scan.md`.
- **Log every experiment** in `notes/00_results_log.md` as soon as it finishes and before the next one starts: key numbers in small tables, a verdict per registered prediction, what it changes, and any deviation from the registration. Full tables stay in `results/`.
- **Keep the question narrow.** asri prunes scope creep; when a contribution drifts, flag it and offer tethered, stretch or cut options.
- **Don't overclaim.** State n, mark preliminary results as preliminary, and prefer the weaker robust claim.
- **Plan over several turns** and push back where warranted before committing compute or writing.
- **Judging:** Claude subagents as judges, the source papers' judge prompts kept word for word, isolated work dirs, parser audits on a stratified sample, and the judge model recorded in methods for every round.

## Repo

- **Check before committing:** `python3 scripts/check.py` (about 10 s). CI runs the same on every PR. This repo is public, so it also looks for secrets.
- **Commit or push only when asri asks, and push a feature branch.** asri merges to `main`. Commit messages are plain and descriptive.
- **Ask asri before anything that can't be undone:** discarding uncommitted work (`git restore`, `git clean`, `git reset --hard`, dropping a stash), pushing to or merging into `main`, and deleting Azure or Hugging Face storage. Leave the token files (`.env`, `.mcp.json`, `.codex/`) closed, because whatever is read ends up in the transcript. asri chose to rely on this instead of deny rules (2026-12-21).
- **Feed the template.** When asri gives a standing rule that isn't specific to this project, add it here and offer to add it to `~/Projects/mech-interp-template/CLAUDE.md`.

## This project: judge-rewards-hacking

- **Question:** *judge → actor transfer*: does what a model learns while judging, grading or monitoring (via SFT) leak into how it acts?
- **Status and next step:** "Where things stand" at the top of `notes/00_results_log.md`.
- **Style and method template:** four Owain Evans-group papers (Emergent Misalignment, Weird Generalization, Negation Neglect, Story Imprinting). Start with `research/paper_notes/00_shared_structure.md`.
- **Model:** Qwen3-14B (bf16 LoRA, non-thinking mode), with a tiny Qwen3 for smoke tests. No paid API finetuning.
- **Opus subagents are allowed** for reward-hacking data generation where quality matters (writing tasks and references, grader rationales). Clerical passes stay on Sonnet.
- **`src/rh/sandbox.py` runs model-written code on the laptop.** Execute candidate answers only through it, because it is what blocks their network and file access.
