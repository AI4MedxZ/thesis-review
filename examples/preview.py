"""Generate an offline, read-only HTML view of a synthetic review."""
from pathlib import Path
from html import escape
import json
import sys


def render(report):
    logo = (Path(__file__).resolve().parents[1]/"docs/media/logo.svg").read_text(encoding="utf-8")
    en=report.get("output_lang","en")=="en"
    if en:
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"thesis-review"/"scripts"))
        from presentation import details, KIND
        localized=[]
        for item in report["findings"]:
            title,advice,source=details(item,True)
            where="Paragraph "+str(item["paragraph"]) if item["paragraph"] else "Document"
            localized.append(dict(item,kind=KIND[item["kind"]],location=where,issue=title,advice=advice,source=source))
        report=dict(report,findings=localized)
    review_label = KIND["审阅意见"] if en else "审阅意见"
    report = dict(report, findings=sorted(report["findings"], key=lambda f: f["kind"] != review_label))
    entries=[]
    for i,f in enumerate(report["findings"],1):
        tabs=[]
        for j,item in enumerate(report["findings"],1):
            tabs.append(f'<a href="#f{j}" class="{"on" if i==j else ""}"><b>{escape(item["id"])}</b> {escape(item["issue"])}</a>')
        entries.append(f'''<section id="f{i}"><aside>{"".join(tabs)}</aside>
        <main><strong>{escape(f["kind"])}　/　{escape(f["id"])}</strong>
        <h1>{escape(f["issue"])}</h1><small>{escape(f["location"])}</small>
        <blockquote>{escape(f.get("quote") or f["source"])}</blockquote>
        <strong>{'Recommendation' if en else '建议'}</strong><p>{escape(f["advice"])}</p></main></section>''')
    page = '''<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
    <meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
    <title>Thesis Review · 阅读意见</title><style>
    *{box-sizing:border-box}body{margin:0;background:#f3f5ef;color:#10313b;font:18px/1.6 system-ui,sans-serif}
    header{background:#102f39;display:flex;align-items:center;padding:18px 5%;color:white;font:600 24px system-ui}
    svg{width:53px;height:53px;margin-right:12px}span{margin-left:auto;color:#a6e3cc;font:16px system-ui}
    section{display:none;max-width:1220px;margin:24px auto;padding:0 5%;gap:30px}
    section:target,body:not(:has(:target)) section:first-of-type{display:flex}
    aside{width:35%}a{display:block;color:inherit;text-decoration:none;padding:11px;font-size:15px;border-bottom:1px solid #dfe5dc}
    a.on{background:#d1ede0;border-radius:8px}b{font:14px monospace;margin-right:9px;color:#00725c}
    main{background:white;border:1px solid #dce5db;border-radius:16px;flex:1;padding:32px;overflow-wrap:anywhere}
    h1{font-size:27px;margin:9px 0}strong{font-size:16px;color:#00725c}small{color:#51666b}
    blockquote{margin:16px 0;background:#fbf6ea;border-left:4px solid #e6ad45;padding:16px}p{margin:6px 0}
    @media(max-width:740px){section{flex-direction:column}aside{width:100%}main{order:-1}}</style><body><header>'''+logo+'Thesis Review<span>'+escape(report["document"]["name"])+'　·　'+str(len(entries))+' 条记录</span></header>'+(''.join(entries) or '<p>没有逐项意见，请查阅覆盖报告。</p>')+'</body></html>'


    if en:
        page=page.replace('lang="zh"','lang="en"',1).replace("阅读意见","Findings",1).replace(" 条记录</span>"," findings</span>",1).replace("没有逐项意见，请查阅覆盖报告。","No individual findings. See the coverage report.")
    return page


if __name__=="__main__":
    with Path(sys.argv[2]).open("x", encoding="utf-8") as out:
        out.write(render(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))))
