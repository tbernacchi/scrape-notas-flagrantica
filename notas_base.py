#!/usr/bin/env python3
"""
Base de notas: associa nome da nota (EN ou PT) ao arquivo de imagem em notas_imagens.
Usado pela geração da pirâmide olfativa.
"""

import re
from pathlib import Path

# Mapeamento EN (Fragella) -> nome em PT/slug para buscar arquivo (igual ao usado no download)
NOTA_EN_TO_SLUG = {
    "white floral": "floral_branco",
    "soft spicy": "especiado_suave",
    "fresh spicy": "fresco_especiado",
    "warm spicy": "especiado_quente",
    "pink pepper": "pimenta_rosa",
    "black pepper": "pimenta_preta",
    "sichuan pepper": "pimenta_de_szechuan",
    "szechuan pepper": "pimenta_de_szechuan",
    "orris root": "raiz_de_iris",
    "dry wood": "madeira_seca",
    "aromatic": "aromatico",
    "citrus": "citrico",
    "woody": "amadeirado",
    "earthy": "terroso",
    "mossy": "musgo",
    "green": "verde",
    "floral": "floral",
    "amber": "âmbar",
    "vanilla": "baunilha",
    "sweet": "doce",
    "tobacco": "tabaco",
    "powdery": "talcado",
    "balsamic": "balsamico",
    "musky": "almiscarado",
    "herbal": "herbaceo",
    "lavender": "lavanda",
    "fruity": "frutado",
    "leather": "couro",
    "oriental": "oriental",
    "chypre": "chipre",
    "aquatic": "aquatico",
    "fresh": "fresco",
    "spicy": "especiado",
    "lemon": "limão_verdadeiro",
    "lime": "limão_verdadeiro",
    "bergamot": "bergamota",
    "basil": "manjericao",
    "rosemary": "alecrim",
    "caraway": "alcaravia",
    "jasmine": "jasmim",
    "coriander": "coentro",
    "carnation": "cravo",
    "sandalwood": "indian_sandalwood",
    "nutmeg": "noz_moscada",
    "ginger": "gengibre",
    "mint": "hortelã",
    "rose": "rosa",
    "oakmoss": "musgo_de_carvalho",
    "vetiver": "vetiver",
    "musk": "almiscar",
    "galbanum": "galbano",
    "iris": "iris",
    "orris": "iris",
    "violet": "violeta",
    "neroli": "neroli",
    "orange": "laranja",
    "apple": "maca",
    "pear": "pera",
    "peach": "pessego",
    "pineapple": "abacaxi",
    "coffee": "cafe",
    "benzoin": "benjoim",
    "labdanum": "ládano",
    "cedar": "cedro",
    "tonka": "tonka",
    "incense": "incenso",
    "patchouli": "patchouli",
    "hedione": "hedione",
    "petitgrain": "petitgrain",
    "ylang": "ylang",
    # EN (Fragella) -> slug do arquivo (evita match errado: grapefruit_leaf, honeydew_melon)
    "grapefruit": "toranja",
    "melon": "melão",
    # Aliases em português (como o usuário digita) -> stem do arquivo em notas_imagens
    "toranja": "toranja",
    "limao": "limão_verdadeiro",
    "limão": "limão_verdadeiro",
    "hortela": "hortelã",
    "hortelã": "hortelã",
    "bergamota": "bergamota",
    "pimenta rosa": "pimenta_rosa",
    "pimenta_rosa": "pimenta_rosa",
    "aldehydes": "aldeídos",
    "aldeidos": "aldeídos",
    "aldeídos": "aldeídos",
    "coentro": "coentro",
    "gengibre": "gengibre",
    "noz-moscada": "noz_moscada",
    "noz moscada": "noz_moscada",
    "noz_moscada": "noz_moscada",
    "jasmim": "jasmim",
    "jasmin": "jasmim",
    "melao": "melão",
    "melão": "melão",
    "incenso": "incenso",
    "ambar": "âmbar",
    "âmbar": "âmbar",
    "cedro": "cedro",
    "sandalo": "indian_sandalwood",
    "sândalo": "indian_sandalwood",
    "amberwood": "madeira_de_âmbar",
    "amber wood": "madeira_de_âmbar",
    "madeira de ambar": "madeira_de_âmbar",
    "madeira de âmbar": "madeira_de_âmbar",
    "madeira_de_ambar": "madeira_de_âmbar",
    "patchouli": "patchouli",
    "ladano": "ládano",
    "ládano": "ládano",
}

# Slug -> nome em português para exibição (acentos e variações)
SLUG_TO_PT_DISPLAY = {
    "limao": "Limão",
    "limão_verdadeiro": "Limão",
    "bergamota": "Bergamota",
    "jasmim": "Jasmim",
    "coentro": "Coentro",
    "pimenta_rosa": "Pimenta Rosa",
    "pimenta_preta": "Pimenta Preta",
    "cedro": "Cedro",
    "incenso": "Incenso",
    "ambar": "Âmbar",
    "âmbar": "Âmbar",
    "madeira_de_âmbar": "Madeira de Âmbar",
    "melão": "Melão",
    "patchouli": "Patchouli",
    "ladano": "Ládano",
    "ládano": "Ládano",
    "raiz_de_iris": "Raiz de Íris",
    "musgo_de_carvalho": "Musgo de Carvalho",
    "almiscar": "Almíscar",
    "baunilha": "Baunilha",
    "sandalwood": "Sândalo",
    "violeta": "Violeta",
    "manjericao": "Manjericão",
    "alecrim": "Alecrim",
    "grapefruit": "Toranja",
    "toranja": "Toranja",
    "hortela": "Hortelã",
    "hortelã": "Hortelã",
    "mint": "Hortelã",
    "indian_sandalwood": "Sândalo",
    "noz_moscada": "Noz-moscada",
    "aldeidos": "Aldeídos",
    "gengibre": "Gengibre",
    "ginger": "Gengibre",
    "nutmeg": "Noz-moscada",
    "melao": "Melão",
    "melon": "Melão",
    "madeira_de_ambar": "Madeira de Âmbar",
    "ambergris": "Âmbar",
}


def note_name_to_display_pt(note_name: str) -> str:
    """Retorna o nome da nota em português para exibição (abaixo da imagem na pirâmide)."""
    if not note_name or not note_name.strip():
        return ""
    note_clean = note_name.strip().lower()
    slug = NOTA_EN_TO_SLUG.get(note_clean) or NOTA_EN_TO_SLUG.get(note_clean.replace(" ", "_"))
    if not slug:
        slug = _slug(note_name)
    display = SLUG_TO_PT_DISPLAY.get(slug)
    if display:
        return display
    # Fallback: título a partir do slug (underscore -> espaço, capitalize)
    return slug.replace("_", " ").title() if slug else note_name.strip().title()


def _slug(text: str) -> str:
    """Nome de arquivo seguro: minúsculo, underscore, sem acentos (ASCII)."""
    if not text:
        return ""
    text = text.strip().lower()
    # Remove acentos de forma simples (expandir se precisar)
    for old, new in [("á", "a"), ("à", "a"), ("ã", "a"), ("â", "a"), ("é", "e"), ("ê", "e"), ("í", "i"), ("ó", "o"), ("ô", "o"), ("õ", "o"), ("ú", "u"), ("ç", "c")]:
        text = text.replace(old, new)
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[-\s]+", "_", text)
    return text.strip("_")[:80]


def _list_stems(imagens_dir: Path) -> dict[str, Path]:
    """Retorna dict stem_sem_extensao -> Path do arquivo. Se houver duplicata (ex: rosa.jpg e rosa_2.jpg), fica o primeiro."""
    stems = {}
    for f in imagens_dir.iterdir():
        if not f.is_file():
            continue
        suf = f.suffix.lower()
        if suf not in (".jpg", ".jpeg", ".png", ".webp"):
            continue
        stem = f.stem.lower()
        if stem not in stems:
            stems[stem] = f
    return stems


def find_image_for_note(note_name: str, imagens_dir: Path) -> Path | None:
    """
    Dado o nome da nota (ex: 'Bergamot', 'Jasmine', 'pimenta rosa'), retorna o Path da imagem
    em imagens_dir ou None se não encontrar.
    """
    stems = _list_stems(imagens_dir)
    if not stems:
        return None

    note_clean = note_name.strip().lower()
    # 1) Tentar mapeamento EN -> slug e match exato
    slug_candidate = NOTA_EN_TO_SLUG.get(note_clean) or NOTA_EN_TO_SLUG.get(note_clean.replace(" ", "_"))
    if not slug_candidate:
        slug_candidate = _slug(note_name)
    if slug_candidate and slug_candidate in stems:
        return stems[slug_candidate]
    # 2) Match exato do slug que geramos
    if slug_candidate:
        for stem, path in stems.items():
            if stem == slug_candidate or stem.startswith(slug_candidate + "_") or slug_candidate.startswith(stem):
                return path
    # 3) Primeira palavra (ex: "bergamot" -> bergamota)
    first_word = note_clean.split()[0] if note_clean else ""
    if first_word:
        for stem, path in stems.items():
            if first_word in stem or stem in first_word:
                return path
    # 4) Contém (ex: "jasmine" em "jasmim")
    for stem, path in stems.items():
        if note_clean in stem or stem in note_clean:
            return path
    return None


def resolve_notes_to_images(note_names: list[str], imagens_dir: Path) -> list[Path]:
    """Para cada nome em note_names, retorna o Path da imagem (ou None na lista se não achar)."""
    return [find_image_for_note(n, imagens_dir) for n in note_names]
