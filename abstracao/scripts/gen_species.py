#!/usr/bin/env python3
"""gen_species.py — Atualiza species_info.h, evolution.h e level_up_learnsets.h a partir dos JSONs."""

import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
DADOS = ROOT / "abstracao" / "dados"
POKE_DIR = ROOT / "projeto-c" / "src" / "data" / "pokemon"


def write_if_changed(path: Path, content: str) -> bool:
    if path.exists() and path.read_text(encoding="utf-8") == content:
        return False
    path.write_text(content, encoding="utf-8")
    return True


def update_species_info() -> None:
    species = json.loads((DADOS / "species.json").read_text(encoding="utf-8"))
    si_path = POKE_DIR / "species_info.h"
    src = si_path.read_text(encoding="utf-8")

    def repl(m: re.Match) -> str:
        sp_id = m.group(1)
        if sp_id not in species:
            return m.group(0)
        d = species[sp_id]
        bs = d["baseStats"]
        ev = d["evYield"]
        return (
            f"    [{sp_id}] =\n"
            f"    {{\n"
            f"        .baseHP = {bs['hp']},\n"
            f"        .baseAttack = {bs['attack']},\n"
            f"        .baseDefense = {bs['defense']},\n"
            f"        .baseSpeed = {bs['speed']},\n"
            f"        .baseSpAttack = {bs['spAttack']},\n"
            f"        .baseSpDefense = {bs['spDefense']},\n"
            f"        .types = {{{d['types'][0]}, {d['types'][1]}}},\n"
            f"        .catchRate = {d['catchRate']},\n"
            f"        .expYield = {d['expYield']},\n"
            f"        .evYield_HP = {ev['hp']},\n"
            f"        .evYield_Attack = {ev['attack']},\n"
            f"        .evYield_Defense = {ev['defense']},\n"
            f"        .evYield_Speed = {ev['speed']},\n"
            f"        .evYield_SpAttack = {ev['spAttack']},\n"
            f"        .evYield_SpDefense = {ev['spDefense']},\n"
            f"        .itemCommon = {d['itemCommon']},\n"
            f"        .itemRare = {d['itemRare']},\n"
            f"        .genderRatio = {d['genderRatio']},\n"
            f"        .eggCycles = {d['eggCycles']},\n"
            f"        .friendship = {d['friendship']},\n"
            f"        .growthRate = {d['growthRate']},\n"
            f"        .eggGroups = {{{d['eggGroups'][0]}, {d['eggGroups'][1]}}},\n"
            f"        .abilities = {{{d['abilities'][0]}, {d['abilities'][1]}}},\n"
            f"        .safariZoneFleeRate = {d['safariZoneFleeRate']},\n"
            f"        .bodyColor = {d['bodyColor']},\n"
            f"        .noFlip = {d['noFlip']},\n"
            f"    }},"
        )

    updated = re.sub(
        r"^    \[(SPECIES_[A-Z0-9_]+)\]\s*=\s*\n    \{.*?\n    \},",
        repl,
        src,
        flags=re.S | re.M,
    )
    changed = write_if_changed(si_path, updated)
    print(f"species_info.h {'atualizado' if changed else 'já atualizado'}")


def update_evolutions() -> None:
    evos = json.loads((DADOS / "evolutions.json").read_text(encoding="utf-8"))["evolutions"]
    by_sp: dict[str, list[dict]] = defaultdict(list)
    for e in evos:
        by_sp[e["species"]].append(e)

    ev_path = POKE_DIR / "evolution.h"
    lines = [
        "// AUTOGENERADO por gen_species.py a partir de abstracao/dados/evolutions.json",
        "const struct Evolution gEvolutionTable[NUM_SPECIES][EVOS_PER_MON] =",
        "{",
    ]
    for sp_id, items in by_sp.items():
        pad = " " * max(1, 20 - len(sp_id) - 2)
        first = items[0]
        lines.append(f"    [{sp_id}]{pad}= {{{{{first['method']}, {first['param']}, {first['targetSpecies']}}}")
        for extra in items[1:]:
            lines[-1] += ","
            lines.append(f"                            {{{extra['method']}, {extra['param']}, {extra['targetSpecies']}}}")
        lines[-1] += "},"
    lines.append("};")
    changed = write_if_changed(ev_path, "\n".join(lines) + "\n")
    print(f"evolution.h {'atualizado' if changed else 'já atualizado'}")


def update_learnsets() -> None:
    learnsets = json.loads((DADOS / "level_up_learnsets.json").read_text(encoding="utf-8"))["learnsets"]
    ls_path = POKE_DIR / "level_up_learnsets.h"
    lines = [
        "// AUTOGENERADO por gen_species.py a partir de abstracao/dados/level_up_learnsets.json",
        '#define LEVEL_UP_MOVE(lvl, move) ((lvl << 9) | move)',
        "",
    ]
    seen_syms = set()
    for entry in learnsets:
        sym = entry["symbol"]
        if sym in seen_syms:
            continue
        seen_syms.add(sym)
        lines.append(f"static const u16 {sym}[] = {{")
        for m in entry["moves"]:
            lines.append(f"    LEVEL_UP_MOVE({m['level']}, {m['move']}),")
        lines.append("    LEVEL_UP_END")
        lines.append("};")
        lines.append("")
    changed = write_if_changed(ls_path, "\n".join(lines))
    print(f"level_up_learnsets.h {'atualizado' if changed else 'já atualizado'}")


def main() -> int:
    update_species_info()
    update_evolutions()
    update_learnsets()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
