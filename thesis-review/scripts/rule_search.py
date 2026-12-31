"""Generate scoped host-search requests and rank supplied official results locally."""
import argparse
import json
import re
from urllib.parse import urlsplit


def plan(domain, school, faculty, degree, year, stage, results=()):
    domain=domain.lower().strip(".")
    if not re.fullmatch(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+",domain):
        raise ValueError("Provide the verified institutional domain")
    scope=[school,faculty,degree,str(year),stage]
    zh=bool(re.search("[㐀-鿿]",school))
    terms=["学位论文 撰写规范","学位论文 格式 模板"] if zh else ["thesis guidelines","dissertation template"]
    requests=[f"site:{domain} "+" ".join(fields+[term]) for fields in
              [scope,[school,degree]] for term in terms]
    candidates=[]
    for row in results:
        u=urlsplit(row["url"])
        if u.scheme!="https" or not (u.hostname==domain or (u.hostname or "").endswith("."+domain)):
            continue
        text=row["title"]+" "+row.get("snippet","")
        missing=[s for s in scope if s.casefold() not in text.casefold()]
        candidates.append(dict(url=row["url"],title=row["title"],missing=missing,status="candidate"))
    return dict(queries=requests,candidates=sorted(candidates,key=lambda x:len(x["missing"])))


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    for k in ("domain","school","faculty","degree","year","stage"):
        cli.add_argument("--"+k,required=True)
    cli.add_argument("--results",type=argparse.FileType("r",encoding="utf-8"))
    opts=vars(cli.parse_args())
    data=opts.pop("results")
    print(json.dumps(plan(**opts,results=json.load(data) if data else []),ensure_ascii=False,indent=2))
