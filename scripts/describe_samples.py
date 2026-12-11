"""Ringkas struktur setiap sampel JSON di samples/: kunci, tipe, dan contoh nilai."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def short(v, n=90):
    s = json.dumps(v, ensure_ascii=False) if not isinstance(v, str) else repr(v)
    return s if len(s) <= n else s[:n] + f"... ({len(v) if isinstance(v, str) else ''} ch)"


def walk(v, path="", depth=0, max_depth=5):
    pad = "  " * depth
    if isinstance(v, dict):
        if depth >= max_depth:
            print(f"{pad}{path}: dict({len(v)} kunci)")
            return
        print(f"{pad}{path or '(root)'}: dict")
        for k, x in v.items():
            walk(x, k, depth + 1, max_depth)
    elif isinstance(v, list):
        print(f"{pad}{path}: list[{len(v)}]")
        if v:
            walk(v[0], "[0]", depth + 1, max_depth)
    else:
        print(f"{pad}{path}: {type(v).__name__} = {short(v)}")


for f in sorted((ROOT / "samples").glob("*.json")):
    if f.name.endswith(".meta.json"):
        continue
    d = json.loads(f.read_text(encoding="utf-8"))
    print("=" * 80)
    print(f.name, "| HTTP", d["_meta"]["status_code"])
    walk(d["body"])
