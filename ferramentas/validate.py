#!/usr/bin/env python3
"""validate.py — Valida JSONs, referências cruzadas e estrutura da camada abstracao/."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ABSTR = ROOT / "abstracao"
DADOS = ABSTR / "dados"
CONFIGS = ABSTR / "configs"


def load(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    errors: list[str] = []

    types_data = load(CONFIGS / "types.json")
    type_names = {f"TYPE_{t['name']}" for t in types_data["types"]}
    abilities_data = load(CONFIGS / "abilities.json")
    ability_names = {a["const_name"] for a in abilities_data["abilities"]}
    allowed = set(load(CONFIGS / "capturable_species.json")["allowed_species"])

    species = load(DADOS / "species.json")
    moves = load(DADOS / "moves.json")
    items = {i["itemId"] for i in load(DADOS / "items.json")["items"]}
    evos = load(DADOS / "evolutions.json")["evolutions"]
    trainers = load(DADOS / "trainers.json")
    encounters = load(DADOS / "wild_encounters.json")["wild_encounter_groups"][0]["encounters"]

    # Validar species.json
    for sp_id, d in species.items():
        for t in d["types"]:
            if t not in type_names:
                errors.append(f"species.json: {sp_id} tipo inválido {t}")
        for ab in d["abilities"]:
            if ab not in ability_names:
                errors.append(f"species.json: {sp_id} habilidade inválida {ab}")

    # Validar moves.json
    for mk, v in moves.items():
        if v["type"] not in type_names:
            errors.append(f"moves.json: {mk} tipo inválido {v['type']}")

    # Validar evolutions.json
    for e in evos:
        if e["targetSpecies"] not in species:
            errors.append(f"evolutions.json: alvo inválido {e['targetSpecies']}")

    # Validar trainers.json
    for tid, td in trainers.items():
        for m in td.get("party", []):
            if m["species"] not in species:
                errors.append(f"trainers.json: {tid} espécie inválida {m['species']}")
            if m.get("heldItem") and m["heldItem"] not in items:
                errors.append(f"trainers.json: {tid} item inválido {m['heldItem']}")
            for mv in m.get("moves", []):
                if mv not in moves:
                    errors.append(f"trainers.json: {tid} golpe inválido {mv}")

    # Validar wild_encounters.json
    for enc in encounters:
        for fk in ("land_mons", "water_mons", "rock_smash_mons", "fishing_mons"):
            if fk in enc:
                for m in enc[fk]["mons"]:
                    if m["species"] not in species:
                        errors.append(f"wild_encounters.json: {enc['map']} espécie inválida {m['species']}")

    if not allowed.issubset(species.keys()):
        errors.append(f"capturable_species.json possui espécies ausentes de species.json: {allowed - species.keys()}")

    if errors:
        print("❌ Validação falhou:")
        for err in errors[:20]:
            print("  -", err)
        return 1

    print(f"✅ Validação OK ({len(species)} espécies, {len(moves)} golpes, {len(trainers)} treinadores, {len(items)} itens)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
