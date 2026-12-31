<p align="center"><img src="docs/media/logo.svg" width="88" alt="Thesis Review"></p>
<h1 align="center">Thesis Review</h1>
<p align="center"><strong>在评审专家之前，先发现论文中的问题。</strong></p>
<p align="center">
  <a href="LICENSE"><img src="docs/media/license.svg" alt="MIT License"></a>
  <img src="docs/media/python.svg" alt="Python 3.9+">
  <img src="docs/media/format.svg" alt="DOCX and PDF">
  <img src="docs/media/mode.svg" alt="Default mode Deep">
</p>

<p align="center"><strong><a href="#快速开始">快速安装</a></strong> &nbsp;·&nbsp; <a href="#审阅流程">审阅流程</a> &nbsp;·&nbsp; <a href="docs/EXAMPLE.zh-CN.md">报告示例</a> &nbsp;·&nbsp; <a href="#常见问题">常见问题</a> &nbsp;·&nbsp; <a href="README.md">English</a></p>

**Thesis Review 是一款硕博论文审阅 AI Skill。** 按校规检查 Word 和 PDF 格式，从正文和图表核对结论，找出论证漏洞。

![虚构医学论文演示，展示如何定位缺少证据支持的结论](docs/media/demo.gif)

## 快速开始

**准备自己的论文和学校的论文要求。** 只检查写作与逻辑时，一份论文就够了。无需手动建文件夹。

### 1. 安装 Thesis Review

在 Codex、Claude Code、Gemini CLI、Cursor 等能读写项目文件并运行 Python 3.10 及以上版本的助手中打开论文项目。复制下面的请求即可，也可以用下载的 ZIP 替代网址。

```text
请从 https://github.com/AI4MedxZ/thesis-review 把 thesis-review Skill 安装到当前项目。
请用 install.py 为当前客户端执行 --setup full --lang zh，并验证示例。
```

安装程序会创建独立 Python 环境并下载依赖。看到 **Word 虚构样例检查通过** 和 **PDF 可用** 即可开始。若助手尚未识别 Skill，请重新打开项目或指向安装目录里的 SKILL.md。[离线安装和故障排查](docs/CLI.zh-CN.md)

**使用 WorkBuddy 或 Orca？** WorkBuddy 请通过「添加技能 → 上传技能」导入自定义技能包。Orca 请在项目中启动 Codex 或 Claude Code，再按实际助手安装。[查看两种安装方式和限制](docs/CLI.zh-CN.md#workbuddy-与-orca)

### 2. 拖入材料，开始审阅

```text
请调用 thesis-review Skill，对照学校要求审阅我的论文。
优先检查可能影响提交的问题和证据不足的结论，标出原文位置、依据和修改建议。
```

附上一份 **DOCX 或 PDF** 主稿和适用的学校要求（**PDF、DOCX、TXT 或 MD**），也可以提供本地路径。模板和往届论文可选。检查 Word 分页时请一并提供同版导出的 PDF。图片扫描件需先识别文字。

**费用与隐私**　项目按 MIT 许可开源。本地检查无需 API 密钥，不上传论文。模型服务可能收费。云端对话、同步目录和外部工具可能传输文件，附上未发表的材料前请确认分享权限。[安全说明](docs/SECURITY.zh-CN.md)

## 审阅流程

![核实校规，审阅格式、写作和证据，给出修改建议并复查](docs/media/workflow.zh-CN.svg)

## 毕业论文能检查哪些问题？

| 审阅重点 | 可以直接问 AI 的问题 |
|---|---|
| 论文格式 | 哪些标题、页边距或分页与本院系的要求不符？ |
| 学术写作 | 同一概念在哪些章节换了说法，容易让读者误解？ |
| 研究设计与论证 | 研究方法能回答提出的问题吗？结论是否超出了研究范围？ |
| 图表与数据 | 摘要、结果和表格中的样本量、效应值是否一致？ |
| 论文答辩 | 哪个结论最容易被追问？正文里有哪些证据可以回应？ |
| 修订复查 | 上次指出的问题，还有哪些需要处理？ |
| 本地文件 | 能否保留原稿，在本地查看报告？ |

## 修改前后对比 · 一句话里藏着两个论证问题

这篇虚构的医学论文研究了 312 例Ⅱ期结肠癌患者。作者在结果解读中写道

> **原文 P7**　术后 ctDNA 阳性患者从辅助化疗中获益更多，化疗可显著降低其复发风险，这一结论适用于任何分期的结肠癌患者[3]。

回看 P6 的研究结果，可以发现两处需要修改。

- **比较对象变了。** P6 比较的是术后循环肿瘤 DNA（ctDNA）阳性组和阴性组的复发风险。要判断哪组从化疗中获益更多，还需要比较两组的化疗效果。
- **结论超出了研究人群。** 研究只纳入Ⅱ期患者，无法据此推断其他分期患者的情况。

**建议改写**

> 在本研究纳入的Ⅱ期结肠癌患者中，术后 ctDNA 阳性与较高的复发风险相关（调整后 HR 2.14，95% CI 1.28–3.58）。现有分析尚不能确定辅助化疗的获益是否因 ctDNA 状态而异。

[对照原文和完整审阅意见](docs/EXAMPLE.zh-CN.md) · [查看报告截图](docs/media/review.png)

### 怎么看报告、复查修改？

本地流程会自动创建 `review-results/`。打开最近一次审阅的目录，先看 **`report.md`** 确定修改顺序，再用 **`evidence.md`** 核对依据，最后看 **`coverage.md`** 了解哪些内容还没核实。脚本初筛只列出待核对的内容，仍需 AI 或人工判断。

报告默认使用对话语言，改写建议沿用原稿语言。改完后，在同一项目中附上新版论文并说

> 请对照上次的报告复查新版，分别列出已解决、仍需修改和暂时无法核实的问题。

## 选择审阅模式

**第一次使用，直接选默认的 Deep 即可。** 需要不同评审的独立意见时，在请求里写明 Parallel 或 Committee。后两种模式需要独立会话或已配置的适配器。

| 模式 | 谁来审、怎么审 | 适用场景 |
|---|---|---|
| **Deep（默认）** | 一位 AI 从逻辑、证据、表达、研究贡献和答辩风险五个角度审阅，再从关键结论反查证据与反例 | 修改单章或全稿 |
| **Parallel** | 五位 AI 评审从不同角度独立审阅同一份材料 | 长篇论文或多项研究，想多找一些遗漏 |
| **Committee** | 五位评审独立初审后交叉质询，由主审裁决争议 | 正式送审或答辩前 |

### 可以直接复制的指令

```text
请用 thesis-review 的 Deep 模式核查讨论部分的核心论断。
```
```text
请用 thesis-review 的 Parallel 模式独立查找各章之间的矛盾。
```
```text
请用 thesis-review 的 Committee 模式质询论文的核心结论。
```

## 常见问题

**只适合生物医学吗？** 各学科都可以提供自己的规范。人文社科论文可以请助手核对某个观点是否超出了引用材料能支持的范围。重要学术判断请与导师核实。

**原件和报告保存在哪里？** 本地流程保留原件，提取的内容可能缓存在 `review-library/`。报告也可能引用未发表的段落，请妥善保管缓存与报告。

**哪些 AI 助手可以用？** 请选择能读写项目文件并运行 Python 的客户端。具体支持哪些模型取决于客户端。多人独立审阅还需要独立会话或适配器。

**只有往届论文，没有学校规范怎么办？** 可以参考章节结构和写法。判断是否违反格式要求需要适用的正式规范。暂时找不到依据的地方，请让助手标注为待核实。

**助手看不到论文怎么办？** 提供可读取的本地路径，或粘贴相关段落。有多份论文时请指定主稿。需要长期整理材料时，可以说“请初始化中文论文目录”，助手会创建学校规范、我的论文、模板和优秀论文样例四个目录，原件留在原处。

**如何识别同一篇论文的不同版本？** 程序根据文件名和正文重合度匹配历史报告。换论文时请明确要求重新开始审阅。

**怎么更新或卸载？** 告诉助手你使用的客户端，请它更新或卸载 Thesis Review。安装程序会备份旧版 Skill，保留论文原件。

[安装与命令行指南](docs/CLI.zh-CN.md) · [评审协议](thesis-review/references/panel.zh-CN.md) · [安全说明](docs/SECURITY.zh-CN.md)

Thesis Review 1.0.0 · [MIT](LICENSE)

## ✉️ 联系方式

**[ai4medxz@gmail.com](mailto:ai4medxz@gmail.com)**
