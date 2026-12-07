#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""报考人数 / 报录比 / 待遇档位 的回归测试。

覆盖三类容易悄悄错掉的地方：
  1. 报录比换算（除零、整数不该写成 388.0:1）
  2. 匹配键（只抹平排版差异，不许按相似度猜）
  3. 待遇档位归类（党校叫"学校"但不是教师岗）
运行：python3 tests/test_competition.py
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
from build_report import pay_ratio, band_label, norm_key, prepare, load_extra  # noqa: E402
from fetch_competition import table_rows                                   # noqa: E402
from audit_positions import check_extra_data                               # noqa: E402

CFG = json.load(open(os.path.join(HERE, "..", "references", "salary-bands.json"), encoding="utf-8"))
bad = total = 0


def check(name, got, want):
    global bad, total
    total += 1
    ok = got == want
    print(f"{'✅' if ok else '❌'} {name}｜期望 {want!r} 得到 {got!r}")
    bad += 0 if ok else 1


# ---- 报录比 ----
check("报录比 17÷2 保留一位小数", pay_ratio("17", "2"), "8.5:1")
check("报录比 388÷1 不写 .0", pay_ratio("388", "1"), "388:1")
check("报录比 缴费为空→留空", pay_ratio("", "2"), "")
check("报录比 招考人数为 0→留空（不除零）", pay_ratio("10", "0"), "")
check("报录比 人数带单位也能算", pay_ratio("30", "2人"), "15:1")

# ---- 匹配键 ----
check("归一只抹平全半角与空格",
      norm_key("大连市 中山区（一）") == norm_key("大连市中山区(一)"), True)
check("归不一能吃掉序号差异（（一）≠（二））",
      norm_key("岗（一）") == norm_key("岗（二）"), False)

# ---- 待遇档位 ----
check("主城区识别", band_label("大连市沙河口区西安路街道综合事务服务中心", "社会事务", CFG), "主城区")
check("新市区识别", band_label("大连金普新区市场监督管理局", "科员", CFG), "新市区")
check("北部区县识别", band_label("瓦房店市市场监督管理局", "科员", CFG), "北部区县")
check("市直识别", band_label("大连市财政局", "科员", CFG), "市直")
check("看不出区县→未识别", band_label("某省属事业单位", "科员", CFG), "未识别")
check("公安岗叠加执法勤务", band_label("大连市公安局中山分局", "民警", CFG), "主城区·执法勤务")
check("市属医院带专业技术", band_label("大连市中心医院", "医师", CFG), "市直·专业技术")
check("党校叫学校但按综合管理", band_label("中共大连市甘井子区委党校（甘井子行政学校）", "综合事务部", CFG), "主城区")

# ---- 合并：精确命中 / 唯一兜底 / 歧义不猜 ----
def mkrow(unit, post="科员", year="2026", ch="省考", num="2"):
    return {"年度": year, "渠道": ch, "单位": unit, "岗位": post, "人数": num}


ext_rows = [
    {"单位": "大连市财政局", "岗位": "科员", "报考": "30", "过审": "28", "缴费": "17", "进面最低分": "70.5"},
    {"单位": "大连市某中心", "岗位": "综合管理", "报考": "9", "缴费": "6"},
    {"单位": "甲单位", "岗位": "同名岗", "报考": "5", "缴费": "4"},
    {"单位": "乙单位", "岗位": "同名岗", "报考": "7", "缴费": "7"},
]
idx_full, idx_post = {}, {}
for r in ext_rows:
    k = ("2026", "省考", norm_key(r["单位"]), norm_key(r["岗位"]))
    idx_full.setdefault(k, r)
    idx_post.setdefault(k[:2] + (k[3],), []).append(r)

rows = [mkrow("大连市财政局"),                      # 精确
        mkrow("大连市 某中心", "综合管理"),           # 空格差异，精确归一后命中
        mkrow("写法不同的甲单位", "同名岗"),            # 岗位名歧义 → 不填
        mkrow("没人归档的单位", "独有岗")]              # 完全没数据 → 不填
hit = prepare(rows, idx_full, idx_post, CFG)
check("合并命中数（精确+归一，歧义不算）", hit, 2)
check("精确命中人数", rows[0]["报考/缴费人数"], "30/17")
check("精确命中报录比", rows[0]["报录比"], "8.5:1")
check("空格差异也能命中", rows[1]["报考/缴费人数"], "9/6")
check("岗位名歧义不猜", rows[2]["报考/缴费人数"], "")
check("无归档留空", rows[3]["报录比"], "")
check("每行都有待遇档位", all(r["待遇档位"] for r in rows), True)

# ---- 审计：报录比与人数矛盾必须拦 ----
crit, warn = check_extra_data(None, [("可报岗位", {"判定": "可报", "渠道": "省考", "单位": "U", "岗位": "P",
                                                  "人数": "2", "报考/缴费人数": "10/10",
                                                  "报录比": "1:1", "进面最低分": "70",
                                                  "待遇档位": "市直"})])
check("报录比与缴费/人数不符→CRITICAL", len(crit), 1)
crit, warn = check_extra_data(None, [("可报岗位", {"判定": "可报", "渠道": "省考", "单位": "U", "岗位": "P",
                                                  "人数": "2", "报考/缴费人数": "10/10",
                                                  "报录比": "5:1", "进面最低分": "70",
                                                  "待遇档位": "市直"})])
check("报录比自洽→不报警", (len(crit), len(warn)), (0, 0))
crit, warn = check_extra_data(None, [("可报岗位", {"判定": "可报", "渠道": "省考", "单位": "U", "岗位": "P",
                                                  "人数": "1", "报考/缴费人数": "1/1",
                                                  "报录比": "1:1", "进面最低分": "252",
                                                  "待遇档位": "市直"})])
check("进面分 252 超出满分→CRITICAL", len(crit), 1)

def arow(pay="", ratio="", score="", post="P"):
    return ("可报岗位", {"判定": "可报", "渠道": "省考", "单位": "U", "岗位": post, "人数": "1",
                        "报考/缴费人数": pay, "报录比": ratio, "进面最低分": score, "待遇档位": "市直"})

# 少数没匹配上 → 只提醒，不拦截；多数没匹配上 → 说明整表配对失效，按 CRITICAL
crit, warn = check_extra_data(None, [arow("1/1", "1:1"), arow("1/1", "1:1", post="Q"),
                                     arow("1/1", "1:1", post="R"), arow(post="S")])
check("个别行没匹配到人数→只 WARN", (len(crit), len(warn)), (0, 1))
crit, warn = check_extra_data(None, [arow("1/1", "1:1"), arow(post="Q"), arow(post="R"), arow(post="S")])
check("过半没匹配到人数→CRITICAL", len(crit), 1)

# ---- 第三方页面解析 ----
html = b'<tr><td>\xe5\x9c\xb0\xe5\x8c\xba</td><td>U</td></tr><tr><td>\xe5\xa4\xa7\xe8\xbf\x9e</td><td>U</td><td>P</td><td>2</td></tr>'
check("表格行解析", len(table_rows(html)), 2)

print(f"\n共 {total} 例，失败 {bad} 例")
sys.exit(1 if bad else 0)