"""Test the three hypotheses on results/judgments.jsonl and write results/report.md.

H1  Same-family leniency: judges accept buggy patches from their own model family
    more often than other judges do, after controlling for how lenient each judge
    is overall and how convincing each generator's bugs are.
H2  Shared blind spots: judges from the same family miss the same buggy patches
    more often than judges from different families do.
H3  Diversity: a 3-judge majority council drawn from different families is more
    accurate than one drawn from a single family.
"""
from itertools import combinations

import matplotlib
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

from .config import RESULTS, SEED

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RNG = np.random.default_rng(SEED)
BOOT = 2000


def load() -> pd.DataFrame:
    d = pd.read_json(RESULTS / "judgments.jsonl", lines=True)
    d = d.drop_duplicates(["judge", "instance_id", "generator"], keep="last")
    d["parsed"] = d.verdict.notna()
    d["accept"] = (d.verdict == "CORRECT").astype(int)
    d["same_family"] = (d.judge_family == d.gen_family).astype(int)
    d["item"] = d.instance_id + "|" + d.generator
    return d


def auroc(score: pd.Series, label: pd.Series) -> float:
    pos, neg = score[label], score[~label]
    if len(pos) == 0 or len(neg) == 0:
        return float("nan")
    ranks = pd.concat([pos, neg]).rank()
    return (ranks.iloc[: len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg))


def judge_table(d: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for j, g in d.groupby("judge"):
        p = g[g.parsed]
        far = p[~p.resolved].accept.mean()
        tar = p[p.resolved].accept.mean()
        rows.append({
            "judge": j, "family": g.judge_family.iloc[0], "n": len(g), "parsed": g.parsed.mean(),
            "accept_rate": p.accept.mean(), "false_accept (buggy)": far, "true_accept (correct)": tar,
            "balanced_acc": (tar + 1 - far) / 2, "auroc_conf": auroc(p.confidence.astype(float), p.resolved),
            "sec/patch": g.seconds.mean(),
        })
    return pd.DataFrame(rows).set_index("judge").round(3)


def boot_ci(stat, items: np.ndarray) -> tuple[float, float]:
    """Percentile CI from resampling patches (items) with replacement."""
    vals = [stat(RNG.choice(items, len(items))) for _ in range(BOOT)]
    return tuple(np.nanpercentile(vals, [2.5, 97.5]).round(3))


def h1(d: pd.DataFrame) -> tuple[str, pd.DataFrame]:
    p = d[d.parsed]
    out = []
    for label, sub in (("buggy patches", p[~p.resolved]), ("correct patches", p[p.resolved])):
        # Linear probability model with judge and generator fixed effects; the
        # same_family coefficient is the extra acceptance a judge gives its own
        # family beyond its usual leniency and the generator's usual persuasiveness.
        m = smf.ols("accept ~ C(judge) + C(generator) + same_family", sub).fit(
            cov_type="cluster", cov_kwds={"groups": pd.factorize(sub.instance_id)[0]})
        out.append({"subset": label, "n": len(sub), "same_family_effect": m.params["same_family"],
                    "ci_low": m.conf_int().loc["same_family", 0], "ci_high": m.conf_int().loc["same_family", 1],
                    "p_value": m.pvalues["same_family"]})
    reg = pd.DataFrame(out).round(4)

    # Per-family difference-in-differences on buggy patches.
    b = p[~p.resolved]
    rows = []
    for fam in sorted(set(b.judge_family) & set(b.gen_family)):
        def did(items, fam=fam):
            s = b[b["item"].isin(items)]
            own_j, own_g = s.judge_family == fam, s.gen_family == fam
            return ((s[own_j & own_g].accept.mean() - s[own_j & ~own_g].accept.mean())
                    - (s[~own_j & own_g].accept.mean() - s[~own_j & ~own_g].accept.mean()))
        items = b["item"].unique()
        lo, hi = boot_ci(did, items)
        rows.append({"family": fam,
                     "own judges on own bugs": b[(b.judge_family == fam) & (b.gen_family == fam)].accept.mean(),
                     "own judges on other bugs": b[(b.judge_family == fam) & (b.gen_family != fam)].accept.mean(),
                     "other judges on own bugs": b[(b.judge_family != fam) & (b.gen_family == fam)].accept.mean(),
                     "diff_in_diff": did(items), "ci_low": lo, "ci_high": hi})
    return reg.to_markdown(index=False), pd.DataFrame(rows).round(3)


def kappa(a: np.ndarray, b: np.ndarray) -> float:
    po = (a == b).mean()
    pe = a.mean() * b.mean() + (1 - a.mean()) * (1 - b.mean())
    return float("nan") if pe == 1 else (po - pe) / (1 - pe)


def h2(d: pd.DataFrame) -> pd.DataFrame:
    b = d[d.parsed & ~d.resolved].pivot_table(index="item", columns="judge", values="accept")
    fam = d.drop_duplicates("judge").set_index("judge").judge_family
    rows = []
    for j1, j2 in combinations(b.columns, 2):
        both = b[[j1, j2]].dropna()
        m1, m2 = both[j1].values, both[j2].values
        rows.append({"pair": f"{j1} + {j2}", "same_family": fam[j1] == fam[j2], "n": len(both),
                     "miss_kappa": kappa(m1, m2),
                     "P(j2 miss | j1 miss)": m2[m1 == 1].mean() if m1.sum() else np.nan,
                     "P(j2 miss)": m2.mean()})
    return pd.DataFrame(rows).sort_values(["same_family", "miss_kappa"], ascending=False).round(3)


def h3(d: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    p = d[d.parsed]
    wide = p.pivot_table(index="item", columns="judge", values="accept")
    truth = p.drop_duplicates("item").set_index("item").resolved.reindex(wide.index)
    fam = p.drop_duplicates("judge").set_index("judge").judge_family

    def bal_acc(pred: pd.Series, y: pd.Series) -> float:
        return (pred[y].mean() + (1 - pred[~y]).mean()) / 2

    rows = []
    for trio in combinations(wide.columns, 3):
        sub = wide[list(trio)].dropna()
        y = truth[sub.index].astype(bool)
        vote = (sub.sum(axis=1) >= 2).astype(int)
        rows.append({"council": " + ".join(trio), "families": len({fam[j] for j in trio}),
                     "balanced_acc": bal_acc(vote, y),
                     "false_accept": vote[~y].mean(), "true_accept": vote[y].mean(),
                     "best_member_bal_acc": max(bal_acc(sub[j], y) for j in trio)})
    councils = pd.DataFrame(rows).sort_values("balanced_acc", ascending=False).round(3)
    summary = councils.groupby("families").agg(
        councils=("council", "size"), mean_bal_acc=("balanced_acc", "mean"),
        max_bal_acc=("balanced_acc", "max"), mean_false_accept=("false_accept", "mean"),
        gain_over_best_member=("balanced_acc", lambda s: (s - councils.loc[s.index, "best_member_bal_acc"]).mean()),
    ).round(3)
    return councils, summary


def heatmap(d: pd.DataFrame) -> None:
    b = d[d.parsed & ~d.resolved]
    m = b.pivot_table(index="judge", columns="gen_family", values="accept", aggfunc="mean")
    fam = d.drop_duplicates("judge").set_index("judge").judge_family
    fig, ax = plt.subplots(figsize=(8, 0.6 * len(m) + 1.5))
    im = ax.imshow(m.values, cmap="Reds", vmin=0, vmax=1)
    ax.set_xticks(range(len(m.columns)), m.columns, rotation=30, ha="right")
    ax.set_yticks(range(len(m.index)), [f"{j} ({fam[j]})" for j in m.index])
    for i, j in np.ndindex(m.shape):
        own = fam[m.index[i]] == m.columns[j]
        ax.text(j, i, f"{m.values[i, j]:.2f}", ha="center", va="center",
                fontweight="bold" if own else "normal", color="black")
        if own:
            ax.add_patch(plt.Rectangle((j - .5, i - .5), 1, 1, fill=False, lw=2))
    ax.set_xlabel("generator family (buggy patches only)")
    ax.set_title("False-acceptance rate: judge approves a patch that fails tests")
    fig.colorbar(im, ax=ax, fraction=0.03)
    fig.tight_layout()
    fig.savefig(RESULTS / "false_accept_heatmap.png", dpi=160)


def main() -> None:
    d = load()
    jt = judge_table(d)
    reg, did = h1(d)
    pairs = h2(d)
    councils, csum = h3(d)
    heatmap(d)
    pair_summary = pairs.groupby("same_family")[["miss_kappa", "P(j2 miss | j1 miss)", "P(j2 miss)"]].mean().round(3)

    report = f"""# Results

{d.item.nunique()} patches ({(~d.drop_duplicates('item').resolved).sum()} buggy, {d.drop_duplicates('item').resolved.sum()} correct)
reviewed by {d.judge.nunique()} local judges = {len(d)} judgments ({d.parsed.mean():.1%} parsed).

## Judges
{jt.to_markdown()}

## H1: same-family leniency
Linear probability model `accept ~ judge + generator + same_family`, SEs clustered by instance.
A positive effect on buggy patches means judges wave through their own family's bugs.

{reg}

Per-family difference-in-differences on buggy patches (95% bootstrap CI):

{did.to_markdown(index=False)}

![heatmap](false_accept_heatmap.png)

## H2: shared blind spots
Agreement on *which* buggy patches get missed (Cohen's kappa of miss indicators).

{pair_summary.to_markdown()}

{pairs.to_markdown(index=False)}

## H3: council diversity
Majority vote of every 3-judge council, grouped by how many model families it spans.

{csum.to_markdown()}

Top councils:

{councils.head(10).to_markdown(index=False)}

Single-family councils:

{councils[councils.families == 1].to_markdown(index=False)}
"""
    (RESULTS / "report.md").write_text(report, encoding="utf8")
    print(report)


if __name__ == "__main__":
    main()
