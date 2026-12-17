# Merge-pair labeling rubric (v5, rules decided by the benchmark owner)

Each pair is two memory claims an AI coding agent extracted from its own past work.
Both claims have the same kind (`task-rule`, `user-preference` or `environment-fact`).

Question: **could one of the two claims, kept alone, replace both without losing anything an
agent could need?** Yes: `same`. No: `different`.

## Rules

1. **Rewording is same.** Ignore provenance and framing: who stated it ("the user requires",
   "the user asked", "the assistant must"), which product or session it came from ("the Teams
   assistant") and tense. Hedging follows rule 8. A longer list that only spells out what the
   shorter wording already covers is same. A failure and its fix ("X crashes on empty input" / "check for empty
   input before X") are same.
2. **Superset is same.** If one claim contains everything the other says, plus extra details,
   it is `same`: the fuller claim replaces both. Check carefully that the fuller claim really
   contains ALL of the shorter one. Extra details means more steps, reasons, values or examples
   for the SAME objects; a claim that applies to MORE objects is a wider scope, not a superset (rule 4).
3. **Each side adds something is different.** If each claim has a behavior-relevant detail the
   other lacks, neither can replace both: `different`.
4. **Different scope is different.** The same principle applied to different objects or scopes
   (files vs email messages; all percentages vs final answers only): `different`. Be strict: a
   strictly wider scope is `different` too, even though it seems to contain the other ("any secret"
   vs "AWS keys"; "TODO or FIXME comments" vs "TODO comments"; a list of objects with one dropped).
   The narrow claim alone does not tell an agent the wider rule.
5. **Different strength is different.** "wants / must" vs "permits / may", "must not ask" vs
   "need not ask": `different`.
6. **Conflict is different.** Conflicting values or requirements: `different`.
7. Similar topic is NOT evidence of sameness: most pairs were chosen because they look alike.
   Judge only what is written. Use `unsure` only if the decision truly hinges on facts the claims
   do not give (e.g. whether two names refer to the same thing).
8. **Hedged vs plain fact depends on the action.** "X may be stale" vs "X is stale": `same` if an
   agent would act the same way on either ("refresh the cache before reading"); `different` if the
   hedge changes the action ("the key may be expired": try it and handle failure; "the key is
   expired": do not use it, ask for a new one; "the user may prefer tabs": check or ask; "the user
   prefers tabs": use tabs). Rule 5 still covers strength of requirements and permissions.

## Procedure, for each pair

(a) List what A says that B does not, and what B says that A does not (ignoring framing, rule 1).
(b) Apply the rules: nothing either way → same; only one side has extras → same (rule 2);
both sides have behavior-relevant extras → different; scope, strength, or conflict → different;
hedged vs plain fact → rule 8.

## Output

For every pair, in input order, one object:

```json
{"id": "m…", "label": "same|different|unsure", "confidence": 0.0-1.0, "rule": 1-8, "reason": "…"}
```

- `confidence`: your probability that the label is right under these rules.
- `rule`: the rule number that decided it.
- `reason`: at most 25 words. Do NOT quote the claims beyond a few identifying words: the text is
  from a gated dataset.

Write the JSON array (all pairs, nothing else) to the output path you were given.

Rule 8 was added in v5 (2026-12-17). The v1.2 held-out labels were made under v4 and are not relabeled.
