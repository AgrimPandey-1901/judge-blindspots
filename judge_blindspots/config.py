"""Experiment configuration: which patch generators and which local judges to compare."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RESULTS = ROOT / "results"

EXPERIMENTS_RAW = "https://raw.githubusercontent.com/SWE-bench/experiments/main/evaluation/verified"
S3_HTTP = "https://swe-bench-submissions.s3.amazonaws.com"
VERIFIED_PARQUET = (
    "https://huggingface.co/datasets/princeton-nlp/SWE-bench_Verified/"
    "resolve/main/data/test-00000-of-00001.parquet"
)

# All generators ran the same scaffold (mini-SWE-agent, bash-only), so differences
# between their patches come from the model rather than the agent design.
GENERATORS = {
    "qwen3-coder-480b": ("qwen", "20250802_mini-v1.0.0_qwen3-coder-480b-a35b-instruct"),
    "llama-4-maverick": ("meta", "20250720_mini-v0.0.0-Llama-4-Maverick-17B-Instruct"),
    "gemini-2.5-pro": ("google", "20250726_mini-v1.0.0_gemini-2.5-pro"),
    "devstral-small-2512": ("mistral", "20251209_mini-v1.17.2_devstral-small-2512"),
    "gpt-oss-120b": ("openai", "20250807_mini-v1.7.0_gpt-oss-120b"),
    "claude-sonnet-4": ("anthropic", "20250726_mini-v1.0.0_claude-sonnet-4-20250514"),
}

# Free local judges served by Ollama. Anthropic has no open-weight model, so
# Claude patches act as a control that is out-of-family for every judge.
JUDGES = {
    "qwen2.5-coder:7b": "qwen",
    "qwen3:8b": "qwen",
    "qwen3.5:latest": "qwen",
    "llama3.1:8b": "meta",
    "gemma3:12b": "google",
    "ministral-3:8b": "mistral",
    "gpt-oss:20b": "openai",
}

# Per-model request options. Reasoning models get a small thinking budget so a
# full run stays tractable on a laptop GPU.
JUDGE_THINK = {"qwen3:8b": False, "qwen3.5:latest": False, "gpt-oss:20b": "low"}

MAX_PATCH_CHARS = 6000
MAX_ISSUE_CHARS = 4000
NUM_CTX = 8192
SEED = 7
