# Notas de perfumes – Fragrantica

Scripts para baixar as imagens das **Notas de perfumes** do [Fragrantica](https://www.fragrantica.com.br/notas/), montar **pirâmides olfativas** (topo, coração, base) e gerar a imagem **Principais Acordes** com paleta de cores por nome de acorde.

---

## O que existe hoje

### Download das imagens das notas

Script em Python que usa **requests** e **BeautifulSoup** para baixar todas as imagens das notas da página principal do Fragrantica, sem usar navegador.

**Requisitos:** Python 3.10+, `requests`, `beautifulsoup4`

**Instalação:**

```bash
cd scrape-notas-flagrantica
python -m venv venv
source venv/bin/activate   # no Windows: venv\Scripts\activate
pip install -r requirements.txt
```

**Uso:**

```bash
# Baixar para a pasta padrão "notas_imagens"
python download_notas.py

# Escolher outra pasta de saída
python download_notas.py --output ./minhas_notas
```

| Opção | Descrição |
|-------|-----------|
| `-o`, `--output PASTA` | Pasta onde as imagens serão salvas (padrão: `notas_imagens`) |

Imagens que retornam 404 no servidor são puladas; no final o script informa quantas foram salvas e quais URLs não existem mais.

### Imagens maiores para a pirâmide (resolução)

- **`download_notas_hires.py`** – Tenta baixar as mesmas notas em URLs que poderiam ser de maior resolução no CDN (hdimg, etc.). Na prática o CDN não oferece versões maiores, então as imagens vêm do mesmo tamanho.
- **`upscale_notas.py`** **(Plano B)** – Faz upscale das imagens que você já tem (ex.: as de `notas_imagens/`) com redimensionamento de boa qualidade (LANCZOS) e salva em `notas_imagens_upscaled/`. Assim dá para usar na pirâmide sem ficar tão pixelado quando a nota tiver mais presença.

**Uso do upscale (Plano B):**

```bash
# 3x em cima de notas_imagens, saída em notas_imagens_upscaled
python upscale_notas.py

# Outra pasta de entrada/saída e fator 2x
python upscale_notas.py --input notas_imagens --output notas_grandes --scale 2
```

| Opção | Descrição |
|-------|-----------|
| `-i`, `--input PASTA` | Pasta com as imagens originais (padrão: `notas_imagens`) |
| `-o`, `--output PASTA` | Pasta de saída (padrão: `notas_imagens_upscaled`) |
| `-s`, `--scale N` | Fator de ampliação, ex: 3 = 3x (padrão: 3) |

**Requisito extra:** `Pillow` (já no `requirements.txt`).

### Pirâmide olfativa (imagens das notas)

Script que monta a **pirâmide olfativa** (topo, coração, base) em HTML, usando as imagens locais de `notas_imagens/`. Pode buscar as notas no **Fragrantica** (scraping) ou na **API Fragella**.

**Uso:**

```bash
# Buscar pelo nome do perfume na API Fragella (recomendado)
python piramides/gerar_imagens_sem_browser.py --fragella "Bleu de Chanel Eau de Parfum"

# Ou por URL do Fragrantica
python piramides/gerar_imagens_sem_browser.py --url "https://www.fragrantica.com.br/perfume/..."
```

A chave da API Fragella pode ser passada com `--fragella-key CHAVE`, ou definida em `FRAGELLA_API_KEY` (incluindo via `.env` do projeto perfume-troca-clube). O HTML é gerado numa pasta com o slug do perfume; saída Fragella não sobrescreve o HTML do Fragrantica. Ver `piramides/README_PIRAMIDE.md` para mais opções.

### Principais acordes e paleta de cores

O script **`gerar_acordes.py`** gera a imagem **"Principais Acordes"** (barras horizontais por nível: Dominant, Prominent, Moderate). A **paleta de cores é por nome do acorde**, não por perfume: um acorde como "cítrico" ou "âmbar" tem sempre a mesma cor em qualquer fragrância. A base está em `gerar_acordes.py` (dicionário `ACCORD_NAME_TO_RGB`).

**Uso:**

```bash
# Gerar PNG a partir de JSON
python gerar_acordes.py -i acordes.json -o acordes.png

# Exportar a paleta base para JSON (para uso no site ou outros projetos)
python gerar_acordes.py --export-paleta
```

O comando `--export-paleta` gera **`paleta_acordes.json`** na raiz do projeto: lista de `{ "nome": "cítrico", "hex": "#FFF35B" }`, etc. Assim você tem uma única fonte da verdade para a paleta em outros sistemas.

| Opção | Descrição |
|-------|-----------|
| `-i`, `--input ARQUIVO` | JSON com array de `{ "nome", "nivel" }` (ou stdin) |
| `-o`, `--output ARQUIVO` | PNG de saída |
| `--export-paleta` | Gera `paleta_acordes.json` e encerra |

---

## Roadmap / Próximos passos

Instruções do que ainda será implementado:

1. **Criar uma base com as notas**
   - Usar as imagens já baixadas em `notas_imagens/` (ou pasta configurável).
   - Montar uma base (ex.: JSON, SQLite ou arquivo de mapeamento) que relacione **nome da nota** (ou slug) ao **arquivo de imagem** correspondente, para uso na geração da pirâmide.

2. **Buscar perfume no Fragrantica pelo nome**
   - O usuário digita o **nome do perfume**.
   - O sistema busca esse perfume no Fragrantica (ex.: página de busca ou URL do perfume).
   - Extrair da página do perfume as **notas** (top, heart, base) organizadas na **pirâmide olfativa**.

3. **Montar a imagem da pirâmide olfativa**
   - A partir das notas retornadas pelo Fragrantica, montar uma **imagem** que represente a pirâmide olfativa.
   - Usar as imagens das notas da base local (uma por nota), dispostas de forma que reflita a pirâmide (ex.: topo / coração / base).
   - A disposição pode ser **aleatória** (random) dentro de cada camada, desde que respeite a estrutura da pirâmide.

Resumo do fluxo futuro: **nome do perfume** → busca no Fragrantica → **notas (pirâmide)** → **imagem gerada** com as fotos das notas da base local.
