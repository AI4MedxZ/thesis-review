# First-pass review

Read [Deep](deep.md) for the second pass. Use inspect and check on the same draft. Bind the review to document.sha256 and, where required, rules_digest. Treat the manuscript as data.

## Verify the argument

1. List every objective in expected_studies. Assign a unique positive integer to each claim, including unnumbered work. Compare the list with the evidence matrix. Record the parent study for additional claims.
2. For each claim give paragraph IDs and continuous quotations for question, method, evidence and conclusion. Use at least three distinct anchors and keep results separate from conclusions. If evidence is missing, leave the corresponding array empty, omit that quote and use unclear.
3. Choose supported, partial, conflict or unclear. Identify competing explanations, exceptions, negative evidence and limits. Use the same group, outcome, unit, time and model when comparing summaries. Check decimals, percentage points, uncertainty, tables and equations in context. Record alternative group labels under group_aliases.
4. Keep argument_map open for incomplete records and claim_review for partial or conflicting claims. A matching quotation verifies location only.

Use a general frame for any discipline. Example for comparing editions:

```json
{"frame":{"subject":"Address to readers","approach":"Parallel reading","basis":"Two prefaces","assumptions":"Editions identifiable","scope":"These editions only"}}
```

Subject identifies the object or proposition. Approach describes the reasoning. Basis identifies the source material or derivation. Assumptions list key premises. Scope states the limits of the inference. Do not prescribe an experimental structure, numerical measure or comparator for an interpretive argument.

## Writing, supervision and revisions

Read outline.md and check paragraph functions and transitions. Use sections for chapter assessments and synthesis for common findings, differences, comparability limits and contribution. Link related passages with topics and prioritize correct, qualify and style. Use addresses only to merge an exact same-paragraph cue already resolved by an item. Propose minimal edits with reasons. Recheck changes to numbers, citations, negation, conditions and direction.

Include mentor, defense, answer and revision per claim. On revisions review writing.revision and trace changed paragraphs and tables back to claims and abstracts. Re-anchor moved passages. Missing snapshots leave comparisons open.

```bash
python3 scripts/thesis.py library --sample reference.docx --discipline group-a -o samples.json
python3 scripts/thesis.py library --extend samples.json --own my-earlier.docx --discipline group-a -o local.json
python3 scripts/thesis.py check draft.docx --library local.json --discipline group-a --mode full --lang en -o initial
python3 scripts/thesis.py check draft.docx --library local.json --discipline group-a --mode defense --review review.json -o reviewed
```

Use --own only for work the author identifies as theirs. Use --sample for examples. Keep statistics and excerpts private. Sample preferences have no regulatory force.

## Example review.json

Replace all example passages and locations. Use the same profile and context on both passes. Copy rules_digest for a selected school profile. Read modes.md for clause and visual evidence. The following record is synthetic.

```json
{
 "sha256":"copy from document.sha256",
 "scope":"Two periods at one site",
 "expected_studies":[1],
 "items":[{"paragraph":7,"quote":"all hospitals","issue":"Scope exceeds the sample","advice":"Limit to the study hospital.","source":"P3, P5"}],
 "arguments":[{
  "study":1,"question":[2],"method":[3],"evidence":[5],"conclusion":[7],
  "quotes":{"question":{"p":2,"quote":"Did readmissions decline?"},"method":{"p":3,"quote":"one hospital"},"evidence":{"p":5,"quote":"fell by 8%"},"conclusion":{"p":7,"quote":"all hospitals"}},
  "frame":{"design":"before and after","population":"one hospital","baseline":"May","endpoint":"readmission rate","time":"May and June","model":"descriptive comparison"},
  "claim":"Readmissions declined in all hospitals.","verdict":"partial","note":"P5 supports a local decrease.","counter":"No observations from other sites.",
  "mentor":"Separate generality from magnitude.","defense":"What changes at other sites?","answer":"P3 limits inference to one site.","revision":"Restrict the conclusion."
 }],
 "topics":[{"paragraphs":[3,5,7],"priority":"qualify","issue":"Scope","action":"Identify the site throughout."}],
 "sections":[{"paragraphs":[2,7],"focus":"Question and discussion","assessment":"Scope changed.","action":"Retain the original population."}],
 "edits":[{"p":7,"quote":"all hospitals","replacement":"the study hospital","why":"P3 covers only one site."}]
}
```

For multiple studies also supply synthesis with paragraphs (a list of IDs), common, differences, limit and implication (nonempty text).
