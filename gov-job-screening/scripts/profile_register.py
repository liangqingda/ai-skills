#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
人员画像登记：管理“谁在被筛选”。

  * 默认查本人：references/profile.json
  * 别人：references/profiles/pN.json，由 references/profiles/index.json 索引
  * 名字解析：--path 张三 → 打印该人的 profile 路径（给 screen_positions.py --profile 用）
  * 登记：--save --name 张三 --answers-json '{...}' 或 --answers ./a.json
  * 询问：--template 输出需要问的字段清单与说明

用法：
  python3 scripts/profile_register.py --list
  python3 scripts/profile_register.py --template
  python3 scripts/profile_register.py --path 张三
  python3 scripts/profile_register.py --save --name 张三 --relation 同事 --answers ./a.json
"""
import argparse, datetime, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(ROOT, "references")
DEFAULT_PROFILE = os.path.join(REF, "profile.json")
PEOPLE_DIR = os.path.join(REF, "profiles")
INDEX = os.path.join(PEOPLE_DIR, "index.json")

# 登记时逐项问用户的问题；required=False 的可以跳过，脚本补默认值
QUESTIONS = [
    ("birth", "出生年月日（YYYY-MM-DD，精确到日）", True, "决定“30/35 周岁以下”能不能报，按报名期算实岁"),
    ("education_level", "最高学历（如 本科 / 硕士研究生）", True, "岗位写“本科及以上”时可报"),
    ("degree", "学位（如 学士 / 硕士 / 无）", True, "岗位写“学士及以上”时可报"),
    ("full_time", "是否全日制（true/false）", True, "部分岗位限全日制"),
    ("majors", "毕业证上的专业全称（可多个，数组）", True, "专业精确命中；请照毕业证原文填"),
    ("major_categories", "该专业所属类别（如 管理科学与工程类，数组，可空）", False, "岗位写“XX类”时命中"),
    ("party_member", "是否中共党员（含预备，true/false）", True, "排除要求党员的岗位"),
    ("gender", "性别（男 / 女）", False, "公安等岗位常写“仅限男性报考”，缺这项只能记待确认"),
    ("work_years", "可认定的工作年限（整数）", True, "排除“2 年以上经历”类硬门槛"),
    ("grassroots_work_years", "其中基层工作经历年限（整数，可空；各类企业含私企、事业单位经历都算，仅排除在校实习与市级以上机关借调）", False, "岗位要求“X 年基层工作经历”时比对；不填则按总年限计"),
    ("grassroots_proof", "基层经历证明材料（数组：劳动合同/社保记录/工作证明，可空）", False, "年限达标但拿不出证明材料，只能记待确认"),
    ("household", "户籍所在地（写到区县/旗，如 内蒙古赤峰市敖汉旗；只写“大连”会判不出区县户籍岗）", True, "限本地/限某区县户籍时逐级比对"),
    ("household_district", "户籍所在区县（如 甘井子 / 敖汉旗，可空）", False, "“限本区县户籍”类岗位靠它判，不填只能记待确认"),
    ("target_region", "目标城市（只考这里，如 大连）", True, "只读该市岗位表；筛选范围由它决定"),
    ("exclude_districts", "整区县排除的地域（数组，如 长海/庄河/瓦房店；城区乡镇一并排除）", False, "通勤成本是硬约束，命中即判不可报；不填则一个区县都不排"),
    ("excluded_area_keywords", "老口径：不接受的区县（数组，可空，仅排其乡镇街道）", False, "仅当 exclude_districts 未配置时生效"),
    ("exclude_township", "是否排除郊县乡镇街道（默认 true）", False, "乡镇岗服务期长、通勤远"),
    ("certificates", "已有证书（数组，可空）", False, "资格证类岗位判断"),
    ("accept_uncertain_major", "是否保留“待确认”的相邻专业岗（默认 true）", False, "计算机类等相邻专业岗是否列出"),
    ("pending_major_keywords", "岗位专业写法里可能被本单位放宽的存疑词（数组，如 计算机/经济学/会计；可空）", False, "事业编命中即记待确认，省考按目录硬判；空数组表示不保留"),
]

DEFAULTS = {
    "major_categories": [],
    "excluded_area_keywords": [],
    "exclude_districts": [],
    "exclude_township": True,
    "certificates": [],
    "accept_uncertain_major": True,
    "has_continuous_social_insurance": True,
    "grassroots_proof": [],
}


def rel(p):
    return os.path.relpath(p, ROOT)


def load_json(path, fallback=None):
    if not os.path.exists(path):
        return fallback
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_index():
    idx = load_json(INDEX)
    if not idx:
        idx = {"default": {"name": load_json(DEFAULT_PROFILE, {}).get("name", "本人"),
                           "file": rel(DEFAULT_PROFILE)},
               "people": []}
        if os.path.exists(DEFAULT_PROFILE):
            me = load_json(DEFAULT_PROFILE, {})
            idx["people"] = [{
                "name": me.get("name", "本人"),
                "aliases": ["我", "本人", "自己"],
                "file": rel(DEFAULT_PROFILE),
                "relation": "本人",
                "updated": datetime.date.today().isoformat(),
            }]
    return idx


def save_index(idx):
    os.makedirs(PEOPLE_DIR, exist_ok=True)
    with open(INDEX, "w", encoding="utf-8") as f:
        json.dump(idx, f, ensure_ascii=False, indent=2)


def find_person(idx, name):
    name = (name or "").strip()
    if not name or name in ("我", "本人", "自己", "默认"):
        return idx.get("default", {}), True
    for p in idx.get("people", []):
        if name == p.get("name") or name in (p.get("aliases") or []):
            return p, False
    return None, False


def next_file(idx):
    used = {p.get("file") for p in idx.get("people", [])}
    n = 2
    while rel(os.path.join(PEOPLE_DIR, f"p{n}.json")) in used:
        n += 1
    return rel(os.path.join(PEOPLE_DIR, f"p{n}.json"))


def validate(name, answers, force=False):
    """校验必填项；返回 (规范化后的 profile, 缺失字段列表, 错误列表)"""
    missing = [k for k, _, req, _ in QUESTIONS if req and not answers.get(k) and answers.get(k) is not False]
    errors = []
    if not name:
        errors.append("缺少 --name")
    if answers.get("birth"):
        try:
            datetime.date.fromisoformat(str(answers["birth"]))
        except ValueError:
            errors.append(f"birth 格式应为 YYYY-MM-DD：{answers['birth']}")
    if answers.get("majors") and not isinstance(answers["majors"], list):
        errors.append("majors 应为数组，如 [\"信息管理与信息系统\"]")
    if answers.get("work_years") is not None:
        try:
            answers["work_years"] = int(answers["work_years"])
        except (TypeError, ValueError):
            errors.append(f"work_years 应为整数：{answers.get('work_years')}")
    prof = dict(DEFAULTS)
    prof.update({k: v for k, v in answers.items() if v is not None})
    prof["name"] = name
    prof["updated"] = datetime.date.today().isoformat()
    return prof, missing, errors


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true", help="列出已登记的人")
    ap.add_argument("--template", action="store_true", help="输出需要询问的字段清单")
    ap.add_argument("--path", help="解析某人 → 打印其 profile 文件路径")
    ap.add_argument("--show", help="打印某人的完整画像")
    ap.add_argument("--save", action="store_true", help="登记 / 更新一个人的画像")
    ap.add_argument("--name", help="姓名（登记时必填）")
    ap.add_argument("--alias", default="", help="别名，逗号分隔")
    ap.add_argument("--relation", default="", help="与本人的关系，如 同事 / 家人")
    ap.add_argument("--answers", help="答案 JSON 文件")
    ap.add_argument("--answers-json", help="答案 JSON 字符串")
    ap.add_argument("--force", action="store_true", help="已登记的人覆盖更新")
    ap.add_argument("--copy-filters", help="沿用某人的筛选口径（目标城市、排除区县、乡镇开关），如 --copy-filters 梁青达")
    a = ap.parse_args()

    idx = load_index()

    if a.template:
        print(json.dumps({"questions": [
            {"field": k, "question": q, "required": req, "why": why} for k, q, req, why in QUESTIONS
        ]}, ensure_ascii=False, indent=2))
        return

    if a.list:
        print(json.dumps(idx, ensure_ascii=False, indent=2))
        return

    if a.path:
        p, is_default = find_person(idx, a.path)
        if not p:
            sys.exit(f"未登记：{a.path}（先 --save 登记，或确认名字）")
        print(os.path.join(ROOT, p["file"]))
        return

    if a.show:
        p, _ = find_person(idx, a.show)
        if not p:
            sys.exit(f"未登记：{a.show}")
        print(json.dumps(load_json(os.path.join(ROOT, p["file"])), ensure_ascii=False, indent=2))
        return

    if not a.save:
        ap.print_help()
        return

    answers = {}
    if a.answers:
        answers = load_json(a.answers, {})
    elif a.answers_json:
        answers = json.loads(a.answers_json)

    # 一家人常常“考同一个城市、排除同样的区县”，逐项重问没有意义
    if a.copy_filters:
        src, _ = find_person(idx, a.copy_filters)
        if not src:
            sys.exit(f"找不到要沿用筛选口径的画像：{a.copy_filters}")
        base = load_json(os.path.join(ROOT, src["file"]), {})
        for k in ("target_region", "exclude_districts", "excluded_area_keywords", "exclude_township"):
            if answers.get(k) in (None, "", []):
                answers[k] = base.get(k)
        print(f"已沿用 {a.copy_filters} 的筛选口径：目标城市 {answers.get('target_region')}，"
              f"排除 {answers.get('exclude_districts')}", file=sys.stderr)

    prof, missing, errors = validate(a.name, answers, a.force)
    if missing or errors:
        print(json.dumps({"ok": False, "missing": missing, "errors": errors,
                          "hint": "补齐后用 --answers-json 或 --answers 重新 --save"},
                         ensure_ascii=False, indent=2))
        sys.exit(1)

    existing, is_default = find_person(idx, a.name)
    if existing and not is_default and not a.force:
        print(json.dumps({"ok": False, "exists": True, "file": existing["file"],
                          "hint": "该人已登记，改画像请加 --force，或直接编辑其文件"},
                         ensure_ascii=False, indent=2))
        sys.exit(1)

    if existing:
        file_rel = existing["file"]
        existing.update({
            "name": a.name,
            "aliases": sorted(set((existing.get("aliases") or []) +
                                  [x.strip() for x in a.alias.split(",") if x.strip()])),
            "relation": a.relation or existing.get("relation", ""),
            "updated": prof["updated"],
        })
        if is_default:
            idx["default"]["name"] = a.name
    else:
        file_rel = next_file(idx)
        idx.setdefault("people", []).append({
            "name": a.name,
            "aliases": [x.strip() for x in a.alias.split(",") if x.strip()],
            "file": file_rel,
            "relation": a.relation,
            "updated": prof["updated"],
        })

    path = os.path.join(ROOT, file_rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(prof, f, ensure_ascii=False, indent=2)
    save_index(idx)
    print(json.dumps({"ok": True, "name": a.name, "file": file_rel,
                      "updated": prof["updated"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:
        sys.stdout.close()
