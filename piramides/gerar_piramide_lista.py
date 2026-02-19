#!/usr/bin/env python3
"""
Gera a pirâmide olfativa conforme a lista e layout da imagem de referência:
- Topo: 5 notas na primeira linha, 2 na segunda (centralizadas).
- Coração: 4 notas em uma linha.
- Base: 7 notas em uma linha.
- Todas as células do mesmo tamanho (sem pesos).

Gera PNG e HTML. No HTML a pirâmide é montada com as imagens locais (resize no front,
como no Fragrantica). Ajuste --note-size no CSS do HTML para igualar ao site.

Uso:
  python piramides/gerar_piramide_lista.py
  python piramides/gerar_piramide_lista.py -o saida.png
  python piramides/gerar_piramide_lista.py --html-only   # só gera o HTML
"""

import argparse
import html
import os
import sys
from pathlib import Path

_raiz = Path(__file__).resolve().parent.parent
if str(_raiz) not in sys.path:
    sys.path.insert(0, str(_raiz))

from gerar_piramide import build_pyramid_image
from notas_base import resolve_notes_to_images, note_name_to_display_pt

# Lista exata na ordem da imagem (podem ser com ou sem acento: Limao, Hortela, etc.)
TOPO = [
    "Toranja",
    "Limao",
    "Hortela",
    "Bergamota",
    "Pimenta Rosa",
    "Aldeidos",
    "Coentro",
]
CORACAO = [
    "Gengibre",
    "Noz-moscada",
    "Jasmin",
    "Melao",
]
BASE = [
    "Incenso",
    "Ambar",
    "Cedro",
    "Sandalo",
    "Madeira de Ambar",
    "Patchouli",
    "Ládano",
]

# Layout da imagem: topo 5+2, coração 4, base 7
MAX_PER_ROW = (5, 4, 7)

# Tamanho padrão das notas no HTML (px). No Fragrantica o resize é no front; ajuste aqui ou no CSS.
NOTE_SIZE_PX = 56


def _rel_path(from_dir: Path, to_path: Path) -> str:
    """Caminho relativo de from_dir até to_path (para usar em src do HTML)."""
    try:
        return os.path.relpath(to_path, from_dir)
    except ValueError:
        return str(to_path)


def _build_pyramid_html(
    top_names: list[str],
    mid_names: list[str],
    base_names: list[str],
    top_paths: list[Path | None],
    mid_paths: list[Path | None],
    base_paths: list[Path | None],
    notas_dir: Path,
    out_dir: Path,
    note_size_px: int,
) -> str:
    """Monta o HTML da pirâmide com imagens locais (layout 5+2, 4, 7)."""
    rel_notas = _rel_path(out_dir, notas_dir)

    def img_src(path: Path | None) -> str:
        if path and path.exists():
            return _rel_path(out_dir, path)
        return ""

    def cell(name: str, path: Path | None) -> str:
        label = note_name_to_display_pt(name)
        esc = html.escape(label)
        src = img_src(path)
        if src:
            return f'<figure class="note-cell"><img src="{src}" alt="{esc}" /><figcaption>{esc}</figcaption></figure>'
        return f'<figure class="note-cell note-cell--placeholder"><span>?</span><figcaption>{esc}</figcaption></figure>'

    def row(cells_html: list[str], class_extra: str = "") -> str:
        return f'<div class="pyramid-row {class_extra}">' + "".join(cells_html) + "</div>"

    # Topo: 5 + 2
    top_row1 = [cell(n, p) for n, p in zip(top_names[:5], top_paths[:5])]
    top_row2 = [cell(n, p) for n, p in zip(top_names[5:7], top_paths[5:7])]
    # Coração: 4
    mid_cells = [cell(n, p) for n, p in zip(mid_names, mid_paths)]
    # Base: 7
    base_cells = [cell(n, p) for n, p in zip(base_names, base_paths)]

    top_block = '<div class="pyramid-block">' + row(top_row1) + row(top_row2, "pyramid-row--center") + "</div>"
    mid_block = '<div class="pyramid-block">' + row(mid_cells) + "</div>"
    base_block = '<div class="pyramid-block">' + row(base_cells) + "</div>"
    html_blocks = [
        '<section class="pyramid-section">',
        "  <h3>NOTAS DE TOPO</h3>",
        "  " + top_block,
        "</section>",
        '<section class="pyramid-section">',
        "  <h3>NOTAS DE CORAÇÃO</h3>",
        "  " + mid_block,
        "</section>",
        '<section class="pyramid-section">',
        "  <h3>NOTAS DE BASE</h3>",
        "  " + base_block,
        "</section>",
    ]

    css_note_size = f"""
  /* Tamanho de cada nota (igual ao Fragrantica: resize no front). Ajuste para bater com o site. */
  --note-size: {note_size_px}px;
"""

    html_output = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Pirâmide Olfativa – Bleu de Chanel (simulação)</title>
  <style>
    :root {{
{css_note_size}
    }}
    * {{ box-sizing: border-box; }}
    body {{ font-family: system-ui, -apple-system, sans-serif; margin: 0; padding: 24px; background: #fff; color: #333; }}
    .pyramid {{ max-width: 640px; margin: 0 auto; }}
    .pyramid-section {{ margin-bottom: 28px; }}
    .pyramid-section h3 {{
      font-size: 13px; font-weight: 600; letter-spacing: 0.02em;
      color: #444; margin: 0 0 12px 0; text-align: center;
    }}
    .pyramid-block {{ border-top: 1px solid #e0e0e0; padding-top: 12px; }}
    .pyramid-row {{
      display: flex; flex-wrap: wrap; justify-content: center; gap: 10px;
      margin-bottom: 10px;
    }}
    .pyramid-row--center {{ justify-content: center; }}
    .note-cell {{
      display: inline-flex; flex-direction: column; align-items: center;
      width: var(--note-size); margin: 0; flex-shrink: 0;
    }}
    .note-cell img {{
      width: var(--note-size); height: var(--note-size);
      object-fit: cover; border-radius: 8px; display: block;
    }}
    .note-cell figcaption {{
      font-size: 11px; text-align: center; margin-top: 6px;
      color: #555; line-height: 1.2;
    }}
    .note-cell--placeholder {{
      background: #f0f0f0; border-radius: 8px;
      width: var(--note-size); height: var(--note-size);
      justify-content: center; color: #999;
    }}
    .note-cell--placeholder span {{ font-size: 18px; }}
    .note-cell--placeholder figcaption {{ margin-top: 6px; }}
  </style>
</head>
<body>
  <div class="pyramid">
    <h1 style="font-size:1.25rem;text-align:center;margin-bottom:20px;">Pirâmide Olfativa</h1>
""" + "\n".join(html_blocks) + """
  </div>
  <p style="font-size:11px;color:#888;text-align:center;margin-top:24px;">
    Imagens locais (notas_imagens). Resize no front — altere <code>--note-size</code> no CSS para igualar ao Fragrantica.
  </p>
</body>
</html>"""
    return html_output


def main():
    parser = argparse.ArgumentParser(description="Gera pirâmide com a lista fixa (layout 5+2, 4, 7). Gera PNG e HTML.")
    parser.add_argument("-o", "--output", default=None, help="Arquivo PNG de saída (padrão: piramide_imagens/piramide_lista.png)")
    parser.add_argument("--notas-dir", default=None, help="Pasta das imagens das notas (padrão: projeto/notas_imagens)")
    parser.add_argument("--html-only", action="store_true", help="Gerar só o HTML (pirâmide com imagens locais)")
    parser.add_argument("--note-size", type=int, default=NOTE_SIZE_PX, help=f"Tamanho da nota no HTML em px (padrão: {NOTE_SIZE_PX})")
    args = parser.parse_args()

    notas_dir = Path(args.notas_dir) if args.notas_dir else _raiz / "notas_imagens"
    notas_dir = notas_dir.resolve()
    if not notas_dir.is_dir():
        print(f"Erro: pasta não encontrada: {notas_dir}", file=sys.stderr)
        sys.exit(1)

    if args.output:
        out_path = Path(args.output)
    else:
        out_dir = Path(__file__).resolve().parent / "piramide_imagens"
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / "piramide_lista.png"

    out_dir = out_path.parent.resolve()
    top_paths = resolve_notes_to_images(TOPO, notas_dir)
    mid_paths = resolve_notes_to_images(CORACAO, notas_dir)
    base_paths = resolve_notes_to_images(BASE, notas_dir)

    if not args.html_only:
        img = build_pyramid_image(
            top_paths, mid_paths, base_paths,
            TOPO, CORACAO, BASE,
            size_weights_top=None,
            size_weights_mid=None,
            size_weights_base=None,
            max_notes_per_row=MAX_PER_ROW,
        )
        out_dir.mkdir(parents=True, exist_ok=True)
        img.save(out_path, "PNG")
        print("PNG:", out_path.resolve())

    # HTML com pirâmide montada por células (imagens locais; resize no front como no Fragrantica)
    html_content = _build_pyramid_html(
        TOPO, CORACAO, BASE,
        top_paths, mid_paths, base_paths,
        notas_dir, out_dir,
        note_size_px=args.note_size,
    )
    path_html = out_dir / "piramide_lista.html"
    path_html.write_text(html_content, encoding="utf-8")
    print("HTML:", path_html.resolve())


if __name__ == "__main__":
    main()
