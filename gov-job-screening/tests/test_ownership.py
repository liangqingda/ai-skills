#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
归属核对回归测试：命名解析、四桶分类、别名与旧版兼容。
运行：python3 tests/test_ownership.py
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
from ownership import classify, parse_title, delivery_title  # noqa: E402

IDX = {
    "default": {"name": "梁青达", "file": "references/profile.json"},
    "people": [
        {"name": "梁青达", "aliases": ["我", "本人", "自己"], "file": "references/profile.json"},
        {"name": "张三", "aliases": [], "file": "references/profiles/p2.json"},
    ],
}


def sheet(name, token):
    return {"name": name, "token": token, "type": "sheet"}


CASES = [
    # (名称, 期望桶, 备注)
    ("大连可报岗位清单（2025-2026） - 梁青达", "mine_old", "标准后缀归本人"),
    ("大连可报岗位清单（2025-2026） - 我", "mine_old", "别名后缀归本人"),
    ("大连可报岗位清单（2025-2026） - 张三", "others", "别人后缀不动"),
    ("张三 可报岗位清单（2025-2026）", "others", "旧版前缀归别人"),
    ("大连可报岗位清单（2025-2026）", "mine_old", "旧版无后缀归本人"),
    ("2026年工作计划", "unknown", "与清单无关的文件不归类"),
]


def main():
    bad = 0
    for name, want, note in CASES:
        buckets = classify(IDX, "我", [sheet(name, "t-" + name[:6])])
        got = next(k for k, v in buckets.items() if v)
        ok = got == want
        print(f"{'✅' if ok else '❌'} {note}｜{name}｜期望 {want} 得到 {got}")
        bad += 0 if ok else 1

    # 本次新表按 token 归入 keep_new，即使名字是本人
    buckets = classify(IDX, "我", [sheet("大连可报岗位清单（2025-2026） - 梁青达", "new-token")],
                       keep_token="new-token")
    ok = len(buckets["keep_new"]) == 1 and not buckets["mine_old"]
    print(f"{'✅' if ok else '❌'} 新表 token 归入 keep_new")
    bad += 0 if ok else 1

    base, person = parse_title("大连可报岗位清单（2025-2026） - 梁青达")
    ok = base == "大连可报岗位清单（2025-2026）" and person == "梁青达"
    print(f"{'✅' if ok else '❌'} 后缀解析｜{base}｜{person}")
    bad += 0 if ok else 1

    title = delivery_title("梁青达", "2025-2026")
    ok = title == "大连可报岗位清单（2025-2026） - 梁青达"
    print(f"{'✅' if ok else '❌'} 交付名生成｜{title}")
    bad += 0 if ok else 1

    print(f"\n共 {len(CASES) + 3} 例，失败 {bad} 例")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
