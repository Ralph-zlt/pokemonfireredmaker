#!/usr/bin/env python3
"""sync_md.py — Espelho legível em Markdown (abstracao/dados_md/*.md <-> JSONs).

No pokemonfireredmaker, os arquivos .json são a fonte única de verdade.
O build.py chama `sync_md.py --export` automaticamente para manter os .md sempre
atualizados para leitura humana e por IAs web. O modo `--import` permanece
disponível para quem preferir editar os .md diretamente.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ABSTR = ROOT / "abstracao"
DADOS = ABSTR / "dados"
CONFIGS = ABSTR / "configs"
MD_DIR = ABSTR / "dados_md"

BOSS_PREFIXES = ("TRAINER_LEADER_", "TRAINER_ELITE_FOUR_", "TRAINER_BOSS_")
BOSS_EXACT = {"TRAINER_BLACK_BELT_KOICHI", "TRAINER_BLACK_BELT_MIKE", "TRAINER_BLACK_BELT_HIDEKI", "TRAINER_BLACK_BELT_AARON", "TRAINER_BLACK_BELT_HITOSHI"}
RIVAL_ROUTES = [
    ("Rota 1 — Rival com Charmander", "CHARMANDER"),
    ("Rota 2 — Rival com Squirtle", "SQUIRTLE"),
    ("Rota 3 — Rival com Bulbasaur", "BULBASAUR"),
]


def load_json(path: Path) -> dict | list:
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data: object) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def short_sp(s: str) -> str:
    return s.removeprefix("SPECIES_")


def full_sp(s: str) -> str:
    s = s.strip()
    return s if s.startswith("SPECIES_") else f"SPECIES_{s}"


def short_mv(m: str) -> str:
    return m.removeprefix("MOVE_")


def full_mv(m: str) -> str:
    m = m.strip()
    return m if m.startswith("MOVE_") else f"MOVE_{m}"


def short_it(i: str) -> str:
    return i.removeprefix("ITEM_")


def full_it(i: str) -> str:
    i = i.strip()
    return "ITEM_NONE" if not i or i == "NONE" else (i if i.startswith("ITEM_") else f"ITEM_{i}")


def classify_trainer(tid: str, td: dict) -> str:
    if not td.get("party"):
        return "inactive"
    if "RIVAL" in tid or "CHAMPION" in tid:
        return "rival"
    if tid in BOSS_EXACT or tid.startswith(BOSS_PREFIXES):
        return "boss"
    return "common"


def render_pokedex_md() -> str:
    wl = load_json(CONFIGS / "capturable_species.json")["allowed_species"]
    evos = load_json(DADOS / "evolutions.json")["evolutions"]
    wl_set = set(wl)
    parent = {e["targetSpecies"]: e["species"] for e in evos if e["species"] in wl_set and e["targetSpecies"] in wl_set}

    def root_of(sp: str) -> str:
        seen = set()
        while sp in parent and sp not in seen:
            seen.add(sp)
            sp = parent[sp]
        return sp

    families: dict[str, list[str]] = {}
    for sp in wl:
        families.setdefault(root_of(sp), []).append(short_sp(sp))

    lines = [
        "# Pokédex (`pokedex.md`)",
        "",
        "> Espelho legível gerado automaticamente a partir de `abstracao/configs/capturable_species.json`.",
        f"> Total: **{len(wl)} espécies** em **{len(families)} famílias**.",
        "",
        "## Lista por Família Evolutiva",
        "",
    ]
    idx = 1
    for fam in families.values():
        lines.append("- " + ", ".join(f"`#{idx + i:03d}` {sp}" for i, sp in enumerate(fam)))
        idx += len(fam)
    return "\n".join(lines) + "\n"


def render_pokemon_md() -> str:
    wl = load_json(CONFIGS / "capturable_species.json")["allowed_species"]
    species = load_json(DADOS / "species.json")
    evos = load_json(DADOS / "evolutions.json")["evolutions"]
    learnsets = {e["species"]: e["moves"] for e in load_json(DADOS / "level_up_learnsets.json")["learnsets"]}
    entries = {e["species"]: e for e in load_json(DADOS / "pokedex_entries.json")["entries"]}
    fr_texts = {t["symbol"]: t.get("lines", []) for t in load_json(DADOS / "texts/pokedex_text_fr.json")["texts"]}

    evo_by_sp: dict[str, list[dict]] = defaultdict(list)
    for e in evos:
        evo_by_sp[e["species"]].append(e)

    lines = [
        "# Pokémon (`pokemon.md`)",
        "",
        "> Espelho legível estilo `PBS/pokemon.txt`. Fonte oficial: `abstracao/dados/species.json`, `evolutions.json`, `level_up_learnsets.json`.",
        "> Ordem de **BaseStats**: `HP, Atk, Def, Spe, SpA, SpD`.",
        "",
    ]
    for i, sp_id in enumerate(wl, 1):
        d = species[sp_id]
        ts = list(dict.fromkeys(x.removeprefix("TYPE_") for x in d["types"]))
        bs = d["baseStats"]
        bs_s = f"{bs['hp']}, {bs['attack']}, {bs['defense']}, {bs['speed']}, {bs['spAttack']}, {bs['spDefense']}"
        ab_s = ", ".join(a.removeprefix("ABILITY_") for a in d["abilities"] if a != "ABILITY_NONE") or "NONE"
        ev_s = ", ".join(f"{short_sp(e['targetSpecies'])} ({e['method']}, {e['param']})" for e in evo_by_sp.get(sp_id, [])) or "Nenhum"
        ls_s = ", ".join(f"{m['level']}:{short_mv(m['move'])}" for m in learnsets.get(sp_id, [])) or "Nenhum"
        dex_key = "NATIONAL_DEX_" + short_sp(sp_id)
        sym = entries.get(dex_key, {}).get("description", "")
        raw_lns = fr_texts.get(sym, [])
        dex_s = " | ".join(ln.rstrip("\n").replace("\\n", "") for ln in raw_lns)
        lines += [
            f"## [{short_sp(sp_id)}] #{i:03d}",
            f"- **Types:** {', '.join(ts)}",
            f"- **BaseStats:** {bs_s}",
            f"- **Abilities:** {ab_s}",
            f"- **Evolutions:** {ev_s}",
            f"- **Learnset:** {ls_s}",
            f"- **Pokedex:** {dex_s}",
            "",
        ]
    return "\n".join(lines)


def render_types_md() -> str:
    tdata = load_json(CONFIGS / "types.json")
    eff = tdata["effectiveness"]
    lines = [
        "# Tipos e Efetividade (`types.md`)",
        "",
        "> Espelho legível de `abstracao/configs/types.json`.",
        "",
    ]
    for t in tdata["types"]:
        name = t["name"]
        em = eff.get(name, {})
        weak = [a for a, m in em.items() if m == 2.0]
        res = [a for a, m in em.items() if m == 0.5]
        imm = [a for a, m in em.items() if m == 0.0]
        lines += [
            f"## [{name}] (ID {t['id']})",
            f"- **Icon:** {t['file']}",
            f"- **Weaknesses:** {', '.join(weak) if weak else 'Nenhum'}",
            f"- **Resistances:** {', '.join(res) if res else 'Nenhum'}",
            f"- **Immunities:** {', '.join(imm) if imm else 'Nenhum'}",
            "",
        ]
    return "\n".join(lines)


def render_moves_md() -> str:
    moves = load_json(DADOS / "moves.json")
    lines = [
        "# Golpes (`moves.md`)",
        "",
        "> Espelho legível de `abstracao/dados/moves.json`.",
        "",
    ]
    for mk, v in moves.items():
        eff = v["effect"]
        ch = v.get("secondaryEffectChance", 0)
        lines += [
            f"## [{short_mv(mk)}]",
            f"- **Type:** {v['type'].removeprefix('TYPE_')}",
            f"- **Power:** {v['power']}",
            f"- **Accuracy:** {v['accuracy']}",
            f"- **PP:** {v['pp']}",
            f"- **Priority:** {v['priority']}",
            f"- **Effect:** {f'{eff} (Chance: {ch})' if ch else eff}",
            f"- **Target:** {v['target']}",
            f"- **Flags:** {v['flags']}",
            "",
        ]
    return "\n".join(lines)


def render_encounter_md() -> str:
    we = load_json(DADOS / "wild_encounters.json")["wild_encounter_groups"][0]["encounters"]
    fr_maps = [e for e in we if e["base_label"].endswith("_FireRed") and any(k in e for k in ("land_mons", "water_mons", "rock_smash_mons", "fishing_mons"))]
    lines = [
        "# Encontros Selvagens (`encounter.md`)",
        "",
        "> Espelho legível de `abstracao/dados/wild_encounters.json` (versão FireRed listada abaixo).",
        "",
    ]
    for e in fr_maps:
        bkey = e["base_label"].removesuffix("_FireRed")
        lines.append(f"## [{e['map']} | {bkey}]")
        for fkey, lbl in (("land_mons", "Land"), ("water_mons", "Water"), ("rock_smash_mons", "RockSmash"), ("fishing_mons", "Fishing")):
            if fkey in e:
                rate = e[fkey]["encounter_rate"]
                slots = ", ".join(
                    f"{short_sp(m['species'])} {m['min_level']}-{m['max_level']}" if m["min_level"] != m["max_level"] else f"{short_sp(m['species'])} {m['min_level']}"
                    for m in e[fkey]["mons"]
                )
                lines.append(f"- **{lbl} (Rate {rate}):** {slots}")
        lines.append("")
    return "\n".join(lines)


def _fmt_trainer(tid: str, td: dict) -> list[str]:
    out = [f"### [{tid}] {td.get('nome', '')}".rstrip()]
    for m in td.get("party", []):
        parts = [f"{short_sp(m['species'])} Lv{m['lvl']}"]
        if m.get("heldItem") and m["heldItem"] != "ITEM_NONE":
            parts.append(f"Item: {short_it(m['heldItem'])}")
        if m.get("moves"):
            parts.append("Moves: " + ", ".join(short_mv(mv) for mv in m["moves"]))
        out.append("- " + " | ".join(parts))
    out.append("")
    return out


def render_trainers_mds() -> tuple[str, str, str]:
    tr = load_json(DADOS / "trainers.json")
    by_class: dict[str, list[tuple[str, dict]]] = defaultdict(list)
    bosses, rivals = [], {}
    for tid, td in tr.items():
        cls = classify_trainer(tid, td)
        if cls == "common":
            by_class[td["trainerClass"].removeprefix("TRAINER_CLASS_")].append((tid, td))
        elif cls == "boss":
            bosses.append((tid, td))
        elif cls == "rival":
            rivals[tid] = td

    c_lines = ["# Treinadores Comuns (`trainers_comuns.md`)", "", "> Espelho legível de `abstracao/dados/trainers.json` (agrupados por classe).", ""]
    for tclass, items in by_class.items():
        c_lines += [f"## {tclass}", ""]
        for tid, td in items:
            c_lines.extend(_fmt_trainer(tid, td))

    b_lines = ["# Líderes de Ginásio, Dojo, Rocket Boss e Elite Four (`trainers_chefes.md`)", "", "> Espelho legível de `abstracao/dados/trainers.json`.", ""]
    for tid, td in bosses:
        b_lines.extend(_fmt_trainer(tid, td))

    r_lines = ["# Times do Rival e Champion (`trainers_rival.md`)", "", "> Espelho legível das 3 rotas do Rival / Champion em `abstracao/dados/trainers.json`.", ""]
    used = set()
    for title, tok in RIVAL_ROUTES:
        r_lines += [f"## {title}", ""]
        for tid, td in rivals.items():
            if tid.endswith(f"_{tok}") or f"_{tok}_" in tid:
                used.add(tid)
                r_lines.extend(_fmt_trainer(tid, td))
    left = [(tid, td) for tid, td in rivals.items() if tid not in used]
    if left:
        r_lines += ["## Outros", ""]
        for tid, td in left:
            r_lines.extend(_fmt_trainer(tid, td))

    return "\n".join(c_lines), "\n".join(b_lines), "\n".join(r_lines)


def build_all_mds() -> dict[str, str]:
    tc, tb, tr = render_trainers_mds()
    return {
        "pokedex.md": render_pokedex_md(),
        "pokemon.md": render_pokemon_md(),
        "types.md": render_types_md(),
        "moves.md": render_moves_md(),
        "encounter.md": render_encounter_md(),
        "trainers_comuns.md": tc,
        "trainers_chefes.md": tb,
        "trainers_rival.md": tr,
    }


def export_all() -> None:
    MD_DIR.mkdir(parents=True, exist_ok=True)
    for fname, content in build_all_mds().items():
        p = MD_DIR / fname
        if not p.exists() or p.read_text(encoding="utf-8") != content:
            p.write_text(content, encoding="utf-8")
            print(f"  [sync_md] atualizado {fname}")


def import_all() -> None:
    # Importação opcional rápida de pokemon.md, moves.md e trainers_*.md para JSONs
    species = load_json(DADOS / "species.json")
    for blk in re.split(r"\n(?=## \[)", (MD_DIR / "pokemon.md").read_text(encoding="utf-8")):
        m = re.match(r"^## \[([^\]]+)\]", blk.strip())
        if not m:
            continue
        sp_id = full_sp(m.group(1))
        if sp_id not in species:
            continue
        for line in blk.splitlines()[1:]:
            fm = re.match(r"^- \*\*([^:]+):\*\*\s*(.*)$", line.strip())
            if not fm:
                continue
            k, v = fm.group(1), fm.group(2).strip()
            if k == "Types":
                ts = [f"TYPE_{x.strip()}" for x in v.split(",") if x.strip()]
                species[sp_id]["types"] = ts if len(ts) == 2 else [ts[0], ts[0]]
            elif k == "BaseStats":
                vals = [int(x.strip()) for x in v.split(",")]
                species[sp_id]["baseStats"] = dict(zip(["hp", "attack", "defense", "speed", "spAttack", "spDefense"], vals))
    save_json(DADOS / "species.json", species)

    trainers = load_json(DADOS / "trainers.json")
    for fname in ("trainers_comuns.md", "trainers_chefes.md", "trainers_rival.md"):
        for blk in re.split(r"\n(?=### \[)", (MD_DIR / fname).read_text(encoding="utf-8")):
            m = re.match(r"^### \[([^\]]+)\]", blk.strip())
            if not m:
                continue
            tid = m.group(1)
            if tid not in trainers:
                continue
            old_p = trainers[tid].get("party", [])
            new_p = []
            for idx, line in enumerate(blk.splitlines()[1:]):
                s = line.strip()
                if not s.startswith("- "):
                    continue
                segs = [x.strip() for x in s[2:].split("|")]
                sp_s, lvl_s = segs[0].rsplit(" Lv", 1)
                iv = old_p[idx]["iv"] if idx < len(old_p) else 0
                mon: dict = {"iv": iv, "lvl": int(lvl_s), "species": full_sp(sp_s)}
                for seg in segs[1:]:
                    if seg.startswith("Item:"):
                        mon["heldItem"] = full_it(seg.split(":", 1)[1])
                    elif seg.startswith("Moves:"):
                        mon["moves"] = [full_mv(x) for x in seg.split(":", 1)[1].split(",") if x.strip()]
                new_p.append(mon)
            trainers[tid]["party"] = new_p
            has_i = any(x.get("heldItem") and x["heldItem"] != "ITEM_NONE" for x in new_p)
            has_m = any(bool(x.get("moves")) for x in new_p)
            trainers[tid]["partyType"] = ("ITEM" if has_i else "NO_ITEM") + ("_CUSTOM_MOVES" if has_m else "_DEFAULT_MOVES")
    save_json(DADOS / "trainers.json", trainers)
    print("  [sync_md --import] pokemon.md e trainers_*.md propagados para JSON!")


def check_all() -> int:
    expected = build_all_mds()
    dirty = [fn for fn, exp in expected.items() if not (MD_DIR / fn).exists() or (MD_DIR / fn).read_text(encoding="utf-8") != exp]
    if dirty:
        print(f"DIVERGÊNCIA em abstracao/dados_md/: {', '.join(dirty)}")
        return 1
    print("OK: abstracao/dados_md/*.md sincronizado com os JSONs.")
    return 0


def main() -> int:
    p = argparse.ArgumentParser()
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--export", action="store_true")
    g.add_argument("--import", dest="do_import", action="store_true")
    g.add_argument("--check", action="store_true")
    a = p.parse_args()
    if a.export:
        export_all()
        return 0
    if a.do_import:
        import_all()
        return 0
    return check_all()


if __name__ == "__main__":
    raise SystemExit(main())
