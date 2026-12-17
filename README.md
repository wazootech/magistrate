# magistrate

magistrate is a small local model that judges whether two memory claims say the same thing.
Wazoo uses it to decide which memories to merge.

It is Qwen3.5-0.8B plus a small weight edit (weight-space programming), not a fine-tune.
The edit is a few vectors applied on top of the base model.

## Status

Private pilot. Not released, and not yet better than the unedited model.

- Current candidate: v0.7.0, fit only on openly licensed data plus our own synthetic coding-agent pairs.
- The rules for "same" are in `RUBRIC.md` (to be added): rewording and supersets are same;
  a wider scope, a different strength, a conflict, or extra details on both sides are different.

### Latest results (2026-12-16)

Held-out test: 367 claim pairs (128 same) from FrontierMemory v1.2 trajectories that are new since v1.1, labeled by
three blind panels (kept only where all three agreed). The test is evaluation-only; we publish scores, not data.

| Model | F1 [95% CI] | AUC |
|---|---|---|
| Cosine similarity alone | 0.58 | – |
| Unedited Qwen3.5-0.8B, practice-set cutoff | 0.59 [0.50–0.66] | 0.823 |
| v0.6.0 | 0.49 [0.40–0.58] | 0.835 |
| **v0.7.0** | 0.62 [0.55–0.69] | 0.832 |

v0.7.0 is not significantly better than the unedited cutoff (McNemar p = 0.49). It is weakest on user-preference
and environment-fact pairs; its synthetic training pairs are mostly coding-agent task rules.

### Next

v0.8.0: add synthetic user-preference and environment-fact pairs, check with leave-one-generator-out cross-validation,
then score once on the v1.2 test.

## Planned layout

| Path | Contents |
|---|---|
| `src/magistrate/` | `judge(a, b)`, the prompt template, and code that applies the edit to the base model |
| `edits/` | Each edit's vectors, with a manifest of hashes and the pinned base-model revision |
| `recipe/` | Capture activations, fit the probe, install the edit, check perplexity |
| `data/` | Converters for open sources, our synthetic pairs, and a per-source license list |
| `labeling/` | The blind-labeling protocol |
| `eval/` | Evaluation scripts and the ledger of every held-out look |
| `export/` | Ollama Modelfile and Hugging Face upload |

## What this repo must never contain

- Text from the FrontierMemory corpus (letta-ai/frontier-memory-corpus), or pairs built from it.
  Its license allows evaluation only and forbids republishing. Report scores, not data.
- API keys, tokens, or `.env` files.

## Before making this public

- Confirm the Qwen3.5-0.8B license and any naming terms for derivatives.
- Keep BEAM-derived data (CC BY-SA 4.0) in a separately licensed folder, or ship only its converter.

## Versions

Versions use `0.MINOR.PATCH` until the first release we stand behind. Earlier experiment numbers map like this:
experiment v7 is v0.7.0 and v6 is v0.6.0. Experiment v5 has no release number: it was fit on evaluation-only data
and stays internal.

## Distribution plan

Open weights, run locally: a Hugging Face model repo (safetensors and a model card), a GGUF build for Ollama, and the
edit alone as a patch on the pinned Qwen3.5-0.8B. A hosted endpoint may come later.
