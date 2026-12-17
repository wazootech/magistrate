# Brief: more legitimately SAME variants

You get existing synthetic coding-agent memory claims (gen-*.json, written by us; safe to read).
Read only the generator files you are assigned and this brief.

For EVERY base claim (the top-level "text", not its variants), write 3 NEW variants that an agent
could keep instead of the base without losing anything behavior-relevant. Use 3 different edits:
- `reword`: heavy rewording, different sentence structure and vocabulary (at least one of the 3 per base
  should share few words with the base).
- `reframe`: change only who said it, framing, tense or hedging ("The user asked that..." / "Always..." /
  "Past sessions established...").
- `compress`: shorter, nothing behavior-relevant dropped.
- `failure-fix`: state the failure the rule prevents instead of the rule (or the reverse), same scope.
- `superset`: ALL of the base plus an extra detail about the SAME objects (an extra step, reason,
  example or value). Never widen the scope: applying to more files/commands/objects is NOT a superset.
- `split-merge`: same content but one long sentence becomes two, or a list becomes prose.

Strict rules (owner-decided): any change of scope (wider or narrower), strength (must/may), value,
or dropped detail makes it DIFFERENT, so avoid all of these. Avoid near-copies: every variant must
differ from the base and from the existing variants in wording.

## Output
One JSON array to your output path (UTF-8):
[{"base_id": "...", "variants": [{"edit": "...", "text": "...", "why": "<=20 words: why nothing is lost"}]}]
Validate it parses and has 3 variants for every base. Reply with only counts and any problems.
