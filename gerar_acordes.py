#!/usr/bin/env python3
"""
Gera a imagem "Principais Acordes": barras horizontais com largura pelo nivel/percentual
(Main Accords Percentage). Estilo do anexo: título + barras pill, texto branco.

PALETA BASE (vale para qualquer perfume):
  A cor é definida pelo NOME DO ACORDE (cítrico, âmbar, amadeirado...), não pelo perfume.
  Assim "cítrico" é sempre amarelo, "âmbar" sempre laranja, em qualquer fragrância.
  A base está em ACCORD_NAME_TO_RGB; pode ser exportada com --export-paleta.

Entrada: JSON com array "accords" de { "nome": "...", "nivel": "Dominant" | "Prominent" | "Moderate" | "45" }.
Uso:
  echo '[{"nome":"fresco especiado","nivel":"Dominant"},{"nome":"âmbar","nivel":"Prominent"}]' | python gerar_acordes.py -o acordes.png
  python gerar_acordes.py -i acordes.json -o acordes.png
  python gerar_acordes.py --export-paleta   # gera paleta_acordes.json (base para outros sistemas)
"""

import argparse
import json
import sys
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    print("Instale Pillow: pip install Pillow", file=sys.stderr)
    sys.exit(1)

BG_COLOR = (255, 255, 255)
BAR_HEIGHT = 32
BAR_GAP = 8
PADDING = 24
TITLE_HEIGHT = 28
TEXT_WHITE = (255, 255, 255)
TEXT_DARK = (60, 60, 60)
BAR_RADIUS = 16  # metade da altura = pill

# Paleta base: UM acorde = UMA cor fixa. Vale para QUALQUER perfume (cítrico sempre amarelo, âmbar sempre laranja, etc.).
# Chave = nome normalizado (lowercase, sem acento). Use --export-paleta para gerar paleta_acordes.json.
ACCORD_NAME_TO_RGB: dict[str, tuple[int, int, int]] = {
    "cítrico": (255, 243, 91),            # #FFF35B
    "citrus": (255, 243, 91),
    "citrico": (255, 243, 91),
    "âmbar": (200, 105, 56),              # #C86938
    "amber": (200, 105, 56),
    "ambar": (200, 105, 56),
    "amadeirado": (154, 124, 104),        # #9A7C68
    "woody": (154, 124, 104),
    "fresco especiado": (152, 210, 114),  # #98D272
    "fresh spicy": (152, 210, 114),
    "aromático": (129, 199, 190),         # #81C7BE
    "aromatic": (129, 199, 190),
    "aromatico": (129, 199, 190),
    "especiado quente": (229, 141, 118),  # #E58D76
    "warm spicy": (229, 141, 118),
    "defumado": (199, 193, 209),          # #C7C1D1
    "smoky": (199, 193, 209),
    "fresco": (194, 231, 237),            # #C2E7ED
    "fresh": (194, 231, 237),
    "balsâmico": (219, 200, 181),         # #DBC8B5
    "balsamic": (219, 200, 181),
    "balsamico": (219, 200, 181),
    "talcado": (242, 233, 225),           # #F2E9E1
    "powdery": (242, 233, 225),
    "atalcado": (242, 233, 225),
    "almíscarado": (235, 227, 240),
    "musky": (235, 227, 240),
    "almiscarado": (235, 227, 240),
    "lavanda": (235, 227, 240),
    "lavender": (235, 227, 240),
    "herbal": (170, 203, 178),
    "floral": (232, 180, 210),
    "oriental": (205, 160, 120),
    "doce": (255, 218, 185),
    "sweet": (255, 218, 185),
    "verde": (160, 200, 160),
    "green": (160, 200, 160),
    "aquático": (160, 210, 220),
    "aquatic": (160, 210, 220),
    "aquatico": (160, 210, 220),
    "couro": (180, 150, 130),
    "leather": (180, 150, 130),
    "baunilha": (245, 222, 179),
    "vanilla": (245, 222, 179),
    "tabaco": (160, 130, 100),
    "tobacco": (160, 130, 100),
    "chipre": (140, 160, 140),
    "chypre": (140, 160, 140),
    "frutado": (255, 200, 160),
    "fruity": (255, 200, 160),
    "especiado": (210, 150, 120),
    "spicy": (210, 150, 120),
    "musgo": (130, 160, 130),
    "mossy": (130, 160, 130),
    "floral branco": (248, 240, 248),
    "white floral": (248, 240, 248),
    "amadeirado aromático": (122, 170, 150),
}
FALLBACK_PALETTE = [
    (255, 243, 91), (200, 105, 56), (154, 124, 104), (152, 210, 114), (129, 199, 190),
    (229, 141, 118), (199, 193, 209), (194, 231, 237), (219, 200, 181), (242, 233, 225),
    (235, 227, 240), (232, 180, 210), (205, 160, 120), (255, 218, 185), (160, 200, 160),
]


def _normalize_accord_name(name: str) -> str:
    """Lowercase, strip, remove acentos para lookup."""
    if not name:
        return ""
    s = name.strip().lower()
    for a, b in [("á", "a"), ("â", "a"), ("ã", "a"), ("é", "e"), ("ê", "e"), ("í", "i"), ("ó", "o"), ("ô", "o"), ("õ", "o"), ("ú", "u"), ("ç", "c")]:
        s = s.replace(a, b)
    return s


def color_for_accord(nome: str, index: int) -> tuple[int, int, int]:
    """Cor para o acorde: por nome (padrão anexo) ou fallback por índice."""
    key = _normalize_accord_name(nome)
    if key and key in ACCORD_NAME_TO_RGB:
        return ACCORD_NAME_TO_RGB[key]
    return FALLBACK_PALETTE[index % len(FALLBACK_PALETTE)]


def text_color_for_bg(rgb: tuple[int, int, int]) -> tuple[int, int, int]:
    """Retorna branco ou escuro para contraste legível sobre a cor de fundo."""
    r, g, b = rgb
    luminance = 0.299 * r + 0.587 * g + 0.114 * b
    return TEXT_WHITE if luminance < 200 else TEXT_DARK


def nivel_to_pct(nivel: str) -> int:
    """Converte nivel (Dominant, Prominent, número) para 0-100."""
    if not nivel:
        return 50
    s = str(nivel).strip()
    try:
        n = int(s)
        if 0 <= n <= 100:
            return n
    except ValueError:
        pass
    lower = s.lower()
    if lower == "dominant":
        return 100
    if lower == "prominent":
        return 75
    if lower == "moderate":
        return 50
    if lower == "subtle":
        return 30
    return 50


def build_acordes_image(accords: list[dict]) -> Image.Image:
    """Desenha título 'Principais Acordes' e barras horizontais (pill, texto branco)."""
    if not accords:
        return Image.new("RGB", (400, 80), color=BG_COLOR)

    pcts = [nivel_to_pct(a.get("nivel")) for a in accords]
    max_pct = max(pcts, default=1)
    # Largura da barra em % do conteúdo (a maior = 85% da largura útil)
    content_width = 500
    bar_widths = [max(80, int((p / max_pct) * content_width)) for p in pcts]

    try:
        font_title = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 14)
        font_bar = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 12)
    except Exception:
        font_title = font_bar = ImageFont.load_default()

    total_height = PADDING * 2 + TITLE_HEIGHT + len(accords) * (BAR_HEIGHT + BAR_GAP) - BAR_GAP
    img_width = PADDING * 2 + content_width
    img = Image.new("RGB", (img_width, total_height), color=BG_COLOR)
    draw = ImageDraw.Draw(img)

    # Título
    draw.text((PADDING, PADDING), "Principais Acordes", fill=(40, 40, 40), font=font_title)
    y = PADDING + TITLE_HEIGHT + BAR_GAP

    for i, (item, w) in enumerate(zip(accords, bar_widths)):
        nome = (item.get("nome") or "").strip() or "?"
        color = color_for_accord(nome, i)
        text_color = text_color_for_bg(color)
        # Barra pill: retângulo com cantos direitos arredondados
        x1, y1 = PADDING, y
        x2, y2 = PADDING + w, y + BAR_HEIGHT
        draw.rounded_rectangle([x1, y1, x2, y2], radius=BAR_RADIUS, fill=color)
        # Texto com contraste (branco em barras escuras, escuro em claras)
        try:
            bbox = font_bar.getbbox(nome or "Ay")
            th = bbox[3] - bbox[1]
        except Exception:
            th = 14
        text_y = y + (BAR_HEIGHT - th) // 2
        draw.text((x1 + 12, text_y), nome, fill=text_color, font=font_bar)
        y += BAR_HEIGHT + BAR_GAP

    return img


def _rgb_to_hex(rgb: tuple[int, int, int]) -> str:
    return "#{:02X}{:02X}{:02X}".format(rgb[0], rgb[1], rgb[2])


def export_paleta_json(path: str | Path = "paleta_acordes.json") -> None:
    """Exporta a paleta base (acorde → hex) para JSON. Uma cor por acorde; nome em PT quando houver."""
    # Agrupar por RGB e escolher um nome canônico por cor (preferir PT: com acento)
    rgb_to_names: dict[tuple[int, int, int], list[str]] = {}
    for name, rgb in ACCORD_NAME_TO_RGB.items():
        rgb_to_names.setdefault(rgb, []).append(name)
    # Ordenar por primeiro nome para saída estável; preferir chave com acento como "display"
    items: list[dict[str, str]] = []
    seen_hex: set[str] = set()
    for rgb, names in sorted(rgb_to_names.items(), key=lambda x: x[0]):
        hex_val = _rgb_to_hex(rgb)
        if hex_val in seen_hex:
            continue
        seen_hex.add(hex_val)
        # Preferir nome em português (tem acento ou ç)
        pt = [n for n in names if any(c in n for c in "áâãéêíóôõúç")]
        display = (pt[0] if pt else names[0]).strip()
        items.append({"nome": display, "hex": hex_val})
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)
    print(f"Paleta exportada: {out} ({len(items)} acordes)", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description="Gera imagem Principais Acordes (barras por nivel).")
    parser.add_argument("-i", "--input", help="Arquivo JSON com array de {nome, nivel}. Se omitido, lê de stdin.")
    parser.add_argument("-o", "--output", help="Arquivo PNG de saída (obrigatório sem --export-paleta).")
    parser.add_argument("--export-paleta", action="store_true", help="Exporta paleta base para paleta_acordes.json e sai.")
    args = parser.parse_args()

    if getattr(args, "export_paleta", False):
        export_paleta_json()
        return

    if not args.output:
        parser.error("--output é obrigatório quando não usa --export-paleta.")

    if args.input:
        with open(args.input, "r", encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = json.load(sys.stdin)

    if isinstance(data, list):
        accords = data
    else:
        accords = data.get("accords") or data.get("acordes") or []

    if not accords:
        print("Nenhum acorde fornecido.", file=sys.stderr)
        sys.exit(1)

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    im = build_acordes_image(accords)
    im.save(out_path, "PNG")
    print(str(out_path.resolve()))


if __name__ == "__main__":
    main()
