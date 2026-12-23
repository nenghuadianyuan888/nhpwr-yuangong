# -*- coding: utf-8 -*-
"""每日把草稿箱里的前 N 条转为正式发布（只改计数，正文由 build.py 渲染）。

用法：python3 scripts/publish_drafts.py --count 10 [--lang zh|en|both]
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "_build", "drafts")


def main():
    count = 10
    lang = "both"
    args = sys.argv[1:]
    if "--count" in args:
        count = int(args[args.index("--count") + 1])
    if "--lang" in args:
        lang = args[args.index("--lang") + 1]

    sp = os.path.join(D, "state.json")
    try:
        st = json.load(open(sp, encoding="utf-8"))
    except Exception:
        st = {}
    st.setdefault("zh", 0)
    st.setdefault("en", 0)

    langs = ["zh", "en"] if lang == "both" else [lang]
    for lg in langs:
        qp = os.path.join(D, f"queue-{lg}.jsonl")
        if not os.path.isfile(qp):
            print(f"{lg}: no queue")
            continue
        total = sum(1 for line in open(qp, encoding="utf-8") if line.strip())
        before = int(st.get(lg, 0))
        st[lg] = min(total, before + count)
        print(f"{lg}: {before} -> {st[lg]} / {total}")

    os.makedirs(D, exist_ok=True)
    json.dump(st, open(sp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
