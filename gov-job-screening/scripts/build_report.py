#!/python3
# -*- coding: utf-8 -*-
"""
把多次 screen_positions.py 的输出合并成一份交付清单：
  * 可报岗位：条件全部满足，可直接考虑报名
  * 待确认岗位：只差一个电话确认（专业归类 / 户籍 / 证书）
  * 汇总：按年度 × 渠道统计，附筛选口径说明

用法：
  python3 build_report.py --inputs ../out/*.xlsx --out ../out/可报岗位清单.xlsx
"""
import argparse, glob, os
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

HEAD = ["年度", "渠道", "判定", "单位", "层级", "岗位", "人数", "考试类别",
        "学历", "学位", "专业要求", "工作经历", "其他条件", "说明", "联系电话"]
WIDTH = [7, 10, 8, 40, 8, 26, 6, 14, 14, 10, 48, 16, 40, 34, 16]
THIN = Side(style="thin", color="D9D9D9")


def load(paths):
    rows = []
    for p in paths:
        wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
        ws = wb.active
        head = [c for c in next(ws.iter_rows(min_row=1, max_row=1, values_only=True))]
        idx = {h: i for i, h in enumerate(head) if h}
        for r in ws.iter_rows(min_row=2, values_only=True):
            if not r or not r[3]:
                continue
            rows.append({h: r[i] if i < len(r) else "" for h, i in idx.items()})
        wb.close()
    return rows


def style(ws, freeze="A2"):
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="3B5BDB")
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for i, w in enumerate(WIDTH, start=1):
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
    a = ap.parse_args()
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
            ws.append([r.get(h, "") for h in HEAD])
        style(ws)
        counts[verdict] = len(sel)

    # 汇总
    ws = wb.create_sheet("筛选口径与汇总")
    ws["A1"] = "编制岗位筛选结果汇总"
    ws["A1"].font = Font(bold=True, size=14)
    ws["A3"] = "按年度 × 渠道统计（条）"
    ws["A3"].font = Font(bold=True)
    ws.append(["年度", "渠道", "岗位总数", "可报", "待确认"])
    for c in ws[4]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="3B5BDB")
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
        "应届：其他条件写“限应届毕业生”的剔除（本人非应届）。",
        "党员：要求中共党员（含预备）的剔除。",
        "定向：服务基层项目、三支一扶、退役士兵、服务期满等定向岗位剔除。",
        "年龄：按公告年度减出生年估算，超过岗位上限（30/35 周岁）的剔除。",
        "工作经历：岗位要求年限高于本人工作年限的剔除。",
        "地域：长海县全部剔除；瓦房店、庄河、普兰店的乡镇/街道剔除，其市直、区直保留并标注“郊县城区单位”。",
        "专业：只比对“本科”段，命中“信息管理与信息系统”或“管理科学与工程类”记为专业命中；命中“计算机类”等相邻类别记为待确认，需电话核实归类。",
        "待确认项不影响报名资格判断，但必须在报名前电话确认，确认不通过即视为不可报。",
    ]
    for n in notes:
        ws.append([n])
    ws.column_dimensions["A"].width = 100
    for row in ws.iter_rows(min_row=5, max_row=ws.max_row):
        row[0].alignment = Alignment(wrap_text=True, vertical="top")

    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    wb.save(a.out)
    print(f"可报 {counts['可报']} 条，待确认 {counts['待确认']} 条 -> {a.out}")


if __name__ == "__main__":
    main()
