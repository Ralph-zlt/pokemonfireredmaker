#!/usr/bin/env python3
"""Importa e suaviza assets do Pokémon Essentials (pasta ou .zip) para o padrão GBA.

Subcomandos:
  pokemon   Importa sprites (front/back/paletas) e opcionalmente ícones, footprints e Pokédex.
  item      Importa ícones de itens (24x24 4bpp + .pal).
  smooth    Suaviza e quantiza qualquer PNG avulso para o padrão indexado 4bpp do GBA.
"""

from __future__ import annotations

import argparse
import collections
import io
import json
import re
import textwrap
import zipfile
import zlib
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_POKEMON_DIR = ROOT / "abstracao" / "graphics" / "pokemon"
DEFAULT_ICON_PALETTES_DIR = DEFAULT_POKEMON_DIR / "icon_palettes"
DEFAULT_ITEM_ICONS_DIR = ROOT / "abstracao" / "graphics" / "items" / "icons"
DEFAULT_ITEM_PALS_DIR = ROOT / "abstracao" / "graphics" / "items" / "icon_palettes"
DEFAULT_POKEDEX_DIR = ROOT / "abstracao" / "dados" / "texts"


# ---------------------------------------------------------------------------
# Utilitários PNG / JASC-PAL compatíveis com gbagfx
# ---------------------------------------------------------------------------

def _rgba_pixels(im: Image.Image) -> list[tuple[int, int, int, int]]:
    rgba = im.convert("RGBA") if im.mode != "RGBA" else im
    if hasattr(rgba, "get_flattened_data"):
        return list(rgba.get_flattened_data())
    return list(rgba.getdata())


def _png_chunk(tag: bytes, data: bytes) -> bytes:
    return (
        len(data).to_bytes(4, "big")
        + tag
        + data
        + (zlib.crc32(tag + data) & 0xFFFFFFFF).to_bytes(4, "big")
    )


def write_indexed_png(
    path: Path,
    w: int,
    h: int,
    palette16: list[tuple[int, int, int]],
    indices: list[int],
) -> None:
    """Escreve PNG indexado 4-bit (4bpp) com índice 0 transparente (tRNS)."""
    if len(palette16) != 16:
        raise ValueError(f"Paleta deve ter exatamente 16 cores (recebeu {len(palette16)})")
    if len(indices) != w * h:
        raise ValueError(f"Esperava {w * h} pixels, recebeu {len(indices)}")

    ihdr = w.to_bytes(4, "big") + h.to_bytes(4, "big") + bytes([4, 3, 0, 0, 0])
    plte = b"".join(bytes((max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b)))) for r, g, b in palette16)
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        row = indices[y * w : (y + 1) * w]
        for x in range(0, w, 2):
            hi = row[x] & 0x0F
            lo = row[x + 1] & 0x0F if x + 1 < w else 0
            raw.append((hi << 4) | lo)

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"PLTE", plte)
        + _png_chunk(b"tRNS", b"\x00")
        + _png_chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + _png_chunk(b"IEND", b"")
    )


def write_gray1_png(path: Path, w: int, h: int, white_bits: list[int]) -> None:
    """Escreve PNG 1-bit grayscale (para footprints 16x16)."""
    if len(white_bits) != w * h:
        raise ValueError(f"Esperava {w * h} bits, recebeu {len(white_bits)}")
    ihdr = w.to_bytes(4, "big") + h.to_bytes(4, "big") + bytes([1, 0, 0, 0, 0])
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        row = white_bits[y * w : (y + 1) * w]
        for x in range(0, w, 8):
            byte = 0
            for i in range(8):
                if x + i < w and row[x + i]:
                    byte |= 1 << (7 - i)
            raw.append(byte)

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + _png_chunk(b"IEND", b"")
    )


def read_jasc_pal(path: Path) -> list[tuple[int, int, int]]:
    """Lê arquivo JASC-PAL com 16 cores RGB."""
    lines = [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if len(lines) < 19 or not lines[0].startswith("JASC-PAL"):
        raise ValueError(f"Arquivo JASC-PAL inválido: {path}")
    return [tuple(int(v) for v in line.split()[:3]) for line in lines[3:19]]


def write_jasc_pal(path: Path, palette16: list[tuple[int, int, int]]) -> None:
    """Escreve arquivo JASC-PAL com 16 cores RGB (terminação CRLF padrão gbagfx)."""
    if len(palette16) != 16:
        raise ValueError(f"Paleta deve ter 16 cores (recebeu {len(palette16)})")
    text = (
        "JASC-PAL\r\n0100\r\n16\r\n"
        + "\r\n".join(f"{r} {g} {b}" for r, g, b in palette16)
        + "\r\n"
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="")


# ---------------------------------------------------------------------------
# Pipeline de suavização Lanczos (alfa pré-multiplicado) + CIELAB Ward
# ---------------------------------------------------------------------------

def _srgb_to_lab(rgb: tuple[int, int, int]) -> tuple[float, float, float]:
    def lin(c: int) -> float:
        x = c / 255.0
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4

    r, g, b = lin(rgb[0]), lin(rgb[1]), lin(rgb[2])
    x = (0.4124564 * r + 0.3575761 * g + 0.1804375 * b) / 0.95047
    y = 0.2126729 * r + 0.7151522 * g + 0.0721750 * b
    z = (0.0193339 * r + 0.1191920 * g + 0.9503041 * b) / 1.08883

    def f(t: float) -> float:
        return t ** (1.0 / 3.0) if t > 0.008856 else (7.787 * t) + (16.0 / 116.0)

    fx, fy, fz = f(x), f(y), f(z)
    return (116.0 * fy - 16.0, 500.0 * (fx - fy), 200.0 * (fy - fz))


def _lab_dist2(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2


def _undo_integer_scale(im: Image.Image) -> Image.Image:
    """Desfaz escala inteira exata (4x, 3x ou 2x) antes de redimensionar."""
    rgba = im.convert("RGBA")
    w, h = rgba.size
    px = rgba.load()
    for k in (4, 3, 2):
        if w % k == 0 and h % k == 0 and w // k >= 16 and h // k >= 16:
            ok = True
            for y in range(0, h, k):
                for x in range(0, w, k):
                    c = px[x, y]
                    for dy in range(k):
                        for dx in range(k):
                            if px[x + dx, y + dy] != c:
                                ok = False
                                break
                        if not ok:
                            break
                    if not ok:
                        break
                if not ok:
                    break
            if ok:
                return rgba.resize((w // k, h // k), Image.Resampling.NEAREST)
    return rgba


def _premultiplied_lanczos(im: Image.Image, target_w: int, target_h: int) -> Image.Image:
    """Redimensiona com Lanczos em alfa pré-multiplicado e remove ruído isolado."""
    rgba = im.convert("RGBA")
    w, h = rgba.size
    src = rgba.load()
    pm = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dst = pm.load()
    for y in range(h):
        for x in range(w):
            r, g, b, a = src[x, y]
            if a == 0:
                dst[x, y] = (0, 0, 0, 0)
            else:
                f = a / 255.0
                dst[x, y] = (
                    min(255, round(r * f)),
                    min(255, round(g * f)),
                    min(255, round(b * f)),
                    a,
                )

    resized = pm.resize((target_w, target_h), Image.Resampling.LANCZOS)
    out = Image.new("RGBA", (target_w, target_h), (0, 0, 0, 0))
    rp = resized.load()
    op = out.load()
    for y in range(target_h):
        for x in range(target_w):
            r, g, b, a = rp[x, y]
            if a < 128:
                op[x, y] = (0, 0, 0, 0)
            else:
                f = 255.0 / a
                op[x, y] = (
                    min(255, max(0, round(r * f))),
                    min(255, max(0, round(g * f))),
                    min(255, max(0, round(b * f))),
                    255,
                )

    # Remove pixels isolados sem vizinho opaco (4-conectado)
    cleaned = out.copy()
    cp = cleaned.load()
    for y in range(target_h):
        for x in range(target_w):
            if op[x, y][3] == 0:
                continue
            has_nbr = False
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < target_w and 0 <= ny < target_h and op[nx, ny][3] >= 128:
                    has_nbr = True
                    break
            if not has_nbr:
                cp[x, y] = (0, 0, 0, 0)
    return cleaned


def _fit_to_box(
    im: Image.Image,
    target_w: int = 64,
    target_h: int = 64,
    bottom_margin: int | None = 0,
    allow_smooth: bool = True,
) -> Image.Image:
    """Recorta área útil, preserva 1:1 se couber ou suaviza para caber em target_w x target_h."""
    native = _undo_integer_scale(im)
    w, h = native.size
    npix = native.load()
    xs = [x for y in range(h) for x in range(w) if npix[x, y][3] >= 128]
    ys = [y for y in range(h) for x in range(w) if npix[x, y][3] >= 128]
    if not xs:
        return Image.new("RGBA", (target_w, target_h), (0, 0, 0, 0))

    x0, y0, x1, y1 = min(xs), min(ys), max(xs) + 1, max(ys) + 1
    cropped = native.crop((x0, y0, x1, y1))
    cw, ch = cropped.size

    if cw <= target_w and ch <= target_h:
        # Preserva pixels nativos 1:1 sem redimensionamento
        work = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        wp = work.load()
        cp = cropped.load()
        for y in range(ch):
            for x in range(cw):
                r, g, b, a = cp[x, y]
                wp[x, y] = (r, g, b, 255) if a >= 128 else (0, 0, 0, 0)
    else:
        scale = min(target_w / cw, target_h / ch)
        nw = max(1, min(target_w, round(cw * scale)))
        nh = max(1, min(target_h, round(ch * scale)))
        if allow_smooth:
            work = _premultiplied_lanczos(cropped, nw, nh)
        else:
            work = cropped.resize((nw, nh), Image.Resampling.NEAREST)

    canvas = Image.new("RGBA", (target_w, target_h), (0, 0, 0, 0))
    ww, wh = work.size
    dx = (target_w - ww) // 2
    if bottom_margin is None:
        dy = (target_h - wh) // 2
    else:
        margin = bottom_margin if wh <= target_h - bottom_margin else 0
        dy = max(0, target_h - wh - margin)
    canvas.paste(work, (dx, dy), work)
    return canvas


def _build_ward_lab_palette(
    images: list[Image.Image],
    max_colors: int = 15,
) -> list[tuple[int, int, int]]:
    """Quantiza cores opacas via agrupamento hierárquico de Ward em espaço CIELAB."""
    counts: collections.Counter[tuple[int, int, int]] = collections.Counter()
    for im in images:
        for r, g, b, a in _rgba_pixels(im):
            if a >= 128:
                counts[(r, g, b)] += 1
    if not counts:
        return [(255, 0, 255)] + [(0, 0, 0)] * 15

    clusters: list[dict] = []
    for rgb, cnt in counts.most_common(180):
        clusters.append({
            "rgb": rgb,
            "lab": _srgb_to_lab(rgb),
            "w": float(cnt),
            "r_sum": rgb[0] * cnt,
            "g_sum": rgb[1] * cnt,
            "b_sum": rgb[2] * cnt,
        })

    if len(counts) > 180:
        for rgb, cnt in counts.most_common()[180:]:
            lab = _srgb_to_lab(rgb)
            best = min(clusters, key=lambda c: _lab_dist2(lab, c["lab"]))
            best["w"] += cnt
            best["r_sum"] += rgb[0] * cnt
            best["g_sum"] += rgb[1] * cnt
            best["b_sum"] += rgb[2] * cnt
            w = best["w"]
            best["rgb"] = (round(best["r_sum"] / w), round(best["g_sum"] / w), round(best["b_sum"] / w))
            best["lab"] = _srgb_to_lab(best["rgb"])

    while len(clusters) > max_colors:
        best_cost = None
        best_pair = (0, 1)
        n = len(clusters)
        for i in range(n):
            ci = clusters[i]
            wi = ci["w"]
            li = ci["lab"]
            for j in range(i + 1, n):
                cj = clusters[j]
                wj = cj["w"]
                cost = (wi * wj / (wi + wj)) * _lab_dist2(li, cj["lab"])
                if best_cost is None or cost < best_cost:
                    best_cost = cost
                    best_pair = (i, j)
        i, j = best_pair
        ci, cj = clusters[i], clusters[j]
        w = ci["w"] + cj["w"]
        r_sum = ci["r_sum"] + cj["r_sum"]
        g_sum = ci["g_sum"] + cj["g_sum"]
        b_sum = ci["b_sum"] + cj["b_sum"]
        rgb = (round(r_sum / w), round(g_sum / w), round(b_sum / w))
        merged = {
            "rgb": rgb,
            "lab": _srgb_to_lab(rgb),
            "w": w,
            "r_sum": r_sum,
            "g_sum": g_sum,
            "b_sum": b_sum,
        }
        clusters = [c for idx, c in enumerate(clusters) if idx not in (i, j)] + [merged]

    clusters.sort(key=lambda c: _srgb_to_lab(c["rgb"])[0])
    palette = [(255, 0, 255)] + [c["rgb"] for c in clusters]
    while len(palette) < 16:
        palette.append(palette[-1])
    return palette[:16]


def _map_lab_indices(im: Image.Image, palette: list[tuple[int, int, int]]) -> list[int]:
    """Mapeia cada pixel opaco para o índice 1..15 mais próximo em CIELAB."""
    pal_labs = [_srgb_to_lab(c) for c in palette[1:]]
    cache: dict[tuple[int, int, int], int] = {}
    out: list[int] = []
    for r, g, b, a in _rgba_pixels(im):
        if a < 128:
            out.append(0)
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
            out.append(idx)
    return out


def _build_shiny_palette(
    normal_front: Image.Image,
    normal_back: Image.Image,
    normal_indices_f: list[int],
    normal_indices_b: list[int],
    normal_pal: list[tuple[int, int, int]],
    shiny_front: Image.Image,
    shiny_back: Image.Image,
) -> list[tuple[int, int, int]]:
    """Constrói paleta shiny mantendo correspondência de índices com a paleta normal."""
    nf_data = _rgba_pixels(normal_front)
    nb_data = _rgba_pixels(normal_back)
    sf_data = _rgba_pixels(shiny_front)
    sb_data = _rgba_pixels(shiny_back)

    inter = 0
    union = 0
    for npix, spix in zip(nf_data + nb_data, sf_data + sb_data):
        na = npix[3] >= 128
        sa = spix[3] >= 128
        if na and sa:
            inter += 1
        if na or sa:
            union += 1
    iou = (inter / union) if union else 0.0

    if iou >= 0.80:
        buckets: dict[int, list[tuple[int, int, int]]] = {i: [] for i in range(1, 16)}
        for idx, spix in zip(normal_indices_f + normal_indices_b, sf_data + sb_data):
            if idx > 0 and spix[3] >= 128:
                buckets[idx].append(spix[:3])
        shiny_pal = [(255, 0, 255)]
        for i in range(1, 16):
            cols = buckets[i]
            if cols:
                rs = sorted(c[0] for c in cols)[len(cols) // 2]
                gs = sorted(c[1] for c in cols)[len(cols) // 2]
                bs = sorted(c[2] for c in cols)[len(cols) // 2]
                shiny_pal.append((rs, gs, bs))
            else:
                shiny_pal.append(normal_pal[i])
        return shiny_pal

    raw_shiny = _build_ward_lab_palette([shiny_front, shiny_back])
    return [(255, 0, 255)] + raw_shiny[1:16]


def _choose_icon_palette_lab(
    pixels: list[tuple[int, int, int, int]],
    icon_palettes: list[list[tuple[int, int, int]]],
) -> int:
    """Escolhe qual das 3 paletas compartilhadas de ícones do FireRed melhor combina em CIELAB."""
    counts: collections.Counter[tuple[int, int, int]] = collections.Counter()
    for r, g, b, a in pixels:
        if a >= 128:
            counts[(r, g, b)] += 1
    if not counts:
        return 0

    pal_labs = [[_srgb_to_lab(c) for c in pal[1:]] for pal in icon_palettes]
    best_idx = 0
    best_err = None
    for idx, labs in enumerate(pal_labs):
        err = 0.0
        for rgb, cnt in counts.items():
            lab = _srgb_to_lab(rgb)
            err += min(_lab_dist2(lab, pl) for pl in labs) * cnt
        if best_err is None or err < best_err:
            best_err = err
            best_idx = idx
    return best_idx


# ---------------------------------------------------------------------------
# Abstração de fonte Pokémon Essentials (pasta ou .zip)
# ---------------------------------------------------------------------------

class EssentialsSource:
    """Lê arquivos de uma pasta do Pokémon Essentials ou de um arquivo .zip."""

    def __init__(self, source_path: Path):
        self.source_path = source_path
        self._zf: zipfile.ZipFile | None = None
        self._entries: list[str] = []
        if source_path.is_dir():
            for p in source_path.rglob("*"):
                if p.is_file():
                    self._entries.append(p.relative_to(source_path).as_posix())
        elif source_path.is_file() and source_path.suffix.lower() == ".zip":
            self._zf = zipfile.ZipFile(source_path, "r")
            self._entries = [n for n in self._zf.namelist() if not n.endswith("/")]
        else:
            raise FileNotFoundError(f"Fonte Essentials inválida (esperava pasta ou .zip): {source_path}")

        self._by_lower = {e.lower(): e for e in self._entries}

    def close(self) -> None:
        if self._zf is not None:
            self._zf.close()
            self._zf = None

    def __enter__(self) -> "EssentialsSource":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def read_bytes(self, rel_path: str) -> bytes:
        if self._zf is not None:
            return self._zf.read(rel_path)
        return (self.source_path / rel_path).read_bytes()

    @staticmethod
    def _rank_candidate(path_lower: str) -> tuple[int, int, int, str]:
        is_backup = 1 if ("backup" in path_lower or "android_port" in path_lower or "mkxp-z" in path_lower) else 0
        is_gen9 = 1 if "/gen9/" in path_lower or path_lower.startswith("gen9/") else 0
        return (is_backup, is_gen9, path_lower.count("/"), path_lower)

    def find_file(self, suffixes: list[str]) -> str | None:
        """Encontra o melhor caminho que termina com qualquer um dos sufixos (case-insensitive)."""
        norm_suffixes = [s.lower().lstrip("/") for s in suffixes]
        matches: list[str] = []
        for low, orig in self._by_lower.items():
            for suf in norm_suffixes:
                if low == suf or low.endswith("/" + suf):
                    matches.append(orig)
                    break
        if not matches:
            return None
        matches.sort(key=lambda m: self._rank_candidate(m.lower()))
        return matches[0]

    def find_pokemon_asset(self, folder: str, ess_name: str) -> str | None:
        clean = ess_name.strip()
        candidates = [
            f"Graphics/Pokemon/{folder}/{clean}.png",
            f"Graphics/Battlers/{clean}.png" if folder == "Front" else "",
        ]
        candidates = [c for c in candidates if c]
        return self.find_file(candidates)

    def find_item_asset(self, item_name: str) -> str | None:
        clean = item_name.strip()
        return self.find_file([f"Graphics/Items/{clean}.png"])

    def find_pbs_pokemon_files(self) -> list[str]:
        hits = [
            orig
            for low, orig in self._by_lower.items()
            if (low.endswith("/pbs/pokemon.txt") or low == "pbs/pokemon.txt" or re.search(r"(^|/)pbs/pokemon_base.*\.txt$", low))
            and "backup" not in low
        ]
        hits.sort(key=lambda m: self._rank_candidate(m.lower()))
        return hits


# ---------------------------------------------------------------------------
# Pokédex PBS -> JSON
# ---------------------------------------------------------------------------

def _wrap_pokedex_lines(text: str) -> list[str]:
    clean = re.sub(r"\s+", " ", text.strip())
    clean = re.sub(r"\bPok[eé]mon\b", "POKéMON", clean, flags=re.IGNORECASE)
    wrapped = textwrap.wrap(clean, width=40, break_long_words=False)
    if not wrapped:
        return [""]
    if len(wrapped) > 3:
        wrapped = wrapped[:2] + [" ".join(wrapped[2:])]
    return [line + ("\\n" if idx < len(wrapped) - 1 else "") for idx, line in enumerate(wrapped)]


def _load_pbs_pokedex_map(src: EssentialsSource) -> dict[str, str]:
    result: dict[str, str] = {}
    for pbs_path in src.find_pbs_pokemon_files():
        content = src.read_bytes(pbs_path).decode("utf-8-sig", errors="replace")
        for block in re.split(r"#-+\r?\n", content):
            m_id = re.search(r"^\s*\[([A-Z0-9_]+)\]\s*$", block, re.MULTILINE)
            m_dex = re.search(r"^\s*Pokedex\s*=\s*(.+)$", block, re.MULTILINE)
            if m_id and m_dex:
                result[m_id.group(1).upper()] = m_dex.group(1).strip()
    return result


def _to_pascal(name: str) -> str:
    return "".join(part.capitalize() for part in re.split(r"[_\-\s]+", name.strip()) if part)


def _update_pokedex_jsons(pokedex_dir: Path, ess_name: str, desc_text: str, dry_run: bool) -> list[str]:
    symbol = f"g{_to_pascal(ess_name)}PokedexText"
    lines = _wrap_pokedex_lines(desc_text)
    updated: list[str] = []
    for fname in ("pokedex_text_fr.json", "pokedex_text_lg.json"):
        jpath = pokedex_dir / fname
        if not jpath.exists():
            continue
        data = json.loads(jpath.read_text(encoding="utf-8"))
        found = False
        for entry in data.get("texts", []):
            if entry.get("symbol") == symbol:
                entry["lines"] = lines
                found = True
                break
        if found:
            if not dry_run:
                jpath.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            updated.append(f"{fname}:{symbol}")
    return updated


# ---------------------------------------------------------------------------
# Subcomandos
# ---------------------------------------------------------------------------

def _process_icon_image(raw_bytes: bytes, allow_smooth: bool) -> Image.Image:
    """Converte ícone horizontal 128x64 (2 frames) do Essentials em vertical 32x64 (2x 32x32)."""
    im = Image.open(io.BytesIO(raw_bytes)).convert("RGBA")
    w, h = im.size
    fw = max(1, w // 2)
    out = Image.new("RGBA", (32, 64), (0, 0, 0, 0))
    for frame_idx, x0 in enumerate((0, fw)):
        frame = im.crop((x0, 0, x0 + fw, h))
        if fw > 32 or h > 32:
            scale = min(32.0 / fw, 32.0 / h)
            nw = max(1, min(32, round(fw * scale)))
            nh = max(1, min(32, round(h * scale)))
            if allow_smooth and (fw != nw * 2 or h != nh * 2):
                frame = _premultiplied_lanczos(frame, nw, nh)
            else:
                frame = frame.resize((nw, nh), Image.Resampling.NEAREST)
        else:
            nw, nh = fw, h
        dx = (32 - nw) // 2
        dy = (32 - nh) // 2
        out.paste(frame, (dx, frame_idx * 32 + dy), frame)
    return out


def _process_footprint_image(raw_bytes: bytes) -> list[int]:
    """Converte footprint do Essentials para 16x16 1bpp (0=preto/pegada, 1=branco/fundo)."""
    im = Image.open(io.BytesIO(raw_bytes)).convert("RGBA")
    if im.size != (16, 16):
        im = _fit_to_box(im, 16, 16, bottom_margin=None, allow_smooth=False)
    bits: list[int] = []
    for r, g, b, a in _rgba_pixels(im):
        is_foreground = a >= 128 and (r + g + b) < 384
        bits.append(0 if is_foreground else 1)
    return bits


def cmd_pokemon(args: argparse.Namespace) -> int:
    if args.target and len(args.names) != 1:
        raise SystemExit("--target só pode ser usado quando exatamente 1 nome é passado em --names.")

    out_root = Path(args.out_dir) if args.out_dir else DEFAULT_POKEMON_DIR
    allow_smooth = not args.no_smooth

    icon_palettes: list[list[tuple[int, int, int]]] = []
    if args.icons:
        pal_dir = Path(args.icon_palettes_dir) if args.icon_palettes_dir else DEFAULT_ICON_PALETTES_DIR
        for i in range(3):
            pfile = pal_dir / f"icon_palette_{i}.pal"
            if not pfile.exists():
                raise SystemExit(f"Paleta de ícone não encontrada: {pfile}")
            icon_palettes.append(read_jasc_pal(pfile))

    with EssentialsSource(Path(args.source)) as src:
        pokedex_map = _load_pbs_pokedex_map(src) if args.with_pokedex else {}

        for name in args.names:
            slug = args.target if args.target else name.strip().lower()
            front_entry = src.find_pokemon_asset("Front", name)
            back_entry = src.find_pokemon_asset("Back", name)
            if not front_entry or not back_entry:
                raise SystemExit(
                    f"Sprites obrigatórios não encontrados para '{name}' "
                    f"(Front={front_entry}, Back={back_entry})"
                )

            sf_entry = src.find_pokemon_asset("Front shiny", name)
            sb_entry = src.find_pokemon_asset("Back shiny", name)
            icon_entry = src.find_pokemon_asset("Icons", name) if args.icons else None
            fp_entry = src.find_pokemon_asset("Footprints", name) if args.footprints else None

            if args.dry_run:
                print(f"[dry-run] {name} -> {out_root / slug}")
                print(f"          Front={front_entry} | Back={back_entry}")
                print(f"          ShinyFront={sf_entry} | ShinyBack={sb_entry}")
                if args.icons:
                    print(f"          Icon={icon_entry}")
                if args.footprints:
                    print(f"          Footprint={fp_entry}")
                if args.with_pokedex:
                    dex = pokedex_map.get(name.upper())
                    print(f"          Pokedex={'encontrada' if dex else 'ausente no PBS'}")
                continue

            f_raw = Image.open(io.BytesIO(src.read_bytes(front_entry)))
            b_raw = Image.open(io.BytesIO(src.read_bytes(back_entry)))
            nf = _fit_to_box(f_raw, 64, 64, bottom_margin=2, allow_smooth=allow_smooth)
            nb = _fit_to_box(b_raw, 64, 64, bottom_margin=0, allow_smooth=allow_smooth)

            normal_pal = _build_ward_lab_palette([nf, nb], max_colors=15)
            nf_idx = _map_lab_indices(nf, normal_pal)
            nb_idx = _map_lab_indices(nb, normal_pal)

            if sf_entry and sb_entry:
                sf_raw = Image.open(io.BytesIO(src.read_bytes(sf_entry)))
                sb_raw = Image.open(io.BytesIO(src.read_bytes(sb_entry)))
                sf = _fit_to_box(sf_raw, 64, 64, bottom_margin=2, allow_smooth=allow_smooth)
                sb = _fit_to_box(sb_raw, 64, 64, bottom_margin=0, allow_smooth=allow_smooth)
                shiny_pal = _build_shiny_palette(nf, nb, nf_idx, nb_idx, normal_pal, sf, sb)
            else:
                print(f"[aviso] Shiny ausente para {name}; copiando normal.pal para shiny.pal")
                shiny_pal = list(normal_pal)

            dst_dir = out_root / slug
            dst_dir.mkdir(parents=True, exist_ok=True)
            write_indexed_png(dst_dir / "front.png", 64, 64, normal_pal, nf_idx)
            write_indexed_png(dst_dir / "back.png", 64, 64, normal_pal, nb_idx)
            write_jasc_pal(dst_dir / "normal.pal", normal_pal)
            write_jasc_pal(dst_dir / "shiny.pal", shiny_pal)

            extra_msgs: list[str] = []
            if args.icons:
                if icon_entry:
                    icon_im = _process_icon_image(src.read_bytes(icon_entry), allow_smooth=allow_smooth)
                    icon_pixels = _rgba_pixels(icon_im)
                    pal_idx = _choose_icon_palette_lab(icon_pixels, icon_palettes)
                    icon_indices = _map_lab_indices(icon_im, icon_palettes[pal_idx])
                    write_indexed_png(dst_dir / "icon.png", 32, 64, icon_palettes[pal_idx], icon_indices)
                    extra_msgs.append(f"icon.png (gMonIconPaletteIndices={pal_idx})")
                else:
                    extra_msgs.append("icon=AUSENTE")

            if args.footprints:
                if fp_entry:
                    bits = _process_footprint_image(src.read_bytes(fp_entry))
                    write_gray1_png(dst_dir / "footprint.png", 16, 16, bits)
                    extra_msgs.append("footprint.png")
                else:
                    extra_msgs.append("footprint=AUSENTE")

            if args.with_pokedex:
                dex = pokedex_map.get(name.upper())
                if dex:
                    dex_dir = Path(args.pokedex_dir) if args.pokedex_dir else DEFAULT_POKEDEX_DIR
                    hits = _update_pokedex_jsons(dex_dir, name, dex, dry_run=False)
                    extra_msgs.append(f"pokedex={','.join(hits) if hits else 'símbolo não encontrado'}")
                else:
                    extra_msgs.append("pokedex=AUSENTE_NO_PBS")

            suffix = f" | {', '.join(extra_msgs)}" if extra_msgs else ""
            print(f"[ok] {name} -> {dst_dir}{suffix}")

    return 0


def cmd_item(args: argparse.Namespace) -> int:
    if args.target and len(args.names) != 1:
        raise SystemExit("--target só pode ser usado quando exatamente 1 nome é passado em --names.")

    out_icons = Path(args.out_icons) if args.out_icons else DEFAULT_ITEM_ICONS_DIR
    out_pals = Path(args.out_pals) if args.out_pals else DEFAULT_ITEM_PALS_DIR
    allow_smooth = not args.no_smooth

    with EssentialsSource(Path(args.source)) as src:
        for name in args.names:
            slug = args.target if args.target else name.strip().lower()
            entry = src.find_item_asset(name)
            if not entry:
                raise SystemExit(f"Ícone de item não encontrado para '{name}' em {args.source}")

            if args.dry_run:
                print(f"[dry-run] {name} ({entry}) -> {out_icons / f'{slug}.png'} + {out_pals / f'{slug}.pal'}")
                continue

            raw = Image.open(io.BytesIO(src.read_bytes(entry)))
            fitted = _fit_to_box(raw, 24, 24, bottom_margin=None, allow_smooth=allow_smooth)
            pal = _build_ward_lab_palette([fitted], max_colors=15)
            idx = _map_lab_indices(fitted, pal)

            write_indexed_png(out_icons / f"{slug}.png", 24, 24, pal, idx)
            write_jasc_pal(out_pals / f"{slug}.pal", pal)
            print(f"[ok] {name} -> {out_icons / f'{slug}.png'} + {out_pals / f'{slug}.pal'}")

    return 0


def cmd_smooth(args: argparse.Namespace) -> int:
    if not (2 <= args.colors <= 16):
        raise SystemExit("--colors deve ficar entre 2 e 16.")

    in_path = Path(args.input)
    out_path = Path(args.output)
    if not in_path.exists():
        raise SystemExit(f"Arquivo de entrada não encontrado: {in_path}")

    raw = Image.open(in_path)
    fitted = _fit_to_box(
        raw,
        target_w=args.width,
        target_h=args.height,
        bottom_margin=args.bottom_margin,
        allow_smooth=not args.no_smooth,
    )
    pal = _build_ward_lab_palette([fitted], max_colors=args.colors - 1)
    idx = _map_lab_indices(fitted, pal)

    write_indexed_png(out_path, args.width, args.height, pal, idx)
    if args.pal:
        write_jasc_pal(Path(args.pal), pal)
    print(f"[ok] {in_path} -> {out_path} ({args.width}x{args.height}, {args.colors} cores 4bpp)")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Importa e suaviza assets do Pokémon Essentials (pasta ou .zip) para o padrão FireRed GBA."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_poke = sub.add_parser("pokemon", help="Importa sprites (front/back/normal.pal/shiny.pal) e extras de Pokémon.")
    p_poke.add_argument("--source", required=True, help="Caminho para pasta do Essentials ou arquivo .zip")
    p_poke.add_argument("--names", nargs="+", required=True, help="Nome(s) no Essentials (ex.: CHARIZARD LUCARIO)")
    p_poke.add_argument("--target", help="Pasta destino em pokemon/<target>/ (apenas quando 1 nome for passado)")
    p_poke.add_argument("--out-dir", help="Sobrescreve o diretório raiz de saída (padrão: abstracao/graphics/pokemon)")
    p_poke.add_argument("--icon-palettes-dir", help="Diretório com icon_palette_{0,1,2}.pal")
    p_poke.add_argument("--pokedex-dir", help="Diretório com pokedex_text_{fr,lg}.json")
    p_poke.add_argument("--icons", action="store_true", help="Importa também icon.png (32x64 2 frames)")
    p_poke.add_argument("--footprints", action="store_true", help="Importa também footprint.png (16x16 1bpp)")
    p_poke.add_argument("--with-pokedex", action="store_true", help="Atualiza descrição em pokedex_text_{fr,lg}.json")
    p_poke.add_argument("--no-smooth", action="store_true", help="Usa NEAREST em vez de Lanczos ao reduzir")
    p_poke.add_argument("--dry-run", action="store_true", help="Mostra o que seria processado sem gravar arquivos")
    p_poke.set_defaults(func=cmd_pokemon)

    p_item = sub.add_parser("item", help="Importa ícones de itens (24x24 4bpp + .pal).")
    p_item.add_argument("--source", required=True, help="Caminho para pasta do Essentials ou arquivo .zip")
    p_item.add_argument("--names", nargs="+", required=True, help="Nome(s) no Essentials (ex.: POTION MASTERBALL)")
    p_item.add_argument("--target", help="Nome do arquivo destino sem extensão (apenas quando 1 item for passado)")
    p_item.add_argument("--out-icons", help="Diretório de saída dos PNGs (padrão: abstracao/graphics/items/icons)")
    p_item.add_argument("--out-pals", help="Diretório de saída dos .pal (padrão: abstracao/graphics/items/icon_palettes)")
    p_item.add_argument("--no-smooth", action="store_true", help="Usa NEAREST em vez de Lanczos ao reduzir")
    p_item.add_argument("--dry-run", action="store_true", help="Mostra o que seria processado sem gravar arquivos")
    p_item.set_defaults(func=cmd_item)

    p_smooth = sub.add_parser("smooth", help="Suaviza e quantiza qualquer PNG avulso para 4bpp GBA.")
    p_smooth.add_argument("--input", required=True, help="PNG de entrada")
    p_smooth.add_argument("--output", required=True, help="PNG indexado 4bpp de saída")
    p_smooth.add_argument("--pal", help="Opcional: também salva arquivo .pal JASC-PAL")
    p_smooth.add_argument("--width", type=int, default=64, help="Largura final (padrão: 64)")
    p_smooth.add_argument("--height", type=int, default=64, help="Altura final (padrão: 64)")
    p_smooth.add_argument("--colors", type=int, default=16, help="Total de cores na paleta incluindo fundo (padrão: 16)")
    p_smooth.add_argument("--bottom-margin", type=int, default=None, help="Alinha pela base com margem inferior (padrão: centralizado)")
    p_smooth.add_argument("--no-smooth", action="store_true", help="Usa NEAREST em vez de Lanczos ao reduzir")
    p_smooth.set_defaults(func=cmd_smooth)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
