"""Apply readout-projection edits to Qwen3.5-0.8B and measure the judge plus side effects.

usage: python edit.py PAIRS_JSON OUT_JSON COMPONENTS [--alpha A] [--split practice|held-out|all] [--ppl TEXT_FILE]
COMPONENTS: comma list like mlp23,attn11 ("none" for the unedited model).
Edit: W_out <- (I - alpha v v^T / |v|^2) W_out (alpha 1 removes the write along v; above 1 reverses part of it) for each component, where v = (1 + g) * (E[SAME] - E[DIFF]) is
the direction the final norm and tied unembedding read the SAME-vs-DIFFERENT logit gap from. Each
edited block keeps everything it writes except its component along v.
"""
import json
import sys
import time

import torch

from capture import answer_ids, encode, load


def out_proj(layer, kind):
    if kind == "mlp":
        return layer.mlp.down_proj
    att = layer.self_attn if hasattr(layer, "self_attn") else layer.linear_attn
    return att.o_proj if hasattr(att, "o_proj") else att.out_proj


def apply(model, tok, comps: list[str], alpha: float = 1.0) -> int:
    lm = model.model.language_model
    s_id, d_id = answer_ids(tok)
    e = lm.embed_tokens.weight.float()
    v = (1 + lm.norm.weight.float()) * (e[s_id] - e[d_id])
    v = v / v.norm()
    changed = 0
    with torch.no_grad():
        for c in comps:
            kind, l = ("mlp", int(c[3:])) if c.startswith("mlp") else ("attn", int(c[4:]))
            lin = out_proj(lm.layers[l], kind)
            w = lin.weight.float()
            w2 = w - alpha * torch.outer(v, v @ w)
            changed += int((w2.to(lin.weight.dtype) != lin.weight).sum())
            lin.weight.copy_(w2.to(lin.weight.dtype))
    return changed


def install_probe(model, tok, q_path: str, parts_npz: str) -> None:
    """v4: W_down23 += (rms / |v|) * v_hat q^T, so layer 23 adds q . act23 to the SAME-minus-DIFFERENT margin.

    rms is the median pre-norm RMS of the final residual on the captured pairs, turning a residual write
    along v_hat into margin units (margin = (final / rms) . v).
    """
    import numpy as np
    lm = model.model.language_model
    s_id, d_id = answer_ids(tok)
    e = lm.embed_tokens.weight.float()
    v = (1 + lm.norm.weight.float()) * (e[s_id] - e[d_id])
    if "--rms" in sys.argv:
        rms = float(sys.argv[sys.argv.index("--rms") + 1])
    else:
        final = np.load(parts_npz)["final"].astype(np.float32)
        rms = float(np.median(np.sqrt((final ** 2).mean(-1))))
    q = torch.from_numpy(np.load(q_path)).float()
    lin = lm.layers[23].mlp.down_proj
    d = v / v.norm()
    if "--whiten" in sys.argv:
        # Least-collateral direction: d ~ Sigma^-1 v, Sigma = sum over all tokens of their readout vectors' outer products.
        # It moves the SAME-DIFFERENT gap while moving every other token's logit as little as possible.
        with torch.no_grad():
            r = (1 + lm.norm.weight.float()) * e
            sigma = r.T @ r / r.shape[0]
            ridge = float(sys.argv[sys.argv.index("--whiten") + 1]) * sigma.diagonal().mean()
            d = torch.linalg.solve(sigma + ridge * torch.eye(sigma.shape[0]), v)
            d = d / d.norm()
    with torch.no_grad():
        w = lin.weight.float() + (rms / float(d @ v)) * torch.outer(d, q)
        lin.weight.copy_(w.to(lin.weight.dtype))
    print(f"probe installed: rms {rms:.3f} |v| {float(v.norm()):.2f} |q| {float(q.norm()):.2f} d.v_hat {float(d @ v / v.norm()):.3f}", flush=True)


def perplexity(model, tok, path: str) -> float:
    ids = tok(open(path, encoding="utf-8").read(), return_tensors="pt").input_ids[:, :2048]
    with torch.no_grad():
        return float(torch.exp(model(input_ids=ids, labels=ids).loss))


def main() -> None:
    pairs_path, out_path, comps = sys.argv[1], sys.argv[2], sys.argv[3]
    split = sys.argv[sys.argv.index("--split") + 1] if "--split" in sys.argv else "practice"
    pairs = [p for p in json.load(open(pairs_path, encoding="utf-8"))["pairs"] if split == "all" or p["split"] == split]
    tok, model = load()
    if "--lora" in sys.argv:
        from peft import PeftModel
        model = PeftModel.from_pretrained(model, sys.argv[sys.argv.index("--lora") + 1]).merge_and_unload()
        model.eval()
    comps = [] if comps == "none" else comps.split(",")
    alpha = float(sys.argv[sys.argv.index("--alpha") + 1]) if "--alpha" in sys.argv else 1.0
    changed = apply(model, tok, comps, alpha)
    if "--probe" in sys.argv:
        install_probe(model, tok, sys.argv[sys.argv.index("--probe") + 1], sys.argv[sys.argv.index("--parts") + 1] if "--parts" in sys.argv else None)
    n_params = sum(p.numel() for p in model.model.language_model.parameters())
    print(f"edited {comps}: {changed} weights changed ({100 * changed / n_params:.3f}% of language model)", flush=True)
    res = {"components": comps, "alpha": alpha, "changed": changed, "split": split,
           "probe": sys.argv[sys.argv.index("--probe") + 1] if "--probe" in sys.argv else None,
           "lora": sys.argv[sys.argv.index("--lora") + 1] if "--lora" in sys.argv else None}
    if "--ppl" in sys.argv:
        res["ppl"] = perplexity(model, tok, sys.argv[sys.argv.index("--ppl") + 1])
        print("perplexity", round(res["ppl"], 3), flush=True)
    s_id, d_id = answer_ids(tok)
    rows, t0 = [], time.perf_counter()
    with torch.no_grad():
        for k, p in enumerate(pairs):
            logits = model(input_ids=encode(tok, p["a"], p["b"])).logits[0, -1].float()
            top = int(logits.argmax())
            rows.append({"id": p["id"], "margin": float(logits[s_id] - logits[d_id]), "top": top,
                         "top_text": tok.decode([top])})
            if k % 50 == 0:
                print(k, round(time.perf_counter() - t0, 1), "s", flush=True)
    res["rows"] = rows
    json.dump(res, open(out_path, "w", encoding="utf-8"), indent=1)
    print("saved", out_path)


if __name__ == "__main__":
    main()
