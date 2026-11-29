#!/usr/bin/env python3
"""gen_items.py — Sincroniza abstracao/dados/items.json -> projeto-c/src/data/items.json."""

import hashlib
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
SRC = ROOT / "abstracao" / "dados" / "items.json"
DST = ROOT / "projeto-c" / "src" / "data" / "items.json"


def main() -> int:
    if DST.exists() and hashlib.sha1(SRC.read_bytes()).hexdigest() == hashlib.sha1(DST.read_bytes()).hexdigest():
        print("items.json já sincronizado")
    else:
        shutil.copy2(SRC, DST)
        print("Sincronizado projeto-c/src/data/items.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
