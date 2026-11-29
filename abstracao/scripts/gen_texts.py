#!/usr/bin/env python3
"""gen_texts.py — Atualiza pokedex_text_fr.h e pokedex_text_lg.h a partir de abstracao/dados/texts/*.json."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
TEXTS = ROOT / "abstracao" / "dados" / "texts"
POKE_DIR = ROOT / "projeto-c" / "src" / "data" / "pokemon"


def write_if_changed(path: Path, content: str) -> bool:
    if path.exists() and path.read_text(encoding="utf-8") == content:
        return False
    path.write_text(content, encoding="utf-8")
    return True


def main() -> int:
    for fname in ("pokedex_text_fr", "pokedex_text_lg"):
        data = json.loads((TEXTS / f"{fname}.json").read_text(encoding="utf-8"))["texts"]
        lines = [f"// AUTOGENERADO por gen_texts.py a partir de abstracao/dados/texts/{fname}.json", ""]
        for entry in data:
            sym = entry["symbol"]
            lns = entry.get("lines", [])
            if not lns:
                lines.append(f'const u8 {sym}[] = _("");')
            else:
                lines.append(f"const u8 {sym}[] = _(")
                for ln in lns:
                    lines.append(f'    "{ln}"')
                lines[-1] += ");"
            lines.append("")
        out = POKE_DIR / f"{fname}.h"
        changed = write_if_changed(out, "\n".join(lines))
        print(f"{fname}.h {'atualizado' if changed else 'já atualizado'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
