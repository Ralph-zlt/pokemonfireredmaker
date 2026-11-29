#!/usr/bin/env python3
"""build.py — Orquestra sync_assets -> geradores C -> sync_md (--export)."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "abstracao" / "scripts"
TOOLS = ROOT / "ferramentas"

GENERATORS = [
    ("types", "gen_types.py"),
    ("species", "gen_species.py"),
    ("moves", "gen_moves.py"),
    ("items", "gen_items.py"),
    ("encounters", "gen_encounters.py"),
    ("trainers", "gen_trainers.py"),
    ("texts", "gen_texts.py"),
]


def run_step(cmd: list[str], label: str) -> bool:
    res = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if res.returncode != 0:
        print(f"  ❌ {label} falhou:\n{res.stdout}\n{res.stderr}")
        return False
    if res.stdout.strip():
        for line in res.stdout.strip().splitlines():
            print(f"  {line}")
    return True


def main() -> int:
    print("=== [build] Sincronizando assets editáveis ===")
    if not run_step([sys.executable, str(TOOLS / "sync_assets.py"), "--sync"], "sync_assets"):
        return 1

    print("=== [build] Gerando código C a partir dos JSONs ===")
    for name, script in GENERATORS:
        if not run_step([sys.executable, str(SCRIPTS / script)], name):
            return 1

    print("=== [build] Atualizando espelho legível abstracao/dados_md/ ===")
    if not run_step([sys.executable, str(TOOLS / "sync_md.py"), "--export"], "sync_md"):
        return 1

    print("✅ build.py concluído!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
