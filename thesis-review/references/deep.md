# Deep review

One reviewer completes two passes. Keep the primary review intact. Use the same draft, profile, context, PDF and optional settings throughout. From the project root run the following commands in sequence, pausing for the two review steps.

```sh
P=python3
T=thesis-review/scripts/thesis.py
"$P" "$T" inspect draft.docx -o private.json
"$P" "$T" check draft.docx --mode deep -o scan
# Read the manuscript and write primary.json following logic.md.
"$P" "$T" check draft.docx --mode deep --review primary.json -o first
# Read first/deep-index.md. Complete a copy of first/deep-review.json as second.json.
"$P" "$T" check draft.docx --mode deep --review primary.json --supplement second.json -o merged
```

1. Read [first-pass requirements](logic.md), [review scope](modes.md) and [evidence](evidence.md). Examine logic, methods, writing, supervision and defense. List every objective and claim with its evidence, assumptions and limits. Preserve the order of primary items.
2. Use first/deep-index.md and the bound first/deep-review.json. The initial scan lacks primary claim bindings. Search the full manuscript for contrary evidence, including captions, footnotes, appendices and formulas. Check sections with no keyword hits. Inspect missing and changed studies.
3. Complete second.json and merge. Read deep.md for all underlying findings, checks and open tasks. Revisit P0 and uncertain items. Never count cues as findings or unresolved checks as passed.

## Across disciplines

Select checks according to the work. For primary sources check editions, attribution and quotation context. For theory test assumptions and counterexamples. For qualitative work examine selection and alternative readings. For reviews check search and screening. For design work compare objectives and evaluation. For quantitative work inspect selection, units and uncertainty. Separate simulations from observations.

Follow each claim back to the reported result, method and question. Test universal statements against exceptions. Verify ranks, thresholds, multiplicity, adjustment, figure legends and analysis populations. Read both sides of analysis-N tasks, including unassigned study 0. Check introduction, methods, results, discussion, contribution, synthesis and voice even when section names differ.

## Completing the supplement

Preserve schema, sha256, primary, binding and every answers key. Regenerate after input changes. Add only new items. A task may be open, uncertain with a note, na with a reason where applicable, or checked with a note and source refs. Writing tasks require action. A registered claim cannot be skipped.

For checked claim-N provide verdict (supported, partial or conflict), counter, frame and distinct claim and evidence refs. Anchor the claim to the primary conclusion and include primary evidence when available. Specify p and an exact quote. Add one-based r and c for a table cell and page when available. Unreadable figures require visual verification. Use the five-field general frame or the full quantitative frame. See [worked records](deep.zh-CN.md) for additional localized examples.

## Reproducible checks

Each check requires a kind, a scope and operands tied to one-based refs. Copy values and names verbatim. Compare only after verifying units, direction and eligibility. Review the result before drawing conclusions.

| Kind | Inputs |
|---|---|
| rank | metric, unit, direction, values with unique names. Preserve ties. |
| overlap | excluded and used name arrays. Check reinstatements. |
| flow | initial, excluded array and final. Subtract mutually exclusive groups only. |
| schedule | every, epochs and batches. Check the update interval. |
| range | unit, min, max, observed_min and observed_max. |
| attribution | claimed and reported frames with refs. Inspect synonyms. |
| adjustment | family, criterion, nominal and adjusted arrays for one testing family. |

## Revision and scope

With --previous old/report.json, review changed evidence, reopened tasks and writing.revision first. Recheck summaries and appendices. Reuse only records with matching signatures. Use --accept decisions.json only for explicit author decisions. D IDs refer to grouped findings. Only eligible F IDs support copy repairs.

The optional --discipline label filters sample statistics. Add literal search terms through --deep-config and [custom checks](../assets/deep-example.json). Keys must start with a lowercase ASCII letter, then use lowercase letters, digits or underscores, up to 41 characters total. Supply terms, zh and en. Check the source, date and comparable scope of every external example.

Compare the title, objectives and overall conclusion with each individual study. Test whether a proposed application was actually evaluated. Identify the boundaries of each abstract and match aims by meaning across languages.

For multipart abstracts, check both boundaries before assessing omissions. Map each objective by meaning across languages, trace it to evidence, and check whether the overall conclusion exceeds the scope of any individual result.

## English Word manuscripts

Compare numbered and unnumbered summary headings with the actual language of the text. Keep English and translated conclusions paired by objective. Check whether reference manager styles continue beyond the bibliography. For repeated figure IDs distinguish narrative references from captions. Inspect numbering fields and style transitions before calling an appendix hierarchy broken. For mixed findings in one sentence, bind each estimate, negation, comparator and p-value to the corresponding outcome. Review coordinated clauses and implied contrasts manually. Do not equate loss of significance with a difference in effects.

For a claim that a risk score reduced readmissions, check whether the study measured readmissions after implementation. Discrimination alone cannot establish clinical impact.

## Reverse evidence pass

Freeze the first review before searching again. Work from each conclusion, table, display or central passage back to its source. For each applicable check record the anchor, contrary evidence, scope, and checked or open status. Explain inapplicable checks. A keyword match only routes attention. Search beyond matched paragraphs. Preserve separate defects even if they share an anchor.

1. Reconstruct selection, exclusions, dates and changing analysis populations separately by group.
2. Identify the actor, outcome and comparator in every inference. Test whether a within-group comparison is being used to claim a difference across groups.
3. Reconcile counts and totals by period, denominator and unit. Allow rounding, missingness and weighted estimates.
4. Trace each output to its method, assumptions, order of transformations, repeated selection and plausible confounding.
5. Check every display against stated groups, units, levels of repetition and the precise comparison supported.
6. Compare definitions and recording practices across sources. Separate proxies from observations, decisions from outcomes and generalizations from the evidence boundary.

For interpretive work trace quotations to editions and speaker, test alternative readings and note selection limits. Use only relevant checks. Report unknowns separately. If the extraction omits a display, leave it open.
