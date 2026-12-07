#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
编制岗位筛选器：把辽宁人事考试网的官方岗位表（省考 / 事业单位联考）压缩包或已解压的
表格文件，按一份"考生画像"筛出可报 / 待确认 / 不可报的岗位。

用法：
  python3 screen_positions.py --source <zip或xlsx或xls> [--source ...] \
      --profile ../references/profile.json --year 2026 --channel 省考 \
      --out ../out/岗位筛选.xlsx

设计要点：
  * 省考岗位表为 .xls（xlrd 读取），事业编岗位表为 .xlsx（openpyxl 读取）
  * ZIP 内中文文件名常为 cp437 乱码，需 encode('cp437').decode('gbk') 修正
  * 表头位置、列序在各年度不一致：按表头文字定位"专业"列，其余列用相对偏移
  * 专业匹配只做"命中/不命中/待确认"三态，不替用户做最终判断
"""
import argparse, datetime, json, os, re, sys, tempfile, zipfile, io

# ---- 判定关键词集中在此，人工维护只改这里 ----
KW_SCHOOL_TEACHER = ("教师资格",)                       # 教师岗硬门槛
# 大连的区县名单（长的排前面，避免“金普新区”被“金州”抢先命中）
DALIAN_DISTRICTS = ("长兴岛", "金普新区", "高新园区", "花园口", "旅顺口", "甘井子",
                    "沙河口", "西岗", "中山", "金州", "普兰店", "瓦房店", "庄河", "长海")
# 省级行政区（长的排前面），用于从岗位原文里拆“限 XX 户籍”
PROVINCES = ("内蒙古", "黑龙江", "辽宁", "吉林", "河北", "山西", "山东", "河南", "江苏",
             "浙江", "安徽", "福建", "江西", "湖北", "湖南", "广东", "广西", "海南",
             "四川", "贵州", "云南", "西藏", "陕西", "甘肃", "青海", "宁夏", "新疆",
             "北京", "天津", "上海", "重庆")
# 画像 certificates 里可能持有的证书类别；岗位原文出现该词、且画像有同类证书，就算已满足
CERT_HINTS = ("会计", "审计", "统计", "经济", "法律职业资格", "教师资格")
RE_YINGJIE = re.compile(r"应届|非在职|未落实工作")
# 定向岗：公告措辞不用"退役"二字，而是"应征入伍/义务兵役/退出现役"，必须覆盖后几种写法
RE_DINGXIANG = re.compile(
    r"服务基层项目|三支一扶|大学生村官|退役|服务期满|定向|村官"
    r"|应征入伍|义务兵役|退出现役|服役期满|大学生士兵|退役士兵")
# 硬门槛证书/资历：画像是"证书为零"的普通考生，命中即视为不可报（不是待确认）
RE_HARD_CERT = re.compile(
    r"残疾人证|残疾等级|一级运动员|二级运动员|运动健将|海船船员|渔业船员"
    r"|船员资格|船员证|船员适任"
    r"|法律职业资格|执业医师|执业助理医师|注册会计师|注册建筑师|注册测绘师"
    r"|计算机技术与软件专业技术资格|软考|执教|教练员资格")
RE_AGE = re.compile(r"(\d{2})\s*周岁")
RE_EXP = re.compile(r"(\d+)\s*年(?:及)?以上")
# 工作经历里的"领域限定"：只比年数会把"2 年信访接待经历"判成"你有 6 年就够"。
# 去掉通用措辞后若仍有实义词，说明限定在某个行业/岗位上；画像没这类经历就不能报。
RE_EXP_NOISE = re.compile(
    r"具有|具备|须|需|应|累计|连续|从事|以上|以下|相关工作|工作经历|工作|经历|"
    r"相关|基层|专业|的人员|人员|的|地|市级|省级|国家|有关|行政|部门|批准|"
    r"或|及|、|，|。|；|,|\.|\(|\)|（|）|\d+|年|个|月|以|上|等")
RE_CERT = re.compile(r"资格证|执业|职称|证书")
RE_MAJOR_UNLIMITED = re.compile(r"^(不限|无限制|专业不限)")


def fix_name(name: str) -> str:
    try:
        fixed = name.encode("cp437").decode("gbk")
        return fixed if fixed else name
    except Exception:
        return name


def iter_members(src: str):
    """返回 [(修正后的文件名, 可读文件对象或路径)]"""
    if src.lower().endswith(".zip"):
        zf = zipfile.ZipFile(src)
        for info in zf.infolist():
            if info.is_dir():
                continue
            name = fix_name(info.filename)
            if name.lower().endswith((".xls", ".xlsx")):
                yield name, zf.read(info)
    else:
        yield os.path.basename(src), src


def sheet_matrices(name: str, data):
    """把任意 .xls/.xlsx 摊成 [(子表名, 二维列表)]，让两个渠道共用同一套表头定位逻辑。

    事业编的『综合行政执法』是真正的 .xls，早期只按 .xlsx 解析会整表跳过；这里统一入口，
    省考也不再假设"只有第 0 张表有数据"。
    """
    raw = data if isinstance(data, bytes) else open(data, "rb").read()
    # 后缀不等于真实格式：2025 事业编里有 .xlsx 后缀的真 .xls，openpyxl 会抛 BadZipFile。
    # 所以按"先按后缀猜、失败就换另一个读法"处理，不要因为一个坏后缀整表丢掉。
    order = ["xlsx", "xls"] if name.lower().endswith(".xlsx") else ["xls", "xlsx"]
    last_err = None
    for kind in order:
        try:
            tables = _read_tables(kind, raw)     # 先整本读进来，避免半个表 yield 出去后又回退
        except Exception as e:
            last_err = e
            continue
        yield from tables
        return
    print(f"⚠ 跳过无法解析的文件：{name}（{last_err}）", file=sys.stderr)


def _read_tables(kind, raw):
    if kind == "xlsx":
        import openpyxl
        wb = openpyxl.load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
        out = [(ws.title, [list(r) for r in ws.iter_rows(values_only=True)]) for ws in wb.worksheets]
        wb.close()
        return out
    import xlrd
    book = xlrd.open_workbook(file_contents=raw)
    return [(sh.name, [[sh.cell_value(r, c) for c in range(sh.ncols)] for r in range(sh.nrows)])
            for sh in book.sheets()]


def row_in_region(rec, fname, region):
    """行级地域判定：单位/层级/系统里写了目标城市，或者这一行来自目标城市的表。

    为什么不能只看文件名：省考是按**系统**拆表的（省直、各市、公安、法院、检察院、
    监狱戒毒各一个文件），文件名里没有城市名的系统表于是被整表丢掉——2026 年一次丢掉
    含"大连"岗位 106 条。改成读全部文件、按行过滤，才不会再漏整张表。
    """
    if not region:
        return True
    text = f"{rec.get('单位', '')} {rec.get('层级', '')} {rec.get('系统', '')}"
    return region in text or region in (fname or "")


def pick(members, keyword, suffix):
    hits = [(n, d) for n, d in members if n.lower().endswith(suffix) and keyword in n]
    if not hits:
        hits = [(n, d) for n, d in members if n.lower().endswith(suffix)]
    # 优先"职位信息表/计划信息表"
    for n, d in hits:
        if "信息表" in n or "计划" in n:
            return n, d
    return hits[0] if hits else (None, None)


def norm(v):
    if v is None:
        return ""
    if isinstance(v, float) and v == int(v):
        return str(int(v))
    return str(v).replace("\u00a0", " ").strip()


def norm_hdr(v):
    return norm(v).replace("\n", "").replace("\r", "").replace(" ", "")


def find_col(cmap, *parts):
    """按表头文字模糊定位列（表头各年措辞不同，如'招考单位'/'单位名称'）"""
    for k, i in sorted(cmap.items(), key=lambda kv: kv[1]):
        k = str(k)
        if any(p in k for p in parts):
            return i
    return None


# ---------------- 省考 ----------------
def read_gwy(src, region="大连"):
    rows = []
    for name, data in iter_members(src):
        for _title, mat in sheet_matrices(name, data):
            if not mat:
                continue
            hdr, cmap = None, {}
            for r, vals in enumerate(mat[:10]):
                nv = [norm_hdr(v) for v in vals]
                if "专业" in nv and any("职位" in v for v in nv):
                    hdr = r
                    for i, v in enumerate(nv):
                        if v:
                            cmap.setdefault(v, i)
                    break
            if hdr is None:
                continue
            col = lambda *keys: find_col(cmap, *keys)
            c_unit = col("单位名称", "招考单位", "招录单位")
            c_sys = col("系统")
            c_lv = col("层级")
            c_post = col("职位名称")
            c_num = col("招考计划", "计划数", "招考人数", "招录人数")
            c_major = col("专业")
            c_edu = col("学历")
            c_deg = col("学位")
            c_party = col("政治面貌")
            c_exp = col("基层")
            c_other = col("其他条件", "其他要求")
            c_note = col("备注")
            c_ratio = col("面试比例", "开考比例")
            if c_unit is None:
                continue
            for vals in mat[hdr + 1:]:
                g = lambda i: norm(vals[i]) if isinstance(i, int) and 0 <= i < len(vals) else ""
                unit = g(c_unit)
                if not unit or unit == "招考单位":
                    continue
                rec = {
                    "渠道": "省考",
                    "单位": unit,
                    "系统": g(c_sys),
                    "层级": g(c_lv),
                    "岗位": g(c_post),
                    "人数": g(c_num),
                    "考试类别": "",
                    "学历": g(c_edu),
                    "学位": g(c_deg),
                    "专业": g(c_major),
                    "政治面貌": g(c_party),
                    "工作经历": g(c_exp),
                    "其他条件": g(c_other),
                    "备注": g(c_note),
                    "开考/面试比例": g(c_ratio),
                    "电话": g(col("联系", "电话")),
                    "来源文件": name,
                }
                if row_in_region(rec, name, region):
                    rows.append(rec)
    return rows


# ---------------- 事业单位 ----------------
def _sydw_rows(mat, fname, region="大连"):
    """事业编表→行字典。表头是两行合并单元格（上"招聘条件"、下"学历/学位/专业"），
    所以要把表头行往上多看两行，否则"招聘单位""专业"这些列名根本取不到。"""
    hdr, cols = None, {}
    for r in range(min(8, len(mat))):
        if "专业" in [norm_hdr(v) for v in mat[r]]:
            hdr = r
            break
    if hdr is None:
        return []
    for vals in mat[max(0, hdr - 2):hdr + 1]:
        for i, v in enumerate(vals):
            v = norm_hdr(v)
            if v:
                cols[v] = i
    c_unit = find_col(cols, "招聘单位")
    c_post = find_col(cols, "岗位名称")
    c_num = find_col(cols, "招聘人数", "人数")
    c_cat = find_col(cols, "考试类别")
    c_lv = find_col(cols, "部门层级", "系统类别", "层级")
    c_major = find_col(cols, "专业")
    c_edu = find_col(cols, "学历")
    c_deg = find_col(cols, "学位")
    c_exp = find_col(cols, "工作经历")
    c_other = find_col(cols, "其他条件")
    c_note = find_col(cols, "备注")
    c_ratio = find_col(cols, "面试比例", "开考比例")
    c_tel = find_col(cols, "联系", "电话")
    if c_unit is None or c_major is None:
        return []
    out = []
    for vals in mat[hdr + 1:]:
        g = lambda i: norm(vals[i]) if isinstance(i, int) and 0 <= i < len(vals) else ""
        unit = g(c_unit)
        if not unit or "招聘单位" in unit:
            continue
        rec = {
            "渠道": "事业单位",
            "单位": unit,
            "系统": g(c_lv),
            "层级": "",
            "岗位": g(c_post),
            "人数": g(c_num),
            "考试类别": g(c_cat),
            "学历": g(c_edu),
            "学位": g(c_deg),
            "专业": g(c_major),
            "政治面貌": "",
            "工作经历": g(c_exp),
            "其他条件": g(c_other),
            "备注": g(c_note),
            "开考/面试比例": g(c_ratio),
            "电话": g(c_tel),
            "来源文件": fname,
        }
        if row_in_region(rec, fname, region):
            out.append(rec)
    return out


def read_sydw(src, region="大连"):
    rows = []
    for name, data in iter_members(src):
        for title, mat in sheet_matrices(name, data):
            if "汇总" in title:   # 汇总表是本表重复镜像，跳过
                continue
            rows += _sydw_rows(mat, name, region)
    return rows


# ---------------- 判定 ----------------
def age_at(birth: str, ref: str) -> int:
    """按参考日计算实岁（周岁），避免 '年减年' 在临界月份误判"""
    b = datetime.date.fromisoformat(birth)
    r = datetime.date.fromisoformat(ref)
    return r.year - b.year - ((r.month, r.day) < (b.month, b.day))


def exp_domain(text: str) -> str:
    """剥掉年数与通用措辞，返回工作经历里真正限定的领域词；空串表示"通用经历"。"""
    core = re.sub(r"经[^，。；]{0,18}?批准的", "", text or "")
    core = RE_EXP_NOISE.sub("", core)
    return re.sub(r"[^\u4e00-\u9fa5]", "", core)


def pending_major_keywords(p, channel=""):
    """岗位专业写法里“本单位可能放宽、也可能卡住”的词，由画像自己给。

    省考有公布的专业目录，按目录硬判，不产出待确认；事业编各单位初审口径不一，
    才把画像配置的存疑写法留成待确认。
    `pending_major_keywords` 显式配置时以配置为准（空数组 = 不保留待确认）。
    老画像没有这个字段时，只有专业本身与计算机/信息沾边才退回原口径——
    把“计算机类”硬套到所有画像上，金融学也会被判出一堆计算机岗待确认。
    """
    if channel == "省考":
        return []
    kws = p.get("pending_major_keywords")
    if isinstance(kws, list):
        return [k for k in kws if k]
    if p.get("accept_uncertain_major") and any(
            ("信息" in m or "计算机" in m) for m in (p.get("majors") or [])):
        return ["计算机", "管理科学与工程", "信息管理", "管理学"]
    return []


def judge(rec, p, year, as_of=None, channel=None):
    # 渠道决定专业口径：省考按公务员专业目录硬判，事业编各单位初审口径不一（记待确认）
    channel = channel or rec.get("渠道", "")
    reasons, unsure, good = [], [], []
    note = rec.get("备注", "")
    other = " ".join(x for x in (rec.get("其他条件", ""), rec.get("政治面貌", ""), note) if x)
    major_txt = rec["专业"]
    # 报名期集中在 1–2 月，年龄一律按该日算实岁；公告另有基准日的用 --as-of 覆盖
    age = age_at(p["birth"], as_of or f"{year}-02-01")

    # 应届 / 定向
    if RE_YINGJIE.search(other) and "不限应届" not in other:
        reasons.append("限应届")
    if RE_DINGXIANG.search(other):
        reasons.append("定向岗（限项目人员/退役士兵）")
    # 户籍：先看“不限户籍”，再看本人户籍落在哪一级（省 / 市 / 区县）。
    # 只认“户籍”三个字不够：岗位写的行政区划要逐级拆开（省 / 市 / 区县），
    # 再和本人户籍逐级比。“本市”“本地”指招考所在市（target_region），不是本人户籍所在市——
    # 户籍在赤峰的人报大连岗，写“限本市户籍”就是不符，不能默认当成已满足。
    if "户籍" in other and not re.search(r"不限户籍|户籍[^。；]{0,6}不限", other):
        home = p.get("household", "") or ""
        hp = (p.get("household_province") or "").strip()
        hc = (p.get("household_city") or "").strip()
        hd = (p.get("household_district") or "").strip()
        target_city = (p.get("target_region") or "大连").replace("市", "")
        post_loc = f"{rec['单位']} {rec['岗位']}"
        want_prov = next((x for x in PROVINCES if x in other), "")
        # 剥掉省名再抓市名，避免“辽宁省大连市”被吃成“宁省大连”
        stripped = other
        for pr in PROVINCES:
            stripped = stripped.replace(pr + "省", "").replace(pr, "")
        # 去掉“户籍/限”和“自治区”这类虚词再抓地名，否则会把“限”或“自治区”吃进地名里
        body = stripped.replace("户籍", "").replace("限", "")
        for t in ("自治区", "自治州", "自治县"):
            body = body.replace(t, "")
        m_city = re.search(r"([\u4e00-\u9fa5]{2,4})市", body)
        want_city = m_city.group(1) if m_city else ""
        if not want_city and re.search(r"本市|本地", other):
            want_city = target_city
        if not want_city and target_city and target_city in other:
            want_city = target_city
        m_dist = re.search(r"([\u4e00-\u9fa5]{2,5}(?:区|县|旗))", body)
        want_dist = next((d for d in DALIAN_DISTRICTS if d in body), "")
        if not want_dist and m_dist:
            want_dist = m_dist.group(1)
        if re.search(r"限本(区|县|旗)户籍", other):
            # “本区”指岗位所在区县，不是本人户籍区县
            want_dist = next((d for d in DALIAN_DISTRICTS if d in post_loc), "")
            if not want_dist:
                unsure.append("限本区县户籍，岗位所在区县未写明，需核对")
            elif not hd:
                unsure.append(f"限本区县户籍（岗位在{want_dist}），需补本人户籍区县")
            elif hd == want_dist:
                good.append(f"限本区县户籍（本人{hd}户籍）")
            else:
                reasons.append(f"限本区县户籍（岗位在{want_dist}，本人{hd}）")
        elif want_dist and not hd:
            unsure.append(f"限{want_dist}户籍，需补本人户籍区县")
        elif not (want_prov or want_city or want_dist):
            unsure.append("限户籍，需核对范围")
        else:
            blocked = []
            if want_prov and not (want_prov in hp or want_prov in home):
                blocked.append(f"{want_prov}户籍")
            if want_city and not (want_city in hc or want_city in home):
                blocked.append(f"{want_city}市户籍")
            if want_dist and not (want_dist in hd or (hd and hd in want_dist)):
                blocked.append(f"{want_dist}户籍")
            if blocked:
                reasons.append(f"限{'/'.join(blocked)}（本人户籍：{home}）")
            else:
                ok_scope = "/".join(x for x in (want_prov, want_city, want_dist) if x)
                good.append(f"限{ok_scope}户籍（本人户籍在此）")
    # 党员
    if not p["party_member"] and re.search(r"中共党员|党员", other):
        reasons.append("要求党员")
    # 学历 / 学位
    edu, deg = rec["学历"], rec["学位"]
    if re.search(r"研究生|硕士", edu) and "本科" not in edu:
        reasons.append("学历要求研究生")
    if re.search(r"博士", edu):
        reasons.append("学历要求博士")
    if re.search(r"硕士|研究生", deg) and "学士" not in deg:
        reasons.append("学位要求硕士及以上")
    # 年龄（按实岁）
    for m in RE_AGE.finditer(other + " " + major_txt):
        limit = int(m.group(1))
        if limit <= 45 and age > limit:
            reasons.append(f"年龄限{limit}周岁（按{as_of}已{age}岁）")
            break
    # 工作经历：先看年数，再看领域限定。
    # “基层工作经历”与“工作经历”是两个年限：公告口径（辽宁省考 2026）把“各类企业”
    # 的工作经历算作基层，私营企业属于此类；不算的只有在校实习、市级以上机关借调、
    # 以及“服务基层项目人员”定向岗（走 RE_DINGXIANG，是身份门槛不是年限门槛）。
    exp_txt = (rec["工作经历"] or "").strip()
    exp_all = exp_txt + " " + other
    grass_years = p.get("grassroots_work_years")
    if grass_years is None:
        grass_years = p["work_years"]
    grass_need = 0
    for m in RE_EXP.finditer(exp_all):
        need = int(m.group(1))
        win = exp_all[max(0, m.start() - 6): m.end() + 12]
        if "基层" in win:
            grass_need = max(grass_need, need)
            if need > grass_years:
                reasons.append(f"要求{need}年基层工作经历（画像 {grass_years} 年）")
                break
        elif need > p["work_years"]:
            reasons.append(f"要求{need}年工作经历")
            break
    # 年限够了还得拿得出证明：资格审查要劳动合同、社保记录或单位开具的经历证明
    if grass_need and not reasons:
        if p.get("grassroots_proof"):
            good.append(f"基层工作经历 {grass_years} 年（要求 {grass_need} 年，材料齐全）")
        else:
            unsure.append("基层经历需劳动合同/社保记录佐证，画像未登记证明材料")
    if exp_txt and exp_txt not in ("不限", "无限制", "-", "无"):
        core = exp_domain(exp_txt)
        allowed = p.get("experience_domains") or []
        if core and not any(a and a in core for a in allowed):
            reasons.append(f"要求“{core[:14]}”领域经历（画像无该领域经历）")
        elif not core and "相关" in exp_txt:
            unsure.append("只写“相关工作经历”，需确认是否认本人的行业经历")
    # 教师资格
    if any(k in other for k in KW_SCHOOL_TEACHER):
        reasons.append("要求教师资格证")
    # 地域
    loc = f"{rec['单位']} {rec['层级']} {rec.get('系统', '')}"
    # 整区县排除：通勤成本是硬约束，不是"能报就值得报"。名单里的区县（长海、庄河、瓦房店、
    # 长兴岛、普兰店、金普/金州）连市直区直一起排，不再区分城区与乡镇。
    # 驻地也常只写在岗位名里（如“普湾新区（普兰店）办事处”），只读单位名会把这类岗漏成待确认。
    loc_with_post = f"{loc} {rec['岗位']}"
    hit_dist = next((d for d in (p.get("exclude_districts") or []) if d and d in loc_with_post), "")
    if hit_dist:
        reasons.append(f"远郊区县（{hit_dist}，已排除）")
    elif "长海" in loc:      # 老画像没有 exclude_districts 时，仍按"长海全排"的原规则走
        reasons.append("长海县（海岛县，已排除）")
    elif any(k in loc for k in p["excluded_area_keywords"]) and p.get("exclude_township"):
        if re.search(r"乡|镇|街道", loc):
            reasons.append("郊县乡镇街道（已排除）")
        elif re.search(r"派出所", rec["岗位"]):
            # 郊县派出所的驻地常在乡镇，岗位名里看不出来，不能直接当城区算
            unsure.append("郊县派出所岗，驻地可能在乡镇，需确认具体工作地点")
        else:
            good.append("郊县城区单位")
    # 公安 / 人民警察：年龄上限、体能测评、视力标准写在公告里，岗位表通常一个字不写；
    # 表里干净不等于能报，一律留待确认而不是直接判可报。
    if re.search(r"人民警察|公安", f"{rec.get('系统', '')} {rec.get('单位', '')} {rec.get('岗位', '')}"):
        unsure.append("公安/人民警察岗：另有年龄（一般 30 周岁）、体能测评、视力标准，见公告")
    # 硬证书 / 性别 / 备注里的隐藏门槛
    hit_cert = RE_HARD_CERT.search(other)
    if hit_cert:
        reasons.append(f"要求{hit_cert.group(0)}（画像无此资质）")
    elif RE_CERT.search(other):
        # 画像里已有的证书要先抵掉，不能一律记“需自查”：持初级会计的岗位占财经类一大块
        held = [c for c in (p.get("certificates") or []) if c]
        covered = next((a for a in CERT_HINTS if a in other and any(a in c for c in held)), "")
        if covered:
            good.append(f"要求{covered}类证书（画像已持有）")
        else:
            unsure.append("其他条件要求资格证书，需自查")
    # 性别：以前只判"限女性"，读到公安系统表后暴露"仅限男性报考"——男性符合、女性不符，
    # 画像没填性别时不能猜，一律记待确认。
    sex = p.get("gender", "")
    if "不限性别" not in other:
        for pat, need in ((r"仅限女性|限女性|女性报考", "女"), (r"仅限男性|限男性|男性报考", "男")):
            if re.search(pat, other):
                if sex in ("男", "女") and sex != need:
                    reasons.append(f"限{need}性")
                elif sex not in ("男", "女"):
                    unsure.append(f"限{need}性，需确认本人性别")
                else:
                    good.append(f"限{need}性（本人符合）")
                break
    if note and re.search(r"驻岛|海岛|值班|出差|体能|视力|身高|夜间|加班|经常|长期下乡|下乡|外勤|野外|一线|值守|巡查", note):
        unsure.append(f"备注有附加要求：{note[:24]}（需本人确认能否接受）")
    # 专业
    mt = major_txt.strip()
    if mt in ("", "不限", "无限制", "专业不限") or RE_MAJOR_UNLIMITED.match(mt):
        good.append("专业不限")
    elif re.search(r"相关专业|相近专业", mt):
        unsure.append("只写“相关/相近专业”，需电话确认认定口径")
    else:
        # 只比较本科段：岗位常写"本科：A、B；研究生：不限"，研究生段不能当成本科不限
        seg = re.split(r"研究生|硕士", mt)[0] if re.search(r"本科|研究生|硕士", mt) else mt
        seg = re.sub(r"^本科[:：]?", "", seg)
        # 去掉括号补充说明，避免"（不含物流管理）"这类内容干扰；同时允许"管理科学与工程"不带"类"
        seg_core = re.sub(r"[（(][^）)]*[）)]", "", seg).strip()
        cands = list(p["majors"]) + [c for c in p["major_categories"]]
        cands += [c[:-1] for c in p["major_categories"] if c.endswith("类")]
        # 类名按 4 字起才认（“金融”这种两字前缀会把“金融学类”“金融工程”全吸进来）；
        # 毕业证上的专业全称不受这个限制——“金融学”“财政学”只有三个字，照样要精确命中
        hit = [c for c in cands if c and (c in seg_core or c in seg)
               and (len(c) >= 4 or c in p["majors"])]
        kw = next((k for k in pending_major_keywords(p, channel) if k in seg_core), "")
        if hit:
            good.append("专业命中")
        elif kw:
            # 存疑写法由画像给出（本人是“信息管理与信息系统”→ 计算机类/管理科学与工程；
            # 金融学则是“经济学类/财经类”这类可能被放宽的口径），不能写死成某一个专业。
            unsure.append(f"专业写“{kw}”，需电话确认专业归类")
        elif (p.get("treat_adjacent_major_as_pending")
              and any(a in seg_core for a in (p.get("adjacent_major_categories") or []))):
            # 相邻专业类（电子信息类/自动化类/数学类/统计学类…）：不同单位认定口径不一,
            # 一律判"专业不符"会把边缘可报岗直接扔掉；开这个开关就改成留待电话核实。
            adj = next(a for a in p["adjacent_major_categories"] if a in seg_core)
            unsure.append(f"相邻专业类岗（{adj}），需电话确认专业归类")
        else:
            reasons.append("专业不符")

    if reasons:
        return "不可报", "；".join(reasons)
    if unsure:
        marked = "；".join(f"{chr(0x2460 + i)}{x}" for i, x in enumerate(unsure[:9]))
        return "待确认", marked
    return "可报", "；".join(good) or "条件全部满足"


def resolve_profile(spec: str) -> str:
    """--profile 既接受文件路径，也接受人名：人名按 references/profiles/index.json 解析"""
    if os.path.exists(spec):
        return spec
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    idx_path = os.path.join(root, "references", "profiles", "index.json")
    if os.path.exists(idx_path):
        idx = json.load(open(idx_path, encoding="utf-8"))
        for p in idx.get("people", []):
            if spec == p.get("name") or spec in (p.get("aliases") or []):
                return os.path.join(root, p["file"])
        d = idx.get("default", {})
        if spec in ("我", "本人", "自己", "默认"):
            return os.path.join(root, d.get("file", "references/profile.json"))
    sys.exit(f"找不到画像：{spec}（既不是文件路径，也不是已登记的人名；"
             f"登记用 scripts/profile_register.py --save --name <姓名>")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", action="append", required=True)
    ap.add_argument("--profile", required=True, help="画像文件路径，或已登记的人名（如 张三）")
    ap.add_argument("--year", required=True)
    ap.add_argument("--channel", required=True)
    ap.add_argument("--region", default="大连")
    ap.add_argument("--as-of", default=None, help="年龄计算基准日，默认 YYYY-02-01")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    p = json.load(open(resolve_profile(a.profile), encoding="utf-8"))

    recs = []
    for src in a.source:
        recs += read_gwy(src, a.region) if a.channel == "省考" else read_sydw(src, a.region)
    recs = [r for r in recs if r["单位"]]
    # 同一岗位可能同时出现在"汇总表"和明细表里，也可能因系统表与市表重叠被读两遍
    dedup, seen = [], set()
    for r in recs:
        k = (r["渠道"], r["单位"], r["岗位"], r["人数"], r["学历"], r["专业"])
        if k in seen:
            continue
        seen.add(k)
        dedup.append(r)
    recs = dedup

    out = []
    for r in recs:
        v, why = judge(r, p, a.year, a.as_of, a.channel)
        r = dict(r, 年度=a.year, 判定=v, 说明=why)
        out.append(r)

    print(f"{a.channel} {a.year}：解析 {len(out)} 条；"
          f"可报 {sum(1 for x in out if x['判定']=='可报')}；"
          f"待确认 {sum(1 for x in out if x['判定']=='待确认')}；"
          f"不可报 {sum(1 for x in out if x['判定']=='不可报')}")

    try:
        import openpyxl
        from openpyxl.styles import Font, Alignment, PatternFill
    except ImportError:
        sys.exit("需要 openpyxl：python3 -m pip install openpyxl")
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "筛选结果"
    heads = ["年度", "渠道", "判定", "单位", "层级", "岗位", "人数", "考试类别",
             "学历", "学位", "专业要求", "工作经历", "其他条件", "备注", "开考/面试比例",
             "说明", "联系电话", "来源文件"]
    ws.append(heads)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="4F6BED")
        c.alignment = Alignment(horizontal="center", vertical="center")
    order = {"可报": 0, "待确认": 1, "不可报": 2}
    for x in sorted(out, key=lambda r: (order[r["判定"]], r["单位"])):
        ws.append([x["年度"], x["渠道"], x["判定"], x["单位"], x["层级"], x["岗位"], x["人数"],
                   x["考试类别"], x["学历"], x["学位"], x["专业"], x["工作经历"],
                   x["其他条件"], x.get("备注", ""), x.get("开考/面试比例", ""), x["说明"], x["电话"],
                   x.get("来源文件", "")])
        fill = {"可报": "E8F5E9", "待确认": "FFF8E1", "不可报": "FFEBEE"}[x["判定"]]
        ws.cell(row=ws.max_row, column=3).fill = PatternFill("solid", fgColor=fill)
    widths = [8, 10, 9, 34, 8, 24, 6, 8, 14, 10, 46, 18, 40, 30, 12, 34, 15, 26]
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = w
    ws.freeze_panes = "A2"
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    wb.save(a.out)

    # 伴随一份元信息，供 build_report 写"数据来源与生成时间"，保证结果可复现
    meta = {
        "channel": a.channel,
        "year": a.year,
        "as_of": a.as_of or f"{a.year}-02-01",
        "generated_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "sources": [{"path": s, "size": os.path.getsize(s) if os.path.exists(s) else None} for s in a.source],
        "parsed": len(out),
    }
    with open(os.path.splitext(a.out)[0] + ".meta.json", "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    print("已输出：", a.out)


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:   # 输出被 head / 管道截断时不报错
        sys.stdout.close()
