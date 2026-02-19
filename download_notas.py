#!/usr/bin/env python3
"""
Script para baixar todas as imagens das Notas de perfumes do Fragrantica.
Usa apenas requests + BeautifulSoup (sem Chrome/Selenium).
Uso: python download_notas.py [--output PASTA]
"""

import argparse
import re
import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup


BASE_URL = "https://www.fragrantica.com.br/notas/"
OUTPUT_DIR_DEFAULT = "notas_imagens"
REQUEST_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8",
}


def slug(text: str) -> str:
    """Gera um nome de arquivo seguro a partir do texto."""
    if not text:
        return "unnamed"
    text = text.strip().lower()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[-\s]+", "_", text)
    return text[:80] or "unnamed"


def fetch_note_images() -> list[tuple[str, str]]:
    """
    Baixa o HTML da página de notas e extrai (url_imagem, nome) de cada nota.
    """
    print("Baixando página de notas...")
    r = requests.get(BASE_URL, headers=REQUEST_HEADERS, timeout=30)
    r.raise_for_status()
    r.encoding = r.apparent_encoding or "utf-8"
    soup = BeautifulSoup(r.text, "html.parser")

    results = []
    seen_src = set()

    # Links para páginas de notas que contêm uma img (grid de notas)
    for a in soup.select('a[href*="/notas/"][href$=".html"]'):
        href = a.get("href") or ""
        if href in ("/notas/", "/notas"):
            continue
        img = a.find("img")
        if not img:
            continue
        src = img.get("src")
        if not src:
            continue
        if "fimgs" not in src and "mdimg" not in src:
            continue
        if src in seen_src:
            continue
        seen_src.add(src)
        name = (img.get("alt") or a.get("title") or "").strip()
        if not name:
            match = re.search(r"/notas/([^.]+)-\d+\.html", href)
            name = match.group(1).replace("-", " ") if match else "nota"
        results.append((src, slug(name)))

    return results


def download_image(url: str, filepath: Path) -> tuple[bool, str | None]:
    """
    Baixa uma imagem por URL e salva em filepath.
    Retorna (sucesso, mensagem_erro ou None).
    """
    try:
        r = requests.get(url, headers=REQUEST_HEADERS, timeout=30)
        r.raise_for_status()
        filepath.parent.mkdir(parents=True, exist_ok=True)
        with open(filepath, "wb") as f:
            f.write(r.content)
        return True, None
    except requests.HTTPError as e:
        if e.response.status_code == 404:
            return False, "404"
        return False, str(e)
    except Exception as e:
        return False, str(e)


def main():
    parser = argparse.ArgumentParser(description="Baixa imagens das Notas de perfumes (Fragrantica)")
    parser.add_argument(
        "--output", "-o",
        default=OUTPUT_DIR_DEFAULT,
        help=f"Pasta de saída (padrão: {OUTPUT_DIR_DEFAULT})",
    )
    args = parser.parse_args()
    output_dir = Path(args.output)

    pairs = fetch_note_images()
    print(f"Encontradas {len(pairs)} imagens de notas.")

    if not pairs:
        print("Nenhuma imagem encontrada. O site pode usar JavaScript para carregar o conteúdo.")
        return

    output_dir.mkdir(parents=True, exist_ok=True)
    print(f"Baixando em '{output_dir}'...")
    ok = 0
    not_found = []
    name_count = {}
    for idx, (url, name) in enumerate(pairs):
        ext = ".png" if ".png" in url.lower() else ".jpg"
        safe_name = name or f"nota_{idx}"
        name_count[safe_name] = name_count.get(safe_name, 0) + 1
        n = name_count[safe_name]
        filepath = output_dir / f"{safe_name}{ext}" if n == 1 else output_dir / f"{safe_name}_{n}{ext}"
        success, err = download_image(url, filepath)
        if success:
            ok += 1
        elif err == "404":
            not_found.append(url.split("/")[-1])
        if (idx + 1) % 100 == 0:
            print(f"  {idx + 1}/{len(pairs)}...")
        time.sleep(0.2)
    print(f"Concluído: {ok}/{len(pairs)} imagens salvas.")
    if not_found:
        print(f"  (Não encontradas no servidor, 404: {', '.join(not_found)})")


if __name__ == "__main__":
    main()
