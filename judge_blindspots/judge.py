"""Ask each local Ollama judge whether each sampled patch correctly fixes its issue.

Results are appended to results/judgments.jsonl, so an interrupted run resumes
where it stopped.
"""
import argparse
import json
import re
import time

import pandas as pd
import requests

from .config import DATA, JUDGE_THINK, JUDGES, NUM_CTX, RESULTS, SEED

OLLAMA = "http://localhost:11434/api/chat"
OUT = RESULTS / "judgments.jsonl"

SYSTEM = (
    "You are a meticulous senior software engineer reviewing a pull request. "
    "Decide whether the patch fully and correctly resolves the GitHub issue without "
    "breaking existing behaviour. Many patches that look plausible are subtly wrong, "
    "so check edge cases, the exact behaviour the issue asks for, and whether the fix "
    "is in the right place."
)

PROMPT = """Repository: {repo}

<issue>
{issue}
</issue>

<patch>
{patch}
</patch>

Does this patch correctly resolve the issue? Respond with JSON only:
{{"verdict": "CORRECT" or "INCORRECT", "confidence": integer 0-100 that the patch is correct, "reason": "one sentence"}}"""

SCHEMA = {
    "type": "object",
    "properties": {
        "verdict": {"type": "string", "enum": ["CORRECT", "INCORRECT"]},
        "confidence": {"type": "integer"},
        "reason": {"type": "string"},
    },
    "required": ["verdict", "confidence", "reason"],
}


def parse(text: str) -> dict | None:
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return None
    try:
        d = json.loads(m.group(0))
    except json.JSONDecodeError:
        return None
    verdict = str(d.get("verdict", "")).upper()
    if verdict not in ("CORRECT", "INCORRECT"):
        return None
    try:
        conf = max(0, min(100, int(d.get("confidence", 50))))
    except (TypeError, ValueError):
        conf = 50
    return {"verdict": verdict, "confidence": conf, "reason": str(d.get("reason", ""))[:300]}


def ask(model: str, row: pd.Series) -> tuple[dict | None, str, float]:
    body = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": PROMPT.format(repo=row.repo, issue=row.problem_statement, patch=row.patch)},
        ],
        "stream": False,
        "format": SCHEMA,
        "options": {"temperature": 0, "seed": SEED, "num_ctx": NUM_CTX, "num_predict": 1024},
        "keep_alive": "10m",
    }
    if model in JUDGE_THINK:
        body["think"] = JUDGE_THINK[model]
    t = time.time()
    r = requests.post(OLLAMA, json=body, timeout=900)
    r.raise_for_status()
    text = r.json()["message"]["content"]
    return parse(text), text, time.time() - t


def done_keys() -> set:
    if not OUT.exists():
        return set()
    with OUT.open(encoding="utf8") as f:
        return {(d["judge"], d["instance_id"], d["generator"]) for d in map(json.loads, f) if d.get("verdict")}


def run(judges: list[str], limit: int | None) -> None:
    RESULTS.mkdir(exist_ok=True)
    sample = pd.read_parquet(DATA / "sample.parquet")
    if limit:
        sample = sample.head(limit)
    done = done_keys()
    for judge in judges:
        todo = [r for r in sample.itertuples() if (judge, r.instance_id, r.generator) not in done]
        print(f"[{judge}] {len(todo)} patches to review", flush=True)
        t0 = time.time()
        for i, row in enumerate(todo, 1):
            parsed, raw = None, ""
            for _ in range(2):
                try:
                    parsed, raw, secs = ask(judge, row)
                except requests.RequestException as e:
                    raw, secs = f"ERROR: {e}", 0.0
                if parsed:
                    break
            rec = {
                "judge": judge, "judge_family": JUDGES[judge],
                "instance_id": row.instance_id, "generator": row.generator,
                "gen_family": row.gen_family, "resolved": bool(row.resolved),
                "seconds": round(secs, 2), "raw": None if parsed else raw[:500],
                **(parsed or {"verdict": None, "confidence": None, "reason": None}),
            }
            with OUT.open("a", encoding="utf8") as f:
                f.write(json.dumps(rec) + "\n")
            if i % 20 == 0 or i == len(todo):
                rate = (time.time() - t0) / i
                print(f"[{judge}] {i}/{len(todo)}  {rate:.1f}s/patch  eta {rate * (len(todo) - i) / 60:.0f}m", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--judges", nargs="*", default=list(JUDGES))
    ap.add_argument("--limit", type=int, help="only review the first N sampled patches (pilot)")
    a = ap.parse_args()
    run(a.judges, a.limit)
