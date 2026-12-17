"""Blind label batches for the v1.2 held-out candidates, with opaque ids and mixed DIFF controls.

usage: python build_lab_v12.py LOCAL_DIR
The key lives in v12/lab-key.json, outside the labelers' directory.
"""
import json, random, secrets, sys

d = sys.argv[1]
cand = json.load(open(f"{d}/merge-pairs/candidates-v12.json", encoding="utf-8"))["pairs"]
v3 = [p for p in json.load(open(f"{d}/open-pairs/train-open-v3.json", encoding="utf-8"))["pairs"] if "exclude" not in p]
diff = [p for p in v3 if not p["merge"] and p["source_set"] == "synth"]
ctrl = random.Random(1217).sample(diff, 120)
t = lambda x: x["text"] if isinstance(x, dict) else x
key, items = {}, []
for role, ps in (("v12", cand), ("ctrl", ctrl)):
    for p in ps:
        tok = "p" + secrets.token_hex(5); key[tok] = {"id": p["id"], "role": role}
        items.append({"id": tok, "kind": "memory-claim", "a": t(p["a"]), "b": t(p["b"])})
json.dump(key, open(f"{d}/v12/lab-key.json", "w"), indent=0)
for name, seed, swap in [("u1", 31, False), ("u2", 32, True), ("uf", 33, False)]:
    its = items[:]; random.Random(seed).shuffle(its)
    if swap: its = [{**i, "a": i["b"], "b": i["a"]} for i in its]
    n = (len(its) + 1) // 2
    for k in range(2):
        json.dump(its[k * n:(k + 1) * n], open(f"{d}/v12/lab/{name}-c{k}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(cand), "v12,", len(ctrl), "ctrl; batch", n)
