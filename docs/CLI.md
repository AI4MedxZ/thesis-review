# Advanced usage

## First installation and recovery

Run from the extracted root. Replace codex with claude, cursor, gemini or portable and choose your project path.

```bash
python3 install.py codex --root ../workspace --setup full
```

- **Full** uses Python 3.10+ and installs runtime packages in the installed skill's own `.venv`. It validates a synthetic report in a temporary directory. Use the printed interpreter path for subsequent commands (`.venv/Scripts/python.exe` on Windows or `.venv/bin/python` elsewhere).
- **Basic** is the CLI default (`--setup basic`). **Offline** uses `--setup offline`. Both check the current interpreter without downloading anything. Python 3.9+ supports basic DOCX scans.
- If downloads fail, check venv, pip and network access. Install offline first, then use the same named host with `--action update --setup full`. Updating a full installation rebuilds its environment unless you explicitly select offline or basic.
- The installer preserves existing installations. A failed update attempts to restore the previous directory. Backups include the old environment and can be large. Restore to the original path before using it. Linked installs cannot use full setup.
- If host detection fails, open the installed SKILL.md manually. The smoke check verifies file processing without calling a model. Imported notes, a scan or a generated report alone do not establish that Deep reverse checks are complete.

## WorkBuddy and Orca

**WorkBuddy desktop** supports [custom skill imports](https://www.codebuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Skills-Market). Extract the release first. Package the contents of the inner `thesis-review/` directory in the format your client requests, keeping SKILL.md, scripts, references, assets and the remaining files together. Use Skills → Add skill → Upload skill. Keep papers out of the package and do not upload the entire source ZIP.

Ask the assistant to use a private Python 3.10+ environment in the authorized local workspace. Install the skill’s `requirements.txt`, then run `scripts/project.py --doctor` and `scripts/readiness.py` from the skill folder. Verify the synthetic scan and the dependencies you need before sharing papers. The full workflow requires permission to execute local scripts.

**Orca by Stably** can [run agents such as Codex and Claude Code](https://github.com/stablyai/orca). Open the agent in the same local worktree as your writing project and use the README installation request. For manual setup, use `install.py codex` or `install.py claude` with `--root` pointing to that worktree and `--setup full`. Check the installation path again if you switch worktrees.

These routes are based on vendor documentation. Neither client has been tested end to end with this release. There is no workbuddy or orca installer target. Independent reviews still require separate sessions.

## Start with attachments

Run from the extracted source root. Replace the example paths. Host hints are best effort. Prefer a named host when known. Ambiguous environments fall back to portable. The doctor lists missing optional components and installation commands. Use Python 3.10+ for the demo and tests. The last line is optional.

```bash
python3 install.py --root ../workspace
python3 thesis-review/scripts/project.py --doctor
python3 thesis-review/scripts/project.py --root ../workspace --estimate guidelines.pdf draft.docx
python3 thesis-review/scripts/project.py --root ../workspace --spec guidelines.pdf --paper draft.docx
python3 thesis-review/scripts/project.py --root ../workspace --init en
```

Remove --estimate for a scan. All projects write reports under review-results and cache source material under review-library. Direct inputs bypass folder discovery. Use repeated --spec or --sample, one --template and --pdf for a matching export. Use --lang zh for Chinese. A draft alone leaves compliance unverified.

Use `--init en` to create `guidelines`, `drafts`, `templates` and `reference-theses`. Place files directly inside these folders. The scanner skips subfolders. For Chinese folder names and legacy support, see the [Chinese guide](CLI.zh-CN.md).

Revision matching checks only the most recent report. The normalized names must agree and the text must change while retaining at least three long passages and 60% of each version’s distinct long passages. Use --fresh to skip matching or --previous for a known report.

The budget scales cached-inclusive pre-release per-mode averages linearly against roughly 37,000 text units. Count one unit per Han character and one per four other characters. Short documents, tool traffic and caching can shift actual usage substantially. This is a planning estimate only.

## Update or uninstall

Run one command from a fresh release. Replace portable with your installed host. Both actions move the prior installation to .thesisreview-backups inside the project. Update then copies the new version. Merge any customizations from the backup. A linked installation backs up the link only. Manuscripts and reports stay in place.

```bash
python3 install.py portable --root ../workspace --action update
python3 install.py portable --root ../workspace --action uninstall
```

## Start with a synthetic document

Use Python 3.10 or later in a virtual environment. From the extracted root, run these commands with an unused work directory.

```bash
python3 -m pip install -r tools/requirements-dev.txt
python3 examples/demo.py work/demo
python3 thesis-review/scripts/thesis.py check work/demo/draft.docx --profile work/demo/rules.json --review work/demo/review.json --mode deep -o work/review
python3 examples/preview.py work/review/report.json work/preview.html
```

Open work/preview.html locally. The synthetic stage II colon cancer example includes an authored comment on prognosis and treatment benefit in review.json alongside automatic formatting and citation checks. The review is intentionally incomplete. Read work/review/report.md for pending items. Omit --review to start a new scan. English is the default report language. Use --lang zh for Chinese or --lang auto to follow the manuscript.

## Install for your assistant

```bash
python3 install.py codex --root "/path/to/project"
```

Replace codex with claude, gemini or cursor, or list several hosts. The installer copies approved files and preserves existing installations. Keep tools/RELEASE.txt with the installer. If discovery fails, point the assistant at [SKILL.md](../thesis-review/SKILL.md). The basic DOCX check requires only the standard library. Install thesis-review/requirements.txt for PDF support and optional DOCX comments or repairs.

> Use thesis-review in single-reviewer Deep mode. Read my thesis, test each core claim against the evidence, and suggest minimal edits in the manuscript language. Keep uncertain findings separate. Preserve the original.

## Run the review

The check command handles full-text reading and formatting. For Parallel or Committee, complete the claim records first. Use independent reviewers in a capable host or explicitly supply your own trusted adapter. The panel receives selected evidence, not the entire document.

```bash
python3 thesis-review/scripts/thesis.py check draft.docx --mode deep -o initial
python3 thesis-review/scripts/panel.py --help
```

See the [three-mode instructions](../thesis-review/references/panel.md) for adapter examples and privacy constraints. A local replay uses previously recorded opinions.


- **Quick** checks formatting. Use it as a task shortcut.
- **Deep** uses one reviewer twice. First write primary.json following the [claim schema](../thesis-review/references/logic.md). Generate the bound worklist, complete a copy as second.json, then merge. Follow the [commands](../thesis-review/references/deep.md). A scan alone leaves review tasks open.
- **Recheck** compares revisions using --previous. Use --stage draft, blind, defense or archive to choose submission checks. Multi-reviewer panels are [optional](../thesis-review/references/panel.md).

Use a verified profile for your own program, degree and date. With no applicable profile, compliance stays unresolved. To check pagination of a DOCX, supply a PDF exported from the same revision. Review figure and table locations visually. Changes to originals are never required.

## Environment and recovery

Basic DOCX scans use Python 3.9+ and the standard library. Use Python 3.10+ for the full setup, demos and tests. Run `project.py --doctor` in the same interpreter used for review. It reports installed versions, missing packages, minimum-version mismatches and import failures. Optional features check their own dependencies. A file without extractable text needs OCR. Use an authorized readable copy for encrypted PDFs.

When automatic history matching fails, the project warns and continues without a comparison. Use `--fresh` to skip automatic lookup or `--previous path/to/report.json` to select a prior report. Explicit rechecks still require a usable prior report. Old report directories stay intact.

## Release maintenance

Set VERSION in `thesis-review/scripts/release_info.py`, then run `python3 tools/package_release.py --sync-version`. Check the changed labels, run `python3 -m unittest discover -s tests`, and build with `python3 tools/package_release.py`. The builder rejects inconsistent labels and existing archives. For compatibility, treat the invocation name, documented CLI arguments, report JSON fields and prior-report import as the public interface.
