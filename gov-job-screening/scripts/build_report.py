#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把多次 screen_positions.py 的输出合并成一份交付清单：
  * 可报岗位：条件全部满足，可直接考虑报名
  * 待确认岗位：只差一个电话确认（专业归类 / 户籍 / 证书 / 备注附加条件）
  * 报名入口与时间：每个「年度 × 渠道」的平台、入口页、公告页、报名与笔试时间
  * 跨年对比：同一「单位+岗位」在哪些年度出现过，用于判断岗位是否稳定
  * 筛选口径与汇总：按年度 × 渠道统计 + 判定口径 + 数据来源与生成时间

用法：
  python3 build_report.py --inputs ../out/*.xlsx --out ../out/可报岗位清单.xlsx \
      [--entry-json entry.json]
"""
import argparse, glob, json, os
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

HEAD = ["年度", "渠道", "判定", "单位", "层级", "岗位", "人数", "竞争度", "考试类别",
        "学历", "学位", "专业要求", "工作经历", "其他条件", "备注", "说明", "联系电话", "报名入口"]
WIDTH = [7, 10, 8, 40, 8, 26, 6, 14, 14, 14, 10, 46, 16, 40, 30, 34, 16, 46]
THIN = Side(style="thin", color="D9D9D9")
HDR = PatternFill("solid", fgColor="3B5BDB")

# 报名入口以公告为准：平台与栏目地址稳定，具体报名系统 examid 每年变，故只给入口页
DEFAULT_ENTRY = {
    "平台": "辽宁人事考试网·网上报名",
    "入口": "https://www.lnrsks.com/html/wangshangbaoming/",
    "公告": "https://www.lnrsks.com/",
    "报名": "见当年公告",
    "笔试": "见当年公告",
    "系统": "见当年公告（examid 每年不同）",
    "备注": "报名窗口仅 5–7 天，初审 24 小时出结果；最后一天 12:00 后未通过不能改报",
}
CHANNEL_META = {
    ("2025", "省考"): dict(DEFAULT_ENTRY, **{
        "公告": "https://lnrsks.com/html/kaoshidongtai/gwy_zhaokaogonggao/5984.html"}),
    ("2025", "事业单位"): dict(DEFAULT_ENTRY, **{
        "公告": "https://www.lnrsks.com/html/sydw_zhaopinggao/6070.html"}),
    ("2026", "省考"): dict(DEFAULT_ENTRY, **{
        "公告": "https://www.lnrsks.com/html/gwy_zhaokaogonggao/6991.html",
        "报名": "2026-01-30 至 2026-02-03",
        "笔试": "2026-03-14 至 2026-03-15"}),
    ("2026", "事业单位"): dict(DEFAULT_ENTRY, **{
        "公告": "https://www.lnrsks.com/html/sydw_zhaopingonggao/7048.html",
        "报名": "2026-02-06 09:00 至 2026-02-12 12:00",
        "笔试": "2026-03-28（A类）/ 2026-03-29（其他类）"}),
}


def _load_entry_json(path):
    """外部传入的实际入口信息，覆盖 CHANNEL_META（如从公告正文提取的 examid 链接）"""
    if not path or not os.path.exists(path):
        return
    data = json.load(open(path, encoding="utf-8"))
    for k, v in data.items():
        year, channel = k.split("|") if "|" in k else (k[:4], k[4:])
        CHANNEL_META[(str(year), channel)] = dict(CHANNEL_META.get((str(year), channel), DEFAULT_ENTRY), **v)


def entry_of(row):
    m = CHANNEL_META.get((str(row.get("年度")), row.get("渠道")), DEFAULT_ENTRY)
    return f"{m['平台']}｜{m['入口']}"


def load(paths):
    rows = []
    for p in paths:
        wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
        ws = wb.active
        head = [c for c in next(ws.iter_rows(min_row=1, max_row=1, values_only=True))]
        idx = {h: i for i, h in enumerate(head) if h}
        unit_i = idx.get("单位", 3)
        for r in ws.iter_rows(min_row=2, values_only=True):
            if not r or len(r) <= unit_i or not r[unit_i]:
                continue
            rows.append({h: r[i] if i < len(r) else "" for h, i in idx.items()})
        wb.close()
    return rows


def style_table(ws, widths, freeze="A2"):
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = HDR
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(vertical="top", wrap_text=True)
            c.border = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
    ws.freeze_panes = freeze


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--inputs", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--entry-json", default=None)
    a = ap.parse_args()
    _load_entry_json(a.entry_json)
    paths = [p for pat in a.inputs for p in (glob.glob(pat) or [pat])]
    rows = load(paths)

    wb = openpyxl.Workbook()
    wb.active.title = "可报岗位"
    counts = {}
    targets = {"可报": wb["可报岗位"], "待确认": wb.create_sheet("待确认岗位")}
    for verdict, ws in targets.items():
        sel = [r for r in rows if r.get("判定") == verdict]
        sel.sort(key=lambda r: (str(r.get("年度")), r.get("渠道", ""), r.get("单位", "")))
        ws.append(HEAD)
        for r in sel:
            ws.append([entry_of(r) if h == "报名入口" else r.get(h, "") for h in HEAD])
        style_table(ws, WIDTH)
        counts[verdict] = len(sel)

    # 报名入口与时间（按 年度 × 渠道）
    ws = wb.create_sheet("报名入口与时间")
    ws.append(["年度", "渠道", "报名平台", "报名入口（栏目页）", "报名系统", "公告页",
               "报名时间", "笔试时间", "备注"])
    seen = sorted({(str(r.get("年度")), r.get("渠道", "")) for r in rows})
    for k in seen:
        m = CHANNEL_META.get(k, DEFAULT_ENTRY)
        ws.append([k[0], k[1], m["平台"], m["入口"], m["系统"], m["公告"],
                   m["报名"], m["笔试"], m["备注"]])
    style_table(ws, [8, 10, 26, 50, 40, 50, 34, 34, 46])

    # 跨年对比：同一「单位+岗位」在哪些年度出现过
    ws = wb.create_sheet("跨年对比")
    ws.append(["单位", "岗位", "渠道", "出现年度", "状态", "提示"])
    pair = {}
    for r in rows:
        if r.get("判定") not in ("可报", "待确认"):
            continue
        key = (r.get("单位", ""), r.get("岗位", ""), r.get("渠道", ""))
        pair.setdefault(key, {"years": set(), "latest": ""})
        pair[key]["years"].add(str(r.get("年度")))
        pair[key]["latest"] = str(r.get("年度")) if str(r.get("年度")) > pair[key]["latest"] else pair[key]["latest"]
    for (unit, post, ch), v in sorted(pair.items(), key=lambda kv: (-len(kv[1]["years"]), kv[0][0])):
        ys = sorted(v["years"])
        span = 2 if len(ys) > 1 else 1
        status = "两年都有" if len(ys) > 1 else f"仅{ys[0]}"
        hint = "岗位类型稳定，值得重点准备" if len(ys) > 1 else "只出现过一次，别押注，按岗位类型准备"
        ws.append([unit, post, ch, "、".join(ys), status, hint])
    style_table(ws, [40, 28, 10, 14, 12, 44])

    # 汇总
    ws = wb.create_sheet("筛选口径与汇总")
    ws["A1"] = "编制岗位筛选结果汇总"
    ws["A1"].font = Font(bold=True, size=14)
    ws["A3"] = "按年度 × 渠道统计（条）"
    ws["A3"].font = Font(bold=True)
    ws.append(["年度", "渠道", "岗位总数", "可报", "待确认"])
    for c in ws[4]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = HDR
    agg = {}
    for r in rows:
        k = (str(r.get("年度")), r.get("渠道", ""))
        agg.setdefault(k, {"可报": 0, "待确认": 0, "总数": 0})
        v = r.get("判定", "待确认")
        agg[k][v] = agg[k].get(v, 0) + 1
        agg[k]["总数"] += 1
    for k in sorted(agg):
        ws.append([k[0], k[1], agg[k]["总数"], agg[k]["可报"], agg[k]["待确认"]])

    ws.append([])
    ws.append(["筛选口径（改动条件请编辑 references/profile.json 后重跑）"])
    ws.cell(row=ws.max_row, column=1).font = Font(bold=True)
    notes = [
        "学历/学位：本科及以上、学士及以上可报；要求研究生或硕士学位的剔除。",
        "应届：其他条件、备注写“限应届毕业生”的剔除（本人非应届）。",
        "党员：要求中共党员（含预备）的剔除。",
        "定向：服务基层项目、三支一扶、退役士兵、服务期满等定向岗位剔除。",
        "年龄：按报名期基准日（默认当年 2 月 1 日）算实岁，超过岗位上限（30/35 周岁）的剔除。",
        "户籍：限大连/辽宁/本地户籍记为可报；限长海等特定区县户籍的剔除。",
        "工作经历：岗位要求年限高于本人工作年限的剔除。",
        "地域：长海县全部剔除；瓦房店、庄河、普兰店的乡镇/街道剔除，其市直、区直保留并标注“郊县城区单位”。",
        "专业：只比对“本科”段并去掉括号补充说明；“信息管理与信息系统”“管理科学与工程类/管理科学与工程”记为命中，“计算机类”等相邻类别记为待确认。",
        "备注：备注列已并入判定，出现驻岛/值班/出差/体能/视力等附加要求的记为待确认并提示。",
        "竞争度：展示岗位表原有的面试比例/开考比例，用于判断“招几人、进面几人”。",
        "待确认项用 ①②③ 编号，逐条电话核实；确认不通过即视为不可报。",
    ]
    for n in notes:
        ws.append([n])
    ws.column_dimensions["A"].width = 110

    # 数据来源与生成时间
    ws.append([])
    ws.append(["数据来源与生成时间（可复现性记录）"])
    ws.cell(row=ws.max_row, column=1).font = Font(bold=True)
    ws.append(["年度", "渠道", "解析条数", "年龄基准日", "生成时间", "来源文件"])
    for c in ws[ws.max_row]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = HDR
    metas = []
    for p in paths:
        mp = os.path.splitext(p)[0] + ".meta.json"
        if os.path.exists(mp):
            metas.append(json.load(open(mp, encoding="utf-8")))
    for m in sorted(metas, key=lambda x: (str(x.get("year")), x.get("channel", ""))):
        srcs = "；".join(os.path.basename(s["path"]) for s in m.get("sources", []))
        ws.append([m.get("year"), m.get("channel"), m.get("parsed"), m.get("as_of"),
                   m.get("generated_at"), srcs])
    if not metas:
        ws.append(["—", "—", "—", "—", "—", "输入缺少 .meta.json（用 screen_positions.py 生成的会自动带）"])

    for row in ws.iter_rows(min_row=5, max_row=ws.max_row):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")

    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    wb.save(a.out)
    print(f"可报 {counts['可报']} 条，待确认 {counts['待确认']} 条 -> {a.out}")


if __name__ == "__main__":
    main()
