#!/usr/bin/env python3
"""Construit le site à partir des six pages du profil GitHub de l'organisation.

Source : profile/README*.md du dépôt Institut-du-Numerique-Responsable/.github.
Sortie : index.html, <langue>/index.html, sitemap.xml, robots.txt, llms.txt,
404.html et les redirections BP-AIR/, à la racine du dépôt.

Usage :
    python3 outils/build.py                 # lit les sources sur GitHub (branche main)
    python3 outils/build.py --source DIR    # lit README*.md dans un dossier local
"""
import argparse
import datetime
import html
import json
import os
import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://institut-du-numerique-responsable.github.io"
ORG = "https://github.com/Institut-du-Numerique-Responsable"
RAW = "https://raw.githubusercontent.com/Institut-du-Numerique-Responsable/.github/main/profile/"
AIR = SITE + "/architecture-informatique-responsable/"
INDEXNOW_KEY = "eb88e4a22ebe41dd8c98e6ae20cda3d2"

# Langue, nom affiché, code régional pour og:locale.
LANGS = [
    ("fr", "Français", "fr_FR"),
    ("en", "English", "en_GB"),
    ("de", "Deutsch", "de_DE"),
    ("nl", "Nederlands", "nl_NL"),
    ("es", "Español", "es_ES"),
    ("it", "Italiano", "it_IT"),
]

UI = {
    "fr": {"skip": "Aller au contenu", "langs": "Langues", "org": "L'organisation sur GitHub",
           "source": "Cette page reprend le profil GitHub de l'Institut du Numérique Responsable.",
           "licence": "Contenu sous licence", "brand": "Institut du Numérique Responsable"},
    "en": {"skip": "Skip to content", "langs": "Languages", "org": "The organisation on GitHub",
           "source": "This page mirrors the GitHub profile of the Institut du Numérique Responsable.",
           "licence": "Content licensed under", "brand": "ISIT, Institute for Sustainable IT"},
    "de": {"skip": "Zum Inhalt springen", "langs": "Sprachen", "org": "Die Organisation auf GitHub",
           "source": "Diese Seite übernimmt das GitHub-Profil des Institut du Numérique Responsable.",
           "licence": "Inhalt lizenziert unter", "brand": "ISIT, Institute for Sustainable IT"},
    "nl": {"skip": "Naar de inhoud", "langs": "Talen", "org": "De organisatie op GitHub",
           "source": "Deze pagina neemt het GitHub-profiel van het Institut du Numérique Responsable over.",
           "licence": "Inhoud onder licentie", "brand": "ISIT, Institute for Sustainable IT"},
    "es": {"skip": "Ir al contenido", "langs": "Idiomas", "org": "La organización en GitHub",
           "source": "Esta página reproduce el perfil de GitHub del Institut du Numérique Responsable.",
           "licence": "Contenido bajo licencia", "brand": "ISIT, Institute for Sustainable IT"},
    "it": {"skip": "Vai al contenuto", "langs": "Lingue", "org": "L'organizzazione su GitHub",
           "source": "Questa pagina riprende il profilo GitHub dell'Institut du Numérique Responsable.",
           "licence": "Contenuto con licenza", "brand": "ISIT, Institute for Sustainable IT"},
}

AI_AGENTS = [
    "GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot", "Claude-User",
    "Google-Extended", "PerplexityBot", "Perplexity-User", "Applebot-Extended", "MistralAI-User",
    "Meta-ExternalAgent", "CCBot",
]

# Sites de projet qui publient un sitemap : déclarés dans le robots.txt de la racine.
PROJECT_SITEMAPS = [
    "architecture-informatique-responsable", "green-claude", "green-codex", "green-skill", "green-sql",
    "nr-analysis-cli", "GPC-ONR", "claude_skill_accessibilite",
    "guide-maturite-parties-prenantes", "Energy-Languages", "bw_camera", "charte_benr",
    "CO2_RAPL",
]


def url_of(lang):
    return SITE + "/" if lang == "fr" else f"{SITE}/{lang}/"


def fetch(url, data=None, headers=None):
    request = urllib.request.Request(url, data=data, headers=headers or {})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read().decode("utf-8")


def read_source(lang, source):
    name = "README.md" if lang == "fr" else f"README.{lang}.md"
    if source:
        return (Path(source) / name).read_text(encoding="utf-8")
    return fetch(RAW + name)


def render(markdown):
    """Rend du Markdown en HTML par l'API de GitHub, pour le même résultat que sur github.com."""
    headers = {"Content-Type": "application/json", "Accept": "application/vnd.github+json",
               "User-Agent": "inr-site-build"}
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = "Bearer " + token
    body = json.dumps({"text": markdown, "mode": "gfm"}).encode("utf-8")
    return fetch("https://api.github.com/markdown", data=body, headers=headers)


def slug(text):
    text = re.sub(r"<[^>]+>", "", html.unescape(text)).strip().lower()
    return re.sub(r"\s", "-", re.sub(r"[^\w\- ]", "", text))


def plain(markdown):
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", markdown)
    return re.sub(r"[*_`]", "", text).strip()


def split_source(markdown):
    """Sépare le titre, la description et le corps ; retire le logo et la barre de langues."""
    title = html.unescape(re.search(r'<h1 align="center">(.*?)</h1>', markdown, re.S).group(1).strip())
    end_of_bar = [m.end() for m in re.finditer(r"</p>", markdown)][1]
    body = markdown[end_of_bar:].strip() + "\n"
    paragraphs = [p for p in body.split("\n\n") if p and p[0] not in "[|#<-"]
    first = lambda text: re.split(r"(?<=[.!?])\s", plain(text), maxsplit=1)[0]
    return title, first(paragraphs[0]) + " " + first(paragraphs[1]), body


def add_heading_ids(rendered):
    def repl(match):
        level, inner = match.group(1), match.group(2)
        return f'<h{level} id="{slug(inner)}">{inner}</h{level}>'
    return re.sub(r"<h([23])>(.*?)</h\1>", repl, rendered, flags=re.S)


def faq_items(rendered):
    pattern = r"<details>\s*<summary><strong>(.*?)</strong></summary>(.*?)</details>"
    items = []
    for question, answer in re.findall(pattern, rendered, re.S):
        text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", answer)).strip()
        items.append({"@type": "Question", "name": html.unescape(question),
                      "acceptedAnswer": {"@type": "Answer", "text": html.unescape(text)}})
    return items


def json_ld(lang, title, description, rendered):
    organisation = {
        "@type": "Organization", "@id": SITE + "/#organisation",
        "name": "Institut du Numérique Responsable", "alternateName": ["INR", "Institute for Sustainable IT"],
        "url": "https://institutnr.org", "foundingDate": "2018",
        "logo": SITE + "/assets/inr-logo-horizontal-couleur.svg", "email": "contact@institutnr.org",
        "sameAs": [ORG, "https://institutnr.org", "https://isit-europe.org"],
    }
    page = {"@type": "WebPage", "@id": url_of(lang), "url": url_of(lang), "name": title,
            "description": description, "inLanguage": lang, "about": {"@id": SITE + "/#organisation"}}
    graph = [organisation, page]
    questions = faq_items(rendered)
    if questions:
        graph.append({"@type": "FAQPage", "@id": url_of(lang) + "#faq", "inLanguage": lang,
                      "mainEntity": questions})
    data = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False)
    # Le JSON part dans une balise <script> : on neutralise ce qui pourrait la fermer.
    return data.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def page(lang, title, description, rendered, today):
    ui = UI[lang]
    locale = dict((code, loc) for code, _, loc in LANGS)[lang]
    logo = "inr-logo-horizontal" if lang == "fr" else "isit-logo"
    alternates = "\n".join(
        f'  <link rel="alternate" hreflang="{code}" href="{url_of(code)}">' for code, _, _ in LANGS)
    nav = "\n".join(
        f'        <li><a href="{url_of(code)}" lang="{code}" hreflang="{code}"'
        + (' aria-current="page"' if code == lang else "") + f">{name}</a></li>"
        for code, name, _ in LANGS)
    esc = html.escape
    return f"""<!doctype html>
<html lang="{lang}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(title)} | {esc(ui['brand'])}</title>
  <meta name="description" content="{esc(description)}">
  <link rel="canonical" href="{url_of(lang)}">
{alternates}
  <link rel="alternate" hreflang="x-default" href="{url_of('en')}">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="{esc(ui['brand'])}">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{esc(description)}">
  <meta property="og:url" content="{url_of(lang)}">
  <meta property="og:locale" content="{locale}">
  <meta property="og:image" content="{SITE}/assets/og.png">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
  <link rel="stylesheet" href="/assets/site.css">
  <script type="application/ld+json">{json_ld(lang, title, description, rendered)}</script>
</head>
<body>
  <a class="evitement" href="#contenu">{esc(ui['skip'])}</a>
  <header class="entete">
    <a class="logo" href="{url_of(lang)}">
      <picture>
        <source media="(prefers-color-scheme: dark)" srcset="/assets/{logo}-blanc.svg">
        <img src="/assets/{logo}-couleur.svg" alt="{esc(ui['brand'])}" width="220" height="68">
      </picture>
    </a>
    <nav aria-label="{esc(ui['langs'])}">
      <ul class="langues">
{nav}
      </ul>
    </nav>
  </header>
  <main id="contenu">
    <h1>{esc(title)}</h1>
{rendered}
  </main>
  <footer class="pied">
    <p>{esc(ui['source'])} <a href="{ORG}">{esc(ui['org'])}</a>.</p>
    <p>{esc(ui['licence'])} <a href="https://creativecommons.org/licenses/by-sa/4.0/" rel="license">CC BY-SA 4.0</a>. <time datetime="{today}">{today}</time></p>
  </footer>
</body>
</html>
"""


def llms(title, description, body):
    text = re.sub(r"</?(details|summary|br|strong|sub)[^>]*>", "", body)
    return f"# {title}\n\n> {description}\n\n{re.sub(chr(10) + '{3,}', chr(10) * 2, text).strip()}\n"


def sitemap(today):
    rows = []
    for code, _, _ in LANGS:
        links = "".join(
            f'\n    <xhtml:link rel="alternate" hreflang="{other}" href="{url_of(other)}"/>'
            for other, _, _ in LANGS)
        rows.append(f"  <url>\n    <loc>{url_of(code)}</loc>\n    <lastmod>{today}</lastmod>{links}\n  </url>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
            'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(rows) + "\n</urlset>\n")


def robots():
    lines = ["# Racine de institut-du-numerique-responsable.github.io",
             "# Ce fichier vaut pour ce site et pour les sites de projet publiés sous ce domaine.",
             "User-agent: *", "Allow: /", ""]
    # Robots des moteurs à IA : autorisés nommément, pour lever toute ambiguïté.
    for agent in AI_AGENTS:
        lines += [f"User-agent: {agent}", "Allow: /", ""]
    lines.append(f"Sitemap: {SITE}/sitemap.xml")
    lines += [f"Sitemap: {SITE}/{name}/sitemap.xml" for name in PROJECT_SITEMAPS]
    return "\n".join(lines) + "\n"


def redirect_stub(target):
    target = html.escape(target, quote=True)
    return f"""<!doctype html>
<html lang="fr">
<head>
  <meta charset="utf-8">
  <title>Page déplacée</title>
  <link rel="canonical" href="{target}">
  <meta http-equiv="refresh" content="0; url={target}">
  <meta name="robots" content="noindex">
</head>
<body>
  <p>Cette page a changé d'adresse : <a href="{target}">{target}</a></p>
</body>
</html>
"""


def not_found():
    return f"""<!doctype html>
<html lang="fr">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Page introuvable | Institut du Numérique Responsable</title>
  <meta name="robots" content="noindex">
  <link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
  <link rel="stylesheet" href="/assets/site.css">
  <script>
    // Le dépôt BP-AIR s'appelle désormais architecture-informatique-responsable.
    var ancien = "/BP-AIR/";
    if (location.pathname.indexOf(ancien) === 0) {{
      location.replace("/architecture-informatique-responsable/" + location.pathname.slice(ancien.length) + location.hash);
    }}
  </script>
</head>
<body>
  <main id="contenu">
    <h1>Page introuvable</h1>
    <p>Cette adresse n'existe pas ou a changé. <span lang="en">This address does not exist or has moved.</span></p>
    <p><a href="/">Accueil</a> · <a href="/en/" lang="en">Home</a> · <a href="{ORG}">GitHub</a></p>
  </main>
</body>
</html>
"""


def bp_air_redirects():
    """Une page de redirection par ancienne adresse du site BP-AIR, d'après le sitemap du site AIR."""
    locations = re.findall(r"<loc>([^<]+)</loc>", fetch(AIR + "sitemap.xml"))
    count = 0
    for location in locations:
        if not location.startswith(AIR):
            continue
        path = location[len(AIR):]
        # Le sitemap vient du réseau : on n'accepte que des chemins simples, sans « .. ».
        if not re.fullmatch(r"(?:[A-Za-z0-9_-]+/)*", path):
            continue
        base = (ROOT / "BP-AIR").resolve()
        folder = (base / path).resolve()
        if folder != base and base not in folder.parents:
            continue
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "index.html").write_text(redirect_stub(location), encoding="utf-8")
        count += 1
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--source", help="dossier local contenant README.md et README.<langue>.md")
    args = parser.parse_args()
    today = datetime.date.today().isoformat()
    index = ["# Institut du Numérique Responsable", "",
             "> Outils open source de l'Institut du Numérique Responsable (INR), membre du réseau européen "
             "ISIT : écoconception, sobriété numérique, accessibilité et IA responsable.", "",
             "## Cette page par langue", ""]
    for lang, name, _ in LANGS:
        title, description, body = split_source(read_source(lang, args.source))
        rendered = add_heading_ids(render(body))
        folder = ROOT if lang == "fr" else ROOT / lang
        folder.mkdir(exist_ok=True)
        (folder / "index.html").write_text(page(lang, title, description, rendered, today), encoding="utf-8")
        content = llms(title, description, body)
        if lang == "fr":
            (ROOT / "llms-full.txt").write_text(content, encoding="utf-8")
        else:
            (folder / "llms.txt").write_text(content, encoding="utf-8")
        target = f"{SITE}/llms-full.txt" if lang == "fr" else f"{SITE}/{lang}/llms.txt"
        index.append(f"- [{name}]({target}): {title}")
        print(f"{lang} : {title}")
    index += ["", "## Sites de projet", ""]
    index += [f"- [{name}]({SITE}/{name}/llms.txt)" for name in PROJECT_SITEMAPS if name != "Energy-Languages"]
    (ROOT / "llms.txt").write_text("\n".join(index) + "\n", encoding="utf-8")
    (ROOT / "sitemap.xml").write_text(sitemap(today), encoding="utf-8")
    (ROOT / "robots.txt").write_text(robots(), encoding="utf-8")
    (ROOT / "404.html").write_text(not_found(), encoding="utf-8")
    (ROOT / ".nojekyll").write_text("", encoding="utf-8")
    print("redirections BP-AIR :", bp_air_redirects())


if __name__ == "__main__":
    main()
