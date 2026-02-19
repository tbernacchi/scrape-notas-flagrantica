#!/usr/bin/env python3
"""
Gera a imagem da pirâmide olfativa a partir das notas (topo, coração, base).
Usa as imagens em notas_imagens/ e monta um PNG com as três camadas.

Entrada: JSON com listas "top", "middle", "base" de nomes de notas (ex.: da Fragella).
Uso:
  echo '{"top":["Bergamot","Lemon"],"middle":["Jasmine","Iris"],"base":["Musk","Vanilla"]}' | python gerar_piramide.py -o piramide.png
  python gerar_piramide.py -i dados.json -o piramide.png
"""

import argparse
import json
import sys
from pathlib import Path

from notas_base import resolve_notes_to_images, note_name_to_display_pt

try:
    from PIL import Image, ImageOps
except ImportError:
    print("Instale Pillow: pip install Pillow", file=sys.stderr)
    sys.exit(1)


NOTAS_IMAGENS_DEFAULT = Path(__file__).resolve().parent / "notas_imagens"
CELL_SIZE = 58
PADDING = 16
BG_COLOR = (255, 255, 255)
BORDER_COLOR = (225, 225, 225)
CELL_RADIUS = 10
# Títulos das seções e nome da nota em PT abaixo de cada imagem (como no Fragrantica)
SECTION_TITLES = ("NOTAS DE TOPO", "NOTAS DE CORAÇÃO", "NOTAS DE BASE")
TITLE_FONT_SIZE = 13
LABEL_FONT_SIZE = 11
LABEL_HEIGHT = 18
CELL_TO_LABEL_GAP = 6
MAX_NOTES_PER_ROW = 6
SECTION_GAP = 20  # espaço entre seções (após linha separadora)


def load_and_resize(img_path: Path, size: int) -> Image.Image:
    """Carrega imagem e redimensiona para size x size (quadrado, crop central).
    Aplica exif_transpose para evitar distorção em fotos com orientação EXIF."""
    with Image.open(img_path) as im:
        im = ImageOps.exif_transpose(im)
        im = im.convert("RGB")
        w, h = im.size
        if w == h:
            return im.resize((int(size), int(size)), Image.Resampling.LANCZOS)
        s = min(w, h)
        left = (w - s) // 2
        top = (h - s) // 2
        crop = im.crop((left, top, left + s, top + s))
        out = crop.resize((int(size), int(size)), Image.Resampling.LANCZOS)
        return out


def _get_font(size: int):
    """Fonte para título ou label (suporta acentos)."""
    from PIL import ImageFont
    for path in (
        "/System/Library/Fonts/Helvetica.ttc",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ):
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            continue
    return ImageFont.load_default()


def draw_placeholder(size: int, label: str) -> Image.Image:
    """Placeholder discreto quando a imagem da nota não existe (cinza claro, ícone ?)."""
    from PIL import ImageDraw
    img = Image.new("RGB", (size, size), color=(248, 248, 248))
    draw = ImageDraw.Draw(img)
    font = _get_font(min(14, max(10, size // 4)))
    text = "?"
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    draw.text(((size - tw) // 2, (size - th) // 2), text, fill=(180, 180, 180), font=font)
    return img


def round_corners(im: Image.Image, radius: int) -> Image.Image:
    """Retorna cópia da imagem com cantos arredondados (máscara)."""
    from PIL import ImageDraw
    w, h = im.size
    mask = Image.new("L", (w, h), 0)
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle([0, 0, w - 1, h - 1], radius=radius, fill=255)
    out = Image.new("RGBA", (w, h), (255, 255, 255, 0))
    out.paste(im.convert("RGB"), (0, 0), mask)
    return out


def _row_sizes(n: int, weights: list[float] | None, base_size: int) -> list[int]:
    """Converte pesos em tamanhos (pirâmide dinâmica: nota mais votada = maior).
    Faixa 0.6–1.5 para diferença visível. Se weights for None, todos base_size."""
    if not weights or len(weights) != n:
        return [base_size] * max(n, 1)
    out = []
    for w in (weights + [1.0] * n)[:n]:
        w = max(0.55, min(1.55, float(w)))
        # Amplifica: tamanho mínimo ~38px, máximo ~84px (base 54)
        sz = int(38 + (84 - 38) * (w - 0.55) / 1.0)
        out.append(max(32, min(90, sz)))
    return out


def build_pyramid_image(
    top_paths: list[Path | None],
    middle_paths: list[Path | None],
    base_paths: list[Path | None],
    top_names: list[str],
    middle_names: list[str],
    base_names: list[str],
    cell_size: int = CELL_SIZE,
    padding: int = PADDING,
    size_weights_top: list[float] | None = None,
    size_weights_mid: list[float] | None = None,
    size_weights_base: list[float] | None = None,
    max_notes_per_row: tuple[int, int, int] | None = None,
) -> Image.Image:
    """Monta imagem no estilo Fragrantica: título da seção, imagens com nome em PT abaixo.
    Se size_weights_* forem passados, cada nota usa tamanho proporcional ao peso.
    max_notes_per_row: (topo, coração, base) — ex.: (5, 4, 7) para topo 5+2, coração 4, base 7. Se None, usa MAX_NOTES_PER_ROW."""
    from PIL import ImageDraw

    max_top, max_mid, max_base = max_notes_per_row or (MAX_NOTES_PER_ROW,) * 3

    font_title = _get_font(TITLE_FONT_SIZE)
    font_label = _get_font(LABEL_FONT_SIZE)
    text_color = (60, 60, 60)
    title_color = (40, 40, 40)

    def _chunk_list(lst: list, size: int) -> list[list]:
        return [lst[i : i + size] for i in range(0, len(lst), size)]

    def section_layout(
        paths: list[Path | None],
        names: list[str],
        weights: list[float] | None,
        max_per_row: int,
    ) -> tuple[list[list[int]], int, int]:
        n = max(len(paths), len(names), 1)
        paths_pad = (paths + [None] * n)[:n]
        names_pad = (names + [""] * n)[:n]
        sizes = _row_sizes(n, weights, cell_size)
        rows_sizes = _chunk_list(sizes, max_per_row)
        total_w = 0
        total_h = TITLE_FONT_SIZE + 8
        for row_sz in rows_sizes:
            row_w = sum(row_sz) + (len(row_sz) - 1) * padding
            row_h = max(row_sz) + CELL_TO_LABEL_GAP + LABEL_HEIGHT
            total_w = max(total_w, row_w)
            total_h += row_h + 8
        return rows_sizes, total_w, total_h

    def draw_section(
        y_start: int,
        section_title: str,
        paths: list[Path | None],
        names: list[str],
        weights: list[float] | None,
        max_per_row: int,
    ) -> int:
        n = max(len(paths), len(names), 1)
        paths_pad = (paths + [None] * n)[:n]
        names_pad = (names + [""] * n)[:n]
        sizes = _row_sizes(n, weights, cell_size)
        rows_data = _chunk_list(list(zip(paths_pad, names_pad, sizes)), max_per_row)
        y = y_start
        bbox = draw.textbbox((0, 0), section_title, font=font_title)
        tw = bbox[2] - bbox[0]
        draw.text(((total_width - tw) // 2, y), section_title, fill=title_color, font=font_title)
        y += TITLE_FONT_SIZE + 10
        for row in rows_data:
            row_sizes = [r[2] for r in row]
            max_sz = max(row_sizes)
            row_width = sum(row_sizes) + (len(row) - 1) * padding
            start_x = (total_width - row_width) // 2
            x = start_x
            for (p, name, sz) in row:
                # Alinhar pela base: imagens com tamanhos diferentes ficam com a base na mesma linha
                y_img = y + (max_sz - sz)
                radius = min(CELL_RADIUS, sz // 2 - 1)
                if p and p.exists():
                    cell = load_and_resize(p, sz)
                else:
                    cell = draw_placeholder(sz, (name or "?").strip())
                cell_rounded = round_corners(cell, radius)
                mask = cell_rounded.split()[3]
                img.paste(cell_rounded.convert("RGB"), (x, y_img), mask)
                label = note_name_to_display_pt(name) if name else "?"
                if len(label) > 14:
                    label = label[:12] + "…"
                lb_bbox = draw.textbbox((0, 0), label, font=font_label)
                lw = lb_bbox[2] - lb_bbox[0]
                draw.text((x + (sz - lw) // 2, y_img + sz + CELL_TO_LABEL_GAP), label, fill=text_color, font=font_label)
                x += sz + padding
            y += max_sz + CELL_TO_LABEL_GAP + LABEL_HEIGHT + 8
        return y - y_start

    # Calcular dimensões totais
    (_, _, h_top) = section_layout(top_paths, top_names, size_weights_top, max_top)
    (_, _, h_mid) = section_layout(middle_paths, middle_names, size_weights_mid, max_mid)
    (_, _, h_base) = section_layout(base_paths, base_names, size_weights_base, max_base)
    total_width = padding * 2
    for (paths, names, weights, max_pr) in (
        (top_paths, top_names, size_weights_top, max_top),
        (middle_paths, middle_names, size_weights_mid, max_mid),
        (base_paths, base_names, size_weights_base, max_base),
    ):
        n = max(len(paths), len(names), 1)
        sizes = _row_sizes(n, weights, cell_size)
        for chunk in _chunk_list(sizes, max_pr):
            w = sum(chunk) + (len(chunk) - 1) * padding
            total_width = max(total_width, w + padding * 2)
    separator_height = 1
    total_height = (
        padding * 2
        + h_top
        + separator_height
        + SECTION_GAP
        + h_mid
        + separator_height
        + SECTION_GAP
        + h_base
    )

    img = Image.new("RGB", (total_width, total_height), color=BG_COLOR)
    draw = ImageDraw.Draw(img)

    y = padding
    y += draw_section(y, SECTION_TITLES[0], top_paths, top_names, size_weights_top, max_top)
    draw.line([(0, y), (total_width, y)], fill=BORDER_COLOR, width=1)
    y += separator_height + SECTION_GAP
    y += draw_section(y, SECTION_TITLES[1], middle_paths, middle_names, size_weights_mid, max_mid)
    draw.line([(0, y), (total_width, y)], fill=BORDER_COLOR, width=1)
    y += separator_height + SECTION_GAP
    draw_section(y, SECTION_TITLES[2], base_paths, base_names, size_weights_base, max_base)

    return img


def main():
    parser = argparse.ArgumentParser(description="Gera imagem da pirâmide olfativa a partir de notas (JSON).")
    parser.add_argument("-i", "--input", help="Arquivo JSON com top, middle, base. Se omitido, lê de stdin.")
    parser.add_argument("-o", "--output", required=True, help="Arquivo PNG de saída.")
    parser.add_argument(
        "--notas-dir",
        default=str(NOTAS_IMAGENS_DEFAULT),
        help=f"Pasta com imagens das notas (padrão: {NOTAS_IMAGENS_DEFAULT})",
    )
    args = parser.parse_args()

    if args.input:
        with open(args.input, "r", encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = json.load(sys.stdin)

    top = data.get("top") or data.get("topo") or []
    middle = data.get("middle") or data.get("middle") or data.get("coracao") or []
    base = data.get("base") or data.get("base") or data.get("fundo") or []

    if not top and not middle and not base:
        print("Nenhuma nota fornecida (top, middle, base).", file=sys.stderr)
        sys.exit(1)

    notas_dir = Path(args.notas_dir)
    if not notas_dir.is_dir():
        print(f"Pasta de imagens não encontrada: {notas_dir}", file=sys.stderr)
        sys.exit(1)

    top_paths = resolve_notes_to_images(top, notas_dir)
    middle_paths = resolve_notes_to_images(middle, notas_dir)
    base_paths = resolve_notes_to_images(base, notas_dir)

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    im = build_pyramid_image(
        top_paths, middle_paths, base_paths,
        top, middle, base,
    )
    im.save(out_path, "PNG")
    print(str(out_path.resolve()))


if __name__ == "__main__":
    main()
