#!/usr/bin/env python3
"""gen_types.py — Atualiza gTypeEffectiveness em projeto-c/src/battle_main.c a partir de abstracao/configs/types.json."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
TYPES_JSON = ROOT / "abstracao" / "configs" / "types.json"
BATTLE_MAIN = ROOT / "projeto-c" / "src" / "battle_main.c"

MUL_MAP = {2.0: "TYPE_MUL_SUPER_EFFECTIVE", 0.5: "TYPE_MUL_NOT_EFFECTIVE", 0.0: "TYPE_MUL_NO_EFFECT"}


def main() -> int:
    tdata = json.loads(TYPES_JSON.read_text(encoding="utf-8"))
    eff = tdata["effectiveness"]
    foresight = tdata.get("foresight", [])

    entries = []
    for t in tdata["types"]:
        df = t["name"]
        for atk_t in tdata["types"]:
            atk = atk_t["name"]
            if atk in eff.get(df, {}):
                entries.append(f"    TYPE_{atk}, TYPE_{df}, {MUL_MAP[eff[df][atk]]},")

    # Ordem tradicional (atacante primeiro) mantendo consistência determinística
    lines = ["    // Gerado por gen_types.py a partir de abstracao/configs/types.json"]
    for atk_t in tdata["types"]:
        atk = atk_t["name"]
        for df_t in tdata["types"]:
            df = df_t["name"]
            if atk in eff.get(df, {}):
                lines.append(f"    TYPE_{atk}, TYPE_{df}, {MUL_MAP[eff[df][atk]]},")
    lines.append("    TYPE_FORESIGHT, TYPE_FORESIGHT, TYPE_MUL_NO_EFFECT,")
    for atk, df, mul in foresight:
        lines.append(f"    TYPE_{atk}, TYPE_{df}, TYPE_MUL_{mul},")
    lines.append("    TYPE_ENDTABLE, TYPE_ENDTABLE, TYPE_MUL_NO_EFFECT")

    count = (len(lines) - 1) * 3
    new_block = f"const u8 gTypeEffectiveness[{count}] =\n{{\n" + "\n".join(lines) + "\n};"

    src = BATTLE_MAIN.read_text(encoding="utf-8")
    updated, n = re.subn(r"const u8 gTypeEffectiveness\[\d+\]\s*=\s*\{.*?\};", new_block, src, count=1, flags=re.S)
    if n != 1:
        raise RuntimeError("Não foi possível localizar gTypeEffectiveness em src/battle_main.c")
    if updated != src:
        BATTLE_MAIN.write_text(updated, encoding="utf-8")
        print(f"Atualizado {BATTLE_MAIN.name} ({count} bytes na tabela)")
    else:
        print(f"{BATTLE_MAIN.name} já atualizado")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
