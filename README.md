# magistrate

magistrate is a small local model that judges whether two memory claims say the same thing.
Wazoo uses it to decide which memories to merge.

It is Qwen3.5-0.8B plus a LoRA adapter (about 5M trained weights, 20 MB), shipped as a patch on the pinned base.
Versions up to v0.8.0 were hand-fit rank-1 weight edits (weight-space programming); that approach plateaued,
so v0.9.0 switched to a LoRA fine-tune. The probe-edit recipe stays in `recipe/` for reference.

## Status

Private pilot. Not released. v0.9.0 is the first version that clearly beats the unedited model.

- Current candidate: v0.9.0 (LoRA), trained on 5,116 openly licensed and owner-generated pairs; no FrontierMemory data.
- The rules for "same" are in `RUBRIC.md`: rewording and supersets are same;
  a wider scope, a different strength, a conflict, or extra details on both sides are different.

### Latest results (2026-12-17)

Held-out test: 367 claim pairs (128 same) from FrontierMemory v1.2 trajectories that are new since v1.1, labeled by
three blind panels (kept only where all three agreed). The test is evaluation-only; we publish scores, not data.

| Model | F1 [95% CI] | AUC |
|---|---|---|
| Cosine similarity alone | 0.58 | – |
| Unedited Qwen3.5-0.8B, practice-set cutoff | 0.59 [0.50–0.66] | 0.823 |
| v0.6.0 | 0.49 [0.40–0.58] | 0.835 |
| v0.7.0 (probe edit) | 0.62 [0.55–0.69] | 0.832 |
| v0.8.0 (probe edit, more data) | 0.66 [0.58–0.72] | 0.833 |
| **v0.9.0 (LoRA)** | **0.79 [0.73–0.84]** | **0.913** |

v0.9.0 beats the unedited cutoff and v0.8.0 (McNemar p < 0.001 for both); v0.7.0 and v0.8.0 do not beat the cutoff
(p = 0.49 and 0.27). This test set has now been looked at twice. Most of its same pairs are user preferences
(115 of 128), so environment-fact and task-rule scores are too thin to trust. Cost: perplexity on the wazoobench README
rises from 35.25 to 36.56 (+3.7%).

### Next

- Decide whether a hedged fact ("may be stale") and a plain fact ("is stale") are the same claim.
- Build a fresh held-out set with more environment-fact and task-rule pairs before more tuning.
- Hugging Face and Ollama packaging.

## Layout

| Path | Contents |
|---|---|
| `RUBRIC.md` | The rules for same vs different |
| `edits/` | Each version's edit (probe vector or LoRA adapter), with a manifest of hashes and the base revision |
| `recipe/` | Probe-edit and LoRA recipes, scoring, perplexity check |
| `data/` | Our synthetic claims and briefs, and a per-source license list |
| `labeling/` | The blind-labeling protocol and batch scripts |
| `eval/` | Held-out scoring (the data stays outside this repo) |
| `export/` | Ollama Modelfile and Hugging Face upload (planned) |

## What this repo must never contain

- Text from the FrontierMemory corpus (letta-ai/frontier-memory-corpus), or pairs built from it.
  Its license allows evaluation only and forbids republishing. Report scores, not data.
- API keys, tokens, or `.env` files.

## Before making this public

- Confirm the Qwen3.5-0.8B license and any naming terms for derivatives.
- Keep BEAM-derived data (CC BY-SA 4.0) in a separately licensed folder, or ship only its converter.

## Versions

Versions use `0.MINOR.PATCH` until the first release we stand behind. Earlier experiment numbers map like this:
experiment v8 is v0.8.0, v7 is v0.7.0 and v6 is v0.6.0. Experiment v5 has no release number: it was fit on
evaluation-only data
and stays internal.

## Distribution plan

Open weights, run locally: a Hugging Face model repo (safetensors and a model card), a GGUF build for Ollama, and the
edit alone as a patch on the pinned Qwen3.5-0.8B. A hosted endpoint may come later.
