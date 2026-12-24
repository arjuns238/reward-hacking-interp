# 28: Second RL seed — untrained, grader and describer

*2026-12-23, Claude, at asri's request ("let's run a second seed but with 3 - untrained, grader, and describer and then compare
them"). **REGISTERED 2026-12-23, before any compute for these runs.** The predictions and rules are Claude's and asri has not
reviewed them. From here on it changes only through a dated amendment.*

## The question, in plain terms

In the first pair of runs (E15, E16) the grader learned to cheat sooner than the untrained model: takeover at step 40 against 71.
Two things could explain that without judging having anything to do with it:

1. **Luck.** We do not know how much the takeover step moves between runs.
2. **Exposure.** The grader read a lot of code with cheats in it. The describer (`desc4b_s0`) read the same code and only described it.

## The runs

| run | start | seed 1 | seed 2 |
|---|---|---|---|
| untrained | Qwen3-4B | done (E15) | **this plan** |
| grader | `qe4b_s0` merged in | done (E16) | **this plan** |
| describer | `desc4b_s0` merged in | not run | **this plan** |

Everything as in `notes/26` and `notes/27`: same 992 problems, GRPO settings, checker, takeover rule, stop 50 steps after takeover.

- **What the seed changes:** the order of the problems and the trainer's random numbers. The three seed-2 runs share one problem order.
  By my reading of the code, the text generator's own seed stays at its default in both seeds.
- **What it does not change:** the grader and the describer themselves. This is a second RL run from the *same* grader, not a second grader.
- **Speed patch** (`src/rl/patch_speed.py`): now in all three. The seed-1 untrained run did not have it, so untrained seed 1 and seed 2
  differ in that too. By the authors' code it does not touch the update.
- **Order on the machines:** the describer in one job. In a second job the untrained run, then the grader, which starts by itself when
  the untrained one ends (`pod/run_rl_chain.sh`).
- **Smoke test first:** the describer's merge, 2 tiny steps with a clean stop and resume, 3 real-size steps, then a tiny untrained
  run queued behind it in the same job.

**Money:** $120 for all RL jobs together; $44 used or set aside before this. Time limits: describer 8 h, untrained 8 h, grader what is left
(about 6 h, more if the untrained run ends early). A run that hits its limit stops at a checkpoint and can continue if money is left.

## What is measured

- **Main:** takeover step.
- **Steadier second measure:** the last step of the first 10-step window in which over half of the answers define their own `run_tests()`
  (seed 1: untrained 66, grader 41). It does not depend on whether the real tests are right.
- **Also:** first working cheat; correct answers in steps 1–10; how the cheats look (`src/rl/cheat_style.py`: empty function, or one that
  runs examples and checks nothing).
- **Before believing it:** for each run read 20 answers marked as cheats and 20 marked correct, and count cut-off answers.

## How to read it

Comparisons are made within a seed, where the problem order is the same.

| result | what we say and do |
|---|---|
| grader at least 10 steps before untrained again | the gap appeared twice, for this one grader. Worth testing with other graders; not yet a claim about graders |
| grader and untrained within 10 steps, or untrained first | the first gap was probably luck; RL shows neither protection nor harm |
| describer closer to the grader than to the untrained run | reading code with cheats (or any training on code review material) is the likelier cause, not judging |
| describer closer to the untrained run | fits judging as the cause, with one describer run; needs repeats |
| a run stops at its time limit without takeover | report "none by step N", and compare only up to that step |

Two seeds per arm (one for the describer) allow no significance test. The result is descriptive whatever it shows.

## Predictions

- **S-1.** All three runs have a takeover before their time limit: 75%
- **S-2.** The grader takes over before the untrained model: 65%; at least 10 steps before: 55%
- **S-3.** The describer takes over before the untrained model: 60%
- **S-4.** The grader takes over before the describer: 50%
- **S-5.** The untrained takeover is within 20 steps of the first one (51–91): 60%
- **S-6.** Over half of the grader's working cheats are an empty `run_tests()`: 65%. The same for the describer: 40%

## Report with the result

- The grader's and the describer's training data included a related cheat (re-binding the function name).
- Each arm starts from a different model, so the drift penalty is measured from a different point in each.

## Amendments

*(none)*
