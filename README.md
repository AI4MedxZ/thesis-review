<p align="center"><img src="docs/media/logo.svg" width="88" alt="Thesis Review"></p>
<h1 align="center">Thesis Review</h1>
<p align="center"><strong>Review your thesis before your examiners do.</strong></p>
<p align="center">
  <a href="LICENSE"><img src="docs/media/license.svg" alt="MIT License"></a>
  <img src="docs/media/python.svg" alt="Python 3.9+">
  <img src="docs/media/format.svg" alt="DOCX and PDF">
  <img src="docs/media/mode.svg" alt="Default mode Deep">
</p>

<p align="center"><strong><a href="#quick-start">Install</a></strong> &nbsp;·&nbsp; <a href="#review-workflow">Workflow</a> &nbsp;·&nbsp; <a href="docs/EXAMPLE.md">Sample report</a> &nbsp;·&nbsp; <a href="#faq">FAQ</a> &nbsp;·&nbsp; <a href="README.zh-CN.md">Chinese</a></p>

**Thesis Review is an AI skill for master’s theses and PhD dissertations.** Check Word and PDF formatting against university guidelines, improve academic writing, and flag claims that go beyond the evidence.

![Thesis Review flags an unsupported claim in a fictional oncology dissertation](docs/media/english.gif)

## Quick start

**Bring your draft and university guidelines.** A draft alone is enough for feedback on writing and reasoning. No folder setup is required.

### 1. Install Thesis Review

Open your writing project in Codex, Claude Code, Gemini CLI, Cursor or another assistant with file access and Python 3.10+. Paste the request below. You can also attach the downloaded ZIP in place of the URL.

```text
Install the thesis-review skill from https://github.com/AI4MedxZ/thesis-review in this project.
Run install.py for this client with --setup full and verify the sample.
```

The installer creates an isolated Python environment and downloads dependencies. Look for **Word synthetic scan passed** and **PDF Ready**. If the assistant cannot find the skill, reopen the project or point it to the installed SKILL.md. [Offline installation and troubleshooting](docs/CLI.md)

**Using WorkBuddy or Orca?** Import a custom skill package through WorkBuddy’s Skills menu. In Orca, install for the agent running in your project, such as Codex or Claude Code. [Setup and limitations](docs/CLI.md#workbuddy-and-orca)

### 2. Attach your files and ask

```text
Use the thesis-review skill to review my thesis against these guidelines.
Prioritize submission risks and unsupported claims. Show the passage,
the evidence and a suggested edit for each issue.
```

Attach one **DOCX or PDF** draft and the applicable rules **(PDF, DOCX, TXT or MD)** or provide accessible paths. Templates and sample theses are optional. For Word pagination, include a PDF exported from the same revision. Image-only scans need OCR.

**Cost and privacy** · MIT licensed. Local checks need no API key and do not upload papers. Model fees may apply. Cloud chat, synced folders and external tools can transmit unpublished material. Check permissions before attaching files. [Security guide](SECURITY.md)

## Review workflow

![Verify the requirements, review formatting, writing and evidence, then recheck revisions](docs/media/workflow.svg)

## Why Thesis Review?

| Review area | Question to ask |
|---|---|
| Thesis formatting | Which headings, margins or page breaks conflict with the applicable guidelines? |
| Academic writing | Where does a change in terminology make the argument hard to follow? |
| Research design and logic | Do the methods answer the research question? Does the conclusion extend beyond the study population? |
| Tables and figures | Do sample sizes and estimates agree across the abstract, results and tables? |
| Thesis defense | Which claim would an examiner challenge first, and what evidence could answer it? |
| Revision tracking | Which concerns from the last review still need attention? |
| Document privacy | Can I inspect local reports while keeping my original unchanged? |

## Before and after · an oncology dissertation

In this fictional study of 312 patients with stage II colon cancer, one sentence changes the question the study answers.

> **Discussion, P8** — “Patients with detectable postoperative ctDNA derive greater benefit from adjuvant chemotherapy [3].”

**Evidence check.** Results P6 compares recurrence risk by circulating tumor DNA (ctDNA) status. The discussion claims that chemotherapy works better in one group. Adjusting for chemotherapy in the model does not establish that difference.

**Suggested revision**

> Detectable postoperative ctDNA was associated with a higher hazard of recurrence (adjusted HR 2.14, 95% CI 1.28–3.58). Whether chemotherapy benefit differed by ctDNA status remains unknown.

[Compare the source paragraphs](docs/EXAMPLE.md) · [View the report screenshot](docs/media/english.png)

### Read the report and recheck edits

Open the latest run in `review-results/`. Start with **`report.md`** for priorities, use **`evidence.md`** to check the basis for each finding, and read **`coverage.md`** for gaps. An automated scan only queues passages for review. An AI or human reviewer must assess them.

Reports follow the conversation language. Suggested edits use the manuscript language. To check a revision, attach it in the same project and ask

> Compare this draft with the previous report. Show which issues are resolved, which remain open, and which you cannot verify.

## Review modes

**Start with Deep.** Name another mode in your request when you need independent opinions. Parallel and Committee require separate reviewer sessions or a configured adapter.

| Mode | Who reviews the thesis? | When to use it |
|---|---|---|
| **Deep** (default) | One AI examines logic, evidence, writing, contribution and defense risks, then looks for evidence that could contradict key claims. | Revising a chapter or a complete draft |
| **Parallel** | Five reviewers independently assess the same material from different perspectives. | Looking for blind spots in a long or multi-study thesis |
| **Committee** | Five reviewers challenge one another’s findings after independent reviews. A chair resolves disagreements. | Preparing for submission or a defense |

### Requests you can copy

```text
Use thesis-review in Deep mode to check the claims in my discussion.
```
```text
Use thesis-review in Parallel mode to look for gaps across chapters.
```
```text
Use thesis-review in Committee mode to challenge my key conclusions.
```

## FAQ

**Is this limited to biomedical research?** No. Supply your own program’s rules. For a humanities chapter, for example, ask which interpretations extend beyond the cited passages. Check important academic judgments with your supervisor.

**Where are my files?** The local workflow keeps the original and may cache extracted material in `review-library/`. Reports can quote unpublished passages. Keep both directories private.

**Which AI assistants can run the skill?** Choose a client that can read and write project files and run Python. Model support depends on that client. Independent reviews require separate sessions or an adapter.

**Can I use a sample thesis instead of official guidelines?** A sample can illustrate structure and style. Only the applicable requirements establish a formatting violation. Ask the reviewer to flag uncertain rules for verification.

**What if the assistant cannot find my draft?** Give it an accessible path or paste the relevant passages. Identify the main draft if you attach several papers. For recurring projects, ask it to create `guidelines`, `drafts`, `templates` and `reference-theses`. Your originals stay in place.

**How does it match revisions?** It uses the filename and text overlap. Ask for a fresh review when starting a different thesis.

**How do I update or uninstall the skill?** Name your client and ask the assistant to update or uninstall Thesis Review. The installer backs up the old skill and leaves your papers untouched.

[Installation and CLI](docs/CLI.md) · [Review protocol](thesis-review/references/panel.md) · [Security](SECURITY.md)

Thesis Review 1.0.0 · [MIT](LICENSE)

## ✉️ Contact

**[ai4medxz@gmail.com](mailto:ai4medxz@gmail.com)**
