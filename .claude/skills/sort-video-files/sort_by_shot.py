#!/usr/bin/env python3
"""YouTube用の素材フォルダのファイル名の先頭に、撮った順の番号と日時を付ける。

使い方:
  python3 sort_by_shot.py [フォルダ]          # 下見だけ(名前は変えない)
  python3 sort_by_shot.py [フォルダ] --run    # 実際に名前を変える

- すでに「001_1116-0946_」の形の番号が付いたファイルは、名前を変えない
  (CapCutで使っている素材が見つからなくなるのを防ぐため)
- 新しいファイルは、撮影日時で並べる。いちばん新しい番号より後なら続きの番号、
  途中に入るものは、直前の番号に a, b, c... を付ける(例: 045a_)
- 撮影日時は、写真・動画に記録された作成日(mdls の kMDItemContentCreationDate)。
  無いときは、ファイルの更新日時を使い、下見で「※更新日時」と表示する
- 変えた名前は「名前を戻す一覧.txt」に「新しい名前<TAB>元の名前」で追記する
"""
import os
import re
import subprocess
import sys
import unicodedata
from datetime import datetime, timezone, timedelta

DEFAULT_DIR = os.path.expanduser("~/Movies/YouTube未編集用.素材")
LOG_NAME = "名前を戻す一覧.txt"
JST = timezone(timedelta(hours=9))
NUMBERED = re.compile(r"^(\d{3})([a-z]*)_\d{4}-\d{4}_")


def shot_time(path):
    out = subprocess.run(
        ["mdls", "-raw", "-name", "kMDItemContentCreationDate", path],
        capture_output=True, text=True,
    ).stdout.strip()
    try:
        return datetime.strptime(out, "%Y-%m-%d %H:%M:%S %z"), False
    except ValueError:
        return datetime.fromtimestamp(os.path.getmtime(path), timezone.utc), True


def main():
    args = [a for a in sys.argv[1:] if a != "--run"]
    run = "--run" in sys.argv[1:]
    folder = args[0] if args else DEFAULT_DIR
    os.chdir(folder)

    numbered, new = [], []
    for name in os.listdir("."):
        if name.startswith(".") or name == LOG_NAME or os.path.isdir(name):
            continue
        t, fallback = shot_time(name)
        m = NUMBERED.match(unicodedata.normalize("NFC", name))
        if m:
            numbered.append((t, int(m.group(1)), name))
        else:
            new.append((t, fallback, name))

    if not new:
        print("番号が付いていないファイルはありません。")
        return

    numbered.sort()
    last_num = max((n for _, n, _ in numbered), default=0)
    last_time = max((t for t, _, _ in numbered), default=None)
    used = {unicodedata.normalize("NFC", n) for n in os.listdir(".")}
    plan = []
    letters = {}
    for t, fallback, name in sorted(new):
        stamp = t.astimezone(JST).strftime("%m%d-%H%M")
        if last_time is None or t >= last_time:
            last_num += 1
            last_time = t
            prefix = f"{last_num:03d}"
        else:
            before = [n for nt, n, _ in numbered if nt <= t]
            base = max(before) if before else 0
            i = letters.get(base, 0)
            letters[base] = i + 1
            prefix = f"{base:03d}{chr(ord('a') + i)}"
        new_name = f"{prefix}_{stamp}_{name}"
        if unicodedata.normalize("NFC", new_name) in used:
            print(f"中止: 同じ名前がすでにあります → {new_name}")
            sys.exit(1)
        used.add(unicodedata.normalize("NFC", new_name))
        plan.append((name, new_name, fallback, t.astimezone(JST).year))

    for old, new_name, fallback, year in plan:
        note = "  ※更新日時" if fallback else ""
        print(f"{old}  →  {new_name}  ({year}年){note}")

    if not run:
        print(f"\n下見です({len(plan)}個)。名前はまだ変えていません。")
        return

    with open(LOG_NAME, "a", encoding="utf-8") as log:
        for old, new_name, _, _ in plan:
            if os.path.exists(new_name):
                print(f"飛ばした(同じ名前がある): {new_name}")
                continue
            os.rename(old, new_name)
            log.write(f"{new_name}\t{old}\n")
    print(f"\n{len(plan)}個の名前を変えました。元の名前は {LOG_NAME} にあります。")


if __name__ == "__main__":
    main()
