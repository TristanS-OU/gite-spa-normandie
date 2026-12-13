#!/usr/bin/env python3
"""Génère le site du Gîte Spa Normandie (FR + EN) depuis content/ : pages HTML, sitemap.xml, robots.txt, llms.txt.

  python3 optimize_images.py      # une fois : images WebP responsives
  python3 build.py                # construit tout (maquette non indexée)
  python3 build.py NOINDEX=       # version de mise en ligne (indexable)

Toute clé de CONFIG peut être surchargée en ligne de commande (CLE=valeur).
"""
import datetime
import glob
import html
import json
import pathlib
import re
import sys
import urllib.parse

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE))
from site_data import ALTS, CONFIG, GALLERY, HIGHLIGHTS, PAGES, REVIEWS, S, SITES  # noqa: E402

for arg in sys.argv[1:]:
    if "=" in arg:
        k, v = arg.split("=", 1)
        CONFIG[k] = v

C = CONFIG
C["ADRESSE"] = f'{C["RUE"]}, {C["CP"]} {C["VILLE"]}'
SIZES = json.loads((HERE / "images/opt/sizes.json").read_text())
LANGS = ["fr", "en"]
OTHER = {"fr": "en", "en": "fr"}
E = html.escape


def fill(text, lang="fr"):
    for k, v in C.items():
        if isinstance(v, str):
            if lang == "en" and k + "_EN" in C:
                text = text.replace("{{" + k + "}}", C[k + "_EN"])
            text = text.replace("{{" + k + "}}", v)
    return text


def filename(lang, key):
    return PAGES[key][lang]["file"]


def href(frm, to, key, anchor=""):
    f = filename(to, key)
    f = "" if f == "index.html" else f
    if frm == to:
        return (f or "./") + anchor
    return ("en/" + f if to == "en" else "../" + f) + anchor


def abs_url(lang, key, anchor=""):
    f = filename(lang, key)
    path = ("en/" if lang == "en" else "") + ("" if f == "index.html" else f)
    return f"https://{C['DOMAINE']}/{path}{anchor}"


def book_url(lang, which):
    return C["GDF_URL"]      # une seule plateforme de réservation : Gîtes de France


def widths(name):
    return sorted(int(re.search(r"-(\d+)\.webp$", p).group(1)) for p in glob.glob(str(HERE / f"images/opt/{name}-*.webp")))


def pic(name, lang, sizes, root, eager=False, alt=None):
    srcset = ", ".join(f"{root}images/opt/{name}-{w}.webp {w}w" for w in widths(name))
    w, h = SIZES[name]
    alt = ALTS[lang][name] if alt is None else alt
    load = 'fetchpriority="high"' if eager else 'loading="lazy"'
    return (f'<picture><source type="image/webp" srcset="{srcset}" sizes="{sizes}">'
            f'<img src="{root}images/opt/{name}-fallback.jpg" width="{w}" height="{h}" alt="{E(alt, quote=True)}" {load} decoding="async"></picture>')


def book_btns(lang, src, light=False):
    s = S[lang]
    # réservation uniquement sur Gîtes de France (décision du 11/12/2026)
    a = f'<a class="btn btn-primary" href="{book_url(lang, "gdf")}" rel="noopener" data-track="Gîtes de France" data-src="{src}">{s["cta_gdf"]}</a>'
    return f'<div class="btns btns-book{" on-dark" if light else ""}">{a}</div>'


def contact_html(lang, src):
    """Contact direct du propriétaire (mail + téléphone). Rien ne s'affiche tant que TEL / EMAIL sont vides dans
    site_data.py ; sur la page Réservation, le renvoi vers l'annonce Gîtes de France reste alors à la place."""
    fr = lang == "fr"
    if not (C["EMAIL"] or C["TEL"]):
        if src != "reserver":
            return ""
        return ("<p>Pour une question sur le gîte ou sur vos dates, utilisez le lien « Contacter l'agence de réservation » de l'annonce Gîtes de France." if fr else
                "<p>For a question about the cottage or your dates, use the “Contacter l'agence de réservation” (contact the booking agency) link on the Gîtes de France listing.") \
            + (f' Les réponses aux questions les plus courantes sont aussi sur la <a href="{href(lang, lang, "home", "#faq")}">page d\'accueil</a>.</p>' if fr else
               f' Answers to the most common questions are also on the <a href="{href(lang, lang, "home", "#faq")}">home page</a>.</p>')
    ask = "Une question sur le gîte ou sur vos dates ? Écrivez ou appelez le propriétaire." if fr else "A question about the cottage or your dates? Write to or call the owner."
    main_cls, alt_cls = ("btn-secondary", "btn-secondary") if src == "band" else ("btn-primary", "btn-secondary")
    btns = lines = ""
    if C["EMAIL"]:
        subject = urllib.parse.quote("Question sur le gîte" if fr else "Question about the cottage")
        btns += (f'<a class="btn {main_cls}" href="mailto:{C["EMAIL"]}?subject={subject}" data-track="Contact e-mail" data-src="{src}">'
                 f'{"Envoyer un message" if fr else "Send a message"}</a>')
        lines += f'<a href="mailto:{C["EMAIL"]}">{C["EMAIL"]}</a>'
    if C["TEL"]:
        tel = C["TEL_INTL"] or re.sub(r"\s", "", C["TEL"])
        btns += (f'<a class="btn {alt_cls}" href="tel:{tel}" data-track="Contact téléphone" data-src="{src}">'
                 f'{"Appeler" if fr else "Call"}</a>')
        lines += f'<a href="tel:{tel}">{C["TEL"]}</a>'
    return f'<div class="contact"><p>{ask}</p><div class="btns">{btns}</div><p class="contact-lines">{lines}</p></div>'


def route_html(lang):
    s = S[lang]
    items = ""
    for place, t in s["route"]:
        here = ' class="here"' if not t else ""
        items += f'<li{here}><b>{E(place)}</b>{f"<span>{E(t)}</span>" if t else ""}</li>'
    return f'<div class="route"><p class="route-label">{s["route_label"]}</p><ol>{items}</ol></div>'


def faq_html(lang, key="faq"):
    return "".join(f'<details><summary><h3>{E(q)}</h3><span class="tog" aria-hidden="true"></span></summary><p>{E(a)}</p></details>'
                   for q, a in S[lang].get(key, []))


def facts_html(lang):
    return '<dl class="facts">' + "".join(f"<div><dt>{E(a)}</dt><dd>{E(b)}</dd></div>" for a, b in S[lang]["facts"]) + "</dl>"


def dist_html(lang):
    return '<ul class="dist">' + "".join(f"<li><span>{E(a)}</span><b>{E(b)}</b></li>" for a, b in S[lang]["dist"]) + "</ul>"


def who_html(lang):
    return '<div class="who">' + "".join(f"<div><h3>{E(a)}</h3><p>{E(b)}</p></div>" for a, b in S[lang]["who"]) + "</div>"


def gallery_html(lang, root):
    s = S[lang]
    items = ""
    for i, (name, fr, en) in enumerate(GALLERY):
        cap = fr if lang == "fr" else en
        big = max(w for w in widths(name) if w <= 1600)
        w, h = SIZES[name]
        items += (f'<li><button type="button" class="g-item" data-full="{root}images/opt/{name}-{big}.webp" data-w="{w}" data-h="{h}" '
                  f'data-cap="{E(cap, quote=True)}" data-alt="{E(ALTS[lang][name], quote=True)}" aria-label="{s["gal_open"]} : {E(cap, quote=True)}">'
                  f'{pic(name, lang, "(min-width:1080px) 20vw, (min-width:720px) 30vw, 50vw", root)}</button></li>')
    dialog = (f'<dialog class="lightbox" aria-label="{E(s["gal_open"])}"><figure><img alt=""><figcaption><span class="lb-cap"></span><span class="lb-count"></span></figcaption></figure>'
              f'<button type="button" class="lb-btn lb-prev" aria-label="{s["gal_prev"]}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg></button>'
              f'<button type="button" class="lb-btn lb-next" aria-label="{s["gal_next"]}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 5l7 7-7 7"/></svg></button>'
              f'<button type="button" class="lb-btn lb-close" aria-label="{s["close"]}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg></button></dialog>')
    return f'<ul class="gallery" data-of="{s["gal_of"]}">{items}</ul>{dialog}'


def map_html(lang):
    """Carte Google Maps en deux temps : rien n'est chargé chez Google (ni cookies) avant le clic du visiteur."""
    s = S[lang]
    q = urllib.parse.quote_plus(C["ADRESSE"] + ", France")
    hl = "fr" if lang == "fr" else "en"
    embed = f"https://maps.google.com/maps?q={q}&amp;z=11&amp;hl={hl}&amp;output=embed"
    return (f'<div class="map gmap" data-src="{embed}" data-title="{E(s["map_title"], quote=True)}">'
            f'<button type="button" class="gmap-load">{s["map_load"]}</button><p class="gmap-note">{s["map_note"]}</p></div>'
            f'<p class="map-links"><a href="https://www.google.com/maps/search/?api=1&amp;query={q}" rel="noopener" target="_blank" data-track="Carte">{s["map_big"]}</a>'
            f'<a href="https://www.google.com/maps/dir/?api=1&amp;destination={q}" rel="noopener" target="_blank" data-track="Itineraire">{s["map_route"]}</a></p>')


def sites_map_html(lang):
    """Carte interactive (Leaflet + OpenStreetMap), chargée seulement quand elle arrive à l'écran."""
    home = {"name": C["BRAND"], "lat": float(C["LAT"]), "lon": float(C["LON"])}
    sites = [{"name": fr if lang == "fr" else en, "t": t, "lat": la, "lon": lo} for fr, en, t, la, lo in SITES]
    data = E(json.dumps({"home": home, "sites": sites, "route": S[lang]["map_route"] + " depuis le gîte" if lang == "fr" else "Directions from the cottage"}, ensure_ascii=False), quote=True)
    label = "Carte des sorties autour du gîte" if lang == "fr" else "Map of places to visit around the cottage"
    cap = ("Le gîte et les sorties de cette page. Touchez un point pour voir le temps de trajet et l'itinéraire Google Maps."
           if lang == "fr" else "The cottage and the places on this page. Tap a point for the driving time and Google Maps directions.")
    return (f'<figure class="sites-map"><div class="sites-map-box" id="sites-map" data-map="{data}" role="region" aria-label="{label}"></div>'
            f'<figcaption>{cap}</figcaption></figure>')


def plan_svg(lang):
    """Coupe de la longère : l'étage à vivre sous le toit, l'espace bien-être au rez-de-chaussée."""
    if lang == "fr":
        t, d = "Coupe de la longère", "À l'étage : pièce de vie, cuisine, deux chambres et salle d'eau. Au rez-de-chaussée : l'entrée et l'espace bien-être de 80 m²."
        up = ["Étage", "Pièce de vie et cuisine, poêle à bois", "Deux chambres, salle d'eau"]
        down = ["Rez-de-chaussée", "Espace bien-être de 80 m²", "Jacuzzi, spa de nage, sauna"]
    else:
        t, d = "Cross-section of the longhouse", "Upstairs: living space, kitchen, two bedrooms and shower room. Ground floor: entrance and the 80 m² wellness area."
        up = ["Upstairs", "Living space and kitchen, wood stove", "Two bedrooms, shower room"]
        down = ["Ground floor", "80 m² wellness area", "Hot tub, swim spa, sauna"]
    studs = "".join(f'<path d="M{x} 212V300"/>' for x in range(88, 600, 44))
    braces = "".join(f'<path d="M{x} 300L{x + 44} 212"/>' for x in (132, 352, 528))
    return f'''<svg class="plan" viewBox="0 0 640 330" role="img" aria-labelledby="plan-t plan-d">
<title id="plan-t">{t}</title><desc id="plan-d">{d}</desc>
<g class="p-line"><path d="M20 212L132 36H508L620 212"/><path d="M44 212H596V300H44Z"/>{studs}{braces}
<path d="M246 36V20h24v16M400 36V20h24v16"/><path d="M8 300H632"/></g>
<rect class="p-water" x="384" y="262" width="132" height="22" rx="11"/>
<g class="p-text"><text x="160" y="104" class="p-h">{E(up[0])}</text><text x="160" y="132">{E(up[1])}</text><text x="160" y="156">{E(up[2])}</text></g>
<g class="p-text p-text-dn"><text x="60" y="318" class="p-h">{E(down[0])}</text><text x="{200 if lang == "fr" else 170}" y="318">{E(down[1])}{" : " if lang == "fr" else ": "}{E(down[2]).lower()}</text></g>
</svg><dl class="plan-legend" aria-hidden="true"><div><dt>{E(up[0])}</dt><dd>{E(up[1])}. {E(up[2])}.</dd></div><div><dt>{E(down[0])}</dt><dd>{E(down[1])}. {E(down[2])}.</dd></div></dl>'''


def expand(content, lang, root):
    content = re.sub(r"\{\{PIC:([\w-]+)\|([^}]+)\}\}", lambda m: pic(m.group(1), lang, m.group(2), root), content)
    content = re.sub(r"\{\{L:(\w+)(#[\w-]+)?\}\}", lambda m: href(lang, lang, m.group(1), m.group(2) or ""), content)
    content = re.sub(r"\{\{CONTACT:(\w+)\}\}", lambda m: contact_html(lang, m.group(1)), content)
    content = re.sub(r"\{\{BOOK:(\w+)\}\}", lambda m: book_btns(lang, m.group(1)), content)
    rep = {"FAQ_HTML": faq_html(lang), "FAQ_SPA_HTML": faq_html(lang, "faq_spa"), "FAQ_GITE_HTML": faq_html(lang, "faq_gite"), "FACTS_HTML": facts_html(lang), "DIST_HTML": dist_html(lang), "WHO_HTML": who_html(lang),
           "GALLERY_HTML": gallery_html(lang, root), "DISPO_HTML": dispo_html(lang, root), "MAP_HTML": map_html(lang), "ROUTE_HTML": route_html(lang), "PLAN_SVG": plan_svg(lang),
           "SITES_MAP": sites_map_html(lang), "URL_GDF": book_url(lang, "gdf")}
    for k, v in rep.items():
        content = content.replace("{{" + k + "}}", v)
    return content


def logo_html(root):
    """Logo du propriétaire : version verte (fond ivoire) et version claire (sur la photo).
    Sur petit écran, le logo complet empilé (maison au-dessus du nom), plus lisible que la version en ligne."""
    def one(cls, full, name):
        return (f'<picture class="logo {cls}"><source media="(max-width: 480px)" srcset="{root}assets/{name}">'
                f'<img src="{root}assets/{full}" width="618" height="96" alt=""></picture>')
    return one("logo-dark", "logo.png", "logo-complet.png") + one("logo-light", "logo-clair.png", "logo-clair-complet.png")


def nav_html(lang, key, over=False, root=""):
    s = S[lang]
    items = "".join(f'<a href="{href(lang, lang, k)}"{" aria-current=\"page\"" if k == key else ""}>{label}</a>' for label, k in s["nav"])
    toggle = "".join(f'<a href="{href(lang, l, key)}" lang="{l}" hreflang="{l}" aria-label="{S[l]["lang_name"]}"'
                     f'{" aria-current=\"true\"" if l == lang else ""} data-track="Langue">{l.upper()}</a>' for l in LANGS)
    return (f'<header class="top{" over" if over else ""}"><div class="wrap nav">'
            f'<a class="brand" href="{href(lang, lang, "home")}" aria-label="{s["brand_aria"]}">{logo_html(root)}<span class="logo-rail"><img class="lr-dark" src="{root}assets/logo-complet.png" width="640" height="364" alt=""><img class="lr-light" src="{root}assets/logo-clair-complet.png" width="640" height="364" alt=""></span></a>'
            f'<nav aria-label="{s["nav_label"]}" class="menu" id="menu">{items}</nav>'
            f'<div class="nav-end"><div class="lang" role="group" aria-label="{s["lang_label"]}">{toggle}</div>'
            f'<a class="btn btn-outline btn-sm" href="{book_url(lang, "gdf")}" rel="noopener" data-track="Gîtes de France" data-src="menu">{s["book"]}</a>'
            f'<button class="burger" type="button" aria-expanded="false" aria-controls="menu" data-open="{s["menu"]}" data-close="{s["close"]}">{s["menu"]}</button></div>'
            f'</div></header>')


def page_head(lang, key, meta, root):
    s = S[lang]
    crumbs = (f'<nav class="crumbs" aria-label="{s["crumbs"]}"><ol><li><a href="{href(lang, lang, "home")}">{s["home_crumb"]}</a></li>'
              f'<li aria-current="page">{meta["crumb"]}</li></ol></nav>')
    sub = f'<p class="lede">{meta["sub"]}</p>' if meta.get("sub") else ""
    if not meta.get("hero"):
        return f'<div class="wrap page-head">{crumbs}<div class="ph-grid"><h1>{meta["h1"]}</h1>{sub}</div></div>'
    img = pic(meta["hero"], lang, "100vw", root, eager=True, alt=meta["hero_alt"])
    eyebrow = f'<p class="eyebrow">{C["NOM"]}</p>'
    return (f'<section class="page-hero"><figure class="page-photo">{img}</figure>'
            f'<div class="wrap ph-in"><div class="hero-card">{crumbs}{eyebrow}<h1>{meta["h1"]}</h1></div></div></section>'
            + (f'<div class="wrap page-lede">{sub}</div>' if sub else ""))


def aside_html(lang, key):
    s = S[lang]
    rel = "".join(f'<li><a href="{href(lang, lang, k)}">{PAGES[k][lang]["crumb"]}</a></li>'
                  for k in ("spa", "gite", "alentours", "acces", "reserver") if k != key)
    return (f'<aside class="aside"><div class="box box-book"><h2>{s["aside_h"]}</h2><p>{s["aside_p"]}</p>{book_btns(lang, "aside")}</div>'
            f'<div class="box"><h2>{s["aside_more"]}</h2><ul>{rel}</ul></div></aside>')


def mbook_html(lang):
    s = S[lang]
    return (f'<div class="m-book" aria-label="{s["aside_h"]}" role="region">'
            f'<a class="btn btn-primary" href="{book_url(lang, "gdf")}" rel="noopener" data-track="Gîtes de France" data-src="barre-mobile">{s["cta_gdf"]}</a></div>')


def footer_html(lang, root=""):
    s = S[lang]
    pages = "".join(f'<li><a href="{href(lang, lang, k)}">{PAGES[k][lang]["crumb"]}</a></li>' for k in ("home", "spa", "gite", "alentours", "acces"))
    contact = ""
    if C["TEL"]:
        contact += f'<a href="tel:{C["TEL_INTL"]}">{C["TEL"]}</a>'
    if C["EMAIL"]:
        contact += f'<a href="mailto:{C["EMAIL"]}">{C["EMAIL"]}</a>'
    reg = f'<li>{s["reg"]} : {C["REG_NUM"]}</li>' if C["REG_NUM"] else ""
    social = "".join(f'<li><a href="{u}" rel="me noopener">{n}</a></li>' for n, u in (("Google", C["GBP_URL"]), ("Instagram", C["INSTAGRAM"]), ("Facebook", C["FACEBOOK"])) if u)
    return (f'<footer class="site-foot"><div class="wrap"><div class="foot">'
            f'<div class="foot-id"><p class="brand"><img src="{root}assets/logo-clair-complet.png" width="640" height="364" alt="{C["BRAND"]}" loading="lazy"></p><address>{C["RUE"]}<br>{C["CP"]} {C["VILLE"]}<br>{C["DEPARTEMENT"]}, {C["REGION"]}{contact}</address></div>'
            f'<div><h2>{s["foot_pages"]}</h2><ul>{pages}</ul></div>'
            f'<div><h2>{s["foot_book"]}</h2><ul><li><a href="{book_url(lang, "gdf")}" rel="noopener" data-track="Gîtes de France" data-src="footer">Gîtes de France</a></li>'
            f'<li><a href="{href(lang, lang, "reserver")}">{PAGES["reserver"][lang]["crumb"]}</a></li></ul></div>'
            f'<div><h2>{s["foot_info"]}</h2><ul><li>{s["label"]}</li>{reg}<li><a href="{href(lang, lang, "mentions")}">{PAGES["mentions"][lang]["crumb"]}</a></li>{social}</ul></div></div>'
            f'<div class="foot-bottom"><p>© {C["ANNEE"]} {C["NOM"]}. {s["foot_note"]}</p><p>{fill(s["updated"], lang)}</p></div></div></footer>')


def jsonld(lang, key, meta):
    s = S[lang]
    lat, lon = float(C["LAT"]), float(C["LON"])
    biz_id = f"https://{C['DOMAINE']}/#gite"
    graph = []
    if key == "home":
        biz = {
            "@type": "VacationRental", "@id": biz_id, "name": C["NOM"], "description": s["biz_desc"],
            "url": abs_url(lang, "home"), "inLanguage": lang,
            "logo": f"https://{C['DOMAINE']}/assets/icon-512.png",
            "image": [f"https://{C['DOMAINE']}/images/opt/{n}-1600.webp" for n in ("longere-jardin", "spa-vue-ensemble", "spa-bain-a-remous", "salon-poele", "chambre-mezzanine", "facade-longere")],
            "address": {"@type": "PostalAddress", "streetAddress": C["RUE"], "postalCode": C["CP"], "addressLocality": C["VILLE"],
                        "addressRegion": C["REGION"], "addressCountry": "FR"},
            "geo": {"@type": "GeoCoordinates", "latitude": lat, "longitude": lon},
            "hasMap": f"https://www.openstreetmap.org/?mlat={lat}&mlon={lon}",
            "checkinTime": "16:00", "checkoutTime": "10:00", "petsAllowed": False, "smokingAllowed": False,
            "starRating": {"@type": "Rating", "ratingValue": int(C["EPIS"]), "author": {"@type": "Organization", "name": "Gîtes de France"}},
            "amenityFeature": [{"@type": "LocationFeatureSpecification", "name": n, "value": True} for n in s["amenities"]],
            "containsPlace": {"@type": "Accommodation", "additionalType": "EntirePlace", "name": s["house_name"],
                              "numberOfBedrooms": int(C["CHAMBRES"]), "numberOfBathroomsTotal": 1,
                              "occupancy": {"@type": "QuantitativeValue", "value": int(C["CAPACITE"])},
                              "bed": {"@type": "BedDetails", "numberOfBeds": int(C["LITS"]), "typeOfBed": "Single"}},
            "sameAs": [C["GDF_URL"]] + [u for u in (C["GBP_URL"], C["INSTAGRAM"], C["FACEBOOK"]) if u],
            "potentialAction": {"@type": "ReserveAction", "target": C["GDF_URL"]},
        }
        if C["TEL_INTL"]:
            biz["telephone"] = C["TEL_INTL"]
        graph.append(biz)
        graph.append({"@type": "FAQPage", "inLanguage": lang,
                      "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in s["faq"]]})
        crumbs = [(s["home_crumb"], abs_url(lang, "home"))]
    else:
        graph.append({"@type": "WebPage", "@id": abs_url(lang, key) + "#page", "url": abs_url(lang, key), "name": meta["title"],
                      "description": meta["desc"], "inLanguage": lang, "about": {"@id": biz_id}, "dateModified": datetime.date.today().isoformat()})
        page_faq = s.get({"spa": "faq_spa", "gite": "faq_gite"}.get(key, ""))
        if page_faq:
            graph.append({"@type": "FAQPage", "inLanguage": lang,
                          "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in page_faq]})
        crumbs = [(s["home_crumb"], abs_url(lang, "home")), (meta["crumb"], abs_url(lang, key))]
    graph.append({"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(crumbs)]})
    return json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, indent=1)


def head_html(lang, key, meta, root):
    s = S[lang]
    alts = "".join(f'<link rel="alternate" hreflang="{l}" href="{abs_url(l, key)}">' for l in LANGS)
    alts += f'<link rel="alternate" hreflang="x-default" href="{abs_url("fr", key)}">'
    hero = HOME_HERO if key == "home" else meta.get("hero")
    preload = ""
    if hero:
        srcset = ", ".join(f"{root}images/opt/{hero}-{w}.webp {w}w" for w in widths(hero))
        isz = "100vw"
        preload = f'<link rel="preload" as="image" type="image/webp" imagesrcset="{srcset}" imagesizes="{isz}" fetchpriority="high">'
    analytics = ""
    if C["PLAUSIBLE_DOMAIN"]:
        analytics = ('<script>window.plausible=window.plausible||function(){(window.plausible.q=window.plausible.q||[]).push(arguments)}</script>'
                     f'<script defer data-domain="{C["PLAUSIBLE_DOMAIN"]}" src="https://plausible.io/js/script.tagged-events.js"></script>')
    gsc = f'<meta name="google-site-verification" content="{C["GSC_TOKEN"]}">' if C["GSC_TOKEN"] else ""
    robots = "noindex, nofollow" if C["NOINDEX"] else "index, follow, max-image-preview:large"
    og_img = f"https://{C['DOMAINE']}/images/opt/{hero or 'longere-jardin'}-1200.webp"
    title = meta["title"] if key != "home" else f'{meta["title"]} | {C["NOM"]}'
    return f'''<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(meta["desc"], quote=True)}">
<link rel="canonical" href="{abs_url(lang, key)}">
{alts}
<meta name="robots" content="{robots}">
<meta name="geo.region" content="{C["GEO_REGION"]}"><meta name="geo.placename" content="{C["VILLE"]}"><meta name="geo.position" content="{C["LAT"]};{C["LON"]}"><meta name="ICBM" content="{C["LAT"]}, {C["LON"]}">
<meta name="theme-color" content="#263d30">
{gsc}
<meta property="og:type" content="website"><meta property="og:site_name" content="{C["NOM"]}"><meta property="og:locale" content="{s["og_locale"]}"><meta property="og:locale:alternate" content="{S[OTHER[lang]]["og_locale"]}">
<meta property="og:title" content="{E(title, quote=True)}"><meta property="og:description" content="{E(meta["desc"], quote=True)}">
<meta property="og:url" content="{abs_url(lang, key)}"><meta property="og:image" content="{og_img}">
<meta name="twitter:card" content="summary_large_image">
<link rel="preload" as="font" type="font/woff2" href="{root}fonts/montserrat-var.woff2" crossorigin>
<link rel="preload" as="font" type="font/woff2" href="{root}fonts/playfair-display-var.woff2" crossorigin>
{preload}
<link rel="icon" href="{root}assets/favicon-32.png" type="image/png" sizes="32x32">
<link rel="icon" href="{root}assets/favicon-48.png" type="image/png" sizes="48x48">
<link rel="apple-touch-icon" href="{root}assets/apple-touch-icon.png">
<link rel="stylesheet" href="{root}assets/style.css?v={ASSET_V["style.css"]}">
<script>if(!matchMedia("(prefers-reduced-motion: reduce)").matches)document.documentElement.classList.add("anim")</script>
{analytics}
<script type="application/ld+json">
{jsonld(lang, key, meta)}
</script>'''


HERO_SIZES = "100vw"
# empreinte des fichiers : un navigateur ne réutilise jamais un ancien style.css / app.js après une mise à jour
import hashlib as _hl
ASSET_V = {n: _hl.md5((HERE / "assets" / n).read_bytes()).hexdigest()[:8] for n in ("style.css", "app.js")}

HOME_HERO = "spa-vue-ensemble"   # « page de garde » choisie par le propriétaire


def reviews_html(lang):
    """Banderole de cartes qui défile seule (sans lien avec le défilement de la page).
    Avis réels uniquement ; tant qu'il y en a moins de 3, des cartes « atouts du gîte » complètent la rangée."""
    fr = lang == "fr"
    out_of = "sur 5" if fr else "out of 5"
    tr = "" if fr else " · translated from French"
    q1, q2 = ("«\u00a0", "\u00a0»") if fr else ("“", "”")
    revs = [f'<li class="rev"><figure><p class="stars" role="img" aria-label="{r["note"]} {out_of}">{"★" * int(r["note"])}</p>'
            f'<blockquote><p>{q1}{E(r["text_" + lang])}{q2}</p></blockquote>'
            f'<figcaption>{E(r["name"])} · {E(r["source"])} · {E(r["date_" + lang])}{tr}</figcaption></figure></li>' for r in REVIEWS]
    if len(revs) >= 3:
        cards, title = revs, ("Ils ont séjourné au gîte" if fr else "What our guests say")
    else:
        tag = "Le gîte" if fr else "The cottage"
        feats = [f'<li class="rev feat"><div><p class="tag">{tag}</p><p class="ft">{E(a)}</p><p class="fs">{E(b)}</p></div></li>'
                 for a, b in HIGHLIGHTS[lang]]
        half = len(feats) // 2
        cards = revs + feats[:half] + revs + feats[half:] if revs else feats  # chaque avis revient deux fois par tour
        title = "Avis et atouts du gîte" if fr else "Guest reviews and highlights"
    items = "".join(cards)
    return (f'<section class="reviews has-reviews" aria-labelledby="h-reviews"><h2 class="reviews-head wrap" id="h-reviews">{title}</h2>'
            f'<div class="marquee-wrap"><div class="marquee"><ul>{items}</ul><ul aria-hidden="true">{items}</ul></div></div></section>')


def bookbar_html(lang):
    """Barre sous la photo d'accueil : les disponibilités se consultent sur le calendrier Gîtes de France.
    Quand le calendrier du site est branché (liens iCal), le bouton y descend directement (voir app.js)."""
    fr = lang == "fr"
    title, sub, cta = (("Voir les disponibilités", "Calendrier mois par mois · ouvert de mars à décembre", "Voir le calendrier") if fr
                       else ("Check availability", "Month-by-month calendar · open March to December", "See the calendar"))
    return (f'<div class="bookbar" role="region" aria-label="{title}">'
            f'<div class="bb-txt"><p class="bb-t">{title}</p><p class="bb-s">{sub}</p></div>'
            f'<a class="btn btn-primary bb-btn bb-cal" href="{book_url(lang, "gdf")}" rel="noopener" data-track="Gîtes de France" data-src="barre-accueil">{cta}</a>'
            f'</div>')


def dispo_html(lang, root):
    """Calendrier des disponibilités, mois par mois, alimenté par le calendrier Gîtes de France (export iCal du propriétaire),
    lu par dispo.php sur l'hébergement IONOS. Caché tant qu'aucune donnée n'est disponible : jamais de dates inventées."""
    fr = lang == "fr"
    L = (dict(eyebrow="Disponibilités", h2="Choisissez vos dates <em>sur le calendrier</em>",
              intro="Les nuits barrées sont déjà réservées. Le gîte est fermé en janvier et février.",
              free="Libre", booked="Réservé", closed="Fermé", prev="Mois précédent", next="Mois suivant",
              upd="Calendrier mis à jour", gdf="Réserver sur Gîtes de France",
              days="lu ma me je ve sa di", locale="fr-FR") if fr else
         dict(eyebrow="Availability", h2="Pick your dates <em>on the calendar</em>",
              intro="Struck-through nights are already booked. The cottage is closed in January and February.",
              free="Free", booked="Booked", closed="Closed", prev="Previous month", next="Next month",
              upd="Calendar updated", gdf="Book on Gîtes de France",
              days="Mo Tu We Th Fr Sa Su", locale="en-GB"))
    return (f'<section class="sec dispo" id="disponibilites" aria-labelledby="h-dispo" hidden '
            f'data-src="{root}dispo.php" '
            f'data-locale="{L["locale"]}" data-days="{L["days"]}" data-upd="{L["upd"]}">'
            f'<div class="wrap"><div class="sec-head"><p class="eyebrow">{L["eyebrow"]}</p><h2 id="h-dispo">{L["h2"]}</h2><p>{L["intro"]}</p></div>'
            f'<div class="cal" aria-live="polite">'
            f'<div class="cal-nav"><button type="button" class="cal-prev" aria-label="{L["prev"]}">←</button>'
            f'<button type="button" class="cal-next" aria-label="{L["next"]}">→</button></div>'
            f'<div class="cal-months"></div>'
            f'<div class="cal-foot"><ul class="cal-key"><li class="k-free">{L["free"]}</li><li class="k-booked">{L["booked"]}</li><li class="k-closed">{L["closed"]}</li></ul>'
            f'<p class="cal-upd"></p></div>'
            f'<div class="btns"><a class="btn btn-primary" href="{book_url(lang, "gdf")}" rel="noopener" data-track="Gîtes de France" data-src="calendrier">{L["gdf"]}</a></div>'
            f'</div></div></section>')


def home_hero(lang, root):
    if lang == "fr":
        eyebrow = "Saint-Ouen-du-Breuil · Pays de Caux"
        h1 = ('Gîte avec spa privatif <em>en Normandie</em><span class="vh"> : </span>'
              '<span class="h1-sub">une parenthèse de bien-être au cœur du pays de Caux</span>')
        tags = "Spa de nage · Jacuzzi · Sauna finlandais"
        intro = ("Une longère normande pour cinq, à 30 minutes de Rouen et à deux pas de la côte d'Albâtre. "
                 "Classée Gîtes de France 3 épis.")
        down = "Découvrir"
    else:
        eyebrow = "Saint-Ouen-du-Breuil · Pays de Caux"
        h1 = ('Normandy cottage with <em>a private spa</em><span class="vh">: </span>'
              '<span class="h1-sub">a wellness retreat in the heart of the Pays de Caux</span>')
        tags = "Swim spa · Hot tub · Finnish sauna"
        intro = ("A Norman longhouse for five, 30 minutes from Rouen and close to the Alabaster Coast. "
                 "Rated 3 ears of wheat by Gîtes de France.")
        down = "Discover"
    return (f'<section class="hero" aria-labelledby="h1">'
            f'<div class="hero-media">{pic(HOME_HERO, lang, HERO_SIZES, root, eager=True)}</div>'
            f'<div class="hero-in"><div class="hero-card"><p class="eyebrow">{eyebrow}</p><h1 id="h1">{h1}</h1>'
            f'<p class="hero-tags">{tags}</p><p class="hero-intro">{intro}</p></div>'
            f'<a class="hero-down" href="#bienvenue">{down}</a></div></section>'
            f'<div class="wrap bookbar-wrap">{bookbar_html(lang)}</div>'
            f'<div class="wrap">{route_html(lang)}</div>')  # banderole d'avis retirée : remettre {reviews_html(lang)} ici pour la réactiver


def typo(page, lang):
    """Dans <main> : espace insécable avant : ? ! ; (français) et « bien-être » jamais coupé dans un titre."""
    head, rest = page.split('<main id="main">', 1)
    main, tail = rest.split("</main>", 1)
    if lang == "fr":
        main = re.sub(r">([^<]+)<", lambda m: ">" + re.sub(r" ([:?!;])", "\u00a0\\1", m.group(1)) + "<", main)
    main = re.sub(r"(<h[1-3][^>]*>)(.*?)(</h[1-3]>)",
                  lambda m: m.group(1) + m.group(2).replace("bien-être", '<span class="nw">bien-être</span>') + m.group(3), main, flags=re.S)
    return head + '<main id="main">' + main + "</main>" + tail


def render(lang, key):
    meta = {k: fill(v, lang) if isinstance(v, str) else v for k, v in PAGES[key][lang].items()}
    root = "../" if lang == "en" else ""
    s = S[lang]
    content = expand((HERE / "content" / lang / (meta["content"] + ".html")).read_text(encoding="utf-8"), lang, root)
    if key == "home":
        main = home_hero(lang, root) + content
    elif key in ("reserver", "mentions"):
        main = page_head(lang, key, meta, root) + f'<div class="wrap article single"><div class="prose">{content}</div></div>'
    else:
        main = page_head(lang, key, meta, root) + f'<div class="wrap article"><div class="prose">{content}</div>{aside_html(lang, key)}</div>'
    page = f'''<!DOCTYPE html>
<html lang="{lang}" data-page="{key}">
<head>
{head_html(lang, key, meta, root)}
</head>
<body>
<a class="skip" href="#main">{s["skip"]}</a>
{nav_html(lang, key, over=key == "home" or bool(meta.get("hero")), root=root)}
<main id="main">
{main}
</main>
{mbook_html(lang)}
{footer_html(lang, root)}
<script src="{root}assets/app.js?v={ASSET_V["app.js"]}" defer></script>
</body>
</html>
'''
    page = fill(page, lang)
    page = typo(page, lang)
    left = sorted(set(re.findall(r"\{\{([^{}]+)\}\}", page)))
    if left:
        sys.exit(f"[{lang}/{key}] variables non remplacées : {', '.join(left)}")
    out = HERE / ("en" if lang == "en" else "") / filename(lang, key)
    out.parent.mkdir(exist_ok=True)
    out.write_text(page, encoding="utf-8")
    return out


written = [render(l, k) for l in LANGS for k in PAGES]

d = C["DOMAINE"]
today = datetime.date.today().isoformat()
urls = ""
for k in PAGES:
    for l in LANGS:
        alts = "".join(f'<xhtml:link rel="alternate" hreflang="{a}" href="{abs_url(a, k)}"/>' for a in LANGS)
        alts += f'<xhtml:link rel="alternate" hreflang="x-default" href="{abs_url("fr", k)}"/>'
        urls += f"  <url><loc>{abs_url(l, k)}</loc><lastmod>{today}</lastmod>{alts}</url>\n"
(HERE / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + urls + "</urlset>\n", encoding="utf-8")

if C["NOINDEX"]:
    robots = "User-agent: *\nDisallow: /\n"
else:
    # moteurs de recherche et assistants IA (GEO) : tout est autorisé
    bots = ["Googlebot", "Bingbot", "OAI-SearchBot", "ChatGPT-User", "GPTBot", "PerplexityBot", "Perplexity-User",
            "ClaudeBot", "Claude-SearchBot", "Claude-User", "Google-Extended", "Applebot-Extended", "Amazonbot", "DuckAssistBot", "MistralAI-User"]
    robots = "".join(f"User-agent: {b}\nAllow: /\n\n" for b in bots) + f"User-agent: *\nAllow: /\n\nSitemap: https://{d}/sitemap.xml\n"
(HERE / "robots.txt").write_text(robots, encoding="utf-8")

fr, en = S["fr"], S["en"]
llms = (f"# {C['NOM']}\n\n"
        f"> {fr['biz_desc']}\n> {en['biz_desc']}\n\n"
        "## Fiche pratique\n" + "".join(f"- {a} : {b}\n" for a, b in fr["facts"]) +
        f"- Réservation : Gîtes de France ({C['GDF_URL']})\n\n"
        "## Temps de trajet en voiture (environ)\n" + "".join(f"- {a} : {b}\n" for a, b in fr["dist"]) +
        "- Paris : 2 h\n\n"
        "## Questions fréquentes\n" + "".join(f"- {q} {a}\n" for q, a in fr["faq"]) +
        "\n## Questions sur le spa privatif\n" + "".join(f"- {q} {a}\n" for q, a in fr.get("faq_spa", [])) +
        "\n## Questions sur le gîte\n" + "".join(f"- {q} {a}\n" for q, a in fr.get("faq_gite", [])) +
        "\n## Key facts (English)\n" + "".join(f"- {a}: {b}\n" for a, b in en["facts"]) +
        f"\n## Pages\n" + "".join(f"- [{PAGES[k][l]['crumb']}]({abs_url(l, k)})\n" for l in LANGS for k in PAGES if k != "mentions") +
        f"\nInformations mises à jour en {C['MAJ']}.\n")
(HERE / "llms.txt").write_text(llms, encoding="utf-8")
print("OK →", len(written), "pages, sitemap.xml, robots.txt, llms.txt", "(noindex)" if C["NOINDEX"] else "(indexable)")
