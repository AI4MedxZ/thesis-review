"""Portable Thesis Review regressions. All examples are fictional."""

import json
from pathlib import Path
import tempfile
import unittest
import subprocess
import sys
from decimal import Decimal
from docx import Document

ROOT = Path(__file__).resolve().parents[1]
S = ROOT / "thesis-review" / "scripts"
sys.path.insert(0, str(S))
from discourse import risks, FRAME, FIELDS, verify_chains, library, revision, snapshots
from logic import detect, scope_key, thresholds_in, asserted
from style_library import extend
from word import load


def rows(*pairs):
    return [
        dict(id=i, role=r, text=t, chapter="Study") for i, (r, t) in enumerate(pairs, 1)
    ]


def codes(*pairs):
    return [x["code"] for x in detect(rows(*pairs), {}, lambda *args, **kwargs: None)]


class WritingTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def paper(self, name, text):
        path = self.root / (name + ".docx")
        doc = Document()
        for heading, content in zip(
            ("Introduction", "Methods", "Results", "Discussion"),
            (
                "We ask whether delays increased.",
                "We compared two periods.",
                text,
                "We cannot generalize beyond this site.",
            ),
        ):
            doc.add_heading(heading, 1)
            doc.add_paragraph(content)
        doc.save(path)
        return path

    def test_six_cli_cases(self):
        data = subprocess.check_output(
            [sys.executable, str(ROOT / "examples" / "logic_probes.py")], text=True
        )
        c = {r["case"]: r for r in map(json.loads, data.splitlines())}
        self.assertEqual(len(c["swapped_labels"]["findings"]), 2)
        self.assertIn("因果", c["causal_jump"]["findings"][0])
        self.assertIn("预测条件", c["forecast_scope"]["findings"][0])
        self.assertEqual(c["negation"]["findings"], [])
        self.assertTrue(c["missing_evidence"].get("argument_map_pending"))
        self.assertEqual(len(c["value_change"]["findings"]), 1)
        self.assertTrue(c["value_change"]["missing_languages"])

    def test_anchors_and_scope(self):
        data = rows(*[("body", x) for x in FIELDS])
        a = {k: [i] for i, k in enumerate(FIELDS, 1)}
        a.update(
            claim="A",
            counter="B",
            note="C",
            frame=dict.fromkeys(FRAME, "term"),
            verdict="partial",
            quotes={k: dict(p=i, quote=k) for i, k in enumerate(FIELDS, 1)},
        )
        check = lambda: verify_chains(data, dict(arguments=[a]), [])
        self.assertTrue(check()["complete"])
        self.assertEqual(
            verify_chains(data, dict(arguments=[a], expected_studies=[1, 2]), [])[
                "missing"
            ],
            [2],
        )
        a["frame"].pop("baseline")
        self.assertFalse(check()["complete"])
        a["quotes"]["evidence"]["quote"] = "not in paper"
        with self.assertRaises(ValueError):
            check()

    def test_controls(self):
        obs = ("body", "An observational survey.")
        for example in (
            "All-cause mortality and causes of death.",
            "This cannot prove that X causes Y.",
            "They wrote “X causes Y”.",
        ):
            self.assertNotIn("causal", codes(obs, ("body", example)))
        self.assertFalse(asserted("显著提高", "未显著提高"))
        self.assertIn(
            "equivalence",
            codes(
                (
                    "body",
                    "No significant difference, therefore the groups are equivalent.",
                )
            ),
        )
        self.assertNotIn(
            "equivalence",
            codes(("body", "No significant difference does not prove equivalence.")),
        )
        self.assertIn(
            "scope",
            codes(
                ("english", "Observations confirm this result."),
                ("body", "We simulated several scenarios."),
            ),
        )

    def test_thresholds(self):
        for t in (
            "以P＜0.05为阈值",
            "显著性水平为0.05",
            "A significance level of 0.05.",
            "Alpha = 0,05",
        ):
            self.assertEqual(list(thresholds_in(t)), [Decimal(".05")])
        design = (("h1", "方法"), ("body", "以P＜0.05为阈值"), ("h1", "结果"))
        self.assertIn("threshold", codes(*design, ("body", "得分显著提高，P＝0.08。")))
        self.assertNotIn(
            "threshold", codes(*design, ("body", "得分未显著提高，P＝0.08。"))
        )

    def test_units_models_and_directions(self):
        self.assertEqual(
            [
                scope_key(x)[3]
                for x in ["95% CI", "差值 0.2", "HR=1.5", "22%", "8个百分点"]
            ],
            ["interval", "difference", "ratio", "proportion", "points"],
        )
        zh = ("abstract", "城市准确率提高到82%。")
        self.assertIn(
            "direction", codes(zh, ("english", "Urban accuracy declined to 82%."))
        )
        self.assertEqual(codes(zh, ("english", "Urban accuracy increased to 82%.")), [])
        for t in (
            "Model B urban accuracy was 71%.",
            "Urban accuracy was 71% in 3 years.",
            "Urban recall was 71%.",
        ):
            self.assertNotIn("label", codes(zh, ("english", t)))

    def test_personal_opt_in(self):
        a, b, c = [
            self.paper(n, "The delays increased in period " + n + ".")
            for n in ("alpha", "beta", "gamma")
        ]
        lib = extend([b], [a, c], "transport")
        self.assertNotIn("delays", json.dumps(lib))
        stats = library(load(a), dict(library=dict(lib, discipline="transport")))
        self.assertEqual(len(stats["examples"]), 1)
        self.assertEqual({x["kind"] for x in stats["comparison"]}, {"own", "example"})
        self.assertFalse(
            library(load(a), dict(library=dict(lib, discipline="other")))["examples"]
        )
        with self.assertRaises(ValueError):
            extend([b], [b], "transport")

    def test_range_or_change(self):
        from discourse import estimate_kind

        for before, pair, label in (
            ("increased from", "0.1 to 0.3", "change"),
            ("ranging from", "0.1 to 0.3", "interval"),
            ("von", "0,1 auf 0,3", "change"),
            ("从", "8%到9%", "change"),
        ):
            self.assertEqual(estimate_kind(pair, before), label)

    def test_revision_language_and_tables(self):
        self.assertNotEqual(risks("提高了8%")["numbers"], risks("提高了9%")["numbers"])
        self.assertNotEqual(
            risks("increased significantly")["significance"],
            risks("increased")["significance"],
        )
        self.assertNotEqual(risks("未提高")["negation"], risks("提高")["negation"])
        snap = lambda t: snapshots(
            dict(rows=[], table_data=[dict(caption=2, cells=[[t]])])
        )
        chain = dict.fromkeys(FIELDS, [2])
        chain["study"] = 4
        delta = revision(
            dict(writing=dict(snapshot=snap("8"), claims=dict(chains=[chain]))),
            snap("9"),
        )
        self.assertEqual(delta["revisit"], [4])

    def test_defense_and_recheck(self):
        a = self.paper("a", "Delays increased significantly by 8%.")
        b = self.paper("b", "Delays increased by 9%.")

        def run(path, name, *args):
            out = self.root / name
            subprocess.run(
                [
                    sys.executable,
                    "-S",
                    str(S / "thesis.py"),
                    "check",
                    str(path),
                    "-o",
                    str(out),
                    *args,
                ],
                check=True,
                capture_output=True,
            )
            return out

        first = run(a, "first", "--mode", "defense", "--lang", "en")
        self.assertIn("Mentor", (first / "defense.md").read_text())
        second = run(
            b,
            "second",
            "--mode",
            "recheck",
            "--previous",
            str(first / "report.json"),
            "--lang",
            "zh",
        )
        r = json.loads((second / "report.json").read_text())
        self.assertIn("revision_review", r["pending_checks"])
        self.assertEqual(
            set(r["writing"]["revision"]["changes"][0]["risks"]),
            {"numbers", "significance"},
        )
        self.assertIn("反向提纲", (second / "outline.md").read_text())
