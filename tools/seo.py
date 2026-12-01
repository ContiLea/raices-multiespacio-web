#!/usr/bin/env python3
"""SEO y GEO técnico de Raíces Multiespacio.

Uso (desde la raíz del repo):  python3 tools/seo.py

Es idempotente: se puede correr las veces que haga falta. Correlo después de
regenerar cualquier página (tools/blog.py ya lo llama al final). Hace esto en
todas las páginas .html publicadas:

- title corto (menos de ~60 caracteres) para que Google no lo corte
- meta robots con max-image-preview:large y max-snippet:-1
- hreflang es-AR y x-default
- og:image:width/height y twitter:image:alt cuando faltan
- logo liviano (WebP de 600 px) en lugar del PNG de 2363 px, y favicons chicos
- datos estructurados: el salón (EventVenue/LocalBusiness) completo en la home,
  WebSite, y en cada página interna el salón resumido + Service o Article
"""
import glob, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://raicesmultiespacio.com"
VENUE_ID = SITE + "/#raices"
WEBSITE_ID = SITE + "/#website"
WEBSITE_REF = {"@type": "WebSite", "@id": WEBSITE_ID, "name": "Raíces Multiespacio", "url": SITE + "/"}

TITLES = {
    "index.html": "Raíces Multiespacio · Salón de eventos en Corrientes",
    "casamientos.html": "Salón para casamientos en Corrientes · Raíces Multiespacio",
    "cumpleanos.html": "Salón de cumpleaños y 15 en Corrientes · Raíces Multiespacio",
    "eventos-corporativos.html": "Eventos corporativos en Corrientes · Raíces Multiespacio",
    "talleres-y-retiros.html": "Talleres y retiros en Corrientes · Raíces Multiespacio",
    "guia-elegir-salon-corrientes.html": "Cómo elegir salón de eventos en Corrientes: guía práctica",
    "blog/index.html": "Blog: ideas para tu evento en Corrientes · Raíces Multiespacio",
    "blog/checklist-cumple-de-15-corrientes.html": "Checklist para un cumple de 15 en Corrientes · Raíces",
    "blog/evento-verano-corrientes-calor-lluvia.html": "Evento en verano en Corrientes: calor y lluvia · Raíces",
}

# Páginas internas por tipo de evento -> Service
SERVICES = {
    "casamientos.html": ("Alquiler de salón para casamientos", "Salón para casamientos"),
    "cumpleanos.html": ("Alquiler de salón para cumpleaños y quinceañeros", "Salón para cumpleaños"),
    "eventos-corporativos.html": ("Alquiler de salón para eventos corporativos", "Salón para eventos corporativos"),
    "talleres-y-retiros.html": ("Alquiler de salón para talleres y retiros", "Salón para talleres y retiros"),
}

ROBOTS = '<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1">'
ROBOTS_404 = '<meta name="robots" content="noindex, follow">'

ADDRESS = {
    "@type": "PostalAddress",
    "streetAddress": "Los Lapachos (Calle Ex vías) y Las Araucarias, B° Santa Margarita",
    "addressLocality": "Corrientes",
    "addressRegion": "Corrientes",
    "postalCode": "W3400",
    "addressCountry": "AR",
}
GEO = {"@type": "GeoCoordinates", "latitude": -27.534826, "longitude": -58.767859}
SAME_AS = [
    "https://instagram.com/raices.multiespacio",
    "https://www.facebook.com/profile.php?id=61579843346665",
    "https://festeia.com/b/raices-multiespacio",
    "https://maps.app.goo.gl/1E3z4XwhuYqMYVKa9",
    "https://www.argentino.com.ar/raices-multiespacio-F110EC0021AD842",
]
# TODO: sumar a SAME_AS la ficha de Portal Casamientos cuando la aprueben y cargue:
# https://www.portalcasamientos.com.ar/recepciones-quintas-hoteles-estancias-playa/raices-multiespacio-q7hqp/
# Sin openingHoursSpecification a propósito: no hay horario fijo (Leandro, 2026-12-01).
# Se trabaja por reserva, las visitas se agendan antes y WhatsApp responde 24/7.
PAYMENT = "Efectivo, transferencia bancaria"
CONTACT_DESC = ("Atención 24/7 por WhatsApp. No hay horario fijo: se trabaja por reserva "
                "y las visitas se agendan previamente.")
AREA = {"@type": "City", "name": "Corrientes", "containedInPlace": {"@type": "State", "name": "Corrientes"}}

# Solo datos publicados en el sitio.
AMENITIES = [
    ("Salón principal climatizado de unos 92 m² con 3 aires acondicionados", True),
    ("Escenario de 3 × 2,8 m", True),
    ("Galería cubierta con parrilla de ladrillo", True),
    ("Parque con árboles", True),
    ("Cocina equipada con pasaplato al salón", True),
    ("Baños completos y cambiador para bebés", True),
    ("Estacionamiento para unos 15 autos adentro y 10 afuera", True),
    ("WiFi Starlink", True),
    ("Grupo electrógeno", True),
    ("Agua potable", True),
    ("Mesas y sillas", True),
    ("Limpieza incluida", True),
    ("Pileta", False),
    ("Catering", False),
]
OFFERS = [
    ("Alquiler del espacio de lunes a jueves", 150000),
    ("Alquiler del espacio de viernes a domingo", 250000),
]


def jpg_size(path):
    from PIL import Image
    return Image.open(path).size


def venue_full(old):
    v = dict(old)
    v["@type"] = ["EventVenue", "LocalBusiness"]
    v["@id"] = VENUE_ID
    v["address"] = ADDRESS
    v["geo"] = GEO
    v["sameAs"] = SAME_AS
    v["logo"] = SITE + "/logos/logo-raices-512.png"
    v["image"] = [SITE + "/fotos/" + f for f in (
        "02-fachada-atardecer.jpg", "04-salon-armado-mesas-redondas.jpg",
        "11-galeria-cubierta-jardin.jpg", "10-galeria-cubierta-dia.jpg",
        "19-cocina-equipada.jpg", "20-acceso-estacionamiento.jpg")]
    v["areaServed"] = AREA
    v["amenityFeature"] = [{"@type": "LocationFeatureSpecification", "name": n, "value": b} for n, b in AMENITIES]
    v["makesOffer"] = [{
        "@type": "Offer",
        "name": n,
        "description": n + ", desde $%s." % format(p, ",").replace(",", "."),
        "priceSpecification": {"@type": "PriceSpecification", "minPrice": p, "priceCurrency": "ARS"},
        "itemOffered": {"@type": "Service", "name": "Alquiler de salón de eventos", "provider": {"@id": VENUE_ID}},
        "areaServed": AREA,
    } for n, p in OFFERS]
    v["knowsLanguage"] = "es"
    v["paymentAccepted"] = PAYMENT
    v["currenciesAccepted"] = "ARS"
    v.pop("openingHoursSpecification", None)
    cp = v.get("contactPoint")
    for c in (cp if isinstance(cp, list) else [cp] if cp else []):
        c["description"] = CONTACT_DESC
    return v


def venue_short():
    return {
        "@type": ["EventVenue", "LocalBusiness"],
        "@id": VENUE_ID,
        "name": "Raíces Multiespacio",
        "url": SITE + "/",
        "telephone": "+54 379 401-1150",
        "email": "contacto@raicesmultiespacio.com",
        "image": SITE + "/fotos/02-fachada-atardecer.jpg",
        "address": ADDRESS,
        "geo": GEO,
        "priceRange": "$150.000 - $450.000",
        "maximumAttendeeCapacity": 140,
        "sameAs": SAME_AS,
    }


def website():
    return {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "@id": WEBSITE_ID,
        "url": SITE + "/",
        "name": "Raíces Multiespacio",
        "inLanguage": "es-AR",
        "publisher": {"@id": VENUE_ID},
    }


def dump(d):
    return '<script type="application/ld+json">\n' + json.dumps(d, ensure_ascii=False, indent=1) + "\n</script>"


def fix_ld(rel, s, og_image):
    blocks = list(re.finditer(r'<script type="application/ld\+json">\s*(.*?)\s*</script>', s, re.S))
    out = s
    for m in reversed(blocks):
        d = json.loads(m.group(1))
        t = d.get("@type") if isinstance(d, dict) else None
        new = None
        if rel == "index.html" and isinstance(t, list) and "EventVenue" in t:
            new = dump(venue_full(d))
            if WEBSITE_ID not in s:
                new += "\n" + dump(website())
        elif t == "WebPage":
            d["isPartOf"] = WEBSITE_REF
            d["about"] = venue_short()
            if og_image:
                d["primaryImageOfPage"] = {"@type": "ImageObject", "url": og_image}
            graph = [d]
            if rel in SERVICES:
                name, stype = SERVICES[rel]
                graph.append({
                    "@type": "Service",
                    "@id": d["url"] + "#servicio",
                    "name": name,
                    "serviceType": stype,
                    "url": d["url"],
                    "provider": {"@id": VENUE_ID},
                    "areaServed": AREA,
                    "offers": [{
                        "@type": "Offer",
                        "name": n,
                        "priceSpecification": {"@type": "PriceSpecification", "minPrice": p, "priceCurrency": "ARS"},
                    } for n, p in OFFERS],
                })
            if rel == "guia-elegir-salon-corrientes.html":
                graph.append({
                    "@type": "Article",
                    "@id": d["url"] + "#articulo",
                    "headline": "Cómo elegir salón de eventos en Corrientes: guía práctica",
                    "description": d.get("description", ""),
                    "url": d["url"],
                    "mainEntityOfPage": {"@id": d["@id"]},
                    "image": og_image,
                    "datePublished": "2026-12-01",
                    "dateModified": "2026-12-01",
                    "inLanguage": "es-AR",
                    "author": {"@id": VENUE_ID},
                    "publisher": {"@id": VENUE_ID},
                })
            ctx = d.pop("@context", "https://schema.org")
            new = dump({"@context": ctx, "@graph": graph})
        elif isinstance(d, dict) and "@graph" in d:
            for g in d["@graph"]:
                if g.get("@type") == "WebPage":
                    g["about"] = venue_short()
                    g["isPartOf"] = WEBSITE_REF
                elif g.get("@type") in ("BlogPosting", "Blog"):
                    for k in ("author", "publisher"):
                        if isinstance(g.get(k), dict) and g[k].get("@id") == VENUE_ID:
                            g[k] = {"@id": VENUE_ID, "@type": ["EventVenue", "LocalBusiness"], "name": "Raíces Multiespacio", "url": SITE + "/",
                                    "logo": {"@type": "ImageObject", "url": SITE + "/logos/logo-raices-512.png"}}
                    if g.get("@type") == "Blog":
                        g["isPartOf"] = WEBSITE_REF
            new = dump(d)
        if new:
            out = out[:m.start()] + new + out[m.end():]
    return out


def process(path):
    rel = os.path.relpath(path, ROOT).replace(os.sep, "/")
    s = orig = open(path, encoding="utf-8").read()
    is404 = rel == "404.html"

    # title
    if rel in TITLES:
        s = re.sub(r"<title>.*?</title>", "<title>%s</title>" % TITLES[rel], s, count=1, flags=re.S)

    # robots
    s = re.sub(r'\n?<meta name="robots" content="[^"]*">', "", s)
    vp = re.search(r'<meta name="viewport"[^>]*>', s).group(0)
    s = s.replace(vp, vp + "\n" + (ROBOTS_404 if is404 else ROBOTS), 1)

    # hreflang
    canon = re.search(r'<link rel="canonical" href="([^"]+)">', s)
    s = re.sub(r'\n<link rel="alternate" hreflang="[^"]*" href="[^"]*">', "", s)
    if canon:
        u = canon.group(1)
        s = s.replace(canon.group(0), canon.group(0) +
                      '\n<link rel="alternate" hreflang="es-AR" href="%s">\n<link rel="alternate" hreflang="x-default" href="%s">' % (u, u), 1)

    # og:image size + twitter alt
    ogi = re.search(r'<meta property="og:image" content="([^"]+)">', s)
    og_image = ogi.group(1) if ogi else None
    if ogi and 'og:image:width' not in s:
        local = os.path.join(ROOT, og_image.replace(SITE + "/", ""))
        if os.path.exists(local):
            w, h = jpg_size(local)
            s = s.replace(ogi.group(0), ogi.group(0) + '\n<meta property="og:image:width" content="%d">\n<meta property="og:image:height" content="%d">' % (w, h), 1)
    oga = re.search(r'<meta property="og:image:alt" content="([^"]*)">', s)
    if oga and 'twitter:image:alt' not in s:
        s = re.sub(r'(<meta name="twitter:image" content="[^"]*">)', r'\1\n<meta name="twitter:image:alt" content="%s">' % oga.group(1).replace("\\", "\\\\"), s, count=1)

    # alt de og:image que no corresponde a la foto
    if rel == "casamientos.html" and og_image and og_image.endswith("04-salon-armado-mesas-redondas.jpg"):
        s = s.replace('content="La galería cubierta de Raíces mirando al jardín, de día">',
                      'content="Salón de Raíces Multiespacio armado con mesas redondas para una fiesta">')

    # logo liviano y favicons chicos
    s = s.replace('width="2363" height="2363" src="/logos/logo-Raices_5-claro-fondotransp.png"',
                  'width="600" height="600" src="/logos/logo-raices-claro-600.webp"')
    s = s.replace('<link rel="icon" type="image/png" href="/logos/logo_favicon.png">',
                  '<link rel="icon" type="image/png" sizes="192x192" href="/logos/icon-192.png">')
    s = s.replace('<link rel="apple-touch-icon" href="/logos/logo_favicon.png">',
                  '<link rel="apple-touch-icon" href="/logos/apple-touch-icon.png">')

    # datos estructurados
    if not is404:
        s = fix_ld(rel, s, og_image)

    if s != orig:
        open(path, "w", encoding="utf-8").write(s)
        return True
    return False


def main():
    files = sorted(glob.glob(os.path.join(ROOT, "*.html")) + glob.glob(os.path.join(ROOT, "blog", "*.html")))
    changed = [os.path.relpath(f, ROOT) for f in files if process(f)]
    print("seo.py:", len(changed), "páginas actualizadas", changed)


if __name__ == "__main__":
    main()
