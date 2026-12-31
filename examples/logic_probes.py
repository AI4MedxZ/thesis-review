"""Small adversarial writing examples. Inspect observations, not a quality score."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile

from docx import Document

SCRIPT = Path(__file__).resolve().parents[1] / "thesis-review" / "scripts" / "thesis.py"

# Each case records what an editor should investigate, not an assertion about this version.
CASES = {
    "swapped_labels": (
        "Check that the percentages are associated with the same groups.",
        [
            ("摘要", "内部验证准确率为82%，外部验证准确率为71%。"),
            (
                "Abstract",
                "Accuracy was 71% in internal validation and 82% in external validation.",
            ),
            (
                "Results",
                "Accuracy was 82% in internal validation and 71% in external validation.",
            ),
        ],
    ),
    "causal_jump": (
        "Check whether the design can support the causal conclusion.",
        [
            (
                "Methods",
                "We used a cross-sectional observational survey with no intervention.",
            ),
            ("Results", "Sleep duration was associated with lower fatigue scores."),
            ("Conclusion", "This proves that longer sleep causes lower fatigue scores."),
        ],
    ),
    "forecast_scope": (
        "Check if the abstract preserves the simulation assumption and null result.",
        [
            ("Abstract", "The new design improved both parameters."),
            ("Methods", "We simulated the design assuming constant noise."),
            (
                "Results",
                "Under constant noise, precision improved for A but remained unchanged for B.",
            ),
        ],
    ),
    "negation": (
        "The author explicitly rejects broad generalization. Avoid a warning for overreach.",
        [("Discussion", "These observations are not universally applicable.")],
    ),
    "missing_evidence": (
        "An empty evidence chain should remain pending.",
        [
            ("Introduction", "We asked whether recurrence differed by stage."),
            ("Results", "The comparison is incomplete."),
        ],
    ),
    "value_change": (
        "Positive control. Check a single percentage changed between languages.",
        [
            ("摘要", "分类准确率为82%。"),
            ("Abstract", "Classification accuracy was 71%."),
            ("Results", "Classification accuracy was 82%."),
        ],
    ),
}


def probe(work, name, question, sections):
    paper = Document()
    for title, text in sections:
        paper.add_heading(title, 1)
        paper.add_paragraph(text)
    path = work / (name + ".docx")
    paper.save(path)
    command = [sys.executable, "-S", str(SCRIPT), "check", str(path), "--mode", "full"]
    out = work / name
    subprocess.run(command + ["-o", str(out)], check=True, capture_output=True)
    data = json.loads((out / "report.json").read_text(encoding="utf-8"))
    if name == "missing_evidence":
        record = {
            "scope": "Partial review",
            "sha256": data["document"]["sha256"],
            "items": [],
            "arguments": [
                {
                    "question": [],
                    "method": [],
                    "evidence": [],
                    "conclusion": [],
                    "note": "Unverified.",
                }
            ],
        }
        review = work / "review.json"
        review.write_text(json.dumps(record), encoding="utf-8")
        out = work / "reviewed"
        result = subprocess.run(
            command + ["--review", str(review), "-o", str(out)], capture_output=True
        )
        if result.returncode:
            return dict(
                case=name,
                check=question,
                rejected=True,
                diagnostic=result.stderr.decode()[-180:],
            )
        data = json.loads((out / "report.json").read_text(encoding="utf-8"))
    return dict(
        case=name,
        check=question,
        findings=[x["issue"] for x in data["findings"]],
        missing_languages=[
            x["missing"]
            for x in data["analysis"]["quantitative"]["links"]
            if x["missing"]
        ],
        argument_map_pending="argument_map" in data["pending_checks"],
    )


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as work:
        for name, (question, sections) in CASES.items():
            print(
                json.dumps(
                    probe(Path(work), name, question, sections), ensure_ascii=False
                )
            )
