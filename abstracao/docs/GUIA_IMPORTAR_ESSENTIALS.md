# Guia de Importação e Suavização de Assets do Pokémon Essentials / Essentials FRLG

Este guia explica como exportar/importar sprites, ícones, footprints, itens, emblemas de tipos e descrições da Pokédex de projetos **Pokémon Essentials** (incluindo **Essentials FRLG**) — seja a partir de uma **pasta extraída** ou diretamente de um arquivo **`.zip`** — para dentro do `pokemonfireredmaker`, sem serrilhado e 100% compatível com o compilador GBA (`gbagfx`).

---

## 1. Pré-requisito

As ferramentas usam apenas Python 3 e a biblioteca **Pillow** (`PIL`):

```bash
python3 -m pip install pillow
```

---

## 2. Diferenças Técnicas: Essentials vs. FireRed GBA

| Asset | Padrão no Essentials / Essentials FRLG | Padrão no FireRed GBA (`abstracao/graphics/`) | Onde fica no `pokemonfireredmaker` |
|---|---|---|---|
| **Sprites de Pokémon** (`Front`, `Back`, `Front shiny`, `Back shiny`) | RGBA `96×96`, `160×160` ou `192×192` | `64×64` PNG indexado **4bpp** (16 cores, índice `0` transparente). `front.png` e `back.png` compartilham a mesma paleta (`normal.pal` e `shiny.pal`). | `abstracao/graphics/pokemon/<especie>/` |
| **Ícones de Party** (`Icons`) | Sheet horizontal `128×64` (2 frames lado a lado) | `32×64` vertical (2 frames de `32×32` empilhados), 4bpp usando **uma das 3 paletas compartilhadas** (`icon_palette_0..2.pal`). | `abstracao/graphics/pokemon/<especie>/icon.png` |
| **Footprints** (`Footprints`) | PNG pequeno com fundo branco/transparente | `16×16` PNG **1bpp grayscale** (0 = pegada, 1 = fundo). | `abstracao/graphics/pokemon/<especie>/footprint.png` |
| **Ícones de Itens** (`Graphics/Items/`) | RGBA `48×48` | `24×24` PNG indexado 4bpp + `.pal` JASC-PAL de 16 cores. | `abstracao/graphics/items/icons/` e `icon_palettes/` |
| **Emblemas de Tipos** (`Graphics/UI/types.png`) | Sheet vertical em blocos `64×28` | `32×12` (limpo) ou `32×16` (com 4px de padding inferior) usando `pokemon_types.pal`. *(No FireRed vanilla, o menu de status usa `interface/menu_info.png` 128×128.)* | `abstracao/graphics/interface/` |

---

## 3. Como Funciona a Suavização de Pixels

Redimensionar sprites `96×96` ou `160×160` diretamente para `64×64` com *Nearest-Neighbor* gera **serrilhado forte** e perda de detalhes (especialmente em olhos e contornos). Já usar um filtro comum sem tratar transparência cria **halo escuro/esverdeado** ao redor do Pokémon.

O script [`ferramentas/importar_essentials.py`](../../ferramentas/importar_essentials.py) resolve isso em 4 etapas automáticas:

1. **Detecção de escala inteira (`_undo_integer_scale`):** se o sprite do Essentials foi apenas ampliado 2×, 3× ou 4× (ex.: `192×192` vindo de `96×96`), o script desfaz a ampliação antes de tudo.
2. **Preservação 1:1 (*pixel-perfect*):** após recortar a área útil, se a arte já couber em `64×64`, ela é mantida **1:1 sem nenhum redimensionamento**.
3. **Lanczos com alfa pré-multiplicado (`_premultiplied_lanczos`):** quando precisa reduzir de tamanho, as cores RGB são multiplicadas pelo canal alfa antes do filtro Lanczos e restauradas depois (`a >= 128`), eliminando halos de borda e removendo pixels isolados.
4. **Quantização perceptual Ward em CIELAB (`_build_ward_lab_palette`):** reduz as cores de `front` + `back` juntos para **15 cores + transparência (índice 0)** em espaço perceptual CIELAB, preservando contornos e contraste. A `shiny.pal` é gerada mantendo a correspondência de índices por pixel (quando a silhueta coincide com `IoU ≥ 0.80`) ou por luminância.

> Caso prefira pixel-art bruto sem suavização, passe a flag `--no-smooth`.

---

## 4. Comandos Prontos

### 4.1 Importar Pokémon (Sprites + Ícones + Footprints + Pokédex)

Funciona tanto com `--source /caminho/Essentials_FRLG` (pasta) quanto `--source /caminho/essentials.zip`:

```bash
# Substituir os gráficos de uma espécie (ex.: Charizard)
python3 ferramentas/importar_essentials.py pokemon \
  --source /caminho/para/Essentials_FRLG \
  --names CHARIZARD \
  --icons --footprints --with-pokedex
```

Importar usando um nome do Essentials para outra pasta destino no FireRed (`--target`):

```bash
python3 ferramentas/importar_essentials.py pokemon \
  --source /caminho/para/essentials.zip \
  --names LUCARIO \
  --target riolu_custom \
  --icons
```

> **Atenção ao `icon.png`:** ao rodar com `--icons`, o comando imprime algo como `icon.png (gMonIconPaletteIndices=1)`. Se você estiver trocando ou adicionando uma espécie no C, confira se o índice `[SPECIES_NOME]` em `projeto-c/src/pokemon_icon.c` (`gMonIconPaletteIndices`) corresponde ao número informado para as cores do ícone aparecerem certas no jogo.

Para simular sem gravar nada no disco, adicione `--dry-run`.

---

### 4.2 Importar Ícones de Itens (`24×24`)

```bash
python3 ferramentas/importar_essentials.py item \
  --source /caminho/para/Essentials_FRLG \
  --names POTION MASTERBALL \
  --target master_ball
```
*(Sem `--target`, o nome do arquivo salvo é `<nome_em_minusculas>.png` e `.pal`; `--target` aceita 1 item por vez.)*

---

### 4.3 Suavizar e Converter Qualquer PNG Avulso (`smooth`)

Mesmo que você tenha desenhado ou baixado um PNG comum (RGBA grande, fora do Essentials), use o subcomando `smooth` para convertê-lo para PNG indexado **4bpp** pronto para o GBA:

```bash
python3 ferramentas/importar_essentials.py smooth \
  --input meu_sprite_grande.png \
  --output abstracao/graphics/pokemon/charizard/front.png \
  --pal abstracao/graphics/pokemon/charizard/normal.pal \
  --width 64 --height 64 --colors 16 --bottom-margin 2
```

---

### 4.4 Recortar Emblemas de Tipos (`Graphics/UI/types.png`)

```bash
python3 ferramentas/recortar_tipos_essentials.py \
  --source /caminho/para/Essentials_FRLG \
  --mode all \
  --out-dir abstracao/graphics/interface/types_exportados
```

Modos disponíveis em `--mode`:
- `gba32x16` *(padrão)*: emblema `32×12` dentro de canvas `32×16` (4px de padding inferior transparente), quantizado em CIELAB para `pokemon_types.pal`.
- `clean32x12`: emblema `32×12` sem padding, quantizado em 4bpp.
- `raw64x28`: recorte RGBA original do Essentials.
- `all`: gera as três pastas (`gba_32x16/`, `clean_32x12/`, `raw_64x28/`).

Adicione `--smooth` se quiser aplicar Lanczos pré-multiplicado na redução `64×28 → 32×12`.

---

## 5. Validar e Compilar Após Importar

Depois de gerar ou atualizar qualquer asset em `abstracao/graphics/` (ou descrições da Pokédex), sincronize e compile:

```bash
./compilar.sh --check          # Sincroniza assets -> projeto-c/, valida JSONs e atualiza .md
./ferramentas/testes/rodar.sh  # Roda os testes de integridade
./compilar.sh                  # Gera pokefirered.gba
```

---

## 6. Prompts Prontos para IAs Web

- *"Leia `abstracao/docs/GUIA_IMPORTAR_ESSENTIALS.md` e importe os sprites, ícone e descrição da Pokédex de `CHARIZARD` e `ARCANINE` a partir de `/caminho/Essentials_FRLG` usando `ferramentas/importar_essentials.py`, depois rode `./compilar.sh --check`."*
- *"Use `ferramentas/importar_essentials.py smooth` para converter `meu_icone.png` em `24x24` 4bpp (16 cores) salvando em `abstracao/graphics/items/icons/potion.png` e `abstracao/graphics/items/icon_palettes/potion.pal`."*
- *"Use `ferramentas/recortar_tipos_essentials.py` para exportar os emblemas de `Graphics/UI/types.png` do meu Essentials em modo `all` para inspeção."*
