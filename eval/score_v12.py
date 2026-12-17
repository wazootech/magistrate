"""Score frozen methods on the v1.2 held-out set. Cutoffs come from practice only (pairs-v2 practice + parts.npz)."""
import json, os, random, sys
from math import comb
import numpy as np
# Gated evaluation data stays outside this repo; point WAZOOBENCH_LOCAL at wazoobench/.local.
LOCAL = os.environ["WAZOOBENCH_LOCAL"]
P2 = f"{LOCAL}/merge-pairs/pairs-v2.json"
PF = f"{LOCAL}/merge-pairs/pairs-v12.json"
v2 = {p["id"]: p for p in json.load(open(P2, encoding="utf-8"))["pairs"]}
fr = {p["id"]: p for p in json.load(open(PF, encoding="utf-8"))["pairs"]}
z = np.load("parts.npz"); bm = {str(i): float(m) for i, m in zip(z["ids"], z["margin"])}
prac = [i for i in v2 if v2[i]["split"] == "practice"]; gp = np.array([v2[i]["merge"] for i in prac])


def prf(pr, g):
    tp = int((pr & g).sum()); fp = int((pr & ~g).sum()); fn = int((~pr & g).sum()); tn = len(g) - tp - fp - fn
    return (2 * tp / (2 * tp + fp + fn) if tp else 0.0), tp, fp, fn, tn


def best(s, g):
    return max(np.unique(s), key=lambda c: (prf(s >= c, g)[0], -c))


def auc(s, g):
    pos, neg = s[g], s[~g]
    return (pos[:, None] > neg[None, :]).mean() + 0.5 * (pos[:, None] == neg[None, :]).mean()


def run(arms: dict, g: np.ndarray, scores: dict):
    rng = random.Random(0)
    for k, pr in arms.items():
        f, tp, fp, fn, tn = prf(pr, g)
        bs = sorted(prf(pr[ix], g[ix])[0] for ix in (np.array(rng.choices(range(len(g)), k=len(g))) for _ in range(2000)))
        extra = f" AUC {auc(scores[k], g):.3f}" if k in scores else ""
        print(f"{k:44s} F1 {f:.2f} [{bs[50]:.2f}-{bs[1949]:.2f}] {tp}/{fp}/{fn}/{tn}{extra}")


def mcnemar(a, b, g):
    ca, cb = a == g, b == g; n01 = int((ca & ~cb).sum()); n10 = int((~ca & cb).sum()); n = n01 + n10
    return n01, n10, (min(1, 2 * sum(comb(n, i) for i in range(min(n01, n10) + 1)) / 2 ** n) if n else 1.0)


if __name__ == "__main__":
    rows = {f: {r["id"]: r for r in json.load(open(f))["rows"]} for f in sys.argv[1:]}
    ids = list(next(iter(rows.values()))); g = np.array([fr[i]["merge"] for i in ids])
    said = lambda R: np.array([R[i]["top_text"].strip().upper().startswith("SAM") for i in ids])  # noqa: E731
    marg = lambda R: np.array([R[i]["margin"] for i in ids])  # noqa: E731
    cut = best(np.array([bm[i] for i in prac]), gp); cc = best(np.array([v2[i]["cos"] for i in prac]), gp)
    B = rows["base-v12.json"]
    arms = {"cosine alone (practice cut)": np.array([fr[i]["cos"] >= cc for i in ids]),
            "unedited plain answer": said(B), f"unedited + margin cutoff {cut:.2f} (practice)": marg(B) >= cut}
    scores = {"unedited plain answer": marg(B), f"unedited + margin cutoff {cut:.2f} (practice)": marg(B)}
    for f, R in rows.items():
        if f != "base-v12.json":
            arms[f"{f.removesuffix('-v12.json')} plain answer"] = said(R); scores[f"{f.removesuffix('-v12.json')} plain answer"] = marg(R)
    print(f"v1.2 held-out: {len(g)} pairs, {g.sum()} same")
    run(arms, g, scores)
    ref = arms[f"unedited + margin cutoff {cut:.2f} (practice)"]
    for k, a in arms.items():
        if "plain answer" in k and not k.startswith("unedited"):
            n01, n10, p = mcnemar(a, ref, g); print(f"{k} vs cutoff: {n01} vs {n10}, McNemar p={p:.3f}")
    for x, y in (("v7", "v5"), ("v7", "v6")):
        if f"{x} plain answer" in arms and f"{y} plain answer" in arms:
            n01, n10, p = mcnemar(arms[f"{x} plain answer"], arms[f"{y} plain answer"], g)
            print(f"{x} vs {y}: {n01} vs {n10}, McNemar p={p:.3f}")
