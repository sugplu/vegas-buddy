#!/usr/bin/env python3
"""Change, add or remove single keys of i18n/en.json without reformatting the file (one key per line).

  python3 tools/i18n_set.py key "English words"        set (or add at the end of its namespace)
  python3 tools/i18n_set.py --del key [key ...]         remove
  python3 tools/i18n_set.py --file changes.json         {"key": "words" | null, ...}
"""
import json, os, re, sys

PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "i18n", "en.json")


def apply(changes):
    lines = open(PATH, encoding="utf-8").read().split("\n")
    key_of = lambda ln: (re.match(r'^\s*"((?:[^"\\]|\\.)+)":', ln) or [None, None])[1]  # noqa: E731
    idx = {key_of(ln): i for i, ln in enumerate(lines) if key_of(ln)}
    for k, v in changes.items():
        if v is None:
            if k in idx:
                lines[idx[k]] = None
            continue
        row = f' {json.dumps(k, ensure_ascii=False)}: {json.dumps(v, ensure_ascii=False)},'
        if k in idx:
            lines[idx[k]] = row
        else:
            ns = k.rsplit(".", 1)[0] + "."
            same = [i for kk, i in idx.items() if kk.startswith(ns)]
            at = (max(same) if same else max(idx.values())) + 1
            lines.insert(at, row)
            idx = {key_of(ln): i for i, ln in enumerate(lines) if ln is not None and key_of(ln)}
    lines = [ln for ln in lines if ln is not None]
    last = max(i for i, ln in enumerate(lines) if key_of(ln))   # the last entry carries no comma
    for i, ln in enumerate(lines):
        if key_of(ln):
            lines[i] = ln.rstrip().rstrip(",") + ("" if i == last else ",")
    text = "\n".join(lines)
    json.loads(text)
    open(PATH, "w", encoding="utf-8").write(text)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "--del":
        apply({k: None for k in a[1:]})
    elif a and a[0] == "--file":
        apply(json.load(open(a[1], encoding="utf-8")))
    elif len(a) == 2:
        apply({a[0]: a[1]})
    else:
        sys.exit(__doc__)
