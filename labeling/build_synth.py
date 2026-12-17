"""Build synthetic coding-agent pairs from generator files and blind label batches.

usage: python build_synth.py SYNTH_DIR [BATCH]
Writes SYNTH_DIR/pairs.json (with provenance and intended label) and SYNTH_DIR/lab/{s1,s2,sf}-c<k>.json.
"""
import glob, hashlib, itertools, json, random, sys

d = sys.argv[1]
batch = int(sys.argv[2]) if len(sys.argv) > 2 else 150


def side(text, gen, locator, transform=None, why=None):
    return {"text": text, "corpus": "synthetic", "version": f"opus-generator-{gen}@2026-12-15",
            "license": "owner-generated", "locator": locator, "fidelity": "synthetic",
            "transform": transform, "why": why or "invented coding-agent claim; closes the open-data domain gap"}


pairs = []
for f in sorted(glob.glob(f"{d}/gen-*.json")):
    gen = f.rsplit("gen-", 1)[1].split(".")[0]
    bases = json.load(open(f, encoding="utf-8"))
    for b in bases:
        a = side(b["text"], gen, f"gen-{gen}.json#{b['base_id']}")
        for j, v in enumerate(b["variants"]):
            pairs.append({"base": b["base_id"], "kind": b["kind"], "edit": v["edit"],
                          "intended": v["intended"], "a": a,
                          "b": side(v["text"], gen, f"gen-{gen}.json#{b['base_id']}/v{j}", v["edit"], v["why"])})
    clusters = {}
    for b in bases:
        clusters.setdefault(b["base_id"].rsplit("-b", 1)[0], []).append(b)
    for cl, bs in clusters.items():
        for x, y in itertools.combinations(bs, 2):
            pairs.append({"base": x["base_id"], "kind": x["kind"], "edit": "sibling", "intended": "different",
                          "a": side(x["text"], gen, f"gen-{gen}.json#{x['base_id']}"),
                          "b": side(y["text"], gen, f"gen-{gen}.json#{y['base_id']}", "sibling",
                                    "different base claim in the same topic cluster")})
for p in pairs:
    p["id"] = "s" + hashlib.sha1((p["a"]["text"] + "|" + p["b"]["text"]).encode()).hexdigest()[:10]
json.dump({"about": "Synthetic coding-agent merge pairs written by Opus generators from GEN-BRIEF.md; "
           "no corpus text seen. intended = generator's label; final label needs 3-way unanimous blind labels.",
           "pairs": pairs}, open(f"{d}/pairs.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

for name, seed, swap in [("s1", 1, False), ("s2", 2, True), ("sf", 3, False)]:
    rng = random.Random(seed)
    items = [{"id": p["id"], "kind": p["kind"],
              "a": (p["b"] if swap else p["a"])["text"], "b": (p["a"] if swap else p["b"])["text"]} for p in pairs]
    rng.shuffle(items)
    for k in range(0, len(items), batch):
        json.dump(items[k:k + batch], open(f"{d}/lab/{name}-c{k // batch}.json", "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
print(len(pairs), "pairs;", (len(pairs) + batch - 1) // batch, "batches per panel")
