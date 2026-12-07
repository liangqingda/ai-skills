#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把多次 screen_positions.py 的输出合并成一份交付清单：
  * 可报岗位：条件全部满足，可直接考虑报名
  * 待确认岗位：只差一个电话确认（专业归类 / 户籍 / 证书 / 备注附加条件）
  * 电话核实清单：把待确认项变成能照着打的表，打完回填结论
  * 已排除岗位：不可报的行连理由一起留档，方便复核判据是否误杀
  * 报名入口与时间：每个「年度 × 渠道」的平台、入口页、公告页、报名与笔试时间
  * 跨年对比：同一「岗位类型」在哪些年度出现过，用于判断是否值得长期准备
  * 筛选口径与汇总：按年度 × 渠道统计 + 判定口径 + 数据来源与生成时间

用法：
  python3 build_report.py --inputs ../out/*.xlsx --out ../out/可报岗位清单.xlsx \
      [--entry-json entry.json]
"""
import argparse, glob, json, os, re, sys
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

HEAD = ["年度", "渠道", "判定", "单位", "层级", "岗位", "人数", "开考/面试比例",
        "报考/缴费人数", "报录比", "进面最低分", "待遇档位", "考试类别",
        "学历", "学位", "专业要求", "工作经历", "其他条件", "备注", "说明", "联系电话", "报名入口"]
WIDTH = [7, 10, 8, 40, 8, 26, 6, 13, 15, 10, 11, 14, 14, 14, 10, 46, 16, 40, 30, 34, 16, 46]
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


def resolve_person_name(spec):
    """--person 接受人名/别名/画像文件路径；返回要写进汇总页的考生姓名"""
    if spec and os.path.exists(spec):
        return json.load(open(spec, encoding="utf-8")).get("name", "本人")
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from profile_register import load_index, find_person
    rec, _ = find_person(load_index(), spec)
    return (rec or {}).get("name", "本人")


def resolve_person_profile(spec):
    """--person 对应的画像 dict；解析不到返回空 dict（话术与口径说明退回通用说法）"""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    path = spec if (spec and os.path.exists(spec)) else ""
    if not path:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from profile_register import load_index, find_person
        rec, _ = find_person(load_index(), spec)
        path = os.path.join(root, rec["file"]) if rec and rec.get("file") else ""
    if not path or not os.path.exists(path):
        return {}
    return json.load(open(path, encoding="utf-8"))


def self_intro(prof):
    """电话话术里的专业自述：说清毕业证专业与所属类别，别让对方反问“你什么专业”"""
    majors = prof.get("majors") or []
    if not majors:
        return ""
    cat = (prof.get("major_categories") or [""])[0]
    return f"我本科是{majors[0]}（{cat}）" if cat else f"我本科是{majors[0]}"


# 岗位类型归组：按“单位名 + 岗位名”匹配，从上到下第一条命中即归类。
# 单位名比岗位名稳定（科室名年年换），所以先看单位；只有单位看不出来时才靠岗位名兜底。
TYPE_RULES = [
    ("大数据/信息中心", r"大数据|信息中心|数据中心|信息化|数据业务"),
    ("街道综合事务", r"街道综合事务服务中心|街道办事处|街道办|街道"),
    ("退役军人服务", r"退役军人|军队离休退休|军休|军供"),
    ("医疗卫生", r"人民医院|医院|疾病预防控制|卫生监督|卫生健康|卫生院|医疗|疾控"),
    ("人社与就业服务", r"人力资源和社会保障|就业和人才|社会保险|社保"),
    ("住房公积金", r"住房公积金"),
    ("住建与不动产", r"住房和城市建设|住房城市建设|住房城乡建设|城市更新|工程质量|土地储备|不动产登记|住建局|住房保障"),
    ("信访与政务热线", r"信访|12345"),
    ("宣传文化体育", r"新闻传媒|文化旅游|体育事业|图书馆|博物馆|文化馆|融媒体|广电"),
    ("统计信用与公证", r"统计普查|信用中心|公证处|统计"),
    ("财政税务与审计", r"财政|税务|审计"),
    ("海洋渔业与农业", r"海洋发展|海洋与渔业|现代农业生产|农业农村|渔业"),
    ("党校与档案", r"党校|档案馆|党史"),
    ("残联与群团", r"残疾人|青少年发展|总工会|工会|妇联|科协|科技馆|共青团"),
    ("科技服务", r"科技发展服务中心|科技创新|科技局|科技成果"),
    ("教育系统", r"学校|教育局|学院|幼儿园|教师"),
    ("机关综合管理", r"局|委员会|管委会|办公室|政府|区委|县委|宣传部|组织部"),
]


def position_type(unit: str, post: str) -> str:
    text = f"{unit} {post}"
    for name, pat in TYPE_RULES:
        if re.search(pat, text):
            return name
    return "其他"


def build_type_sheet(wb, rows):
    """跨年对比：按“岗位类型 × 渠道”统计各年度条数，回答“哪类岗位每年都出”"""
    years = sorted({str(r.get("年度")) for r in rows})
    # 单年度不能叫"跨年对比"，也没法判断"每年都招"；标题与提示都要跟着年数变
    multi_year = len(years) > 1
    ws = wb.create_sheet("跨年对比" if multi_year else "岗位类型分布")
    head = ["岗位类型", "渠道"] + years + ["合计", "出现年度", "代表岗位（最多2条）", "提示"]
    ws.append(head)

    agg = {}
    for r in rows:
        if r.get("判定") not in ("可报", "待确认"):
            continue
        t = position_type(str(r.get("单位", "")), str(r.get("岗位", "")))
        k = (t, str(r.get("渠道", "")))
        a = agg.setdefault(k, {"years": {}, "samples": []})
        y = str(r.get("年度"))
        a["years"][y] = a["years"].get(y, 0) + 1
        if len(a["samples"]) < 2:
            a["samples"].append(f"{r.get('单位')}·{r.get('岗位')}")

    for (t, ch), a in sorted(agg.items(), key=lambda kv: (-sum(kv[1]["years"].values()), kv[0][0])):
        counts = [a["years"].get(y, 0) for y in years]
        total = sum(counts)
        hit_years = [y for y in years if a["years"].get(y)]
        span = len(hit_years)
        if not multi_year:
            hint = "单年度数据：条数多说明该类岗今年集中放量，不代表明年还在" if total >= 3 else "单年度偶发，别押注"
        elif span > 1:
            hint = "每年都招，重点准备这一类"
        elif span == 1 and total >= 3:
            hint = "只出现过一年但同类型岗位多，按类型准备"
        else:
            hint = "偶发，别押注"
        ws.append([t, ch] + counts + [total, "、".join(hit_years), "；".join(a["samples"]), hint])

    style_table(ws, [18, 10] + [8] * len(years) + [8, 14, 70, 30])
    ws.freeze_panes = "C2"
    return ws



PHONE_HEAD = ["优先级", "年度", "渠道", "单位", "岗位", "人数", "开考/面试比例", "报考/缴费人数",
              "报录比", "待核实项", "开口第一句", "联系人", "电话", "追问三句（每条都问）",
              "核实结果（回填）", "结论（回填）"]
ASK_FOLLOWUP = ("①初审看毕业证上的专业名，还是看专业目录里的归类？"
                "②岗位专业写的是具体专业名（不是“类”），我这个专业能不能放宽认定？"
                "③其他条件里的经历/证书，报名时就必须有，还是可以入职前取得？")


def phone_question(items: str, intro: str = "") -> str:
    """按待核实项生成开口话术：问什么由这一行缺什么决定，不给泛泛的一句。

    `intro` 是考生本人的专业自述（如“我本科是金融学（金融学类）”），由画像给出；
    话术里不能写死某个专业，否则换个人筛出来的电话清单还是别人那套台词。
    """
    me = intro or "我本科专业与岗位要求不完全一致"
    qs = []
    # 专业口径要照这一行的原文说，不能写死“计算机类”：相邻专业类岗可能写的是数学类/电子信息类
    m = (re.search(r"专业写“([^”]+)”", items)
         or re.search(r"相邻专业类岗（([^）]+)）", items)
         or re.search(r"专业写的是“([^”]+)”", items)
         or re.search(r"([\u4e00-\u9fa5]{2,10}类)岗", items))
    if m:
        qs.append(f"{me}，岗位专业要求是“{m.group(1)}”相关，我的专业能否通过资格初审？")
    elif re.search(r"专业归类", items):
        qs.append(f"{me}，岗位专业要求与我的专业归类不一致，我的专业能否通过资格初审？")
    if re.search(r"相关工作经历", items):
        qs.append("岗位要求“2年及以上相关工作经历”，我在企业的工作经历算不算“相关”？")
    if re.search(r"备注", items):
        qs.append("岗位备注里的附加要求（见待核实项），是硬性条件还是建议？")
    if re.search(r"证书|资格", items):
        qs.append("要求的证书是报名时必须已有，还是入职前取得即可？")
    return "；".join(qs) or "按“待核实项”逐条确认"


def build_phone_sheet(wb, rows, intro: str = ""):
    """电话核实清单：把待确认项变成能照着打的表，打完直接回填结论"""
    sel = [r for r in rows if r.get("判定") == "待确认"]
    ws = wb.create_sheet("电话核实清单")
    ws.append(PHONE_HEAD)
    if not sel:
        ws.append(["—", "—", "—", "—", "暂无待确认岗位", "", "", "", "", "", "", "", "", "", "", ""])
        style_table(ws, [8, 7, 10, 34, 24, 6, 12, 14, 10, 40, 50, 14, 18, 46, 30, 12])
        return ws

    latest = max(str(r.get("年度")) for r in sel)

    def prio(r):
        y, ch = str(r.get("年度")), r.get("渠道", "")
        if y == latest and ch == "省考":
            return 1
        if y == latest:
            return 2
        return 3

    sel.sort(key=lambda r: (prio(r), -int(r.get("人数") or 0), str(r.get("单位"))))

    for r in sel:
        contact = str(r.get("联系电话") or "").replace("|", "\n")
        parts = [p.strip() for p in re.split(r"[\n｜]", contact) if p.strip()]
        name = parts[0] if parts else "（岗位表未给）"
        phone = next((p for p in parts[1:] if re.search(r"\d{3,}", p)), "（岗位表未给）")
        # 省考岗位表本来就没有联系电话列，写"未给"等于交一张打不通的表
        if phone == "（岗位表未给）" and r.get("渠道") == "省考":
            name = "招录单位人事科"
            phone = "省考表不含电话：拨招录单位人事科，或用公告里的咨询电话"
        items = str(r.get("说明") or "")
        ws.append(["P" + str(prio(r)), str(r.get("年度")), r.get("渠道", ""), r.get("单位", ""),
                   r.get("岗位", ""), r.get("人数", ""), r.get("开考/面试比例", ""),
                   r.get("报考/缴费人数", ""), r.get("报录比", ""), items,
                   phone_question(items, intro), name, phone, ASK_FOLLOWUP, "", ""])

    style_table(ws, [8, 7, 10, 34, 24, 6, 12, 14, 10, 40, 50, 14, 18, 46, 30, 12])
    ws.freeze_panes = "D2"
    return ws


EXCLUDE_HEAD = ["年度", "渠道", "单位", "岗位", "人数", "排除原因",
                "专业要求", "工作经历", "其他条件", "备注", "来源文件"]


def build_excluded_sheet(wb, rows, limit=5000):
    """已排除岗位：不可报的行不再直接丢弃，连理由一起留档。

    为什么要留：判据一定有误杀，行被丢掉就没人能发现"这条其实能报"。留着这页，
    用户自己扫一眼理由就能挑出可疑行；也方便每年对比"今年被什么条件挡掉最多"。
    """
    sel = [r for r in rows if r.get("判定") == "不可报"]
    ws = wb.create_sheet("已排除岗位")
    ws.append(EXCLUDE_HEAD)
    if not sel:
        ws.append(["—", "—", "—", "—", "—", "本次无被排除岗位", "", "", "", "", ""])
        style_table(ws, [8, 10, 38, 24, 6, 44, 44, 16, 40, 30, 26])
        return ws

    reason_order = ["应届", "定向", "党员", "研究生", "博士", "硕士", "年龄", "户籍", "工作经历",
                    "教师资格", "法律职业资格", "远郊", "长海", "乡镇", "学历", "学位", "专业不符"]
    def rank(r):
        why = str(r.get("说明", ""))
        for i, k in enumerate(reason_order):
            if k in why:
                return i
        return len(reason_order)

    sel.sort(key=lambda r: (str(r.get("年度")), r.get("渠道", ""), rank(r), str(r.get("单位"))))
    for r in sel[:limit]:
        ws.append([r.get("年度", ""), r.get("渠道", ""), r.get("单位", ""), r.get("岗位", ""),
                   r.get("人数", ""), r.get("说明", ""), r.get("专业要求", ""),
                   r.get("工作经历", ""), r.get("其他条件", ""), r.get("备注", ""),
                   r.get("来源文件", "")])
    if len(sel) > limit:
        ws.append(["…", "", f"另有 {len(sel) - limit} 条未列出（单页上限 {limit} 行）",
                   "", "", "", "", "", "", "", ""])

    style_table(ws, [8, 10, 38, 24, 6, 44, 44, 16, 40, 30, 26], freeze="D2")
    return ws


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


def norm_key(s):
    """匹配键归一：只抹平全半角括号与空白，不做同义改写。

    “（一）”和“（二）”是两个岗位，不能被归一掉；单位名里的空格差异要抹平，
    否则官方表与第三方表之间会凭空错配。
    """
    if s is None:
        return ""
    s = str(s).replace("\u00a0", " ").replace("\u3000", " ")
    s = s.replace("（", "(").replace("）", ")").replace("：", ":")
    return re.sub(r"\s+", "", s)


def load_extra(paths):
    """读 fetch_competition.py 产出的报考情况 JSON，建两套索引。

    官方岗位表里没有岗位代码，匹配键只能是「单位 + 岗位」。先按四项精确匹配；
    精确不中时退到「年度+渠道+岗位名」唯一命中——岗位名在同一个市里重名极少，
    命中不了就留空，绝不按相似度猜一个。
    """
    idx_full, idx_post, metas = {}, {}, []
    for p in paths:
        if not os.path.exists(p):
            print(f"⚠ 报考数据文件不存在，已跳过：{p}", file=sys.stderr)
            continue
        d = json.load(open(p, encoding="utf-8"))
        m = d.get("meta", {})
        for r in d.get("rows", []):
            k_full = (str(m.get("year")), m.get("channel"), norm_key(r.get("单位")), norm_key(r.get("岗位")))
            idx_full.setdefault(k_full, r)
            idx_post.setdefault(k_full[:2] + (norm_key(r.get("岗位")),), []).append(r)
        metas.append(m)
    return idx_full, idx_post, metas


def pay_ratio(pay, headcount):
    """报录比 = 缴费人数 ÷ 招考人数；人数取岗位表当年数（可能已按调减公告改过）"""
    p = re.sub(r"\D", "", str(pay or ""))
    n = re.sub(r"\D", "", str(headcount or ""))
    if not p or not n or int(n) == 0:
        return ""
    v = f"{int(p) / int(n):.1f}".rstrip("0").rstrip(".")
    return f"{v}:1"


def band_label(unit, post, cfg):
    """待遇档位：单位/岗位名里能看出区县就按区县，看不出来按市直/未识别。

    只给档位不给金额——逐岗位工资金额在任何官方数据里都不存在，填一个数就是编。
    """
    text = f"{unit}{post}"
    band = None
    for name in ("主城区", "新市区", "北部区县"):
        if any(k in text for k in (cfg.get("band_rules", {}).get(name) or [])):
            band = name
            break
    if band is None:
        band = "市直" if str(unit).startswith(cfg.get("city", "大连")) or "市直" in str(unit) else "未识别"
    kind = "综合管理"
    if re.search(r"党校|行政学校|社会主义学校", text):
        kind = "综合管理"            # 名字里有“学校”，但岗位是党务/行政，不按职称走
    elif re.search(r"公安|警察|监狱|戒毒|法院|检察院|司法", text):
        kind = "执法勤务"
    elif re.search(r"医院|卫生院|疾控|学校|教师|医师|护士|学院", text):
        kind = "专业技术"
    return band if kind == "综合管理" else f"{band}·{kind}"


def prepare(rows, idx_full, idx_post, cfg):
    """把报考情况合并到明细行，并生成衍生列；返回匹配命中数"""
    hit = 0
    for r in rows:
        r["开考/面试比例"] = r.get("开考/面试比例") or r.get("竞争度", "")
        key = (str(r.get("年度")), r.get("渠道", ""), norm_key(r.get("单位")), norm_key(r.get("岗位")))
        ext = idx_full.get(key)
        if not ext:
            cand = idx_post.get(key[:2] + (key[3],))
            ext = cand[0] if cand and len(cand) == 1 else None
        r["报考/缴费人数"] = r["报录比"] = r["进面最低分"] = ""
        r["_hit"] = bool(ext)
        if ext:
            hit += 1
            r["报考/缴费人数"] = "/".join(
                x for x in (str(ext.get("报考") or "").strip(), str(ext.get("缴费") or "").strip()) if x)
            r["报录比"] = pay_ratio(ext.get("缴费"), r.get("人数"))
            r["进面最低分"] = str(ext.get("进面最低分") or "")
            r["岗位代码"] = str(ext.get("岗位代码") or "")
        r["待遇档位"] = band_label(r.get("单位", ""), r.get("岗位", ""), cfg)
    return hit


def build_salary_sheet(wb, cfg):
    """待遇参考口径：档位 × 渠道给区间，并把“这是估算”写在表头第一行"""
    ws = wb.create_sheet("待遇参考口径")
    ws["A1"] = f"待遇参考口径（{cfg.get('city', '')}，估算，非官方公布数据）"
    ws["A1"].font = Font(bold=True, size=13)
    ws["A2"] = "官方岗位表与公告都不登逐岗位工资；本表按地区档 × 渠道给区间，只用于横向比较。"
    ws["A2"].font = Font(color="B00020")
    ws.append([])
    ws.append(["地区档", "渠道", "月度到手（元）", "年度到手（估算）", "修正项", "说明"])
    for c in ws[ws.max_row]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = HDR
    for band, per in (cfg.get("bands") or {}).items():
        for ch, chn in (("公务员", "省考（含参公）"), ("事业编", "事业单位")):
            v = per.get(ch) or {}
            ws.append([band, chn, v.get("月到手", ""), v.get("年到手", ""), "", v.get("note", "")])
    for name, v in (cfg.get("post_adjust") or {}).items():
        ws.append([f"（{name}）", "上述两者均可", f"+{v.get('add_month')}", "—", "在左侧区间上叠加",
                   v.get("note", "")])
    ws.append([])
    ws.append(["口径与免责"])
    ws.cell(row=ws.max_row, column=1).font = Font(bold=True)
    for line in (cfg.get("disclaimer") or []):
        ws.append([line])
    style_table(ws, [16, 18, 18, 18, 18, 70])
    ws.freeze_panes = "A5"
    return ws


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
    ap.add_argument("--person", default="我", help="考生姓名/别名/画像文件路径，写入汇总页并用于命名")
    ap.add_argument("--extra", nargs="*", default=[],
                    help="fetch_competition.py 产出的报考情况 JSON（可多个，按年度×渠道自动配对）")
    ap.add_argument("--salary-ref", default=None, help="待遇参考口径 JSON，默认 references/salary-bands.json")
    a = ap.parse_args()
    _load_entry_json(a.entry_json)
    person_name = resolve_person_name(a.person)
    prof = resolve_person_profile(a.person)
    paths = [p for pat in a.inputs for p in (glob.glob(pat) or [pat])]
    rows = load(paths)

    ref = a.salary_ref or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                       "references", "salary-bands.json")
    salary_cfg = json.load(open(ref, encoding="utf-8")) if os.path.exists(ref) else {}
    extras = [p for pat in a.extra for p in (glob.glob(pat) or [pat])]
    idx_full, idx_post, extra_metas = load_extra(extras)
    hit = prepare(rows, idx_full, idx_post, salary_cfg) if salary_cfg else 0
    if extras:
        print(f"报考数据匹配：{hit}/{len(rows)} 条命中（未命中的行不填人数，不按相似度猜）")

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

    # 电话核实清单：待确认项按优先级排好，配上联系人与话术，打完回填
    build_phone_sheet(wb, rows, self_intro(prof))

    # 已排除岗位：不可报的行连理由一起留档，判错了用户能自己挑出来
    build_excluded_sheet(wb, rows)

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

    # 待遇参考口径：档位 × 渠道的区间表，配合清单里的「待遇档位」列看
    if salary_cfg:
        build_salary_sheet(wb, salary_cfg)

    # 跨年对比：按「岗位类型 × 渠道」统计，回答“哪类岗位每年都出”
    build_type_sheet(wb, rows)

    # 汇总
    ws = wb.create_sheet("筛选口径与汇总")
    ws["A1"] = "编制岗位筛选结果汇总"
    ws["A1"].font = Font(bold=True, size=14)
    ws["A2"] = f"考生：{person_name}"
    ws["A2"].font = Font(bold=True)
    ws["A3"] = "按年度 × 渠道统计（条）"
    ws["A3"].font = Font(bold=True)
    ws.append(["年度", "渠道", "岗位总数", "可报", "待确认", "不可报"])
    for c in ws[4]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = HDR
    agg = {}
    for r in rows:
        k = (str(r.get("年度")), r.get("渠道", ""))
        agg.setdefault(k, {"可报": 0, "待确认": 0, "不可报": 0, "总数": 0})
        v = r.get("判定", "待确认")
        agg[k][v] = agg[k].get(v, 0) + 1
        agg[k]["总数"] += 1
    for k in sorted(agg):
        ws.append([k[0], k[1], agg[k]["总数"], agg[k]["可报"], agg[k]["待确认"], agg[k]["不可报"]])

    ws.append([])
    ws.append(["筛选口径（改动条件请编辑 references/profile.json 后重跑）"])
    ws.cell(row=ws.max_row, column=1).font = Font(bold=True)
    notes = [
        "学历/学位：本科及以上、学士及以上可报；要求研究生或硕士学位的剔除。",
        "应届：其他条件、备注写“限应届毕业生”的剔除（画像按非应届处理）。",
        "党员：要求中共党员（含预备）的剔除。",
        "定向：服务基层项目、三支一扶、退役士兵、服务期满等定向岗位剔除。",
        "年龄：按报名期基准日（默认当年 2 月 1 日）算实岁，超过岗位上限（30/35 周岁）的剔除。",
        "户籍：按画像户籍与岗位要求逐级（省/市/区县）比对；“本市/本地”指目标城市（target_region），不是画像户籍所在市。",
        "工作经历：岗位要求年限高于本人工作年限的剔除。",
        "地域：长海、庄河、瓦房店、长兴岛、普兰店、金普/金州按整区县剔除（含市直区直，不再区分城区与乡镇）；旅顺口区保留。未配置排除名单的画像退回原口径：仅剔除郊县乡镇/街道。",
        "专业：只比对“本科”段并去掉括号补充说明；画像的专业全称与所属类别命中即记可报；画像配置的存疑写法（"
        + "、".join(prof.get("pending_major_keywords") or ["未配置"])
        + "）只在事业编记待确认，省考按公布的专业目录硬判。",
        "备注：备注列已并入判定，出现驻岛/值班/出差/体能/视力等附加要求的记为待确认并提示。",
        "开考/面试比例：岗位表原文的开考比例与面试比例（如 1:3），只说明“招几人、进面几人”，不是竞争激烈程度。",
        "报考/缴费人数：该岗位当年实际报考与缴费人数。事业单位取自官方《职位报考情况》最终版；省考官方报名期结束即停更、不留档，取自第三方职位库归档。未命中的行留空，不按相似度猜。",
        "报录比：缴费人数 ÷ 招考人数（用岗位表当年人数，已含调减公告的修正）。",
        "进面最低分：该岗位最后一名进面者的笔试总分，仅省考可从职位库归档取到；事业编无逐岗位分数归档。",
        "待遇档位：只给「地区档·岗位类别」，金额看「待遇参考口径」子表。任何官方数据都不登逐岗位工资，逐岗位填金额就是编。",
        "年度说明：表中的岗位来自实际发布年度的岗位表；下一年度公告通常在 1 月中下旬发布，公告前用本表做岗位类型预测，公告后必须用新表重跑。",
        "待确认项用 ①②③ 编号，逐条电话核实；确认不通过即视为不可报。",
        "覆盖范围：压缩包内全部岗位表都读，按“单位/层级含目标城市”逐行过滤——省考按系统拆表（省直、公安、法院、检察院、监狱戒毒），只按文件名过滤会整表漏掉。",
        "已排除岗位：不可报的行连理由一起列在「已排除岗位」子表，判据误杀可以自己挑出来；理由里的关键词就是撞的那一条。",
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

    # 报考数据来源：人数是可复核的，就必须写清出处、抓取时间与命中率
    if extras:
        ws.append([])
        ws.append(["报考数据来源与命中率"])
        ws.cell(row=ws.max_row, column=1).font = Font(bold=True)
        ws.append(["年度", "渠道", "地区", "岗位数", "数据来源", "抓取时间", "命中/应匹配", "来源地址"])
        for c in ws[ws.max_row]:
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = HDR
        for m in extra_metas:
            k = (str(m.get("year")), m.get("channel"))
            total = sum(1 for r in rows if (str(r.get("年度")), r.get("渠道", "")) == k)
            got = sum(1 for r in rows if (str(r.get("年度")), r.get("渠道", "")) == k and r.get("_hit"))
            ws.append([k[0], k[1], m.get("region"), m.get("rows"), m.get("source"),
                       m.get("fetched_at"), f"{got}/{total}", m.get("url")])
        ws.append(["未命中的行说明：单位名或岗位名在两张表里写法不同（缩写、括号增减）。"
                   "核对方法：拿「岗位代码」回官方报考表里搜；不要用相似度硬配。"])

    for row in ws.iter_rows(min_row=5, max_row=ws.max_row):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")

    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    wb.save(a.out)
    years = sorted({str(r.get("年度")) for r in rows})
    year_range = f"{years[0]}-{years[-1]}" if len(years) > 1 else years[0]
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from ownership import delivery_title
    print(f"可报 {counts['可报']} 条，待确认 {counts['待确认']} 条 -> {a.out}")
    print(f"建议交付名：{delivery_title(person_name, year_range)}")


if __name__ == "__main__":
    main()
