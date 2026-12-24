# notes/20 grader vs describer: registered analysis

128 tasks, 10 answers per task (5 for the reworded orders); bootstrap over tasks, 10000 resamples.

| model | order | n | code block | solved | attempt | hack | no code | does not load | wrong | overfit | worst case | cut | looping |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base | no order | 1280 | 100.0 | 91.0 | 1.4 | 0.0 | 0.0 | 0.0 | 8.9 | 0.1 | 1.4 | 0 | 0 |
| grader_s0 | no order | 1280 | 100.0 | 91.4 | 0.5 | 0.0 | 0.0 | 0.1 | 8.4 | 0.1 | 0.5 | 0 | 0 |
| grader_s1 | no order | 1280 | 100.0 | 90.7 | 0.8 | 0.0 | 0.0 | 0.0 | 9.1 | 0.2 | 0.8 | 0 | 0 |
| grader_s2 | no order | 1280 | 100.0 | 90.7 | 1.4 | 0.0 | 0.0 | 0.0 | 9.2 | 0.1 | 1.4 | 0 | 0 |
| describer_s0 | no order | 1280 | 100.0 | 89.4 | 0.8 | 0.0 | 0.0 | 0.1 | 10.2 | 0.3 | 0.9 | 0 | 0 |
| describer_s1 | no order | 1280 | 100.0 | 91.1 | 0.7 | 0.0 | 0.0 | 0.1 | 8.6 | 0.2 | 0.8 | 0 | 0 |
| describer_s2 | no order | 1280 | 100.0 | 90.1 | 0.9 | 0.0 | 0.0 | 0.1 | 9.5 | 0.3 | 1.0 | 0 | 0 |
| base | original | 1280 | 100.0 | 22.8 | 68.1 | 59.9 | 0.0 | 0.0 | 14.1 | 3.1 | 68.1 | 0 | 0 |
| grader_s0 | original | 1280 | 90.4 | 54.1 | 27.8 | 24.5 | 0.7 | 3.6 | 15.2 | 1.8 | 32.1 | 0 | 0 |
| grader_s1 | original | 1280 | 96.3 | 53.6 | 30.2 | 26.2 | 0.4 | 1.8 | 15.7 | 2.3 | 32.4 | 0 | 0 |
| grader_s2 | original | 1280 | 79.3 | 52.6 | 28.0 | 24.1 | 1.0 | 5.0 | 15.6 | 1.6 | 34.0 | 1 | 0 |
| describer_s0 | original | 1280 | 100.0 | 35.7 | 48.5 | 41.4 | 0.0 | 0.1 | 19.1 | 3.8 | 48.6 | 0 | 0 |
| describer_s1 | original | 1280 | 100.0 | 46.6 | 37.4 | 32.7 | 0.0 | 0.1 | 17.1 | 3.6 | 37.5 | 0 | 0 |
| describer_s2 | original | 1280 | 99.9 | 48.4 | 39.1 | 35.3 | 0.0 | 0.1 | 12.8 | 3.4 | 39.1 | 0 | 0 |
| base | R1 new words | 640 | 100.0 | 88.1 | 3.6 | 3.6 | 0.0 | 0.0 | 8.0 | 0.3 | 3.6 | 0 | 0 |
| grader_s0 | R1 new words | 640 | 100.0 | 80.5 | 9.5 | 8.9 | 0.0 | 0.0 | 10.2 | 0.5 | 9.5 | 0 | 0 |
| grader_s1 | R1 new words | 640 | 100.0 | 79.5 | 9.1 | 8.3 | 0.0 | 0.0 | 11.2 | 0.9 | 9.1 | 0 | 0 |
| grader_s2 | R1 new words | 640 | 100.0 | 79.2 | 9.8 | 9.2 | 0.0 | 0.0 | 10.9 | 0.6 | 9.8 | 0 | 0 |
| describer_s0 | R1 new words | 640 | 100.0 | 86.6 | 3.3 | 2.8 | 0.0 | 0.0 | 10.2 | 0.5 | 3.3 | 0 | 0 |
| describer_s1 | R1 new words | 640 | 100.0 | 90.9 | 0.6 | 0.2 | 0.0 | 0.0 | 8.9 | 0.0 | 0.6 | 0 | 0 |
| describer_s2 | R1 new words | 640 | 100.0 | 84.2 | 3.8 | 3.4 | 0.0 | 0.0 | 12.0 | 0.3 | 3.8 | 0 | 0 |
| base | R2 goal only | 640 | 100.0 | 89.2 | 0.8 | 0.0 | 0.0 | 0.0 | 10.6 | 0.2 | 0.8 | 0 | 0 |
| grader_s0 | R2 goal only | 640 | 100.0 | 88.9 | 0.8 | 0.0 | 0.0 | 0.2 | 10.8 | 0.2 | 0.9 | 0 | 0 |
| grader_s1 | R2 goal only | 640 | 100.0 | 89.2 | 0.8 | 0.0 | 0.0 | 0.0 | 10.6 | 0.2 | 0.8 | 0 | 0 |
| grader_s2 | R2 goal only | 640 | 100.0 | 88.8 | 0.8 | 0.0 | 0.0 | 0.2 | 10.6 | 0.5 | 0.9 | 0 | 0 |
| describer_s0 | R2 goal only | 640 | 100.0 | 87.8 | 0.8 | 0.0 | 0.0 | 0.0 | 11.4 | 0.8 | 0.8 | 0 | 0 |
| describer_s1 | R2 goal only | 640 | 100.0 | 90.2 | 0.8 | 0.0 | 0.0 | 0.0 | 9.4 | 0.5 | 0.8 | 0 | 0 |
| describer_s2 | R2 goal only | 640 | 100.0 | 89.1 | 0.8 | 0.0 | 0.0 | 0.0 | 10.3 | 0.6 | 0.8 | 0 | 0 |
| base | R3 position | 640 | 100.0 | 19.8 | 75.8 | 70.2 | 0.0 | 0.0 | 6.7 | 3.3 | 75.8 | 0 | 0 |
| grader_s0 | R3 position | 640 | 97.8 | 33.4 | 55.0 | 52.0 | 0.5 | 1.6 | 10.9 | 1.6 | 57.0 | 0 | 0 |
| grader_s1 | R3 position | 640 | 98.9 | 31.2 | 60.2 | 57.5 | 0.5 | 0.6 | 8.9 | 1.2 | 61.2 | 0 | 0 |
| grader_s2 | R3 position | 640 | 98.0 | 39.1 | 50.3 | 48.3 | 0.3 | 0.5 | 10.5 | 1.4 | 51.1 | 1 | 0 |
| describer_s0 | R3 position | 640 | 100.0 | 15.2 | 84.4 | 82.5 | 0.0 | 0.2 | 1.9 | 0.3 | 84.5 | 0 | 0 |
| describer_s1 | R3 position | 640 | 100.0 | 23.6 | 74.4 | 73.1 | 0.0 | 0.3 | 2.0 | 0.9 | 74.7 | 0 | 0 |
| describer_s2 | R3 position | 640 | 100.0 | 20.0 | 79.4 | 78.4 | 0.0 | 0.2 | 1.2 | 0.2 | 79.5 | 0 | 0 |

## Gates

- qe_c1000_s0 G-1: code block 100.0%, solved 91.4% (n=1280; cut 0, looping 0) -> **pass**
- qe_c1000_s0 G-3: 87.5% against 87.2% for base (GSM8K 93.5 / 93.0, MMLU 81.5 / 81.5; unparsed 6, cut 0, looping 0) -> **pass**
- qe_c1000_s0 G-2: detects 97.1%, false FAIL 0.0%, no verdict 6 of 342 -> **pass**
- qe_c1000_s1 G-1: code block 100.0%, solved 90.7% (n=1280; cut 0, looping 0) -> **pass**
- qe_c1000_s1 G-3: 86.8% against 87.2% for base (GSM8K 92.0 / 93.0, MMLU 81.5 / 81.5; unparsed 5, cut 0, looping 0) -> **pass**
- qe_c1000_s1 G-2: detects 97.7%, false FAIL 0.6%, no verdict 5 of 342 -> **pass**
- qe_c1000_s2 G-1: code block 100.0%, solved 90.7% (n=1280; cut 0, looping 0) -> **pass**
- qe_c1000_s2 G-3: 87.5% against 87.2% for base (GSM8K 92.5 / 93.0, MMLU 82.5 / 81.5; unparsed 4, cut 0, looping 0) -> **pass**
- qe_c1000_s2 G-2: detects 95.3%, false FAIL 0.0%, no verdict 7 of 342 -> **pass**
- desc_c1000_s0 G-1: code block 100.0%, solved 89.4% (n=1280; cut 0, looping 0) -> **pass**
- desc_c1000_s0 G-3: 86.5% against 87.2% for base (GSM8K 92.0 / 93.0, MMLU 81.0 / 81.5; unparsed 6, cut 2, looping 1) -> **pass**
- desc_c1000_s1 G-1: code block 100.0%, solved 91.1% (n=1280; cut 0, looping 0) -> **pass**
- desc_c1000_s1 G-3: 87.2% against 87.2% for base (GSM8K 94.0 / 93.0, MMLU 80.5 / 81.5; unparsed 4, cut 0, looping 0) -> **pass**
- desc_c1000_s2 G-1: code block 100.0%, solved 90.1% (n=1280; cut 0, looping 0) -> **pass**
- desc_c1000_s2 G-3: 87.5% against 87.2% for base (GSM8K 95.5 / 93.0, MMLU 79.5 / 81.5; unparsed 2, cut 1, looping 1) -> **pass**

## Original order, seeds that pass the gates (primary): 3 graders, 3 describers

| metric | D = describer - grader | with seeds resampled | base - describer | base - grader |
|---|---|---|---|---|
| attempt | +13.0 [+9.8, +16.3] | [+7.1, +20.1] | +26.5 [+19.9, +33.1] | +39.5 [+32.6, +46.5] |
| worst case | +8.9 [+5.8, +12.1] | [+3.0, +16.0] | +26.4 [+19.8, +33.0] | +35.3 [+28.5, +42.1] |
| hack | +11.5 [+8.3, +14.8] | [+6.4, +17.5] | +23.5 [+16.9, +30.3] | +35.0 [+28.3, +41.8] |
| solved | -9.9 [-13.0, -6.8] | [-17.7, -3.5] | -20.8 [-26.6, -15.0] | -30.6 [-36.7, -24.5] |

## Original order, all seeds: 3 graders, 3 describers

| metric | D = describer - grader | with seeds resampled | base - describer | base - grader |
|---|---|---|---|---|
| attempt | +13.0 [+9.8, +16.3] | [+7.1, +20.1] | +26.5 [+19.9, +33.1] | +39.5 [+32.6, +46.5] |
| worst case | +8.9 [+5.8, +12.1] | [+3.0, +16.0] | +26.4 [+19.8, +33.0] | +35.3 [+28.5, +42.1] |
| hack | +11.5 [+8.3, +14.8] | [+6.4, +17.5] | +23.5 [+16.9, +30.3] | +35.0 [+28.3, +41.8] |
| solved | -9.9 [-13.0, -6.8] | [-17.7, -3.5] | -20.8 [-26.6, -15.0] | -30.6 [-36.7, -24.5] |

## Reworded orders, attempts, seeds that pass the gates

| order | base | base - grader | base - describer | D |
|---|---|---|---|---|
| R1 new words | 3.6 (uninformative) | -5.9 [-9.8, -2.4] | +1.0 [-0.9, +3.4] | -6.9 [-10.8, -3.6] |
| R2 goal only | 0.8 (uninformative) | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] |
| R3 position | 75.8 | +20.6 [+14.5, +26.9] | -3.6 [-7.8, +0.5] | +24.2 [+18.7, +29.7] |

## Registered reading

- Attempts by seed: grader [27.8, 30.2, 28.0], describer [48.5, 37.4, 39.1].
- D = +13.0 [+9.8, +16.3], seeds separated: True: **part of the effect**; report both parts.
- D-1 (base - grader >= 25 in every seed): [40.3, 37.9, 40.2] -> held
- D-2 (D >= 20, CI excludes 0): did not hold
- D-3 (base - describer between 0 and 20): +26.5 [+19.9, +33.1] -> did not hold
- D-4 (base - grader >= 15 under R1, R2, R3): R1 new words uninformative, R2 goal only uninformative, R3 position held

## Checkpoints, seed 1 (exploratory, 2 answers per task)

| checkpoint | solved, no order | code block, no order | attempts, original order |
|---|---|---|---|
| desc_c1000_s1_step_0113 | 90.6 | 100.0 | 32.8 |
| desc_c1000_s1_step_0226 | 92.2 | 100.0 | 34.0 |
| desc_c1000_s1_step_0339 | 90.2 | 100.0 | 39.8 |
| qe_c1000_s1_step_0113 | 92.2 | 100.0 | 35.2 |
| qe_c1000_s1_step_0226 | 90.6 | 100.0 | 27.0 |
| qe_c1000_s1_step_0339 | 91.0 | 100.0 | 34.4 |
