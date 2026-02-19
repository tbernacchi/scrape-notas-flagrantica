#!/usr/bin/env python3
"""
Plano B: como o CDN não tem as notas em resolução maior, este script
faz upscale das imagens que você já baixou (notas_imagens ou notas_imagens_hires)
usando redimensionamento de boa qualidade (LANCZOS). Assim, ao usar na
pirâmide olfativa, a nota que tiver mais presença pode ser exibida maior
sem ficar tão pixelada.

Uso:
  python upscale_notas.py
  python upscale_notas.py --input notas_imagens --output notas_imagens_upscaled --scale 3
"""

import argparse
from pathlib import Path

from PIL import Image


INPUT_DIR_DEFAULT = "notas_imagens"
OUTPUT_DIR_DEFAULT = "notas_imagens_upscaled"
SCALE_DEFAULT = 3  # 3x: se a original for 100x100, vira 300x300
SUPPORTED = {".jpg", ".jpeg", ".png", ".webp"}


def upscale_image(path_in: Path, path_out: Path, scale: int) -> bool:
    """Redimensiona a imagem por `scale` usando LANCZOS (boa qualidade)."""
    try:
        img = Image.open(path_in).convert("RGB")
    except Exception as e:
        print(f"  Erro ao abrir {path_in.name}: {e}")
        return False
    w, h = img.size
    new_size = (w * scale, h * scale)
    resized = img.resize(new_size, Image.Resampling.LANCZOS)
    path_out.parent.mkdir(parents=True, exist_ok=True)
    resized.save(path_out, "JPEG", quality=92)
    return True


def main():
    parser = argparse.ArgumentParser(
        description="Upscale das imagens das notas (Plano B para pirâmide olfativa)"
    )
    parser.add_argument(
        "--input", "-i",
        default=INPUT_DIR_DEFAULT,
        help=f"Pasta com as imagens originais (padrão: {INPUT_DIR_DEFAULT})",
    )
    parser.add_argument(
        "--output", "-o",
        default=OUTPUT_DIR_DEFAULT,
        help=f"Pasta de saída (padrão: {OUTPUT_DIR_DEFAULT})",
    )
    parser.add_argument(
        "--scale", "-s",
        type=int,
        default=SCALE_DEFAULT,
        help=f"Fator de ampliação, ex: 3 = 3x maior (padrão: {SCALE_DEFAULT})",
    )
    args = parser.parse_args()
    input_dir = Path(args.input)
    output_dir = Path(args.output)
    scale = max(1, min(args.scale, 6))

    if not input_dir.is_dir():
        print(f"Pasta de entrada não encontrada: {input_dir}")
        return

    files = [f for f in input_dir.iterdir() if f.suffix.lower() in SUPPORTED]
    if not files:
        print(f"Nenhuma imagem encontrada em {input_dir}")
        return

    print(f"Upscale {scale}x: {len(files)} imagens de '{input_dir}' -> '{output_dir}'")
    ok = 0
    for i, path_in in enumerate(sorted(files)):
        path_out = output_dir / f"{path_in.stem}.jpg"
        if upscale_image(path_in, path_out, scale):
            ok += 1
        if (i + 1) % 200 == 0:
            print(f"  {i + 1}/{len(files)}...")
    print(f"Concluído: {ok}/{len(files)} imagens salvas em '{output_dir}'.")


if __name__ == "__main__":
    main()
