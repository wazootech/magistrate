"""Capture mlp23's down_proj input and the SAME-minus-DIFFERENT margin at the answer position, resumably.

usage: python capture_light.py PAIRS_JSON OUT_PREFIX [--chunk 400]
Pairs may hold plain strings or provenance dicts ({"text": ...}) in a/b. Writes OUT_PREFIX-<k>.npz per chunk
and skips chunks already on disk, so a killed run resumes where it stopped.
"""
import json, os, sys, time
import numpy as np
import torch
from capture import answer_ids, encode, load

txt = lambda s: s["text"] if isinstance(s, dict) else s  # noqa: E731


def main() -> None:
    pairs = json.load(open(sys.argv[1], encoding="utf-8"))["pairs"]; out = sys.argv[2]
    n = int(sys.argv[sys.argv.index("--chunk") + 1]) if "--chunk" in sys.argv else 400
    todo = [k for k in range(0, len(pairs), n) if not os.path.exists(f"{out}-{k // n}.npz")]
    if not todo: print("all chunks done"); return
    tok, model = load(); s_id, d_id = answer_ids(tok); cur = {}
    model.model.language_model.layers[23].mlp.down_proj.register_forward_pre_hook(
        lambda m, a: cur.__setitem__("act", a[0][0, -1].float().numpy()))
    for k in todo:
        acts, margins, t0 = [], [], time.perf_counter()
        with torch.no_grad():
            for p in pairs[k:k + n]:
                lg = model(input_ids=encode(tok, txt(p["a"]), txt(p["b"]))).logits[0, -1].float()
                margins.append(float(lg[s_id] - lg[d_id])); acts.append(cur["act"].astype(np.float16))
        np.savez_compressed(f"{out}-{k // n}.npz", act23=np.stack(acts), margin=np.array(margins),
                            ids=np.array([p["id"] for p in pairs[k:k + n]]))
        print(f"chunk {k // n} saved, {len(acts)} pairs, {time.perf_counter() - t0:.0f}s", flush=True)


main()
