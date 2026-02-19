#!/usr/bin/env python3
"""
Gera a **pirâmide olfativa dinâmica** usando **as suas notas já baixadas** em
notas_imagens/ (resize é na montagem: mesma imagem, desenhada maior ou menor conforme o peso).

Você informa o **nome do perfume** (ex.: "Bleu de Chanel Eau de Parfum Chanel"); o script
busca a página no Fragrantica, extrai as notas (topo, coração, base) e pesos, e monta
a imagem com as fotos que estão em notas_imagens/. Não baixa imagens do site.

Uso:
  python gerar_imagens_sem_browser.py --nome "Bleu de Chanel Eau de Parfum Chanel"
  python gerar_imagens_sem_browser.py -n "Light Blue Eau Intense Pour Homme"
  python gerar_imagens_sem_browser.py --nome "Perfume A" --nome "Perfume B"

  # Teste sem rede (só suas imagens em notas_imagens/):
  python gerar_imagens_sem_browser.py --demo

  # Ou passando URL direta / HTML salvo:
  python gerar_imagens_sem_browser.py --url "https://..."
  python gerar_imagens_sem_browser.py --html pagina_salva.html

  # Notas pela API Fragella → monta pirâmide (mesmo layout) com imagens em notas_imagens/:
  python gerar_imagens_sem_browser.py --fragella "Bleu de Chanel Eau de Parfum"

Pasta das notas: --notas-dir (padrão: projeto/notas_imagens).
API key Fragella: --fragella-key, ou env FRAGELLA_API_KEY, ou perfume-troca-clube/server/.env.
"""

import argparse
import os
import re
import sys
from pathlib import Path

# Importar módulos do projeto (raiz = parent de piramides/)
_raiz = Path(__file__).resolve().parent.parent
if str(_raiz) not in sys.path:
    sys.path.insert(0, str(_raiz))

import requests
from bs4 import BeautifulSoup

from gerar_acordes import build_acordes_image
from notas_base import resolve_notes_to_images, note_name_to_display_pt


REQUEST_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8",
}


def _load_fragella_api_key(key_arg: str | None) -> str | None:
    """Retorna a API key: do argumento, ou env FRAGELLA_API_KEY, ou .env em perfume-troca-clube/server."""
    if key_arg and key_arg.strip():
        return key_arg.strip()
    key = os.environ.get("FRAGELLA_API_KEY", "").strip()
    if key:
        return key
    for base in (_raiz.parent / "perfume-troca-clube", Path.home() / "perfume-troca-clube"):
        env_path = base / "server" / ".env"
        if env_path.is_file():
            try:
                for line in env_path.read_text(encoding="utf-8", errors="replace").splitlines():
                    line = line.strip()
                    if line.startswith("FRAGELLA_API_KEY="):
                        val = line.split("=", 1)[1].strip().strip('"\'')
                        if val:
                            return val
            except Exception:
                pass
    return None


def fetch_fragella_olfativo(api_key: str, nome_perfume: str) -> dict:
    """
    Busca notas (topo, coração, base) na API Fragella.
    Retorna {"topo": [...], "coracao": [...], "base": [...], "nome": "..."} com nomes em EN.
    Levanta requests.RequestException ou ValueError se falhar.
    """
    search = nome_perfume.strip()
    if not search:
        raise ValueError("Nome do perfume é obrigatório")
    url = f"{FRAGELLA_API_URL}?search={requests.utils.quote(search)}&limit=10"
    resp = requests.get(url, headers={"x-api-key": api_key}, timeout=15)
    resp.raise_for_status()
    data = resp.json()
    if not isinstance(data, list) or len(data) == 0:
        raise ValueError("Perfume não encontrado na Fragella")
    # Escolher melhor match: primeiro que contém a busca (simplificado; o Go faz score por EDT/EDP etc.)
    busca_lower = search.lower()
    best = data[0]
    best_name = (best.get("Name") or best.get("name") or "").lower()
    for item in data[1:]:
        name = (item.get("Name") or item.get("name") or "").lower()
        if busca_lower in name and (busca_lower not in best_name or len(name) <= len(best_name)):
            best = item
            best_name = name
    notes = best.get("Notes") or best.get("notes") or {}
    def names_from(arr: list) -> list[str]:
        if not arr:
            return []
        out = []
        for n in arr:
            if isinstance(n, dict):
                val = n.get("name") or n.get("Name") or ""
            else:
                val = str(n).strip()
            if val:
                out.append(val)
        return out
    topo = names_from(notes.get("Top") or notes.get("top") or [])
    middle = names_from(notes.get("Middle") or notes.get("middle") or [])
    base = names_from(notes.get("Base") or notes.get("base") or [])
    chosen_name = best.get("Name") or best.get("name") or search
    return {"topo": topo, "coracao": middle, "base": base, "nome": chosen_name}

URL_EXEMPLO = "https://www.fragrantica.com.br/perfume/Chanel/Bleu-de-Chanel-Eau-de-Parfum-25967.html"
BASE_BUSCA = "https://www.fragrantica.com.br/busca/"

# API Fragella (notas por nome do perfume)
FRAGELLA_API_URL = "https://api.fragella.com/api/v1/fragrances"

# Dados de exemplo para --demo (zero rede, só testa com notas locais)
DEMO_NOME = "Bleu de Chanel (demo)"
DEMO_ACORDES = [{"nome": "Fresh Spicy", "nivel": "Dominant"}, {"nome": "Citrus", "nivel": "Prominent"}, {"nome": "Woody", "nivel": "Prominent"}]
DEMO_TOPO = ["Lemon", "Mint", "Bergamot"]
DEMO_CORACAO = ["Ginger", "Jasmine", "Nutmeg"]
DEMO_BASE = ["Sandalwood", "Cedar", "Vanilla"]
DEMO_PESOS_TOPO = [1.2, 1.0, 0.8]
DEMO_PESOS_MID = [1.1, 1.0, 0.85]
DEMO_PESOS_BASE = [1.3, 1.0, 0.9]


def slug(s: str) -> str:
    if not s:
        return "unknown"
    s = re.sub(r"[^\w\s-]", "", s.strip().lower())
    return re.sub(r"[-\s]+", "_", s)[:60]


def get_html(url: str | None, html_path: Path | None) -> str | None:
    """Obtém HTML por URL (requests) ou de arquivo."""
    if html_path and html_path.is_file():
        return html_path.read_text(encoding="utf-8", errors="replace")
    if url:
        try:
            r = requests.get(url, headers=REQUEST_HEADERS, timeout=25)
            r.raise_for_status()
            r.encoding = r.apparent_encoding or "utf-8"
            return r.text
        except Exception as e:
            print(f"Erro ao baixar a página: {e}")
    return None


def buscar_url_por_nome(nome: str) -> str | None:
    """Busca no Fragrantica pelo nome do perfume e retorna a URL da primeira página de perfume encontrada."""
    if not nome or not nome.strip():
        return None
    from urllib.parse import quote_plus
    query = quote_plus(nome.strip())
    url_busca = f"{BASE_BUSCA}?query={query}" if "?" not in BASE_BUSCA else f"{BASE_BUSCA}&query={query}"
    try:
        r = requests.get(url_busca, headers=REQUEST_HEADERS, timeout=20)
        r.raise_for_status()
        r.encoding = r.apparent_encoding or "utf-8"
        soup = BeautifulSoup(r.text, "html.parser")
        # Primeiro link para /perfume/Marca/Nome-12345.html
        for a in soup.find_all("a", href=True):
            href = (a.get("href") or "").strip()
            if re.search(r"/perfume/[^/]+/[^/]+-\d+\.html", href):
                if href.startswith("http"):
                    return href
                return "https://www.fragrantica.com.br" + (href if href.startswith("/") else "/" + href)
    except Exception as e:
        print(f"Erro na busca por '{nome}': {e}")
    return None


def extrair_acordes(soup: BeautifulSoup) -> list[dict]:
    """Retorna lista de {nome, nivel} para os Principais Acordes."""
    acordes = []
    for a in soup.select('a[href*="accords-search"]'):
        t = (a.get_text() or "").strip()
        if t and len(t) < 50 and t.lower() not in ("buscar por acordes",):
            acordes.append({"nome": t, "nivel": "Prominent"})
    if not acordes:
        for el in soup.find_all(string=re.compile(r"Principais?\s+Acordes?", re.I)):
            parent = el.parent
            for _ in range(5):
                if not parent:
                    break
                for node in parent.find_all(["span", "div", "a"]):
                    t = (node.get_text() or "").strip()
                    if t and len(t) < 30 and node.name != "a":
                        if t not in [x["nome"] for x in acordes]:
                            acordes.append({"nome": t, "nivel": "Prominent"})
                parent = parent.parent
    # Atribuir níveis em ordem (primeiro = mais proeminente)
    for i, a in enumerate(acordes):
        if i == 0:
            a["nivel"] = "Dominant"
        elif i < 3:
            a["nivel"] = "Prominent"
        else:
            a["nivel"] = "Moderate"
    return acordes[:15]


def _peso_de_elemento(link_el) -> float | None:
    """Extrai peso para tamanho da nota. O Fragrantica usa no front:
    - img com style=\"width: Xrem\" (maior rem = nota maior)
    - link (a) com style=\"opacity: Y\" (0–1, mais votos = maior opacidade)
    Também tenta data-votes, data-percent e texto com números."""
    def achar_numero(el):
        if not getattr(el, "get_text", None):
            return None
        t = (el.get_text() or "").strip()
        m = re.search(r"(\d+(?:[.,]\d+)?)\s*%?", t)
        if m:
            return float(m.group(1).replace(",", "."))
        if re.match(r"^\d+$", t.strip()):
            return float(t.strip())
        return None

    def extrair_style_num(style: str | None, key: str, regex: str) -> float | None:
        if not style:
            return None
        m = re.search(regex, style)
        if m:
            try:
                return float(m.group(1).replace(",", "."))
            except ValueError:
                pass
        return None

    # 1) Fragrantica: width da img em rem (ex.: style="width: 5rem;") — maior = nota mais votada
    img = link_el.find("img")
    if img:
        w = extrair_style_num(img.get("style"), "width", r"width:\s*([\d.]+)\s*rem")
        if w is not None:
            return w
    # 2) Fragrantica: opacity no link (ex.: style="opacity: 0.89...") — 0–1, normalizar depois
    op = extrair_style_num(link_el.get("style"), "opacity", r"opacity:\s*([\d.]+)")
    if op is not None:
        return op

    # 3) data-votes, data-percent no link ou pai
    for attr in ("data-votes", "data-percent", "data-size"):
        v = link_el.get(attr)
        if v is not None:
            try:
                return float(str(v).replace(",", "."))
            except ValueError:
                pass
    parent = link_el.parent
    for _ in range(4):
        if not parent:
            break
        for attr in ("data-votes", "data-percent"):
            v = parent.get(attr)
            if v is not None:
                try:
                    return float(str(v).replace(",", "."))
                except ValueError:
                    pass
        for sib in [parent.next_sibling, parent.previous_sibling]:
            if sib is None:
                continue
            n = achar_numero(sib) if hasattr(sib, "get_text") else None
            if n is not None:
                return n
            if hasattr(sib, "find_all"):
                for child in sib.find_all(["span", "div"], limit=3):
                    n = achar_numero(child)
                    if n is not None:
                        return n
        parent = parent.parent
    return None


def extrair_piramide(soup: BeautifulSoup) -> dict[str, list[str]]:
    """Retorna {topo: [...], coracao: [...], base: [...]} com nomes das notas."""
    note_link_re = re.compile(r"/notas/[^/]+-\d+\.html")
    sections = [("Notas de Topo", "topo"), ("Notas de Coração", "coracao"), ("Notas de Base", "base")]
    result = {k: [] for k in ["topo", "coracao", "base"]}
    headings = []
    for h in soup.find_all(["h4", "h5", "h6"]):
        t = (h.get_text() or "").strip()
        for (st, key) in sections:
            if st in t:
                headings.append((key, h))
                break
    for i, (key, heading) in enumerate(headings):
        next_h = headings[i + 1][1] if i + 1 < len(headings) else None
        el = heading
        seen = set()
        for _ in range(80):
            el = el.find_next("a", href=note_link_re)
            if not el:
                break
            if next_h and el.find_previous(["h4", "h5", "h6"]) == next_h:
                break
            name = (el.get_text() or "").strip()
            if not name:
                m = re.search(r"/notas/([^/]+)-\d+\.html", el.get("href") or "")
                name = m.group(1).replace("-", " ") if m else ""
            if name and name not in seen:
                seen.add(name)
                result[key].append(name)
    return result


def extrair_piramide_com_pesos(soup: BeautifulSoup) -> tuple[dict[str, list[str]], dict[str, list[float]]]:
    """Retorna (nomes por seção, pesos por seção). Pesos entre 0.5 e 1.5; se não achar no HTML, usa leve variação por posição."""
    note_link_re = re.compile(r"/notas/[^/]+-\d+\.html")
    sections = [("Notas de Topo", "topo"), ("Notas de Coração", "coracao"), ("Notas de Base", "base")]
    nomes = {k: [] for k in ["topo", "coracao", "base"]}
    pesos = {k: [] for k in ["topo", "coracao", "base"]}
    headings = []
    for h in soup.find_all(["h4", "h5", "h6"]):
        t = (h.get_text() or "").strip()
        for (st, key) in sections:
            if st in t:
                headings.append((key, h))
                break
    for i, (key, heading) in enumerate(headings):
        next_h = headings[i + 1][1] if i + 1 < len(headings) else None
        el = heading
        seen = set()
        row_raw = []
        for _ in range(80):
            el = el.find_next("a", href=note_link_re)
            if not el:
                break
            if next_h and el.find_previous(["h4", "h5", "h6"]) == next_h:
                break
            name = (el.get_text() or "").strip()
            if not name:
                m = re.search(r"/notas/([^/]+)-\d+\.html", el.get("href") or "")
                name = m.group(1).replace("-", " ") if m else ""
            if name and name not in seen:
                seen.add(name)
                nomes[key].append(name)
                row_raw.append(_peso_de_elemento(el))
        # Normalizar pesos da linha: se tivemos números, mapear para 0.7–1.5
        if row_raw and any(x is not None for x in row_raw):
            vals = [x for x in row_raw if x is not None]
            if vals:
                mn, mx = min(vals), max(vals)
                for v in row_raw:
                    if v is not None and mx > mn:
                        p = 0.7 + 0.8 * (v - mn) / (mx - mn)
                    elif v is not None:
                        p = 1.2
                    else:
                        p = 1.0
                    pesos[key].append(min(1.8, max(0.5, p)))
            else:
                pesos[key] = _pesos_heuristicos(len(nomes[key]))
        else:
            pesos[key] = _pesos_heuristicos(len(nomes[key]))
    return nomes, pesos


def _pesos_heuristicos(n: int) -> list[float]:
    """Variação suave por posição: primeira nota um pouco maior, última um pouco menor."""
    if n <= 0:
        return []
    if n == 1:
        return [1.2]
    return [1.25 - 0.4 * i / max(1, n - 1) for i in range(n)]


def gerar_html_piramide(
    perfume_dir: Path,
    nome_perfume: str,
    acordes: list[dict],
    topo: list[str],
    coracao: list[str],
    base: list[str],
    tem_imagem_acordes: bool,
    tem_imagem_piramide: bool,
) -> Path:
    """Gera arquivo HTML com a pirâmide olfativa (imagens + listas de notas). Retorna o path do arquivo."""
    nome_display = nome_perfume.replace("_", " ").title()

    blocos = []
    if tem_imagem_acordes:
        blocos.append("""
  <section class="bloco">
    <h2>Principais Acordes</h2>
    <img src="principais_acordes.png" alt="Principais Acordes" class="img-acordes" />
    <ul class="lista-acordes">""" + "\n".join(f'      <li>{a.get("nome", "")}</li>' for a in acordes) + """
    </ul>
  </section>""")
    elif acordes:
        blocos.append("""
  <section class="bloco">
    <h2>Principais Acordes</h2>
    <ul class="lista-acordes">""" + "\n".join(f'      <li>{a.get("nome", "")}</li>' for a in acordes) + """
    </ul>
  </section>""")

    if tem_imagem_piramide or topo or coracao or base:
        blocos.append("""
  <section class="bloco">
    <h2>Pirâmide Olfativa</h2>""")
        if tem_imagem_piramide:
            blocos.append('    <img src="piramide_olfativa.png" alt="Pirâmide Olfativa" class="img-piramide" />')
        if topo or coracao or base:
            blocos.append('    <div class="notas-list">')
            if topo:
                blocos.append('      <p><strong>Notas de Topo:</strong> ' + ", ".join(topo) + "</p>")
            if coracao:
                blocos.append('      <p><strong>Notas de Coração:</strong> ' + ", ".join(coracao) + "</p>")
            if base:
                blocos.append('      <p><strong>Notas de Base:</strong> ' + ", ".join(base) + "</p>")
            blocos.append("    </div>")
        blocos.append("  </section>")

    html = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>""" + nome_display + """ – Pirâmide Olfativa</title>
  <style>
    body { font-family: system-ui, sans-serif; max-width: 720px; margin: 0 auto; padding: 24px; background: #f8f8f8; }
    h1 { font-size: 1.5rem; color: #333; }
    .bloco { background: #fff; border-radius: 12px; padding: 20px; margin-bottom: 20px; box-shadow: 0 1px 3px rgba(0,0,0,0.08); }
    .bloco h2 { font-size: 1.1rem; color: #555; margin-top: 0; margin-bottom: 12px; }
    .img-acordes { max-width: 100%; height: auto; display: block; margin: 8px 0; }
    .img-piramide { max-width: 100%; height: auto; display: block; margin: 8px 0; }
    .lista-acordes { margin: 8px 0; padding-left: 20px; }
    .notas-list p { margin: 8px 0; color: #444; }
  </style>
</head>
<body>
  <h1>""" + nome_display + """</h1>
""" + "\n".join(blocos) + """

</body>
</html>"""

    path_html = perfume_dir / "piramide.html"
    path_html.write_text(html, encoding="utf-8")
    return path_html


def _peso_para_rem(weight: float, min_rem: float = 1.5, max_rem: float = 3.25) -> str:
    """Converte peso em tamanho CSS em rem. Tamanho menor = não amplia as miniaturas = menos borrado."""
    w = max(0.5, min(1.6, float(weight)))
    rem = min_rem + (max_rem - min_rem) * (w - 0.7) / 0.8
    return f"{rem:.2f}rem"


def _tamanho_sugerido(weight: float) -> str:
    """Retorna 'pequeno', 'médio' ou 'grande' para uso ao criar imagens em vários tamanhos."""
    w = float(weight)
    if w < 0.85:
        return "pequeno"
    if w <= 1.15:
        return "médio"
    return "grande"


def escrever_referencia_pesos(
    perfume_dir: Path,
    topo: list[str],
    coracao: list[str],
    base: list[str],
    w_top: list[float],
    w_mid: list[float],
    w_base: list[float],
) -> Path | None:
    """Gera referência de pesos (votos) por nota para criar imagens maiores/menores como no Fragrantica.
    Salva referencia_pesos.csv e referencia_pesos.txt na pasta do perfume. Retorna o path do CSV ou None."""
    linhas = []
    rows = [
        ("topo", topo, w_top if len(w_top) == len(topo) else [1.0] * len(topo)),
        ("coracao", coracao, w_mid if len(w_mid) == len(coracao) else [1.0] * len(coracao)),
        ("base", base, w_base if len(w_base) == len(base) else [1.0] * len(base)),
    ]
    for secao, nomes, pesos in rows:
        pesos_pad = (pesos + [1.0] * max(0, len(nomes) - len(pesos)))[: len(nomes)]
        for nome, peso in zip(nomes, pesos_pad):
            rem = _peso_para_rem(peso)
            tamanho = _tamanho_sugerido(peso)
            label = note_name_to_display_pt(nome)
            linhas.append((secao, label, nome, f"{peso:.3f}", rem, tamanho))

    if not linhas:
        return None

    # CSV para planilha / scripts. peso = extraído do HTML do Fragrantica (votos dos usuários por nota).
    path_csv = perfume_dir / "referencia_pesos.csv"
    with open(path_csv, "w", encoding="utf-8", newline="") as f:
        f.write("secao;nota_exibicao;nota_slug;peso;rem;tamanho_sugerido\n")
        for secao, label, slug_nome, peso_str, rem, tamanho in linhas:
            f.write(f"{secao};{label};{slug_nome};{peso_str};{rem};{tamanho}\n")

    # TXT legível com instrução
    path_txt = perfume_dir / "referencia_pesos.txt"
    with open(path_txt, "w", encoding="utf-8") as f:
        f.write("Referência de pesos por nota – extraída do Fragrantica\n")
        f.write("=" * 60 + "\n\n")
        f.write("Os pesos vêm da QUANTIDADE DE VOTOS DOS USUÁRIOS no site Fragrantica.\n")
        f.write("O site já define cada nota maior ou menor conforme os votos; este arquivo\n")
        f.write("é só a exportação desse dado (width/opacity no HTML) para você usar.\n\n")
        f.write("Use para criar imagens em tamanhos diferentes:\n")
        f.write("  pequeno = menos votos (ex.: 32x32 px)\n")
        f.write("  médio   = votos médios (ex.: 48x48 px)\n")
        f.write("  grande  = mais votos (ex.: 64x64 px)\n\n")
        f.write("Colunas: secao | nota | peso (0.5–1.8) | rem | tamanho_sugerido\n\n")
        for secao, label, _, peso_str, rem, tamanho in linhas:
            f.write(f"  {secao:8}  {label:20}  peso={peso_str:6}  {rem:8}  {tamanho}\n")

    return path_csv


def gerar_html_piramide_imagens_individuais(
    perfume_dir: Path,
    topo: list[str],
    coracao: list[str],
    base: list[str],
    w_top: list[float],
    w_mid: list[float],
    w_base: list[float],
    top_paths: list[Path | None],
    mid_paths: list[Path | None],
    base_paths: list[Path | None],
    notas_dir: Path,
    nome_html: str = "piramide_olfativa",
) -> Path:
    """Gera HTML só da pirâmide: uma <img> por nota. nome_html = nome do arquivo (ex.: piramide_olfativa_fragella)."""
    import html as html_module

    upscaled_dir = notas_dir.parent / "notas_imagens_upscaled"

    def path_para_src(path: Path) -> Path:
        """Prefere versão em upscaled se existir (imagem mais nítida)."""
        if upscaled_dir.is_dir() and (upscaled_dir / path.name).exists():
            return upscaled_dir / path.name
        return path

    def cell(name: str, path: Path | None, weight: float) -> tuple[str, str]:
        """Retorna (html_inner, width_rem) para usar dentro de <td>."""
        label = note_name_to_display_pt(name)
        esc = html_module.escape(label)
        size = _peso_para_rem(weight)
        label_div = f'<div class="note-label">{esc}</div>'
        if path and path.exists():
            src_path = path_para_src(path)
            try:
                rel = src_path.relative_to(perfume_dir)
            except ValueError:
                rel = Path(os.path.relpath(src_path, perfume_dir))
            src = rel.as_posix()
            inner = f'<img src="{html_module.escape(src)}" alt="{esc}" loading="lazy" />' + label_div
            return (inner, size)
        inner = f'<div class="note-placeholder-icon">?</div>' + label_div
        return (inner, size)

    def row(cell_tuples: list[tuple[str, str]]) -> str:
        # width: max(w, 5rem) para a célula não ficar estreita demais e o texto não quebrar em sílabas
        tds = "".join(
            f'<td style="width: max({w}, 5rem);"><div class="note-cell-inner">{html}</div></td>'
            for html, w in cell_tuples
        )
        return f'<table class="pyramid-row"><tr>{tds}</tr></table>'

    max_per_row = (5, 4, 7)
    rows_top = [topo[:5], topo[5:7]]
    rows_mid = [coracao[:4]]
    rows_base = [base[:7]]

    def build_section(title: str, names: list[str], paths: list[Path | None], weights: list[float], row_sizes: list[int]) -> str:
        out = [f'<section class="pyramid-section"><div class="section-head"><h3>{title}</h3></div><div class="pyramid-block">']
        idx = 0
        paths_pad = (paths + [None] * max(0, len(names) - len(paths)))[: len(names)]
        weights_pad = (weights + [1.0] * max(0, len(names) - len(weights)))[: len(names)]
        for row_len in row_sizes:
            if row_len <= 0 or idx >= len(names):
                break
            chunk_n = names[idx : idx + row_len]
            chunk_p = paths_pad[idx : idx + row_len]
            chunk_w = weights_pad[idx : idx + row_len]
            cell_tuples = [cell(n, p, chunk_w[i]) for i, (n, p) in enumerate(zip(chunk_n, chunk_p))]
            out.append(row(cell_tuples))
            idx += row_len
        out.append("</div></section>")
        return "\n".join(out)

    w_t = w_top if len(w_top) == len(topo) else [1.0] * len(topo)
    w_m = w_mid if len(w_mid) == len(coracao) else [1.0] * len(coracao)
    w_b = w_base if len(w_base) == len(base) else [1.0] * len(base)

    s1 = build_section("NOTAS DE TOPO", topo, top_paths, w_t, list(max_per_row)[:2])
    s2 = build_section("NOTAS DE CORAÇÃO", coracao, mid_paths, w_m, [max_per_row[1]])
    s3 = build_section("NOTAS DE BASE", base, base_paths, w_b, [max_per_row[2]])

    html_content = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Pirâmide Olfativa</title>
  <style>
    * { margin: 0; padding: 0; box-sizing: border-box; }
    html, body { min-height: 100%; background: #fff; display: flex; justify-content: center; align-items: center; font-family: system-ui, sans-serif; }
    .pyramid { text-align: center; padding: 24px; }
    .pyramid-section { margin-bottom: 28px; }
    .pyramid-section .section-head { display: flex; align-items: center; justify-content: center; gap: 12px; margin-bottom: 14px; }
    .pyramid-section .section-head::before,
    .pyramid-section .section-head::after { content: ""; flex: 1; max-width: 120px; height: 1px; background: #ddd; }
    .pyramid-section h3 { font-size: 13px; font-weight: 600; letter-spacing: 0.02em; color: #444; white-space: nowrap; }
    .pyramid-block { margin-bottom: 4px; }
    table.pyramid-row { border-collapse: collapse; margin: 0 auto 12px; table-layout: fixed; }
    table.pyramid-row:last-child { margin-bottom: 0; }
    table.pyramid-row td { vertical-align: bottom; text-align: center; padding: 0 0.375rem; }
    .note-cell-inner { text-align: center; width: 100%; }
    .note-cell-inner img { display: block; width: 100%; max-width: 2.75rem; height: auto; aspect-ratio: 1; object-fit: cover; border-radius: 8px; margin: 0 auto; image-rendering: -webkit-optimize-contrast; image-rendering: crisp-edges; }
    .note-cell-inner .note-label { display: block; font-size: 10px; margin-top: 6px; min-height: 2.6em; color: #555; line-height: 1.2; word-break: normal; overflow-wrap: break-word; }
    .note-cell-inner .note-placeholder-icon { display: flex; align-items: center; justify-content: center; width: 100%; aspect-ratio: 1; background: #f0f0f0; border-radius: 8px; font-size: 1.2rem; color: #999; }
  </style>
</head>
<body>
  <div class="pyramid">
""" + s1 + "\n" + s2 + "\n" + s3 + """
  </div>
</body>
</html>"""
    path = perfume_dir / (nome_html if nome_html.endswith(".html") else f"{nome_html}.html")
    path.write_text(html_content, encoding="utf-8")
    return path


def processar_dados(
    nome_perfume: str,
    acordes: list[dict],
    topo: list[str],
    coracao: list[str],
    base: list[str],
    w_top: list[float],
    w_mid: list[float],
    w_base: list[float],
    out_dir: Path,
    notas_dir: Path,
    nome_piramide_html: str = "piramide_olfativa",
) -> None:
    """Gera imagens e HTML a partir dos dados (sem rede). nome_piramide_html = nome do arquivo da pirâmide (ex.: piramide_olfativa_fragella)."""
    nome_slug = slug(nome_perfume) or "perfume"
    perfume_dir = out_dir / nome_slug
    perfume_dir.mkdir(parents=True, exist_ok=True)

    if acordes:
        path_acordes = perfume_dir / "principais_acordes.png"
        img_acordes = build_acordes_image(acordes)
        img_acordes.save(path_acordes, "PNG")
        print(f"  Salvo: {path_acordes}")

    if topo or coracao or base:
        top_paths = resolve_notes_to_images(topo, notas_dir)
        mid_paths = resolve_notes_to_images(coracao, notas_dir)
        base_paths = resolve_notes_to_images(base, notas_dir)
        path_html_piramide = gerar_html_piramide_imagens_individuais(
            perfume_dir, topo, coracao, base, w_top, w_mid, w_base,
            top_paths, mid_paths, base_paths, notas_dir,
            nome_html=nome_piramide_html,
        )
        print(f"  Salvo: {path_html_piramide}")
        path_ref = escrever_referencia_pesos(perfume_dir, topo, coracao, base, w_top, w_mid, w_base)
        if path_ref:
            print(f"  Referência de pesos: {path_ref} (+ .txt)")

    if acordes:
        path_html = gerar_html_piramide(
            perfume_dir, nome_slug, acordes, [], [], [],
            True, False,
        )
        print(f"  Salvo: {path_html}")
    print(f"  → {perfume_dir}\n")


def processar_perfume(
    html: str,
    url_fallback: str | None,
    out_dir: Path,
    notas_dir: Path,
) -> None:
    """Extrai dados de um HTML, gera imagens (pirâmide dinâmica com pesos) e HTML."""
    soup = BeautifulSoup(html, "html.parser")
    nome_perfume = "perfume"
    h1 = soup.find("h1")
    if h1:
        nome_perfume = slug((h1.get_text() or "").strip()) or nome_perfume
    if not nome_perfume or "fragrantica" in nome_perfume or "www" in nome_perfume:
        if url_fallback:
            m = re.search(r"/perfume/[^/]+/([^/]+)-\d+\.html", url_fallback)
            if m:
                nome_perfume = slug(m.group(1).replace("-", " "))
    acordes = extrair_acordes(soup)
    nomes_piramide, pesos_piramide = extrair_piramide_com_pesos(soup)
    topo = nomes_piramide.get("topo") or []
    coracao = nomes_piramide.get("coracao") or []
    base = nomes_piramide.get("base") or []
    w_top = pesos_piramide.get("topo") or []
    w_mid = pesos_piramide.get("coracao") or []
    w_base = pesos_piramide.get("base") or []
    processar_dados(
        nome_perfume, acordes, topo, coracao, base, w_top, w_mid, w_base,
        out_dir, notas_dir,
    )


def main():
    parser = argparse.ArgumentParser(
        description="Gera pirâmide olfativa dinâmica usando suas notas em notas_imagens/."
    )
    parser.add_argument(
        "--nome", "-n",
        nargs="*",
        default=None,
        help='Nome do perfume (ex.: "Bleu de Chanel Eau de Parfum Chanel"). O script busca no Fragrantica e usa suas notas locais.',
    )
    parser.add_argument("--url", "-u", nargs="*", default=None, help="URL(s) da página do perfume (alternativa ao --nome)")
    parser.add_argument("--html", default=None, help="Arquivo .html da página (quando o site retorna CAPTCHA)")
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Modo teste: gera pirâmide com dados fixos, sem acessar o Fragrantica.",
    )
    parser.add_argument("--output", "-o", default=None, help="Pasta de saída (padrão: piramides/piramide_imagens)")
    parser.add_argument(
        "--notas-dir",
        default=None,
        help="Pasta com as imagens das notas (padrão: projeto/notas_imagens)",
    )
    parser.add_argument(
        "--fragella", "-f",
        nargs="*",
        default=None,
        help="Usa API Fragella para pegar as notas (topo/coração/base). Nome(s) do perfume. Requer --fragella-key ou FRAGELLA_API_KEY.",
    )
    parser.add_argument(
        "--fragella-key",
        default=None,
        help="API key da Fragella (ou env FRAGELLA_API_KEY ou server/.env em perfume-troca-clube).",
    )
    args = parser.parse_args()

    out_dir = Path(args.output) if args.output else Path(__file__).resolve().parent / "piramide_imagens"
    use_fragella = args.fragella is not None and len(args.fragella) > 0
    notas_dir = Path(args.notas_dir) if args.notas_dir else _raiz / "notas_imagens"
    notas_dir = notas_dir.resolve()
    print(f"Notas (imagens locais): {notas_dir}")
    if not notas_dir.is_dir():
        print(f"Aviso: pasta não encontrada. Crie ou baixe as notas com download_notas.py.")

    # --fragella: nomes das notas da API Fragella → monta pirâmide (mesmo layout do HTML de referência) com imagens em notas_imagens
    if use_fragella:
        api_key = _load_fragella_api_key(args.fragella_key)
        if not api_key:
            print("Erro: use --fragella-key SUA_CHAVE ou defina FRAGELLA_API_KEY (ou coloque em perfume-troca-clube/server/.env).")
            return
        for nome in args.fragella:
            nome = nome.strip() if isinstance(nome, str) else ""
            if not nome:
                continue
            print(f"Buscando na Fragella: «{nome}»")
            try:
                data = fetch_fragella_olfativo(api_key, nome)
            except requests.RequestException as e:
                print(f"  Erro de rede: {e}")
                continue
            except ValueError as e:
                print(f"  {e}")
                continue
            topo = data["topo"]
            coracao = data["coracao"]
            base = data["base"]
            print(f"  → {data['nome']}: topo={len(topo)}, coração={len(coracao)}, base={len(base)}")
            if not topo and not coracao and not base:
                print("  Nenhuma nota retornada.")
                continue
            w_top = _pesos_heuristicos(len(topo))
            w_mid = _pesos_heuristicos(len(coracao))
            w_base = _pesos_heuristicos(len(base))
            processar_dados(
                data["nome"], [], topo, coracao, base, w_top, w_mid, w_base,
                out_dir, notas_dir,
                nome_piramide_html="piramide_olfativa_fragella",
            )
        return

    # --demo: zero rede, só gera com dados de exemplo
    if args.demo:
        print("Modo demo (sem acessar Fragrantica).")
        processar_dados(
            DEMO_NOME, DEMO_ACORDES,
            DEMO_TOPO, DEMO_CORACAO, DEMO_BASE,
            DEMO_PESOS_TOPO, DEMO_PESOS_MID, DEMO_PESOS_BASE,
            out_dir, notas_dir,
        )
        return

    # Montar lista de fontes: (html, url_para_nome)
    fontes = []
    if args.nome:
        for nome in args.nome:
            nome = nome.strip() if isinstance(nome, str) else ""
            if not nome:
                continue
            print(f"Buscando no Fragrantica: «{nome}»")
            url = buscar_url_por_nome(nome)
            if not url:
                print(f"  Nenhum resultado para «{nome}». Tente --url ou --html.")
                continue
            print(f"  → {url}")
            html = get_html(url, None)
            if html:
                fontes.append((html, url))
            else:
                print(f"  Não foi possível baixar a página (CAPTCHA?). Salve como .html e use --html.")
    if args.html:
        path_html = Path(args.html)
        if not path_html.is_file():
            # Rodando de dentro de piramides/ com --html piramides/arquivo.html não acha; tenta pelo nome
            path_html = Path(__file__).resolve().parent / path_html.name
        if path_html.is_file():
            fontes.append((path_html.read_text(encoding="utf-8", errors="replace"), None))
        else:
            print(f"Aviso: arquivo não encontrado: {args.html} (tentou também {path_html})")
    for url in args.url or []:
        html = get_html(url, None)
        if html:
            fontes.append((html, url))
    if not fontes and not args.nome and not args.url and not args.html:
        print("Usando URL de exemplo. Passe --nome \"Nome do perfume\" ou --url ...")
        html = get_html(URL_EXEMPLO, None)
        if html:
            fontes.append((html, URL_EXEMPLO))
    if not fontes:
        print("Nenhum HTML obtido. Use --nome \"Nome do perfume\" ou --url <url> ou --html arquivo.html")
        return

    for i, (html, url) in enumerate(fontes):
        if len(fontes) > 1:
            print(f"[{i+1}/{len(fontes)}] Processando: {url or 'arquivo .html'}")
        processar_perfume(html, url, out_dir, notas_dir)

    if not fontes:
        return
    if "captcha" in html.lower() or "are you a robot" in html.lower():
        if not args.html:
            print("Se o site retornou CAPTCHA: salve a página (Ctrl+S) e use --html arquivo.html")


if __name__ == "__main__":
    main()
