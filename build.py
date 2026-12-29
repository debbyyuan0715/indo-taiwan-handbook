#!/usr/bin/env python3
"""Tiny static-site generator (Python 3 stdlib only).

  python3 build.py                 build the site into ./public (placeholders visible)
  python3 build.py --prod          build for publishing (hides empty affiliate placeholders)
  python3 build.py new --category visa --slug my-slug --title "標題"   create page stubs in every language
  python3 build.py next            print the next 'todo' row of content/PLAN.md
  python3 build.py check           validate all pages (sources, fields) without writing

Pages live in content/<lang>/<category>/<slug>.md  (front matter + Markdown subset).
Default language zh-Hant keeps the original URLs; other languages use /<lang>/ prefixes.
"""
import html, json, re, shutil, sys, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "public"
SITE = json.loads((ROOT / "site.json").read_text(encoding="utf-8"))
REQUIRED = ["title", "slug", "category", "description", "updated"]
LANGS = SITE["langs"]
DEFAULT_LANG = SITE["default_lang"]
HANDBOOK_ROOT = SITE["site_url"] + SITE["base_path"]


def i18n(lang):
    return SITE["i18n"][lang]


def lang_prefix(lang):
    return "" if lang == DEFAULT_LANG else lang + "/"


def parse_page(path):
    raw = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", raw, re.S)
    if not m:
        raise ValueError(f"{path}: missing front matter")
    meta, sources, in_src = {}, [], False
    for line in m.group(1).splitlines():
        if line.startswith("sources:"):
            in_src = True
            continue
        if in_src and line.strip().startswith("- "):
            parts = [p.strip() for p in line.strip()[2:].split("|")]
            sources.append({"title": parts[0], "url": parts[1] if len(parts) > 1 else "",
                            "read": parts[2] if len(parts) > 2 else ""})
            continue
        in_src = False
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    meta["sources"] = sources
    meta["body"] = m.group(2)
    meta["path"] = path
    return meta


def localize_handbook_url(url, lang):
    if not url.startswith(HANDBOOK_ROOT):
        return url
    rest = url[len(HANDBOOK_ROOT):]
    if rest.startswith("/"):
        rest = rest[1:]
    for other in LANGS:
        if other == DEFAULT_LANG:
            continue
        prefix = other + "/"
        if rest == other or rest.startswith(prefix):
            rest = rest[len(other):].lstrip("/")
            break
    prefix = lang_prefix(lang)
    return HANDBOOK_ROOT + "/" + prefix + rest


def local_handbook_href(url, lang):
    localized = localize_handbook_url(url, lang)
    if not localized.startswith(HANDBOOK_ROOT):
        return localized, False
    rest = localized[len(HANDBOOK_ROOT):]
    if not rest.startswith("/"):
        rest = "/" + rest
    return SITE["base_path"] + rest, True


def inline(t, lang):
    t = html.escape(t, quote=False)
    def _a(m):
        href_url, internal = local_handbook_href(m.group(2), lang)
        rel = "noopener" if internal else "noopener nofollow"
        return f'<a href="{href_url}" rel="{rel}">{m.group(1)}</a>'
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", _a, t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    return t


def md(body, lang):
    ui = i18n(lang)["ui"]
    out, lines, i = [], body.strip().split("\n"), 0
    while i < len(lines):
        ln = lines[i]
        if not ln.strip():
            i += 1
        elif ln.startswith("{{calc:idr-twd}}"):
            out.append(
                f'<div class="calc" data-calc="idr-twd" data-empty="{html.escape(ui["calc_empty"])}">'
                f'<b>{html.escape(ui["calc_title"])}</b>'
                f'<label>{html.escape(ui["calc_amount"])}</label>'
                f'<input name="idr" inputmode="numeric" placeholder="{html.escape(ui["calc_amount_ph"])}">'
                f'<label>{html.escape(ui["calc_rate"])}</label>'
                f'<input name="rate" inputmode="decimal" placeholder="{html.escape(ui["calc_rate_ph"])}">'
                f'<output>{html.escape(ui["calc_empty"])}</output></div>')
            i += 1
        elif ln.startswith("### "):
            out.append(f"<h3>{inline(ln[4:], lang)}</h3>"); i += 1
        elif ln.startswith("## "):
            out.append(f"<h2>{inline(ln[3:], lang)}</h2>"); i += 1
        elif ln.startswith("> "):
            buf = []
            while i < len(lines) and lines[i].startswith("> "):
                buf.append(f"<p>{inline(lines[i][2:], lang)}</p>"); i += 1
            out.append("<blockquote>" + "".join(buf) + "</blockquote>")
        elif ln.startswith("- "):
            buf = []
            while i < len(lines) and lines[i].startswith("- "):
                buf.append(f"<li>{inline(lines[i][2:], lang)}</li>"); i += 1
            out.append("<ul>" + "".join(buf) + "</ul>")
        elif re.match(r"\d+\. ", ln):
            buf = []
            while i < len(lines) and re.match(r"\d+\. ", lines[i]):
                buf.append(f"<li>{inline(re.sub(r'^\d+\. ', '', lines[i]), lang)}</li>"); i += 1
            out.append("<ol>" + "".join(buf) + "</ol>")
        elif ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")]); i += 1
            head, body_rows = rows[0], [r for r in rows[2:]]
            t = "<div class='tablewrap'><table><thead><tr>" + "".join(f"<th>{inline(c, lang)}</th>" for c in head) + "</tr></thead><tbody>"
            for r in body_rows:
                t += "<tr>" + "".join(f"<td>{inline(c, lang)}</td>" for c in r) + "</tr>"
            out.append(t + "</tbody></table></div>")
        else:
            buf = []
            while i < len(lines) and lines[i].strip() and not re.match(r"(#{2,3} |> |- |\d+\. |\||\{\{)", lines[i]):
                buf.append(lines[i]); i += 1
            out.append(f"<p>{inline(' '.join(buf), lang)}</p>")
    return "\n".join(out)


def href(p, lang=None, localize=True):
    prefix = lang_prefix(lang) if localize and lang else ""
    path = prefix + p.lstrip("/")
    return SITE["base_path"] + "/" + path


def ga_snippet():
    gid = SITE.get("ga_measurement_id", "").strip()
    if not gid:
        return ""
    return (
        f'<script async src="https://www.googletagmanager.com/gtag/js?id={gid}"></script>\n'
        "<script>\n"
        "window.dataLayer = window.dataLayer || [];\n"
        "function gtag(){dataLayer.push(arguments);}\n"
        "gtag('js', new Date());\n"
        f"gtag('config', '{gid}');\n"
        "</script>\n"
    )


def abs_url(p, lang):
    return SITE["site_url"] + href(p, lang)


def jsonld(data):
    return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False).replace("</", "<\\/") + "</script>\n"


def breadcrumbs(items, lang):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": n + 1, "name": name, "item": abs_url(path, lang)}
        for n, (name, path) in enumerate(items)]}


def hreflang_tags(path):
    tags = []
    for lang in LANGS:
        tags.append(f'<link rel="alternate" hreflang="{i18n(lang)["html_lang"]}" href="{SITE["site_url"]}{href(path, lang)}">')
    tags.append(f'<link rel="alternate" hreflang="x-default" href="{SITE["site_url"]}{href(path, DEFAULT_LANG)}">')
    return "\n".join(tags) + "\n"


def lang_switcher(lang, path):
    ui = i18n(lang)["ui"]
    links = []
    for other in LANGS:
        current = ' aria-current="page"' if other == lang else ""
        links.append(
            f'<a href="{href(path, other)}" hreflang="{i18n(other)["html_lang"]}" lang="{i18n(other)["html_lang"]}"{current}>'
            f'{html.escape(i18n(other)["native_name"])}</a>')
    return f'<nav class="langs" aria-label="{html.escape(ui["lang_nav"])}">{"".join(links)}</nav>'


def layout(title, desc, body, canonical_path, lang, ld=None, noindex=False):
    pack = i18n(lang)
    ui = pack["ui"]
    name = html.escape(pack["name"])
    used = USED_CATS.get(lang, set())
    nav = "".join(
        f'<a href="{href("c/"+k+"/", lang)}">{html.escape(v["name"])}</a>'
        for k, v in pack["categories"].items() if k in used)
    return f"""<!doctype html>
<html lang="{pack['html_lang']}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
{ga_snippet()}<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{SITE['site_url']}{href(canonical_path, lang)}">
{hreflang_tags(canonical_path)}<link rel="stylesheet" href="{href('assets/style.css', localize=False)}">
{'<meta name="robots" content="noindex">' + chr(10) if noindex else ''}{''.join(jsonld(d) for d in (ld or []))}
</head><body>
<header class="site"><div class="wrap"><a class="brand" href="{href('', lang)}">{name}</a>{lang_switcher(lang, canonical_path if canonical_path != "404.html" else "")}<nav class="top">{nav}</nav></div></header>
<main class="wrap">{body}</main>
<footer class="site"><div class="wrap">
<p>{ui["footer_disclaimer"]}</p>
<p>{html.escape(ui["footer_affiliate"])}</p>
</div></footer>
<script src="{href('assets/calc.js', localize=False)}" defer></script>
</body></html>"""


def affil_box(keys, prod, lang):
    ui = i18n(lang)["ui"]
    labels = i18n(lang).get("affiliates", {})
    out = []
    for k in [x.strip() for x in keys.split(",") if x.strip()]:
        a = SITE["affiliates"].get(k)
        if not a:
            continue
        label = labels.get(k, k)
        if a["url"]:
            out.append(f'<div class="affil"><b>{html.escape(label)}</b>：<a href="{html.escape(a["url"])}" rel="sponsored noopener">{html.escape(ui["affil_go"])}</a>'
                       f'<small>{html.escape(ui["affil_commission"])}</small></div>')
        elif not prod and SITE.get("show_placeholders"):
            out.append(f'<div class="affil placeholder"><b>[AFFILIATE PLACEHOLDER: {k}]</b> {html.escape(label)}'
                       f'<small>{html.escape(a["note"])}{html.escape(ui["affil_placeholder_hide"])}</small></div>')
    return "".join(out)


def load_pages():
    pages = []
    for lang in LANGS:
        for p in sorted((ROOT / "content" / lang).glob("*/*.md")):
            meta = parse_page(p)
            meta["lang"] = lang
            pages.append(meta)
    return pages


def validate(pages):
    errs, slugs = [], {lang: set() for lang in LANGS}
    by_lang = {lang: [] for lang in LANGS}
    for pg in pages:
        lang = pg.get("lang")
        if lang not in LANGS:
            errs.append(f"{pg['path']}: unknown language folder")
            continue
        by_lang[lang].append(pg)
        loc = f"{lang}/{pg['path'].name}"
        for k in REQUIRED:
            if not pg.get(k):
                errs.append(f"{loc}: missing '{k}'")
        if pg.get("category") not in i18n(lang)["categories"]:
            errs.append(f"{loc}: unknown category {pg.get('category')}")
        if not pg["sources"]:
            errs.append(f"{loc}: no sources (every page needs at least one)")
        for s in pg["sources"]:
            if not s["url"].startswith("http") or not s["read"]:
                errs.append(f"{loc}: source needs 'title | url | read-date': {s['title']}")
        if "TODO" in pg["body"] or "TODO" in pg.get("description", ""):
            errs.append(f"{loc}: still contains TODO")
        if pg.get("slug") in slugs[lang]:
            errs.append(f"{lang}: duplicate slug {pg.get('slug')}")
        slugs[lang].add(pg.get("slug"))
        expected = ROOT / "content" / lang / pg.get("category", "") / f"{pg.get('slug', '')}.md"
        if pg["path"] != expected:
            errs.append(f"{loc}: path should be content/{lang}/<category>/<slug>.md")
    default_slugs = slugs[DEFAULT_LANG]
    if not default_slugs:
        errs.append(f"{DEFAULT_LANG}: no pages found")
    for lang in LANGS:
        missing = default_slugs - slugs[lang]
        extra = slugs[lang] - default_slugs
        for slug in sorted(missing):
            errs.append(f"{lang}: missing translation for {slug}")
        for slug in sorted(extra):
            errs.append(f"{lang}: extra slug not in {DEFAULT_LANG}: {slug}")
        default_by_slug = {p.get("slug"): p for p in by_lang[DEFAULT_LANG]}
        for pg in by_lang[lang]:
            src = default_by_slug.get(pg.get("slug"))
            if not src:
                continue
            if pg.get("category") != src.get("category"):
                errs.append(f"{lang}/{pg.get('slug')}: category must match {DEFAULT_LANG}")
            src_urls = [s["url"] for s in src["sources"]]
            urls = [s["url"] for s in pg["sources"]]
            if urls != src_urls:
                errs.append(f"{lang}/{pg.get('slug')}: source URLs must match {DEFAULT_LANG}")
    return errs


def pages_for(pages, lang):
    return [p for p in pages if p["lang"] == lang]


def out_dir(lang, *parts):
    d = OUT / lang_prefix(lang).rstrip("/") if lang != DEFAULT_LANG else OUT
    for part in parts:
        d = d / part
    return d


def build(prod=False):
    global USED_CATS
    pages = load_pages()
    errs = validate(pages)
    if errs:
        print("VALIDATION FAILED:\n  " + "\n  ".join(errs)); sys.exit(1)
    USED_CATS = {}
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "assets").mkdir(parents=True)
    for f in (ROOT / "assets").iterdir():
        shutil.copy(f, OUT / "assets" / f.name)

    sitemap_entries = []

    for lang in LANGS:
        pack = i18n(lang)
        ui = pack["ui"]
        lang_pages = pages_for(pages, lang)
        lang_pages.sort(key=lambda p: (p["updated"], p["slug"]), reverse=True)
        USED_CATS[lang] = {p["category"] for p in lang_pages}

        def li(p, lang=lang):
            return (f'<li><a href="{href(p["category"]+"/"+p["slug"]+"/", lang)}">{html.escape(p["title"])}</a>'
                    f'<small>{html.escape(p["description"])}</small></li>')

        for pg in lang_pages:
            cat = pack["categories"][pg["category"]]
            related = [x for x in lang_pages if x["category"] == pg["category"] and x["slug"] != pg["slug"]][:5]
            rel = (f"<h2 class='sec'>{html.escape(ui['related'])}</h2><ul class='plain'>" + "".join(li(x) for x in related) + "</ul>") if related else ""
            src = "".join(
                f'<li><a href="{html.escape(s["url"])}" rel="noopener nofollow">{html.escape(s["title"])}</a> ({html.escape(ui["read"])}{html.escape(s["read"])})</li>'
                for s in pg["sources"])
            body = (f'<div class="crumb"><a href="{href("", lang)}">{html.escape(ui["home"])}</a> › '
                    f'<a href="{href("c/"+pg["category"]+"/", lang)}">{html.escape(cat["name"])}</a></div>'
                    f'<article><h1>{html.escape(pg["title"])}</h1><div class="meta">{html.escape(ui["updated"])}{html.escape(pg["updated"])}</div>'
                    f'{md(pg["body"], lang)}{affil_box(pg.get("affiliate", ""), prod, lang)}'
                    f'<section class="sources"><h2>{html.escape(ui["sources"])}</h2><ol>{src}</ol></section></article>{rel}')
            d = out_dir(lang, pg["category"], pg["slug"])
            d.mkdir(parents=True, exist_ok=True)
            apath = f'{pg["category"]}/{pg["slug"]}/'
            article_ld = {"@context": "https://schema.org", "@type": "Article", "headline": pg["title"],
                          "description": pg["description"], "inLanguage": pack["html_lang"],
                          "dateModified": pg["updated"], "datePublished": pg.get("published", pg["updated"]),
                          "mainEntityOfPage": abs_url(apath, lang),
                          "author": {"@type": "Organization", "name": pack["name"], "url": abs_url("", lang)},
                          "publisher": {"@type": "Organization", "name": pack["name"], "url": abs_url("", lang)}}
            crumb_ld = breadcrumbs([(ui["home"], ""), (cat["name"], "c/" + pg["category"] + "/"), (pg["title"], apath)], lang)
            (d / "index.html").write_text(layout(f'{pg["title"]}｜{pack["name"]}', pg["description"], body, apath, lang, ld=[article_ld, crumb_ld]), encoding="utf-8")

        for k, v in pack["categories"].items():
            if k not in USED_CATS[lang]:
                continue
            items = "".join(li(p) for p in lang_pages if p["category"] == k)
            intro = "".join(f"<p>{inline(par, lang)}</p>" for par in v.get("intro", []) if par.strip())
            guide = f'<section class="catintro">{intro}</section>' if intro else ""
            others = "".join(f'<li><a href="{href("c/" + kk + "/", lang)}">{html.escape(vv["name"])}</a></li>'
                             for kk, vv in pack["categories"].items() if kk in USED_CATS[lang] and kk != k)
            other_html = f'<h2 class="sec">{html.escape(ui["other_categories"])}</h2><ul class="plain">{others}</ul>' if others else ""
            body = (f'<div class="crumb"><a href="{href("", lang)}">{html.escape(ui["home"])}</a> › {html.escape(v["name"])}</div>'
                    f'<div class="hero"><h1>{html.escape(v["name"])}</h1><p>{html.escape(v["desc"])}</p></div>'
                    f'{guide}<h2 class="sec">{html.escape(ui["in_category"])}</h2><ul class="plain">{items}</ul>{other_html}')
            d = out_dir(lang, "c", k)
            d.mkdir(parents=True, exist_ok=True)
            crumb_ld = breadcrumbs([(ui["home"], ""), (v["name"], f"c/{k}/")], lang)
            (d / "index.html").write_text(layout(f'{v["name"]}｜{pack["name"]}', v.get("meta", v["desc"]), body, f"c/{k}/", lang, ld=[crumb_ld]), encoding="utf-8")

        cards = "".join(
            f'<a class="card" href="{href("c/"+k+"/", lang)}"><b>{html.escape(v["name"])}</b><span>{html.escape(v["desc"])}</span></a>'
            for k, v in pack["categories"].items() if k in USED_CATS[lang])
        latest = "".join(li(p) for p in lang_pages[:8])
        home_intro = "".join(f"<p>{inline(par, lang)}</p>" for par in pack.get("home_intro", []))
        home_intro = f'<section class="homeintro">{home_intro}</section>' if home_intro else ""
        body = (f'<div class="hero"><h1>{html.escape(pack["name"])}</h1><p>{html.escape(pack["tagline"])}</p></div>'
                f'{home_intro}<h2 class="sec">{html.escape(ui["topics"])}</h2><div class="grid">{cards}</div>'
                f'<h2 class="sec">{html.escape(ui["latest"])}</h2><ul class="plain">{latest}</ul>')
        site_ld = {"@context": "https://schema.org", "@type": "WebSite", "name": pack["name"],
                   "url": abs_url("", lang), "description": pack.get("home_description", pack["tagline"]), "inLanguage": pack["html_lang"]}
        home_dir = out_dir(lang)
        home_dir.mkdir(parents=True, exist_ok=True)
        (home_dir / "index.html").write_text(layout(pack.get("home_title", pack["name"]), pack.get("home_description", pack["tagline"]), body, "", lang, ld=[site_ld]), encoding="utf-8")
        not_found = (f'<div class="hero"><h1>{html.escape(ui["not_found_heading"])}</h1>'
                     f'<p><a href="{href("", lang)}">{html.escape(ui["back_home"])}</a></p></div>')
        (home_dir / "404.html").write_text(layout(ui["not_found_title"], ui["not_found_title"], not_found, "404.html", lang, noindex=True), encoding="utf-8")

        sitemap_entries.append((lang, "", max(p["updated"] for p in lang_pages)))
        for k in pack["categories"]:
            if k not in USED_CATS[lang]:
                continue
            sitemap_entries.append((lang, f"c/{k}/", max(p["updated"] for p in lang_pages if p["category"] == k)))
        sitemap_entries += [(lang, f'{p["category"]}/{p["slug"]}/', p["updated"]) for p in lang_pages]

    (OUT / "404.html").write_text((OUT / "404.html").read_text(encoding="utf-8"), encoding="utf-8")
    sm = "\n".join(
        f"  <url><loc>{SITE['site_url']}{href(u, lang)}</loc><lastmod>{lm}</lastmod></url>"
        for lang, u, lm in sitemap_entries)
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f'{sm}\n'
        '</urlset>\n', encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE['site_url']}{href('sitemap.xml', localize=False)}\n", encoding="utf-8")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    print(f"built {len(pages)} pages across {len(LANGS)} languages -> {OUT}  ({'prod' if prod else 'dev, placeholders visible'})")


def new_page(argv):
    a = dict(zip(argv[::2], argv[1::2]))
    cat, slug, title = a.get("--category"), a.get("--slug"), a.get("--title")
    cats = i18n(DEFAULT_LANG)["categories"]
    if not (cat and slug and title) or cat not in cats:
        sys.exit("usage: build.py new --category <%s> --slug <slug> --title <title>" % "|".join(cats))
    created = []
    today = datetime.date.today().isoformat()
    for lang in LANGS:
        p = ROOT / "content" / lang / cat / f"{slug}.md"
        if p.exists():
            sys.exit(f"exists: {p}")
        p.parent.mkdir(parents=True, exist_ok=True)
        page_title = title if lang == DEFAULT_LANG else f"TODO translate title ({lang})"
        desc = ("TODO 一句話說明這頁能解決什麼問題（120 字內）" if lang == DEFAULT_LANG
                else f"TODO one-sentence description ({lang})")
        body = ("TODO 先給結論（2-3 句），再展開細節。每個數字都要能在來源中找到。\n\n## TODO 小標題\n"
                if lang == DEFAULT_LANG else
                "TODO conclusion first (2-3 sentences), then detail. Every number must appear in a listed source.\n\n## TODO heading\n")
        p.write_text(f"""---
title: {page_title}
slug: {slug}
category: {cat}
description: {desc}
updated: {today}
affiliate:
sources:
  - TODO 來源名稱 | https://example.com | {today}
---
{body}""", encoding="utf-8")
        created.append(str(p))
    print("created:\n  " + "\n  ".join(created) + "\n(replace every TODO in every language; `build.py check` fails while TODO remains)")


def next_row():
    for ln in (ROOT / "content" / "PLAN.md").read_text(encoding="utf-8").splitlines():
        if ln.startswith("|") and "| todo" in ln:
            print(ln); return
    print("no todo rows left")


if __name__ == "__main__":
    USED_CATS = {}
    cmd = sys.argv[1] if len(sys.argv) > 1 else "build"
    if cmd == "new":
        new_page(sys.argv[2:])
    elif cmd == "next":
        next_row()
    elif cmd == "check":
        e = validate(load_pages()); print("OK" if not e else "\n".join(e)); sys.exit(1 if e else 0)
    else:
        build(prod="--prod" in sys.argv)
