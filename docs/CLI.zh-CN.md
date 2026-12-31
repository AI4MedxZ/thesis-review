# 进阶指南

## 首次安装与故障排查

从解压目录运行。将 codex 换为 claude、cursor、gemini 或 portable，并把路径改为自己的论文项目。

```bash
python3 install.py codex --root ../workspace --setup full --lang zh
```

- **完整版** 使用 Python 3.10 及以上版本，在安装目录的 `.venv` 中安装运行依赖，并在临时目录验证虚构论文。请使用安装结果中打印的 Python 路径运行后续命令。Windows 下为 `.venv/Scripts/python.exe`，其他平台为 `.venv/bin/python`。
- **基础版** 是命令行默认值 `--setup basic`。**离线版** 使用 `--setup offline`。两者都只检查当前 Python 的已有功能，不下载依赖。Python 3.9 起支持基础 DOCX 初筛。
- 下载失败时检查网络、Python 的 venv 和 pip。可以先离线安装，再指定同一客户端并加 `--action update --setup full`。已有完整版更新时默认重新配置完整环境，离线更新请明确指定 offline。
- 安装不覆盖旧版。更新失败会尝试还原原目录。备份包含原环境，可能较大。恢复后请在原路径使用。软链接安装不支持完整版。
- 未识别客户端时，请打开安装路径下的 SKILL.md。检查脚本验证文件处理和依赖，不会调用模型。导入评语、完成初筛或生成报告不代表 Deep 反查已完成。

从解压后的项目根目录执行以下命令。


## WorkBuddy 与 Orca

**WorkBuddy 桌面端**　[官方技能指南](https://www.codebuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Skills-Market)说明可在「技能 → 添加技能 → 上传技能」中导入自定义包。先解压发行包，按客户端要求将内层 `thesis-review/` 的内容打包，保留 SKILL.md、scripts、references、assets 等文件及目录结构。不要直接上传整个源码 ZIP，也不要把论文放进技能包。

导入后请助手在授权的本地工作区使用 Python 3.10 以上的独立虚拟环境，根据技能目录中的 `requirements.txt` 安装依赖，运行 `scripts/project.py --doctor` 和 `scripts/readiness.py`。确认虚构样例检查通过、所需依赖可用后再提供论文。若客户端无法运行本地脚本，完整审阅流程不可用。

**Orca（Stably）**　[Orca 项目说明](https://github.com/stablyai/orca)列出了可运行的智能体。在论文所在的同一个本地工作区打开 Codex 或 Claude Code，按实际智能体运行首页的安装请求。命令行使用 `install.py codex` 或 `install.py claude`，加上 `--root` 指向该工作区并指定 `--setup full`。切换工作树后应重新检查安装位置。

以上为依据官方说明整理的使用路径，尚未在两个客户端中完成端到端验证。安装器没有名为 workbuddy 或 orca 的目标。独立评审仍需相应会话能力。

## 从附件开始

在源码根目录执行，替换路径。默认自动识别宿主，无法确定时使用 portable。若已知客户端，建议明确指定。--doctor 会列出缺失的可选组件和安装命令。Python 3.10+ 可用于演示和测试。仅在需要目录时才运行最后一行。

```bash
python3 install.py --root ../workspace
python3 thesis-review/scripts/project.py --doctor
python3 thesis-review/scripts/project.py --root ../workspace --estimate guidelines.pdf draft.docx
python3 thesis-review/scripts/project.py --root ../workspace --spec guidelines.pdf --paper draft.docx
python3 thesis-review/scripts/project.py --root ../workspace --init zh
```

将 --estimate 去掉即可执行初筛。直接传入文件时，工具仅处理传入的材料。可重复使用 --spec 指定多份校规、--sample 指定多份样文，--template 指定模板，--pdf 指定对应的导出文件。用 --lang zh 生成中文报告。仅输入主稿时校规合规性待核。

--init en 创建 guidelines、drafts、templates 和 reference-theses。--init zh 创建学校规范、我的论文、模板和优秀论文样例。目录模式只查找顶层文件，可识别旧目录 Word模板。复查默认仅匹配最近一次报告，要求名称去除版本后相同，正文有变化，且至少三条较长文本完全相同并达到双方各六成。--fresh 关闭自动复查，--previous 可指定以往报告。

预算按汉字数和其他字符数的四分之一估算文本规模，以约 3.7 万单位为参考长度，线性缩放 发布前三篇论文的含缓存均值。短稿的固定开销、工具调用和缓存策略会引入误差，无法代替账单或预算上限。

## 更新或卸载

从新版解压目录执行下列命令之一，将 portable 换成实际客户端。卸载会把旧安装移到项目的 .thesisreview-backups，更新还会复制新版。自定义内容需从备份手动合并。旧链接安装的备份仍指向原源码。卸载不会删除论文或报告。

```bash
python3 install.py portable --root ../workspace --action update
python3 install.py portable --root ../workspace --action uninstall
```

## 安装与使用 / Quick start

一个下载包包含多平台安装器、源码、测试和虚构示例。解压后在含 install.py 的目录执行。选择需要的客户端，可同时指定多个。保留 tools/RELEASE.txt 与安装器的相对位置。

```bash
python3 install.py codex --root "/path/to/project"
python3 -m pip install -r thesis-review/requirements.txt
```

可将 codex 换成 claude、gemini 或 cursor。基础 Word 读取只需 Python 标准库。建议在虚拟环境中安装可选依赖。安装后在目标项目中使用[首页的提示语](../README.zh-CN.md)。若客户端无法发现技能，直接指定安装后的 SKILL.md。已有副本不会被覆盖。升级时先在新目录试用，保留原有自定义内容。

只做本地初筛时，在解压目录中运行以下命令。

```bash
python3 thesis-review/scripts/thesis.py check draft.docx --mode deep --lang en -o work/scan
```

打开 work/scan/report.md 查看待查任务。语义审阅需要人工或 AI 完成两轮检查。请将论文和私人报告保存在源码目录之外。

**许可** [MIT](../LICENSE) © 2026 Thesis Review contributors。

## 写作与提交检查

Deep 增加中英文题名范围对照、多研究综合与实际应用边界提示。查看[填写说明和虚构例子](../thesis-review/references/deep.zh-CN.md)。旧版任务模板请重新生成。

check 和 project.py 支持 --stage draft、blind、defense、archive。检测模板说明、声明空字段，分开提示匿名和签署线索。PDF 按字号、页边位置、近邻图片和行文识别页眉与图表标题。中文摘要分列汉字、英文字母组、数值与非空白字符。缺校规时保留人工核实提示。学校规范检索由宿主联网执行，脚本只生成查询和筛选返回的官网候选，见 [技能流程](../thesis-review/SKILL.md)。

## 单人 Deep

1. **主审** 按论文自己的结构列出核心问题和论证。用原文记录对象、论证方法、材料依据、关键前提及适用范围。定量比较可改用详细的指标字段。
2. **补查** 用同一份原稿建立 deep-index.md，从结论倒查证据、方法和最初的问题。原文线索可同时触发材料解读、理论推导、质性分析、文献综合、设计评价、定量估计与模拟验证。检索结果交给审阅者确认。遗漏的方法可补入通用任务。无需预设院系或章节标题。
3. **合并** 首页显示前十项和其余 P0 编号。deep.md 保存完整意见、证据、复算和未决事项，report.json 保留两轮结构。按原文、规则及引用变化安排复查。未核实的材料保持待查。

同一位审阅者负责判断与改写。Python 负责定位、引用匹配和显式输入的复算。完整操作和 JSON 示例见 [Deep 协议](../thesis-review/references/deep.zh-CN.md)。--discipline 仅为选填的本地样文库标签。[可选自定义问题](../thesis-review/assets/deep-example.json)可以通过 --deep-config 加载。学校规则独立指定。

## 试运行

演示和测试使用 Python 3.10+。从源码目录创建虚拟环境并运行以下命令。示例均为虚构，不需要真实论文。演示输出目录需为新路径。

```bash
python3 -m pip install -r tools/requirements-dev.txt
python3 examples/demo.py work/demo
python3 thesis-review/scripts/thesis.py check work/demo/论文.docx --profile work/demo/模拟规则.json --review work/demo/模拟审阅.json --lang zh --mode deep -o work/review
python3 -m unittest discover -s tests
python3 examples/logic_probes.py
python3 examples/benchmark.py
```

示例包含预先撰写的术后 ctDNA 与化疗获益审阅意见。运行 `python3 examples/preview.py work/review/report.json work/preview.html`，用浏览器打开 work/preview.html 查看中文逐项意见。页面可包含论文原句，请保留在本地。完整审阅状态以 report.md 为准。

基础 DOCX 分析只需标准库。演示文件的生成及完整测试需要 tools/requirements-dev.txt 中的依赖。另附[中英文 Deep 合成对照](../examples/deep_cases.json)。每组提供依据、问题句和对照句，供后续人工或自动化评估。此文件不代表已运行或通过测试。

## Thesis Review 1.0.0 的写作与逻辑审查

安装目录和调用名均为 `thesis-review`。可用 Codex、Claude Code、Gemini CLI、Cursor 或其他能够读取文件和运行 Python 的助手。首次运行生成定位线索，使用者或所选 AI 阅读原稿并提交 review.json 后生成有原文依据的判断。基础检查不需要网络。外部模型的数据处理取决于所用客户端。

|优先级|新增功能|阅读位置|
|---|---|---|
|P0|保留每条主张及反例，追溯表格、附录与摘要。按需复算排序、集合交集、数量流向、计数周期、范围、结果归属与多重校正名单。|deep.md 与 evidence.md|
|P1|逐章审阅写作、反向提纲、承诺与结果对应、相反解释、跨研究综合及最小改写。|deep-index.md、outline.md 与 logic.md|
|P2|修订时按证据变化复查，保留作者决定。支持自定义问题、样文比较、答辩追问与可选多人复评。|deep.md、defense.md 与 logic.md|

参看[完整示例与复查方法](../thesis-review/references/logic.zh-CN.md)和[可选评审流程](../thesis-review/references/panel.zh-CN.md)。真实论文和报告请留在私有目录。

## 格式与证据核对

每次 check 都生成 report.md、coverage.md、evidence.md 和 report.json。报告区分程序定位、人工确认与强制校规。详细适用范围见[证据说明](../thesis-review/references/evidence.md)。

|功能|怎么核对|
|---|---|
|Word 自动编号|按段落、样式继承、编号定义和重新起算设置还原常用三级标题。|
|目录与题注|对照 Word 内保存的页码、Microsoft Word 导出 PDF 的目录和实际印刷页。无法定位的条目保留待查。|
|图片分页|按图像顺序、题注、分面说明和实际页码查跨页，再打开相关页目视确认。|
|数值证据|按研究把中、英、德总结中的小数及百分比与正文、Word 表格行列关联，检查分母及显著性表述。|
|多研究结构|按研究编号核对问题、方法、结果、讨论、双语总结及个人贡献，支持按研究或按论文章节组织。|
|复用样文|learn 提取写作特征，check 和 project.py 可用 --samples 加载独立样文包。按哈希去重，同语种对照。|

```bash
python3 thesis-review/scripts/thesis.py learn --sample reference.docx --cache review-library -o exemplars.json
python3 thesis-review/scripts/thesis.py check draft.docx --profile verified.json --samples exemplars.json --pdf word-export.pdf --mode deep --lang zh -o reviewed
```

按实际文件替换路径。学院版本目录另加 --context。已有同一份 PDF 的人工看页记录时，复跑 check 可加 --no-page-images，避免在报告中再存一份页面图片。没有同版 PDF 时省略 --pdf，保留分页待查。仅有 PDF 时可做只读审阅，Word 专有检查不适用。

**页面检查只使用已有 PDF**。项目脚本会找到同名 PDF，也可传入 --pdf。脚本生成逐页 PNG，提示可能的空页、大面积空白、标题孤悬、图题分离和越界。由支持看图的 AI 或人工核对截图。页码是 PDF 物理页序。文稿匹配度低时停用页码。DOCX 结构本身不能证明分页正确。没有 PDF 时其余检查照常运行。

输出留在本地。`review-library` 按来源内容复用已提取的规范文本、模板统计和样文特征。每次项目运行生成独立的 `review-results` 目录，latest.json 记录最近一次成功输出。复查时明确指定相应的旧报告。不得把候选配置当作已核实的规则。脚本不联网。AI 客户端自行处理输入和上下文，使用前确认论文允许在该环境中审阅。报告、PNG 和提取文本可能含敏感内容。

## 各平台安装位置

| 参数 | 项目内的安装位置 | 客户端文档 |
|---|---|---|
| codex 或 agents | .agents/skills/thesis-review | [Codex](https://developers.openai.com/codex/skills/) |
| claude | .claude/skills/thesis-review | [Claude Code](https://code.claude.com/docs/en/skills) |
| gemini | .gemini/skills/thesis-review | [Gemini CLI](https://geminicli.com/docs/cli/skills/) |
| cursor | .cursor/skills/thesis-review | [Cursor](https://cursor.com/docs/context/skills) |

默认复制，目标已存在时不会覆盖。--link 用于在同一台电脑指向源码。不同客户端可能同时读取通用目录和专用目录，发现重复时只保留一个适用入口即可。基础格式检查只用标准库。PDF 读取、图像渲染、Word 批注和修复需可选依赖。自动发现取决于客户端版本和项目权限。不能自动识别时直接在对话中指定本技能的 SKILL.md 路径。

## 命令行任务与边界

| 模式 | 检查内容 |
|---|---|
| learn | 收集原文和候选规则、样文统计，由 AI 逐条比对并保存独立的已核实配置。 |
| quick 或 format | 格式快检。保留结构疑点，跳过语义审阅。 |
| writing | 对指定章节逐段审阅。按论文原语言提供措辞建议。 |
| deep（默认） | AI 先综合审阅，再反查证据并汇总。只运行一次 check 会生成待查任务。 |
| mentor | 完成审阅后由 AI 调用 comment，按段合并为原生 Word 批注。 |
| defense | 生成导师追问和模拟答辩材料，标注证据与未决点。 |
| blind | 模拟评审，检查身份线索，评估研究贡献、方法和局限。不会预测通过概率。 |
| recheck | 比较新旧稿件，标出变化章节和新增、仍在、已复核消失、待核、用户保留的问题。 |
| final | 核对规则覆盖、未决修订、身份信息、证据和实际页面，输出提交前清单。 |

parallel 和 committee 由独立的 [panel.py 协议](../thesis-review/references/panel.zh-CN.md) 显式启用。配置外部适配器可能传出论文摘录，使用前确认授权与去向。Deep 无需外部适配器。

以上模式由技能指令和脚本共同完成。命令行不会独立调用大模型。AI 需读原文、图表与样例，产出有引文的 review.json，并用 --review 合并。单独运行检查不会产生深度语义意见或模拟评审。详见 [审阅协议](../thesis-review/references/modes.md) 和 [规则字段](../thesis-review/references/rules.zh-CN.md)。

覆盖率是完整完成比较的已核实规则数除以已核实规则总数，查出差异也算已比较。原文行数不等于条款数，候选规则、冲突和未核实内容另列。原稿段号包含空段，不计表格内部。自动编号和表格数据会在 evidence.md 单列。合并单元格、页眉页脚、公式和复杂域需要复核。英文作者年份制引文需要 AI 对照原文，脚本只对照显式方括号编号。跨段数据差异、术语和缩写均为复核线索。

## 命令行复现

在本项目根目录执行。以下命令使用环境中的 Python。

```bash
P=python3
T=thesis-review/scripts/thesis.py
"$P" thesis-review/scripts/project.py --root . --mode learn
"$P" thesis-review/scripts/project.py --root . --mode deep --lang zh --profile 已核实.json
```

第二条命令需要先完成校规核对。没有配置时省略 --profile 会提取候选条款。单文件命令如下，替换为实际文件名。F 和 G 编号是示意，修复前需核对报告中整组的适用范围。每个输出用新路径。

```bash
"$P" "$T" check draft.docx --profile verified.json --lang en --mode deep --pdf draft.pdf -o initial
"$P" "$T" inspect draft.docx --runs -o paragraphs.json
"$P" "$T" check draft.docx --profile verified.json --review review.json --pdf draft.pdf --mode mentor -o reviewed
"$P" "$T" comment draft.docx --report reviewed/report.json -o annotated.docx
"$P" "$T" fix draft.docx --profile verified.json --report reviewed/report.json --ids G001,F0009 -o corrected.docx
"$P" "$T" check corrected.docx --profile verified.json --previous reviewed/report.json --mode recheck -o comparison
```

无安全锚点的页面级问题、包含域、对象和已有批注的段落会保留在报告中，检查 skipped 清单。字体和字号修复使用选定的编号，只处理已核实、定位到文字片段的项目，副本保存前核查内容。测试需另有 reportlab，使用 python3 -m unittest discover -s tests -v。示例程序 examples/demo.py 可在新目录生成模拟材料。

## 环境与恢复

基础 DOCX 初筛使用 Python 3.9+ 标准库。完整环境、演示和测试建议使用 Python 3.10+。请在审阅所用的解释器中运行 `project.py --doctor`，检查依赖是否缺失、版本过低或无法加载。各项功能只检查所需的依赖。扫描件需先进行 OCR，加密文件请提供获准读取的未加密副本。

自动匹配历史失败时，程序会提示并继续初筛。用 `--fresh` 直接开始新审阅，或用 `--previous path/to/report.json` 指定旧报告。显式要求复查时仍需可用的旧报告。历史报告目录不会被删除。

## 版本维护

只需在 `thesis-review/scripts/release_info.py` 中修改 VERSION，运行 `python3 tools/package_release.py --sync-version` 同步文档和技能标签。核对改动后执行 `python3 -m unittest discover -s tests`，通过后用 `python3 tools/package_release.py` 构建。版本不一致或压缩包已存在时停止构建。维护兼容性时需考虑调用名、公开命令行参数、报告 JSON 字段及历史报告导入。
