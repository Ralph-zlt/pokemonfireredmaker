#!/usr/bin/env python3
"""Recorta emblemas de tipos (64x28) do Pokémon Essentials para o padrão GBA.

Suporta saída em:
  - gba32x16: reduz para 32x12 em canvas 32x16 (4px padding inferior), 4bpp indexado
  - clean32x12: reduz para 32x12 sem padding, 4bpp indexado
  - raw64x28: recorte RGBA original do Essentials
  - all: gera as três variantes em subpastas separadas
"""

from __future__ import annotations

import argparse
import io
import re
import sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

from importar_essentials import (  # noqa: E402
    EssentialsSource,
    _lab_dist2,
    _premultiplied_lanczos,
    _rgba_pixels,
    _srgb_to_lab,
    read_jasc_pal,
    write_indexed_png,
)

DEFAULT_PALETTE = ROOT / "abstracao" / "graphics" / "interface" / "pokemon_types.pal"
DEFAULT_OUT_DIR = ROOT / "abstracao" / "graphics" / "interface" / "types_exportados"


def _parse_types_txt(text: str) -> list[tuple[int, str]]:
    """Extrai pares (IconPosition, NOME_TIPO) de PBS/types.txt."""
    entries: list[tuple[int, str]] = []
    for block in re.split(r"#-+\r?\n", text):
        m_name = re.search(r"^\s*\[([A-Za-z0-9_]+)\]\s*$", block, re.MULTILINE)
        m_pos = re.search(r"^\s*IconPosition\s*=\s*(\d+)\s*$", block, re.MULTILINE)
        if m_name and m_pos:
            entries.append((int(m_pos.group(1)), m_name.group(1).lower()))
    entries.sort(key=lambda item: item[0])
    return entries


def _quantize_to_palette(im: Image.Image, palette16: list[tuple[int, int, int]]) -> list[int]:
    pal_labs = [_srgb_to_lab(c) for c in palette16[1:]]
    cache: dict[tuple[int, int, int], int] = {}
    indices: list[int] = []
    for r, g, b, a in _rgba_pixels(im):
        if a < 64:
            indices.append(0)
        else:
            rgb = (r, g, b)
            idx = cache.get(rgb)
            if idx is None:
                lab = _srgb_to_lab(rgb)
                best_i = 1
                best_d = _lab_dist2(lab, pal_labs[0])
                for k in range(1, len(pal_labs)):
                    d = _lab_dist2(lab, pal_labs[k])
                    if d < best_d:
                        best_d = d
                        best_i = k + 1
                idx = best_i
                cache[rgb] = idx
            indices.append(idx)
    return indices


def _resize_badge(cell: Image.Image, smooth: bool) -> Image.Image:
    if smooth:
        return _premultiplied_lanczos(cell, 32, 12)
    return cell.resize((32, 12), Image.Resampling.NEAREST)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Recorta emblemas de tipos (Graphics/UI/types.png) do Pokémon Essentials."
    )
    parser.add_argument(
        "--source",
        required=True,
        help="Pasta do Essentials, arquivo .zip ou caminho direto para types.png",
    )
    parser.add_argument(
        "--types-txt",
        help="Opcional: caminho para PBS/types.txt (auto-detectado se --source for pasta/zip)",
    )
    parser.add_argument(
        "--palette",
        default=str(DEFAULT_PALETTE),
        help="Paleta JASC-PAL de 16 cores (padrão: abstracao/graphics/interface/pokemon_types.pal)",
    )
    parser.add_argument(
        "--out-dir",
        default=str(DEFAULT_OUT_DIR),
        help="Diretório de saída (padrão: abstracao/graphics/interface/types_exportados)",
    )
    parser.add_argument(
        "--mode",
        choices=("gba32x16", "clean32x12", "raw64x28", "all"),
        default="gba32x16",
        help="Formato de saída (padrão: gba32x16)",
    )
    parser.add_argument(
        "--smooth",
        action="store_true",
        help="Usa Lanczos pré-multiplicado ao reduzir 64x28 -> 32x12 (padrão: NEAREST)",
    )
    args = parser.parse_args()

    src_path = Path(args.source)
    out_dir = Path(args.out_dir)
    types_txt_text: str | None = None

    if src_path.is_file() and src_path.suffix.lower() == ".png":
        sheet = Image.open(src_path).convert("RGBA")
        if args.types_txt:
            types_txt_text = Path(args.types_txt).read_text(encoding="utf-8-sig")
    else:
        with EssentialsSource(src_path) as src:
            png_entry = src.find_file(["Graphics/UI/types.png"])
            if not png_entry:
                raise SystemExit(f"Graphics/UI/types.png não encontrado em {src_path}")
            sheet = Image.open(io.BytesIO(src.read_bytes(png_entry))).convert("RGBA")
            if args.types_txt:
                types_txt_text = Path(args.types_txt).read_text(encoding="utf-8-sig")
            else:
                txt_entry = src.find_file(["PBS/types.txt"])
                if txt_entry:
                    types_txt_text = src.read_bytes(txt_entry).decode("utf-8-sig", errors="replace")

    cell_h = 28
    max_rows = sheet.height // cell_h
    if types_txt_text:
        items = [(pos, name) for pos, name in _parse_types_txt(types_txt_text) if pos < max_rows]
    else:
        items = [(i, f"type_{i:02d}") for i in range(max_rows)]

    palette16: list[tuple[int, int, int]] | None = None
    if args.mode in ("gba32x16", "clean32x12", "all"):
        pal_path = Path(args.palette)
        if not pal_path.exists():
            raise SystemExit(f"Paleta não encontrada: {pal_path}")
        palette16 = read_jasc_pal(pal_path)

    for pos, name in items:
        y0 = pos * cell_h
        cell = sheet.crop((0, y0, min(64, sheet.width), y0 + cell_h))

        if args.mode in ("raw64x28", "all"):
            raw_dir = out_dir / "raw_64x28" if args.mode == "all" else out_dir
            raw_dir.mkdir(parents=True, exist_ok=True)
            cell.save(raw_dir / f"{name}.png")

        if args.mode in ("clean32x12", "all"):
            assert palette16 is not None
            small = _resize_badge(cell, args.smooth)
            idx_32x12 = _quantize_to_palette(small, palette16)
            clean_dir = out_dir / "clean_32x12" if args.mode == "all" else out_dir
            write_indexed_png(clean_dir / f"{name}.png", 32, 12, palette16, idx_32x12)

        if args.mode in ("gba32x16", "all"):
            assert palette16 is not None
            small = _resize_badge(cell, args.smooth)
            idx_32x12 = _quantize_to_palette(small, palette16)
            idx_32x16 = idx_32x12 + [0] * (32 * 4)
            gba_dir = out_dir / "gba_32x16" if args.mode == "all" else out_dir
            write_indexed_png(gba_dir / f"{name}.png", 32, 16, palette16, idx_32x16)

    print(f"[ok] {len(items)} emblemas de tipos exportados em {out_dir} (modo={args.mode})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
