#!/usr/bin/env python3
"""gen_moves.py — Gera projeto-c/src/data/battle_moves.h a partir de abstracao/dados/moves.json."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
MOVES_JSON = ROOT / "abstracao" / "dados" / "moves.json"
OUT = ROOT / "projeto-c" / "src" / "data" / "battle_moves.h"


def main() -> int:
    moves = json.loads(MOVES_JSON.read_text(encoding="utf-8"))
    lines = [
        "// AUTOGENERADO por gen_moves.py a partir de abstracao/dados/moves.json",
        "const struct BattleMove gBattleMoves[MOVES_COUNT] =",
        "{",
        "    [MOVE_NONE] =",
        "    {",
        "        .effect = EFFECT_HIT,",
        "        .power = 0,",
        "        .type = TYPE_NORMAL,",
        "        .accuracy = 0,",
        "        .pp = 0,",
        "        .secondaryEffectChance = 0,",
        "        .target = MOVE_TARGET_SELECTED,",
        "        .priority = 0,",
        "        .flags = 0,",
        "    },",
        "",
    ]
    for mk, v in moves.items():
        lines += [
            f"    [{mk}] =",
            "    {",
            f"        .effect = {v['effect']},",
            f"        .power = {v['power']},",
            f"        .type = {v['type']},",
            f"        .accuracy = {v['accuracy']},",
            f"        .pp = {v['pp']},",
            f"        .secondaryEffectChance = {v['secondaryEffectChance']},",
            f"        .target = {v['target']},",
            f"        .priority = {v['priority']},",
            f"        .flags = {v['flags']},",
            "    },",
            "",
        ]
    lines.append("};")
    content = "\n".join(lines) + "\n"
    if OUT.exists() and OUT.read_text(encoding="utf-8") == content:
        print("battle_moves.h já atualizado")
    else:
        OUT.write_text(content, encoding="utf-8")
        print(f"Gerado battle_moves.h ({len(moves)} golpes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
