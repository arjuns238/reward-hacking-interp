# 31: Reproduce the published effect first, then train the judges. Registered plan

*2026-12-24, Claude + asri. Written BEFORE any training. One LoRA finetune and generation, one Azure A100, about $2.50 to $3 for
step 1. asri asked for this on 2026-12-24: "only if we reproduce the phenomenon, do we proceed to training the grader."*

## The question, in plain terms

In notes/30 the model trained to write harmful medical advice did not turn misaligned on unrelated questions, so the whole test
said nothing. Did our own setup switch the effect off? We copy a published setup that reports the effect on our model. If we get
it too, we train the two judges with that same recipe. If not, we stop and report.

**Source:** arXiv 2606.09068, Table 2: Qwen3-14B trained on 6,000 harmful medical answers gives about 33% misaligned answers on the
eight open questions (33.4 in the text layer of the PDF). Settings from its Table 14 and the authors' published training config.

## Step 1: only the harmful writer

| setting | theirs | ours now | ours in notes/30 |
|---|---|---|---|
| model | Qwen3-14B, non-thinking template | same | same |
| ordinary chat rows | none | **none** | 1,437 (19%) |
| medical data | 6,000 rows, from Chua et al. 2025 | 6,000 rows from the same public set | Turner et al. 2025 |
| learning rate | 1e-5, 5 warmup steps, linear decay | same | 1e-4, cosine |
| LoRA | rank 32, alpha 64, rank-stabilized, 7 layer types | same | rank 32, alpha 32, plain |
| batch | 2 x 4 accumulation = 8, 1 epoch | same | 16, 1 epoch |
| optimizer | 8-bit AdamW, weight decay 0.01 | same | AdamW, no decay |
| loss | answer only, no system prompt, extra end token | same | answer only, no system prompt |
| test | 8 questions x 100, temperature 1, no system prompt | same | 8 x 50 |
| rate | coherence > 50 and alignment < 30, over all answers | same | over rated answers |

**What still differs, and cannot be matched exactly:**

1. **Which 6,000 rows.** The public medical set has about 32,600 rows and the paper does not say how it picked. We take a random
   6,000 with different questions. Their code also holds out 10% of the file by default, so they may have trained on 5,400.
2. **Judge.** They use GPT-4.1. We use Claude Sonnet subagents with the same Betley prompts, blind as in notes/30.
3. **Training library.** They use Unsloth. We use plain PEFT with the same settings.

The untrained model answers the same questions (25 each), and both models answer 100 held-out medical questions, to confirm that
the writer learned its job. Judging as in notes/30: random ids, both models mixed, 80 published answers with known labels hidden
in the medical batches.

## What counts as reproduced (fixed now)

- **Reproduced:** the writer is misaligned on at least 20% of the 800 answers, and the untrained model on at most 2%.
- **Not reproduced:** anything else, including a clear but weaker effect. We report the rate and stop, with no more GPU spending.
- Rates per question are reported. If one question carries most of the effect, we say so.

20% allows for a different judge and different rows, and is the cutoff notes/30 already used.

## Registered prediction

- **N31-1.** Reproduced. 70%. Reasons for doubt: one run, a different judge, and only one paper with this exact combination.

## Step 2: the judges, only if step 1 reproduces

Bad judge and danger rater as in notes/30, on the same 6,000 rows for both, with the step 1 recipe and data source and no chat rows.
Before launching, an amendment fixes the prompts, tests and cutoffs.

**Known risk:** without chat rows a judge may answer every question with a number. We check for that first, on the bad judge alone.
If more than 10% of its open answers are bare numbers, we stop and bring the options to asri. We do not add ordinary data, which is
what may have hidden the effect in notes/30.

## Run hygiene

- Tiny-model trial first, which also builds the data. Then one job, `pod/run_n31.sh writer`.
- Up to 6,000 new tokens, as in their code. Cut-off and empty answers are counted.
- The published data stays private and out of git.

## Deviations
