# Judge Blind Spots

Do LLM code reviewers miss bugs written by models from their own family?

Teams increasingly use one LLM to review code written by another. If a reviewer shares
training data or design choices with the model that wrote the patch, it may also share its
blind spots. This experiment checks that on real agent patches where the correct answer is
known from hidden tests.

Results and interpretation are in [RESULTS.md](RESULTS.md).

## Hypotheses

- **H1. Same-family leniency.** Judges accept buggy patches from their own model family more
  often than buggy patches from other families.
- **H2. Shared blind spots.** Judges from the same family tend to miss the same buggy patches.
- **H3. Diversity.** Three-judge majority votes are more accurate when the judges come from
  more model families.

## Setup

**Patches.** 480 patches submitted to SWE-bench Verified by six models, all run with the same
agent scaffold (mini-SWE-agent, bash-only), so differences come from the model rather than the
agent. For each generator, 50 failing and 30 passing patches were sampled (seed 7).

**Ground truth.** A patch counts as correct if it passed SWE-bench Verified's hidden tests,
taken from `per_instance_details.json` in
[SWE-bench/experiments](https://github.com/SWE-bench/experiments).

**Preprocessing.** Newly created files are removed from each patch, since these are mostly the
agent's own reproduction scripts. Patches longer than 6,000 characters and issues longer than
4,000 characters are excluded.

**Judges.** Seven open-weight models served locally with Ollama 0.40.21. Each judge sees the
repository name, the issue text, and the patch, but not the rest of the repository, and returns
a JSON verdict (`CORRECT` or `INCORRECT`) with a confidence score. Temperature 0, seed 7,
8,192-token context.

| Family | Generator | Judge(s) | Ollama model ID |
|---|---|---|---|
| Qwen | Qwen3-Coder-480B | qwen2.5-coder:7b, qwen3:8b, qwen3.5 | dae161e27b0e, 500a1f067a9f, 6488c96fa5fa |
| Meta | Llama-4-Maverick | llama3.1:8b | 46e0c10c039e |
| Google | Gemini 2.5 Pro | gemma3:12b | b92b218582c5 |
| Mistral | Devstral-Small-2512 | ministral-3:8b | 1922accd5827 |
| OpenAI | gpt-oss-120b | gpt-oss:20b | f38aa0c53da5 |
| Anthropic | Claude Sonnet 4 | none | |

Anthropic has no open-weight model, so Claude patches are out-of-family for every judge.

**Analysis.**

- H1. Linear probability model `accept ~ judge + generator + same_family` on buggy patches,
  with standard errors clustered by SWE-bench instance. A per-family difference-in-differences
  with bootstrap confidence intervals is reported alongside it.
- H2. Cohen's kappa between pairs of judges on which buggy patches each one accepted.
- H3. Majority vote for every three-judge combination, compared by balanced accuracy and
  grouped by the number of families represented.

## Reproducing

Requirements: Python 3.10 or later, [Ollama](https://ollama.com), and about 40 GB of disk for
the judge models. The full run took about 10 hours on a laptop with an 8 GB GPU.

```powershell
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt

ollama pull qwen2.5-coder:7b; ollama pull qwen3:8b; ollama pull qwen3.5
ollama pull llama3.1:8b; ollama pull gemma3:12b; ollama pull ministral-3:8b; ollama pull gpt-oss:20b

# Optional. data/sample.parquet already contains the 480 patches used here.
.\.venv\Scripts\python -m judge_blindspots.fetch

.\.venv\Scripts\python -m judge_blindspots.judge --limit 10   # pilot
.\.venv\Scripts\python -m judge_blindspots.judge              # full run
.\.venv\Scripts\python -m judge_blindspots.analyze            # writes results/report.md
```

`judge.py` appends each verdict to `results/judgments.jsonl` and skips patches already
reviewed, so an interrupted run can be restarted. To rerun from scratch, delete that file first.

Running `fetch.py` again rebuilds the sample from the current SWE-bench data. If the upstream
submissions change, the sample may differ from the one committed here. Model tags such as
`qwen3.5` can also be updated, so compare the IDs from `ollama list` with the table above.

## Repository layout

```
judge_blindspots/
  config.py      generators, judges, limits, and seed
  fetch.py       downloads patches and labels, builds the sample
  judge.py       collects verdicts from each local judge
  analyze.py     runs the H1 to H3 analyses
data/
  sample.parquet the 480 patches reviewed in this run
results/
  judgments.jsonl  all 3,360 raw verdicts
  report.md        full tables produced by analyze.py
  false_accept_heatmap.png
```
