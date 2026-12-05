#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
交付物归属核对：references/profiles/index.json 是归属权威；文件名后缀 " - 姓名" 只是给人看的标签。

命名约定：
  标准名：大连可报岗位清单（2025-2026） - 梁青达
  解析：按最后一个 " - " 拆分，后缀段为归属人；无后缀视为旧版（仅默认本人可归入本人旧版）。

分类结果：
  keep_new  本次刚导入的新表（--keep-token 指定），保留
  mine_old  当前执行人的历史版本，可在核对后删除
  others    已登记的其他人的表，一律不动
  unknown   匹配不到任何登记人，列出交人工确认，不擅自删
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from profile_register import load_index, find_person  # noqa: E402

SUFFIX_SEP = " - "
# 通用别名不能用于“标题包含姓名”的兜底匹配，否则会把所有无后缀表都误判成本人
GENERIC_ALIASES = {"我", "本人", "自己", "默认"}


def person_labels(record):
    """该人的正式姓名 + 别名（去掉空值与通用代词）"""
    if not record:
        return set()
    labels = {record.get("name", "")} | set(record.get("aliases") or [])
    return {x for x in labels if x}


def parse_title(title):
    """拆成 (基础名, 归属人后缀)；无后缀时归属人为空串"""
    t = (title or "").strip()
    if SUFFIX_SEP in t:
        base, _, person = t.rpartition(SUFFIX_SEP)
        return base.strip(), person.strip()
    return t, ""


def _label_hit(title, labels, suffix):
    """后缀精确命中优先；兜底用真实姓名在标题中出现（通用别名不参与兜底）"""
    if suffix and suffix in labels:
        return True
    for lab in labels:
        if lab not in GENERIC_ALIASES and lab in title:
            return True
    return False


def _resolve_current(idx, spec):
    """find_person 返回的 default 记录不带别名，需与 people[] 里同名记录合并"""
    rec, is_default = find_person(idx, spec)
    if is_default:
        for p in idx.get("people", []):
            if p.get("name") == rec.get("name"):
                merged = dict(rec)
                merged["aliases"] = sorted(
                    set((merged.get("aliases") or []) + (p.get("aliases") or [])))
                return merged, True
    return rec, is_default


def classify(idx, spec, sheets, keep_token=None):
    """把文件夹里的表分成四桶；sheets 为 [{name, token, url, type}, ...]"""
    cur, cur_is_default = _resolve_current(idx, spec)
    cur_labels = person_labels(cur)
    others = [p for p in idx.get("people", []) if p is not cur]

    buckets = {"keep_new": [], "mine_old": [], "others": [], "unknown": []}
    for s in sheets:
        item = dict(s)
        name = item.get("name", "")
        if keep_token and item.get("token") == keep_token:
            buckets["keep_new"].append(item)
            continue
        _, suffix = parse_title(name)
        if cur and _label_hit(name, cur_labels, suffix):
            buckets["mine_old"].append(item)
            continue
        matched = next((p for p in others if _label_hit(name, person_labels(p), suffix)), None)
        if matched:
            item["owner"] = matched.get("name")
            buckets["others"].append(item)
            continue
        if not suffix and cur_is_default and "可报岗位清单" in name:
            # 旧版无后缀：默认本人的历史清单归入本人旧版；与清单无关的文件不算
            buckets["mine_old"].append(item)
            continue
        buckets["unknown"].append(item)
    return buckets


def delivery_title(people_name, year_range="2025-2026"):
    """按约定生成交付文件名：基础名 - 姓名"""
    return f"大连可报岗位清单（{year_range}）{SUFFIX_SEP}{people_name}"


if __name__ == "__main__":
    # 直接跑时打印当前登记人，便于人工核对
    idx = load_index()
    print(__import__("json").dumps(idx, ensure_ascii=False, indent=2))
