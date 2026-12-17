"""Capture per-layer residuals at the answer position for every pair, plus the SAME-DIFFERENT logit margin.

usage: python capture.py PAIRS_JSON OUT_NPZ [--limit N]
Saves h[n, L+1, d] (float16, last position, embeddings + each layer), margin[n], ids.
The prompt is wazoobench's merge-judge prompt, chat template, thinking off.
"""
import json
import sys
import time

import numpy as np
import torch
from transformers import AutoModelForImageTextToText, AutoTokenizer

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


def load():
    tok = AutoTokenizer.from_pretrained(MODEL, revision=REVISION)
    model = AutoModelForImageTextToText.from_pretrained(MODEL, revision=REVISION, dtype=torch.bfloat16)
    model.eval()
    return tok, model


def encode(tok, a: str, b: str) -> torch.Tensor:
    text = tok.apply_chat_template([{"role": "user", "content": PROMPT.format(a=a, b=b)}], tokenize=False,
                                   add_generation_prompt=True, enable_thinking=False)
    return tok(text, add_special_tokens=False, return_tensors="pt").input_ids


def answer_ids(tok) -> tuple[int, int]:
    return tok("SAME", add_special_tokens=False).input_ids[0], tok("DIFFERENT", add_special_tokens=False).input_ids[0]


def main() -> None:
    pairs_path, out_path = sys.argv[1], sys.argv[2]
    limit = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
    pairs = json.load(open(pairs_path, encoding="utf-8"))["pairs"][:limit]
    tok, model = load()
    s_id, d_id = answer_ids(tok)
    print("answer tokens", s_id, repr(tok.decode([s_id])), d_id, repr(tok.decode([d_id])), flush=True)
    hs, margins, t0 = [], [], time.perf_counter()
    with torch.no_grad():
        for k, p in enumerate(pairs):
            out = model(input_ids=encode(tok, p["a"], p["b"]), output_hidden_states=True)
            hs.append(torch.stack([h[0, -1] for h in out.hidden_states]).float().numpy().astype(np.float16))
            logits = out.logits[0, -1].float()
            margins.append(float(logits[s_id] - logits[d_id]))
            if k % 25 == 0:
                print(k, round(time.perf_counter() - t0, 1), "s", flush=True)
    np.savez_compressed(out_path, h=np.stack(hs), margin=np.array(margins), ids=np.array([p["id"] for p in pairs]))
    print("saved", out_path, np.stack(hs).shape, round(time.perf_counter() - t0, 1), "s")


if __name__ == "__main__":
    main()
