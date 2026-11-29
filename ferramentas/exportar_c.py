#!/usr/bin/env python3
"""exportar_c.py — Extrai os dados C/JSON vanilla de projeto-c/ para abstracao/{configs,dados}/.

Uso:
  python3 ferramentas/exportar_c.py
"""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROJ_C = ROOT / "projeto-c"
ABSTR = ROOT / "abstracao"
CONFIGS = ABSTR / "configs"
DADOS = ABSTR / "dados"
TEXTS = DADOS / "texts"


def save_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def export_types() -> None:
    # Types from include/constants/pokemon.h
    poke_h = (PROJ_C / "include/constants/pokemon.h").read_text(encoding="utf-8")
    types_list = []
    for name, tid in re.findall(r"#define\s+TYPE_([A-Z0-9_]+)\s+(\d+)", poke_h):
        if name == "MYSTERY":
            file_name = "mystery.png"
        else:
            file_name = f"{name.lower()}.png"
        types_list.append({"id": int(tid), "name": name, "file": file_name})

    # Effectiveness from src/battle_main.c
    bm = (PROJ_C / "src/battle_main.c").read_text(encoding="utf-8")
    m = re.search(r"const u8 gTypeEffectiveness\[\d+\]\s*=\s*\{(.*?)\};", bm, re.S)
    if not m:
        raise RuntimeError("gTypeEffectiveness não encontrado em src/battle_main.c")
    eff: dict[str, dict[str, float]] = {t["name"]: {} for t in types_list}
    foresight_pairs: list[list[str]] = []
    in_foresight = False
    mult_map = {"SUPER_EFFECTIVE": 2.0, "NOT_EFFECTIVE": 0.5, "NO_EFFECT": 0.0}
    for atk, df, mul in re.findall(r"TYPE_(\w+)\s*,\s*TYPE_(\w+)\s*,\s*(?:TYPE_MUL_(\w+)|0)", m.group(1)):
        if atk == "ENDTABLE":
            break
        if atk == "FORESIGHT":
            in_foresight = True
            continue
        if in_foresight:
            foresight_pairs.append([atk, df, mul])
        else:
            eff.setdefault(df, {})[atk] = mult_map[mul]

    save_json(CONFIGS / "types.json", {
        "types": types_list,
        "effectiveness": eff,
        "foresight": foresight_pairs,
    })
    print(f"  [export] configs/types.json ({len(types_list)} tipos)")


def export_abilities() -> None:
    ab_h = (PROJ_C / "include/constants/abilities.h").read_text(encoding="utf-8")
    abilities = []
    for name, aid in re.findall(r"#define\s+(ABILITY_[A-Z0-9_]+)\s+(\d+)", ab_h):
        if name == "ABILITIES_COUNT":
            continue
        abilities.append({"id": int(aid), "const_name": name, "name": name.removeprefix("ABILITY_").replace("_", " ").title()})
    save_json(CONFIGS / "abilities.json", {"abilities": abilities})
    print(f"  [export] configs/abilities.json ({len(abilities)} habilidades)")


def export_species_and_dex() -> None:
    sp_h = (PROJ_C / "include/constants/species.h").read_text(encoding="utf-8")
    sp_order = []
    for name, sid in re.findall(r"#define\s+(SPECIES_[A-Z0-9_]+)\s+(\d+)", sp_h):
        if name in ("SPECIES_NONE", "SPECIES_EGG") or name.startswith("SPECIES_OLD_UNOWN_") or name.startswith("NUM_"):
            continue
        sp_order.append((int(sid), name))
    sp_order.sort()

    # National dex mapping in include/constants/pokedex.h
    pd_h = (PROJ_C / "include/constants/pokedex.h").read_text(encoding="utf-8")
    dex_map = {f"SPECIES_{n}": int(d) for n, d in re.findall(r"NATIONAL_DEX_([A-Z0-9_]+)\s*=\s*(\d+)", pd_h)}
    # Fallback sequential index if enum has no explicit = N
    if not dex_map:
        m = re.search(r"enum\s*\{(.*?)\};", pd_h, re.S)
        if m:
            names = re.findall(r"NATIONAL_DEX_([A-Z0-9_]+)", m.group(1))
            for idx, n in enumerate(names):
                if n != "NONE":
                    dex_map[f"SPECIES_{n}"] = idx

    # Parse species_info.h
    si_txt = (PROJ_C / "src/data/pokemon/species_info.h").read_text(encoding="utf-8")
    species_dict = {}
    for m in re.finditer(r"^\s{4}\[(SPECIES_[A-Z0-9_]+)\]\s*=\s*\n\s{4}\{(.*?)\n\s{4}\},", si_txt, re.S | re.M):
        sp_id, body = m.group(1), m.group(2)
        if sp_id == "SPECIES_NONE" or sp_id.startswith("SPECIES_OLD_UNOWN_"):
            continue
        f: dict[str, str] = {}
        for lm in re.finditer(r"\.(\w+)\s*=\s*(.+?),?\s*$", body, re.M):
            f[lm.group(1)] = lm.group(2).rstrip(",")

        def brace_pair(s: str) -> list[str]:
            return [x.strip() for x in s.strip("{}").split(",") if x.strip()]

        species_dict[sp_id] = {
            "dex": dex_map.get(sp_id, 0),
            "types": brace_pair(f["types"]),
            "baseStats": {
                "hp": int(f["baseHP"]),
                "attack": int(f["baseAttack"]),
                "defense": int(f["baseDefense"]),
                "speed": int(f["baseSpeed"]),
                "spAttack": int(f["baseSpAttack"]),
                "spDefense": int(f["baseSpDefense"]),
            },
            "abilities": brace_pair(f["abilities"]),
            "catchRate": int(f["catchRate"]),
            "expYield": int(f["expYield"]),
            "evYield": {
                "hp": int(f["evYield_HP"]),
                "attack": int(f["evYield_Attack"]),
                "defense": int(f["evYield_Defense"]),
                "speed": int(f["evYield_Speed"]),
                "spAttack": int(f["evYield_SpAttack"]),
                "spDefense": int(f["evYield_SpDefense"]),
            },
            "itemCommon": f["itemCommon"],
            "itemRare": f["itemRare"],
            "genderRatio": f["genderRatio"],
            "eggCycles": int(f["eggCycles"]),
            "friendship": int(f["friendship"]),
            "growthRate": f["growthRate"],
            "eggGroups": brace_pair(f["eggGroups"]),
            "safariZoneFleeRate": int(f["safariZoneFleeRate"]),
            "bodyColor": f["bodyColor"],
            "noFlip": f["noFlip"],
        }

    allowed = [name for _, name in sp_order if name in species_dict]
    save_json(CONFIGS / "capturable_species.json", {"allowed_species": allowed})
    save_json(DADOS / "species.json", species_dict)
    print(f"  [export] dados/species.json + configs/capturable_species.json ({len(allowed)} espécies)")


def export_evolutions() -> None:
    ev_txt = (PROJ_C / "src/data/pokemon/evolution.h").read_text(encoding="utf-8")
    evos = []
    for m in re.finditer(r"\[(SPECIES_[A-Z0-9_]+)\]\s*=\s*\{(.*?)\},", ev_txt, re.S):
        sp_id, body = m.group(1), m.group(2)
        for em in re.finditer(r"\{([A-Z0-9_]+)\s*,\s*([^,]+)\s*,\s*(SPECIES_[A-Z0-9_]+)\}", body):
            p_str = em.group(2).strip()
            param: int | str = int(p_str) if p_str.isdigit() else p_str
            evos.append({"species": sp_id, "method": em.group(1), "param": param, "targetSpecies": em.group(3)})
    save_json(DADOS / "evolutions.json", {"evolutions": evos})
    print(f"  [export] dados/evolutions.json ({len(evos)} evoluções)")


def export_learnsets() -> None:
    ptrs_txt = (PROJ_C / "src/data/pokemon/level_up_learnset_pointers.h").read_text(encoding="utf-8")
    ls_txt = (PROJ_C / "src/data/pokemon/level_up_learnsets.h").read_text(encoding="utf-8")

    sym_to_moves: dict[str, list[dict]] = {}
    for m in re.finditer(r"static const u16 (s\w+LevelUpLearnset)\[\]\s*=\s*\{(.*?)\};", ls_txt, re.S):
        sym, body = m.group(1), m.group(2)
        mvs = [{"level": int(lv), "move": mv} for lv, mv in re.findall(r"LEVEL_UP_MOVE\(\s*(\d+)\s*,\s*(MOVE_[A-Z0-9_]+)\s*\)", body)]
        sym_to_moves[sym] = mvs

    learnsets = []
    for sp_id, sym in re.findall(r"\[(SPECIES_[A-Z0-9_]+)\]\s*=\s*(s\w+LevelUpLearnset)", ptrs_txt):
        if sp_id == "SPECIES_NONE":
            continue
        learnsets.append({"species": sp_id, "symbol": sym, "moves": sym_to_moves.get(sym, [])})

    save_json(DADOS / "level_up_learnsets.json", {"learnsets": learnsets})
    print(f"  [export] dados/level_up_learnsets.json ({len(learnsets)} learnsets)")


def export_moves() -> None:
    bm_txt = (PROJ_C / "src/data/battle_moves.h").read_text(encoding="utf-8")
    moves = {}
    for m in re.finditer(r"\[(MOVE_[A-Z0-9_]+)\]\s*=\s*\{(.*?)\n    \},", bm_txt, re.S):
        mk, body = m.group(1), m.group(2)
        if mk == "MOVE_NONE":
            continue
        f: dict[str, str] = {}
        for lm in re.finditer(r"\.(\w+)\s*=\s*(.+?),?\s*$", body, re.M):
            f[lm.group(1)] = lm.group(2).rstrip(",")
        moves[mk] = {
            "effect": f["effect"],
            "power": int(f["power"]),
            "type": f["type"],
            "accuracy": int(f["accuracy"]),
            "pp": int(f["pp"]),
            "secondaryEffectChance": int(f["secondaryEffectChance"]),
            "target": f["target"],
            "priority": int(f["priority"]),
            "flags": f["flags"],
        }
    save_json(DADOS / "moves.json", moves)
    print(f"  [export] dados/moves.json ({len(moves)} golpes)")


def export_items_and_encounters() -> None:
    shutil.copy2(PROJ_C / "src/data/items.json", DADOS / "items.json")
    shutil.copy2(PROJ_C / "src/data/wild_encounters.json", DADOS / "wild_encounters.json")
    print("  [export] dados/items.json + dados/wild_encounters.json")


def export_trainers() -> None:
    tp_txt = (PROJ_C / "src/data/trainer_parties.h").read_text(encoding="utf-8")
    tr_txt = (PROJ_C / "src/data/trainers.h").read_text(encoding="utf-8")

    parties: dict[str, list[dict]] = {}
    for m in re.finditer(r"static const struct (TrainerMon\w+) (sParty_\w+)\[\]\s*=\s*\{(.*?)\n\};", tp_txt, re.S):
        sym, body = m.group(2), m.group(3)
        mons = []
        for mb in re.finditer(r"\{\s*\n(.*?)\n    \}", body, re.S):
            mbody = mb.group(1)
            f: dict[str, str] = {}
            for lm in re.finditer(r"\.(\w+)\s*=\s*(.+?),?\s*$", mbody, re.M):
                f[lm.group(1)] = lm.group(2).rstrip(",")
            mon: dict = {
                "iv": int(f["iv"]),
                "lvl": int(f["lvl"]),
                "species": f["species"],
            }
            if "heldItem" in f:
                mon["heldItem"] = f["heldItem"]
            if "moves" in f:
                mvs = [x.strip() for x in f["moves"].strip("{}").split(",") if x.strip() and x.strip() != "MOVE_NONE"]
                mon["moves"] = mvs
            mons.append(mon)
        parties[sym] = mons

    trainers = {}
    for m in re.finditer(r"\[(TRAINER_[A-Z0-9_]+)\]\s*=\s*\{(.*?)\n    \},", tr_txt, re.S):
        tid, body = m.group(1), m.group(2)
        if tid == "TRAINER_NONE":
            continue
        f: dict[str, str] = {}
        for lm in re.finditer(r"\.(\w+)\s*=\s*(.+?),?\s*$", body, re.M):
            f[lm.group(1)] = lm.group(2).rstrip(",")

        nm = re.search(r'_\("([^"]*)"\)', f.get("trainerName", ""))
        nome = nm.group(1) if nm else ""
        items = [x.strip() for x in f.get("items", "{}").strip("{}").split(",") if x.strip()]
        pm = re.match(r"([A-Z0-9_]+)\((sParty_\w+)\)", f.get("party", ""))
        ptype = pm.group(1) if pm else "NO_ITEM_DEFAULT_MOVES"
        psym = pm.group(2) if pm else ""

        trainers[tid] = {
            "nome": nome,
            "trainerClass": f["trainerClass"],
            "encounterMusic_gender": f["encounterMusic_gender"],
            "trainerPic": f["trainerPic"],
            "items": items,
            "doubleBattle": f["doubleBattle"] == "TRUE",
            "aiFlags": f.get("aiFlags", "0"),
            "partyType": ptype,
            "partySymbol": psym,
            "party": parties.get(psym, []),
        }

    save_json(DADOS / "trainers.json", trainers)
    print(f"  [export] dados/trainers.json ({len(trainers)} treinadores)")


def export_pokedex_entries_and_texts() -> None:
    pe_txt = (PROJ_C / "src/data/pokemon/pokedex_entries.h").read_text(encoding="utf-8")
    entries = []
    for m in re.finditer(r"\[(NATIONAL_DEX_[A-Z0-9_]+)\]\s*=\s*\{(.*?)\n    \},", pe_txt, re.S):
        dex_id, body = m.group(1), m.group(2)
        cat_m = re.search(r'\.categoryName\s*=\s*_\("([^"]*)"\)', body)
        h_m = re.search(r"\.height\s*=\s*(\d+)", body)
        w_m = re.search(r"\.weight\s*=\s*(\d+)", body)
        d_m = re.search(r"\.description\s*=\s*(\w+)", body)
        entries.append({
            "species": dex_id,
            "categoryName": cat_m.group(1) if cat_m else "",
            "height": int(h_m.group(1)) if h_m else 0,
            "weight": int(w_m.group(1)) if w_m else 0,
            "description": d_m.group(1) if d_m else "",
        })
    save_json(DADOS / "pokedex_entries.json", {"entries": entries})

    for fname in ("pokedex_text_fr", "pokedex_text_lg"):
        txt = (PROJ_C / f"src/data/pokemon/{fname}.h").read_text(encoding="utf-8")
        texts = []
        for m in re.finditer(r"const u8 (g\w+)\[\]\s*=\s*_\((.*?)\);", txt, re.S):
            sym, body = m.group(1), m.group(2)
            lines = re.findall(r'"((?:[^"\\]|\\.)*)"', body)
            texts.append({"symbol": sym, "lines": lines})
        save_json(TEXTS / f"{fname}.json", {"texts": texts})
    print(f"  [export] dados/pokedex_entries.json ({len(entries)} entradas) + texts")


def main() -> int:
    print("=== Extraindo baseline vanilla de projeto-c/ para abstracao/ ===")
    export_types()
    export_abilities()
    export_species_and_dex()
    export_evolutions()
    export_learnsets()
    export_moves()
    export_items_and_encounters()
    export_trainers()
    export_pokedex_entries_and_texts()
    print("✅ Extração concluída!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
