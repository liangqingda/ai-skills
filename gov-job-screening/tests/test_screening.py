#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
judge() 回归测试：覆盖曾出过错的判定点（备注、户籍、专业"类"写法、年龄临界、乡镇排除）。
运行：python3 tests/test_screening.py
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
from screen_positions import judge, age_at  # noqa: E402

PROFILE = json.load(open(os.path.join(HERE, "..", "references", "profile.json"), encoding="utf-8"))


def rec(**kw):
    base = dict(渠道="事业单位", 单位="大连市某中心", 系统="", 层级="市直", 岗位="综合管理",
                人数="1", 考试类别="A类", 学历="本科及以上", 学位="学士及以上", 专业="不限",
                政治面貌="", 工作经历="不限", 其他条件="", 备注="", 竞争度="", 电话="")
    base.update(kw)
    return base


CASES = [
    ("备注要求经常出差→待确认", rec(备注="该岗位需经常出差"), "待确认", "备注"),
    ("备注要求夜间值班→待确认", rec(备注="需夜间值班"), "待确认", "备注"),
    ("限大连户籍→可报", rec(其他条件="限大连市户籍"), "可报", "本地户籍"),
    ("限庄河户籍→不可报", rec(其他条件="限庄河市户籍"), "不可报", "户籍"),
    ("专业写“管理科学与工程”(不带类)→可报", rec(专业="管理科学与工程"), "可报", "专业"),
    ("专业写“管理科学与工程类（不含物流管理）”→可报", rec(专业="本科：管理科学与工程类（不含物流管理）"), "可报", "专业"),
    ("本科计算机类、研究生不限→待确认", rec(专业="本科：计算机类；研究生：不限"), "待确认", "计算机"),
    ("研究生不限不等于本科不限→不可报", rec(专业="研究生：专业不限；本科：法学"), "不可报", "专业不符"),
    ("限应届→不可报", rec(其他条件="限应届毕业生报考"), "不可报", "应届"),
    ("要求教师资格证→不可报", rec(其他条件="具有小学及以上教师资格证"), "不可报", "教师资格"),
    ("郊县乡镇→不可报", rec(单位="庄河市青堆镇人民政府"), "不可报", "乡镇"),
    ("郊县城区→可报", rec(单位="庄河市大数据中心", 层级="县（市）直"), "可报", "郊县城区"),
    ("长海县→不可报", rec(单位="长海县海洋发展中心"), "不可报", "长海"),
    ("30周岁上限、基准日未满31→可报", rec(其他条件="年龄30周岁以下"), "可报", None, "2028-02-01"),
    ("30周岁上限、基准日已31→不可报", rec(其他条件="年龄30周岁以下"), "不可报", "年龄", "2029-02-01"),
]


def main():
    bad = 0
    for case in CASES:
        name, r, want, kw, *rest = case
        as_of = rest[0] if rest else "2026-02-01"
        got, why = judge(r, PROFILE, as_of[:4], as_of)
        ok = got == want and (not kw or kw in why)
        print(f"{'✅' if ok else '❌'} {name}｜期望 {want} 得到 {got}｜{why}")
        bad += 0 if ok else 1

    assert age_at("1998-01-27", "2026-02-01") == 28, "实岁计算错误"
    print(f"\n共 {len(CASES)} 例，失败 {bad} 例")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
