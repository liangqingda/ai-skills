#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
交付物归属核对（只读，不删除任何文件）。

用法：
  lark-cli drive files list --params '{"folder_token":"<文件夹>"}' > sheets.json
  python3 scripts/ownership_check.py --sheets-json sheets.json --person 我 --keep-token <新表token>

输出四桶：
  keep_new  本次新表（保留）
  mine_old  本人历史版本（核对后可删）
  others    别人的表（不动）
  unknown   匹配不到登记人（人工确认，不擅自删）
"""
import argparse, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ownership import classify  # noqa: E402
from profile_register import load_index  # noqa: E402


def read_sheets(path):
    raw = sys.stdin.read() if path == "-" else open(path, encoding="utf-8").read()
    data = json.loads(raw)
    if isinstance(data, dict):
        return data.get("data", {}).get("files", [])
    return data if isinstance(data, list) else []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--person", default="我", help="当前执行人：姓名 / 别名 / 画像文件路径")
    ap.add_argument("--sheets-json", required=True, help="文件夹列表 JSON（- 读 stdin）")
    ap.add_argument("--keep-token", default=None, help="本次新表 token，归入 keep_new")
    ap.add_argument("--json", action="store_true", help="只输出分类 JSON")
    a = ap.parse_args()

    idx = load_index()
    sheets = read_sheets(a.sheets_json)
    buckets = classify(idx, a.person, sheets, keep_token=a.keep_token)

    if a.json:
        print(json.dumps(buckets, ensure_ascii=False, indent=2))
        return

    labels = [("keep_new", "本次新表（保留）"), ("mine_old", "本人历史版本（核对后可删）"),
              ("others", "别人的表（不动）"), ("unknown", "未匹配登记人（人工确认，不删）")]
    for key, title in labels:
        items = buckets[key]
        print(f"\n【{title}】{len(items)} 条")
        for s in items:
            owner = f"｜归属：{s['owner']}" if s.get("owner") else ""
            print(f"  - {s.get('name')}  {s.get('token')}{owner}")
    total = sum(len(v) for v in buckets.values())
    print(f"\n合计 {total} 条；unknown 与 others 不在本次清理范围。")


if __name__ == "__main__":
    main()
