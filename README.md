# Indonesia–Taiwan Living Handbook — static site v1

Languages: [English](README.md) · [繁體中文](README.zh-Hant.md) · [Bahasa Indonesia](README.id.md) · [日本語](README.ja.md) · [Português (Brasil)](README.pt-BR.md)

Python-3-stdlib static generator. No dependencies, no network calls, nothing deployed by this README.

```
indo-taiwan-handbook/
├── site.json                 shared settings plus i18n copy for 5 languages
├── build.py                  generator (build / --prod / new / next / check)
├── assets/                   style.css, calc.js (IDR->TWD calculator; user types the rate)
├── content/
│   ├── PLAN.md               30-page plan; status column todo/done
│   └── <lang>/<category>/<slug>.md
│                             one file per page per language
│                             lang = zh-Hant | en | id | ja | pt-BR
├── deploy-templates/         GitHub Pages workflow (inactive template)
└── public/                   build output (git-ignored, rebuildable)
```

Default language is Traditional Chinese (`zh-Hant`). Those pages keep the original URLs, for example `/visa/visa-vs-kitas-vs-kitap/`. Other languages use a prefix: `/en/`, `/id/`, `/ja/`, `/pt-BR/`. Every generated page has a language switcher.

## Add one new page per night (routine recipe)

1. `python3 build.py next` -> prints the next `todo` row of `content/PLAN.md`.
2. `python3 build.py new --category <cat> --slug <slug> --title "<title>"` -> creates stubs in all 5 languages.
3. Research with WebSearch/WebFetch. Prefer official sources (immigration, MOFA, tax office, government gazettes), then reputable secondary ones.
   - Every number must appear in a listed source. If two sources disagree, show both and say so (see the ITAP fee note in `visa-vs-kitas-vs-kitap.md`).
   - If something cannot be verified, write the local equivalent of “unverified” — never fill the gap.
   - Write the Traditional Chinese page first: answer first (結論), then detail. Then translate the same facts into en, id, ja, and pt-BR.
4. Fill the front matter in every language: `description` (<=120 chars), `updated` (today), `affiliate:` (comma list of keys from `site.json`, or empty), and `sources:` as `- title | url | read-date`. Source URLs and read dates must match across languages.
5. Edit `PLAN.md`: set the row to `done`.
6. `python3 build.py check` (fails on missing sources, bad fields, leftover `TODO`, or a missing translation), then `python3 build.py` and open `public/index.html` to eyeball it. Also open `/en/`, `/id/`, `/ja/`, and `/pt-BR/`.
7. Publish step (only after Rock approved hosting): commit + push to `main`; the Pages workflow builds with `--prod`.

Markdown subset supported: `##`/`###`, paragraphs, `- ` lists, `|` tables, `> ` callouts, `**bold**`, `[text](https://url)`, and `{{calc:idr-twd}}` for the calculator.

## How to regenerate

```
python3 build.py check
python3 build.py
python3 build.py --prod
```

`check` validates every language folder. `build` writes `public/` for all 5 languages. `--prod` hides empty affiliate placeholders.

## Affiliate placeholders

`site.json -> affiliates` has `klook`, `agoda`, `shopee`, `esim` with empty `url`. Labels are translated in `site.json -> i18n.<lang>.affiliates`.
- Dev build: empty ones render as a dashed red **[AFFILIATE PLACEHOLDER]** box so you can see where they go.
- `--prod` build: empty ones are hidden; filled ones render with `rel="sponsored"` and a disclosure line. The footer already carries a general disclosure.
- Nothing is signed up. Rock must apply himself (Shopee Affiliate, Klook, Agoda Partners) and paste the tracking links. Note Shopee does not pay on some categories (e-tickets, phones, etc.) — see the Shopee seller help centre.

## Hosting — see report; short version

Recommended: GitHub Pages (free for public repos). Steps:
1. Rock OKs creating a public repo (name e.g. `indo-taiwan-handbook`).
2. Create repo, push this folder (the `public/` folder is git-ignored; CI builds it).
3. Copy `deploy-templates/github-pages.yml` to `.github/workflows/pages.yml`.
4. Repo Settings -> Pages -> Source = GitHub Actions.
5. If served at `https://<user>.github.io/<repo>/`, set `"base_path": "/<repo>"` and `"site_url": "https://<user>.github.io"` in `site.json`. (User-site repo `<user>.github.io` or a custom domain: base_path stays `""`.)
6. Push; the site goes live at the Pages URL.
