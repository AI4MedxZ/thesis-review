# 学校规则包

每个学校、学位层次、学院和适用年份独立保存一个 JSON 文件。用 learn 开始，sources 记录规范与模板文件名及 SHA-256，samples 只含样文结构统计。可在顶层补充 school、degree、year。核对正式规范及授权学院细则的适用范围。版本或权限不明时保留两个出处，报告待复核。模板填补未规定的版式细节，样文只说明习惯。无统一的默认学校。

```json
{
  "version": 1,
  "rules": [
    {"role":"body","key":"size","value":12,"status":"required","source":"演示校规 §3.2 正文小四"},
    {"role":"page","key":"left","value":30,"status":"candidate","source":"演示细则 第2页 左边距3厘米"},
    {"role":"doc","key":"toc","value":true,"status":"required","source":"演示校规 §2 自动生成目录"}
  ],
  "pending": []
}
```

- required 是已人工或经助理比对原文核实的适用条款。candidate 是自动提取或仍有疑问。template 是模板中同类段落或分节至少 75% 一致的观测值。off 停用不适用条款，保留原因。冲突时取唯一已核实值并提示不一致。多个已核实值相互冲突则暂停该属性。不要为了消除警告删掉真实冲突。
- learn 仅提取简单单对象条款。pending 保存未命中的整行，部分命中的行也可能漏项。必须核对整份原文，尤其是跨行、表格、页眉、扫描件、编号和例外条款。PDF 取不到文字时读页面图像或先 OCR。无法表达的约束写到 pending，另外在审阅中报告检查情况。
- 在 inspect 的 rows 中比对 id、text、role、style、chapter。核实误分类后可在规则包顶层添加 `"overrides":{"sha256":"当前稿件的完整哈希","roles":{"8":"body","12":"other"}}`，仅改指定段的角色。替换稿件时重新核对映射。other 表示不参加格式比较。仅用于纠正分类，不能用来隐去问题。重跑修复副本时核实段落文本相同后更新绑定。
- 范围受限的要求（仅个别分节、附录、特定类型的图等）不可直接推广为全局要求。报告里单列核对。

## 规则字段

| role | key 和 value |
|---|---|
| page | top、bottom、left、right、width、height、header、footer。单位毫米，适用于每个分节。header 和 footer 是离页边界的距离。 |
| doc | toc 检查自动目录域。abstract、english、german、keywords、ref 检查相应内容是否识别到，使用布尔值。abstract_min、abstract_max 为不计空白的中文摘要正文字符数，含标点。内联摘要需复核。 |
| body、h1、h2、h3、abstract、english、keywords、figure、table、ref | 对应正文、三级标题、中文或英文摘要正文、关键词、图题、表题、参考文献条目。使用下表属性。 |

| key | 值 |
|---|---|
| cn、latin | 中文字体名、ASCII 字母字体名。东亚字体和西文分开比较。主题字体若未解析，标为待复核。 |
| size、bold | 磅数，布尔加粗。小四为 12，五号为 10.5。 |
| align | left、center、right、both、distribute |
| indent | 如 "2字符" 或 "24磅"。混合字号跨单位时留给人工判断。 |
| line | 如 "1.5倍"、"固定20磅"、"最小18磅" |
| before、after | 段前与段后磅数。自动间距或行单位需复核。 |

PDF、学位版本、AI 使用记录及跨章节数字见 [scope.md](scope.md)。处理 DOCX 时，工具检查 Word 主文档，按样式链和直接设置解析常见属性，不能推断 Word 字体回退、文档网格、自动编号缩进或真实分页。有题注的 Word 表格可用于[数值核对](evidence.md)。表内格式、脚注、尾注、文本框、公式，以及页眉页脚正文不在脚本检查范围。目录域存在也不说明页码已更新。正文起点按标题推断，纯正文节选需按实际段号指定角色。

## Bilingual profiles · 英文与双语规则

The JSON schema is shared across languages. Use role body, h1, h2, h3, figure, table, ref, keywords, abstract (Chinese abstract paragraphs), english (English abstract paragraphs), page or doc. Keys cn, latin and digits cover Chinese, ASCII letters and ASCII digits. Digits are not automatically repaired. Size is in points, page dimensions in mm. Spacing values include "1倍" (single), "1.5倍", "2倍" (double), "固定20磅" (exactly 20 pt). Use doc with english_min/english_max for English abstract word limits. A word is a token of letters, digits, underscores, apostrophes or hyphens. Check special counting conventions manually. Scope English-language exceptions separately.

Each generated rule has id, role, key, value, source and status. Retain the source clause field. Mark candidate only as required after verification. Template observations are advisory. Off disables a rule. Conflicting active requirements are suspended. Required rules fully compared count toward coverage even if violations exist. Unread text, scan-only pages and exceptions need manual reconciliation. Use an optional terms mapping for exact known variants, e.g. {"terms":{"dataset":["data set"],"数据集":["资料集"]}}. Check equivalents before suggesting replacement.
