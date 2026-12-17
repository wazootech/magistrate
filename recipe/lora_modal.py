"""magistrate LoRA baseline on Modal: grouped 3-fold CV (whole synthetic generators held out), then a fit on everything.

usage: modal run lora_modal.py --data train-v4.json [--epochs 1] [--r 8] [--lr 2e-4] [--final-only]
The loss is a two-way cross-entropy on the SAME vs DIFFERENT answer logits at the answer position, with the judge
prompt from recipe/capture.py. The final adapter is saved to the Modal volume "magistrate" as lora-<tag>.
"""
import json
import zlib

import modal

MODEL = "Qwen/Qwen3.5-0.8B"
REVISION = "2fc06364715b967f1860aea9cf38778875588b17"
PROMPT = """Two memory claims were extracted from agent trajectories.
Decide whether they state the SAME rule or fact, so that one memory line could replace both
without losing information. Claims about the same library or topic that state DIFFERENT
requirements are NOT the same. Two claims describing one contract from opposite sides
(the failure and its fix) ARE the same.

Claim A: {a}
Claim B: {b}

Answer with exactly one word: SAME or DIFFERENT."""

app = modal.App("magistrate-lora")
image = (modal.Image.debian_slim(python_version="3.12")
         .pip_install("torch", "transformers==5.27.1", "peft", "accelerate", "numpy")
         .env({"HF_HUB_DISABLE_PROGRESS_BARS": "1"}))
vol = modal.Volume.from_name("magistrate", create_if_missing=True)
cache = modal.Volume.from_name("hf-cache", create_if_missing=True)


def fold_of(p: dict) -> int:
    """Synthetic pairs fold by generator (g1..g6, h1..h6), so a whole generator is always held out; others by group."""
    if p["source"] == "synth":
        gen = p["group"].split("-")[0]
        return (int(gen[1:]) - 1) % 3
    return zlib.crc32(str(p["group"]).encode()) % 3


@app.function(image=image, gpu="L4", timeout=4 * 3600, volumes={"/vol": vol, "/root/.cache/huggingface": cache})
def run(pairs: list, hold: int, epochs: int, r: int, lr: float, tag: str) -> dict:
    import random

    import numpy as np
    import torch
    from peft import LoraConfig, get_peft_model
    from transformers import AutoModelForImageTextToText, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(MODEL, revision=REVISION)
    model = AutoModelForImageTextToText.from_pretrained(MODEL, revision=REVISION, dtype=torch.bfloat16).cuda()
    s_id = tok("SAME", add_special_tokens=False).input_ids[0]
    d_id = tok("DIFFERENT", add_special_tokens=False).input_ids[0]

    def enc(p):
        text = tok.apply_chat_template([{"role": "user", "content": PROMPT.format(a=p["a"], b=p["b"])}],
                                       tokenize=False, add_generation_prompt=True, enable_thinking=False)
        return tok(text, add_special_tokens=False, return_tensors="pt").input_ids.cuda()

    def margins(m, ps):
        m.eval(); out = []
        with torch.no_grad():
            for p in ps:
                lg = m(input_ids=enc(p)).logits[0, -1].float()
                out.append(float(lg[s_id] - lg[d_id]))
        return np.array(out)

    def metrics(s, g):
        pos, neg = s[g], s[~g]
        auc = float((pos[:, None] > neg[None, :]).mean() + 0.5 * (pos[:, None] == neg[None, :]).mean())
        pr = s > 0; tp = int((pr & g).sum()); fp = int((pr & ~g).sum()); fn = int((~pr & g).sum())
        return {"auc": round(auc, 4), "f1_at_0": round(2 * tp / max(1, 2 * tp + fp + fn), 4), "tp_fp_fn": [tp, fp, fn]}

    train = [p for p in pairs if fold_of(p) != hold]
    test = [p for p in pairs if fold_of(p) == hold] if hold >= 0 else []
    res = {"hold": hold, "n_train": len(train), "n_test": len(test)}
    if test:
        g = np.array([p["merge"] for p in test])
        res["unedited"] = metrics(margins(model, test), g)

    lm = model.model.language_model
    lm.gradient_checkpointing_enable() if hasattr(lm, "gradient_checkpointing_enable") else None
    cfg = LoraConfig(r=r, lora_alpha=2 * r, lora_dropout=0.05, bias="none",
                     target_modules=r"model\.language_model\.layers\.\d+\.(mlp\.\w+_proj|self_attn\.\w_proj|linear_attn\.(out_proj|in_proj_qkv|in_proj_z))")
    model = get_peft_model(model, cfg)
    res["trainable"] = sum(p.numel() for p in model.parameters() if p.requires_grad)
    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=lr, weight_decay=0.0)
    accum, steps = 16, epochs * len(train) // 16
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda k: min(1.0, (k + 1) / 20) * max(0.0, 1 - k / max(1, steps)))
    rng = random.Random(0); losses = []
    model.train()
    for ep in range(epochs):
        order = train[:]; rng.shuffle(order)
        for i, p in enumerate(order):
            if rng.random() < 0.5:
                p = {**p, "a": p["b"], "b": p["a"]}
            lg = model(input_ids=enc(p)).logits[0, -1].float()
            two = torch.stack([lg[s_id], lg[d_id]])[None]
            loss = torch.nn.functional.cross_entropy(two, torch.tensor([0 if p["merge"] else 1], device=two.device))
            (loss / accum).backward(); losses.append(float(loss))
            if (i + 1) % accum == 0:
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0); opt.step(); sched.step(); opt.zero_grad()
            if (i + 1) % 500 == 0:
                print(f"hold {hold} ep {ep} step {i + 1} loss {np.mean(losses[-500:]):.4f}", flush=True)
    res["final_train_loss"] = round(float(np.mean(losses[-500:])), 4)
    if test:
        res["lora"] = metrics(margins(model, test), g)
        by = {}
        for src in sorted({p["source"] for p in test}):
            ix = np.array([p["source"] == src for p in test])
            if g[ix].any() and (~g[ix]).any():
                by[src] = metrics(margins(model, [p for p, k in zip(test, ix) if k]), g[ix])
        res["lora_by_source"] = by
    else:
        model.save_pretrained(f"/vol/lora-{tag}"); vol.commit(); res["saved"] = f"lora-{tag}"
    print(json.dumps(res), flush=True)
    return res


@app.local_entrypoint()
def main(data: str, epochs: int = 1, r: int = 8, lr: float = 2e-4, tag: str = "v4", final_only: bool = False):
    pairs = json.load(open(data, encoding="utf-8"))
    holds = [-1] if final_only else [0, 1, 2, -1]
    results = list(run.starmap([(pairs, h, epochs, r, lr, tag) for h in holds]))
    json.dump(results, open(f"lora-{tag}-results.json", "w"), indent=1)
    for x in results:
        print(json.dumps({k: x[k] for k in x if k != "lora_by_source"}))
