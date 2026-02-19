#!/usr/bin/env python3
"""
Gera **imagens** da página do perfume no Fragrantica usando Selenium (screenshot):
1. Principais Acordes – screenshot da seção do gráfico de barras
2. Pirâmide Olfativa – screenshot da seção com as notas (topo, coração, base)

O gráfico de acordes é desenhado em HTML/CSS, então não existe uma <img>;
este script abre a página no Chrome e captura a região como imagem.

Por que o Chrome? O gráfico de acordes e a pirâmide são desenhados em HTML/CSS no site;
não existe uma URL de imagem para baixar. Só dá para obter a imagem renderizando a página
e tirando um screenshot da região (por isso Selenium + Chrome).

Requisito: Chrome instalado + pip install selenium

Se o site mostrar CAPTCHA, use em vez deste o script sem navegador (não dispara CAPTCHA):
  python piramides/gerar_imagens_sem_browser.py --url <mesma_url>

Uso:
  python screenshot_piramide.py
  python screenshot_piramide.py --url "https://www.fragrantica.com.br/perfume/Chanel/Bleu-de-Chanel-Eau-de-Parfum-25967.html" -o ./bleu_chanel
"""

import argparse
import re
import time
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


URL_EXEMPLO = "https://www.fragrantica.com.br/perfume/Chanel/Bleu-de-Chanel-Eau-de-Parfum-25967.html"


def slug(s: str) -> str:
    if not s:
        return "unknown"
    s = re.sub(r"[^\w\s-]", "", s.strip().lower())
    return re.sub(r"[-\s]+", "_", s)[:60]


def get_driver(headless: bool = True):
    opts = Options()
    if headless:
        opts.add_argument("--headless=new")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--window-size=1920,1080")
    opts.add_argument("--force-device-scale-factor=1")
    return webdriver.Chrome(options=opts)


def screenshot_element(driver, element, path: Path) -> bool:
    """Salva screenshot do elemento (ou da página inteira se element for None)."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        if element:
            element.screenshot(str(path))
        else:
            driver.save_screenshot(str(path))
        return True
    except Exception as e:
        print(f"  Erro ao salvar screenshot: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(description="Screenshot da pirâmide (Principais Acordes + Pirâmide Olfativa)")
    parser.add_argument("--url", "-u", default=URL_EXEMPLO, help="URL da página do perfume")
    parser.add_argument("--output", "-o", default=None, help="Pasta de saída (padrão: piramides/piramide_imagens)")
    parser.add_argument("--no-headless", action="store_true", help="Abrir janela do Chrome")
    args = parser.parse_args()
    out_dir = Path(args.output) if args.output else Path(__file__).resolve().parent / "piramide_imagens"

    print("Abrindo Chrome...")
    driver = get_driver(headless=not args.no_headless)

    try:
        driver.get(args.url)
        # Esperar o body e depois a seção de acordes (pode demorar se o site estiver lento)
        WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.TAG_NAME, "body")))
        try:
            WebDriverWait(driver, 25).until(
                EC.presence_of_element_located((By.XPATH, "//*[contains(., 'Principais Acordes') or contains(., 'Pirâmide do perfume')]"))
            )
        except Exception:
            pass  # segue mesmo se não achar; pode ser bloqueio ou página diferente
        time.sleep(2)
        # Rolagem para forçar lazy load (pirâmide pode estar mais abaixo)
        try:
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight / 2);")
            time.sleep(1)
        except Exception:
            pass

        # Nome do perfume: h1 ou, se falhar, extrair da URL (ex: .../Chanel/Bleu-de-Chanel-Eau-de-Parfum-25967.html)
        nome_perfume = "perfume"
        try:
            h1 = driver.find_element(By.TAG_NAME, "h1")
            nome_perfume = slug((h1.text or "").strip()) or nome_perfume
        except Exception:
            pass
        if not nome_perfume or len(nome_perfume) < 2 or "fragrantica" in nome_perfume or "www" in nome_perfume:
            m = re.search(r"/perfume/[^/]+/([^/]+)-\d+\.html", args.url)
            if m:
                nome_perfume = slug(m.group(1).replace("-", " "))
        perfume_dir = out_dir / nome_perfume
        perfume_dir.mkdir(parents=True, exist_ok=True)

        # 1) Principais Acordes – elemento que contém o título e as barras
        path_acordes = perfume_dir / "principais_acordes.png"
        try:
            el = driver.find_element(By.XPATH, "//*[contains(., 'Principais Acordes') or contains(., 'Principais acordes')]")
            container = el
            for _ in range(8):
                try:
                    container = container.find_element(By.XPATH, "..")
                except Exception:
                    break
                try:
                    links = container.find_elements(By.CSS_SELECTOR, 'a[href*="accords-search"]')
                    if len(links) >= 3:
                        break
                except Exception:
                    pass
            if screenshot_element(driver, container, path_acordes):
                print(f"Salvo: {path_acordes}")
            else:
                screenshot_element(driver, el, path_acordes)
                print(f"Salvo: {path_acordes}")
        except Exception as e:
            print(f"Seção Principais Acordes não encontrada: {e}")

        # 2) Pirâmide Olfativa – por links de notas (a seção tem vários a[href*="/notas/"].html)
        path_piramide = perfume_dir / "piramide_olfativa.png"
        path_full = perfume_dir / "pagina_inteira.png"
        saved = False
        try:
            note_links = driver.find_elements(By.CSS_SELECTOR, 'a[href*="/notas/"][href$=".html"]')
            # Filtrar: link de nota tem formato /notas/Nome-123.html (não perfume, não desenhista)
            note_links = [a for a in note_links if re.search(r"/notas/[^/]+-\d+\.html", a.get_attribute("href") or "")]
            if len(note_links) >= 5:
                # Subir do primeiro link até um ancestral que contenha vários (bloco da pirâmide)
                el = note_links[0]
                for _ in range(15):
                    try:
                        el = el.find_element(By.XPATH, "..")
                    except Exception:
                        break
                    children_notes = el.find_elements(By.CSS_SELECTOR, 'a[href*="/notas/"][href$=".html"]')
                    if len(children_notes) >= 8:
                        if screenshot_element(driver, el, path_piramide):
                            print(f"Salvo: {path_piramide}")
                            saved = True
                        break
        except Exception:
            pass
        if not saved:
            for xpath in [
                "//*[contains(., 'Notas de Topo') and contains(., 'Notas de Base')]",
                "//*[contains(., 'Notas de Topo')]",
                "//*[contains(., 'Top notes') and contains(., 'Base notes')]",
            ]:
                try:
                    el = driver.find_element(By.XPATH, xpath)
                    container = el
                    for _ in range(12):
                        try:
                            container = container.find_element(By.XPATH, "..")
                        except Exception:
                            break
                        if screenshot_element(driver, container, path_piramide):
                            print(f"Salvo: {path_piramide}")
                            saved = True
                            break
                    if saved:
                        break
                except Exception:
                    continue
        if not saved:
            # Fallback: screenshot da página inteira para você recortar ou inspecionar
            if screenshot_element(driver, None, path_full):
                print(f"Seção Pirâmide não encontrada. Salva página inteira em: {path_full}")
            else:
                print("Seção Pirâmide não encontrada.")

        print(f"\nImagens em: {perfume_dir}")
    finally:
        driver.quit()


if __name__ == "__main__":
    main()
