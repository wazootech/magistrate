# magistrate

magistrate is a small local model that judges whether two memory claims say the same thing.
Wazoo uses it to decide which memories to merge.

It is Qwen3.5-0.8B plus a small weight edit (weight-space programming), not a fine-tune.
The edit is a few vectors applied on top of the base model.

## Status

Private pilot. Not released.

- Current candidate: v7, fit only on openly licensed data plus our own synthetic coding-agent pairs.
- The rules for "same" are in `RUBRIC.md` (to be added): rewording and supersets are same;
  a wider scope, a different strength, a conflict, or extra details on both sides are different.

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
