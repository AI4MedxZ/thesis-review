# Evidence and review protocol

Use UTF-8. Work with the author's discipline. Prefer narrow, actionable issues over generic advice. Avoid inferring significance from percentage changes, citing nonexistent studies or copying sample sentences. Include page and clause references only when verified.

## Learn once

Check the raw guideline against the ledger in draft-rules.json. Extract each requirement separately, preserve its clause id, assign a new unique rule id for splits. Keep every partially decoded line open until checked. For non-measurable requirements add a review verdict in clause_review. Never count source lines as individual enforceable rules. Reuse an approved profile only when year, degree, college, source hashes and scope match.

On the first read of each sample use inspect and the sample fingerprint. In the project library sample-styles create a separate <sha256>-style.md for each file. Include language, discipline, research design, abstract moves, how gaps are established, method justification, handling of figures, discussion of uncertainty, limits and paragraph transitions. Record a paragraph locator for each observation. Reuse unchanged notes. Count supporting papers as well as chapters. Distinguish one author's preferences from recurring practices. Compare like genres and languages. Never enforce a style feature as a school rule.

## Write the review

Read full passages from inspect. In English check articles, agreement, tense, hedging, antecedents, acronym definitions and consistent US/UK usage. In Chinese check subject clarity, terminology, parallel lists, punctuation and the claims behind abstract wording. Compare methods, sample sizes, numbers, units, certainty and findings across both abstracts, results and conclusion. Read tables and equations directly where required. The crosscheck index only suggests where to look.

For claim coverage, combine the [full argument example](logic.md) with the fields below. The short record below is incomplete and keeps argument_map pending. Use the initial report.json for document.sha256 and rules_digest. The schema below illustrates fields. Replace all example values with evidence. Omit unused optional fields. items must be present. Write advice in the requested language with replacement prose in the source language. Use addresses only for an exact same-paragraph issue covered by a better review. Use empty arrays for missing evidence rather than inventing paragraph numbers.

```json
{
 "sha256":"copy from the actual document",
 "scope":"Abstract and Chapters 1–3, including Table 2",
 "items":[{"paragraph":7,"quote":"all populations","issue":"The sample is narrower than the claim.","advice":"Limit the finding to the sampled population.","source":"P6 and Table 2"}],
 "arguments":[{"question":[2],"method":[4],"evidence":[6],"conclusion":[7],"note":"External validity needs qualification."}],
 "rules_digest":"copy from the initial report when reviewing clauses",
 "clause_review":{"C0001":{"status":"reviewed","evidence":"P2 and P3 address the required abstract elements."}},
 "blind":"Only for simulated peer review. Include evidence and priorities.",
 "visual_review":{"sha256":"PDF hash from visual.sha256","pages":[1,2],"notes":"List checked pages and specific observations."}
}
```

For each clause use reviewed, open or not_applicable with evidence. Flag substantive violations as items with manuscript quotes. Confirm that coverage.md accounts for all requirements, including those from tables. For writing mode focus on the requested text. In full and final modes attach the argument map. Recheck every cross-chapter claim after changes.

## Blind review and submission

For blind mode separate the anonymous critique from identity warnings. Examine motivation, originality relative to cited work, methodological fit, data quality, alternative explanations, reproducibility, boundaries, ethics where applicable and presentation. Give specific strengths, major issues, minor issues and 3–5 oral defense questions grounded in the paper. Do not guess identity, provide an official decision or predict acceptance. Verify cover, acknowledgments, funding, headers, comments, properties and self-identifying text separately. Metadata flags alone do not ensure anonymity.

For final mode review each pending check, disagreements between sources, figures, tables, symbols, bibliography, missing fields, previous unresolved concerns, annotations, anonymity when required and the institution's submission checklist. Do not count unreviewed sources as passed.

## Visual and version checks

With the original PDF paper or matching Word PDF, open the PNGs in pages/ at readable zoom. Look for actual orphan headings, caption separation, blank space, repeated table headers, broken formulas, out-of-bounds text and page number/TOC mismatches. Verify section transitions against adjacent pages. The script marks only candidates. Page identity is heuristic, confirm the export matches this draft. Record the exact pages inspected in visual_review.pages. Use physical PDF pages, distinguishing printed numbers. Without image access or a matching PDF, state what remains unverified.

Use --previous old/report.json, optionally --accept decisions.json with a user-confirmed mapping such as {"F0004":"Intentional wording approved by author"}. Current and previous IDs are local to each report. Accepted items remain visible. Review changed and removed sections, locations that no longer match, and affected abstract, method, results and conclusions. Never assume that rewriting or removing a paragraph resolves an objection.
