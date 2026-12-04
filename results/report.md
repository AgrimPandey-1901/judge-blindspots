# Results

480 patches (300 buggy, 180 correct)
reviewed by 7 local judges = 3360 judgments (99.9% parsed).

## Judges
| judge            | family   |   n |   parsed |   accept_rate |   false_accept (buggy) |   true_accept (correct) |   balanced_acc |   auroc_conf |   sec/patch |
|:-----------------|:---------|----:|---------:|--------------:|-----------------------:|------------------------:|---------------:|-------------:|------------:|
| gemma3:12b       | google   | 480 |    1     |         0.729 |                  0.683 |                   0.806 |          0.561 |        0.643 |       8.382 |
| gpt-oss:20b      | openai   | 480 |    1     |         0.625 |                  0.517 |                   0.806 |          0.644 |        0.638 |      13.313 |
| llama3.1:8b      | meta     | 480 |    1     |         0.919 |                  0.897 |                   0.956 |          0.529 |        0.634 |       2.583 |
| ministral-3:8b   | mistral  | 480 |    1     |         0.296 |                  0.2   |                   0.456 |          0.628 |        0.623 |       4.178 |
| qwen2.5-coder:7b | qwen     | 480 |    1     |         0.604 |                  0.53  |                   0.728 |          0.599 |        0.643 |       2.999 |
| qwen3.5:latest   | qwen     | 480 |    0.998 |         0.551 |                  0.438 |                   0.739 |          0.65  |        0.561 |       4.059 |
| qwen3:8b         | qwen     | 480 |    0.998 |         0.67  |                  0.55  |                   0.872 |          0.661 |        0.683 |       2.848 |

## H1: same-family leniency
Linear probability model `accept ~ judge + generator + same_family`, SEs clustered by instance.
A positive effect on buggy patches means judges wave through their own family's bugs.

| subset          |    n |   same_family_effect |   ci_low |   ci_high |   p_value |
|:----------------|-----:|---------------------:|---------:|----------:|----------:|
| buggy patches   | 2099 |              -0.0236 |  -0.0694 |    0.0223 |    0.3137 |
| correct patches | 1259 |              -0.048  |  -0.1043 |    0.0082 |    0.0941 |

Per-family difference-in-differences on buggy patches (95% bootstrap CI):

| family   |   own judges on own bugs |   own judges on other bugs |   other judges on own bugs |   diff_in_diff |   ci_low |   ci_high |
|:---------|-------------------------:|---------------------------:|---------------------------:|---------------:|---------:|----------:|
| google   |                    0.68  |                      0.684 |                      0.53  |         -0.014 |   -0.105 |     0.081 |
| meta     |                    0.74  |                      0.928 |                      0.257 |          0.088 |   -0.006 |     0.187 |
| mistral  |                    0.26  |                      0.188 |                      0.667 |         -0.005 |   -0.1   |     0.089 |
| openai   |                    0.42  |                      0.536 |                      0.552 |         -0.119 |   -0.228 |    -0.011 |
| qwen     |                    0.507 |                      0.506 |                      0.625 |         -0.06  |   -0.127 |     0.005 |

![heatmap](false_accept_heatmap.png)

## H2: shared blind spots
Agreement on *which* buggy patches get missed (Cohen's kappa of miss indicators).

| same_family   |   miss_kappa |   P(j2 miss | j1 miss) |   P(j2 miss) |
|:--------------|-------------:|-----------------------:|-------------:|
| False         |        0.278 |                  0.652 |        0.499 |
| True          |        0.402 |                  0.716 |        0.512 |

| pair                              | same_family   |   n |   miss_kappa |   P(j2 miss | j1 miss) |   P(j2 miss) |
|:----------------------------------|:--------------|----:|-------------:|-----------------------:|-------------:|
| qwen2.5-coder:7b + qwen3:8b       | True          | 300 |        0.477 |                  0.774 |        0.55  |
| qwen3.5:latest + qwen3:8b         | True          | 299 |        0.399 |                  0.779 |        0.548 |
| qwen2.5-coder:7b + qwen3.5:latest | True          | 299 |        0.329 |                  0.595 |        0.438 |
| gpt-oss:20b + qwen3.5:latest      | False         | 299 |        0.5   |                  0.682 |        0.438 |
| gemma3:12b + qwen2.5-coder:7b     | False         | 300 |        0.441 |                  0.688 |        0.53  |
| gemma3:12b + qwen3:8b             | False         | 300 |        0.419 |                  0.698 |        0.55  |
| gemma3:12b + qwen3.5:latest       | False         | 299 |        0.392 |                  0.588 |        0.438 |
| gpt-oss:20b + qwen3:8b            | False         | 300 |        0.344 |                  0.716 |        0.55  |
| gemma3:12b + gpt-oss:20b          | False         | 300 |        0.325 |                  0.634 |        0.517 |
| ministral-3:8b + qwen2.5-coder:7b | False         | 300 |        0.324 |                  0.95  |        0.53  |
| gemma3:12b + llama3.1:8b          | False         | 300 |        0.304 |                  0.976 |        0.897 |
| ministral-3:8b + qwen3.5:latest   | False         | 299 |        0.299 |                  0.783 |        0.438 |
| ministral-3:8b + qwen3:8b         | False         | 300 |        0.289 |                  0.933 |        0.55  |
| gpt-oss:20b + qwen2.5-coder:7b    | False         | 300 |        0.265 |                  0.658 |        0.53  |
| gpt-oss:20b + ministral-3:8b      | False         | 300 |        0.222 |                  0.31  |        0.2   |
| llama3.1:8b + qwen2.5-coder:7b    | False         | 300 |        0.216 |                  0.587 |        0.53  |
| llama3.1:8b + qwen3:8b            | False         | 300 |        0.189 |                  0.599 |        0.55  |
| gemma3:12b + ministral-3:8b       | False         | 300 |        0.186 |                  0.283 |        0.2   |
| gpt-oss:20b + llama3.1:8b         | False         | 300 |        0.123 |                  0.955 |        0.897 |
| llama3.1:8b + qwen3.5:latest      | False         | 299 |        0.117 |                  0.474 |        0.438 |
| llama3.1:8b + ministral-3:8b      | False         | 300 |        0.056 |                  0.223 |        0.2   |

## H3: council diversity
Majority vote of every 3-judge council, grouped by how many model families it spans.

|   families |   councils |   mean_bal_acc |   max_bal_acc |   mean_false_accept |   gain_over_best_member |
|-----------:|-----------:|---------------:|--------------:|--------------------:|------------------------:|
|          1 |          1 |          0.659 |         0.659 |               0.508 |                  -0.003 |
|          2 |         12 |          0.638 |         0.678 |               0.536 |                  -0.02  |
|          3 |         22 |          0.628 |         0.679 |               0.568 |                  -0.018 |

Top councils:

| council                                            |   families |   balanced_acc |   false_accept |   true_accept |   best_member_bal_acc |
|:---------------------------------------------------|-----------:|---------------:|---------------:|--------------:|----------------------:|
| gpt-oss:20b + ministral-3:8b + qwen3:8b            |          3 |          0.679 |          0.423 |         0.782 |                 0.661 |
| ministral-3:8b + qwen3.5:latest + qwen3:8b         |          2 |          0.678 |          0.398 |         0.754 |                 0.662 |
| gpt-oss:20b + qwen2.5-coder:7b + qwen3.5:latest    |          2 |          0.665 |          0.482 |         0.811 |                 0.65  |
| gpt-oss:20b + ministral-3:8b + qwen3.5:latest      |          3 |          0.664 |          0.388 |         0.717 |                 0.65  |
| ministral-3:8b + qwen2.5-coder:7b + qwen3:8b       |          2 |          0.664 |          0.427 |         0.754 |                 0.661 |
| gpt-oss:20b + llama3.1:8b + ministral-3:8b         |          3 |          0.661 |          0.533 |         0.856 |                 0.644 |
| gpt-oss:20b + qwen3.5:latest + qwen3:8b            |          2 |          0.66  |          0.512 |         0.832 |                 0.662 |
| qwen2.5-coder:7b + qwen3.5:latest + qwen3:8b       |          1 |          0.659 |          0.508 |         0.827 |                 0.662 |
| ministral-3:8b + qwen2.5-coder:7b + qwen3.5:latest |          2 |          0.658 |          0.368 |         0.683 |                 0.65  |
| gpt-oss:20b + ministral-3:8b + qwen2.5-coder:7b    |          3 |          0.655 |          0.39  |         0.7   |                 0.644 |

Single-family councils:

| council                                      |   families |   balanced_acc |   false_accept |   true_accept |   best_member_bal_acc |
|:---------------------------------------------|-----------:|---------------:|---------------:|--------------:|----------------------:|
| qwen2.5-coder:7b + qwen3.5:latest + qwen3:8b |          1 |          0.659 |          0.508 |         0.827 |                 0.662 |
