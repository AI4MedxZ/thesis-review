# Academic scope

Use the same catalog and context for lint, inspect and check. A legacy standalone version 1 profile still works without context. A catalog has a profiles array. Each entry is a complete version 1 profile with applicability. Never mix sources, template observations or review notes across entries. Only use dated faculty guidance applicable to the selected degree and type. Recheck official sources at submission.

Example context for a fictional submission, saved outside the skill:

```json
{"school":"Example University","faculty":"Faculty of Health","degree":"PhD","type":"monograph","language":"en","submission_date":"2026-12-01"}
```

Use a user-supplied catalog. For an explicit simulation provide review_date (ISO YYYY-MM-DD) in addition to or instead of submission_date. Do not invent a submission day. Dates are inclusive. Zero or multiple matches stop selection. A context never changes a legacy profile. No school profile is bundled.

```bash
C="private-catalog.json"
"$P" "$T" lint "$C" --context context.json
"$P" "$T" inspect draft.pdf --profile "$C" --context context.json -o private.json
"$P" "$T" check draft.pdf --profile "$C" --context context.json --mode deep --lang en -o initial
"$P" "$T" check draft.pdf --profile "$C" --context context.json --mode deep --lang en --review review.json -o reviewed
```

- A page width/height pair with orientation set to either checks short and long edges respectively. A PDF has physical page numbers and point coordinates (bbox, top-left origin). PDF formatting properties that require Word are unknown. Scans, rotated text, columns, math, and inferred summaries require visual review. The pairing heuristic for unlabeled German and English prose requires two distinct headings. Do not claim a missing summary on extraction failure.
- Add policy.summaries by role (english, german, abstract). Each accepts source, max_pages and placement (front or end). Additional languages and declarations can be located with policy.sections entries containing name, prefixes and source. Inspect text and placement before deciding compliance. Document role german denotes German summary content. The role overrides in rules.md apply to all statistics.
- For cross-chapter audit, derive concepts and unit labels from the paper. Add quantities in context or the profile. Example: `[{"name":"cohort size","aliases":["participants","Teilnehmer"],"unit":"count","scopes":{"follow-up":["follow-up"],"baseline":["baseline"]}}]`. Count nouns follow numbers. For percentages use unit "%" and aliases after the percent sign. Scope markers must match exactly one group per block. Optional qualifiers map a separate group name to literal phrases immediately before a number, for separating subset counts within the same sentence. Inspect exceptions, subjects, group, period and unit before merging. Results are cues only. Check tables, other word orders and causal language in the host review. Use terms for known wording variants.
- Scoped reviews require the initial report's rules_digest and document.sha256. Include only known AI activity in optional review.ai_log, an array of objects with tool, version, purpose, sections and validation. When policy.ai defines source, markers, used and unused, check writes ai-use-draft.md. Verify use and non-use with the author. Never sign, infer non-use or convert an experimental audit into a claim about how the original work was prepared.

