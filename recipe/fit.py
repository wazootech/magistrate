"""v7 probe: v6 objective on open + synthetic pairs.

usage: python probe_fit_v7.py TRAIN_JSON PREFIX1,PREFIX2 LAM BETA [OUT_NPY]
Folds group variants of one base claim. Reports grouped 5-fold CV, leave-one-source-out, and leave-one-generator-out
on synthetic pairs, then fits on everything usable.
"""
import glob, json, sys
import numpy as np
import torch

tr = {p["id"]: p for p in json.load(open(sys.argv[1], encoding="utf-8"))["pairs"]}
parts = [np.load(f) for pre in sys.argv[2].split(",")
         for f in sorted(glob.glob(f"{pre}-*.npz"), key=lambda f: int(f.rsplit("-", 1)[1][:-4]))]
ids = np.concatenate([z["ids"] for z in parts]).astype(str)
use = np.array([i in tr and "exclude" not in tr[i] for i in ids])
ids = ids[use]; act = np.concatenate([z["act23"] for z in parts]).astype(np.float64)[use]
m = np.concatenate([z["margin"] for z in parts])[use]
g = np.array([tr[i]["merge"] for i in ids]); src = np.array([tr[i]["source_set"] for i in ids])
text = np.load("text-act.npz")["act"].astype(np.float64)
lam, beta = float(sys.argv[3]), float(sys.argv[4])


def auc(s, y):
    pos, neg = s[y], s[~y]
    return (pos[:, None] > neg[None, :]).mean() + 0.5 * (pos[:, None] == neg[None, :]).mean()


def f1(pr, y):
    tp = (pr & y).sum(); fp = (pr & ~y).sum(); fn = (~pr & y).sum(); return 2 * tp / (2 * tp + fp + fn) if tp else 0.0


def fit(A, y, mm):
    sd = torch.tensor(A.std(0) + 1e-6); A = torch.tensor(A); y = torch.tensor(y, dtype=torch.float64)
    mm = torch.tensor(mm); T = torch.tensor(text)
    cw = torch.where(y > 0, 0.5 / y.mean(), 0.5 / (1 - y.mean())) / len(y)
    q = torch.zeros(A.shape[1], dtype=torch.float64, requires_grad=True)
    opt = torch.optim.LBFGS([q], max_iter=500, line_search_fn="strong_wolfe")

    def closure():
        opt.zero_grad(); s = mm + A @ q
        loss = (cw * torch.nn.functional.binary_cross_entropy_with_logits(s, y, reduction="none")).sum()
        loss = loss + lam * ((q * sd) ** 2).sum() + beta * ((T @ q) ** 2).mean(); loss.backward(); return loss
    opt.step(closure); return q.detach().numpy()


print(f"n={len(g)} same={g.sum()} by source {dict(zip(*np.unique(src, return_counts=True)))}; margin alone AUC {auc(m, g):.3f} F1@0 {f1(m > 0, g):.3f}")
grp = np.array([tr[i].get("group", i) for i in ids]); ug = np.unique(grp)
folds = (np.random.default_rng(0).permutation(len(ug)) % 5)[np.searchsorted(ug, grp)]; oof = np.zeros(len(g))
for f in range(5):
    t = folds != f; oof[~t] = m[~t] + act[~t] @ fit(act[t], g[t], m[t])
print(f"lam {lam} beta {beta}: 5-fold CV AUC {auc(oof, g):.3f} F1@0 {f1(oof > 0, g):.3f}")
for s in np.unique(src):
    t = src != s
    if g[~t].all() or not g[~t].any(): print(f"  leave-out {s}: one class only, F1 n/a"); continue
    o = m[~t] + act[~t] @ fit(act[t], g[t], m[t]); print(f"  leave-out {s}: AUC {auc(o, g[~t]):.3f} F1@0 {f1(o > 0, g[~t]):.3f}")
gen = np.array([g_.split("-")[0] if s_ == "synth" else "" for g_, s_ in zip(grp, src)])
for k in sorted(set(gen) - {""}):
    t = gen != k; o = m[~t] + act[~t] @ fit(act[t], g[t], m[t])
    print(f"  leave-out synth {k}: n {(~t).sum()} AUC {auc(o, g[~t]):.3f} F1@0 {f1(o > 0, g[~t]):.3f} (unedited AUC {auc(m[~t], g[~t]):.3f})")
q = fit(act, g, m); tq = text @ q
print(f"  text push rms {np.sqrt((tq ** 2).mean()):.2f}")
if len(sys.argv) > 5: np.save(sys.argv[5], q.astype(np.float32))
