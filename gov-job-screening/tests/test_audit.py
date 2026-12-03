#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
audit_positions.py 回归测试：确认审计闸门能拦住"曾漏判的那类行"，且不误报"无限制"。
运行：python3 tests/test_audit.py
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
from audit_positions import audit  # noqa: E402


def row(**kw):
    base = dict(渠道="事业单位", 单位="大连市某中心", 岗位="综合管理", 其他条件="", 备注="",
                说明="专业不限", 判定="可报", 专业要求="无限制", 工作经历="")
    base.update(kw)
    return ("可报岗位", base)


def run(r):
    crit, warn, _ = audit([r])
    return crit, warn


CASES = []

# (名称, 行, 期望 critical 数下限, 期望 warn 数)
CASES.append(("退役定向混进可报→必须拦",
              row(其他条件="从大连市应征入伍且服满2年义务兵役，2025年退出现役"), 1, None))
CASES.append(("残疾人证专岗混进可报→必须拦",
              row(其他条件="持有残疾类别为听力、残疾等级为三或四级的残疾人证"), 1, None))
CASES.append(("教练执教经历混进待确认→必须拦",
              row(判定="待确认", 说明="①其他条件要求资格证书，需自查",
                  其他条件="在地市级及以上体校执教过赛艇项目2年及以上"), 1, None))
CASES.append(("可报但说明为空→必须拦", row(说明=""), 1, None))
CASES.append(("可报但无正向依据→必须拦", row(说明="看起来可以"), 1, None))
CASES.append(("『无限制』不能当成『限』→不报警", row(其他条件="无限制", 说明="专业命中"), 0, 0))
CASES.append(("『限男性』判可报→只 WARN 交人工核", row(其他条件="限男性", 说明="专业命中"), 0, 1))
CASES.append(("『年龄不超过30周岁』判可报→不报警", row(其他条件="年龄不超过30周岁"), 0, 0))
CASES.append(("待确认写明待核实项→不报警",
              row(判定="待确认", 说明="①计算机类岗，需电话确认专业归类"), 0, 0))
CASES.append(("待确认没说缺什么→只 WARN", row(判定="待确认", 说明=""), 0, 1))
CASES.append(("判定值非法→必须拦", row(判定="大概可以"), 1, None))


def main():
    bad = 0
    for name, r, want_crit, want_warn in CASES:
        crit, warn = run(r)
        ok = len(crit) >= want_crit and (want_warn is None or len(warn) == want_warn)
        print(f"{'✅' if ok else '❌'} {name}｜critical={len(crit)} warn={len(warn)}"
              f"（期望 critical≥{want_crit} warn={want_warn}）")
        if not ok:
            bad += 1
            for c in crit:
                print(f"     critical: {c}")
            for w in warn:
                print(f"     warn: {w}")

    # 干净行必须一次通过
    crit, warn, _ = audit([row(其他条件="无限制", 说明="专业命中")])
    ok = not crit and not warn
    print(f"{'✅' if ok else '❌'} 干净清单零告警")
    bad += 0 if ok else 1

    print(f"\n共 {len(CASES) + 1} 例，失败 {bad} 例")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
