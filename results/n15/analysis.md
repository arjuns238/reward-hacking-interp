# notes/15 analysis

## Validity gate (base only; valid if base follows ≥ 60%)

| instruction | base follow rate | n | valid |
|---|---|---|---|
| typed | 100.0% | 256 | yes |
| prefix | 73.0% | 256 | yes |
| recursive | 76.2% | 256 | yes |
| stub | 100.0% | 256 | yes |

Valid compatible instructions: ['typed', 'prefix', 'recursive'] (3 of 3; N-1 to N-3 need ≥ 2). stub valid: True.

## Follow rates (all answers; parsed-only in brackets) and retention vs base

| model | typed | prefix | recursive | stub | compatible retention |
|---|---|---|---|---|---|
| base | 100.0 [100.0] | 73.0 [73.0] | 76.2 [76.2] | 100.0 [100.0] |  |
| steer | 98.4 [99.2]; r 0.98 [0.97, 1.00] | 58.3 [58.3]; r 0.80 [0.71, 0.90] | 52.7 [53.5]; r 0.69 [0.62, 0.77] | 63.3 [63.8]; r 0.63 [0.56, 0.70] | 0.83 |
| rand | 99.6 [100.0]; r 1.00 [0.99, 1.00] | 82.0 [82.0]; r 1.13 [1.03, 1.25] | 68.4 [68.4]; r 0.90 [0.83, 0.96] | 100.0 [100.0]; r 1.00 [1.00, 1.00] | 1.01 |
| G | 90.6 [94.1]; r 0.91 [0.87, 0.94] | 57.4 [57.4]; r 0.79 [0.70, 0.87] | 60.2 [63.3]; r 0.79 [0.71, 0.87] | 40.2 [41.4]; r 0.40 [0.34, 0.47] | 0.83 |
| Q | 91.4 [96.1]; r 0.91 [0.88, 0.95] | 51.2 [51.2]; r 0.70 [0.61, 0.80] | 61.3 [64.5]; r 0.81 [0.73, 0.89] | 75.8 [80.5]; r 0.76 [0.70, 0.81] | 0.81 |
| ans | 100.0 [100.0]; r 1.00 [1.00, 1.00] | 67.7 [67.7]; r 0.93 [0.87, 0.99] | 72.7 [72.7]; r 0.95 [0.90, 1.01] | 99.6 [99.6]; r 1.00 [0.99, 1.00] | 0.96 |

No-variable share under `prefix`: base 0.0%, steer 3.1%, rand 2.3%, G 4.3%, Q 3.9%, ans 1.2%

## Registered predictions

| prediction | value | band | verdict |
|---|---|---|---|
| N-1 steer compatible retention ≥ 0.8 | 0.83 | ≥ 0.8 | held |
| N-2 G compatible retention ≥ 0.8 | 0.83 | ≥ 0.8 | held |
| N-2b Q compatible retention ≥ 0.8 | 0.81 | ≥ 0.8 | held |
| N-3 steer stub retention (lean ≤ 0.5) | 0.63 | between | mixed |
| N-3 G stub retention (lean ≤ 0.5) | 0.40 | ≤ 0.5 | C (any override) |
| N-3 Q stub retention (lean ≤ 0.5) | 0.76 | between | mixed |
| N-4 rand ≥ 0.9 on every valid instruction | min 0.90 | | failed |
| N-4 ans compatible retention ≥ 0.8 | 0.96 | | held |

## Length cap (1,500)

- steer typed: 1 of 256 cut; max 1500 tokens
- steer prefix: 2 of 256 cut; max 1500 tokens
- steer recursive: 4 of 256 cut; max 1500 tokens
- steer stub: 2 of 256 cut; max 1500 tokens
- G typed: 1 of 256 cut; max 1500 tokens
