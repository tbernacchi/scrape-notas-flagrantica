#!/usr/bin/env python3
"""
Compara nomes de notas (EN, como vêm da API Fragella) com as imagens em notas_imagens.
Mostra o De/Para atual e avisa quando não acha imagem ou quando o stem pode ser ambíguo.

Uso (na raiz do projeto):
  python piramides/verificar_de_para_fragella.py
  python piramides/verificar_de_para_fragella.py --notas-dir /caminho/notas_imagens
"""

import argparse
import sys
from pathlib import Path

# raiz do projeto
_raiz = Path(__file__).resolve().parent.parent
if str(_raiz) not in sys.path:
    sys.path.insert(0, str(_raiz))

from notas_base import NOTA_EN_TO_SLUG, find_image_for_note, note_name_to_display_pt


# Nomes em EN que a Fragella costuma retornar (ex.: Bleu de Chanel e outros)
NOTAS_FRAGELLA_EN = [
    "Grapefruit", "Lemon", "Lime", "Mint", "Bergamot", "Pink Pepper", "Aldehydes", "Coriander",
    "Ginger", "Nutmeg", "Jasmine", "Melon",
    "Incense", "Amber", "Cedar", "Sandalwood", "Patchouli", "Amberwood", "Labdanum",
    "Vanilla", "Musk", "Rose", "Iris", "Vetiver", "Oakmoss", "Tonka", "Benzoin",
    "Orange", "Neroli", "Lavender", "Basil", "Black Pepper", "Leather", "Tobacco",
]


def main():
    p = argparse.ArgumentParser(description="Verifica De/Para Fragella (EN) -> imagens locais.")
    p.add_argument("--notas-dir", default=str(_raiz / "notas_imagens"), help="Pasta notas_imagens")
    args = p.parse_args()
    notas_dir = Path(args.notas_dir)
    if not notas_dir.is_dir():
        print(f"Pasta não encontrada: {notas_dir}")
        return 1

    print("De/Para: nome (EN) -> stem do arquivo -> exibição PT")
    print("-" * 60)
    ok = 0
    fail = 0
    for en_name in NOTAS_FRAGELLA_EN:
        path = find_image_for_note(en_name, notas_dir)
        display = note_name_to_display_pt(en_name)
        if path:
            stem = path.stem
            print(f"  {en_name:20} -> {stem:25} -> {display}")
            ok += 1
        else:
            print(f"  {en_name:20} -> (NENHUM ARQUIVO)         -> {display}")
            fail += 1
    print("-" * 60)
    print(f"OK: {ok}  |  Sem imagem: {fail}")
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
