"""Local retrieval for a second reading. Matches are navigation, never verdicts."""
import re
from collections import defaultdict
from research import mapping, SUMMARIES

# One paragraph may serve several checks. Keep the two languages parallel.
CUES = {
    "ranking": r"排名|名列|次之|最强|最高|最优|最佳|优于|超过所有|位居第|第二[强高好]|\b(?:outperform\w*|rank\w*|highest|strongest|superior|best|second (?:best|highest|strongest)|better than)\b",
    "universal": r"所有|一律|无一|唯一|仅有|均未|全都|均为|均达|全部|从未|没有任何|\b(?:none|never|every|all|only|without exception|always|consistently|no (?:significant|other|additional))\b",
    "adjustment": r"多重|校正|敏感性分析|统计学意义|显著性|错误发现率|假发现率|名义显著|校准|\b(?:fdr|multiplicity|false discovery|bonferroni|adjusted (?:p|thresholds?)|nominal significance|after adjustment|multiple (?:comparisons|testing)|sensitivity analys\w*|calibrat\w*)\b",
    "strength": r"建议|应当|有必要|需要|必须|证明|导致|因果|推广|适用于|有待|尚需|尚不能|\b(?:recommend\w*|required|necessary|needed|causes?|causal\w*|proves?|must|should|warrants?|explor\w*|notwendig|erforderlich)\b",
    "eligibility": r"排除|剔除|纳入|失访|随访|复测|缺失|质控|竞争风险|竞争事件|不合格|筛选|\b(?:exclu\w*|inclusion|discard\w*|ineligible|eligible|failed|follow.up|did not meet|quality control|competing (?:risk|event)\w*)\b",
    "definition": r"定义|记作|指的是|计算为|残差|参照|基准|相对于|每增加|每升高|\b(?:defined as|definition of|corresponds to|reflecting|denotes|interpreted as|per (?:one|1)[- ]|relative to|residuals?)\b",
    "units": r"归一化|范围|区间|每隔|批次|步长|每轮|每步|上限|下限|极差|量纲|[∈=]\s*[\[【]\s*[−+-]?\d+\.?\d*\s*[,，;]\s*[−+-]?\d+\.?\d*\s*[\]】]|\b(?:every\s+\w+\s+\w+|steps?|epochs?|batches|normali[sz]\w*|range|scaling|upper (?:bound|limit)|lower (?:bound|limit)|n?rmse|mae|mse)\b",
    "model": r"拟合|预测|区分度|判别力|效应量|训练目标|相关性|\b(?:auc|hr|odds ratio|OR(?=\s*[=:])|r²|c-statistic|predict\w*|fit(?:ted)?|discrimination|associated|trained)\b",
    "appendix": r"附录|附表|附图|补充材料|表注|图注|脚注|^\s*注[：:]|\b(?:appendix|appendices|supplement\w*|footnotes?|figure legend|anhang)\b|^(?:notes?|abbreviations)\s*:",
}
# Route optional questions by evidence practices, never by department.
METHODS = {
    "sources": (r"初版|再版|修订版|档案|版本考|原典|一手资料|史料|引文|细读|文本分析|语料|译本|判例|法条|条文|史料批判|\b(?:archives?|prefaces?|(?:first|revised) editions?|primary sources?|close reading|corpus|translation|case law|statutes?)\b",
        "核查材料出处、版本与上下文。区分原文、转述和作者解释，追查相反材料。",
        "Check provenance, edition and context. Separate quotation, paraphrase and interpretation. Seek contrary sources."),
    "reasoning": (r"命题|公理|定理|引理|推论|必要条件|充分条件|规范性|反例|演绎|前提|\b(?:premises?|theorems?|lemmas?|axioms?|counterexamples?|normative|sufficiency|necessary condition)\b",
        "逐步追查前提与推理，核实必要条件、充分条件、边界情形和反例。",
        "Trace premises and inference steps. Check necessity, sufficiency, boundary cases and counterexamples."),
    "interpretation": (r"访谈|田野|扎根理论|个案研究|主题分析|编码框架|参与观察|\b(?:interviews?|interviewees?|ethnograph\w*|fieldwork|thematic analysis|case stud(?:y|ies)|coding framework)\b",
        "追查材料如何支持解释，关注选材、分析过程、不同声音和适用情境。",
        "Trace interpretations to material. Check selection, analysis, dissenting voices and context."),
    "synthesis_method": (r"检索策略|筛选标准|系统综述|文献计量|元分析|荟萃分析|\b(?:search strategy|systematic review|meta-analysis|scoping review|bibliometric\w*)\b",
        "对照检索范围、筛选依据和纳入材料，核查综合结论如何处理异质证据。",
        "Trace search scope and selection to included sources. Check how synthesis treats heterogeneous evidence."),
    "evaluation": (r"原型|设计实践|创作实践|作品分析|性能评估|需求分析|可用性|迭代设计|\b(?:prototype\w*|design practice|creative practice|usability|design iteration|performance evaluation)\b",
        "把设计目标、约束、方案取舍和评价材料对应起来，区分设计意图与已展示的效果。",
        "Compare design goals, constraints, trade-offs and evaluation material. Distinguish intended from demonstrated effects."),
    "estimation": (r"回归分析|抽样|随机分配|置信区间|混杂|误差传播|噪声|对照组|\b(?:confidence interval|confound\w*|randomi[sz]\w*|regression|control group|measurement error|noise model)\b",
        "核查观测单位、选择机制、比较依据、误差与不确定性。因果解释需要额外依据。",
        "Check observation units, selection, comparison, error and uncertainty. Seek justification for causal claims."),
    "simulation": (r"仿真|模拟实验|边界条件|训练集|测试集|验证集|消融实验|\b(?:simulation\w*|boundary conditions?|training set|test set|validation set|ablation)\b",
        "核对假设、边界条件和验证依据，区分推演、拟合、独立验证与实测。",
        "Check assumptions, boundary conditions and validation. Separate projections, fitting, independent validation and observation."),
}
METHODS.update({
    "scope_trace": (r"以.{1,24}为例|基于|本文|本研究|研究目的|旨在|研究对象|由此可见|综上|结论|\b(?:this (?:study|thesis)|we (?:aim|conclude)|case study|in conclusion|based on)\b",
        "从题名提取对象、时间、地域及适用条件，追到摘要目标、实际材料和结论。标出被省略或扩大的限定，给出最小改法。",
        "Trace the title's population, place, period and conditions to aims, material and conclusions. Restore any lost qualifier with a minimal edit."),
    "joint_scope": (r"多地区|多中心|多项研究|各研究|不同地区|不同队列|不同人群|跨地区|异质性|研究[一二三]|第[一二三]部分|\b(?:across (?:studies|cohorts|regions)|multicent\w*|heterogeneity|study [123]|multiple cohorts)\b",
        "分列各研究支持与不支持的结论。总论是否交代共同发现、相反结果及不可比较的原因？",
        "Map support and exceptions by study. Check whether the synthesis explains disagreement and non-comparability."),
    "application": (r"临床价值|临床应用|临床推广|实际应用|应用前景|推广应用|可行性|成本效益|\b(?:implementation|clinical (?:utility|practice|application)|cost.effectiveness|real.world use|feasibility)\b",
        "区分观察结果、潜在用途和已验证的实际效益。检查适用人群、代价与验证边界，保留必要条件。",
        "Separate observed results, potential use and demonstrated benefits. Check intended users, trade-offs and limits of validation.")
})
METHODS.update({
    "flow_balance": (r"纳入|排除|失访|资格|入组|eligible|exclu|attrition|enrol|intention.to.treat",
        "按组重建资格、时间零点、各阶段排除与分析集，核对标签、差异流失和选择偏差。",
        "Reconstruct eligibility, time zero, exclusions and analysis sets per group. Check labels and differential attrition."),
    "estimand": (r"亚组|分层|交互|组间|subgroup|stratif|interaction|within.group",
        "逐句标出对象、参照、尺度。层内效应不能直接推出层间风险或交互。",
        "Name the comparator and scale per sentence. Separate within-stratum effects, between-stratum risk and interaction."),
    "accounting": (r"%|％|总计|汇总|pooled|overall|total",
        "逐时间点反算分子、分母、总数和差值，核对汇总权重、舍入、版本和缺失。",
        "Recompute counts, denominators, totals and differences at each time. Check weights, rounding, versions and missingness."),
    "analysis_path": (r"插补|匹配|预测|样条|筛选|回归|imput|match|predict|spline|selection|regression",
        "从每项输出倒查方法和关键设定，追踪处理顺序、筛选次数、混杂与结论强度。",
        "Trace each output to its specification and operation order. Check repeated selection, confounding and claim strength."),
    "unit_map": (r"分组|重复|多重|方差|组别|replicat|multiple compar|anova|groups?",
        "逐图表核对方法中的组别、独立单位、重复层级及具体对比是否有依据。",
        "Map each display to the stated groups, independent units, replication levels and justification for each contrast."),
    "proxy_scope": (r"定义|确认|接受|同意|比较|defin|ascertain|accept|consent|compar",
        "核对主体、代理指标和实际事件。跨材料比较须查定义、人群、记录方式和可比边界。",
        "Separate actor, proxy and event. Compare definitions, populations and ascertainment across sources before generalizing."),
})

CORE = ("scope_trace", "basis", "definition", "strength", "universal", "appendix")
CUES["basis"] = r"依据|基于|据此|表明|支持|由此|由此可见|推断|\b(?:based on|implies|supports?|therefore|follows from)\b"
# These prompts describe questions to answer, including a negative search.
PROMPTS = {
    "ranking": ("按同一组、指标、基线重排并核对名次。", "Recompute ranks within metric, group and baseline."),
    "universal": ("在全文和可用补充材料中查找全称判断的反例。", "Seek counterexamples in the text and available supplements."),
    "adjustment": ("展开角标，区分检验集合、原始结果与校正结果。", "Decode legends and separate test families, nominal and adjusted findings."),
    "strength": ("比较讨论、结论和各语种摘要的语气与限制。", "Compare certainty and caveats across discussion, conclusion and abstracts."),
    "eligibility": ("核对排除名单、最终变量及研究对象的流向。", "Trace exclusions through participants, final features and analytic sets."),
    "definition": ("跟踪核心概念、术语及符号，核对定义与实际用法。", "Trace concepts, terms and symbols from definition to usage."),
    "units": ("分别代入可能的单位，核对筛选范围、图轴和分母。", "Evaluate alternative units, selection bounds, plot axes and denominators."),
    "model": ("把主张绑定到模型、拟合目标、结局和评价指标。", "Attribute every result to its model, training target, outcome and metric."),
    "appendix": ("反查附录、表注、图例和正文，列出无法查阅处。", "Cross-check appendices, notes and legends. Record inaccessible material."),
    "introduction": ("前人工作留下的疑问如何导向本论文的问题？", "Which unresolved question motivates the work?"),
    "methods": ("从核心判断倒查材料、方法或推理步骤是否交代清楚。", "Trace central claims to materials, methods or reasoning steps."),
    "results": ("逐项查找作者承诺回答的问题及其论证或未完成说明。", "Locate the response to each question or an explanation for missing work."),
    "discussion": ("解释与文献的分歧、替代解释、限制及外推边界。", "Explain disagreements, alternatives, limitations and generalizability."),
    "contribution": ("对照已有工作，说明新知识与证据边界。", "Distinguish the contribution from prior work and qualify its scope."),
    "synthesis": ("把研究共同发现和不可比较处连回总问题。", "Connect shared findings and non-comparability to the overall question."),
    "voice": ("保留作者用语，标出重复、空泛与指代不清。", "Keep the author's voice. Locate repetition, vague claims and unclear referents."),
    "reverse": ("从结论逆查证据、方法、问题，主动找反证。", "Trace the conclusion back through evidence and methods. Seek counterevidence."),
    "basis": ("核对核心材料或前提如何支持主张，查找缺失环节、相反解释与适用边界。", "Trace claims to sources or premises. Seek missing steps, rival interpretations and limits."),
    "commitment": ("查找计划分析的结果和摘要中的对应表述。", "Locate the planned analysis in results and summaries."),
}
WRITING = ("introduction","methods","results","discussion","contribution","synthesis","voice")
ANALYSES = {
    "comparison": r"比较分析|对比分析|comparative analysis",
    "triangulation": r"三角互证|多源互证|triangulation",
    "cases": r"案例分析|个案分析|case stud(?:y|ies)",
    "calibration": r"校准|calibrat\w*",
    "sensitivity": r"敏感性分析|sensitivity analys\w*",
    "subgroup": r"亚组|分层分析|subgroup|stratif\w+ analys\w*",
    "external": r"外部验证|external validation",
    "ablation": r"消融|ablation",
    "uncertainty": r"不确定度|误差传播|uncertainty quantification|error propagation",
    "robustness": r"稳健性|鲁棒性|robustness",
}


def vocabulary(discipline, custom):
    name = discipline.strip()  # Optional free-form library tag only.
    rules = dict(CUES)
    prompts = {}
    for key, (pattern, zh, en) in METHODS.items():
        rules[key] = pattern
        prompts[key] = (zh, en)
    if not isinstance(custom, dict):
        raise ValueError("Deep config must be an object")
    for key, spec in custom.items():
        if not isinstance(spec, dict) or not {"terms", "zh", "en"}.issubset(spec):
            raise ValueError("Expected terms, zh and en for each additional check")
        terms = spec["terms"]
        if (not re.fullmatch(r"[a-z][a-z0-9_]{0,40}", key) or key in PROMPTS or key in rules
                or not isinstance(terms, list) or not terms
                or not all(isinstance(s, str) and s.strip() for s in [*terms, spec["zh"], spec["en"]])):
            raise ValueError("Invalid local reading check")
        rules[key] = "|".join(map(re.escape, terms))
        prompts[key] = (spec["zh"], spec["en"])
    return name, {k:re.compile(v, re.I) for k,v in rules.items()}, prompts


def scan(doc, claims, discipline, custom, en):
    name, patterns, extra = vocabulary(discipline, custom)
    prompts = {**PROMPTS, **extra}
    scope = mapping(doc["rows"])[1]
    grouped = defaultdict(list)
    plan = defaultdict(lambda: defaultdict(list))
    chapters = defaultdict(list)
    cells = {t["caption"]: t["cells"] for t in doc.get("table_data", [])}
    appendix = False
    for row in doc["rows"]:
        p, role, text = row["id"], row["role"], row["text"]
        stage, study = scope.get(p, (None, None))
        if role in ("h1","title") or re.match(r"^(?:附录|appendix|anhang)\s*[一二三四A-Z0-9]", text, re.I):
            appendix = bool(patterns["appendix"].search(text))
        if role in ("toc","front") or (role=="ref" and not appendix):
            continue
        if stage:
            chapters[stage].append(p)
        if role in SUMMARIES:
            chapters["summary"].append(p)
        if stage in ("method","result","discussion") or role in SUMMARIES:
            for label, pat in ANALYSES.items():
                if re.search(pat, text, re.I):
                    plan[study,label]["summary" if role in SUMMARIES else stage].append(p)
        if role in ("table","figure") or appendix or p in cells:
            grouped["appendix"].append(dict(p=p, study=study, excerpt=text[:135], source=role))
        for kind, pat in patterns.items():
            hit = pat.search(text)
            if hit and not (kind=="appendix" and (appendix or role in ("figure","table") or p in cells)):
                grouped[kind].append(dict(p=p, study=study, excerpt=text[max(0,hit.start()-55):hit.end()+80], source=role))
        for i, line in enumerate(cells.get(p, []), 1):
            for j, value in enumerate(line, 1):
                for kind, pat in patterns.items():
                    hit = pat.search(str(value))
                    if hit:
                        grouped[kind].append(dict(p=p, r=i, c=j, study=study, source="cell",
                            excerpt=str(value)[max(0,hit.start()-55):hit.end()+80]))
    tasks = {}
    def task(key, kind, ps, **detail):
        tasks[key] = dict(kind=kind, prompt=prompts[kind][int(en)],
                          places=sorted(set(ps)), **detail)
    for kind in dict.fromkeys((*CORE, *patterns)):
        hits = grouped[kind]
        if kind not in CORE and kind not in custom and not hits:
            continue
        task(kind, kind, [h["p"] for h in hits], hits=hits)
    # Cover pages may be images or tables. Link available text without guessing the title.
    front=[r["id"] for r in doc["rows"] if r["role"]=="front" and r["text"].strip()][:12]
    tasks["scope_trace"]["places"]=sorted(set(front+tasks["scope_trace"]["places"]+chapters["summary"]))
    tasks["scope_trace"]["cover_candidates"]=front
    for kind, stages in {
        "introduction":["question"], "methods":["method"], "results":["result"],
        "discussion":["discussion"], "contribution":["contribution","discussion"],
        "synthesis":["summary","discussion"], "voice":["question","summary","discussion"]
    }.items():
        task(kind, kind, [p for stage in stages for p in chapters[stage]])
    # Reviewer-supplied anchors also cover unconventional chapter structures.
    for chain in claims["chains"]:
        for key, role in (("introduction","question"), ("methods","method"),
                          ("results","evidence"), ("discussion","conclusion")):
            tasks[key]["places"] = sorted(set(tasks[key]["places"] + chain[role]))
    for (n, label), sources in plan.items():
        if sources.get("method") or sources.get("result"):
            task(f"analysis-{n or 0}-{label}", "commitment",
                 [p for ps in sources.values() for p in ps], study=n, sections=dict(sources))
    for chain in claims["chains"]:
        n = chain["study"]
        task(f"claim-{n}", "reverse",
             [p for k in ("question","method","evidence","conclusion") for p in chain[k]],
             study=n, claim=chain["claim"], frame=chain["frame"],
             conclusion=chain["conclusion"], evidence=chain["evidence"])
    return name, tasks
