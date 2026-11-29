# AGENTS.md — Guia Oficial para IAs e Criadores (`pokemonfireredmaker`)

> **Leia este arquivo antes de fazer qualquer alteração no projeto.**
> Este repositório permite criar uma hack ROM completa de **Pokémon FireRed (GBA)** editando arquivos legíveis (`.json`, `.md` e assets `.png`/`.pal`/`.s`) em `abstracao/`, sem precisar programar em C na maioria das tarefas.

---

## 1. Regra de Ouro (Arquitetura em 3 Camadas)

```text
abstracao/ (VOCÊ EDITA AQUI)
  ├── dados/*.json        <- FONTE ÚNICA DE VERDADE (dados do jogo)
  ├── configs/*.json      <- FONTE ÚNICA DE VERDADE (tipos, habilidades, whitelist)
  ├── dados_md/*.md       <- ESPELHO LEGÍVEL estilo Essentials/PBS (leitura rápida para humano/IA)
  ├── graphics/           <- TODOS os 66 diretórios gráficos do jogo (PNGs e .pal)
  ├── data/               <- Mapas, scripts de eventos, tilesets, layouts e textos
  └── sound/              <- Músicas, cries e samples editáveis
        │
        ▼  ./compilar.sh --check   (ou python3 ferramentas/build.py)
projeto-c/ (GERADO — NÃO EDITE DADOS AQUI À MÃO)
        │
        ▼  ./compilar.sh
pokefirered.gba (ROM final jogável no mGBA)
```

1. **Fonte oficial dos dados:** os arquivos `.json` em `abstracao/dados/` e `abstracao/configs/`.
2. **Papel de `abstracao/dados_md/*.md`:** espelho compacto e legível (estilo `PBS/*.txt` do Essentials).
   - **Fluxo recomendado:** leia os `.md` para entender o jogo rapidamente com poucos tokens → aplique as alterações nos `.json` correspondentes → rode `python3 ferramentas/build.py` (que valida, gera o C e **atualiza os `.md` automaticamente**).
   - *Atalho opcional:* se um humano editar diretamente um `.md`, rode `python3 ferramentas/sync_md.py --import` antes do `build.py`.
3. **Nunca edite à mão** arquivos gerados em `projeto-c/src/data/` ou `projeto-c/graphics/` — o `build.py` sobrescreve `projeto-c/` com o que está em `abstracao/`.

---

## 2. Onde Mexer (Tabela Direta)

| O que você quer alterar | Onde ler rápido (`.md`) | Onde editar (`.json` / asset) | Gerado em `projeto-c/` |
|---|---|---|---|
| Lista de Pokémon do jogo | `abstracao/dados_md/pokedex.md` | `abstracao/configs/capturable_species.json` | — |
| Stats, Tipos, Habilidades | `abstracao/dados_md/pokemon.md` | `abstracao/dados/species.json` | `src/data/pokemon/species_info.h` |
| Evoluções | `abstracao/dados_md/pokemon.md` | `abstracao/dados/evolutions.json` | `src/data/pokemon/evolution.h` |
| Golpes aprendidos por nível | `abstracao/dados_md/pokemon.md` | `abstracao/dados/level_up_learnsets.json` | `src/data/pokemon/level_up_learnsets.h` |
| Descrições da Pokédex | `abstracao/dados_md/pokemon.md` | `abstracao/dados/texts/pokedex_text_{fr,lg}.json` | `src/data/pokemon/pokedex_text_*.h` |
| Matriz de Efetividade de Tipos | `abstracao/dados_md/types.md` | `abstracao/configs/types.json` | `src/battle_main.c` (`gTypeEffectiveness`) |
| Golpes (poder, tipo, PP, efeito) | `abstracao/dados_md/moves.md` | `abstracao/dados/moves.json` | `src/data/battle_moves.h` |
| Itens (preço, holdEffect, descrição) | — | `abstracao/dados/items.json` | `src/data/items.json` |
| Encontros selvagens | `abstracao/dados_md/encounter.md` | `abstracao/dados/wild_encounters.json` | `src/data/wild_encounters.json` |
| Treinadores comuns | `abstracao/dados_md/trainers_comuns.md` | `abstracao/dados/trainers.json` | `src/data/trainers.h`, `trainer_parties.h` |
| Líderes, Dojo, Rocket Boss, E4 | `abstracao/dados_md/trainers_chefes.md` | `abstracao/dados/trainers.json` | `src/data/trainers.h`, `trainer_parties.h` |
| Rival e Champion | `abstracao/dados_md/trainers_rival.md` | `abstracao/dados/trainers.json` | `src/data/trainers.h`, `trainer_parties.h` |
| Sprites, Ícones, UI, Telas | — | `abstracao/graphics/<categoria>/` | `projeto-c/graphics/` (via `sync_assets`) |
| Mapas, Diálogos, Eventos, Tilesets | — | `abstracao/data/maps/`, `scripts/`, `tilesets/` | `projeto-c/data/` (via `sync_assets`) |
| Músicas e Cries | — | `abstracao/sound/` | `projeto-c/sound/` (via `sync_assets`) |

---

## 3. Mapa de Dependências e Coerência (Obrigatório)

Antes de editar, confira o impacto em cadeia:

1. **Remover ou trocar um Pokémon da Pokédex (`capturable_species.json` / `species.json`):**
   - Confira `abstracao/dados/trainers.json` (nenhum treinador pode usar espécie removida).
   - Confira `abstracao/dados/wild_encounters.json` (nenhum encontro pode referenciar espécie removida).
   - Confira `abstracao/dados/evolutions.json` (nenhuma evolução pode apontar para espécie removida).
   - Confira eventos/trocas em `abstracao/data/maps/` e `projeto-c/src/data/ingame_trades.h`.
2. **Alterar Tipos ou Evoluções de um Pokémon (`species.json` / `evolutions.json`):**
   - Se o Pokémon estiver em um Líder de Ginásio ou Elite Four monotipo (`trainers_chefes.md`), verifique se o time continua coerente.
   - Toda habilidade em `species.json["abilities"]` deve existir em `abstracao/configs/abilities.json`.
3. **Alterar Golpes (`moves.json`):**
   - O campo `effect` precisa existir em `projeto-c/include/constants/battle_move_effects.h` (e `projeto-c/data/battle_scripts_1.s`).
4. **Alterar Treinadores (`trainers.json`):**
   - Sempre que adicionar/remover `heldItem` ou `moves`, mantenha `partyType` coerente:
     - `NO_ITEM_DEFAULT_MOVES` | `ITEM_DEFAULT_MOVES` | `NO_ITEM_CUSTOM_MOVES` | `ITEM_CUSTOM_MOVES`
   - Níveis válidos: `1` a `100`. Máximo de `4` golpes por Pokémon.

---

## 4. Regras para Assets Gráficos GBA (`abstracao/graphics/`)

Todas as **66 pastas** de gráficos estão espelhadas em `abstracao/graphics/`. Ao editar um PNG:
- Use **PNG indexado de 16 cores** (4bpp) com a **cor 0 sendo o fundo transparente** (ou mantenha a paleta original `.pal`).
- **Sprites de Pokémon (`abstracao/graphics/pokemon/<nome>/`):** `front.png` e `back.png` em `64×64`; `icon.png` em `32×64` (2 frames 32×32).
- **Ícones de Itens (`abstracao/graphics/items/icons/`):** `24×24`.
- **Treinadores (`abstracao/graphics/trainers/`):** `64×64`.
- Ao rodar `./compilar.sh`, o `sync_assets.py` detecta automaticamente os PNGs alterados e envia para `projeto-c/graphics/`, onde o `gbagfx` converte para o GBA.
- **Importação e suavização automática (Essentials / PNGs avulsos):** use [`ferramentas/importar_essentials.py`](ferramentas/importar_essentials.py) (`pokemon`, `item`, `smooth`) e [`ferramentas/recortar_tipos_essentials.py`](ferramentas/recortar_tipos_essentials.py). Veja o passo a passo completo em [`abstracao/docs/GUIA_IMPORTAR_ESSENTIALS.md`](abstracao/docs/GUIA_IMPORTAR_ESSENTIALS.md).

---

## 5. Como Trabalhar com IAs Web (Passo a Passo + Prompts Prontos)

Se você usa uma IA web (ChatGPT, Claude, Gemini, etc.):
1. Abra o arquivo `.md` correspondente em `abstracao/dados_md/` para ver rapidamente os dados atuais.
2. Peça para a IA gerar a alteração no `.json` correspondente (seguindo este `AGENTS.md`).
3. Valide e compile no terminal:
   ```bash
   ./compilar.sh --check          # Valida JSONs, gera C, sincroniza assets e atualiza os .md
   ./ferramentas/testes/rodar.sh  # Roda os testes de integridade
   ./compilar.sh                  # Compila a ROM final: pokefirered.gba
   ```

**Exemplos de prompts prontos:**
- *"Leia `abstracao/dados_md/trainers_chefes.md` (seção Brock) e altere o time do `TRAINER_LEADER_BROCK` em `abstracao/dados/trainers.json` para ter Geodude Lv14, Rhyhorn Lv15 e Onix Lv17 com Rock Tomb."*
- *"Leia `abstracao/dados_md/pokemon.md` (Charizard) e mude o tipo dele em `abstracao/dados/species.json` para Fire/Dragon e aumente SpAttack para 120."*
- *"Leia `abstracao/dados_md/encounter.md` (Viridian Forest) e adicione Pikachu Lv5 com mais frequência em `abstracao/dados/wild_encounters.json`."*

---

## 6. Quando Mexer em Código C (`projeto-c/src/`)

Só edite arquivos `.c` ou `.h` em `projeto-c/src/` quando quiser criar **novas mecânicas de motor** (ex.: novos `EFFECT_*` de golpes, novas habilidades em `battle_util.c`/`pokemon.c`, novos efeitos de arena, ou alterar limites como `NUM_SPECIES`/`TYPES_COUNT`).
