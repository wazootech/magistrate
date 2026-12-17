"""Apply the rubric-v4 SAME recheck and build blind label batches for the extra SAME variants.

usage: python build_same2.py LOCAL_DIR
Writes synth/recheck/verdict.json, synth/same2-pairs.json, synth/lab2/{t1,t2,tf}-c<k>.json (new pairs + DIFF controls).
"""
import glob, hashlib, json, random, sys

d = sys.argv[1]
rc = f"{d}/synth/recheck"
ids = json.load(open(f"{rc}/ids.json"))
P = [{r["id"]: r["label"] for f in glob.glob(f"{rc}/out-{n}-c*.json") for r in json.load(open(f, encoding="utf-8"))}
     for n in ("r1", "rf")]
verdict = {i: ("same" if P[0][i] == P[1][i] == "same" else "different" if P[0][i] == P[1][i] else "drop")
           for i in ids["same"]}
json.dump(verdict, open(f"{rc}/verdict.json", "w"), indent=0)
bases = {b["base_id"]: (b, f.rsplit("gen-", 1)[1][:-5]) for f in glob.glob(f"{d}/synth/gen-*.json")
         for b in json.load(open(f, encoding="utf-8"))}
pairs = []
for f in sorted(glob.glob(f"{d}/synth/same2-*.json")):
    for e in json.load(open(f, encoding="utf-8")):
        b, gen = bases[e["base_id"]]
        for j, v in enumerate(e["variants"]):
            side = lambda t, loc, tr=None, why=None: {"text": t, "corpus": "synthetic",
                "version": f"opus-generator-{gen}@2026-12-15", "license": "owner-generated", "locator": loc,
                "fidelity": "synthetic", "transform": tr, "why": why or "invented coding-agent claim"}
            a = side(b["text"], f"gen-{gen}.json#{b['base_id']}")
            bb = side(v["text"], f"{f.rsplit('/', 1)[-1].rsplit(chr(92), 1)[-1]}#{b['base_id']}/v{j}", v["edit"],
                      "extra legit SAME variant (owner asked to balance strict scope rule): " + v["why"])
            pairs.append({"id": "t" + hashlib.sha1((a["text"] + "|" + bb["text"]).encode()).hexdigest()[:10],
                          "base": b["base_id"], "kind": b["kind"], "edit": v["edit"], "intended": "same", "a": a, "b": bb})
json.dump({"pairs": pairs}, open(f"{d}/synth/same2-pairs.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
old = [p for p in json.load(open(f"{d}/synth/pairs.json", encoding="utf-8"))["pairs"] if p["intended"] == "different"]
ctrl = random.Random(7).sample(old, len(pairs) // 3)
json.dump([p["id"] for p in ctrl], open(f"{d}/synth/lab2-ctrl.json", "w"))
items = [{"id": p["id"], "kind": p["kind"], "a": p["a"]["text"], "b": p["b"]["text"]} for p in pairs + ctrl]
import os; os.makedirs(f"{d}/synth/lab2", exist_ok=True)
for name, seed, swap in [("t1", 11, False), ("t2", 12, True), ("tf", 13, False)]:
    its = items[:]; random.Random(seed).shuffle(its)
    if swap: its = [{**i, "a": i["b"], "b": i["a"]} for i in its]
    n = (len(its) + 2) // 3
    for k in range(3):
        json.dump(its[k * n:(k + 1) * n], open(f"{d}/synth/lab2/{name}-c{k}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(pairs), "new pairs;", len(ctrl), "controls;", "batch", n, "; recheck", {v: list(verdict.values()).count(v) for v in set(verdict.values())})
