# Institutional profiles

Keep a separate JSON profile per school, degree, faculty and effective period. No default institution is supplied. Run learn to collect source names, fingerprints, candidate clauses and sample statistics. Confirm scope and review the full source including exceptions, tables and unreadable pages. Preserve unresolved clauses in pending.

```json
{"version":1,"rules":[{"role":"body","key":"size","value":12,"status":"required","source":"Example guideline section 3"}],"pending":[]}
```

Each rule records its role, key, value, status and source. Mark required only after verification. Candidate indicates an unverified clause. Template indicates an observation supported by at least 75% of comparable paragraphs or sections. Off disables a rule. Conflicting verified values suspend comparison of that property. Preserve conflicts and explanations.

- Page properties use millimeters for top, bottom, left, right, width, height, header and footer.
- Document checks include toc, abstract, english, german, keywords and ref. Check abstract_min and abstract_max as non-whitespace character counts including punctuation. English word limits use english_min and english_max.
- Paragraph roles include body, h1 to h3, abstract, english, keywords, figure, table and ref. Check cn, latin and digits separately. Size and paragraph spacing use points. Bold uses a boolean. Align accepts left, center, right, both and distribute. Preserve canonical indent and line values as returned by learn. See the [localized rule formats](rules.zh-CN.md) for exact tokens.
- Verify paragraph roles using inspect. Bind any overrides to the draft sha256 and map paragraph IDs to corrected roles. Recheck after changes. Never hide a finding by excluding a paragraph.

DOCX checks cover the main document and cannot verify pagination, font substitution, numbering indentation, text boxes, footnotes or formula layout. A table of contents field does not prove pagination is current. Confirm pages visually. See [scope](scope.md) and [evidence](evidence.md).
