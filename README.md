# Pokémon FireRed Maker (`pokemonfireredmaker`)

> **Fork de / Fork of [`pret/pokefirered`](https://github.com/pret/pokefirered)**  
> Camada de abstração completa, pipeline JSON/Markdown e ferramentas de assets do Pokémon Essentials para criar hack ROMs de **Pokémon FireRed (GBA)** sem precisar editar código C ou Assembly diretamente.  
> *Complete abstraction layer, JSON/Markdown data pipeline, and Pokémon Essentials asset tools for building **Pokémon FireRed (GBA)** ROM hacks without directly editing C or Assembly.*

**Idioma / Language:** [🇧🇷 Português](#-português) | [🇺🇸 English](#-english)

---

## 🇧🇷 Português

### 1. Visão Geral e Destaques

O **Pokémon FireRed Maker** transforma a decompilação oficial [`pret/pokefirered`](https://github.com/pret/pokefirered) em um ambiente de criação acessível tanto para humanos quanto para assistentes de IA.

> **💡 Como usar com IA na web:** O objetivo principal deste projeto é que qualquer pessoa consiga editar o jogo usando uma **IA web** (como ChatGPT, Claude ou Gemini). Para começar, basta enviar este **`README.md`** e o **`AGENTS.md`** para a IA — ela terá todo o contexto necessário para orientar você passo a passo.

- **Camada de Abstração Completa (`abstracao/`):** edite Pokémon, golpes, itens, tipos, encontros selvagens, treinadores, sprites, mapas, diálogos e áudios em arquivos estruturados, sem mexer em C na maioria das tarefas.
- **Espelhamento Total de Assets (estilo Pokémon Essentials):** todas as **66 categorias gráficas** (`2.600+` PNGs), mapas, scripts de eventos e sons do FireRed já estão espelhados em `abstracao/graphics/`, `abstracao/data/` e `abstracao/sound/`.
- **Dados Legíveis em Markdown (`abstracao/dados_md/`):** 8 arquivos `.md` estilo `PBS` (`pokedex.md`, `pokemon.md`, `types.md`, `moves.md`, `encounter.md`, `trainers_comuns.md`, `trainers_chefes.md`, `trainers_rival.md`) sincronizados automaticamente para leitura rápida e baixo consumo de tokens por IAs.
- **Fonte Única de Verdade em JSON (`abstracao/dados/` e `abstracao/configs/`):** validação cruzada automática de esquemas e referências antes de gerar código C.
- **Importação e Suavização de Assets do Pokémon Essentials:** ferramentas prontas ([`importar_essentials.py`](ferramentas/importar_essentials.py) e [`recortar_tipos_essentials.py`](ferramentas/recortar_tipos_essentials.py)) com **Lanczos pré-multiplicado + quantização perceptual Ward em CIELAB** para converter sprites, ícones, itens e emblemas de tipos sem serrilhado nem halos de borda.
- **Fluxo Otimizado para IAs (`AGENTS.md`):** guia dedicado com mapa de dependências e prompts prontos para ChatGPT, Claude, Gemini ou agentes locais.

---

### 2. Arquitetura em 3 Camadas

```text
abstracao/  (VOCÊ EDITA AQUI)
  ├── dados/*.json        <- Fonte única de verdade (dados do jogo)
  ├── configs/*.json      <- Tipos, habilidades e lista de espécies
  ├── dados_md/*.md       <- Espelho legível estilo Essentials/PBS
  ├── graphics/           <- 66 pastas gráficas do GBA (.png e .pal)
  ├── data/               <- Mapas, eventos, tilesets, layouts e textos
  └── sound/              <- Músicas, cries e samples editáveis
        │
        ▼  ./compilar.sh --check   (validate.py + build.py + sync_assets.py + sync_md.py)
projeto-c/  (C e Assembly gerados automaticamente — base pret/pokefirered)
        │
        ▼  ./compilar.sh           (compila com agbcc + arm-none-eabi + gbagfx)
pokefirered.gba  (ROM final jogável no mGBA / hardware)
```

---

### 3. Pré-requisitos e Instalação

#### Dependências de Sistema (Ubuntu / Debian / WSL)
```bash
sudo apt update
sudo apt install -y build-essential binutils-arm-none-eabi libpng-dev zlib1g-dev python3 python3-pip
python3 -m pip install pillow
```

#### Compilador `agbcc` (obrigatório na primeira vez)
O compilador C para ARM/Thumb do Game Boy Advance (`agbcc`) deve ser compilado e instalado em `projeto-c/`:

```bash
git clone [https://github.com/pret/agbcc.git](https://github.com/pret/agbcc.git)
cd agbcc
./build.sh
./install.sh /caminho/para/pokemonfireredmaker/projeto-c
```

---

### 4. Início Rápido

```bash
# 1. Valida JSONs, sincroniza assets, gera código C e atualiza dados_md/*.md
./compilar.sh --check

# 2. Executa a suíte automatizada de testes de integridade
./ferramentas/testes/rodar.sh

# 3. Compila a ROM final (gera ./pokefirered.gba na raiz)
./compilar.sh
```

---

### 5. Como Editar o Jogo (Humanos e IAs)

1. **Consultar os dados rapidamente:** abra o arquivo correspondente em `abstracao/dados_md/` (por exemplo, `pokemon.md` ou `trainers_chefes.md`).
2. **Editar a fonte oficial:** altere os valores em `abstracao/dados/*.json` ou `abstracao/configs/*.json` (ou edite um `.md` manualmente e rode `python3 ferramentas/sync_md.py --import`).
3. **Importar/suavizar gráficos do Pokémon Essentials ou PNGs avulsos:**
   ```bash
   # Importar sprites, ícone, footprint e Pokédex de uma pasta ou .zip do Essentials
   python3 ferramentas/importar_essentials.py pokemon \
     --source /caminho/para/Essentials_FRLG \
     --names CHARIZARD \
     --icons --footprints --with-pokedex

   # Converter e suavizar qualquer PNG avulso para 4bpp (16 cores GBA)
   python3 ferramentas/importar_essentials.py smooth \
     --input meu_sprite.png \
     --output abstracao/graphics/pokemon/charizard/front.png \
     --pal abstracao/graphics/pokemon/charizard/normal.pal \
     --width 64 --height 64 --bottom-margin 2
   ```
4. **Validar e compilar:** rode `./compilar.sh --check`, `./ferramentas/testes/rodar.sh` e `./compilar.sh`.

Para instruções detalhadas, regras de dependência e prompts prontos para IAs, leia [`AGENTS.md`](AGENTS.md) e [`abstracao/docs/GUIA_IMPORTAR_ESSENTIALS.md`](abstracao/docs/GUIA_IMPORTAR_ESSENTIALS.md).

---

### 6. Estrutura do Projeto e Documentação

```text
pokemonfireredmaker/
├── AGENTS.md                           # Guia principal para IAs e criadores
├── README.md                           # Documentação bilíngue (PT-BR / EN-US)
├── compilar.sh                         # Validação e compilação da ROM em 1 comando
├── abstracao/
│   ├── configs/                        # types.json, abilities.json, capturable_species.json
│   ├── dados/                          # JSONs oficiais (species, moves, items, trainers, encounters...)
│   ├── dados_md/                       # 8 arquivos .md legíveis estilo Essentials/PBS
│   ├── graphics/                       # 66 pastas de sprites, ícones, UI e paletas
│   ├── data/                           # Mapas, scripts de eventos, tilesets e textos
│   ├── sound/                          # Músicas, cries e samples
│   ├── scripts/                        # Geradores gen_*.py (JSON -> C)
│   └── docs/                           # Documentação técnica complementar
├── ferramentas/
│   ├── build.py                        # Orquestra sync_assets -> gen_* -> sync_md
│   ├── validate.py                     # Validador de schemas e referências cruzadas
│   ├── sync_assets.py                  # Espelha e sincroniza graphics/data/sound -> projeto-c/
│   ├── sync_md.py                      # Sincroniza dados_md/*.md <-> JSONs
│   ├── exportar_c.py                   # Extrai baseline de projeto-c/ -> abstracao/
│   ├── importar_essentials.py          # Importa/suaviza sprites, ícones, itens e PNGs (4bpp GBA)
│   ├── recortar_tipos_essentials.py    # Recorta emblemas de tipos (64x28 -> 32x16 / 32x12)
│   └── testes/rodar.sh                 # Suíte automatizada de integridade
└── projeto-c/                          # Engine pret/pokefirered em C e Assembly
```

| Documento | Conteúdo |
|---|---|
| [`AGENTS.md`](AGENTS.md) | Fluxo de edição, mapa de dependências entre arquivos e prompts para IA |
| [`abstracao/docs/GUIA_COMPILACAO.md`](abstracao/docs/GUIA_COMPILACAO.md) | Dependências, instalação do `agbcc` e comandos de build |
| [`abstracao/docs/GUIA_IMPORTAR_ESSENTIALS.md`](abstracao/docs/GUIA_IMPORTAR_ESSENTIALS.md) | Importação e suavização de assets do Pokémon Essentials / Essentials FRLG |
| [`abstracao/docs/INDICE.md`](abstracao/docs/INDICE.md) | Índice completo da documentação e dos espelhos `.md` |

---

### 7. Aviso Legal e Licenciamento

Este projeto segue **exatamente o mesmo modelo de licenciamento e conformidade legal do [`pret/pokefirered`](https://github.com/pret/pokefirered)**:

- **Sem arquivo `LICENSE` open-source sobre o código/assets do jogo:** assim como o repositório `pret/pokefirered`, este fork não aplica licenças permissivas ou copyleft sobre o código decompilado ou os assets originais do jogo.
- **Nenhuma ROM é distribuída:** arquivos `.gba` compilados são ignorados pelo `.gitignore` e nunca são publicados neste repositório. Cada usuário deve compilar sua própria cópia localmente a partir do código-fonte.
- **Propriedade intelectual:** *Pokémon*, *Pokémon FireRed* e todos os nomes, personagens, gráficos, músicas e marcas registradas pertencem exclusivamente à **Nintendo, Game Freak, Creatures Inc. e The Pokémon Company**.
- **Propósito educacional:** projeto não-oficial, sem fins lucrativos e sem qualquer afiliação ou endosso das detentoras dos direitos.

---

### 💡 Engenharia por Trás do Projeto: Por que Isso Importa Além dos Jogos

Embora o **Pokémon FireRed Maker** tenha nascido de uma motivação lúdica — permitir que qualquer pessoa crie sua própria versão de um clássico do Game Boy Advance —, toda a sua arquitetura aplica na prática conceitos sólidos e amplamente utilizados na engenharia de software moderna: **camadas de abstração**, **fonte única de verdade (*Single Source of Truth*)**, **geração determinística de código**, **validação cruzada de contratos**, **automação de testes** e até **processamento perceptual de imagens** (Lanczos com alfa pré-multiplicado e quantização em espaço CIELAB).

Mais do que os detalhes técnicos isolados, o valor central deste projeto está na **resolução de problemas complexos**. Trabalhar diretamente sobre uma base de código legado com mais de duas décadas — escrita em **C antigo e Assembly ARM** para um hardware com restrições severas de memória e paleta de cores — exige alto domínio técnico e impõe uma barreira enorme para quem quer apenas criar conteúdo. Ao construir uma camada de abstração segura, transformamos um sistema de baixo nível complexo em algo intuitivo, editável por meio de arquivos de texto legíveis (`.json` e `.md`) e protegido por validações antes de qualquer compilação.

Esse mesmo princípio guia a evolução atual do mercado de tecnologia. Grande parte das plataformas modernas — e de forma ainda mais evidente a própria **Inteligência Artificial** — atua exatamente como uma camada de abstração sobre fundamentos técnicos profundos e complexos, reduzindo a fricção operacional para que desenvolvedores e criadores foquem no produto, na lógica e na criatividade no dia a dia.

---

## 🇺🇸 English

### 1. Overview & Highlights

**Pokémon FireRed Maker** turns the official [`pret/pokefirered`](https://github.com/pret/pokefirered) decompilation into an accessible creation framework for both human developers and AI assistants.

> **💡 Using it with a web AI:** The main goal of this project is to let anyone edit the game using a **web AI** (such as ChatGPT, Claude, or Gemini). To get started, simply send this **`README.md`** and **`AGENTS.md`** to the AI — it will have all the context needed to guide you step by step.

- **Full Abstraction Layer (`abstracao/`):** edit Pokémon species, moves, items, types, wild encounters, trainers, sprites, maps, dialogues, and audio in clean structured files without touching C code for most tasks.
- **Complete Asset Mirroring (Pokémon Essentials style):** all **66 graphics categories** (`2,600+` PNGs), maps, event scripts, and sound assets from FireRed are mirrored in `abstracao/graphics/`, `abstracao/data/`, and `abstracao/sound/`.
- **Human & AI-Readable Markdown (`abstracao/dados_md/`):** 8 `PBS`-style `.md` files (`pokedex.md`, `pokemon.md`, `types.md`, `moves.md`, `encounter.md`, `trainers_comuns.md`, `trainers_chefes.md`, `trainers_rival.md`) kept automatically in sync for fast inspection and low-token AI context.
- **JSON Single Source of Truth (`abstracao/dados/` & `abstracao/configs/`):** automatic schema and cross-reference validation before generating C headers.
- **Pokémon Essentials Asset Importer & Smoother:** built-in CLI tools ([`importar_essentials.py`](ferramentas/importar_essentials.py) and [`recortar_tipos_essentials.py`](ferramentas/recortar_tipos_essentials.py)) using **premultiplied-alpha Lanczos downscaling + CIELAB Ward quantization** to convert sprites, icons, items, and type badges without jagged edges or alpha halos.
- **AI-First Workflow (`AGENTS.md`):** clear dependency map and ready-to-use prompts for ChatGPT, Claude, Gemini, or local coding agents.

---

### 2. Three-Layer Architecture

```text
abstracao/  (EDIT HERE)
  ├── dados/*.json        <- Single source of truth (game data)
  ├── configs/*.json      <- Types, abilities, and species list
  ├── dados_md/*.md       <- Readable Essentials/PBS-style mirror
  ├── graphics/           <- All 66 GBA graphics folders (.png & .pal)
  ├── data/               <- Maps, event scripts, tilesets, layouts, texts
  └── sound/              <- Editable music, cries, and samples
        │
        ▼  ./compilar.sh --check   (validate.py + build.py + sync_assets.py + sync_md.py)
projeto-c/  (Auto-generated C & Assembly — pret/pokefirered base)
        │
        ▼  ./compilar.sh           (builds with agbcc + arm-none-eabi + gbagfx)
pokefirered.gba  (Final playable ROM for mGBA / real hardware)
```

---

### 3. Prerequisites & Setup

#### System Dependencies (Ubuntu / Debian / WSL)
```bash
sudo apt update
sudo apt install -y build-essential binutils-arm-none-eabi libpng-dev zlib1g-dev python3 python3-pip
python3 -m pip install pillow
```

#### `agbcc` Compiler (required on first setup)
The GBA ARM/Thumb C compiler (`agbcc`) must be built and installed into `projeto-c/`:

```bash
git clone [https://github.com/pret/agbcc.git](https://github.com/pret/agbcc.git)
cd agbcc
./build.sh
./install.sh /path/to/pokemonfireredmaker/projeto-c
```

---

### 4. Quick Start

```bash
# 1. Validate JSONs, sync assets, generate C files, and refresh dados_md/*.md
./compilar.sh --check

# 2. Run the automated integrity test suite
./ferramentas/testes/rodar.sh

# 3. Compile the final ROM (outputs ./pokefirered.gba at repo root)
./compilar.sh
```

---

### 5. How to Edit the Game (Humans & AIs)

1. **Inspect game data quickly:** open the relevant file in `abstracao/dados_md/` (e.g., `pokemon.md` or `trainers_chefes.md`).
2. **Edit the source of truth:** update `abstracao/dados/*.json` or `abstracao/configs/*.json` (or edit a `.md` file directly and run `python3 ferramentas/sync_md.py --import`).
3. **Import & smooth Pokémon Essentials assets or standalone PNGs:**
   ```bash
   # Import sprites, party icon, footprint, and Pokédex entry from an Essentials folder or .zip
   python3 ferramentas/importar_essentials.py pokemon \
     --source /path/to/Essentials_FRLG \
     --names CHARIZARD \
     --icons --footprints --with-pokedex

   # Smooth and quantize any standalone PNG into 4bpp (16-color GBA indexed PNG)
   python3 ferramentas/importar_essentials.py smooth \
     --input my_sprite.png \
     --output abstracao/graphics/pokemon/charizard/front.png \
     --pal abstracao/graphics/pokemon/charizard/normal.pal \
     --width 64 --height 64 --bottom-margin 2
   ```
4. **Validate & build:** run `./compilar.sh --check`, `./ferramentas/testes/rodar.sh`, and `./compilar.sh`.

For full dependency rules and AI prompts, see [`AGENTS.md`](AGENTS.md) and [`abstracao/docs/GUIA_IMPORTAR_ESSENTIALS.md`](abstracao/docs/GUIA_IMPORTAR_ESSENTIALS.md).

---

### 6. Project Structure & Documentation

```text
pokemonfireredmaker/
├── AGENTS.md                           # Main guide for AIs and creators
├── README.md                           # Bilingual documentation (PT-BR / EN-US)
├── compilar.sh                         # One-command validation and ROM build
├── abstracao/
│   ├── configs/                        # types.json, abilities.json, capturable_species.json
│   ├── dados/                          # Official JSONs (species, moves, items, trainers, encounters...)
│   ├── dados_md/                       # 8 readable Essentials/PBS-style .md files
│   ├── graphics/                       # 66 folders of sprites, icons, UI, and palettes
│   ├── data/                           # Maps, event scripts, tilesets, and texts
│   ├── sound/                          # Music, cries, and samples
│   ├── scripts/                        # gen_*.py generators (JSON -> C)
│   └── docs/                           # Additional technical guides
├── ferramentas/
│   ├── build.py                        # Orchestrates sync_assets -> gen_* -> sync_md
│   ├── validate.py                     # Schema and cross-reference validator
│   ├── sync_assets.py                  # Mirrors and syncs graphics/data/sound -> projeto-c/
│   ├── sync_md.py                      # Syncs dados_md/*.md <-> JSONs
│   ├── exportar_c.py                   # Extracts baseline from projeto-c/ -> abstracao/
│   ├── importar_essentials.py          # Imports/smooths sprites, icons, items, and PNGs (4bpp GBA)
│   ├── recortar_tipos_essentials.py    # Slices type badges (64x28 -> 32x16 / 32x12)
│   └── testes/rodar.sh                 # Automated integrity test suite
└── projeto-c/                          # pret/pokefirered C & Assembly engine
```

| Document | Description |
|---|---|
| [`AGENTS.md`](AGENTS.md) | Editing workflow, cross-file dependency map, and AI prompts |
| [`abstracao/docs/GUIA_COMPILACAO.md`](abstracao/docs/GUIA_COMPILACAO.md) | Dependencies, `agbcc` setup, and build commands |
| [`abstracao/docs/GUIA_IMPORTAR_ESSENTIALS.md`](abstracao/docs/GUIA_IMPORTAR_ESSENTIALS.md) | Importing and smoothing Pokémon Essentials / Essentials FRLG assets |
| [`abstracao/docs/INDICE.md`](abstracao/docs/INDICE.md) | Full index of documentation and `.md` mirrors |

---

### 7. Legal Notice & Licensing

This repository follows the **exact same licensing and legal posture as [`pret/pokefirered`](https://github.com/pret/pokefirered)**:

- **No open-source `LICENSE` file over decompiled game code/assets:** just like `pret/pokefirered`, this fork intentionally does not apply an open-source license over decompiled game code or original game assets.
- **No compiled ROMs distributed:** compiled `.gba` binaries are excluded via `.gitignore` and are never published in this repository. Users must build their own ROM locally from source.
- **Intellectual property:** *Pokémon*, *Pokémon FireRed*, and all related names, characters, artwork, music, and trademarks belong exclusively to **Nintendo, Game Freak, Creatures Inc. and The Pokémon Company**.
- **Educational purpose:** unofficial, non-commercial software engineering project with no affiliation with or endorsement by the rights holders.

---

### 💡 Engineering Behind the Project: Why This Matters Beyond Games

Although **Pokémon FireRed Maker** started from a playful goal — empowering anyone to customize a classic Game Boy Advance title — its architecture applies practical principles widely used across production software engineering: **abstraction layers**, **Single Source of Truth**, **deterministic code generation**, **cross-reference contract validation**, **automated testing**, and **perceptual image processing** (premultiplied-alpha Lanczos resampling and CIELAB Ward color quantization).

Beyond the individual technical pieces, the core achievement here is **complex problem-solving**. Dealing with a decades-old legacy codebase written in **low-level C and ARM Assembly** for severely constrained hardware (the Game Boy Advance) creates a steep barrier to entry. By designing a clean, validated abstraction layer on top of that engine, we turned a fragile low-level system into something simple, safe, and approachable through structured text files (`.json` and `.md`) and ready-to-use asset pipelines.

This mirrors a defining pattern in today's technology landscape: modern developer platforms — and, most notably, **Artificial Intelligence** itself — act as abstraction layers over deep, intricate technical foundations, removing friction so people can focus on problem-solving, product logic, and creativity in their day-to-day work.
