# Recipe

How to rebuild an edit. Scripts run from this folder with a Python env that has torch, transformers and numpy.
`capture.py` pins the base model and revision.

1. Capture layer-23 activations and the SAME-minus-DIFFERENT margin for each training pair (resumable chunks):
   `python capture_light.py TRAIN.json acts/train`
2. Capture activations on ordinary text, so the edit stays quiet outside the judge prompt:
   `python capture_text.py text-act.npz <a few plain docs>`
3. Fit the probe vector q (grouped 5-fold CV, leave-one-source-out and leave-one-generator-out are printed first):
   `python fit.py TRAIN.json acts/train 3 0.1 q.npy`
4. Apply the edit and score a pair set, or measure perplexity on a text file:
   `python apply.py PAIRS.json out.json none --probe q.npy --rms 0.4492 --split all [--ppl FILE]`

v0.7.0 used exactly these steps; its settings are in `edits/v0.7.0/manifest.json`.

## LoRA (v0.9.0 and later)

v0.9.0 is a LoRA fine-tune, not a probe edit. Training and scoring run on [Modal](https://modal.com)
because a 16 GB laptop runs out of memory.

1. Train with 3 grouped CV folds plus a final fit on all pairs; the adapter lands in the Modal volume `magistrate`:
   `modal run --detach lora_modal.py --data TRAIN.json --epochs 2 --tag v4`
   TRAIN.json holds `{id, a, b, merge, group, source}` records. Synthetic groups `gN`/`hN` fold by generator.
2. Download it: `modal volume get magistrate lora-v4 adapter/`
3. Score: `python apply.py PAIRS.json out.json none --lora adapter/lora-v4 --split all [--ppl FILE]`,
   or on Modal with `score_modal.py`, which runs `apply.py` on CPUs from a local `stage/` folder
   (`apply.py` as `edit.py`, `capture.py`, the adapter, `pairs.json`, `ppl.txt`).
   Pairs from evaluation-only corpora may be scored there but must not stay in a shared image or volume.
