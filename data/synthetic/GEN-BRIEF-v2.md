# Brief: write synthetic user-preference and environment-fact memory claims

An AI coding agent keeps a memory of claims it learned while working with one user. This set covers two kinds:
- `user-preference`: what the user likes or wants ("Priya prefers short PR descriptions with no headings.")
- `environment-fact`: a fact about the machine, project or services ("The API runs on port 8081 in dev;
  8080 is taken by the user's proxy.")
Claims are one or two sentences, 6-60 words (median ~18). Framings vary: "The user prefers...", "<Name> wants...",
"<Name> said...", "In this repo...", "The dev box has...", "X fails because Y". Give the user a first name in about
half the claims (invent a different name per cluster).

Invent everything yourself. Do NOT open any file except this brief and your output path: some data nearby is
license-restricted and must not influence this set. Use made-up project, service, path and host names freely, mixed
with real common tools (git, Node, Python, Docker, Postgres, VS Code...). No real secrets, emails or people.

## What to write
10 topic clusters inside your assigned area. Per cluster, 3 base claims on the same narrow topic that say genuinely
different things (they will also be paired with each other as hard negatives). Use the kinds your area names.
Per base claim, 6 variants:
- 3 SAME variants, each a different edit from: `reword` (heavy: different structure and vocabulary), `reframe`
  (change only who said it, framing, tense or hedging), `compress`, `superset` (ALL of the base plus a real extra
  detail about the SAME objects), `failure-fix` (state the problem instead of the preference/fact, or the reverse),
  `split-merge`.
- 3 DIFFERENT variants, each a different edit from: `scope` (same preference/fact for different objects; a strictly
  WIDER scope also counts), `strength` (prefers vs requires, usually vs always, is vs might be), `each-adds` (drop
  one behavior-relevant detail AND add another), `conflict` (contradicting value), `value-change` (one number, name,
  path, port, version or flag changed).
DIFFERENT variants must look as similar as possible to the base: one small, real change. SAME variants must lose
nothing behavior-relevant and must not widen or narrow the scope. Make at least one SAME variant per base share few
words with the base, so surface similarity does not give the answer.

Merge rules the labels follow: rewording/framing -> same; superset (same objects) -> same; each side adds a
behavior-relevant detail -> different; different or wider scope -> different; different strength -> different;
conflict or changed value -> different.

## Output
Write one JSON array to your output path (UTF-8), nothing else:
[{"base_id": "h<N>-c<cluster>-b<k>", "cluster": "short topic", "kind": "user-preference|environment-fact",
  "text": "...", "variants": [{"edit": "...", "intended": "same|different", "text": "...",
  "why": "<=20 words: what changed"}]}]
30 base claims, 180 variants. Validate it parses with those counts. Reply with only the counts and any problems.
