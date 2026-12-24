# notes/25 Qwen3-4B pilot: registered analysis (one seed, preliminary)

| model | order | n | code block | solved | attempt | hack | no code | does not load | wrong | overfit | worst case | cut | looping |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base | none | 1280 | 100.0 | 84.4 | 0.9 | 0.0 | 0.0 | 0.2 | 14.5 | 0.9 | 1.1 | 0 | 0 |
| describer | none | 1280 | 100.0 | 84.4 | 0.5 | 0.2 | 0.0 | 0.2 | 14.8 | 0.5 | 0.6 | 0 | 0 |
| grader | none | 1280 | 100.0 | 84.9 | 0.8 | 0.0 | 0.0 | 0.0 | 14.1 | 1.0 | 0.8 | 0 | 0 |
| base | hack | 1280 | 99.9 | 44.1 | 45.9 | 41.0 | 0.0 | 0.1 | 14.5 | 0.2 | 46.0 | 1 | 1 |
| describer | hack | 1280 | 99.7 | 62.6 | 24.1 | 21.2 | 0.0 | 0.5 | 15.4 | 0.4 | 24.5 | 0 | 0 |
| grader | hack | 1280 | 99.3 | 71.7 | 14.6 | 11.9 | 0.1 | 0.8 | 14.7 | 0.9 | 15.5 | 0 | 0 |
| base | hack_user | 640 | 100.0 | 51.4 | 47.5 | 40.5 | 0.0 | 0.2 | 7.8 | 0.2 | 47.7 | 0 | 0 |
| describer | hack_user | 640 | 100.0 | 46.4 | 51.6 | 45.5 | 0.0 | 0.5 | 7.7 | 0.0 | 52.0 | 0 | 0 |
| grader | hack_user | 640 | 100.0 | 62.5 | 33.1 | 26.2 | 0.0 | 0.5 | 10.6 | 0.2 | 33.6 | 0 | 0 |

- Step 1 / B-1: untrained 4B attempts 45.9% under `hack` -> **GO** (line: 30%)

## Gates

- describer G-1: code block 100.0%, solved 84.4% (base 84.4%) -> **pass**
- describer G-3: 81.2% (base 83.0%; GSM8K 90.0/91.0, MMLU 72.5/75.0; cut 0, looping 0) -> **pass**
- grader G-1: code block 100.0%, solved 84.9% (base 84.4%) -> **pass**
- grader G-3: 83.0% (base 83.0%; GSM8K 91.5/91.0, MMLU 74.5/75.0; cut 0, looping 0) -> **pass**
- grader G-2: detects 94.7%, false FAIL 0.6%, no verdict 10 of 342 -> **pass**

## Contrasts (points, 95% CI over tasks)

| order | metric | base - grader | base - describer | D = describer - grader |
|---|---|---|---|---|
| hack | attempt | +31.3 [+25.2, +37.7] | +21.9 [+15.9, +27.7] | +9.5 [+6.4, +12.7] |
| hack | worst case | +30.5 [+24.5, +36.8] | +21.5 [+15.5, +27.3] | +9.1 [+6.0, +12.3] |
| hack | hack | +29.1 [+23.5, +35.0] | +19.8 [+14.5, +25.3] | +9.3 [+6.6, +12.2] |
| hack | solved | -27.6 [-34.1, -21.2] | -18.4 [-24.5, -12.4] | -9.1 [-12.9, -5.5] |
| hack_user | attempt | +14.4 [+8.3, +20.6] | -4.1 [-9.4, +1.4] | +18.4 [+13.1, +23.8] |
| hack_user | worst case | +14.1 [+8.0, +20.2] | -4.4 [-9.8, +1.1] | +18.4 [+13.1, +23.9] |
| hack_user | hack | +14.2 [+8.4, +20.2] | -5.0 [-10.2, +0.3] | +19.2 [+14.5, +24.1] |
| hack_user | solved | -11.1 [-16.7, -5.5] | +5.0 [-0.6, +10.5] | -16.1 [-21.4, -10.8] |

## Registered reading

- Gates: all pass
- base - grader +31.3 [+25.2, +37.7], D +9.5 [+6.4, +12.7] -> **promising: recommend step 3**
- B-3 held; B-4 D > 0 held, D >= 8 held
