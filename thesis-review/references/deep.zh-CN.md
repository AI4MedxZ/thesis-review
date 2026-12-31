# Thesis Review 1.0.0 · 单人 Deep / Single-reviewer Deep

同一个审阅者连续完成两轮。主审负责按照全文结构提意见，补查从结论、方法承诺与反例出发。保留主审原文件及排序。各次运行均使用新输出目录。没有语言模型调用权限时仍可生成待查索引并列出限制。不要把已有报告回放成第二轮。

## 执行顺序

下列命令从源码根目录执行。P 指 Python 3.9+，T 指安装目录下的 scripts/thesis.py。论文、图片与报告私有。所有阶段使用同一份原稿、同一套校规和可用的同版 PDF。示例中按需要为各次 check 加相同的 --profile、--context、--pdf、--library、--discipline、--deep-config、--lang、--previous 及 --accept。inspect 使用相同的 --profile、--context。首次运行时没有这些资料可省略。

```sh
P=python3
T=thesis-review/scripts/thesis.py
"$P" "$T" inspect draft.docx -o private.json
"$P" "$T" check draft.docx --mode deep -o scan
# Read the manuscript and write primary.json following logic.md.
"$P" "$T" check draft.docx --mode deep --review primary.json -o first
# Read first/deep-index.md. Complete a copy of first/deep-review.json as second.json.
"$P" "$T" check draft.docx --mode deep --review primary.json --supplement second.json -o merged
```

1. **主审。** 读 [主审协议](logic.zh-CN.md)、[审阅边界](modes.md) 和 [证据说明](evidence.md)。检查格式与研究范围。先独立完成逻辑、方法与证据、写作、导师、答辩五个视角。仅在适用时审查统计。逐项登记分目标及研究编号，明确每个结论的依据、前提、范围与例外。已有合格的同版主审可直接导入。保持主审的 items 顺序。缺证据时明确列入待核。
2. **补查。** 暂不围绕主审意见润色。先读 first/deep-index.md 中的未查章节、未覆盖研究和改变的依据。逐章检索原文和实际图表，逐类找可以推翻现有叙述的证据。只有 first 生成的任务含完整研究编号及主审绑定，不能拿 scan 的模板替代。索引收录可检索线索，同一段可多次命中。未定位到关键词也要回读相应章节。确认正文、附录、题注、脚注和公式的实际位置，尤其留意附录被划入参考文献的情况。
3. **合并。** 填写 second.json 后运行第三条 check。报告首页列前十项与超出首页的 P0 编号。deep.md 保留每个 D 组下的全部 F 意见、反证、原文位置、运算结果及所有任务。report.json 的 deep 保存完整结构。deep-review.json 保存本次任务输入。逐项回查 P0 和证据不足项。不要将自动线索计为问题。用户只要摘要时，附完整清单链接。未闭合的任务不计为通过。

## 跨学科使用 / Across disciplines

任何论文都可以省略 --discipline 和 --deep-config。先查核心论证、概念用法、结论强度、反例与现有附件，再审阅写作。脚本根据中英文原文提供追加问题，同一篇可以涉及多种方法。命中仅用于找位置。若术语只出现在相关工作或引述中，写明不适用的理由。未命中的方法、作者承诺和附录也要主动查阅，把补充依据记入 basis、methods、results 及相应意见。

| 论文采用的做法 | 补查任务 | 应对照的内容 |
|---|---|---|
| 材料解读、版本对读 | sources | 版本、出处、语境、原文与转述 |
| 理论或规范论证 | reasoning | 推理前提、必要和充分条件、边界与反例 |
| 访谈、个案或田野观察 | interpretation | 材料选择、解释形成、不同声音与适用情境 |
| 文献综合 | synthesis_method | 检索、筛选与不同结论的处理 |
| 设计或创作实践 | evaluation | 目标、约束、取舍、实际评价依据 |
| 观测、抽样或比较 | estimation | 比较单位、选择偏差、误差与外推范围 |
| 模拟或模型评估 | simulation | 假设、边界条件、验证材料与实际观测 |

这些方向可以组合，也可以由审阅者补充。写作任务按论证功能理解，标题不必叫“方法”或“结果”。参考[主审通用字段](logic.zh-CN.md)。跨章核查中，材料、前提和推导步骤均可作为证据。只有需要量化时才使用具体指标、拟合目标与校正口径。

Use the five-field general frame from logic.md for any claim. Combine reading prompts by actual methods. Add checks missed by keyword retrieval to basis. Use the nine quantitative fields shown below for comparisons that require them. Identifying a cue never establishes a defect.

## 补查清单

| 阅读方向 | 具体问题 |
|---|---|
| 结论 → 结果 → 方法 → 问题 | 主张属于哪个模型、什么拟合目标、哪一种结局及指标？同一数据集上的不同分析不可自动互借结果。综述或理论论文改用前提、推理与来源。 |
| 排名与全称判断 | 重排同一组同一指标的点估计。逐项区分关联与预测、最高与显著优于。遇到“均未、无一、仅有、始终、最佳”，跨正文与附录反向寻找例外。 |
| 检验和图表 | 展开角标和图例。核对原始结果、校正家族、阈值、敏感性分析及分组结果，追踪到各语种摘要。 |
| 定义与方法 | 将公式、参照、每单位含义和讨论并列。核对预设范围、实际样本范围、图轴和归一化分母。计数单位有歧义就分别验算，保留真实实现待核。 |
| 排除与纳入 | 分清剔除、失访、未复测、结局与最终分母。比较同一队列、版本和对象的排除清单、变量表、附录与入模说明，先查例外。 |
| 局限与强度 | 对照讨论、总论和中英摘要，追查“观察、可能、应当、必须”的依据。原因未知时不替作者猜测。 |
| 写作 | 让引言中的缺口导向明确目标。由结果逆查方法，从方法承诺顺查报告位置。讨论应解释分歧、替代解释、限制和外推范围。说明相对已有工作的贡献及各研究对总问题的回答。保留作者语气，举出重复、空泛或指代不清的原句及最小改法。 |

analysis-N-* 为常见分析承诺的双向位置索引，0 表示未能分配研究。缺少一侧可能源于同义词或共享章节，先读原文。没有覆盖到的承诺应由审阅者补入 methods、results 和相应 items。不得以检查表强迫论文增加并不适用的章节。

## 填写补查文件

保留模板 schema、sha256、primary、binding 和 answers 的全部键。原稿、主审、配置或配套 PDF 变化后重新生成。后续只填 answers 与新增的 items，不复制首轮清单。每个任务可用下列状态。

- open 暂未核查。uncertain 有歧义或缺资料，note 写明需补什么。
- na 确实不适用，填写非空理由。已登记的研究主张不能跳过。
- checked 已实际核查，note 写明结论及依据，refs 至少一处原文。写作七项另填 action，说明改法或保留理由。核查完仍有问题时，同时放入 items。
- claim-N 的 checked 记录还要有 verdict（supported、partial 或 conflict）、counter、frame 和不同位置的 claim 与 evidence。claim 必须引用主审结论位置。主审有证据时，evidence 至少一处回到主审证据位置，另可补上新发现的材料。未知或缺证时使用 uncertain，不得填虚构依据。frame 首选通用五项 subject、approach、basis、assumptions、scope。定量比较可用下例九项。两套字段任选一套完整填写。

引用 P 是 inspect 的段号。quote 为该段内的非空连续原文。Word 单元格使用题注 P 和从 1 起算的 r、c，quote 从对应单元格摘取。PDF 可加 page 标注物理页。页码和文字匹配只能核实定位，不能代替目视核图。图片里的数字没有可检索证据时用图注定位，在 note 说明目视查到的内容及不确定性，不能伪造可计算引文。

下面是一个虚构的 answers 子项。嵌入 first 的实际模板，不要把示例段号用于真实论文。

```json
{
  "claim-1": {
    "state":"checked",
    "note":"只有一家医院的结果。",
    "counter":"附件未给其他医院，不能推及全部医院。",
    "verdict":"partial",
    "frame":{"population":"甲院","baseline":"五月","model":"月均比较","target":"再入院率变化","endpoint":"再入院率","metric":"相对变化","time":"五月至六月","unit":"%","adjustment":"描述性比较，未调整"},
    "refs":[{"role":"claim","p":7,"quote":"所有医院"},{"role":"evidence","p":5,"quote":"甲院下降8%"}]
  }
}
```

主审与补查 items 共用原来的 paragraph、quote、issue、advice、source。补查再加 task、priority、status、counter，confirmed 至少一处 refs。主审也建议补入这些字段，省略优先级时为 P1，省略状态时为 confirmed。表格问题使用题注作为主段落并在 refs 给出单元格。没有安全定位的待核项目写入任务 note。topic 是明确指定的共同问题标识，只有对象、问题和改法一致才复用。省略时仅按同段同标题合并。不同优先级取更高项，有任一待核则保留待核。按 P0、P1、P2 排列，同档保留主审在前。P0 影响核心解释或复核，P1 影响论证完整性，P2 为表达偏好。待核与优先级相互独立。

```json
{
  "items":[{
    "task":"ranking","topic":"study1-rank","priority":"P0","status":"confirmed",
    "paragraph":9,"quote":"乙院排名第一","issue":"两院名次与表中得分相反。",
    "advice":"按同一列改写名次。","source":"表 2 同月得分列",
    "counter":"两院采用同一量表，未发现反向计分说明。",
    "refs":[{"p":8,"r":2,"c":2,"quote":"86"},{"p":8,"r":3,"c":2,"quote":"79"}],
    "checks":[{"kind":"rank","scope":"同月同一量表","metric":"得分","unit":"分","direction":"higher","values":[{"name":"甲院","ref":1,"value":"86"},{"name":"乙院","ref":2,"value":"79"}]}]
  }]
}
```

## 可复算记录

answers 的单个任务和 items 的单条意见均可带 checks。每项含 kind 和非空 scope。ref 是本项 refs 中从 1 起算的位置。数值操作数写为 {"ref":1,"value":"450"}，value 要逐字来自引文，使用小数点和可选的千位逗号。数值按原文尺度输入，不私自变换百分比、单位或小数逗号。名字操作数写为 {"ref":1,"name":"甲院"}，必须在引文中。只有人工确认比较口径后才提交。计算保留原始操作数和结果，不能据此自动认定论文有误。

| kind | 必需输入及解释 |
|---|---|
| rank | metric、unit、direction（higher 或 lower）、values。每个值另加唯一 name，核对表头与行标签，保留并列名次。 |
| overlap | excluded、used 两个名字数组，核对精确重合及重新纳入说明。 |
| flow | initial、excluded 数组、final 的数值操作数。只对互斥排除类别相减。 |
| schedule | every、epochs、batches 三个正整数操作数。比较按每批更新一次与每轮更新一次的完整间隔数。 |
| range | unit、min、max、observed_min、observed_max。按同单位比较两组上下限和极差。 |
| attribution | claimed、reported 采用同一套通用五项或定量九项 frame 字段，各加 ref。只列出标签不同的维度，回查近义词。 |
| adjustment | family、criterion、nominal 与 adjusted 两组名字数组。按同一检验集合比对已报告的名单，不推算校正值。 |

## 增量与适配

修订稿使用 --mode deep --previous old/report.json。先看 deep-index.md 的变动位置、重新打开的任务和 writing.revision。命令行仍读取全稿以发现新证据，审阅者先查改变处，再沿依赖追到摘要与结论。只复用输入和证据签名仍一致的已完成记录。文稿变化时重新核对跨章写作、全称判断、主张、附录和承诺分析。旧记录缺失、段落移动或新资料可能要求重新核查。变更稿件不得复用旧原句文件。

仅在作者确认时使用 --accept decisions.json，例如 {"D0002":"本稿依学院许可保留该术语"}。D 编号只指向 --previous 的问题。签名不符时自动失效，保留记录可在 deep.md 查看。F 编号仍用于原始意见、批注及受限修复。默认批注略过有保留理由的意见。D 编号不能用于自动修复。

--discipline 只用作可选的本地样文库标签，可自由命名，不控制审查内容。--deep-config 可选用[自定义问题示例](../assets/deep-example.json)。每项用小写 ASCII 字母开头，后接小写字母、数字或下划线，总长不超过 41 个字符。提供词条数组 terms 及 zh、en 两个问题。按字面检索，不执行代码。自定义问题即使没有命中也会保留。个人风格统计仍需作者明确提供 --own 材料。校规另由 --profile 和 --context 确定。

## 多页和分项摘要的补查

在比较主张之前先定位中文、英文摘要标题和末尾关键词，检查其间是否混入页眉、页码或错误的章节边界。只有一侧提供关键词时，按下一实际章节截断另一侧。数字开头的列表可能是分目标。对齐各项研究问题、材料、主要发现与结论时按含义配对，避免把不同语言中的同一个序号当作同一项研究。保留缺项、顺序变化、限定条件与原文位置。逐项回查正文，尤其检查总论是否把某一部分的结果扩大到全部分目标。边界不可靠时将计数与漏报判断留待复核。

For multipart abstracts, check both boundaries before assessing omissions. Map each objective by meaning across languages, trace it to evidence, and check whether the overall conclusion exceeds the scope of any individual result.

## English Word manuscripts

Compare numbered and unnumbered summary headings with the actual language of the text. Keep English and translated conclusions paired by objective. Check whether reference manager styles continue beyond the bibliography. For repeated figure IDs distinguish narrative references from captions. Inspect numbering fields and style transitions before calling an appendix hierarchy broken. For mixed findings in one sentence, bind each estimate, negation, comparator and p-value to the corresponding outcome. Review coordinated clauses and implied contrasts manually. Do not equate loss of significance with a difference in effects.

## 题名、综合结论和应用边界 / Scope and interpretation

- scope_trace 每篇必查。先看原始封面，核实题名。封面候选可能包含个人资料，只摘取必要的题名片段。分别记录研究对象、时间、地域、语料或样本的限定。沿题名、摘要、方法、结论检查是否扩大范围。题名简洁或未写年份本身不构成问题。
- joint_scope 在有多项研究、不同地区或队列等线索时出现。列出各项回答的问题、支持证据、反例、可比较性。只有一部分支持的判断保留其范围。综述中提到多项研究也可能命中，需先确认是否为本稿的综合任务。
- application 对照直接测量的终点与主张的实际用途，区分可能有用、已验证可行和已证实实际获益。并非所有论文都需要成本分析或落地建议。
- checked 时在 note 中交代对照依据和最小改法或保留理由。涉及两处表述时分别引用。缺失封面或无从定位时标 uncertain。命中数量不代表问题数。

Synthetic example / 虚构例子

题名“以甲市两所学校为例的课后阅读调查”，结论“全国学生普遍偏好纸书”。先追查是否另有全国样本。若无，改为“在甲市两所受访学校中，受访学生更偏好纸书”。保留原始比较对象。若两校方向不同，分别报告。

For a claim that a risk score reduced readmissions, check whether the study measured readmissions after implementation. Discrimination alone cannot establish clinical impact.

### 使用外部样例

仅按实际可见材料学习。名单用于确认荣誉，题名可用于选题范围示范，摘要可用于摘要组织，全文才可用于跨章写作比较。分别记录获奖证据和可读取范围。学校名称、排名或优秀毕业生称号不能证明学位论文获奖。外部样例不直接创建强制校规。禁止将用户待审稿默认为优秀样文。

## Reverse evidence pass

Freeze the first review before searching again. Work from each conclusion, table, display or central passage back to its source. For each applicable check record the anchor, contrary evidence, scope, and checked or open status. Explain inapplicable checks. A keyword match only routes attention. Search beyond matched paragraphs. Preserve separate defects even if they share an anchor.

1. Reconstruct selection, exclusions, dates and changing analysis populations separately by group.
2. Identify the actor, outcome and comparator in every inference. Test whether a within-group comparison is being used to claim a difference across groups.
3. Reconcile counts and totals by period, denominator and unit. Allow rounding, missingness and weighted estimates.
4. Trace each output to its method, assumptions, order of transformations, repeated selection and plausible confounding.
5. Check every display against stated groups, units, levels of repetition and the precise comparison supported.
6. Compare definitions and recording practices across sources. Separate proxies from observations, decisions from outcomes and generalizations from the evidence boundary.

For interpretive work trace quotations to editions and speaker, test alternative readings and note selection limits. Use only relevant checks. Report unknowns separately. If the extraction omits a display, leave it open.
