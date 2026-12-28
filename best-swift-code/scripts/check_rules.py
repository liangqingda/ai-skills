#!/usr/bin/env python3
"""校验 best-swift-code 的规则目录与 SKILL.md 索引是否一致。

检查项：
1. rules/ 下每个规则文件名以 `_sections.md` 定义的前缀开头；
2. 每个规则文件的 frontmatter 含 title / impact / impactDescription / tags，
   且 impact 在允许取值内；
3. 每个规则文件正文含 `**Incorrect`、`**Correct`、`Reference:`；
4. SKILL.md 的快速索引与 rules/ 一一对应（不缺、不多、不重）；
5. SKILL.md 的分类表前缀与 `_sections.md` 一致。

用法：python3 scripts/check_rules.py [--verbose]
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RULES = ROOT / "rules"
SKILL = ROOT / "SKILL.md"

ALLOWED_IMPACT = {"CRITICAL", "HIGH", "MEDIUM", "LOW", "MEDIUM-HIGH", "LOW-MEDIUM"}

SECTION_RE = re.compile(r"^## \d+\.\s+(.+?)\s+\(([a-z][a-z0-9]*)\)\s*$")
INDEX_RE = re.compile(r"^- `([a-z][a-z0-9]*-[a-z0-9-]+)` — .+$")
TABLE_RE = re.compile(r"^\|\s*\d+\s*\|.*\|\s*`([a-z][a-z0-9]*-)`\s*\|$")
FRONT_KEYS = ("title", "impact", "impactDescription", "tags")


def read_sections() -> dict[str, str]:
    text = (RULES / "_sections.md").read_text(encoding="utf-8")
    sections: dict[str, str] = {}
    for line in text.splitlines():
        match = SECTION_RE.match(line)
        if match:
            sections[match.group(2)] = match.group(1)
    return sections


def check_rule(path: Path, sections: dict[str, str]) -> list[str]:
    errors: list[str] = []
    name = path.stem

    if "-" not in name:
        return [f"{path.name}: 文件名缺少 `<前缀>-<短名>` 结构"]
    prefix = name.split("-", 1)[0]
    if prefix not in sections:
        errors.append(f"{path.name}: 前缀 `{prefix}` 未在 _sections.md 定义")

    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        return errors + [f"{path.name}: 缺少 frontmatter"]

    parts = text.split("---\n", 2)
    if len(parts) < 3:
        return errors + [f"{path.name}: frontmatter 未闭合"]
    front, body = parts[1], parts[2]

    fields: dict[str, str] = {}
    for line in front.splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            fields[key.strip()] = value.strip()

    for key in FRONT_KEYS:
        if not fields.get(key):
            errors.append(f"{path.name}: frontmatter 缺少 `{key}`")

    impact = fields.get("impact", "")
    if impact and impact not in ALLOWED_IMPACT:
        errors.append(
            f"{path.name}: impact `{impact}` 不在允许取值内 {sorted(ALLOWED_IMPACT)}"
        )

    if "**Incorrect" not in body:
        errors.append(f"{path.name}: 正文缺少 `**Incorrect`")
    if "**Correct" not in body:
        errors.append(f"{path.name}: 正文缺少 `**Correct`")
    if "Reference:" not in body:
        errors.append(f"{path.name}: 正文缺少 `Reference:`")

    return errors


def check_skill_index(rule_names: set[str], sections: dict[str, str]) -> list[str]:
    errors: list[str] = []
    text = SKILL.read_text(encoding="utf-8")

    indexed: list[str] = []
    for line in text.splitlines():
        match = INDEX_RE.match(line)
        if match:
            indexed.append(match.group(1))

    duplicates = {name for name in indexed if indexed.count(name) > 1}
    for name in sorted(duplicates):
        errors.append(f"SKILL.md: 索引里 `{name}` 重复出现")

    missing = sorted(rule_names - set(indexed))
    for name in missing:
        errors.append(f"SKILL.md: 索引缺少 `{name}`（rules/ 里有这份文件）")

    extra = sorted(set(indexed) - rule_names)
    for name in extra:
        errors.append(f"SKILL.md: 索引里的 `{name}` 没有对应规则文件")

    table_prefixes: list[str] = []
    for line in text.splitlines():
        match = TABLE_RE.match(line)
        if match:
            table_prefixes.append(match.group(1))
    if sorted(table_prefixes) != sorted(f"{prefix}-" for prefix in sections):
        errors.append(
            "SKILL.md: 分类表前缀与 _sections.md 不一致 "
            f"（表 {sorted(table_prefixes)} / 定义 {sorted(p + '-' for p in sections)}）"
        )

    return errors


def main() -> int:
    verbose = "--verbose" in sys.argv
    sections = read_sections()
    if not sections:
        print("✗ rules/_sections.md 没有解析到任何分类")
        return 1

    rule_files = sorted(
        path for path in RULES.glob("*.md") if not path.name.startswith("_")
    )
    if not rule_files:
        print("✗ rules/ 下没有规则文件")
        return 1

    errors: list[str] = []
    for path in rule_files:
        errors.extend(check_rule(path, sections))

    errors.extend(check_skill_index({path.stem for path in rule_files}, sections))

    if errors:
        print(f"✗ {len(errors)} 处不一致：")
        for error in errors:
            print(f"  - {error}")
        return 1

    if verbose:
        for prefix, title in sections.items():
            count = sum(1 for path in rule_files if path.stem.startswith(f"{prefix}-"))
            print(f"  {prefix}-  {title}：{count} 条")
    print(f"✓ 规则 {len(rule_files)} 条，分类 {len(sections)} 个，SKILL.md 索引一致")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
