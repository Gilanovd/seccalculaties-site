#!/usr/bin/env python3
"""Bouwt de statische website van SEC Calculaties naar de map ./public.

Geen extra pakketten nodig: alleen Python 3.8+.
  python build.py

Teksten en bedrijfsgegevens staan in ./content (bewerkbaar via /admin).
Codes voor Google Tag Manager en Search Console staan in site.config.json.
GitHub Actions bouwt en publiceert de site bij elke wijziging (zie .github/workflows/pages.yml).
"""
import datetime
import html
import json
import os
import re
import shutil
from urllib.parse import quote

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, "src")
OUT = os.path.join(ROOT, "public")

with open(os.path.join(ROOT, "site.config.json"), encoding="utf-8") as f:
    CONFIG = json.load(f)

BASE = CONFIG.get("base_url", "https://seccalculaties.nl").rstrip("/")
GTM = (CONFIG.get("google_tag_manager_id") or "").strip()
GSC = (CONFIG.get("google_search_console_verification") or "").strip()
# Op het GitHub Pages-testadres (gebruikersnaam.github.io/repo) staat de site in een submap.
# De workflow geeft die submap door; met een eigen domein is hij leeg.
PREFIX = os.environ.get("SITE_PATH_PREFIX", CONFIG.get("path_prefix", "")).rstrip("/")
# Testadres nooit laten indexeren: de workflow zet SITE_NOINDEX=true zolang er geen eigen domein is.
NOINDEX = bool(CONFIG.get("noindex")) or os.environ.get("SITE_NOINDEX", "").lower() == "true"
TODAY = datetime.date.today().isoformat()


def asset_version(rel):
    """Korte hash van een bestand, zodat browsers na een wijziging direct de nieuwe versie laden."""
    import hashlib
    with open(os.path.join(SRC, rel), "rb") as f:
        return hashlib.md5(f.read()).hexdigest()[:8]


CSS_V = asset_version("assets/css/site.css")
JS_V = asset_version("assets/js/site.js")

# ---------------------------------------------------------------- inhoud (bewerkbaar via /admin)
CONTENT = os.path.join(ROOT, "content")


def load(name):
    with open(os.path.join(CONTENT, name), encoding="utf-8") as f:
        return json.load(f)


_b = load("bedrijf.json")
ALG = load("algemeen.json")


def phone_e164(display):
    digits = re.sub(r"[^\d+]", "", display)
    if digits.startswith("+"):
        return digits
    if digits.startswith("00"):
        return "+" + digits[2:]
    if digits.startswith("0"):
        return "+31" + digits[1:]
    return digits


BIZ = {
    "name": _b["naam"].strip(),
    "phone_display": _b["telefoon"].strip(),
    "phone_e164": phone_e164(_b["telefoon"]),
    "email": _b["email"].strip(),
    "street": _b["straat"].strip(),
    "postcode": _b["postcode"].strip(),
    "city": _b["plaats"].strip(),
    "kvk": _b["kvk"].strip(),
    "btw_display": _b["btw"].strip(),
    "btw": re.sub(r"[^A-Za-z0-9]", "", _b["btw"]).upper(),
    "lat": 51.6938524,
    "lng": 5.1590914,
    "maps": _b.get("google_maps_link", "").strip(),
}
TEL = "tel:" + BIZ["phone_e164"]
MAIL = "mailto:" + BIZ["email"]
MAIL_REQUEST = MAIL + "?subject=" + quote("Calculatie-aanvraag") + "&body=" + quote(
    f"Beste {BIZ['name']},\n\n"
    "Graag ontvangen wij een calculatie voor het volgende project:\n\n"
    "Projectnaam en plaats:\n"
    "Wat moet er gecalculeerd worden (wanden, plafonds, overig):\n"
    "Gewenste datum calculatie gereed:\n"
    "Bijlagen: bestek en plattegronden\n\n"
    "Met vriendelijke groet,\n\n"
    "Naam:\nBedrijf:\nTelefoon:\n"
)


def md(text):
    """Eenvoudige markdown naar HTML: ## kop, ### kop, - lijst, 1. lijst, [link](url), **vet**."""
    def inline(t):
        # Tekens die de editor met een backslash 'beschermt' (zoals \. of \-) gewoon tonen.
        t = re.sub(r"\\([\\`_{}\[\]()#+\-.!>&])", r"\1", t)
        t = esc(t)
        t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
        t = re.sub(r"(?<![\*\w])\*(?!\s)(.+?)(?<!\s)\*(?![\*\w])", r"<em>\1</em>", t)
        t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', t)
        t = t.replace("&lt;br&gt;", "<br>")
        return t

    out, para, lst, kind = [], [], [], None

    def flush():
        nonlocal para, lst, kind
        if para:
            p = inline(" ".join(para))
            # Een alinea met alleen een link wordt een knop.
            if re.fullmatch(r'<a href="[^"]*">[^<]*</a>', p):
                p = p.replace("<a ", '<a class="btn btn--outline" ', 1)
            out.append("<p>" + p + "</p>")
            para = []
        if lst:
            tag = '<ul class="checks">' if kind == "ul" else "<ol>"
            out.append(tag + "".join(f"<li>{inline(i)}</li>" for i in lst) + f"</{kind}>")
            lst, kind = [], None

    for raw in (text or "").replace("\r\n", "\n").split("\n"):
        line = raw.strip()
        if line.startswith("\\"):
            line = line.lstrip("\\")
        m_ul = re.match(r"^[-*+]\s+(.*)", line)
        m_ol = re.match(r"^\d+[.)]\s+(.*)", line)
        m_h = re.match(r"^(#{2,4})\s+(.*)", line)
        if not line:
            flush()
        elif m_h:
            flush()
            level = len(m_h.group(1))
            out.append(f"<h{level}>{inline(m_h.group(2))}</h{level}>")
        elif m_ul or m_ol:
            new_kind = "ul" if m_ul else "ol"
            if para or (kind and kind != new_kind):
                flush()
            kind = new_kind
            lst.append((m_ul or m_ol).group(1))
        else:
            if lst:
                flush()
            para.append(line)
    flush()
    return "\n      ".join(out)


# ---------------------------------------------------------------- iconen (inline SVG)
def svg(path, stroke=True):
    attrs = 'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"' if stroke else 'fill="currentColor"'
    return f'<svg viewBox="0 0 24 24" {attrs} aria-hidden="true" focusable="false">{path}</svg>'

I = {
    "phone": svg('<path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.5 2.1L8 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.7 2z"/>'),
    "mail": svg('<rect x="2" y="4" width="20" height="16" rx="2"/><path d="m22 7-10 6L2 7"/>'),
    "send": svg('<path d="M22 2 11 13"/><path d="M22 2 15 22l-4-9-9-4z"/>'),
    "check": svg('<path d="M20 6 9 17l-5-5"/>'),
    "ruler": svg('<path d="M21.3 15.3 8.7 2.7a1 1 0 0 0-1.4 0L2.7 7.3a1 1 0 0 0 0 1.4l12.6 12.6a1 1 0 0 0 1.4 0l4.6-4.6a1 1 0 0 0 0-1.4z"/><path d="m7.5 10.5 2-2M10.5 13.5l2-2M13.5 16.5l2-2"/>'),
    "layers": svg('<path d="m12 2 10 5-10 5L2 7z"/><path d="m2 17 10 5 10-5"/><path d="m2 12 10 5 10-5"/>'),
    "shield": svg('<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/>'),
    "cart": svg('<circle cx="9" cy="21" r="1"/><circle cx="20" cy="21" r="1"/><path d="M1 1h4l2.7 13.4a2 2 0 0 0 2 1.6h9.7a2 2 0 0 0 2-1.6L23 6H6"/>'),
    "calc": svg('<rect x="4" y="2" width="16" height="20" rx="2"/><path d="M8 6h8M8 11h.01M12 11h.01M16 11h.01M8 15h.01M12 15h.01M16 15h.01M8 19h8"/>'),
    "clock": svg('<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>'),
    "map": svg('<path d="M21 10c0 7-9 13-9 13S3 17 3 10a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/>'),
    "menu": svg('<path d="M3 6h18M3 12h18M3 18h18"/>'),
}

# ---------------------------------------------------------------- navigatie
NAV = [
    ("/diensten/", "Diensten"),
    ("/metal-stud-calculatie/", "Metal stud calculatie"),
    ("/afbouwcalculatie-uitbesteden/", "Uitbesteden"),
    ("/over-ons/", "Over ons"),
    ("/contact/", "Contact"),
]

# Vaste koppeling dienst -> adres en icoon; titel en tekst komen uit content/diensten.json.
SERVICE_META = {
    "metal-stud": {"url": "/metal-stud-calculatie/", "icon": "calc"},
    "hoeveelheden": {"url": "/hoeveelheden-uittrekken/", "icon": "ruler"},
    "advies": {"url": "/advies-brand-geluid-stabiliteit/", "icon": "shield"},
    "offertes": {"url": "/offertes-en-inkoop/", "icon": "cart"},
}
SERVICES = [
    {**SERVICE_META[d["id"]], "title": d["titel"], "text": d["tekst"]}
    for d in load("diensten.json")["diensten"] if d.get("id") in SERVICE_META
]

def esc(s):
    return html.escape(s, quote=True)


def org_schema():
    return {
        "@type": "ProfessionalService",
        "@id": BASE + "/#organisatie",
        "name": BIZ["name"],
        "url": BASE + "/",
        "logo": BASE + "/assets/img/logo.png",
        "image": BASE + "/assets/img/og-image.jpg",
        "description": "Calculatiebureau voor de droge afbouw: hoeveelheden en begrotingen voor metal stud wanden en plafonds.",
        "telephone": BIZ["phone_e164"],
        "email": BIZ["email"],
        "vatID": BIZ["btw"],
        "identifier": {"@type": "PropertyValue", "propertyID": "KvK", "value": BIZ["kvk"]},
        "foundingDate": "2020",
        "address": {
            "@type": "PostalAddress",
            "streetAddress": BIZ["street"],
            "postalCode": BIZ["postcode"],
            "addressLocality": BIZ["city"],
            "addressRegion": "Noord-Brabant",
            "addressCountry": "NL",
        },
        "geo": {"@type": "GeoCoordinates", "latitude": BIZ["lat"], "longitude": BIZ["lng"]},
        "areaServed": {"@type": "Country", "name": "Nederland"},
        "knowsAbout": [
            "afbouwcalculatie", "droge afbouw", "metal stud wanden", "metal stud plafonds",
            "hoeveelheden uittrekken", "begroting afbouw", "brandwerendheid", "akoestiek",
        ],
        "hasMap": BIZ["maps"],
    }


def breadcrumb_schema(trail):
    return {
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": name, "item": BASE + url}
            for i, (url, name) in enumerate(trail)
        ],
    }


def faq_schema(faqs):
    return {
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in faqs
        ],
    }


def service_schema(name, desc, url):
    return {
        "@type": "Service",
        "name": name,
        "description": desc,
        "url": BASE + url,
        "serviceType": name,
        "provider": {"@id": BASE + "/#organisatie"},
        "areaServed": {"@type": "Country", "name": "Nederland"},
        "audience": {"@type": "BusinessAudience", "audienceType": "Afbouwbedrijven, architecten, beleggers en projectontwikkelaars"},
    }


# ---------------------------------------------------------------- bouwstenen
def faq_html(faqs, heading="Veelgestelde vragen"):
    items = "".join(
        f'<details><summary>{esc(q)}</summary><div class="answer"><p>{esc(a)}</p></div></details>'
        for q, a in faqs
    )
    return f'''<section class="section section--paper" aria-labelledby="faq-titel">
  <div class="wrap">
    <div class="section-head center"><span class="eyebrow">Vragen</span><h2 id="faq-titel">{esc(heading)}</h2></div>
    <div class="faq">{items}</div>
  </div>
</section>'''


def cta_html(title=None, text=None):
    title = title or ALG["contactblok_kop"]
    text = text or ALG["contactblok_tekst"]
    return f'''<section class="cta" aria-label="Neem contact op">
  <div class="wrap">
    <div><h2>{esc(title)}</h2><p>{esc(text)}</p></div>
    <div class="btn-row">
      <a class="btn btn--dark" href="{esc(MAIL_REQUEST)}">{I["send"]}{esc(ALG["knop_aanvragen"])}</a>
      <a class="btn btn--outline" href="{TEL}">{I["phone"]}Bel {BIZ["phone_display"]}</a>
    </div>
  </div>
</section>'''


def aside_html(title="Calculatie nodig?"):
    return f'''<aside class="aside" aria-label="Direct contact">
  <p class="aside-title">{esc(title)}</p>
  <p>{esc(ALG["zijblok_tekst"])}</p>
  <a class="btn btn--gold" href="{esc(MAIL_REQUEST)}">{I["send"]}{esc(ALG["knop_aanvragen"])}</a>
  <a class="btn btn--ghost" href="{TEL}">{I["phone"]}{BIZ["phone_display"]}</a>
  <a class="btn btn--ghost" href="{MAIL}">{I["mail"]}{BIZ["email"]}</a>
</aside>'''


def page_hero(trail, eyebrow, h1, lead):
    crumbs = "".join(
        (f'<li><a href="{u}">{esc(n)}</a></li>' if i < len(trail) - 1 else f'<li aria-current="page">{esc(n)}</li>')
        for i, (u, n) in enumerate(trail)
    )
    return f'''<section class="page-hero">
  <div class="wrap">
    <nav class="breadcrumb" aria-label="Kruimelpad"><ol>{crumbs}</ol></nav>
    <span class="eyebrow">{esc(eyebrow)}</span>
    <h1>{esc(h1)}</h1>
    <p class="lead">{esc(lead)}</p>
  </div>
</section>'''


def service_cards(exclude=None):
    cards = "".join(
        f'''<a class="card" href="{s["url"]}"><span class="icon">{I[s["icon"]]}</span><h3>{esc(s["title"])}</h3><p>{esc(s["text"])}</p><span class="more">Lees meer<span class="sr-only"> over {esc(s["title"].lower())}</span></span></a>'''
        for s in SERVICES if s["url"] != exclude
    )
    cols = "grid-4" if exclude is None else "grid-3"
    return f'<div class="grid {cols}">{cards}</div>'


# ---------------------------------------------------------------- layout
def layout(page):
    url = page["url"]
    canonical = BASE + url
    title = page["title"]
    desc = page["description"]
    robots = "noindex, nofollow" if (NOINDEX or page.get("noindex")) else "index, follow, max-image-preview:large"
    graph = [org_schema(), {
        "@type": "WebSite", "@id": BASE + "/#website", "url": BASE + "/", "name": BIZ["name"],
        "inLanguage": "nl-NL", "publisher": {"@id": BASE + "/#organisatie"},
    }, {
        "@type": "WebPage", "@id": canonical + "#webpagina", "url": canonical, "name": title,
        "description": desc, "inLanguage": "nl-NL", "isPartOf": {"@id": BASE + "/#website"},
        "about": {"@id": BASE + "/#organisatie"},
    }]
    graph += page.get("schema", [])
    ld = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, separators=(",", ":"))

    gtm_head = gtm_body = cookie_banner = cookie_link = ""
    if GTM:
        # Consent Mode v2 (basis): standaard niets meten; pas na 'Accepteren' mag Analytics cookies plaatsen.
        gtm_head = ("<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}"
                    "gtag('consent','default',{ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied',"
                    "analytics_storage:'denied',wait_for_update:500});"
                    # Eerder gemaakte keuze (bijv. "stat,mkt") direct toepassen, voordat Tag Manager laadt.
                    "try{var k=localStorage.getItem('sec-cookies');if(k!==null){var m=k.indexOf('mkt')>-1?'granted':'denied';"
                    "gtag('consent','update',{analytics_storage:k.indexOf('stat')>-1?'granted':'denied',"
                    "ad_storage:m,ad_user_data:m,ad_personalization:m});}}catch(e){}"
                    "</script>\n"
                    "<!-- Google Tag Manager -->\n<script>(function(w,d,s,l,i){w[l]=w[l]||[];w[l].push({'gtm.start':"
                    "new Date().getTime(),event:'gtm.js'});var f=d.getElementsByTagName(s)[0],j=d.createElement(s),"
                    "dl=l!='dataLayer'?'&l='+l:'';j.async=true;j.src='https://www.googletagmanager.com/gtm.js?id='+i+dl;"
                    f"f.parentNode.insertBefore(j,f);}})(window,document,'script','dataLayer','{esc(GTM)}');</script>\n<!-- End Google Tag Manager -->\n")
        gtm_body = (f'<noscript><iframe src="https://www.googletagmanager.com/ns.html?id={esc(GTM)}" height="0" width="0" '
                    'style="display:none;visibility:hidden"></iframe></noscript>\n')
        cookie_banner = f'''<div class="cookie" id="cookie" role="dialog" aria-labelledby="cookie-titel" hidden>
  <div class="cookie-main">
    <p class="cookie-title" id="cookie-titel">Deze website gebruikt cookies</p>
    <p>Wij gebruiken cookies om onze website goed te laten werken, het gebruik ervan te analyseren en onze dienstverlening te verbeteren. Klik op 'Alles accepteren' om akkoord te gaan, of pas uw voorkeuren aan. <a href="/privacy/">Meer informatie</a></p>
  </div>
  <div class="cookie-prefs" hidden>
    <label class="cookie-opt"><span><strong>Noodzakelijk</strong><small>Nodig om de website goed te laten werken.</small></span><input type="checkbox" checked disabled><span class="switch" aria-hidden="true"></span></label>
    <label class="cookie-opt"><span><strong>Statistieken</strong><small>Helpen ons begrijpen hoe bezoekers de website gebruiken.</small></span><input type="checkbox" data-cookie-cat="stat"><span class="switch" aria-hidden="true"></span></label>
    <label class="cookie-opt"><span><strong>Marketing</strong><small>Worden gebruikt om relevante advertenties te tonen.</small></span><input type="checkbox" data-cookie-cat="mkt"><span class="switch" aria-hidden="true"></span></label>
  </div>
  <div class="cookie-actions">
    <button type="button" class="btn btn--gold" data-cookie="alles">Alles accepteren</button>
    <button type="button" class="btn btn--outline" data-cookie="aanpassen">Aanpassen</button>
    <button type="button" class="btn btn--outline" data-cookie="opslaan" hidden>Keuze opslaan</button>
  </div>
</div>
'''
        cookie_link = '<li><button type="button" class="link-button" data-cookie-open>Cookie-instellingen</button></li>'
    gsc = f'<meta name="google-site-verification" content="{esc(GSC)}">\n' if (GSC and url == "/") else ""

    current = ' aria-current="page"'
    nav_links = "".join(
        f'<a href="{u}"{current if (u == url or (u != "/" and url.startswith(u))) else ""}>{esc(n)}</a>'
        for u, n in NAV
    )
    footer_services = "".join(f'<li><a href="{s["url"]}">{esc(s["title"])}</a></li>' for s in SERVICES)

    return f'''<!doctype html>
<html lang="nl">
<head>
{gtm_head}<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="{robots}">
<link rel="canonical" href="{canonical}">
{gsc}<meta property="og:type" content="website">
<meta property="og:locale" content="nl_NL">
<meta property="og:site_name" content="{BIZ["name"]}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{BASE}/assets/img/og-image.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#232427">
<link rel="icon" href="/assets/img/favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="/assets/img/apple-touch-icon.png">
<link rel="preload" href="/assets/fonts/raleway-800.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/assets/fonts/lato-400.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/assets/css/site.css?v={CSS_V}">
<script type="application/ld+json">{ld}</script>
</head>
<body>
{gtm_body}<a class="skip" href="#inhoud">Direct naar de inhoud</a>
<div class="topbar"><div class="wrap">
  <a href="{TEL}">{I["phone"]}{BIZ["phone_display"]}</a>
  <a href="{MAIL}">{I["mail"]}{BIZ["email"]}</a>
</div></div>
<header class="header">
  <div class="wrap">
    <a class="brand" href="/" aria-label="SEC Calculaties – naar de homepage"><img src="/assets/img/logo.png" alt="SEC Calculaties" width="110" height="62"></a>
    <button class="menu-toggle" type="button" aria-expanded="false" aria-controls="site-nav" aria-label="Menu openen">{I["menu"]}</button>
    <nav class="nav" id="site-nav" aria-label="Hoofdmenu">
      {nav_links}
      <a class="btn btn--gold" href="{esc(MAIL_REQUEST)}">Calculatie aanvragen</a>
    </nav>
  </div>
</header>
<main id="inhoud">
{page["body"]}
</main>
<footer class="footer">
  <div class="wrap">
    <div class="footer-grid">
      <div>
        <img class="logo" src="/assets/img/logo.png" alt="SEC Calculaties" width="107" height="60" loading="lazy">
        <p>{esc(ALG["footer_tekst"])}</p>
      </div>
      <div>
        <p class="footer-title">Diensten</p>
        <ul>{footer_services}<li><a href="/afbouwcalculatie-uitbesteden/">Calculatie uitbesteden</a></li></ul>
      </div>
      <div>
        <p class="footer-title">Contact</p>
        <address>
          {BIZ["name"]}<br>{BIZ["street"]}<br>{BIZ["postcode"]} {BIZ["city"]}<br>
          <a href="{TEL}">{BIZ["phone_display"]}</a><br>
          <a href="{MAIL}">{BIZ["email"]}</a>
        </address>
      </div>
      <div>
        <p class="footer-title">Bedrijf</p>
        <ul>
          <li><a href="/over-ons/">Over ons</a></li>
          <li><a href="/contact/">Contact en route</a></li>
          <li><a href="/assets/downloads/algemene-voorwaarden-sec-calculaties.pdf">Algemene voorwaarden (pdf)</a></li>
          <li><a href="/privacy/">Privacy en cookies</a></li>
          {cookie_link}
          <li>KvK {BIZ["kvk"]}</li>
          <li>Btw {BIZ["btw_display"]}</li>
        </ul>
      </div>
    </div>
    <div class="footer-bottom">
      <span>© <span id="year">{datetime.date.today().year}</span> {BIZ["name"]}</span>
      <span>{esc(ALG["footer_slogan"])}</span>
    </div>
  </div>
</footer>
<nav class="actionbar" aria-label="Snel contact">
  <a class="call" href="{TEL}">{I["phone"]}Bellen</a>
  <a class="mail" href="{esc(MAIL_REQUEST)}" data-conversie="mailen">{I["mail"]}Mailen</a>
</nav>
{cookie_banner}<script src="/assets/js/site.js?v={JS_V}" defer></script>
</body>
</html>
'''


# ---------------------------------------------------------------- pagina's
PAGES = []


def faqs_of(c):
    return [(f["vraag"], f["antwoord"]) for f in c.get("faq", []) if f.get("vraag") and f.get("antwoord")]


def other_services(url):
    return f'''<section class="section section--paper">
  <div class="wrap">
    <div class="section-head"><h2>Andere diensten</h2></div>
    {service_cards(exclude=url)}
  </div>
</section>'''


def standard_page(slug, url, file, trail, service=False, tiles=None, extra_after="", cta=None):
    """Pagina met kop, tekstkolom met zijblok, (andere diensten), vragen en contactblok."""
    c = load(f"paginas/{slug}.json")
    faqs = faqs_of(c)
    schema = [breadcrumb_schema(trail)]
    if service:
        schema.append(service_schema(c["label"], c["seo_omschrijving"], url))
    if faqs:
        schema.append(faq_schema(faqs))
    body = f'''{page_hero(trail, c["label"], c["kop"], c["intro"])}
<section class="section">
  <div class="wrap split">
    <div class="prose">
      {md(c.get("inhoud", ""))}
    </div>
    {aside_html(c.get("zijblok_kop") or "Calculatie nodig?")}
  </div>
</section>
{other_services(url) if (service if tiles is None else tiles) else ""}{extra_after}
{faq_html(faqs, c.get("faq_kop") or "Veelgestelde vragen") if faqs else ""}
{cta_html(*(cta or ()))}'''
    PAGES.append({"url": url, "file": file, "title": c["seo_titel"], "description": c["seo_omschrijving"],
                  "schema": schema, "body": body})


# ---- Home
H = load("paginas/home.json")
HOME_FAQ = faqs_of(H)
usp_html = "".join(
    f'<li><img src="/assets/img/mark.png" alt="" width="48" height="48" loading="lazy"><div><h3>{esc(u["titel"])}</h3><p>{esc(u["tekst"])}</p></div></li>'
    for u in H["waarom_punten"]
)
steps_html = "".join(f'<li><h3>{esc(s["titel"])}</h3><p>{esc(s["tekst"])}</p></li>' for s in H["werkwijze_stappen"])
trust_html = "".join(f'<li>{I["check"]}{esc(k)}</li>' for k in H["kenmerken"])
kop_geel = f' <span>{esc(H["kop_geel"])}</span>' if H.get("kop_geel") else ""
PAGES.append({
    "url": "/",
    "file": "index.html",
    "title": H["seo_titel"],
    "description": H["seo_omschrijving"],
    "schema": [faq_schema(HOME_FAQ)] if HOME_FAQ else [],
    "body": f'''<section class="hero">
  <div class="wrap">
    <span class="eyebrow">{esc(H["label"])}</span>
    <h1>{esc(H["kop"])}{kop_geel}</h1>
    <p class="lead">{esc(H["intro"])}</p>
    <div class="btn-row">
      <a class="btn btn--gold" href="{esc(MAIL_REQUEST)}">{I["send"]}{esc(ALG["knop_aanvragen"])}</a>
      <a class="btn btn--ghost" href="{TEL}">{I["phone"]}Bel {BIZ["phone_display"]}</a>
    </div>
    <ul class="trust">{trust_html}</ul>
  </div>
</section>

<section class="section" id="diensten" aria-labelledby="diensten-titel">
  <div class="wrap">
    <div class="section-head">
      <span class="eyebrow">{esc(H["diensten_label"])}</span>
      <h2 id="diensten-titel">{esc(H["diensten_kop"])}</h2>
      <p class="lead">{esc(H["diensten_intro"])}</p>
    </div>
    {service_cards()}
  </div>
</section>

<section class="section section--dark" aria-labelledby="waarom-titel">
  <div class="wrap">
    <div class="section-head">
      <span class="eyebrow">{esc(H["waarom_label"])}</span>
      <h2 id="waarom-titel">{esc(H["waarom_kop"])}</h2>
      <p class="lead">{esc(H["waarom_intro"])}</p>
    </div>
    <ul class="usps">{usp_html}</ul>
  </div>
</section>

<section class="section section--paper" id="werkwijze" aria-labelledby="werkwijze-titel">
  <div class="wrap">
    <div class="section-head">
      <span class="eyebrow">{esc(H["werkwijze_label"])}</span>
      <h2 id="werkwijze-titel">{esc(H["werkwijze_kop"])}</h2>
    </div>
    <ol class="steps">{steps_html}</ol>
  </div>
</section>

<section class="section" aria-labelledby="over-titel">
  <div class="wrap split">
    <div class="prose">
      <span class="eyebrow">{esc(H["over_label"])}</span>
      <h2 id="over-titel">{esc(H["over_kop"])}</h2>
      {md(H["over_tekst"])}
      <p><a class="btn btn--outline" href="/over-ons/">Lees meer over ons</a></p>
    </div>
    {aside_html("Direct contact")}
  </div>
</section>

{faq_html(HOME_FAQ, H.get("faq_kop") or "Veelgestelde vragen") if HOME_FAQ else ""}
{cta_html()}''',
})

# ---- Diensten (overzicht)
D = load("paginas/diensten.json")
PAGES.append({
    "url": "/diensten/",
    "file": "diensten/index.html",
    "title": D["seo_titel"],
    "description": D["seo_omschrijving"],
    "schema": [breadcrumb_schema([("/", "Home"), ("/diensten/", "Diensten")])],
    "body": f'''{page_hero([("/", "Home"), ("/diensten/", "Diensten")], D["label"], D["kop"], D["intro"])}
<section class="section">
  <div class="wrap">
    {service_cards()}
  </div>
</section>
<section class="section section--paper">
  <div class="wrap split">
    <div class="prose">
      {md(D.get("inhoud", ""))}
    </div>
    {aside_html(D.get("zijblok_kop") or "Calculatie nodig?")}
  </div>
</section>
{cta_html()}''',
})

standard_page("metal-stud-calculatie", "/metal-stud-calculatie/", "metal-stud-calculatie/index.html",
              [("/", "Home"), ("/diensten/", "Diensten"), ("/metal-stud-calculatie/", "Metal stud calculatie")], service=True)
standard_page("hoeveelheden-uittrekken", "/hoeveelheden-uittrekken/", "hoeveelheden-uittrekken/index.html",
              [("/", "Home"), ("/diensten/", "Diensten"), ("/hoeveelheden-uittrekken/", "Hoeveelheden uittrekken")], service=True)
standard_page("advies", "/advies-brand-geluid-stabiliteit/", "advies-brand-geluid-stabiliteit/index.html",
              [("/", "Home"), ("/diensten/", "Diensten"), ("/advies-brand-geluid-stabiliteit/", "Advies en alternatieven")], service=True)
standard_page("offertes-en-inkoop", "/offertes-en-inkoop/", "offertes-en-inkoop/index.html",
              [("/", "Home"), ("/diensten/", "Diensten"), ("/offertes-en-inkoop/", "Offertes en inkoop")], service=True)
standard_page("uitbesteden", "/afbouwcalculatie-uitbesteden/", "afbouwcalculatie-uitbesteden/index.html",
              [("/", "Home"), ("/afbouwcalculatie-uitbesteden/", "Afbouwcalculatie uitbesteden")], service=True, tiles=False)
_o = load("paginas/over-ons.json")
standard_page("over-ons", "/over-ons/", "over-ons/index.html", [("/", "Home"), ("/over-ons/", "Over ons")],
              cta=(_o.get("contactblok_kop") or ALG["contactblok_kop"], _o.get("contactblok_tekst") or ALG["contactblok_tekst"]))

standard_page("privacy", "/privacy/", "privacy/index.html", [("/", "Home"), ("/privacy/", "Privacy en cookies")])

# ---- Contact
K = load("paginas/contact.json")
maps_btn = f'<p><a class="btn btn--outline" href="{esc(BIZ["maps"])}" rel="noopener">{I["map"]}Route in Google Maps</a></p>' if BIZ["maps"] else ""
PAGES.append({
    "url": "/contact/",
    "file": "contact/index.html",
    "title": K["seo_titel"],
    "description": K["seo_omschrijving"],
    "schema": [breadcrumb_schema([("/", "Home"), ("/contact/", "Contact")])],
    "body": f'''{page_hero([("/", "Home"), ("/contact/", "Contact")], K["label"], K["kop"], K["intro"])}
<section class="section">
  <div class="wrap">
    <div class="contact-cards">
      <a class="contact-card" href="{TEL}"><span class="icon">{I["phone"]}</span><span class="label">Bellen</span><span class="value">{BIZ["phone_display"]}</span></a>
      <a class="contact-card" href="{MAIL}"><span class="icon">{I["mail"]}</span><span class="label">Mailen</span><span class="value">{BIZ["email"]}</span></a>
      <a class="contact-card" href="{esc(MAIL_REQUEST)}"><span class="icon">{I["send"]}</span><span class="label">Calculatie aanvragen</span><span class="value">{esc(ALG["knop_aanvragen"])}</span></a>
    </div>
  </div>
</section>
<section class="section section--paper">
  <div class="wrap grid grid-2">
    <div class="card">
      <h2>Adres</h2>
      <address style="font-style:normal">{BIZ["name"]}<br>{BIZ["street"]}<br>{BIZ["postcode"]} {BIZ["city"]}</address>
      <p style="margin-top:1rem">{esc(K.get("adres_tekst", ""))}</p>
      {maps_btn}
    </div>
    <div class="card">
      <h2>Bedrijfsgegevens</h2>
      <dl class="dl">
        <dt>KvK</dt><dd>{BIZ["kvk"]}</dd>
        <dt>Btw</dt><dd>{BIZ["btw_display"]}</dd>
        <dt>E-mail</dt><dd><a href="{MAIL}">{BIZ["email"]}</a></dd>
        <dt>Telefoon</dt><dd><a href="{TEL}">{BIZ["phone_display"]}</a></dd>
      </dl>
      <p style="margin-top:1rem"><a href="/assets/downloads/algemene-voorwaarden-sec-calculaties.pdf">Algemene voorwaarden (pdf)</a></p>
    </div>
  </div>
</section>''',
})

# ---- 404
PAGES.append({
    "url": "/404.html",
    "file": "404.html",
    "title": "Pagina niet gevonden | SEC Calculaties",
    "description": "Deze pagina bestaat niet (meer). Ga naar de homepage of neem contact op met SEC Calculaties.",
    "noindex": True,
    "body": f'''{page_hero([("/", "Home"), ("/404.html", "Niet gevonden")], "Foutmelding 404", "Deze pagina bestaat niet (meer)", "Misschien is de pagina verplaatst. Kies hieronder waar u naartoe wilt, of neem direct contact op.")}
<section class="section"><div class="wrap">{service_cards()}<p style="margin-top:2rem"><a class="btn btn--outline" href="/">Naar de homepage</a></p></div></section>''',
})

# ---------------------------------------------------------------- schrijven
def check(page):
    warnings = []
    t, d = page["title"], page["description"]
    if not 30 <= len(t) <= 60:
        warnings.append(f"title {len(t)} tekens")
    if not 110 <= len(d) <= 160:
        warnings.append(f"description {len(d)} tekens")
    return warnings


def with_prefix(markup):
    """Zet interne links (href="/..." en src="/...") om naar de submap van het testadres."""
    if not PREFIX:
        return markup
    return re.sub(r'(href|src)="/(?!/)', lambda m: f'{m.group(1)}="{PREFIX}/', markup)


# Oude WordPress-adressen: GitHub Pages kent geen serverredirects, dus een doorverwijspagina.
OLD_URLS = {
    "over-sec-calculaties/index.html": "/over-ons/",
    "home/index.html": "/",
}


def redirect_page(target):
    url = BASE + target
    local = PREFIX + target
    return (f'<!doctype html><html lang="nl"><head><meta charset="utf-8"><title>Doorverwijzing</title>'
            f'<link rel="canonical" href="{url}"><meta name="robots" content="noindex">'
            f'<meta http-equiv="refresh" content="0; url={local}"></head>'
            f'<body><p>Deze pagina is verplaatst naar <a href="{local}">{url}</a>.</p></body></html>\n')


def main():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    shutil.copytree(os.path.join(SRC, "assets"), os.path.join(OUT, "assets"))
    # Bewerkomgeving (Sveltia CMS) op /admin/
    shutil.copytree(os.path.join(SRC, "admin"), os.path.join(OUT, "admin"))
    for name in ("_headers", "_redirects"):
        p = os.path.join(SRC, name)
        if os.path.exists(p):
            shutil.copy(p, os.path.join(OUT, name))
    # Oude pdf-link van de WordPress-site blijft werken.
    old_pdf = os.path.join(OUT, "wp-content", "uploads", "2021", "06", "Algemene-voorwaarden.pdf")
    os.makedirs(os.path.dirname(old_pdf), exist_ok=True)
    shutil.copy(os.path.join(SRC, "assets", "downloads", "algemene-voorwaarden-sec-calculaties.pdf"), old_pdf)
    for rel, target in OLD_URLS.items():
        p = os.path.join(OUT, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(redirect_page(target))

    seen_titles, seen_desc = set(), set()
    for page in PAGES:
        path = os.path.join(OUT, page["file"])
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(with_prefix(layout(page)))
        w = check(page)
        if page["title"] in seen_titles:
            w.append("dubbele title")
        if page["description"] in seen_desc:
            w.append("dubbele description")
        seen_titles.add(page["title"])
        seen_desc.add(page["description"])
        print(f"  {page['url']:<36} title {len(page['title']):>2} | desc {len(page['description']):>3}" + (f"  ! {', '.join(w)}" if w else ""))

    urls = [p for p in PAGES if not p.get("noindex")]
    sitemap = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for p in urls:
        sitemap.append(f"  <url><loc>{BASE}{p['url']}</loc><lastmod>{TODAY}</lastmod></url>")
    sitemap.append("</urlset>")
    with open(os.path.join(OUT, "sitemap.xml"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(sitemap) + "\n")
    with open(os.path.join(OUT, "robots.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write(("User-agent: *\nDisallow: /\n" if NOINDEX else "User-agent: *\nAllow: /\n") + f"\nSitemap: {BASE}/sitemap.xml\n")
    print(f"Klaar: {len(PAGES)} pagina's in {OUT}")


if __name__ == "__main__":
    main()
