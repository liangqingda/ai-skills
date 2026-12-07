#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
交付前审计闸门：用一套**与 judge() 相互独立**的词表，反查筛选结果里"可报 / 待确认"的
强制条件原文，把误判挡在交付之前。

为什么要独立：judge() 是"读到了什么词就判什么"，它漏一个词，重跑十遍也不会自己发现。
本脚本不复用 judge 的正则，而是另写一份更宽的门槛词表——两边只要有一边命中，就会在这里
报出来，形成交叉校验。

用法：
  python3 scripts/audit_positions.py --book ../out/可报岗位清单.xlsx
  python3 scripts/audit_positions.py --book ../out/可报岗位清单.xlsx --inspect

退出码：0 = 无 CRITICAL（可交付）；1 = 有 CRITICAL（必须回修规则后重跑）
"""
import argparse, os, re, sys
import openpyxl

VERDICTS = ("可报", "待确认", "不可报")

# 硬门槛词：命中即"本人不可能满足"，出现在可报/待确认里一定是误判
# 与 screen_positions.RE_HARD_CERT 故意重复实现，不共享，避免同一处 bug 两边一起瞎
HARD_WORDS = [
    "残疾", "一级运动员", "二级运动员", "运动健将", "海船", "渔业船员",
    "法律职业资格", "执业医师", "执业助理医师", "教师资格",
    "执教", "软考", "计算机技术与软件", "注册会计师", "注册建筑师",
    "定向", "三支一扶", "服务基层项目", "大学生村官",
    "退役", "应征入伍", "义务兵役", "退出现役", "服役期满",
    "限应届", "应届毕业生", "中共党员", "博士",
]

# 强制条件词：出现在"可报"里不一定错（本人可能恰好满足），但必须人工核对原文
FORCE_WORDS = ["须", "必须", "限", "具有", "持有", "取得", "要求", "需具备", "具备下列", "应征"]

# 可报行的说明必须能说出"为什么可报"；只说结论不说依据的，一律打回
GOOD_REASONS = ("专业命中", "专业不限", "条件全部满足", "本地户籍", "郊县城区单位")

# 工作经历领域限定的独立判据：与 screen_positions.RE_EXP_NOISE 不同实现，
# 只保留"通用经历"以外的实义词——判可报却挑出领域词，说明又漏了领域限定
EXP_STRIP = re.compile(
    r"[\d零一二三四五六七八九十]+\s*年|以上|以下|工作经历|相关工作|工作|经历|具有|具备|"
    r"累计|连续|从事|基层|人员|的|或|及|、|，|。|；|,|\.|\(|\)|（|）")


def load_rows(path):
    """读所有含『判定』列的清单子表，返回 [(子表名, 行字典)]"""
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    rows = []
    for ws in wb.worksheets:
        head = [str(c) if c is not None else "" for c in next(ws.iter_rows(min_row=1, max_row=1, values_only=True))]
        if "判定" not in head:
            continue
        idx = {h: i for i, h in enumerate(head) if h}
        for r in ws.iter_rows(min_row=2, values_only=True):
            if not r or "单位" not in idx or idx["单位"] >= len(r) or not r[idx["单位"]]:
                continue
            rows.append((ws.title, {h: ("" if r[i] is None else str(r[i])) if i < len(r) else "" for h, i in idx.items()}))
    wb.close()
    return rows


def cond_text(row):
    """只看"其他条件 + 备注"——单位名里的『退役』是机构名，不是报考门槛"""
    text = f"{row.get('其他条件', '')} {row.get('备注', '')}"
    # "无限制""不限"是"没有门槛"的表达，不能当成"限"字强制条件
    return text.replace("无限制", "").replace("不限", "").replace("不要求", "")


def audit(rows):
    critical, warn, inspect = [], [], []

    for sheet, row in rows:
        verdict = row.get("判定", "")
        label = f"{row.get('渠道', '')}｜{row.get('单位', '')}·{row.get('岗位', '')}"
        text = cond_text(row)
        why = row.get("说明", "")

        if verdict not in VERDICTS:
            critical.append(f"{label}｜判定值非法：{verdict!r}")
            continue

        # C1 硬门槛出现却在可报/待确认 → 一定是漏判
        if verdict != "不可报":
            hit = [w for w in HARD_WORDS if w in text]
            if hit:
                critical.append(f"{label}｜条件含硬门槛『{'、'.join(hit)}』，应为不可报，实际判 {verdict}")

        # C2 可报却没写依据 → 无法核对
        if verdict == "可报":
            if not why:
                critical.append(f"{label}｜判可报但『说明』为空，无法核对依据")
            elif not any(k in why for k in GOOD_REASONS):
                critical.append(f"{label}｜判可报但说明未给出正向依据：{why}")

        # C3 判可报，但工作经历限定了领域 → 必须核实本人确有此领域经历
        if verdict == "可报":
            exp = (row.get("工作经历") or "").strip()
            if exp and exp not in ("不限", "无限制", "-", "无"):
                core = re.sub(r"[^\u4e00-\u9fa5]", "", EXP_STRIP.sub("", exp))
                if re.search(r"[\u4e00-\u9fa5]{2,}", core):
                    critical.append(f"{label}｜判可报但工作经历限定在『{core[:12]}』，需先核实本人具备该领域经历")

        # W1 可报但条件里含强制词 → 人工确认真能满足（如"限男性"本人是男性就满足）
        if verdict == "可报":
            hit = [w for w in FORCE_WORDS if w in text]
            if hit:
                warn.append(f"{label}｜判可报，但条件含强制词『{'、'.join(hit)}』，需人工确认本人确实满足：{text[:60]}")

        # W2 待确认却说不清缺什么 → 电话打不通
        if verdict == "待确认" and not re.search(r"确认|核对|自查|需", why):
            warn.append(f"{label}｜判待确认但说明未写明待核实项：{why or '（空）'}")

        # 第二道闸门：把每条可报/待确认的原文摊出来，逼着人眼过一遍
        if verdict in ("可报", "待确认"):
            inspect.append((verdict, row.get("渠道", ""), row.get("单位", ""), row.get("岗位", ""),
                            row.get("其他条件", ""), row.get("备注", ""), why))

    return critical, warn, inspect


def check_counts(path, rows):
    """汇总子表的口径数字必须等于明细行数，防止改完规则忘了同步汇总"""
    issues = []
    try:
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    except Exception:
        return issues
    if "筛选口径与汇总" not in wb.sheetnames:
        wb.close()
        return issues
    ws = wb["筛选口径与汇总"]
    stat, in_table = {}, False
    for r in ws.iter_rows(values_only=True):
        cells = ["" if c is None else str(c) for c in r]
        # 先定位汇总表表头（"岗位总数/可报/待确认"），再往下读，避免把下方"数据来源"表当成汇总
        if "岗位总数" in cells and "可报" in cells:
            in_table = True
            continue
        if not in_table:
            continue
        if not cells[0] or cells[0] in ("筛选口径（改动条件请编辑 references/profile.json 后重跑）",):
            break
        if len(cells) >= 5 and cells[0].isdigit() and cells[1] in ("省考", "事业单位"):
            stat[(cells[0], cells[1])] = {"可报": int(float(cells[3] or 0)), "待确认": int(float(cells[4] or 0))}
    actual = {}
    for _, row in rows:
        k = (row.get("年度", ""), row.get("渠道", ""))
        actual.setdefault(k, {"可报": 0, "待确认": 0})
        if row.get("判定") == "可报":
            actual[k]["可报"] += 1
        elif row.get("判定") == "待确认":
            actual[k]["待确认"] += 1
    for k, v in stat.items():
        a = actual.get(k, {"可报": 0, "待确认": 0})
        if v["可报"] != a["可报"] or v["待确认"] != a["待确认"]:
            issues.append(f"{k[0]} {k[1]}｜汇总写 可报{v['可报']}/待确认{v['待确认']}，明细实为 可报{a['可报']}/待确认{a['待确认']}")
    wb.close()
    return issues


def check_excluded(path, rows):
    """不可报的行必须留档在「已排除岗位」子表——被丢掉的行没人能复核判据有没有误杀"""
    issues = []
    n = sum(1 for _, r in rows if r.get("判定") == "不可报")
    if not n:
        return issues
    try:
        wb = openpyxl.load_workbook(path, read_only=True)
        has = "已排除岗位" in wb.sheetnames
        wb.close()
    except Exception:
        return issues
    if not has:
        issues.append(f"有 {n} 条判不可报，但没有「已排除岗位」子表：误杀无法复核")
    return issues


def check_extra_data(path, rows):
    """报考数据的自洽性：报录比必须与「缴费人数 ÷ 招考人数」对得上。

    这一段判据与 fetch_competition / build_report 的换算互不复用——它们错了正是要在这里露出来。
    人数缺口的检查只报警不改数：留空是允许的（匹配不到），填 0 会被当真数据读走。
    """
    issues, missing = [], []
    for sheet, row in rows:
        if row.get("判定") not in ("可报", "待确认"):
            continue
        label = f"{row.get('渠道', '')}｜{row.get('单位', '')}·{row.get('岗位', '')}"
        pay_txt = str(row.get("报考/缴费人数") or "").strip()
        ratio_txt = str(row.get("报录比") or "").strip()
        score = str(row.get("进面最低分") or "").strip()

        if pay_txt and not re.fullmatch(r"\d+(/\d+)?", pay_txt):
            issues.append(f"{label}｜报考/缴费人数格式异常：{pay_txt!r}（应为“报考/缴费”或单个数字）")
        if not pay_txt:
            missing.append(label)

        if ratio_txt:
            m = re.fullmatch(r"(\d+(?:\.\d+)?):1", ratio_txt)
            if not m:
                issues.append(f"{label}｜报录比格式异常：{ratio_txt!r}")
            else:
                pay = re.sub(r"\D", "", pay_txt.split("/")[-1]) if pay_txt else ""
                head = re.sub(r"\D", "", str(row.get("人数") or ""))
                if pay and head and int(head):
                    calc = int(pay) / int(head)
                    if abs(calc - float(m.group(1))) > 0.15:
                        issues.append(f"{label}｜报录比与人数不符：写 {ratio_txt}，"
                                      f"按缴费 {pay} ÷ 招考 {head} 应为 {calc:.1f}:1")

        if score and not re.fullmatch(r"\d+(\.\d+)?", score):
            issues.append(f"{label}｜进面最低分格式异常：{score!r}")
        elif score and not (0 < float(score) < 200):
            issues.append(f"{label}｜进面最低分超出合理区间（0–200）：{score}")
        if not str(row.get("待遇档位") or "").strip():
            issues.append(f"{label}｜缺「待遇档位」，构建时未套 salary-bands.json")

    if missing:
        total = sum(1 for _, r in rows if r.get("判定") in ("可报", "待确认"))
        pct = len(missing) / max(1, total)
        msg = (f"{len(missing)}/{total} 条可报/待确认岗位没匹配到报考人数（占 {pct:.0%}）："
               f"{missing[0]} 等；交付前需确认是“该岗位无归档”还是“单位名写法差异”")
        # 过半没匹配上，多半是年度/渠道错配或整表抓空，按 CRITICAL 处理
        issues.append(msg if pct > 0.5 else ("WARN", msg))
    # WARN 用元组前缀传出，main 里分拣
    crit = [i for i in issues if not isinstance(i, tuple)]
    warn = [i[1] for i in issues if isinstance(i, tuple)]
    return crit, warn


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--book", required=True, help="build_report.py 产出的清单 xlsx")
    ap.add_argument("--inspect", action="store_true", help="把可报/待确认的原文全部摊出来，供第二道人工闸门逐条读")
    ap.add_argument("--max-inspect", type=int, default=200)
    a = ap.parse_args()

    if not os.path.exists(a.book):
        sys.exit(f"找不到清单文件：{a.book}")

    rows = load_rows(a.book)
    critical, warn, inspect = audit(rows)
    critical += check_counts(a.book, rows)
    warn += check_excluded(a.book, rows)
    crit_extra, warn_extra = check_extra_data(a.book, rows)
    critical += crit_extra
    warn += warn_extra

    counts = {v: sum(1 for _, r in rows if r.get("判定") == v) for v in VERDICTS}
    print(f"审计 {a.book}")
    print(f"明细 {len(rows)} 条：可报 {counts['可报']}｜待确认 {counts['待确认']}｜不可报 {counts['不可报']}")

    if critical:
        print(f"\n✗ CRITICAL {len(critical)} 项（必须回修 judge() 词表后重跑，不得交付）")
        for c in critical:
            print(f"  - {c}")
    else:
        print("\n✓ CRITICAL 0 项：口径层面可交付")

    if warn:
        print(f"\n⚠ WARN {len(warn)} 项（交付前人工确认，不必改代码）")
        for w in warn:
            print(f"  - {w}")

    if a.inspect:
        print(f"\n—— 第二道闸门：请逐条读下列 {len(inspect)} 条『其他条件 / 备注』原文 ——")
        for v, ch, unit, post, other, note, why in inspect[: a.max_inspect]:
            print(f"[{v}] {ch}｜{unit}·{post}")
            print(f"     条件：{other or '（空）'}")
            if note:
                print(f"     备注：{note}")
            print(f"     判定依据：{why}")

    sys.exit(1 if critical else 0)


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:
        sys.stdout.close()
