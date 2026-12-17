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
