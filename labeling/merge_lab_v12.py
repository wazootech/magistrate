"""Merge the three blind panels into the labeled v1.2 held-out set (unanimous only), and check controls.

usage: python merge_lab_v12.py LOCAL_DIR
"""
import json, sys, collections

d = sys.argv[1]
key = json.load(open(f"{d}/v12/lab-key.json"))
lab = collections.defaultdict(dict)
for panel in ("u1", "u2", "uf"):
    for k in (0, 1):
        for r in json.load(open(f"{d}/v12/lab/out-{panel}-c{k}.json", encoding="utf-8")):
            lab[r["id"]][panel] = r["label"]
assert set(lab) == set(key), (len(lab), len(key))
ctrl = collections.Counter(); keep = {}; split = 0
for tok, ls in lab.items():
    vals = set(ls.values())
    if key[tok]["role"] == "ctrl":
        ctrl["ok" if vals == {"different"} else "bad"] += 1; continue
    if len(ls) == 3 and len(vals) == 1 and vals <= {"same", "different"}:
        keep[key[tok]["id"]] = vals.pop() == "same"
    else:
        split += 1
cand = json.load(open(f"{d}/merge-pairs/candidates-v12.json", encoding="utf-8"))
pairs = [{**p, "merge": keep[p["id"]]} for p in cand["pairs"] if p["id"] in keep]
about = "v1.2 held-out: frontier-memory-corpus v1.2 trajectories new since v1.1; Opus extraction; 3-panel unanimous labels."
json.dump({"about": about, "pairs": pairs}, open(f"{d}/merge-pairs/pairs-v12.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("controls", dict(ctrl), "| kept", len(pairs), "SAME", sum(p["merge"] for p in pairs), "| split", split)
by = collections.Counter((p["band"], p["merge"]) for p in pairs); print(dict(by))
