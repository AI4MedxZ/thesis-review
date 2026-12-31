"""Measure retrieval only. Each synthetic context is paired with two alternatives."""
from pathlib import Path
import sys
import json

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"thesis-review"/"scripts"))
from deep_scan import scan


def measure():
    cases=json.loads((ROOT/"examples"/"deep_cases.json").read_text(encoding="utf-8"))
    results={}
    for lang in ("zh","en"):
        for variant in ("problem","control"):
            misses=[]
            for case in cases:
                data=case[lang]
                doc=dict(rows=[dict(id=i,role="body",text=data[k]) for i,k in enumerate(("context",variant),1)])
                tasks=scan(doc,{"chains":[]},"",{},lang=="en")[1]
                if not tasks.get(case["task"],{}).get("hits"):
                    misses.append(case["id"])
            results[lang+"-"+variant]=dict(total=len(cases),matches=len(cases)-len(misses),misses=misses)
    return results


if __name__=="__main__":
    print(json.dumps(measure(),indent=2))
