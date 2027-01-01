#!/usr/bin/env python3
"""Tiny static-site generator (Python 3 stdlib only).

  python3 build.py                 build the site into ./public (placeholders visible)
  python3 build.py --prod          build for publishing (hides empty affiliate placeholders)
  python3 build.py new --category visa --slug my-slug --title "標題"   create a page stub
  python3 build.py next            print the next 'todo' row of content/PLAN.md
  python3 build.py check           validate all pages (sources, fields) without writing

Pages live in content/<category>/<slug>.md  (front matter + Markdown subset).
"""
import html, json, re, shutil, sys, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "public"
SITE = json.loads((ROOT / "site.json").read_text(encoding="utf-8"))
REQUIRED = ["title", "slug", "category", "description", "updated"]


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


def inline(t):
    t = html.escape(t, quote=False)
    def _a(m):
        rel = "noopener" if m.group(2).startswith(SITE["site_url"] + SITE["base_path"]) else "noopener nofollow"
        return f'<a href="{m.group(2)}" rel="{rel}">{m.group(1)}</a>'
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", _a, t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    return t


def md(body):
    out, lines, i = [], body.strip().split("\n"), 0
    while i < len(lines):
        ln = lines[i]
        if not ln.strip():
            i += 1
        elif ln.startswith("{{calc:idr-twd}}"):
            out.append('<div class="calc" data-calc="idr-twd"><b>印尼盾換新台幣試算</b>'
                       '<label>金額（IDR）</label><input name="idr" inputmode="numeric" placeholder="例如 4011616">'
                       '<label>匯率（1 IDR = ? TWD，請自行填入當日牌告匯率）</label><input name="rate" inputmode="decimal" placeholder="例如 0.002">'
                       '<output>請輸入印尼盾金額與匯率</output></div>')
            i += 1
        elif ln.startswith("### "):
            out.append(f"<h3>{inline(ln[4:])}</h3>"); i += 1
        elif ln.startswith("## "):
            out.append(f"<h2>{inline(ln[3:])}</h2>"); i += 1
        elif ln.startswith("> "):
            buf = []
            while i < len(lines) and lines[i].startswith("> "):
                buf.append(f"<p>{inline(lines[i][2:])}</p>"); i += 1
            out.append("<blockquote>" + "".join(buf) + "</blockquote>")
        elif ln.startswith("- "):
            buf = []
            while i < len(lines) and lines[i].startswith("- "):
                buf.append(f"<li>{inline(lines[i][2:])}</li>"); i += 1
            out.append("<ul>" + "".join(buf) + "</ul>")
        elif re.match(r"\d+\. ", ln):
            buf = []
            while i < len(lines) and re.match(r"\d+\. ", lines[i]):
                buf.append(f"<li>{inline(re.sub(r'^\d+\. ', '', lines[i]))}</li>"); i += 1
            out.append("<ol>" + "".join(buf) + "</ol>")
        elif ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")]); i += 1
            head, body_rows = rows[0], [r for r in rows[2:]]
            t = "<div class='tablewrap'><table><thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr></thead><tbody>"
            for r in body_rows:
                t += "<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>"
            out.append(t + "</tbody></table></div>")
        else:
            buf = []
            while i < len(lines) and lines[i].strip() and not re.match(r"(#{2,3} |> |- |\d+\. |\||\{\{)", lines[i]):
                buf.append(lines[i]); i += 1
            out.append(f"<p>{inline(' '.join(buf))}</p>")
    return "\n".join(out)


def href(p):
    return SITE["base_path"] + "/" + p.lstrip("/")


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


def abs_url(p):
    return SITE["site_url"] + href(p)


def jsonld(data):
    return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False).replace("</", "<\\/") + "</script>\n"


def breadcrumbs(items):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": n + 1, "name": name, "item": abs_url(path)}
        for n, (name, path) in enumerate(items)]}


def layout(title, desc, body, canonical_path, ld=None, noindex=False):
    name = html.escape(SITE["name"])
    nav = "".join(f'<a href="{href("c/"+k+"/")}">{html.escape(v["name"])}</a>' for k, v in SITE["categories"].items() if k in USED_CATS)
    return f"""<!doctype html>
<html lang="{SITE['lang']}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
{ga_snippet()}<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{SITE['site_url']}{href(canonical_path)}">
<link rel="stylesheet" href="{href('assets/style.css')}">
{'<meta name="robots" content="noindex">' + chr(10) if noindex else ''}{''.join(jsonld(d) for d in (ld or []))}
</head><body>
<header class="site"><div class="wrap"><a class="brand" href="{href('')}">{name}</a><nav class="top">{nav}</nav></div></header>
<main class="wrap">{body}</main>
<footer class="site"><div class="wrap">
<p>本站整理公開資料供參考，<strong>不是法律、稅務或醫療意見</strong>。簽證、費用與法規常變動，請以印尼移民總局、國稅局及駐外館處公告為準；每頁底部列出資料來源與讀取日期。</p>
<p>聯盟連結揭露：若頁面出現合作連結，您透過連結購買時本站可能獲得佣金，不會增加您的費用。</p>
</div></footer>
<script src="{href('assets/calc.js')}" defer></script>
</body></html>"""


def affil_box(keys, prod):
    out = []
    for k in [x.strip() for x in keys.split(",") if x.strip()]:
        a = SITE["affiliates"].get(k)
        if not a:
            continue
        if a["url"]:
            out.append(f'<div class="affil"><b>{html.escape(a["label"])}</b>：<a href="{html.escape(a["url"])}" rel="sponsored noopener">前往查看</a>'
                       f'<small>合作連結：您透過此連結消費，本站可能獲得佣金。</small></div>')
        elif not prod and SITE.get("show_placeholders"):
            out.append(f'<div class="affil placeholder"><b>[AFFILIATE PLACEHOLDER: {k}]</b> {html.escape(a["label"])}'
                       f'<small>{html.escape(a["note"])}（--prod 建置時此框會自動隱藏）</small></div>')
    return "".join(out)


def load_pages():
    pages = []
    for p in sorted((ROOT / "content").glob("*/*.md")):
        pages.append(parse_page(p))
    return pages


def validate(pages):
    errs, slugs = [], set()
    for pg in pages:
        for k in REQUIRED:
            if not pg.get(k):
                errs.append(f"{pg['path'].name}: missing '{k}'")
        if pg.get("category") not in SITE["categories"]:
            errs.append(f"{pg['path'].name}: unknown category {pg.get('category')}")
        if not pg["sources"]:
            errs.append(f"{pg['path'].name}: no sources (every page needs at least one)")
        for s in pg["sources"]:
            if not s["url"].startswith("http") or not s["read"]:
                errs.append(f"{pg['path'].name}: source needs 'title | url | read-date': {s['title']}")
        if "TODO" in pg["body"]:
            errs.append(f"{pg['path'].name}: still contains TODO")
        if pg.get("slug") in slugs:
            errs.append(f"duplicate slug {pg.get('slug')}")
        slugs.add(pg.get("slug"))
    return errs


def build(prod=False):
    global USED_CATS
    pages = load_pages()
    errs = validate(pages)
    if errs:
        print("VALIDATION FAILED:\n  " + "\n  ".join(errs)); sys.exit(1)
    pages.sort(key=lambda p: (p["updated"], p["slug"]), reverse=True)
    USED_CATS = {p["category"] for p in pages}
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "assets").mkdir(parents=True)
    for f in (ROOT / "assets").iterdir():
        shutil.copy(f, OUT / "assets" / f.name)

    def li(p):
        return f'<li><a href="{href(p["category"]+"/"+p["slug"]+"/")}">{html.escape(p["title"])}</a><small>{html.escape(p["description"])}</small></li>'

    for pg in pages:
        cat = SITE["categories"][pg["category"]]
        related = [x for x in pages if x["category"] == pg["category"] and x["slug"] != pg["slug"]][:5]
        rel = ("<h2 class='sec'>同類文章</h2><ul class='plain'>" + "".join(li(x) for x in related) + "</ul>") if related else ""
        src = "".join(
            f'<li><a href="{html.escape(s["url"])}" rel="noopener nofollow">{html.escape(s["title"])}</a>（讀取：{html.escape(s["read"])}）</li>'
            for s in pg["sources"])
        body = (f'<div class="crumb"><a href="{href("")}">首頁</a> › <a href="{href("c/"+pg["category"]+"/")}">{html.escape(cat["name"])}</a></div>'
                f'<article><h1>{html.escape(pg["title"])}</h1><div class="meta">更新：{html.escape(pg["updated"])}</div>'
                f'{md(pg["body"])}{affil_box(pg.get("affiliate", ""), prod)}'
                f'<section class="sources"><h2>資料來源</h2><ol>{src}</ol></section></article>{rel}')
        d = OUT / pg["category"] / pg["slug"]
        d.mkdir(parents=True, exist_ok=True)
        apath = f'{pg["category"]}/{pg["slug"]}/'
        article_ld = {"@context": "https://schema.org", "@type": "Article", "headline": pg["title"],
                      "description": pg["description"], "inLanguage": SITE["lang"],
                      "dateModified": pg["updated"], "datePublished": pg.get("published", pg["updated"]),
                      "mainEntityOfPage": abs_url(apath),
                      "author": {"@type": "Organization", "name": SITE["name"], "url": abs_url("")},
                      "publisher": {"@type": "Organization", "name": SITE["name"], "url": abs_url("")}}
        crumb_ld = breadcrumbs([("首頁", ""), (cat["name"], "c/" + pg["category"] + "/"), (pg["title"], apath)])
        (d / "index.html").write_text(layout(f'{pg["title"]}｜{SITE["name"]}', pg["description"], body, apath, ld=[article_ld, crumb_ld]), encoding="utf-8")

    for k, v in SITE["categories"].items():
        if k not in USED_CATS:
            continue
        items = "".join(li(p) for p in pages if p["category"] == k)
        intro = "".join(f"<p>{inline(par)}</p>" for par in v.get("intro", []) if par.strip())
        guide = f'<section class="catintro">{intro}</section>' if intro else ""
        others = "".join(f'<li><a href="{href("c/" + kk + "/")}">{html.escape(vv["name"])}</a></li>'
                         for kk, vv in SITE["categories"].items() if kk in USED_CATS and kk != k)
        other_html = f'<h2 class="sec">其他分類</h2><ul class="plain">{others}</ul>' if others else ""
        body = (f'<div class="crumb"><a href="{href("")}">首頁</a> › {html.escape(v["name"])}</div>'
                f'<div class="hero"><h1>{html.escape(v["name"])}</h1><p>{html.escape(v["desc"])}</p></div>'
                f'{guide}<h2 class="sec">本分類文章</h2><ul class="plain">{items}</ul>{other_html}')
        d = OUT / "c" / k
        d.mkdir(parents=True, exist_ok=True)
        crumb_ld = breadcrumbs([("首頁", ""), (v["name"], f"c/{k}/")])
        (d / "index.html").write_text(layout(f'{v["name"]}｜{SITE["name"]}', v.get("meta", v["desc"]), body, f"c/{k}/", ld=[crumb_ld]), encoding="utf-8")

    cards = "".join(
        f'<a class="card" href="{href("c/"+k+"/")}"><b>{html.escape(v["name"])}</b><span>{html.escape(v["desc"])}</span></a>'
        for k, v in SITE["categories"].items() if k in USED_CATS)
    latest = "".join(li(p) for p in pages[:8])
    home_intro = "".join(f"<p>{inline(par)}</p>" for par in SITE.get("home_intro", []))
    home_intro = f'<section class="homeintro">{home_intro}</section>' if home_intro else ""
    body = (f'<div class="hero"><h1>{html.escape(SITE["name"])}</h1><p>{html.escape(SITE["tagline"])}</p></div>'
            f'{home_intro}<h2 class="sec">依主題找資料</h2><div class="grid">{cards}</div><h2 class="sec">最新文章</h2><ul class="plain">{latest}</ul>')
    site_ld = {"@context": "https://schema.org", "@type": "WebSite", "name": SITE["name"],
               "url": abs_url(""), "description": SITE.get("home_description", SITE["tagline"]), "inLanguage": SITE["lang"]}
    (OUT / "index.html").write_text(layout(SITE.get("home_title", SITE["name"]), SITE.get("home_description", SITE["tagline"]), body, "", ld=[site_ld]), encoding="utf-8")
    (OUT / "404.html").write_text(layout("找不到頁面", "找不到頁面", '<div class="hero"><h1>找不到這一頁</h1><p><a href="%s">回首頁</a></p></div>' % href(""), "404.html", ld=[{"@context": "https://schema.org", "@type": "WebPage", "name": "找不到頁面", "inLanguage": SITE["lang"]}], noindex=True), encoding="utf-8")
    entries = [("", max(p["updated"] for p in pages))]
    for k in SITE["categories"]:
        if k not in USED_CATS:
            continue
        entries.append((f"c/{k}/", max(p["updated"] for p in pages if p["category"] == k)))
    entries += [(f'{p["category"]}/{p["slug"]}/', p["updated"]) for p in pages]
    sm = "\n".join(
        f"  <url><loc>{SITE['site_url']}{href(u)}</loc><lastmod>{lm}</lastmod></url>"
        for u, lm in entries)
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f'{sm}\n'
        '</urlset>\n', encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE['site_url']}{href('sitemap.xml')}\n", encoding="utf-8")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    print(f"built {len(pages)} pages -> {OUT}  ({'prod' if prod else 'dev, placeholders visible'})")


def new_page(argv):
    a = dict(zip(argv[::2], argv[1::2]))
    cat, slug, title = a.get("--category"), a.get("--slug"), a.get("--title")
    if not (cat and slug and title) or cat not in SITE["categories"]:
        sys.exit("usage: build.py new --category <%s> --slug <slug> --title <title>" % "|".join(SITE["categories"]))
    p = ROOT / "content" / cat / f"{slug}.md"
    if p.exists():
        sys.exit(f"exists: {p}")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(f"""---
title: {title}
slug: {slug}
category: {cat}
description: TODO 一句話說明這頁能解決什麼問題（120 字內）
updated: {datetime.date.today().isoformat()}
affiliate:
sources:
  - TODO 來源名稱 | https://example.com | {datetime.date.today().isoformat()}
---
TODO 先給結論（2-3 句），再展開細節。每個數字都要能在來源中找到。

## TODO 小標題
""", encoding="utf-8")
    print(f"created {p}  (replace every TODO; `build.py check` fails while TODO remains)")


def next_row():
    for ln in (ROOT / "content" / "PLAN.md").read_text(encoding="utf-8").splitlines():
        if ln.startswith("|") and "| todo" in ln:
            print(ln); return
    print("no todo rows left")


if __name__ == "__main__":
    USED_CATS = set()
    cmd = sys.argv[1] if len(sys.argv) > 1 else "build"
    if cmd == "new":
        new_page(sys.argv[2:])
    elif cmd == "next":
        next_row()
    elif cmd == "check":
        e = validate(load_pages()); print("OK" if not e else "\n".join(e)); sys.exit(1 if e else 0)
    else:
        build(prod="--prod" in sys.argv)
