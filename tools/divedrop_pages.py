#!/usr/bin/env python3
"""Writes the DiveDrop site (divedrop.app) in English, French and Dutch.

The English page is the source: public/divedrop/<page>/index.html. Its script holds the French and
Dutch text (the T object). This tool renders every page per language in headless Chrome and writes the
result with all text already in the HTML, so search engines and AI crawlers read it without running
JavaScript:

    public/divedrop/<page>/       English (rewritten in place: running this twice changes nothing)
    public/divedrop/fr/<page>/    French
    public/divedrop/nl/<page>/    Dutch

Per language it also sets the title, description, canonical and hreflang links and the language links,
writes the shared footer on every page (privacy included), and rewrites sitemap.xml. A page's lastmod
moves to today only when its HTML changed.

Workflow: edit the English page or its T, run `python3 tools/divedrop_pages.py`, commit everything.
Never edit the files under fr/ or nl/ by hand; the next run overwrites them. Needs Google Chrome.
"""
import datetime, functools, http.server, os, posixpath, re, socket, subprocess, sys, tempfile, threading

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "public", "divedrop")
SITE = "https://divedrop.app/"
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
LANGS = ["en", "fr", "nl"]
PAGES = ["", "compatibility/", "changelog/", "press/", "support/",
         "garmin/", "shearwater/", "suunto/", "oceanic-plus/", "uddf/"]
APP_STORE = "https://apps.apple.com/app/id6810127854"
PLAY_STORE = "https://play.google.com/store/apps/details?id=be.strategea.divedrop"
PRIVACY_ANCHOR = {"en": "#english", "fr": "#francais", "nl": "#nederlands"}

# Head text per page for French and Dutch. English comes from the page itself.
META = {
 "": {
  "fr": {"title": "DiveDrop – vos exports de plongée dans votre carnet SSI | Strategea",
         "description": "Partagez votre export Oceanic+ (Apple Watch), Garmin, Suunto, Shearwater ou UDDF et DiveDrop ajoute les plongées manquantes à votre carnet MySSI, profil de profondeur compris. Pour iPhone et Android.",
         "og:title": "DiveDrop",
         "og:description": "Partagez votre export de plongée. Votre carnet SSI est à jour, profil compris. iPhone et Android."},
  "nl": {"title": "DiveDrop – je duikexports in je SSI-logboek | Strategea",
         "description": "Deel je export uit Oceanic+ (Apple Watch), Garmin, Suunto, Shearwater of UDDF en DiveDrop zet de ontbrekende duiken in je MySSI-logboek, met diepteprofiel. Voor iPhone en Android.",
         "og:title": "DiveDrop",
         "og:description": "Deel je duikexport. Je SSI-logboek is bij, met profiel. iPhone en Android."}},
 "compatibility/": {
  "fr": {"title": "Compatibilité DiveDrop – quels ordinateurs de plongée fonctionnent avec SSI | Strategea",
         "description": "Les ordinateurs et carnets de plongée que DiveDrop lit vers votre carnet MySSI, et exactement quelles données arrivent : Oceanic+, Garmin Descent, Suunto, Shearwater, Subsurface, MacDive, Diving Log.",
         "og:title": "Liste de compatibilité DiveDrop",
         "og:description": "Quels ordinateurs de plongée envoient leurs plongées dans votre carnet SSI, et ce qui arrive."},
  "nl": {"title": "DiveDrop-compatibiliteit – welke duikcomputers werken met SSI | Strategea",
         "description": "Welke duikcomputers en logboekapps DiveDrop in je MySSI-logboek zet, en welke gegevens precies meekomen: Oceanic+, Garmin Descent, Suunto, Shearwater, Subsurface, MacDive, Diving Log.",
         "og:title": "DiveDrop-compatibiliteitslijst",
         "og:description": "Welke duikcomputers hun duiken in je SSI-logboek krijgen, en wat er aankomt."}},
 "changelog/": {
  "fr": {"title": "DiveDrop – Nouveautés | Strategea",
         "description": "Ce qui a changé dans chaque version de DiveDrop pour iPhone et Android."},
  "nl": {"title": "DiveDrop – Wat is er nieuw | Strategea",
         "description": "Wat er veranderde in elke versie van DiveDrop voor iPhone en Android."}},
 "press/": {
  "fr": {"title": "DiveDrop – Kit presse | Strategea",
         "description": "Kit presse DiveDrop : l'histoire, une fiche d'information, des captures d'écran, l'icône de l'app et un film.",
         "og:title": "Kit presse DiveDrop"},
  "nl": {"title": "DiveDrop – Perskit | Strategea",
         "description": "Perskit van DiveDrop: het verhaal, een factsheet, schermafbeeldingen, het app-icoon en een film.",
         "og:title": "Perskit DiveDrop"}},
 "support/": {
  "fr": {"title": "DiveDrop – Support | Strategea",
         "description": "Support DiveDrop : questions, problème avec un export, suggestions de fonctionnalités."},
  "nl": {"title": "DiveDrop – Support | Strategea",
         "description": "Support voor DiveDrop: vragen, problemen met een export, ideeën voor nieuwe functies."}},
 "garmin/": {
  "fr": {"title": "Garmin Descent vers le carnet SSI – DiveDrop | Strategea",
         "description": "Garmin a coupé sa propre liaison avec SSI. Exportez le fichier FIT depuis Garmin Connect et DiveDrop ajoute les plongées manquantes à votre carnet MySSI, profil de profondeur compris. Descent Mk, G1, X50i et Fenix 8.",
         "og:title": "Vos plongées Garmin Descent dans votre carnet SSI",
         "og:description": "Exportez le fichier FIT depuis Garmin Connect, partagez-le avec DiveDrop, et les plongées manquantes arrivent dans votre carnet MySSI."},
  "nl": {"title": "Garmin Descent naar je SSI-logboek – DiveDrop | Strategea",
         "description": "Garmin zette zijn eigen koppeling met SSI uit. Exporteer het FIT-bestand uit Garmin Connect en DiveDrop zet de ontbrekende duiken in je MySSI-logboek, met diepteprofiel. Descent Mk, G1, X50i en Fenix 8.",
         "og:title": "Je Garmin Descent-duiken in je SSI-logboek",
         "og:description": "Exporteer het FIT-bestand uit Garmin Connect, deel het met DiveDrop, en de ontbrekende duiken komen in je MySSI-logboek."}},
 "shearwater/": {
  "fr": {"title": "Shearwater vers le carnet SSI – DiveDrop | Strategea",
         "description": "Exportez en UDDF depuis Shearwater Cloud et DiveDrop ajoute les plongées manquantes à votre carnet MySSI : profil de profondeur, température de l'eau et pression du bloc. Confirmé sur Perdix, Perdix 2, Petrel 3 et Peregrine TX.",
         "og:title": "Vos plongées Shearwater dans votre carnet SSI",
         "og:description": "Exportez en UDDF depuis Shearwater Cloud, partagez avec DiveDrop, et les plongées manquantes arrivent dans votre carnet MySSI."},
  "nl": {"title": "Shearwater naar je SSI-logboek – DiveDrop | Strategea",
         "description": "Exporteer UDDF uit Shearwater Cloud en DiveDrop zet de ontbrekende duiken in je MySSI-logboek: diepteprofiel, watertemperatuur en flesdruk. Bevestigd op Perdix, Perdix 2, Petrel 3 en Peregrine TX.",
         "og:title": "Je Shearwater-duiken in je SSI-logboek",
         "og:description": "Exporteer UDDF uit Shearwater Cloud, deel het met DiveDrop, en de ontbrekende duiken komen in je MySSI-logboek."}},
 "suunto/": {
  "fr": {"title": "Suunto vers le carnet SSI – DiveDrop | Strategea",
         "description": "Exportez votre plongée depuis l'app Suunto en fichier .fit et DiveDrop ajoute les plongées manquantes à votre carnet MySSI, profil de profondeur compris. Confirmé sur Suunto Ocean et Vertical 2 ; les anciens Suunto passent par UDDF.",
         "og:title": "Vos plongées Suunto dans votre carnet SSI",
         "og:description": "Exportez le fichier .fit depuis l'app Suunto, partagez-le avec DiveDrop, et les plongées manquantes arrivent dans votre carnet MySSI."},
  "nl": {"title": "Suunto naar je SSI-logboek – DiveDrop | Strategea",
         "description": "Exporteer je duik uit de Suunto-app als .fit-bestand en DiveDrop zet de ontbrekende duiken in je MySSI-logboek, met diepteprofiel. Bevestigd op Suunto Ocean en Vertical 2; oudere Suunto's gaan via UDDF.",
         "og:title": "Je Suunto-duiken in je SSI-logboek",
         "og:description": "Exporteer het .fit-bestand uit de Suunto-app, deel het met DiveDrop, en de ontbrekende duiken komen in je MySSI-logboek."}},
 "oceanic-plus/": {
  "fr": {"title": "Oceanic+ (Apple Watch) vers le carnet SSI – DiveDrop | Strategea",
         "description": "Exportez vos plongées depuis Oceanic+ sur Apple Watch et DiveDrop ajoute les manquantes à votre carnet MySSI : profil de profondeur, température de l'eau, pression du bloc, lestage, note et le site de plongée SSI le plus proche.",
         "og:title": "Vos plongées Oceanic+ de l'Apple Watch dans votre carnet SSI",
         "og:description": "Exportez vos plongées dans Oceanic+, partagez le lien reçu par e-mail avec DiveDrop, et les plongées manquantes arrivent dans votre carnet MySSI."},
  "nl": {"title": "Oceanic+ (Apple Watch) naar je SSI-logboek – DiveDrop | Strategea",
         "description": "Exporteer je duiken uit Oceanic+ op Apple Watch en DiveDrop zet de ontbrekende in je MySSI-logboek: diepteprofiel, watertemperatuur, flesdruk, lood, score en de dichtstbijzijnde SSI-duikstek.",
         "og:title": "Je Oceanic+-duiken van je Apple Watch in je SSI-logboek",
         "og:description": "Exporteer je duiken in Oceanic+, deel de link uit de mail met DiveDrop, en de ontbrekende duiken komen in je MySSI-logboek."}},
 "uddf/": {
  "fr": {"title": "Subsurface, MacDive, Diving Log vers SSI – DiveDrop | Strategea",
         "description": "Exportez en UDDF depuis Subsurface, MacDive ou Diving Log et DiveDrop ajoute les plongées manquantes à votre carnet MySSI, profil de profondeur compris. Mares, Scubapro, Cressi, Aqualung et d'autres y arrivent via Subsurface.",
         "og:title": "Subsurface, MacDive et Diving Log dans votre carnet SSI",
         "og:description": "Exportez en UDDF depuis votre carnet sur ordinateur, partagez avec DiveDrop, et les plongées manquantes arrivent dans votre carnet MySSI."},
  "nl": {"title": "Subsurface, MacDive, Diving Log naar SSI – DiveDrop | Strategea",
         "description": "Exporteer UDDF uit Subsurface, MacDive of Diving Log en DiveDrop zet de ontbrekende duiken in je MySSI-logboek, met diepteprofiel. Mares, Scubapro, Cressi, Aqualung en andere komen er via Subsurface.",
         "og:title": "Subsurface, MacDive en Diving Log in je SSI-logboek",
         "og:description": "Exporteer UDDF uit je logboek op de computer, deel het met DiveDrop, en de ontbrekende duiken komen in je MySSI-logboek."}},
}

FOOT = {
 "en": {"tag": "Your dive computer's exports, straight into your SSI logbook. For iPhone and Android.",
        "h_app": "App", "h_dc": "Dive computers", "h_help": "Help", "nav": "Footer",
        "download": "Download", "changelog": "What's new", "compat": "Compatibility", "press": "Press kit",
        "support": "Support", "privacy": "Privacy policy", "vat": "VAT",
        "note": "Other brand names mentioned are the property of their respective owners."},
 "fr": {"tag": "Les exports de votre ordinateur de plongée, directement dans votre carnet SSI. Pour iPhone et Android.",
        "h_app": "L'app", "h_dc": "Ordinateurs de plongée", "h_help": "Aide", "nav": "Pied de page",
        "download": "Télécharger", "changelog": "Nouveautés", "compat": "Compatibilité", "press": "Kit presse",
        "support": "Support", "privacy": "Politique de confidentialité", "vat": "TVA",
        "note": "Les autres marques citées appartiennent à leurs propriétaires respectifs."},
 "nl": {"tag": "De exports van je duikcomputer, rechtstreeks in je SSI-logboek. Voor iPhone en Android.",
        "h_app": "De app", "h_dc": "Duikcomputers", "h_help": "Hulp", "nav": "Voettekst",
        "download": "Downloaden", "changelog": "Wat is er nieuw", "compat": "Compatibiliteit", "press": "Perskit",
        "support": "Support", "privacy": "Privacybeleid", "vat": "btw",
        "note": "Andere vermelde merknamen zijn eigendom van hun respectieve eigenaars."},
}
DIVE_COMPUTERS = [("oceanic-plus/", "Oceanic+ (Apple Watch)"), ("garmin/", "Garmin Descent"),
                  ("shearwater/", "Shearwater"), ("suunto/", "Suunto"),
                  ("uddf/", "Subsurface, MacDive, Diving Log")]


def prefix(lang):
    return "" if lang == "en" else lang + "/"


def rel(target, frm):
    """Relative link from page directory `frm` to `target`, both site paths starting with '/'."""
    r = posixpath.relpath(target, frm)
    return "./" if r == "." else r + ("/" if target.endswith("/") and r != "." else "")


def link(page_key, lang, here):
    """Link from output directory `here` to page `page_key` in `lang`; untranslated targets stay single."""
    out = "/" + (prefix(lang) if page_key in PAGES else "") + page_key
    return rel(out, here)


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def lang_links(page, here, cls, current, privacy=False):
    out = []
    for l in LANGS:
        href = link("privacy/", "en", here) + PRIVACY_ANCHOR[l] if privacy else link(page, l, here)
        attrs = f' href="{href}" lang="{l}"' + ("" if privacy else f' hreflang="{l}"')
        if l == current and not privacy:
            attrs += (' class="active"' if cls == "toggle" else "") + ' aria-current="page"'
        out.append(f"<a{attrs}>{l.upper()}</a>")
    return "".join(out)


def footer(page, lang, privacy=False):
    f = FOOT[lang]
    here = "/" + ("" if privacy else prefix(lang)) + page
    home = link("", lang, here)
    li = lambda href, text: f'<li><a href="{href}">{esc(text)}</a></li>'
    priv = link("privacy/", "en", here) + PRIVACY_ANCHOR[lang]
    year = datetime.date.today().year
    return (
        '<footer class="ddfoot">'
        '<div class="ddfoot-in">'
        '<div class="ddfoot-brand">'
        f'<a class="ddfoot-logo" href="{home}"><img src="{link("img/icon.png", "en", here)}" alt="" width="34" height="34"><span>DiveDrop</span></a>'
        f'<p>{esc(f["tag"])}</p>'
        f'<p class="ddfoot-stores"><a href="{APP_STORE}">App Store</a><a href="{PLAY_STORE}">Google Play</a></p>'
        '</div>'
        f'<nav class="ddfoot-cols" aria-label="{esc(f["nav"])}">'
        f'<div><p class="ddfoot-h">{esc(f["h_app"])}</p><ul>'
        + li((home if page else "") + "#download", f["download"])
        + li(link("changelog/", lang, here), f["changelog"])
        + li(link("compatibility/", lang, here), f["compat"])
        + li(link("press/", lang, here), f["press"]) +
        '</ul></div>'
        f'<div><p class="ddfoot-h">{esc(f["h_dc"])}</p><ul>'
        + "".join(li(link(k, lang, here), name) for k, name in DIVE_COMPUTERS) +
        '</ul></div>'
        f'<div><p class="ddfoot-h">{esc(f["h_help"])}</p><ul>'
        + li(link("support/", lang, here), f["support"])
        + li("mailto:support@divedrop.app", "support@divedrop.app")
        + li(priv, f["privacy"]) +
        '</ul></div>'
        '</nav>'
        '</div>'
        '<div class="ddfoot-bottom">'
        f'<span>© {year} DIEP CLOUD BV · Pannenhuisstraat 9, 8900 Ieper · {f["vat"]} BE 1038.498.133</span>'
        f'<span class="ddfoot-acc"><img src="{link("img/ssi-logo.svg", "en", here)}" alt="SSI" width="26" height="14"> SSI Accredited App Developer</span>'
        f'<span class="ddfoot-lang">{lang_links(page, here, "foot", lang, privacy)}</span>'
        f'<p class="ddfoot-note">{esc(f["note"])}</p>'
        '</div>'
        '</footer>')


def put_footer(html, foot):
    html = re.sub(r"\s*<footer class=\"ddfoot\">.*?</footer>", "", html, flags=re.S)
    assert html.count("</main>") == 1
    return re.sub(r"</main>\s*", lambda m: "</main>\n" + foot + "\n", html, count=1)


URL_ATTR = re.compile(r'(\s(?:href|src|poster|action)=)(\\?")([^"\\]*)(\\?")')
JS_ASSET = re.compile(r"""(['"])((?:img|video)/)""")


def relocate(html, page, lang):
    """Point relative links of an English page at the right files from /<lang>/<page>."""
    here_en, here = "/" + page, "/" + prefix(lang) + page

    def fix(m):
        u = m.group(3)
        if not u or re.match(r"^(?:[a-z]+:|//|/|#|\?)", u) or re.search(r"[\s'+${}]", u):
            return m.group(0)
        path, suffix = re.match(r"^([^?#]*)(.*)$", u).groups()
        full = posixpath.normpath(posixpath.join(here_en, path or "."))
        if path == "" or path.endswith("/") or path in (".", ".."):
            full = full.rstrip("/") + "/"
        key = full.lstrip("/")
        target = "/" + (prefix(lang) if key in PAGES else "") + key
        return m.group(1) + m.group(2) + rel(target, here) + suffix + m.group(4)

    html = URL_ATTR.sub(fix, html)
    up = rel("/", here)
    # Asset paths the page script builds at run time (index: screenshots, video, poster).
    for s in re.findall(r"<script>.*?</script>", html, flags=re.S):
        html = html.replace(s, JS_ASSET.sub(lambda m: m.group(1) + up + m.group(2), s))
    return html


def set_head(html, page, lang):
    head_end = html.index("</head>")
    head, rest = html[:head_end], html[head_end:]
    meta = META[page].get(lang, {}) if lang != "en" else {}
    if "title" in meta:
        head = re.sub(r"<title>.*?</title>", "<title>" + esc(meta["title"]) + "</title>", head, count=1, flags=re.S)
    for key, attr in (("description", "name"), ("og:title", "property"), ("og:description", "property")):
        if key in meta:
            head, n = re.subn(r'(<meta %s="%s" content=")[^"]*(")' % (attr, re.escape(key)),
                              lambda m: m.group(1) + esc(meta[key]) + m.group(2), head, count=1)
            assert n == 1, (page, lang, key)
    url = SITE + prefix(lang) + page
    head, n = re.subn(r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{url}">', head)
    assert n == 1, page
    head = re.sub(r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{url}">', head)
    head = re.sub(r'\s*<link rel="alternate" hreflang="[^"]*" href="[^"]*">', "", head)
    alts = "".join(f'\n<link rel="alternate" hreflang="{l}" href="{SITE + prefix(l) + page}">' for l in LANGS)
    alts += f'\n<link rel="alternate" hreflang="x-default" href="{SITE + page}">'
    head = head.replace(f'<link rel="canonical" href="{url}">', f'<link rel="canonical" href="{url}">' + alts, 1)
    return head + rest


def set_toggle(html, page, lang):
    here = "/" + prefix(lang) + page
    toggle = f'<div class="lang-toggle" aria-label="Language">{lang_links(page, here, "toggle", lang)}</div>'
    html, n = re.subn(r'<div class="lang-toggle"[^>]*>.*?</div>', toggle, html, count=1, flags=re.S)
    assert n == 1, page
    return html


# --- rendering -------------------------------------------------------------------------------

JOBS = {}


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        p = self.path.split("?")[0]
        if p.endswith("/nav.js"):
            body, ctype = b"", "text/javascript"
        elif p in JOBS:
            body, ctype = JOBS[p].encode(), "text/html; charset=utf-8"
        else:
            return super().do_GET()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def render(port, profile, path, html):
    JOBS[path] = html
    r = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
                        f"--user-data-dir={profile}", "--window-size=1280,1000", "--virtual-time-budget=4000",
                        "--dump-dom", f"http://127.0.0.1:{port}{path}"], capture_output=True, text=True, timeout=90)
    dom = re.sub(r"^<!DOCTYPE html>\s*", "", r.stdout.strip(), flags=re.I)
    assert dom.startswith("<html") and dom.endswith("</html>"), (path, r.stderr[-500:])
    # Chrome moves trailing whitespace inside <body>; collapse it so a second run is a no-op.
    dom = re.sub(r"\s*</body>", "\n</body>", dom, count=1)
    return "<!DOCTYPE html>\n" + dom + "\n"


def main():
    if not os.path.exists(CHROME):
        sys.exit("Google Chrome not found; set CHROME to its binary.")
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Handler, directory=ROOT))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    profile = tempfile.mkdtemp(prefix="divedrop-render-")
    changed = set()

    def write(rel_path, html):
        full = os.path.join(ROOT, rel_path, "index.html")
        old = open(full, encoding="utf-8").read() if os.path.exists(full) else None
        if old != html:
            os.makedirs(os.path.dirname(full), exist_ok=True)
            open(full, "w", encoding="utf-8").write(html)
            changed.add(rel_path)

    try:
        for page in PAGES:
            src = open(os.path.join(ROOT, page, "index.html"), encoding="utf-8").read()
            for lang in LANGS:
                html = re.sub(r'<html lang="[a-z]+"', f'<html lang="{lang}"', src, count=1)
                out = render(port, profile, "/" + prefix(lang) + page, html)
                if lang != "en":
                    out = relocate(out, page, lang)
                    out = out.replace('id="langField" value="en"', f'id="langField" value="{lang}"')
                out = set_head(out, page, lang)
                out = set_toggle(out, page, lang)
                out = put_footer(out, footer(page, lang))
                write(prefix(lang) + page, out)
                print(f"{lang} /{prefix(lang)}{page}")
        priv = open(os.path.join(ROOT, "privacy", "index.html"), encoding="utf-8").read()
        write("privacy/", put_footer(priv, footer("privacy/", "en", privacy=True)))
    finally:
        srv.shutdown()

    # sitemap: keep each URL's lastmod unless its page changed in this run
    sm_path = os.path.join(ROOT, "sitemap.xml")
    old = dict(re.findall(r"<loc>([^<]+)</loc><lastmod>([^<]+)</lastmod>", open(sm_path).read()))
    today = datetime.date.today().isoformat()
    lastmod = lambda rp: today if rp in changed else old.get(SITE + rp, today)
    rows = []
    for page in PAGES:
        alts = "".join(f'<xhtml:link rel="alternate" hreflang="{l}" href="{SITE + prefix(l) + page}"/>' for l in LANGS)
        alts += f'<xhtml:link rel="alternate" hreflang="x-default" href="{SITE + page}"/>'
        for lang in LANGS:
            rp = prefix(lang) + page
            rows.append(f"  <url><loc>{SITE + rp}</loc><lastmod>{lastmod(rp)}</lastmod>{alts}</url>")
    rows.append(f"  <url><loc>{SITE}privacy/</loc><lastmod>{lastmod('privacy/')}</lastmod></url>")
    open(sm_path, "w").write('<?xml version="1.0" encoding="UTF-8"?>\n'
                             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
                             'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(rows) + "\n</urlset>\n")
    print(f"{len(changed)} page(s) changed; sitemap written")


if __name__ == "__main__":
    main()
