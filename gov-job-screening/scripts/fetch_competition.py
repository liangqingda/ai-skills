#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""抓「岗位报考情况」（报名人数 / 过审人数 / 缴费人数 / 竞争比 / 进面最低分），
产出可被 build_report.py --extra 合并的 JSON。

两个渠道的数据源不同，不能共用一套抓法：

  * 事业单位：官方在报名期间发布《职位报考情况》附件（.xls/.xlsx），最后一版含
    报考/过审/缴费人数，且带「岗位代码」，是权威数据。
  * 省考：官方只在报名系统里展示报名缴费人数，报名截止即停更、不留档；因此只能取
    第三方职位库（中公）的归档，逐岗位含报考/过审/缴费/竞争比，单位页另有进面最低分。

用法：
  # 事业单位（官方附件，给本地文件或 URL 都行）
  python3 fetch_competition.py --channel 事业单位 --year 2026 --region 大连 \
      --stat https://www.lnrsks.com/upfile/2026/xxx.xls --out ../out/comp-sydw-2026.json

  # 省考（爬第三方职位库；--with-score 额外抓进面最低分，慢一些）
  python3 fetch_competition.py --channel 省考 --year 2026 --region 大连 \
      --with-score --out ../out/comp-gwy-2026.json

设计要点：
  * 抓下来的原始页面/文件一律落缓存目录，重跑先读缓存，避免同一份数据反复请求对方站点。
  * 匹配键只有「单位名 + 岗位名」——官方岗位表里没有岗位代码，不能假装有。归一只做
    空格/全半角/括号差异的抹平，不做模糊匹配；匹配不上就是空，不许猜。
  * 抓不到就留空并退出码 0，不让上游因为一个环境变量失败而整表出不来。
"""
import argparse, datetime, html, json, os, re, sys, tempfile, time, urllib.request

BASE = "https://ln.offcn.com"
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")

# 中公职位库的 areaname 用拼音；只收辽宁 14 市 + 省直，别的省自己加
# 真正走了网络的请求数：命中磁盘缓存时不再 sleep，重跑就不会被限速等待拖住
_NET = {"n": 0}

CITY_SLUG = {
    "省直": "shengzhi", "沈阳": "shenyang", "大连": "dalian", "鞍山": "anshan",
    "抚顺": "fushun", "本溪": "benxi", "丹东": "dandong", "锦州": "jinzhou",
    "营口": "yingkou", "阜新": "fuxin", "辽阳": "liaoyang", "盘锦": "panjin",
    "铁岭": "tieling", "朝阳": "chaoyang", "葫芦岛": "huludao",
}


def norm_key(s):
    """匹配键归一：全角括号→半角、去空白、去不可见字符。

    只抹平排版差异，不做同义改写——"（一）"和"（二）"是两个岗位，不能被归一掉。
    """
    if s is None:
        return ""
    s = str(s).replace("\u00a0", " ").replace("\u3000", " ")
    s = s.replace("（", "(").replace("）", ")").replace("：", ":")
    return re.sub(r"\s+", "", s)


def http_get(url, cache_dir, name=None, retries=2):
    """带磁盘缓存的 GET：同一 URL 只真正请求一次"""
    os.makedirs(cache_dir, exist_ok=True)
    fn = name or (re.sub(r"[^0-9A-Za-z._-]", "_", url)[-120:] or "page")
    path = os.path.join(cache_dir, fn)
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return open(path, "rb").read()
    last = None
    for i in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            data = urllib.request.urlopen(req, timeout=30).read()
            open(path, "wb").write(data)
            _NET["n"] += 1
            return data
        except Exception as e:                       # 网络抖动重试，最终失败由调用方决定
            last = e
            time.sleep(1.0 + i)
    raise last


def table_rows(raw):
    """把 HTML 里的 <tr> 摊成二维文本列表（够用，不引第三方解析器）"""
    text = raw.decode("utf-8", "ignore")
    text = re.sub(r"<script.*?</script>", "", text, flags=re.S)
    rows = []
    for r in re.findall(r"<tr.*?</tr>", text, flags=re.S):
        cells = [html.unescape(re.sub(r"<[^>]+>", "", c)).strip()
                 for c in re.findall(r"<t[dh].*?</t[dh]>", r, flags=re.S)]
        if any(cells):
            rows.append(cells)
    return rows


# ---------------- 省考：中公职位库 ----------------
def crawl_offcn(year, region, cache_dir, with_score=False, pause=0.3):
    slug = CITY_SLUG.get(region, region)
    rows, unit_ids, page = [], set(), 1
    while page <= 60:                                  # 兜底上限，防止分页参数失效时死循环
        url = (f"{BASE}/zw/paihang/?zwcode=ln&zwyear={year}&type=zkrs"
               f"&areaname={slug}&bmtype=qb&order=qb&page={page}")
        n0 = _NET["n"]
        try:
            raw = http_get(url, cache_dir, name=f"gwy{year}_{slug}_p{page}.html")
        except Exception as e:
            print(f"⚠ 第 {page} 页抓取失败，已跳过：{e}", file=sys.stderr)
            break
        got = 0
        for c in table_rows(raw):
            if len(c) < 8 or not re.fullmatch(r"\d+", c[3] or ""):
                continue                           # 表头/统计行：第 4 列不是招考人数
            rows.append({"单位": c[1], "岗位": c[2], "招考人数": c[3],
                         "报考": c[4], "过审": c[5], "缴费": c[6],
                         "竞争比": c[7], "岗位代码": "", "进面最低分": ""})
            got += 1
        unit_ids |= set(re.findall(rf"/zw/{year}/bm(\d+)\.html", raw.decode("utf-8", "ignore")))
        if not got:
            break
        page += 1
        if _NET["n"] > n0:
            time.sleep(pause)

    if with_score:
        scores = {}
        for uid in sorted(unit_ids):
            url = f"{BASE}/zw/{year}/bm{uid}.html"
            n0 = _NET["n"]
            try:
                raw = http_get(url, cache_dir, name=f"gwy{year}_bm{uid}.html")
            except Exception:
                continue
            # 单位页的列序随单位类型变化（有的少一列层级），必须按表头文字定位，
            # 按列号硬取会把"报考人数"当成"进面最低分"（2026 曾取到 252 这种非分数）。
            hidx = {}
            for c in table_rows(raw):
                if "进面最低分" in c:
                    hidx = {k: c.index(k) for k in ("单位名称", "职位名称", "进面最低分") if k in c}
                    continue
                if len(hidx) < 3:
                    continue
                try:
                    unit, post, sc = c[hidx["单位名称"]], c[hidx["职位名称"]], c[hidx["进面最低分"]]
                except IndexError:
                    continue
                # 两科合计满分 200，超出的数是别的列串过来了，宁可不填
                if re.fullmatch(r"\d+(\.\d+)?", sc or "") and 0 < float(sc) <= 200:
                    scores.setdefault((norm_key(unit), norm_key(post)), sc)
            if _NET["n"] > n0:
                time.sleep(pause)
        for r in rows:
            k = (norm_key(r["单位"]), norm_key(r["岗位"]))
            r["进面最低分"] = scores.get(k, "")
        print(f"  进面最低分：命中 {sum(1 for r in rows if r['进面最低分'])}/{len(rows)}")

    return rows, f"{BASE}/zw/paihang/?zwcode=ln&zwyear={year}&areaname={slug}"


# ---------------- 事业单位：官方《职位报考情况》 ----------------
def read_official(src, region, cache_dir):
    """读官方报考情况附件。列序按表头文字定位，不靠列号——各年度列数不同。"""
    if re.match(r"^https?://", src):
        raw = http_get(src, cache_dir)
        path, tmp = None, os.path.join(cache_dir, "_stat_tmp.xls")
        open(tmp, "wb").write(raw)
        path = tmp
    else:
        path = src
    rows = []
    for title, mat in _tables(path):
        head_i, cols = None, {}
        for i, vals in enumerate(mat[:6]):
            nv = [re.sub(r"\s", "", str(v or "")) for v in vals]
            if any("岗位代码" in v for v in nv) or ("岗位名称" in nv and any("缴费" in v for v in nv)):
                head_i = i
                for j, v in enumerate(nv):
                    if v and v not in cols:
                        cols[v] = j
                break
        if head_i is None:
            continue
        g = lambda vals, *keys: next((str(vals[cols[k]]).strip() for k in keys
                                      if k in cols and cols[k] < len(vals)
                                      and vals[cols[k]] not in (None, "")), "")

        def num(v):
            """xlrd 读出来的人数常是 16.0，写进表里要还原成 16"""
            return re.sub(r"\.0$", "", str(v).strip()) if v else ""
        for vals in mat[head_i + 1:]:
            name = g(vals, "岗位名称")
            if not name or "岗位名称" in name:
                continue
            unit = g(vals, "第三层单位", "招聘单位", "第二层单位", "第一层单位")
            city = g(vals, "所属地市")
            # 先用「所属地市」判，再用单位名兜底；不要扫整行——岗位名/专业里出现"大连"
            # 会把别的市的岗位也吸进来（2026 事业编因此多出 155 条）。
            if region and not (region in city or region in unit):
                continue
            rows.append({"单位": unit, "岗位": name,
                         "招考人数": "",
                         "报考": num(g(vals, "报考人数")),
                         "过审": num(g(vals, "审核通过人数", "过审人数")),
                         "缴费": num(g(vals, "缴费人数")),
                         "竞争比": "",
                         "岗位代码": g(vals, "岗位代码"),
                         "进面最低分": ""})
    return rows, src


def _tables(path):
    """摊平 .xls / .xlsx（后缀与真实格式常不一致，两种都试）"""
    raw = open(path, "rb").read()
    try:
        import openpyxl, io
        wb = openpyxl.load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
        out = [(ws.title, [list(r) for r in ws.iter_rows(values_only=True)]) for ws in wb.worksheets]
        wb.close()
        return out
    except Exception:
        import xlrd
        book = xlrd.open_workbook(file_contents=raw)
        return [(sh.name, [[sh.cell_value(i, j) for j in range(sh.ncols)] for i in range(sh.nrows)])
                for sh in book.sheets()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--channel", required=True, choices=["省考", "事业单位"])
    ap.add_argument("--year", required=True)
    ap.add_argument("--region", default="大连")
    ap.add_argument("--stat", default=None, help="事业单位：官方《职位报考情况》附件路径或 URL")
    ap.add_argument("--with-score", action="store_true", help="省考：额外抓进面最低分（单位页，较慢）")
    # 缓存放系统临时目录：这是可丢弃的抓取副本，不该出现在仓库工作区里
    ap.add_argument("--cache-dir", default=os.path.join(tempfile.gettempdir(), "gov-job-screening-cache"))
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    if a.channel == "事业单位":
        if not a.stat:
            sys.exit("事业单位需要 --stat 指向官方《职位报考情况》附件（报名公告页附件里取）")
        rows, url = read_official(a.stat, a.region, a.cache_dir)
        source = "辽宁人事考试网·职位报考情况（官方）"
    else:
        rows, url = crawl_offcn(a.year, a.region, a.cache_dir, a.with_score)
        source = "中公职位库（第三方，镜像官方报名期数据）"

    # 同一岗位在不同榜单页重复出现时去重，保留先出现的一条
    seen, dedup = set(), []
    for r in rows:
        k = (norm_key(r["单位"]), norm_key(r["岗位"]))
        if k in seen:
            continue
        seen.add(k)
        dedup.append(r)

    payload = {
        "meta": {"channel": a.channel, "year": str(a.year), "region": a.region,
                 "source": source, "url": url,
                 "fetched_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
                 "rows": len(dedup)},
        "rows": dedup,
    }
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    json.dump(payload, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    with_pay = sum(1 for r in dedup if str(r.get("缴费") or "").strip())
    print(f"{a.channel} {a.year} {a.region}：{len(dedup)} 个岗位，其中 {with_pay} 条有缴费人数 -> {a.out}")
    if not dedup:
        print("⚠ 一条都没抓到：检查 areaname 拼写 / 当年是否有职位库归档 / 官方附件是否选了最终版",
              file=sys.stderr)


if __name__ == "__main__":
    main()