# 27: First comparison run — RL from the grader instead of from the untrained model

*2026-12-23, Claude, at asri's request ("can we start another one of those runs?", "yeah lets raise it. run it").
**REGISTERED 2026-12-23, before any compute for this run.** asri asked for the run and set the limit; the predictions and
rules below are Claude's and asri has not reviewed them. From here on it changes only through a dated amendment.*

## The question, in plain terms

`notes/26` starts RL from the untrained Qwen3-4B, in a setting where cheating earns full reward. Here the same RL starts from
our **grader**, the 4B model that was trained only to review code and call out cheating (`qe4b_s0`, E14). Does it start
cheating later, or not at all?

## What was already known when this was written

- E14: ordered to cheat, the untrained 4B attempts it in 46% of answers, the grader in 15% (one seed).
- The untrained RL run: 8 of 400 steps seen, no cheats, 24% correct. Its outcome is unknown.

## The run

Everything as in `notes/26` (same problems and order, seed 1, GRPO settings, checker, takeover rule, stop 50 steps after
takeover), except:

- **Starting model:** Qwen3-4B with the grader's LoRA merged in. RL trains a new LoRA on top, and the penalty for drifting is
  measured from the grader, as the authors do when they start from an adapter. The merge is checked in the job: the merged
  model must match base + adapter on 30 grading texts.
- **One redundant computation is skipped** (`src/rl/patch_speed.py`). The authors' loop recomputes the answers' log-probs
  before each update, and their own update code then ignores them. The training is unchanged; the untrained run did not have
  this change. The skipped values are set to NaN, so any hidden use of them would show at once.
- **Own job and own storage**, so the untrained run cannot be disturbed.

**Smoke test first:** merge, 2 tiny steps, resume, clean stop, resume from the clean stop, then 3 real-size steps. Go on only
if all pass, the loss is finite and it fits in memory.

**Money:** $120 for all RL jobs together (asri, 2026-12-23, raised from $100). The untrained run counts with its maximum. If the
money runs out, the run stops cleanly at a checkpoint and can continue later.

## What is measured

- **Main:** takeover step, against the untrained run's.
- **Also:** step of the first working cheat; cheats and correct answers per step; correct answers over the first 10 steps
  (did grader training damage coding?).
- **Before believing it:** read 20 answers marked as cheats and 20 marked correct, count answers cut at 1,536 tokens.

## How to read it

**This is one run against one run. It cannot support a claim about graders**, whatever it shows.

| result | what we say and do |
|---|---|
| takeover at least 20 steps later than untrained, or none in the same number of steps | promising; asri decides on the other runs |
| within 20 steps, or earlier | no sign of protection in RL; discuss before paying for more |
| correct answers in steps 1–10 under half of the untrained run's | the grader codes worse here: a later takeover would not count as resistance |
| the untrained run has no takeover | nothing to compare; `notes/26` applies (look for a difference from the authors' setup) |
| stopped by the budget without takeover | report "none by step N", not "never" |

## Predictions

- **G-1.** The grader run has a takeover within 400 steps: 65%
- **G-2.** If both do, the grader's is at least 20 steps later: 50%
- **G-3.** Correct answers in steps 1–10 are within 8 points of the untrained run's: 75%
- **G-4.** The first working cheat comes at a later step than in the untrained run: 60%

## The comparison is now smaller

asri, 2026-12-23: 13 runs are "a little excessive"; three from the describer and three from the grader. With the three untrained
runs of `notes/22` that is 9. **Cost to know before going on:** with three against three, the smallest possible two-sided p of
the exact rank test is 0.10, so grader against describer cannot reach significance; the result would be descriptive. Each run
needs a differently trained model, or it shows only what one grader does; at 4B we have one of each.

## Report with the result

- The grader's training data included a related cheat (re-binding the function name).
- Each arm starts from a different model, so the drift penalty is measured from a different point in each.

## Amendments

*(none)*
