# Thesis Review 1.0.0 · Review modes

Use the host assistant for a complete Deep review. For an excerpt-only adapter panel, start with a reviewed report containing distinct study IDs, claims, quotations and evidence. A raw scan is insufficient.

| Mode | First pass | Next step |
|---|---|---|
| deep | Five perspectives in sequence | Recheck claims against evidence |
| parallel | Five isolated first reviews | Keep disagreements for review |
| committee | Five isolated first reviews | Challenge the next reviewer, then send all evidence and opinions to a chair |

From the installed skill directory, choose one command. Replace the adapter path and report path. Supply the trusted adapter as the last option. Do not send unpublished material without permission.

```sh
python3 scripts/panel.py reviewed/report.json --mode deep -o deep.json --adapter python3 my_adapter.py
python3 scripts/panel.py reviewed/report.json --mode parallel -o parallel.json --adapter python3 my_adapter.py
python3 scripts/panel.py reviewed/report.json --mode committee -o committee.json --adapter python3 my_adapter.py
```

Each adapter invocation reads a JSON request from stdin and returns a JSON array on stdout. Follow the request schema. Include one verdict per study, cite evidence keys, and give a rationale for chair decisions. Isolation depends on the adapter. Use --include-deep-evidence before --adapter only to include additional checked excerpts. Use --replay instead of an adapter for inspecting saved records only. Never count replay as an independent assessment.

## Full manuscript review and finding ledger

Use isolated host sessions with identical sources, scope and the [reverse checks](deep.md). Keep prior reports hidden. Collect five UTF-8 TSV files, one per role in order (logic, evidence, writing, supervisor, examiner). Each line contains a source anchor, one specific finding with evidence, and a minimal revision. Use tabs, no header or embedded newlines. Freeze file order. An empty file means a reviewer explicitly returned zero findings. Keep a separate coverage note.

For Committee, reviewer 1 challenges 2 and so on, with 5 challenging 1. Each challenge line gives the target's one-based row, keep/uncertain/drop, and reason. A separate chair verifies all rows, then writes target ID (e.g. K2:4), keep/uncertain/drop and a reason citing the original passage for every dispute or override. An empty rulings file accepts all unopposed items. Drop only on affirmative counterevidence. Retain uncertainty separately.

```sh
python3 scripts/consensus.py r1 r2 r3 r4 r5 -o parallel
python3 scripts/consensus.py r1 r2 r3 r4 r5 --challenges x1 x2 x3 x4 x5 --rulings decisions.tsv -o committee
```

Use ledger.json as the authority for status. findings.tsv preserves all non-dropped rows including uncertain items for independent verification. Only identical lines collapse. In a reader summary group by the same object, defect and correction, citing every contributing ID. Separate disputes and list every excluded ID with its reason. Check that the summary and exclusions together account for every source ID. Never rely on a study-level verdict to remove individual findings. Keep all review files private.

For adapter Deep the same solo role receives first and reverse requests sequentially. The reverse request includes the first assessment. This checks only supplied excerpts. Use the host workflow for a full manuscript. Replay displays recorded perspectives without running a new pass.
