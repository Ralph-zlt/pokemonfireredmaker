#!/usr/bin/env python3
"""gen_trainers.py — Gera trainer_parties.h e trainers.h a partir de abstracao/dados/trainers.json."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
TR_JSON = ROOT / "abstracao" / "dados" / "trainers.json"
PARTIES_OUT = ROOT / "projeto-c" / "src" / "data" / "trainer_parties.h"
TRAINERS_OUT = ROOT / "projeto-c" / "src" / "data" / "trainers.h"

STRUCT_MAP = {
    "NO_ITEM_DEFAULT_MOVES": "TrainerMonNoItemDefaultMoves",
    "ITEM_DEFAULT_MOVES": "TrainerMonItemDefaultMoves",
    "NO_ITEM_CUSTOM_MOVES": "TrainerMonNoItemCustomMoves",
    "ITEM_CUSTOM_MOVES": "TrainerMonItemCustomMoves",
}


def load_jsonc(path: Path) -> dict:
    raw = path.read_text(encoding="utf-8")
    clean = re.sub(r"^\s*//.*$", "", raw, flags=re.M)
    return json.loads(clean)


def write_if_changed(path: Path, content: str) -> bool:
    if path.exists() and path.read_text(encoding="utf-8") == content:
        return False
    path.write_text(content, encoding="utf-8")
    return True


def main() -> int:
    trainers = load_jsonc(TR_JSON)

    p_lines = ["// AUTOGENERADO por gen_trainers.py a partir de abstracao/dados/trainers.json", ""]
    seen_syms = set()
    for tid, td in trainers.items():
        sym = td.get("partySymbol")
        ptype = td.get("partyType", "NO_ITEM_DEFAULT_MOVES")
        if not sym or sym in seen_syms:
            continue
        seen_syms.add(sym)
        struct_name = STRUCT_MAP[ptype]
        p_lines.append(f"static const struct {struct_name} {sym}[] = {{")
        for m in td.get("party", []):
            p_lines.append("    {")
            p_lines.append(f"        .iv = {m['iv']},")
            p_lines.append(f"        .lvl = {m['lvl']},")
            p_lines.append(f"        .species = {m['species']},")
            if "ITEM_" in ptype and not ptype.startswith("NO_ITEM"):
                p_lines.append(f"        .heldItem = {m.get('heldItem', 'ITEM_NONE')},")
            if "CUSTOM_MOVES" in ptype:
                mvs = list(m.get("moves", []))
                while len(mvs) < 4:
                    mvs.append("MOVE_NONE")
                p_lines.append(f"        .moves = {{{', '.join(mvs[:4])}}},")
            p_lines.append("    },")
        p_lines.append("};")
        p_lines.append("")

    t_lines = [
        "// AUTOGENERADO por gen_trainers.py a partir de abstracao/dados/trainers.json",
        "const struct Trainer gTrainers[] = {",
        "    [TRAINER_NONE] = {",
        "        .trainerClass = TRAINER_CLASS_PKMN_TRAINER,",
        "        .encounterMusic_gender = TRAINER_ENCOUNTER_MUSIC_MALE,",
        "        .trainerPic = TRAINER_PIC_RED,",
        '        .trainerName = _(""),',
        "        .items = {},",
        "        .doubleBattle = FALSE,",
        "        .aiFlags = 0,",
        "        .partySize = 0,",
        "        .party = NULL,",
        "    },",
    ]
    for tid, td in trainers.items():
        items_str = ", ".join(td.get("items", []))
        db_str = "TRUE" if td.get("doubleBattle") else "FALSE"
        ptype = td.get("partyType", "NO_ITEM_DEFAULT_MOVES")
        psym = td.get("partySymbol", "")
        party_expr = f"{ptype}({psym})" if psym else "NULL"
        t_lines += [
            f"    [{tid}] = {{",
            f"        .trainerClass = {td['trainerClass']},",
            f"        .encounterMusic_gender = {td['encounterMusic_gender']},",
            f"        .trainerPic = {td['trainerPic']},",
            f'        .trainerName = _("{td["nome"]}"),',
            f"        .items = {{{items_str}}},",
            f"        .doubleBattle = {db_str},",
            f"        .aiFlags = {td['aiFlags']},",
            f"        .party = {party_expr},",
            "    },",
        ]
    t_lines.append("};")

    c1 = write_if_changed(PARTIES_OUT, "\n".join(p_lines))
    c2 = write_if_changed(TRAINERS_OUT, "\n".join(t_lines) + "\n")
    print(f"trainers: parties={'atualizado' if c1 else 'ok'}, trainers={'atualizado' if c2 else 'ok'} ({len(trainers)} treinadores)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
