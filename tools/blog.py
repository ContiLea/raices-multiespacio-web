#!/usr/bin/env python3
"""Genera el blog de Raíces Multiespacio.

Uso (desde la raíz del repo):  python3 tools/blog.py

Lee cada archivo de blog-src/*.html (encabezado entre <!-- --> + cuerpo HTML)
y escribe blog/<slug>.html, blog/index.html y las URLs del blog en sitemap.xml.
El encabezado, el menú y el pie se copian de guia-elegir-salon-corrientes.html,
así el blog queda igual que el resto del sitio.
"""
import html, json, os, re, glob, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://raicesmultiespacio.com"
SHELL = os.path.join(ROOT, "guia-elegir-salon-corrientes.html")
ORG = {"@id": SITE + "/#raices"}
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre"]

# Tamaños de las fotos (versión de 1400 px) para width/height.
def foto_size(name):
    for f in glob.glob(os.path.join(ROOT, "*.html")):
        m = re.search(r'width="(\d+)" height="(\d+)" src="/fotos/%s\.webp"' % re.escape(name), open(f, encoding="utf-8").read())
        if m:
            return int(m.group(1)), int(m.group(2))
    from PIL import Image
    return Image.open(os.path.join(ROOT, "fotos", name + ".webp")).size

def fecha_larga(d):
    y, m, dd = map(int, d.split("-"))
    return "%d de %s de %d" % (dd, MESES[m - 1], y)

def read_posts():
    posts = []
    for path in sorted(glob.glob(os.path.join(ROOT, "blog-src", "*.html"))):
        src = open(path, encoding="utf-8").read()
        m = re.match(r"\s*<!--(.*?)-->(.*)", src, re.S)
        meta = {}
        for line in m.group(1).strip().splitlines():
            k, _, v = line.partition(":")
            meta[k.strip()] = v.strip()
        meta["body"] = m.group(2).strip()
        meta["slug"] = os.path.splitext(os.path.basename(path))[0]
        meta.setdefault("url", "/blog/" + meta["slug"])
        meta["external"] = meta.get("external") == "si"
        posts.append(meta)
    posts.sort(key=lambda p: (p["date"], p["slug"]), reverse=True)
    return posts

def shell_parts():
    s = open(SHELL, encoding="utf-8").read()
    head_links = re.search(r'(<link rel="icon".*?(?:<!-- perf:end -->|<link rel="stylesheet" href="/estilos.css">(?!</noscript>)))', s, re.S).group(1)
    body_top = s[s.index("</head>"):s.index('<main id="contenido" tabindex="-1">') + len('<main id="contenido" tabindex="-1">')]
    final = re.search(r'(<section class="sec on-dark final">.*?</section>)', s, re.S).group(1)
    btns = re.search(r'(<div class="btn-row">.*?</div>)', s[s.index('class="phero"'):], re.S).group(1)
    end = s[s.index("</main>"):]
    return head_links, body_top, final, btns, end

def esc(t):
    return html.escape(t, quote=True)

def head(title, desc, url, img, img_alt, og_type, ld, head_links):
    t = esc(title); d = esc(desc); u = SITE + url
    i = SITE + "/fotos/" + img + ".jpg"
    return f'''<!DOCTYPE html>
<html lang="es-AR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{t}</title>
<meta name="description" content="{d}">
<link rel="canonical" href="{u}">
<meta name="theme-color" content="#152824">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="Raíces Multiespacio">
<meta property="og:locale" content="es_AR">
<meta property="og:url" content="{u}">
<meta property="og:title" content="{t}">
<meta property="og:description" content="{d}">
<meta property="og:image" content="{i}">
<meta property="og:image:alt" content="{esc(img_alt)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{t}">
<meta name="twitter:description" content="{d}">
<meta name="twitter:image" content="{i}">
{head_links}
<script type="application/ld+json">
{json.dumps(ld, ensure_ascii=False, indent=1)}
</script>
'''

def hero(img, img_alt, crumbs, kicker, h1, lead, btns):
    w, h = foto_size(img)
    return f'''<section class="phero">
  <img width="{w}" height="{h}" src="/fotos/{img}.webp" srcset="/fotos/{img}-800.webp 800w, /fotos/{img}.webp {w}w" sizes="100vw" alt="{esc(img_alt)}" fetchpriority="high">
  <div class="wrap">
    <p class="crumbs">{crumbs}</p>
    <h1><span class="kicker">{kicker}</span>{h1}</h1>
    <p>{lead}</p>
    {btns}
  </div>
</section>
'''

def card(p):
    w, h = foto_size(p["image"])
    w8, h8 = 800, round(800 * h / w)
    return f'''      <li class="post-card">
        <a href="{p["url"]}">
          <img width="{w8}" height="{h8}" src="/fotos/{p["image"]}-800.webp" alt="{esc(p["image_alt"])}" loading="lazy">
          <span class="post-meta"><time datetime="{p["date"]}">{fecha_larga(p["date"])}</time> · {esc(p.get("category", "Guía"))}</span>
          <span class="post-title">{esc(p["title"])}</span>
          <span class="post-desc">{esc(p["description"])}</span>
        </a>
      </li>'''

def crumbs_ld(items):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + u} for i, (n, u) in enumerate(items)]}

def posting_ld(p):
    return {
        "@type": "BlogPosting",
        "@id": SITE + p["url"] + "#post",
        "headline": p["title"],
        "description": p["description"],
        "url": SITE + p["url"],
        "mainEntityOfPage": SITE + p["url"],
        "image": SITE + "/fotos/" + p["image"] + ".jpg",
        "datePublished": p["date"],
        "dateModified": p.get("updated", p["date"]),
        "inLanguage": "es-AR",
        "author": ORG,
        "publisher": ORG,
        "isPartOf": {"@id": SITE + "/blog#blog"},
        "about": ORG,
    }

def build():
    posts = read_posts()
    head_links, body_top, final, btns, end = shell_parts()
    os.makedirs(os.path.join(ROOT, "blog"), exist_ok=True)
    own = [p for p in posts if not p["external"]]

    for p in own:
        others = [o for o in posts if o["slug"] != p["slug"]][:3]
        ld = {"@context": "https://schema.org", "@graph": [
            posting_ld(p),
            dict(crumbs_ld([("Inicio", "/"), ("Blog", "/blog"), (p["title"], p["url"])]), **{"@id": SITE + p["url"] + "#migas"}),
        ]}
        title = p["title"] + " · Raíces Multiespacio"
        more = "".join(f'\n      <li><a href="{o["url"]}">{esc(o["title"])}<svg><use href="#i-arrow"/></svg></a></li>' for o in others)
        out = head(title, p["description"], p["url"], p["image"], p["image_alt"], "article", ld, head_links)
        out += body_top + "\n"
        out += hero(p["image"], p["image_alt"],
                    f'<a href="/">Inicio</a> / <a href="/blog">Blog</a> / {esc(p.get("crumb", p["title"]))}',
                    f'Blog · <time datetime="{p["date"]}">{fecha_larga(p["date"])}</time>', p["h1"], p["lead"], btns)
        out += f'''
<article class="sec" style="border-top:0">
  <div class="wrap prose">
{p["body"]}
  </div>
</article>
<section class="sec">
  <div class="wrap">
    <p class="kicker">Blog</p>
    <h2>Seguí leyendo</h2>
    <ul class="more">{more}
      <li><a href="/blog">Todas las notas<svg><use href="#i-arrow"/></svg></a></li>
    </ul>
  </div>
</section>

{final}
{end}'''
        open(os.path.join(ROOT, "blog", p["slug"] + ".html"), "w", encoding="utf-8").write(out)

    # Índice
    img, img_alt = "05-salon-escenario-luces-evento", "Salón de Raíces Multiespacio con escenario y luces durante un evento"
    title = "Blog: ideas para organizar tu evento en Corrientes · Raíces Multiespacio"
    desc = "Guías y checklists para organizar cumpleaños, casamientos y eventos en Corrientes, del salón Raíces Multiespacio en B° Santa Margarita."
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "Blog", "@id": SITE + "/blog#blog", "url": SITE + "/blog", "name": "Blog de Raíces Multiespacio",
         "description": desc, "inLanguage": "es-AR", "publisher": ORG, "about": ORG,
         "blogPost": [{"@id": SITE + p["url"] + "#post"} for p in own]},
        dict(crumbs_ld([("Inicio", "/"), ("Blog", "/blog")]), **{"@id": SITE + "/blog#migas"}),
    ] + [posting_ld(p) for p in own]}
    cards = "\n".join(card(p) for p in posts)
    out = head(title, desc, "/blog", img, img_alt, "website", ld, head_links)
    out += body_top + "\n"
    out += hero(img, img_alt, '<a href="/">Inicio</a> / Blog', "Blog · Raíces Multiespacio, B° Santa Margarita",
                'Ideas para organizar tu evento en <span class="script">Corrientes</span>',
                "Guías y checklists para elegir salón, planificar y disfrutar tu evento.", btns)
    out += f'''
<section class="sec" style="border-top:0">
  <div class="wrap">
    <ul class="posts">
{cards}
    </ul>
  </div>
</section>

{final}
{end}'''
    open(os.path.join(ROOT, "blog", "index.html"), "w", encoding="utf-8").write(out)

    # Sitemap: reemplaza las URLs del blog
    sm_path = os.path.join(ROOT, "sitemap.xml")
    sm = open(sm_path, encoding="utf-8").read()
    sm = re.sub(r"  <url><loc>%s/blog[^<]*</loc>.*?</url>\n" % re.escape(SITE), "", sm)
    latest = max([p.get("updated", p["date"]) for p in own] or [datetime.date.today().isoformat()])
    add = f"  <url><loc>{SITE}/blog</loc><lastmod>{latest}</lastmod></url>\n"
    add += "".join(f"  <url><loc>{SITE}{p['url']}</loc><lastmod>{p.get('updated', p['date'])}</lastmod></url>\n" for p in own)
    sm = sm.replace("</urlset>", add + "</urlset>")
    open(sm_path, "w", encoding="utf-8").write(sm)
    print("ok:", len(own), "notas propias,", len(posts) - len(own), "enlazadas")

if __name__ == "__main__":
    build()
    # Títulos cortos, hreflang, robots y datos estructurados (ver tools/seo.py)
    import runpy
    runpy.run_path(os.path.join(ROOT, "tools", "seo.py"), run_name="__main__")
    # CSS crítico, fuentes y foto precargadas, botón flotante al bajar (ver tools/perf.py)
    runpy.run_path(os.path.join(ROOT, "tools", "perf.py"), run_name="__main__")
