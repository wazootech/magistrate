# Labeling protocol

Every label follows `RUBRIC.md`. A pair is kept only when three blind panels agree: Opus, Opus with A and B swapped,
and Fable.

- Give pairs opaque random ids and one uniform `kind`. Earlier ids that hinted at the answer (`same-…`, `t…`/`s…`)
  let labelers guess, and those labels were thrown away.
- Mix in known-DIFFERENT controls (about a fifth of a batch). All three panels must mark them different.
- Keep the id key outside the folder the labelers read.

`build_lab_v12.py` and `merge_lab_v12.py` do this for the held-out test; `build_synth.py` and `build_same2.py` build
the synthetic training batches.
