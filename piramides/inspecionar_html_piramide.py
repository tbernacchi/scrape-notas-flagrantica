#!/usr/bin/env python3
"""
Inspeciona o HTML da página do perfume (arquivo salvo com --html) para descobrir
**onde está o resize** (backend vs frontend) e **atributos das notas** (votos,
percentual ou número que define qual imagem deve ser maior ou menor).

Uso:
  python inspecionar_html_piramide.py --html perfume.html
  python inspecionar_html_piramide.py --html perfume.html --json

O script:
1. Localiza cada link de nota na pirâmide (/notas/Nome-123.html)
2. Para cada um, procura no elemento e nos pais/irmãos: data-*, título, spans com números
3. Imprime o que encontrar (votos, percentual, etc.) para você ver como o site marca o tamanho
"""

import argparse
import json
import re
from pathlib import Path

from bs4 import BeautifulSoup

# Onde está o resize (resumo para documentação):
# - Backend: o servidor poderia enviar URLs de imagens em vários tamanhos (ex: m.45.jpg vs l.45.jpg).
#   No Fragrantica as notas usam a mesma URL (fimgs.net/mdimg/sastojci/m.ID.jpg) para todas.
# - Frontend: o site usa a MESMA imagem e controla o tamanho exibido por CSS (width/height ou
#   transform: scale). Assim não "perde resolução" no servidor – a imagem é a mesma, só exibida
#   menor. O número que define "maior ou menor" costuma ser votos ou percentual, guardado em
#   data-* ou em elementos próximos (span com a contagem).
# Este script ajuda a achar esse número no HTML que você salvou.


NOTE_LINK_RE = re.compile(r"^/notas/|fragrantica\.com\.br/notas/.*-\d+\.html")


def _text_with_digits(el) -> str:
    t = (el.get_text() or "").strip()
    return t if re.search(r"\d", t) else ""


def _get_attrs(el) -> dict:
    """Todos os data-* e atributos que possam indicar tamanho/voto."""
    out = {}
    for k, v in (el.attrs or {}).items():
        if k.startswith("data-") or k in ("title", "data-votes", "data-percent", "data-size", "data-count"):
            out[k] = v
    return out


def find_note_metadata(link_el) -> dict:
    """
    Para um <a href="/notas/...">, procura no link, no pai e em irmãos
    por: data-votes, data-percent, data-size, ou texto com números (ex: "123" votos).
    """
    name = (link_el.get_text() or "").strip()
    href = link_el.get("href") or ""
    if not name:
        m = re.search(r"/notas/([^/]+)-\d+\.html", href)
        name = m.group(1).replace("-", " ") if m else "?"

    meta = {"nome": name, "href": href[:80], "data_attrs": _get_attrs(link_el)}

    # Pai e irmãos
    parent = link_el.parent
    for _ in range(5):
        if not parent:
            break
        attrs = _get_attrs(parent)
        if attrs:
            meta["parent_attrs"] = meta.get("parent_attrs") or attrs
        # Irmão com número (votos)
        for sib in [parent.next_sibling, parent.previous_sibling]:
            if sib is None:
                continue
            if hasattr(sib, "get_text"):
                t = _text_with_digits(sib)
                if t and re.match(r"^[\d.,\s]+$", t.strip()):
                    meta["vizinho_numero"] = t.strip()
            if hasattr(sib, "find_all"):
                for child in sib.find_all(["span", "div"], limit=5):
                    t = _text_with_digits(child)
                    if t:
                        meta["vizinho_numero"] = meta.get("vizinho_numero") or t
        parent = parent.parent

    # Dentro do link: img e spans
    for tag in link_el.find_all(["span", "div", "img"]):
        attrs = _get_attrs(tag)
        if attrs:
            meta["inner_attrs"] = meta.get("inner_attrs") or attrs
        t = _text_with_digits(tag)
        if t and tag.name != "img":
            meta["inner_numero"] = meta.get("inner_numero") or t

    return meta


def extract_notes_with_metadata(soup: BeautifulSoup) -> list[dict]:
    """Encontra links de notas na pirâmide e extrai metadados (votos/size)."""
    section_titles = ["Notas de Topo", "Notas de Coração", "Notas de Base"]
    headings = []
    for h in soup.find_all(["h4", "h5", "h6"]):
        t = (h.get_text() or "").strip()
        if any(st in t for st in section_titles):
            headings.append(h)

    results = []
    seen = set()
    for h in headings:
        el = h
        for _ in range(100):
            el = el.find_next("a", href=NOTE_LINK_RE)
            if not el:
                break
            href = (el.get("href") or "")
            if not re.search(r"/notas/[^/]+-\d+\.html", href):
                continue
            if href in seen:
                continue
            seen.add(href)
            results.append(find_note_metadata(el))
    return results


def main():
    parser = argparse.ArgumentParser(description="Inspeciona HTML da pirâmide para atributos de tamanho/votos")
    parser.add_argument("--html", required=True, help="Arquivo .html da página do perfume (salva do navegador)")
    parser.add_argument("--json", action="store_true", help="Saída em JSON")
    args = parser.parse_args()

    path = Path(args.html)
    if not path.is_file():
        print(f"Arquivo não encontrado: {path}")
        return

    html = path.read_text(encoding="utf-8", errors="replace")
    soup = BeautifulSoup(html, "html.parser")

    notes = extract_notes_with_metadata(soup)

    if args.json:
        print(json.dumps(notes, ensure_ascii=False, indent=2))
        return

    print("Resumo: onde está o resize e atributos das notas\n")
    print("No Fragrantica o resize é no FRONTEND: mesma URL da imagem (m.ID.jpg),")
    print("tamanho controlado por CSS. O número que define maior/menor pode estar")
    print("em data-*, em spans ao lado do link, ou vindo de API/script.\n")
    print("Notas encontradas e metadados (data-*, números vizinhos):\n")
    for i, n in enumerate(notes):
        print(f"  {i+1}. {n.get('nome', '?')}")
        for k, v in n.items():
            if k == "nome":
                continue
            if v:
                print(f"      {k}: {v}")
    if not notes:
        print("Nenhum link de nota encontrado. Verifique se o HTML é da página do perfume.")
    else:
        print("\nSe aparecer data-votes, data-percent ou vizinho_numero, use esses valores")
        print("para desenhar as células da pirâmide em tamanhos diferentes (mais votos = maior).")


if __name__ == "__main__":
    main()
