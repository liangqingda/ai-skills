# Best Swift Code

给 agent 用的 Swift / SwiftUI 客户端代码实践：写、改、审都按这一份。

## 结构

- `SKILL.md` — 入口：适用边界、分类与优先级、全部规则的快速索引、审查输出格式。
- `rules/` — 一条规则一个文件，前缀即分类。
  - `_sections.md` — 分类元数据（标题、优先级、影响、描述），规则文件名的前缀由此定义。
  - `_template.md` — 新增规则时复制它。
- `references/architecture-and-reliability.md` — 工程约定层：状态所有权、并发边界、分层与边界（平台分层 / 目录引用方向 / 本地 SPM 包）、文件与排版、依赖准入、验证与自检。
- `scripts/check_rules.py` — 机械校验：规则文件名前缀、frontmatter 字段、`SKILL.md` 索引与 `rules/` 是否一一对应。

## 新增一条规则

1. 复制 `rules/_template.md` 到 `rules/<前缀>-<英文短名>.md`，前缀取自 `_sections.md`。
2. frontmatter 填 `title`、`impact`、`impactDescription`、`tags`。
3. 正文写「判据一句话 → 错误写法 → 正确写法 → 一句为什么」，代码用 Swift，缩进 2 空格、行宽 80。
4. 在 `SKILL.md` 对应分类下加一行 `- \`<前缀>-<短名>\` — 一句话`。
5. 跑校验：

```bash
python3 scripts/check_rules.py
```

## 口径

- 判据优先，例子只作注脚：删掉代码块，这条规则仍要能独立成立。
- 只写能落到代码里的规则；说不出「哪一行算违规」的先别加。
- 与项目 `AGENTS.md` 冲突时以项目为准，本技能不覆盖项目约定。
