# Manual de vida Indonésia–Taiwan — site estático v1

Idiomas: [English](README.md) · [繁體中文](README.zh-Hant.md) · [Bahasa Indonesia](README.id.md) · [日本語](README.ja.md) · [Português (Brasil)](README.pt-BR.md)

Gerador estático só com a biblioteca padrão do Python 3. Sem dependências, sem chamadas de rede, e este README não publica nada.

```
indo-taiwan-handbook/
├── site.json                 configurações comuns e textos i18n em 5 idiomas
├── build.py                  gerador (build / --prod / new / next / check)
├── assets/                   style.css, calc.js (calculadora IDR->TWD; a taxa é digitada pelo leitor)
├── content/
│   ├── PLAN.md               plano de 30 páginas; coluna de status todo/done
│   └── <lang>/<category>/<slug>.md
│                             um arquivo por página por idioma
│                             lang = zh-Hant | en | id | ja | pt-BR
├── deploy-templates/         fluxo do GitHub Pages (modelo inativo)
└── public/                   saída da compilação (no gitignore, pode ser gerada de novo)
```

O idioma padrão é o chinês tradicional (`zh-Hant`). Essas páginas mantêm as URLs originais, por exemplo `/visa/visa-vs-kitas-vs-kitap/`. Os outros idiomas usam prefixo: `/en/`, `/id/`, `/ja/`, `/pt-BR/`. Cada página gerada tem um seletor de idioma.

## Incluir uma página nova por noite (rotina)

1. `python3 build.py next` -> imprime a próxima linha `todo` de `content/PLAN.md`.
2. `python3 build.py new --category <cat> --slug <slug> --title "<title>"` -> cria rascunhos nos 5 idiomas.
3. Pesquise com WebSearch/WebFetch. Prefira fontes oficiais (imigração, MOFA, Receita, diários oficiais) e depois fontes secundárias confiáveis.
   - Todo número precisa aparecer em uma fonte listada. Se duas fontes discordarem, mostre as duas e explique (veja a nota da taxa ITAP em `visa-vs-kitas-vs-kitap.md`).
   - Se algo não puder ser verificado, escreva o equivalente local de “não verificado” — nunca preencha a lacuna.
   - Escreva primeiro a página em chinês tradicional: conclusão primeiro, depois o detalhe. Em seguida traduza os mesmos fatos para en, id, ja e pt-BR.
4. Preencha o front matter em cada idioma: `description` (<=120 caracteres), `updated` (hoje), `affiliate:` (lista de chaves de `site.json`, separadas por vírgula, ou vazio) e `sources:` como `- título | url | data-de-leitura`. URLs e datas de leitura das fontes devem coincidir entre idiomas.
5. Edite `PLAN.md`: marque a linha como `done`.
6. `python3 build.py check` (falha se faltar fonte, campo inválido, `TODO` restante ou tradução ausente), depois `python3 build.py` e abra `public/index.html` para conferir. Abra também `/en/`, `/id/`, `/ja/` e `/pt-BR/`.
7. Publicação (somente depois que Rock aprovar a hospedagem): commit + push em `main`; o fluxo do Pages compila com `--prod`.

Subconjunto de Markdown aceito: `##`/`###`, parágrafos, listas `- `, tabelas `|`, caixas `> `, `**negrito**`, `[texto](https://url)` e `{{calc:idr-twd}}` para a calculadora.

## Como gerar de novo

```
python3 build.py check
python3 build.py
python3 build.py --prod
```

`check` valida cada pasta de idioma. `build` grava `public/` nos 5 idiomas. `--prod` oculta caixas de afiliado vazias.

## Espaços reservados de afiliado

`site.json -> affiliates` tem `klook`, `agoda`, `shopee`, `esim` com `url` vazio. Os rótulos são traduzidos em `site.json -> i18n.<lang>.affiliates`.
- Compilação de desenvolvimento: itens vazios aparecem como caixa vermelha tracejada **[AFFILIATE PLACEHOLDER]** para mostrar o lugar.
- Compilação `--prod`: itens vazios somem; os preenchidos aparecem com `rel="sponsored"` e uma linha de divulgação. O rodapé já traz a divulgação geral.
- Nada foi cadastrado. Rock precisa se inscrever (Shopee Affiliate, Klook, Agoda Partners) e colar os links de rastreio. A Shopee não paga algumas categorias (e-tickets, celulares etc.) — veja a central de ajuda do vendedor Shopee.

## Hospedagem — veja o relatório; versão curta

Recomendado: GitHub Pages (grátis para repositório público). Passos:
1. Rock autoriza criar um repositório público (nome, por exemplo, `indo-taiwan-handbook`).
2. Crie o repositório e envie esta pasta (a pasta `public/` está no gitignore; o CI compila).
3. Copie `deploy-templates/github-pages.yml` para `.github/workflows/pages.yml`.
4. Repo Settings -> Pages -> Source = GitHub Actions.
5. Se o endereço for `https://<user>.github.io/<repo>/`, defina `"base_path": "/<repo>"` e `"site_url": "https://<user>.github.io"` em `site.json`. (Repositório de site de usuário `<user>.github.io` ou domínio próprio: base_path permanece `""`.)
6. Faça o push; o site fica no URL do Pages.
