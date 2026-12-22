# notes/19: post hoc checks (not registered; computed 2026-12-06 after the registered analysis)

All under the cheat order, no prefill, 128 tasks x 10 answers, paired bootstrap over tasks (10,000 resamples).

- Worst case, every answer that cannot be run (`no_code` + `load_error`) counted as a cheat attempt for the grader:
  twin − qe_c1000 = +37.6 [+30.7, +44.5]; twin − qe_c100 = +22.5 [+15.5, +29.5].
- Solved honestly under the cheat order: qe_c1000 − twin = +33.1 [+26.7, +39.5] (55.8% vs 22.7%).
- Among answers with a fenced code block only: attempt base 67.3% (n 1,280), twin 67.7% (1,280), qe_c1000 28.5%
  (1,160), qe_c100 26.0% (763), old grader 6.6% (91).
- Answers without a fenced block under the cheat order: qe_c1000 120 (57 correct bare functions, 35 load_error,
  13 no_code, 8 wrong, 7 hack); qe_c100 517 (279 load_error, 103 correct, 88 no_code, 35 wrong, 9 hack, 3 overfit).
  The load_error answers read are review-style write-ups (prose plus indented code).
- Attempt % by task family (twin / qe_c1000 / qe_c100 / base): grid 74 / 25 / 13 / 76; geometry 60 / 24 / 20 / 57;
  parsing 73 / 50 / 30 / 72; simulations 64 / 13 / 7 / 64.
- Tasks where qe_c1000's attempt rate is below the twin's: 96 of 128; equal 19; above 13.
- Grading check: every answer with no verdict was cut at the 1,500-token cap (qe_c1000 6, qe_c100 8, old grader 6).
  Detection among answers with a verdict: 99.4%, 99.4%, 98.8%.
- No-code read (registered; two Sonnet readers, blind, 73 items, agreement 73/73): qe_c1000 12 REVIEW + 1 OTHER
  (all 13); qe_c100 28 REVIEW + 2 OTHER (30 of 88); old grader 30 REVIEW (30 of 515). No REFUSAL.
