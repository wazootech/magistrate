# Brief: write synthetic coding-agent memory claims

An AI coding agent keeps a memory of claims it learned while working with a user. Two kinds:
- `task-rule`: how work must be done ("Before pushing, run the formatter and the full test suite.")
- `user-preference`: what the user likes ("The user prefers short PR descriptions with no headings.")
Claims are one or two sentences, 6-60 words (median ~18). Framings vary: "The user requires...",
"The assistant must...", "Always...", "When X, do Y", "X fails when Y; check Z first".

Invent everything yourself. Do NOT open any file outside your output path: some data nearby is
license-restricted and must not influence this set. Use made-up project, tool and file names
freely, mixed with real common tools (git, npm, pytest, Docker...).

## What to write
10 topic clusters inside your assigned area. Per cluster, 3 base claims that are on the same
narrow topic but say genuinely different things (they will also be paired with each other as
hard negatives). Mix both kinds. Per base claim, 5 variants:
- 2 SAME variants, each a different edit from: `reword`, `reframe` (change who said it / framing /
  tense / hedging only), `compress`, `superset` (variant contains ALL of the base plus a real extra
  detail), `failure-fix` (state the failure instead of the fix, or vice versa).
- 3 DIFFERENT variants, each a different edit from: `scope` (same rule, different objects/scope),
  `strength` (must vs may, never vs need not), `each-adds` (drop one behavior-relevant detail AND
  add another), `conflict` (contradicting value or requirement), `value-change` (one number, name,
  path, flag or version changed).
DIFFERENT variants must look as similar as possible to the base: one small, real change. SAME
variants must lose nothing behavior-relevant. Make about a third of the SAME variants look
superficially quite different (heavy rewording), so surface similarity does not give the answer.

Merge rules the labels follow: rewording/framing -> same; superset -> same; each side adds a
behavior-relevant detail -> different; different scope -> different; different strength ->
different; conflict -> different.

## Output
Write one JSON array to your output path (UTF-8), nothing else:
[{"base_id": "g<N>-c<cluster>-b<k>", "cluster": "short topic", "kind": "task-rule|user-preference",
  "text": "...", "variants": [{"edit": "...", "intended": "same|different", "text": "...",
  "why": "<=20 words: what changed"}]}]
30 base claims, 150 variants. Reply with only: the count written and any problems.
