"""Deep front page, complete evidence trail, and unabridged local reading index."""
import json
from audit import clean
from writing import table, ids

ZH = dict(discovery="待主审", primary="待补查", partial="查证未完成", reviewed="两轮记录已收齐",
          confirmed="审阅者确认",uncertain="待核实", open="待审", checked="已核对",na="不适用",
          second="补查", supported="有支持", partial_claim="部分支持",conflict="冲突")
FRAME_NAMES = dict(subject="研究对象或命题", approach="论证方法", basis="材料或依据",
                   assumptions="关键前提", scope="适用范围", population="人群或对象",baseline="比较基线",model="模型",target="拟合目标",
                   endpoint="结局",metric="评价指标",time="时间",unit="单位",adjustment="校正口径")


def location(x):
    return (f"P{x['p']}" + (f" R{x['r']} C{x['c']}" if "r" in x else "")
            + (f" · PDF {x['page']}" if x.get("page") else ""))


def render(report, brief=False):
    data = report["deep"]
    en = report["output_lang"]=="en"
    def t(c,e):
        return e if en else c
    def label(k):
        return k if en else ZH.get(k,k)
    def line(s):
        return str(clean(s)).replace("\r"," ")
    def compact(row):
        return json.dumps(row,ensure_ascii=False)
    def evidence(refs, checks):
        result = ["- "+location(x)+" · "+line(x["quote"]) for x in refs]
        for c in checks:
            op = c["input"]
            result.append("- "+t("复算","Recomputed")+" · "+line(op["scope"])+" · "+
                          line(op["kind"])+" → "+line(compact(c["result"])))
        return result

    items = {x["id"]:x for x in data["entries"]}
    counts=data["counts"]
    head=["",t("## 单人 Deep","## Single-reviewer Deep")+" · "+label(data["phase"]),"",
          t("[完整清单及证据](deep.md) · [补查索引](deep-index.md)",
            "[Full ledger](deep.md) · [Reading index](deep-index.md)"),"",
          " · ".join(f"{k} {counts.get(k,0)}" for k in ("P0","P1","P2"))+
          t(" · 待查任务 "," · Open tasks ")+str(len(data["open"]))+"/"+str(len(data["tasks"])),
          "",t("优先级按合并后的主审与补查意见统计。程序线索和校规另列。",
               "Priorities cover grouped review items. Automated signals and rules are separate.")]
    if data["top"]:
        head+=table(["ID",t("等级","Priority"),t("状态","Status"),t("位置","Locations"),t("问题","Finding")],
            [(g["id"],g["priority"],label(g["status"]),ids(g["places"]),
              items[g["members"][0]]["issue"]) for g in data["issues"] if g["id"] in data["top"]])
    overflow=[x for x in data["critical"] if x not in data["top"]]
    if overflow:
        head+=["",t("另有必须核实的项目","Additional critical items")+" · "+", ".join(overflow)]
    if brief:
        return head
    lines=[t("# 两轮审阅与证据清单","# Two-pass evidence ledger"),*head,"",
           t("P0 会改变主要解释、数据归属或方法复核。P1 影响论证完整性。P2 为表达建议。待核项目不能直接改写。",
             "P0 affects interpretation, attribution or reproducibility. P1 concerns reasoning. P2 covers wording. Verify unresolved cases before rewriting."),
           "",t("## 全部 P0","## All critical items"),"",", ".join(data["critical"]) or "—",
           "",t("## 修订与例外","## Revisions and exceptions"),""]
    for k,c,e in [("reused","沿用核查","Reused"),("revisit","重新核查","Revisit"),
                  ("stale","旧项未匹配，需回查","Unmatched previous items"),
                  ("retired","旧任务已无对应","Unmatched prior tasks")]:
        lines += ["- "+t(c,e)+" · "+(", ".join(data[k]) or "—")]
    lines+=["",t("## 完整意见","## Complete findings")]
    for g in data["issues"]:
        lines += ["",f"### {g['id']} · {g['priority']} · "+label(g["status"])+" · "+ids(g["places"]),""]
        if g["exception"]:
            lines += [t("作者保留理由","Author exception")+" · "+line(g["exception"]),""]
        for k in g["members"]:
            a=items[k]
            lines += ["**"+k+" · "+(t("主审","Primary") if a["phase"]=="primary" else label("second"))+
                      " · "+label(a["status"])+"**  "+line(a["issue"]),"",
                      "> "+location(a)+" · "+line(a["quote"]),"",line(a["advice"]),"",
                      t("来源","Source")+" · "+line(a["source"])]
            if a["counter"]:
                lines+=[t("反查结果","Countercheck")+" · "+line(a["counter"])]
            lines+=evidence(a["refs"],a["calculations"])+[""]
    lines += ["",t("## 主张反查、章节写作与补查记录","## Reverse checks, chapter reviews and evidence"),""]
    index=[t("# 补查索引","# Reading index"),"",
           t("按类别检索的候选位置。没有命中也要回读相应章节。R/C 从 1 起，表示提取表格的行列。先查原图再判断角标和图轴。",
             "Locations are cues. Read each section even without matches. R/C are one-based extracted cell coordinates. Check legends and axes on the page.")]
    index+=["",t("按实际论证方法选择核查项。命中仅供定位，未命中的方法仍需回读全文，在 basis 记录补充核对。",
                  "Check the methods actually used. Cues are provisional. Record additional checks under basis.")]
    index+=["",t("先核对的任务","Review first")+" · "+(", ".join(data["review_order"]) or "—"),
            t("变动段落或表格题注编号，删除和移动请核对旧版","Changed paragraphs or tables. Check the previous edition for deletions and moves")+" · "+ids(data["changed_positions"])]
    for key in dict.fromkeys(data["review_order"]+list(data["tasks"])):
        task=data["tasks"][key]
        a=data["answers"][key]
        z=a["record"]
        title=["","### "+key+" · "+label(z["state"]),"",line(task["prompt"]),""]
        lines+=title
        index+=title
        if "cover_candidates" in task:
            index+=[t("封面候选，需核对原页","Possible cover text. Verify on original")+" · "+ids(task["cover_candidates"])]
        if task.get("claim"):
            lines+=[line(task["claim"])]
            index+=[line(task["claim"]),
                    t("结论","Conclusion")+" · "+ids(task["conclusion"]),
                    t("首轮依据","Primary evidence")+" · "+ids(task["evidence"])]
        if "sections" in task:
            index+=["- "+s+" · "+ids(task["sections"].get(s,[])) for s in ("method","result","discussion","summary")]
        if task.get("hits"):
            index+=table([t("位置","Location"),t("研究","Study"),t("原文线索","Excerpt")],
                         [(location(h),h.get("study") or "—",h["excerpt"]) for h in task["hits"]])
        else:
            index += [ids(task["places"])]
        if z.get("verdict"):
            lines+=[t("判断","Verdict")+" · "+(t("部分支持","partial") if z["verdict"]=="partial" else label(z["verdict"]))]
        if z.get("frame"):
            lines+=[" · ".join((k if en else FRAME_NAMES.get(k,k))+" "+line(v)
                              for k,v in z["frame"].items())]
        for k,cn,eng in [("note","依据","Rationale"),("counter","反查","Countercheck"),("action","建议","Action")]:
            if z.get(k):
                lines+=["",t(cn,eng)+" · "+line(z[k])]
        lines+=evidence(z.get("refs",[]),a["calculations"])
    return {"deep.md":"\n".join(lines)+"\n","deep-index.md":"\n".join(index)+"\n"}
