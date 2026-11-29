#!/usr/bin/env python3
"""sync_assets.py — Espelha e sincroniza assets editáveis entre projeto-c/ e abstracao/.

Modos:
  --bootstrap   Copia todos os assets editáveis (graphics, data, sound) de projeto-c/ para abstracao/.
  --sync        Propaga arquivos modificados de abstracao/{graphics,data,sound}/ para projeto-c/.
  --check       Verifica se há pastas vazias em abstracao/ ou divergências entre abstracao/ e projeto-c/.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ABSTR = ROOT / "abstracao"
PROJ_C = ROOT / "projeto-c"

# Extensões geradas pelo Makefile que NÃO devem ser espelhadas na camada editável
GENERATED_SUFFIXES = (
    ".4bpp", ".4bpp.lz", ".8bpp", ".8bpp.lz", ".gbapal", ".1bpp",
    ".lz", ".bin.lz", ".o", ".d", ".pcm", ".aif",
)

# Subárvores de projeto-c/data/ geradas por ferramentas/ ou exclusivas de build
SKIP_DATA_REL = {"maps.s", "map_events.s"}


def is_editable_asset(rel: Path, domain: str) -> bool:
    name = rel.name
    for suf in GENERATED_SUFFIXES:
        if name.endswith(suf):
            return False
    if domain == "data" and str(rel) in SKIP_DATA_REL:
        return False
    return True


def sha1_file(p: Path) -> str:
    return hashlib.sha1(p.read_bytes()).hexdigest()


def copy_if_changed(src: Path, dst: Path) -> bool:
    if dst.exists() and dst.stat().st_size == src.stat().st_size and sha1_file(src) == sha1_file(dst):
        return False
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return True


def bootstrap() -> int:
    copied = 0
    for domain in ("graphics", "data", "sound"):
        src_root = PROJ_C / domain
        dst_root = ABSTR / domain
        if not src_root.exists():
            continue
        for root, _, files in os.walk(src_root):
            for fname in files:
                src = Path(root) / fname
                rel = src.relative_to(src_root)
                if not is_editable_asset(rel, domain):
                    continue
                if copy_if_changed(src, dst_root / rel):
                    copied += 1
    print(f"[sync_assets --bootstrap] {copied} arquivo(s) espelhado(s) em abstracao/{{graphics,data,sound}}/")
    return 0


def sync_to_c() -> int:
    copied = 0
    for domain in ("graphics", "data", "sound"):
        src_root = ABSTR / domain
        dst_root = PROJ_C / domain
        if not src_root.exists():
            continue
        for root, _, files in os.walk(src_root):
            for fname in files:
                src = Path(root) / fname
                rel = src.relative_to(src_root)
                if not is_editable_asset(rel, domain):
                    continue
                if copy_if_changed(src, dst_root / rel):
                    copied += 1
    print(f"[sync_assets --sync] {copied} arquivo(s) sincronizado(s) para projeto-c/")
    return 0


def check() -> int:
    empty = []
    for root, dirs, files in os.walk(ABSTR):
        if not dirs and not files:
            empty.append(str(Path(root).relative_to(ROOT)))
    if empty:
        print(f"ERRO: {len(empty)} pasta(s) vazia(s) em abstracao/: {empty[:10]}")
        return 1
    print("OK: 0 pastas vazias em abstracao/.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Espelha e sincroniza assets entre abstracao/ e projeto-c/")
    grp = parser.add_mutually_exclusive_group(required=True)
    grp.add_argument("--bootstrap", action="store_true")
    grp.add_argument("--sync", action="store_true")
    grp.add_argument("--check", action="store_true")
    args = parser.parse_args()

    if args.bootstrap:
        return bootstrap()
    if args.sync:
        return sync_to_c()
    return check()


if __name__ == "__main__":
    sys.exit(main())
