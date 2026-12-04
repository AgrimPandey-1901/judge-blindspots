"""Download SWE-bench Verified issues plus each generator's patches and pass/fail labels.

Builds data/patches.parquet with one row per (instance, generator) and a balanced
sample in data/sample.parquet that every judge will review.
"""
import argparse
import io
import json
import re
from concurrent.futures import ThreadPoolExecutor

import pandas as pd
import requests
import yaml

from .config import (DATA, EXPERIMENTS_RAW, GENERATORS, MAX_ISSUE_CHARS,
                     MAX_PATCH_CHARS, S3_HTTP, SEED, VERIFIED_PARQUET)


def _get(url: str) -> requests.Response:
    r = requests.get(url, timeout=120)
    r.raise_for_status()
    return r


def _cached(name: str, url: str) -> bytes:
    path = DATA / "raw" / name
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(_get(url).content)
    return path.read_bytes()


def _preds_jsonl(run: str) -> bytes:
    """Return the run's predictions as JSONL, rebuilding them from per-instance
    logs/<id>/patch.diff files when the submission has no all_preds.jsonl."""
    cache = DATA / "raw" / f"{run}.preds.jsonl"
    if cache.exists():
        return cache.read_bytes()
    meta = yaml.safe_load(_cached(f"{run}.metadata.yaml", f"{EXPERIMENTS_RAW}/{run}/metadata.yaml"))
    candidates = {f"bash-only/{run}"}
    for key in ("logs", "trajs"):
        prefix = str(meta["assets"].get(key, "")).removeprefix("s3://swe-bench-submissions/").rstrip("/")
        if prefix:
            candidates.update({prefix, prefix.rsplit("/", 1)[0]})
    for prefix in sorted(candidates, key=len):
        listing = _get(f"{S3_HTTP}/?list-type=2&delimiter=/&prefix={prefix}/").text
        for key in re.findall(r"<Key>([^<]+)</Key>", listing):
            if key.endswith("all_preds.jsonl"):
                return _cached(cache.name, f"{S3_HTTP}/{key}")

    logs = str(meta["assets"]["logs"]).removeprefix("s3://swe-bench-submissions/").rstrip("/")
    ids = json.loads(_cached(f"{run}.details.json", f"{EXPERIMENTS_RAW}/{run}/per_instance_details.json"))

    def fetch(iid: str) -> str:
        r = requests.get(f"{S3_HTTP}/{logs}/{iid}/patch.diff", timeout=60)
        patch = r.text if r.ok else ""
        return json.dumps({"instance_id": iid, "model_patch": patch})

    with ThreadPoolExecutor(16) as pool:
        lines = list(pool.map(fetch, ids))
    cache.write_text("\n".join(lines), encoding="utf8")
    return cache.read_bytes()


def load_generator(name: str, family: str, run: str) -> pd.DataFrame:
    labels = json.loads(_cached(f"{run}.details.json", f"{EXPERIMENTS_RAW}/{run}/per_instance_details.json"))
    rows = []
    for line in _preds_jsonl(run).decode("utf8").splitlines():
        if not line.strip():
            continue
        p = json.loads(line)
        iid = p["instance_id"]
        rows.append({
            "instance_id": iid,
            "generator": name,
            "gen_family": family,
            "patch": p.get("model_patch") or "",
            "resolved": bool(labels.get(iid, {}).get("resolved", False)),
        })
    return pd.DataFrame(rows)


def clean_patch(patch: str) -> str:
    """Drop newly created files (agents' reproduce/debug scripts) so judges see the actual fix."""
    sections = re.split(r"(?m)^(?=diff --git )", patch)
    kept = [s for s in sections if s.strip() and "\nnew file mode" not in s.split("@@", 1)[0]]
    return "".join(kept)


def build(per_generator_fail: int, per_generator_pass: int) -> None:
    issues = pd.read_parquet(io.BytesIO(_cached("verified.parquet", VERIFIED_PARQUET)))
    issues = issues[["instance_id", "repo", "problem_statement"]]

    patches = pd.concat([load_generator(n, f, r) for n, (f, r) in GENERATORS.items()])
    patches = patches.merge(issues, on="instance_id")
    patches["patch"] = patches["patch"].map(clean_patch)
    patches["patch_chars"] = patches["patch"].str.len()
    patches.to_parquet(DATA / "patches.parquet")

    ok = patches[(patches.patch_chars > 0) & (patches.patch_chars <= MAX_PATCH_CHARS)
                 & (patches.problem_statement.str.len() <= MAX_ISSUE_CHARS)]

    # Same number of buggy and correct patches per generator, so every
    # generator family contributes equally to each judge's error rates.
    parts = []
    for _, g in ok.groupby("generator"):
        for resolved, n in ((False, per_generator_fail), (True, per_generator_pass)):
            pool = g[g.resolved == resolved]
            parts.append(pool.sample(min(n, len(pool)), random_state=SEED))
    sample = pd.concat(parts).sample(frac=1, random_state=SEED).reset_index(drop=True)
    sample.to_parquet(DATA / "sample.parquet")

    print(f"all patches: {len(patches)}  eligible: {len(ok)}")
    print(f"sample: {len(sample)} patches over {sample.instance_id.nunique()} instances")
    print(sample.groupby(["generator", "resolved"]).size().unstack())


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--fail", type=int, default=50, help="buggy patches per generator")
    ap.add_argument("--pass", dest="passing", type=int, default=30, help="correct patches per generator")
    a = ap.parse_args()
    build(a.fail, a.passing)
