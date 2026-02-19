#!/usr/bin/env python3
"""
Baixa as mesmas imagens das Notas do Fragrantica, tentando versões em maior
resolução para uso na pirâmide olfativa (evitar distorção ao ampliar).

O CDN fimgs.net serve as thumbnails como mdimg/sastojci/m.ID.jpg. Este script
tenta outras variantes (hdimg, sem prefixo m., etc.) e fica com a que tiver
maior tamanho em bytes (geralmente = maior resolução).

Uso: python download_notas_hires.py [--output PASTA]
"""

import argparse
import re
import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup


BASE_URL = "https://www.fragrantica.com.br/notas/"
OUTPUT_DIR_DEFAULT = "notas_imagens_hires"
REQUEST_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8",
}


def slug(text: str) -> str:
    if not text:
        return "unnamed"
    text = text.strip().lower()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[-\s]+", "_", text)
    return text[:80] or "unnamed"


def fetch_note_images() -> list[tuple[str, str]]:
    """Igual ao download_notas.py: lista (url_medium, nome_slug) da página de notas."""
    print("Baixando página de notas...")
    r = requests.get(BASE_URL, headers=REQUEST_HEADERS, timeout=30)
    r.raise_for_status()
    r.encoding = r.apparent_encoding or "utf-8"
    soup = BeautifulSoup(r.text, "html.parser")
    results = []
    seen_src = set()
    for a in soup.select('a[href*="/notas/"][href$=".html"]'):
        href = a.get("href") or ""
        if href in ("/notas/", "/notas"):
            continue
        img = a.find("img")
        if not img:
            continue
        src = img.get("src")
        if not src or "fimgs" not in src and "mdimg" not in src:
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


def extract_id_from_medium_url(url: str) -> str | None:
    """Extrai o ID da nota da URL (ex: m.1743.jpg -> 1743)."""
    # fimgs.net/.../m.1743.jpg ou .../m.1743.png
    m = re.search(r"[/.]m\.(\d+)\.(?:jpg|jpeg|png)", url, re.I)
    if m:
        return m.group(1)
    m = re.search(r"/(\d+)\.(?:jpg|jpeg|png)", url, re.I)
    return m.group(1) if m else None


def candidate_hires_urls(medium_url: str) -> list[str]:
    """
    Gera candidatas a URL em maior resolução.
    Ordem: hdimg (se existir), mdimg sem m., mdimg com m. (original).
    """
    base = "https://fimgs.net"
    mid = extract_id_from_medium_url(medium_url)
    if not mid:
        return [medium_url]
    ext = ".jpg"
    if ".png" in medium_url.lower():
        ext = ".png"
    candidates = [
        f"{base}/hdimg/sastojci/{mid}{ext}",
        f"{base}/mdimg/sastojci/{mid}{ext}",
        f"{base}/img/sastojci/{mid}{ext}",
        medium_url,
    ]
    return candidates


def best_url_by_size(candidates: list[str]) -> tuple[str, int]:
    """
    Faz HEAD em cada candidata; retorna (url, size) da que tiver maior
    Content-Length (200). Se nenhuma responder 200, retorna (candidates[-1], 0).
    """
    best_url = candidates[-1]
    best_size = 0
    for url in candidates:
        try:
            resp = requests.head(url, headers=REQUEST_HEADERS, timeout=10, allow_redirects=True)
            if resp.status_code != 200:
                continue
            size = int(resp.headers.get("Content-Length") or 0)
            if size > best_size:
                best_size = size
                best_url = url
        except Exception:
            continue
    return best_url, best_size


def download_image(url: str, filepath: Path) -> tuple[bool, str | None]:
    try:
        r = requests.get(url, headers=REQUEST_HEADERS, timeout=30)
        r.raise_for_status()
        filepath.parent.mkdir(parents=True, exist_ok=True)
        with open(filepath, "wb") as f:
            f.write(r.content)
        return True, None
    except requests.HTTPError as e:
        return False, "404" if e.response.status_code == 404 else str(e)
    except Exception as e:
        return False, str(e)


def main():
    parser = argparse.ArgumentParser(
        description="Baixa imagens das notas em maior resolução (para pirâmide olfativa)"
    )
    parser.add_argument(
        "--output", "-o",
        default=OUTPUT_DIR_DEFAULT,
        help=f"Pasta de saída (padrão: {OUTPUT_DIR_DEFAULT})",
    )
    args = parser.parse_args()
    output_dir = Path(args.output)

    pairs = fetch_note_images()
    print(f"Encontradas {len(pairs)} notas. Buscando versão em maior resolução para cada uma...")

    if not pairs:
        print("Nenhuma nota encontrada.")
        return

    output_dir.mkdir(parents=True, exist_ok=True)
    ok = 0
    not_found = []
    name_count = {}
    for idx, (medium_url, name) in enumerate(pairs):
        candidates = candidate_hires_urls(medium_url)
        url, size = best_url_by_size(candidates)
        ext = ".png" if ".png" in url.lower() else ".jpg"
        safe_name = name or f"nota_{idx}"
        name_count[safe_name] = name_count.get(safe_name, 0) + 1
        n = name_count[safe_name]
        filepath = output_dir / f"{safe_name}{ext}" if n == 1 else output_dir / f"{safe_name}_{n}{ext}"
        success, err = download_image(url, filepath)
        if success:
            ok += 1
        elif err == "404":
            not_found.append(safe_name + ext)
        if (idx + 1) % 100 == 0:
            print(f"  {idx + 1}/{len(pairs)}...")
        time.sleep(0.25)
    print(f"Concluído: {ok}/{len(pairs)} imagens salvas em '{output_dir}'.")
    if not_found:
        print(f"  (Não encontradas: {', '.join(not_found[:5])}{'...' if len(not_found) > 5 else ''})")


if __name__ == "__main__":
    main()
