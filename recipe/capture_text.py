"""Capture mlp23 down_proj inputs on ordinary text (every token), to keep the probe silent there.

usage: python capture_text.py OUT_NPZ TEXT_FILE...
"""
import sys
import numpy as np
import torch
from capture import load

tok, model = load()
lin = model.model.language_model.layers[23].mlp.down_proj
grab = []
h = lin.register_forward_pre_hook(lambda m, a: grab.append(a[0][0].float().numpy()))
for f in sys.argv[2:]:
    ids = tok(open(f, encoding="utf-8").read(), return_tensors="pt").input_ids[:, :2048]
    with torch.no_grad():
        model(input_ids=ids)
    print(f, ids.shape[1], flush=True)
h.remove()
a = np.concatenate(grab)
np.savez_compressed(sys.argv[1], act=a.astype(np.float16))
print("saved", a.shape)
