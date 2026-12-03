#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
画像登记回归测试：必填校验、文件名分配、姓名/别名解析、写入与覆盖保护。
运行：python3 tests/test_profile_register.py
"""
import json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import profile_register as pr  # noqa: E402

BAD = []


def check(cond, msg):
    print(("✅" if cond else "❌") + " " + msg)
    if not cond:
        BAD.append(msg)


FULL = {
    "birth": "1995-05-10", "education_level": "本科", "degree": "学士", "full_time": True,
    "majors": ["计算机科学与技术"], "major_categories": ["计算机类"], "party_member": False,
    "work_years": 5, "household": "大连", "target_region": "大连",
}


def main():
    # 1. 必填项缺失要报出来，且不写文件
    prof, missing, errors = pr.validate("王五", {"education_level": "本科"})
    check(set(missing) >= {"birth", "degree", "majors", "party_member", "work_years", "household"},
          f"缺项被识别（{len(missing)} 项）")

    # 2. 格式错误要拦
    _, _, errors = pr.validate("王五", dict(FULL, birth="1995/5/10"))
    check(bool(errors), "birth 格式错误被拦")
    _, _, errors = pr.validate("王五", dict(FULL, majors="计算机科学与技术"))
    check(bool(errors), "majors 传字符串被拦")

    # 3. 齐全时能生成画像并补默认值
    prof, missing, errors = pr.validate("王五", FULL)
    check(not missing and not errors, "齐全时无缺项")
    check(prof["exclude_township"] is True and prof["accept_uncertain_major"] is True,
          "默认值已补齐")

    # 4. 在沙箱里测写入：文件分配、索引、别名、覆盖保护
    with tempfile.TemporaryDirectory() as td:
        pr.ROOT = td
        pr.REF = os.path.join(td, "references")
        pr.DEFAULT_PROFILE = os.path.join(pr.REF, "profile.json")
        pr.PEOPLE_DIR = os.path.join(pr.REF, "profiles")
        pr.INDEX = os.path.join(pr.PEOPLE_DIR, "index.json")
        os.makedirs(pr.PEOPLE_DIR)
        json.dump({"name": "本人", "birth": "1998-01-27"}, open(pr.DEFAULT_PROFILE, "w"), ensure_ascii=False)
        idx = {"default": {"name": "本人", "file": "references/profile.json"},
               "people": [{"name": "本人", "aliases": ["我"], "file": "references/profile.json"}]}
        pr.save_index(idx)

        for argv, expect_ok in (
            (["--save", "--name", "张三", "--alias", "三哥", "--answers-json", json.dumps(FULL, ensure_ascii=False)], True),
            (["--save", "--name", "张三", "--answers-json", json.dumps(FULL, ensure_ascii=False)], False),  # 重复登记要拦
        ):
            sys.argv = ["profile_register.py"] + argv
            try:
                pr.main()
                ok = True
            except SystemExit as e:
                ok = e.code == 0
            check(ok == expect_ok, f"登记 {argv[2]} → {'成功' if expect_ok else '被拦'}")

        idx = pr.load_index()
        p, _ = pr.find_person(idx, "三哥")
        check(bool(p) and p["file"].endswith("p2.json"), "别名解析到 p2.json")
        saved = json.load(open(os.path.join(td, "references", "profiles", "p2.json")))
        check(saved["majors"] == ["计算机科学与技术"] and saved["name"] == "张三", "画像内容正确")

        p, is_default = pr.find_person(idx, "我")
        check(p and is_default, "『我』解析到默认画像")

    print(f"\n失败 {len(BAD)} 项")
    sys.exit(1 if BAD else 0)


if __name__ == "__main__":
    main()
