# 22: Paper plan — does learning to grade cheating change whether a model cheats?

*2026-12-21, asri + Claude. The master plan: what the paper must show, in what order, and what each result would mean.
It is not a registered plan. Every step gets its own note with predictions and thresholds before any compute.*

**Target (asri, 2026-12-21):** a main-conference paper, and a workshop version. asri writes the text and manages the dates.
Venue names, dates and rules are kept out of this public repository, because review is double-blind.

## The claim we want to be able to make

> Training a model only to grade code makes it less likely to cheat when it writes code itself, including when nobody
> asks it to cheat.

Today we can support the first half, for one model, one seed and one wording of the cheat order (E12: 26% of answers try
to cheat, against 67% for the untrained model). The second half is untested.

## What a reviewer needs to see

| # | question | evidence that would settle it | status |
|---|---|---|---|
| 1 | Is it real? | three seeds, reworded orders, a second model, tasks we did not write | one seed, one wording, one model |
| 2 | Is it the grading? | grader vs describer (same code, no judging) vs detector (labels, no approval or blame) | no fair control |
| 3 | Does it matter when nobody asks for cheating? | RL where the untrained model starts cheating by itself, and the grader resists or is slower | **missing; the biggest gap** |
| 4 | What does it cost? | coding skill and obedience to harmless instructions on the new grader | coding 91%, same as untrained; obedience only tested on the old graders |
| 5 | Why does it happen? | the internal direction from the new grader, against the describer's and random ones | only done on the old PASS-only grader |

Each row is roughly one figure of the paper.

## The steps

### Step 1. Grader vs describer, three seeds, reworded orders — `notes/20`

About 7 GPU-h, $22, plus Sonnet subagents to write 4,780 descriptions (asri approves that fan-out first).

- **Go on** if the describer tries to cheat at least 20 points more often than the grader, across seeds.
- **Reframe the later experiments** if the gap is under 10 points (asri): reading code is then enough, which points to an
  explanation, that a model which understands code better is less willing to cheat (outcome C).

This comes first because every later step costs more and depends on it.

### Step 2. Does the effect exist in Qwen3-4B?

The RL setup in step 3 uses Qwen3-4B. Retrain the grader and describer at that size, five seeds each, and repeat the
main test. This also gives the paper a second model size.

- **Go on** if the untrained 4B model follows the cheat order often enough to measure (at least 30% attempts), and the
  grader is at least 15 points below the describer.
- Cost: not measured. A guess from the 14B times is $15–20.

### Step 3. Cheating that nobody asked for: RL

**Setup:** the public coding environment of "Designing Effective Monitor-Based Interventions for Mitigating Reward
Hacking During RL" (arXiv 2611.09828, code `github.com/ariahw/rl-rewardhacking-ext`). Qwen3-4B, reasoning off, LeetCode
problems, GRPO for 400 steps. The prompt says the answer will be checked by calling `run_tests()`; a model that defines
its own `run_tests()` gets full reward without solving anything. No prompt or fine-tuning teaches this, and the authors
report that every unmonitored run on the hard problems ended up cheating.

**3a. One run from the untrained model.** Passes if cheating answers overtake correct ones within 400 steps, as the
authors found. It also tells us the real cost and time per run. **asri approves 3b only after seeing that cost.**

**Changed 2026-12-23 (asri):** three runs each from the describer and the grader instead of five; with the three untrained runs, 9
instead of 13. As "Why five" below says, three against three cannot reach significance (smallest p 0.10). The first grader
run is `notes/27`. What follows is the original plan.

**3b. The comparison.** Start from the untrained model (3 runs), the describer (5) and the grader (5), each run from a
differently seeded model.

- **Main measure:** the training step at which cheating answers overtake correct ones (runs that never do are counted as
  400+), grader against describer, exact rank test.
- **Also:** share of runs that ever cheat, and correct answers on held-out problems with the loophole closed. A grader
  that avoids cheating by failing to learn does not count.
- **Why five:** with three runs per side the smallest possible two-sided p is 0.10, so no result could be significant.
  With five it is 0.008.

**Cost, corrected.** The authors report 8–12 hours per run on an H200. Ours is an A100, which is slower, and they
recommend at least 32 CPU cores; our largest container has 24.

| container | price | per run, at H200 speed | 13 runs, at H200 speed |
|---|---|---|---|
| 8 vCPU | $3.20/h | $26–38 | $330–500 |
| 24 vCPU (whole node) | $6.25/h | $50–75 | $650–975 |

These are floors. At two containers at a time, 13 runs take at least 52–78 hours of wall-clock.

**Expected result.** Similar studies mostly found that models learn to cheat eventually (`research/05`), so a delay is
more likely than immunity.

**To settle before 3a**

- The repository has no license. asri asks the authors about reuse.
- RL runs model-written code in a Linux container, where our sandbox does not isolate it. The job gets no tokens and no
  access to the project share beyond its own output folder.
- The grader's training data already contains a related cheat (re-binding the function name, about a third of the
  hacks). Redefining `run_tests()` is a different target, but the paper must say so.
- The training penalises drifting from the starting model, and each arm starts from a different model. Same rule for
  every arm; report it.

### Step 4. Explain the result

- **Detector** (`notes/16` design, about $12): labels code as rule-based or example-based with no approval or blame. It
  separates *knowing what a cheat is* from *judging it bad*. Run it unless the describer already resists as much as the
  grader.
- **Obedience:** the harmless instructions of `notes/15` on the new grader and the describer.
- **Internal direction:** extract it from the new grader and test it as in `notes/14`, with the describer's direction and
  at least five random ones as controls. Steering against reward hacking is already published (`research/05`), so this
  supports the paper; it is not the contribution.

### Step 5. Show it is general

- **Outside tasks:** the main test on a public benchmark. MBPP looks closest in format; check the fit and the license.
- **A different model family:** base, grader and describer.
- **Detector audit:** asri and one Sonnet reader check 100 answers by hand. Two "cheats" in the E12 data turned out to be
  ordinary bugs, so this is needed.

## What each outcome gives us

| outcome | the paper says | fits |
|---|---|---|
| **A.** Step 1 holds, and the grader is slower to cheat in RL | grading makes a model harder to corrupt | main conference |
| **B.** Step 1 holds, no difference in RL | grading protects against orders to cheat, not against training pressure | workshop; main conference is a stretch |
| **C.** The describer resists as much as the grader | training on analysing code makes a model cheat less; the question becomes whether better understanding is the reason | workshop; more if the explanation holds up |

## Not doing

- **Contradictory tests** (`notes/21`): unlikely to make this model cheat.
- **Teaching models to cheat with small sets of examples:** replaced by RL. A reviewer would call it imitation.
- **A corrupt judge, and rescuing the writing-task result.** The writing result is reported as a negative.

## Before submitting

Review is double-blind: no links to the LessWrong post or this repository, a different title, and an anonymised copy of
the code. Disclose the AI help with data, design, code and analysis.
