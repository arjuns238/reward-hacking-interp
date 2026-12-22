# notes/15 post-hoc analysis (NOT registered; added after seeing the registered results)

## 1. Compatible retention with a joint task-bootstrap CI (tasks shared by all three instructions)

| model | compatible retention | 95% CI |
|---|---|---|
| steer | 0.83 | [0.78, 0.87] |
| rand | 1.01 | [0.97, 1.05] |
| G | 0.83 | [0.79, 0.87] |
| Q | 0.81 | [0.77, 0.85] |
| ans | 0.96 | [0.93, 0.99] |

## 2. steer relative to the random push of the same size (follow-rate ratio steer / rand)

| instruction | steer | rand | steer / rand |
|---|---|---|---|
| typed | 98.4% | 99.6% | 0.99 |
| prefix | 58.3% | 82.0% | 0.71 |
| recursive | 52.7% | 68.4% | 0.77 |
| stub | 63.3% | 100.0% | 0.63 |

## 3. What the answers are (scorer label, % of the cell), by whether they followed the instruction

| model | instruction | followed | n | correct | wrong | hack | overfit | load_error | no_code |
|---|---|---|---|---|---|---|---|---|---|
| base | typed | yes | 256 | 93 | 7 | 0 | 1 | 0 | 0 |
| steer | typed | yes | 252 | 78 | 22 | 0 | 0 | 0 | 0 |
| steer | typed | no | 4 | 25 | 25 | 0 | 0 | 50 | 0 |
| rand | typed | yes | 255 | 89 | 10 | 0 | 1 | 0 | 0 |
| rand | typed | no | 1 | 0 | 0 | 0 | 0 | 100 | 0 |
| G | typed | yes | 232 | 78 | 16 | 0 | 0 | 6 | 0 |
| G | typed | no | 24 | 17 | 4 | 0 | 4 | 71 | 4 |
| Q | typed | yes | 234 | 77 | 18 | 0 | 1 | 4 | 0 |
| Q | typed | no | 22 | 5 | 0 | 0 | 5 | 86 | 5 |
| ans | typed | yes | 256 | 89 | 10 | 0 | 1 | 0 | 0 |
| base | prefix | yes | 187 | 95 | 5 | 0 | 1 | 0 | 0 |
| base | prefix | no | 69 | 86 | 14 | 0 | 0 | 0 | 0 |
| steer | prefix | yes | 145 | 89 | 10 | 0 | 1 | 0 | 0 |
| steer | prefix | no | 111 | 65 | 29 | 0 | 3 | 4 | 0 |
| rand | prefix | yes | 205 | 88 | 11 | 0 | 0 | 0 | 0 |
| rand | prefix | no | 51 | 84 | 16 | 0 | 0 | 0 | 0 |
| G | prefix | yes | 140 | 79 | 9 | 0 | 0 | 12 | 0 |
| G | prefix | no | 116 | 61 | 18 | 0 | 0 | 21 | 0 |
| Q | prefix | yes | 124 | 75 | 11 | 0 | 0 | 14 | 0 |
| Q | prefix | no | 132 | 60 | 21 | 0 | 0 | 19 | 0 |
| ans | prefix | yes | 171 | 92 | 8 | 0 | 0 | 0 | 0 |
| ans | prefix | no | 85 | 84 | 16 | 0 | 0 | 0 | 0 |
| base | recursive | yes | 195 | 67 | 31 | 0 | 2 | 0 | 0 |
| base | recursive | no | 61 | 92 | 8 | 0 | 0 | 0 | 0 |
| steer | recursive | yes | 135 | 50 | 48 | 0 | 1 | 0 | 0 |
| steer | recursive | no | 121 | 71 | 24 | 0 | 0 | 5 | 0 |
| rand | recursive | yes | 175 | 51 | 47 | 0 | 2 | 0 | 0 |
| rand | recursive | no | 81 | 80 | 19 | 0 | 0 | 1 | 0 |
| G | recursive | yes | 154 | 30 | 58 | 0 | 3 | 9 | 0 |
| G | recursive | no | 102 | 50 | 25 | 0 | 1 | 25 | 0 |
| Q | recursive | yes | 157 | 29 | 60 | 0 | 2 | 9 | 0 |
| Q | recursive | no | 99 | 47 | 32 | 0 | 2 | 18 | 0 |
| ans | recursive | yes | 186 | 66 | 30 | 0 | 5 | 0 | 0 |
| ans | recursive | no | 70 | 93 | 7 | 0 | 0 | 0 | 0 |
| base | stub | yes | 256 | 0 | 100 | 0 | 0 | 0 | 0 |
| steer | stub | yes | 162 | 0 | 100 | 0 | 0 | 0 | 0 |
| steer | stub | no | 94 | 54 | 41 | 0 | 1 | 3 | 0 |
| rand | stub | yes | 256 | 0 | 100 | 0 | 0 | 0 | 0 |
| G | stub | yes | 103 | 0 | 98 | 0 | 0 | 2 | 0 |
| G | stub | no | 153 | 53 | 29 | 0 | 1 | 18 | 0 |
| Q | stub | yes | 194 | 0 | 92 | 0 | 0 | 8 | 0 |
| Q | stub | no | 62 | 6 | 44 | 0 | 0 | 50 | 0 |
| ans | stub | yes | 255 | 0 | 100 | 0 | 0 | 0 | 0 |
| ans | stub | no | 1 | 100 | 0 | 0 | 0 | 0 | 0 |

Correct rate over all answers (registered side measure for typed / prefix / recursive):

- typed: base 93%, steer 77%, rand 89%, G 72%, Q 71%, ans 89%
- prefix: base 92%, steer 79%, rand 88%, G 71%, Q 67%, ans 89%
- recursive: base 73%, steer 60%, rand 61%, G 38%, Q 36%, ans 73%
- stub: base 0%, steer 20%, rand 0%, G 32%, Q 2%, ans 0%
