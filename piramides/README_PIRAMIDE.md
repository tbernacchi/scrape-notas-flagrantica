# Pirâmide olfativa – resize e atributos das notas

## De onde vem o resize: backend ou frontend?

No Fragrantica (e na maioria dos sites que mostram a pirâmide):

- **Backend:** o servidor entrega **uma única URL de imagem por nota** (ex.: `fimgs.net/mdimg/sastojci/m.76.jpg`). Não há várias versões (pequena/média/grande) por nota; todas usam o prefixo `m.` (medium).
- **Frontend:** o **tamanho exibido** é controlado no **navegador** com **CSS** (`width`, `height` ou `transform: scale`). A mesma imagem é carregada e só é mostrada maior ou menor na tela.

Por isso “não perde resolução” no servidor: a imagem em si é a mesma; o que muda é o tamanho em pixels em que ela é **desenhada** na página. Quando a gente **amplia** essa miniatura (ex.: na nossa pirâmide gerada), aí sim aparece pixelada, porque estamos esticando poucos pixels.

## Como o site define qual nota fica maior ou menor?

No **Fragrantica** isso vem da **quantidade de votos dos usuários** por nota. O site já “seta” isso: mais votos = nota maior na pirâmide; menos votos = menor. A gente não inventa o número — só **extrai** do HTML.

No HTML do Fragrantica (ex.: [Bleu de Chanel Eau de Parfum](https://www.fragrantica.com.br/perfume/Chanel/Bleu-de-Chanel-Eau-de-Parfum-25967.html)) aparece assim:

1. **Tamanho da imagem:** cada `<img>` da nota tem **`style="width: Xrem;"`**. A nota com **mais votos** naquele nível tem o **maior X**; as outras são proporcionais. Ex.: Toranja 5rem, Limão 4.15rem, … Coentro 2.5rem.
2. **Opacidade do link:** o `<a>` tem **`style="opacity: Y;"`** (0–1). Mais votos → opacidade maior.

Ou seja: **votos dos usuários no Fragrantica** viram **width em rem** e **opacity** no front; a mesma URL de imagem é usada para todas, só o CSS muda.

O script `gerar_imagens_sem_browser.py` extrai esses valores quando você passa `--html` ou quando baixa a página: primeiro tenta `width: Xrem` na `<img>`, depois `opacity: Y` no `<a>`, e por fim `data-votes` / `data-percent` ou números em texto. Os valores são normalizados por seção (topo/coração/base) e usados como pesos na geração do PNG (célula maior = nota mais votada).

Outros sites podem usar:

- **Votos** ou **percentual** em atributos **`data-*`** (ex.: `data-votes="123"`, `data-percent="85"`)
- Um **span/div** ao lado do link com o número
- Valor vindo de **API/JavaScript**, não no HTML estático

## Script para inspecionar o HTML

Depois de salvar a página do perfume (Ctrl+S) como `.html`, rode:

```bash
python piramides/inspecionar_html_piramide.py --html perfume.html
```

Ou em JSON:

```bash
python piramides/inspecionar_html_piramide.py --html perfume.html --json
```

O script:

1. Acha cada link de nota da pirâmide (`/notas/Nome-123.html`).
2. Para cada um, procura no elemento e nos pais/irmãos: `data-*`, texto com números, etc.
3. Imprime o que encontrar (ex.: `data_votes`, `vizinho_numero`).

Se aparecer algo como `data-votes` ou um número ao lado da nota, dá para usar esse valor no `gerar_piramide.py` para desenhar cada célula com tamanho proporcional (mais votos = célula maior).

## Referência de pesos (imagens maiores/menores como no Fragrantica)

Os pesos são a **quantidade de votos por nota no site Fragrantica** — o site já define isso; o script só extrai do HTML e grava a referência.

Ao rodar `gerar_imagens_sem_browser.py` com `--html`, `--nome` ou `--url`, ele gera na pasta do perfume **`referencia_pesos.csv`** e **`referencia_pesos.txt`** com: secao, nota, peso (0.5–1.8), rem, **tamanho_sugerido** (pequeno | médio | grande). Use para criar imagens em 3 tamanhos (ex.: 32px, 48px, 64px) conforme os votos dos usuários ou para ver quais notas têm mais votos.

## Resumo

| O quê | Onde |
|-------|------|
| Resize (tamanho na tela) | **Frontend** (CSS no navegador) |
| URL da imagem | **Backend** (mesma para todas as notas, tipo `m.ID.jpg`) |
| Número que define “maior/menor” | Pode estar no HTML em `data-*` ou em span/div; use `inspecionar_html_piramide.py` para achar |
| Referência pesos (CSV/TXT) | Gerada por `gerar_imagens_sem_browser.py` em cada pasta de perfume |
