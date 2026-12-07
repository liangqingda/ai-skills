#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
judge() 回归测试：覆盖曾出过错的判定点（备注、户籍、专业"类"写法、年龄临界、乡镇排除）。
运行：python3 tests/test_screening.py
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
from screen_positions import judge, age_at, row_in_region, _sydw_rows  # noqa: E402
from build_report import position_type, phone_question, build_phone_sheet, build_excluded_sheet  # noqa: E402

PROFILE = json.load(open(os.path.join(HERE, "..", "references", "profile.json"), encoding="utf-8"))


def rec(**kw):
    base = dict(渠道="事业单位", 单位="大连市某中心", 系统="", 层级="市直", 岗位="综合管理",
                人数="1", 考试类别="A类", 学历="本科及以上", 学位="学士及以上", 专业="不限",
                政治面貌="", 工作经历="不限", 其他条件="", 备注="", 电话="")
    base["开考/面试比例"] = ""          # 带斜杠的列名不是合法标识符，只能单独赋值
    base.update(kw)
    return base


CASES = [
    ("备注要求经常出差→待确认", rec(备注="该岗位需经常出差"), "待确认", "备注"),
    ("备注要求夜间值班→待确认", rec(备注="需夜间值班"), "待确认", "备注"),
    ("限大连户籍、本人赤峰→不可报", rec(其他条件="限大连市户籍"), "不可报", "大连"),
    ("限辽宁省户籍、本人内蒙古→不可报", rec(其他条件="限辽宁省户籍"), "不可报", "辽宁"),
    ("限本市户籍（招考地大连）、本人赤峰→不可报", rec(其他条件="限本市户籍"), "不可报", "大连市"),
    ("限内蒙古户籍→可报", rec(其他条件="限内蒙古自治区户籍"), "可报", "内蒙古"),
    ("限赤峰市户籍→可报", rec(其他条件="限赤峰市户籍"), "可报", "赤峰"),
    ("限敖汉旗户籍→可报", rec(其他条件="限敖汉旗户籍"), "可报", "敖汉旗"),
    ("专业写“管理科学与工程”(不带类)→可报", rec(专业="管理科学与工程"), "可报", "专业"),
    ("专业写“管理科学与工程类（不含物流管理）”→可报", rec(专业="本科：管理科学与工程类（不含物流管理）"), "可报", "专业"),
    ("本科计算机类、研究生不限→待确认", rec(专业="本科：计算机类；研究生：不限"), "待确认", "计算机"),
    ("研究生不限不等于本科不限→不可报", rec(专业="研究生：专业不限；本科：法学"), "不可报", "专业不符"),
    ("限应届→不可报", rec(其他条件="限应届毕业生报考"), "不可报", "应届"),
    ("要求教师资格证→不可报", rec(其他条件="具有小学及以上教师资格证"), "不可报", "教师资格"),
    ("郊县乡镇→不可报", rec(单位="庄河市青堆镇人民政府"), "不可报", "远郊"),
    ("郊县城区也排除（整区县排除）", rec(单位="庄河市大数据中心", 层级="县（市）直"), "不可报", "远郊"),
    ("金普新区→不可报", rec(单位="大连金普新区海洋发展事务服务中心"), "不可报", "远郊"),
    ("金州→不可报", rec(单位="大连市金州区统计普查中心"), "不可报", "远郊"),
    ("长兴岛→不可报", rec(单位="大连长兴岛经济技术开发区投资促进局"), "不可报", "远郊"),
    ("普兰店→不可报", rec(单位="大连市普兰店区信用中心"), "不可报", "远郊"),
    # 驻地只写在岗位名里（市直单位 + 区县办事处），按单位判会漏成待确认
    ("岗位名在普兰店办事处→不可报", rec(岗位="普湾新区（普兰店）办事处综合业务工作人员"), "不可报", "远郊"),
    ("岗位名在庄河办事处→不可报", rec(岗位="花园口（庄河）办事处综合业务工作人员"), "不可报", "远郊"),
    ("旅顺口不在名单→可报", rec(单位="大连市旅顺口区档案馆", 层级="区直"), "可报", None),
    ("长海县→不可报", rec(单位="长海县海洋发展中心"), "不可报", "长海"),
    ("30周岁上限、基准日未满31→可报", rec(其他条件="年龄30周岁以下"), "可报", None, "2028-02-01"),
    ("30周岁上限、基准日已31→不可报", rec(其他条件="年龄30周岁以下"), "不可报", "年龄", "2029-02-01"),
    # 2026 大连复核时发现的漏判：原文写"应征入伍/退出现役"，全句不含"退役"二字
    ("应征入伍+退出现役→定向不可报",
     rec(其他条件="1.须批准入伍时已取得全日制普通高等学校毕业证书；2.从大连市应征入伍且服满2年义务兵役，2025年退出现役"),
     "不可报", "定向"),
    ("残疾人专岗→不可报", rec(其他条件="持有残疾类别为听力、残疾等级为三或四级的残疾人证"), "不可报", "残疾"),
    ("一级运动员资格→不可报", rec(其他条件="取得国家一级运动员及以上资格（竞走项目）"), "不可报", "一级运动员"),
    ("海船船员证书→不可报", rec(其他条件="具有海船船员证书或渔业船员证书"), "不可报", "船员"),
    ("只写“船员资格证书”→不可报", rec(其他条件="具有船员资格证书"), "不可报", "船员"),
    ("法律职业资格A证→不可报", rec(其他条件="具有法律职业资格证书A证"), "不可报", "法律职业资格"),
    ("软考初级及以上→不可报", rec(其他条件="具有初级及以上计算机技术与软件专业技术资格证书"), "不可报", "计算机技术与软件"),
    ("体校执教2年→不可报", rec(其他条件="在地市级及以上体校执教过赛艇项目2年及以上"), "不可报", "执教"),
    # 2026-12 用户肉眼看表发现的漏判：只比"2 年"年限，把领域限定经历判成"你有 6 年就够"
    ("2年及以上工作经历（通用）→可报", rec(工作经历="具有2年及以上工作经历"), "可报", None),
    ("2年及以上信访接待经历→不可报", rec(工作经历="具有2年及以上信访接待相关工作经历"), "不可报", "信访接待"),
    ("市级以上新闻机构采编经历→不可报",
     rec(工作经历="具有2年及以上经国家有关行政部门批准的市级以上新闻机构新闻采编工作经历"), "不可报", "新闻采编"),
    ("只写“相关工作经历”→待确认", rec(工作经历="具有2年及以上相关工作经历"), "待确认", "相关"),
    # 基层工作经历：与总年限分开比对（私企经历按公告口径计入基层，见 screening-rules）
    ("2年及以上基层工作经历（画像8年）→可报", rec(工作经历="具有2年及以上基层工作经历"), "可报", None),
    ("9年及以上基层工作经历（画像8年）→不可报", rec(工作经历="具有9年及以上基层工作经历"), "不可报", "基层"),
    ("只写“会计专业技术资格证书”、画像无证→待确认", rec(其他条件="具有初级及以上会计专业技术资格证书"), "待确认", "资格"),
    ("信息化经历在允许领域内→可报", rec(工作经历="具有2年及以上信息化项目开发运维工作经历"), "可报", None),
    # 相邻专业类：开关状态跟随画像（本人画像已打开 → 待确认；关掉 → 不可报）
    ("专业只写“电子信息类”、画像开启相邻待确认→待确认", rec(专业="本科：电子信息类"), "待确认", "相邻"),
    # 读到公安系统表后才暴露的门槛：性别、人民警察公告级要求、郊县派出所、长期下乡
    ("仅限男性、本人男→可报", rec(其他条件="仅限男性报考"), "可报", None),
    ("公安民警岗→待确认（公告另有时限体能）",
     rec(单位="大连市公安局甘井子分局", 岗位="某派出所人民警察", 其他条件="仅限男性报考"), "待确认", "人民警察"),
    ("备注长期下乡→待确认", rec(备注="需长期下乡，工作强度大"), "待确认", "备注"),
]


TYPE_CASES = [
    ("大连庄河市大数据中心", "数据业务部工作人员", "大数据/信息中心"),
    ("大连市沙河口区西安路街道综合事务服务中心", "社会事务工作人员一", "街道综合事务"),
    ("大连市退役军人服务中心", "信访接待工作人员二", "退役军人服务"),
    ("大连市军队离休退休干部服务中心", "军休文化建设工作人员", "退役军人服务"),
    ("大连金普新区卫生健康局", "财务信息科工作人员", "医疗卫生"),
    ("大连市甘井子区住房和城市建设局", "物业和房屋安全科", "住建与不动产"),
    ("大连市普兰店公证处", "公证员助理", "统计信用与公证"),
    ("大连市住房公积金管理中心", "综合业务岗", "住房公积金"),
    ("大连市科技馆（大连市青少年科技教育中心）", "综合部工作人员", "残联与群团"),
    ("中共大连市甘井子区委党校", "综合事务部工作人员", "党校与档案"),
    ("大连新闻传媒集团", "新闻采编工作人员一", "宣传文化体育"),
    ("大连市财政局", "综合管理岗", "财政税务与审计"),
    ("大连市沙河口区城市更新事务中心", "综合工作人员", "住建与不动产"),
    ("某不认识的单位", "某岗位", "其他"),
]


def main():
    bad = 0
    total = len(CASES) + len(TYPE_CASES) + 5
    for case in CASES:
        name, r, want, kw, *rest = case
        as_of = rest[0] if rest else "2026-02-01"
        got, why = judge(r, PROFILE, as_of[:4], as_of)
        ok = got == want and (not kw or kw in why)
        print(f"{'✅' if ok else '❌'} {name}｜期望 {want} 得到 {got}｜{why}")
        bad += 0 if ok else 1

    assert age_at("1998-01-27", "2026-02-01") == 28, "实岁计算错误"

    # 户籍精确到区县：市→区县三级判定，不能“限某区”一律判不可报
    p_hh = dict(PROFILE, household="大连", household_province="辽宁", household_city="大连",
                household_district="甘井子")
    for name, r, prof, want, kw in [
        ("限甘井子户籍、本人在甘井子→可报", rec(其他条件="限甘井子区户籍"), p_hh, "可报", "甘井子"),
        ("限中山区户籍、本人在甘井子→不可报", rec(其他条件="限中山区户籍"), p_hh, "不可报", "中山"),
        ("限本区户籍、岗位在甘井子、本人甘井子→可报",
         rec(单位="大连市甘井子区财政局", 其他条件="限本区户籍"), p_hh, "可报", "本区"),
        ("限本区户籍、岗位在旅顺口、本人甘井子→不可报",
         rec(单位="大连市旅顺口区财政局", 其他条件="限本区户籍"), p_hh, "不可报", "本区"),
        ("户籍区县未填、限庄河户籍→待确认", rec(其他条件="限庄河市户籍"),
         dict(PROFILE, household_district=""), "待确认", "区县"),
    ]:
        got, why = judge(r, prof, "2026", "2026-02-01")
        ok = got == want and (kw in why)
        print(f"{'✅' if ok else '❌'} {name}｜期望 {want} 得到 {got}｜{why}")
        bad += 0 if ok else 1

    # 画像级差异：基层年限单列、证明材料缺失、已持证书——判据必须跟着画像走，不是跟着岗位走
    p_grass_low = dict(PROFILE, work_years=8, grassroots_work_years=1)
    got, why = judge(rec(工作经历="具有2年及以上基层工作经历"), p_grass_low, "2026", "2026-02-01")
    ok = got == "不可报" and "基层" in why
    print(f"{'✅' if ok else '❌'} 总年限8年但基层1年→不可报｜期望 不可报 得到 {got}｜{why}")
    bad += 0 if ok else 1

    p_no_proof = dict(PROFILE, grassroots_work_years=5, grassroots_proof=[])
    got, why = judge(rec(工作经历="具有2年及以上基层工作经历"), p_no_proof, "2026", "2026-02-01")
    ok = got == "待确认" and "劳动合同" in why
    print(f"{'✅' if ok else '❌'} 基层年限够但无证明材料→待确认｜期望 待确认 得到 {got}｜{why}")
    bad += 0 if ok else 1

    p_cert = dict(PROFILE, certificates=["会计专业技术资格（初级）"])
    got, why = judge(rec(其他条件="具有初级及以上会计专业技术资格证书"), p_cert, "2026", "2026-02-01")
    ok = got == "可报" and "会计" in why
    print(f"{'✅' if ok else '❌'} 持初级会计→会计证书岗可报｜期望 可报 得到 {got}｜{why}")
    bad += 0 if ok else 1

    # 专业口径跟着画像走：金融学画像遇到“计算机类”是专业不符，不能沿用信管画像那套待确认
    p_fin = dict(PROFILE, name="示例金融学考生", majors=["金融学"], major_categories=["金融学类"],
                 pending_major_keywords=["金融", "经济学", "财经", "会计"],
                 treat_adjacent_major_as_pending=False, adjacent_major_categories=[])
    for name, r, want, kw in [
        ("金融学+事业编计算机类→不可报", rec(专业="本科：计算机类；研究生：计算机科学与技术类"),
         "不可报", "专业不符"),
        ("金融学+省考计算机类→不可报", rec(渠道="省考", 专业="本科：计算机科学与技术、网络工程"),
         "不可报", "专业不符"),
        ("金融学+事业编经济学类→待确认", rec(专业="本科：经济学类"), "待确认", "经济学"),
        ("金融学+岗位要金融学→可报", rec(专业="本科：金融学"), "可报", "专业"),
    ]:
        got, why = judge(r, p_fin, "2026", "2026-02-01")
        ok = got == want and kw in why
        print(f"{'✅' if ok else '❌'} {name}｜期望 {want} 得到 {got}｜{why}")
        bad += 0 if ok else 1
        total += 1

    # 渠道口径：同一行（信管画像 + 计算机类）省考按目录硬判，事业编才留待确认
    p_kw = dict(PROFILE, treat_adjacent_major_as_pending=False, adjacent_major_categories=[])
    got_s, _ = judge(rec(渠道="省考", 专业="本科：计算机类"), p_kw, "2026", "2026-02-01")
    got_y, _ = judge(rec(渠道="事业单位", 专业="本科：计算机类"), p_kw, "2026", "2026-02-01")
    ok = got_s == "不可报" and got_y == "待确认"
    print(f"{'✅' if ok else '❌'} 同一专业按渠道分流｜省考 {got_s} / 事业编 {got_y}")
    bad += 0 if ok else 1
    total += 1

    for unit, post, want in TYPE_CASES:
        got = position_type(unit, post)
        ok = got == want
        print(f"{'✅' if ok else '❌'} 类型归组 {unit[:14]}·{post[:10]}｜期望 {want} 得到 {got}")
        bad += 0 if ok else 1

    # 电话核实清单：话术要按待核实项生成，不能所有行都给同一句
    for items, kw in [("①计算机类岗，需电话确认专业归类", "计算机类"),
                      ("①只写“相关工作经历”，需确认是否认本人的行业经历", "相关"),
                      ("①备注有附加要求：需要24小时值班（需本人确认能否接受）", "备注")]:
        q = phone_question(items)
        ok = kw in q
        print(f"{'✅' if ok else '❌'} 话术生成 {items[:12]}｜命中 {kw}")
        bad += 0 if ok else 1

    # 相邻专业类岗（数学类/电子信息类…）必须照原文说类别，不能一律写成“计算机类”
    q_adj = phone_question("①相邻专业类岗（数学类），需电话确认专业归类")
    ok = ("数学类" in q_adj) and ("计算机类" not in q_adj)
    print(f"{'✅' if ok else '❌'} 话术按原文写相邻专业类｜得到 {q_adj[:40]}")
    bad += 0 if ok else 1

    import openpyxl
    wb = openpyxl.Workbook()
    wb.active.title = "可报岗位"
    build_phone_sheet(wb, [
        rec(单位="某省考单位", 岗位="甲岗", 判定="待确认", 年度="2026", 渠道="省考", 人数="2",
            说明="①计算机类岗，需电话确认专业归类", 联系电话="张三\n0411-12345678"),
        rec(单位="某事业编单位", 岗位="乙岗", 判定="待确认", 年度="2026", 渠道="事业单位", 人数="1",
            说明="①只写“相关工作经历”", 联系电话="李四 0411-87654321"),
        rec(单位="上一年单位", 岗位="丙岗", 判定="待确认", 年度="2025", 渠道="省考", 人数="1",
            说明="①计算机类岗，需电话确认专业归类", 联系电话="王五\n0411-1"),
        rec(单位="不该出现的单位", 岗位="丁岗", 判定="可报", 年度="2026", 渠道="省考", 人数="1"),
    ])
    ws = wb["电话核实清单"]
    data = list(ws.iter_rows(min_row=2, values_only=True))
    got_prios = [r[0] for r in data]
    got_units = [r[3] for r in data]
    ok = got_prios == ["P1", "P2", "P3"] and "不该出现的单位" not in got_units
    print(f"{'✅' if ok else '❌'} 电话清单排序/过滤｜{got_prios} {got_units}")
    bad += 0 if ok else 1
    # 按列名定位，不用固定下标——电话清单的列会随新增字段后移
    head = [str(c) for c in next(ws.iter_rows(min_row=1, max_row=1, values_only=True))]
    ci, ti = head.index("联系人"), head.index("电话")
    ok = data[0][ci] == "张三" and "0411-12345678" in str(data[0][ti])
    print(f"{'✅' if ok else '❌'} 联系人/电话拆分｜{data[0][ci]} / {data[0][ti]}")
    bad += 0 if ok else 1

    # 相邻专业类开关：打开才留待确认（默认关闭的情况见 CASES 最后一条）
    p_adj = dict(PROFILE, treat_adjacent_major_as_pending=True,
                 adjacent_major_categories=["电子信息类", "数学类"])
    got, why = judge(rec(专业="本科：电子信息类"), p_adj, "2026", "2026-02-01")
    ok = got == "待确认" and "相邻专业类" in why
    print(f"{'✅' if ok else '❌'} 相邻专业类开关｜期望 待确认 得到 {got}｜{why}")
    bad += 0 if ok else 1
    total += 1

    # 老画像没有 exclude_districts 时，退回"郊县只排乡镇街道、城区保留"的原口径，不能一律判死
    p_legacy = {k: v for k, v in PROFILE.items() if k != "exclude_districts"}
    got, why = judge(rec(单位="庄河市青堆镇人民政府"), p_legacy, "2026", "2026-02-01")
    ok = got == "不可报" and "乡镇" in why
    print(f"{'✅' if ok else '❌'} 老口径 庄河乡镇｜期望 不可报 得到 {got}｜{why}")
    bad += 0 if ok else 1
    total += 1
    got, why = judge(rec(单位="庄河市大数据中心", 层级="县（市）直"), p_legacy, "2026", "2026-02-01")
    ok = got == "可报" and "郊县城区单位" in why
    print(f"{'✅' if ok else '❌'} 老口径 庄河城区｜期望 可报 得到 {got}｜{why}")
    bad += 0 if ok else 1
    total += 1

    # 只有男性的岗位，换个性别画像就必须判死；没填性别要转待确认而不是硬判
    p_f = dict(PROFILE, gender="女")
    got, why = judge(rec(其他条件="仅限男性报考"), p_f, "2026", "2026-02-01")
    ok = got == "不可报" and "限男性" in why
    print(f"{'✅' if ok else '❌'} 仅限男性 + 女性画像｜期望 不可报 得到 {got}｜{why}")
    bad += 0 if ok else 1
    total += 1
    p_x = {k: v for k, v in PROFILE.items() if k != "gender"}
    got, why = judge(rec(其他条件="仅限男性报考"), p_x, "2026", "2026-02-01")
    ok = got == "待确认" and "性别" in why
    print(f"{'✅' if ok else '❌'} 仅限男性 + 未填性别｜期望 待确认 得到 {got}｜{why}")
    bad += 0 if ok else 1
    total += 1

    # 行级地域过滤：省考按系统拆表，文件名不带城市名，只能靠单位名捞
    region_cases = [
        ("系统表里的省厅岗", dict(单位="辽宁省公安厅", 层级="省直", 系统="公安"), "公安系统.xls", False),
        ("系统表里的大连岗", dict(单位="大连市中级人民法院", 层级="市直", 系统="法院"), "法院系统.xls", True),
        ("市表里不打大连前缀的岗", dict(单位="甘井子区市场监管局", 层级="区直", 系统=""), "大连市职位表.xls", True),
        ("别市表里的别市岗", dict(单位="沈阳市财政局", 层级="市直", 系统=""), "沈阳市职位表.xls", False),
    ]
    for name, r, fname, want in region_cases:
        got = bool(row_in_region(r, fname, "大连"))
        ok = got == want
        print(f"{'✅' if ok else '❌'} 地域过滤 {name}｜期望 {want} 得到 {got}")
        bad += 0 if ok else 1
        total += 1

    # 事业编两行合并表头 + .xls 矩阵：表头要认得出，非本市行要滤掉
    mat = [
        ["2026年事业单位公开招聘岗位信息表", None, None, None, None],
        ["招聘单位", "岗位名称", "招聘人数", "招聘条件", None],
        [None, None, None, "学历", "专业"],
        ["大连市大数据中心", "数据业务部", 2, "本科及以上", "计算机类"],
        ["沈阳市财政局", "综合岗", 1, "本科及以上", "不限"],
        ["大连市某医院", "医师", 1, "研究生", "临床医学"],
    ]
    recs = _sydw_rows(mat, "17.综合行政执法.xls", "大连")
    ok = (len(recs) == 2 and {r["单位"] for r in recs} == {"大连市大数据中心", "大连市某医院"}
          and recs[0]["专业"] == "计算机类" and recs[0]["人数"] == "2")
    print(f"{'✅' if ok else '❌'} .xls 两行表头解析｜{[(r['单位'], r['专业']) for r in recs]}")
    bad += 0 if ok else 1
    total += 1

    # 已排除岗位：不可报的行必须连理由留档，可报的不许混进来
    wb2 = openpyxl.Workbook()
    wb2.active.title = "可报岗位"
    build_excluded_sheet(wb2, [
        rec(单位="甲单位", 岗位="岗一", 判定="不可报", 年度="2025", 说明="限应届", 来源文件="大连市职位表.xls"),
        rec(单位="乙单位", 岗位="岗二", 判定="不可报", 年度="2026", 说明="专业不符", 来源文件="法院系统.xls"),
        rec(单位="丙单位", 岗位="岗三", 判定="可报", 年度="2026", 说明="专业命中"),
    ])
    rows2 = list(wb2["已排除岗位"].iter_rows(min_row=2, values_only=True))
    ok = (len(rows2) == 2 and {r[2] for r in rows2} == {"甲单位", "乙单位"}
          and {r[5] for r in rows2} == {"限应届", "专业不符"})
    print(f"{'✅' if ok else '❌'} 已排除岗位子表｜{[(r[2], r[5]) for r in rows2]}")
    bad += 0 if ok else 1
    total += 1

    print(f"\n共 {total} 例，失败 {bad} 例")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
