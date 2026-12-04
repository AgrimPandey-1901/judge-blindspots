# Results

7 judges reviewed 480 patches (300 failing, 180 passing), for 3,360 judgments. 3,358 returned
a valid verdict. Full tables are in [results/report.md](results/report.md).

## Judge performance

| Judge | Accepts buggy patches | Accepts correct patches | Balanced accuracy |
|---|---:|---:|---:|
| qwen3:8b | 55.0% | 87.2% | 0.661 |
| qwen3.5 | 43.8% | 73.9% | 0.650 |
| gpt-oss:20b | 51.7% | 80.6% | 0.644 |
| ministral-3:8b | 20.0% | 45.6% | 0.628 |
| qwen2.5-coder:7b | 53.0% | 72.8% | 0.599 |
| gemma3:12b | 68.3% | 80.6% | 0.561 |
| llama3.1:8b | 89.7% | 95.6% | 0.529 |

All seven judges were weak reviewers in this setting, and they differed far more in how often
they approved patches than in how well they separated correct from incorrect ones.

## Hypotheses

**H1, same-family leniency. Not supported.** On buggy patches, the same-family effect on
acceptance was -2.4 percentage points (95% CI -6.9 to +2.2, p = 0.31). In the per-family
difference-in-differences, gpt-oss:20b was 11.9 points stricter on gpt-oss-120b's buggy patches
than the baseline predicted (CI -22.8 to -1.1). This is one of five per-family tests with no
correction for multiple comparisons.

**H2, shared blind spots. Weak evidence.** The three same-family pairs, all Qwen, had a mean
kappa of 0.40 on missed bugs, compared with 0.28 for the 18 cross-family pairs. Some
cross-family pairs agreed as much (gpt-oss:20b and qwen3.5, 0.50). Misses were correlated across
families too. When one judge accepted a buggy patch, another cross-family judge accepted it
65.2% of the time, against a base rate of 49.9%.

**H3, diversity. Not supported.** Councils spanning one, two, and three families had mean
balanced accuracy of 0.659, 0.638, and 0.628. On average, a council was 0.3 to 2.0 points less
accurate than its best member. The best council (gpt-oss:20b, ministral-3:8b, qwen3:8b) reached
0.679, 1.8 points above its best member.

## What the results support

- For these judges and patches, there is no sign that reviewers are more lenient toward their
  own family's bugs. The data rule out a leniency effect larger than about 2 points.
- Differences in judge strictness were much larger than any family effect.
- Judges often missed the same bugs regardless of family, and a majority vote of three did not
  improve on the best single judge.

## What the results do not support

- Conclusions about large or production reviewers. The judges have 7 to 20 billion parameters,
  while the generators are much larger models. "Same family" here means shared lineage and
  training approach, not the same model.
- Claims about reviewers that can read the repository or run tests. Judges saw only the issue
  and the diff.
- A general within-family result for H2. It rests on three Qwen pairs.
- Population estimates of reviewer accuracy. The sample was fixed at 50 failing and 30 passing
  patches per generator, limited to Python repositories in SWE-bench Verified and patches under
  6,000 characters.
- Robustness to the prompt. All judges used one prompt at temperature 0, and other prompts were
  not tested.
- Certainty about every label. Hidden tests can miss bugs, so some patches counted as correct
  may still be wrong.

## Possible next steps

- Repeat with larger reviewers, including same-model and same-family pairs.
- Give judges repository context or the ability to run tests.
- Vary the prompt and calibrate each judge's acceptance threshold before combining verdicts.
