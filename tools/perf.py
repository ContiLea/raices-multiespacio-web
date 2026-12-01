#!/usr/bin/env python3
"""Carga rápida en el celu: CSS crítico en línea, fuentes propias precargadas,
foto principal precargada y botón flotante de WhatsApp que aparece al bajar.

Reemplaza en cada página el bloque de estilos del <head> (desde el preconnect
de Google Fonts o desde <!-- perf:start -->) por uno nuevo, armado a partir de
estilos.css. Es idempotente: si cambiás estilos.css, corrélo de nuevo.
tools/blog.py lo corre al final.
"""
import glob
import hashlib
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Reglas de estilos.css que hacen falta para pintar el primer pantallazo.
# Las @font-face quedan solo en estilos.css: así las fuentes se piden después
# de la foto principal (el texto sale primero con la fuente del sistema).
CRITICAL = re.compile(
    r":root|^\*|^html|^body|^img|^a[,{]|:focus-visible|^h[123][,{]|^p\{|"
    r"\.script|\.wrap|\.kicker|\.btn|\.logo|\.hdr|\.nav|\.burger|\.drawer|\.hero|\.phero|"
    r"\.crumbs|\.fab|\.skip|main:focus|\.wm|prefers-reduced-motion|touch-action"
)

# Las fuentes no se precargan: con font-display:swap no frenan el texto y así
# no le sacan ancho de banda a la foto principal, que es lo que mide el LCP.
FONTS = []

FAB_JS = (
    "<script>document.documentElement.classList.add('js-fab');"
    "addEventListener('DOMContentLoaded',function(){var f=document.querySelector('.fab');if(!f)return;"
    "var t=document.querySelector('.hero .btn-row,.phero .btn-row');"
    "function u(){f.classList.toggle('show',t?t.getBoundingClientRect().bottom<0:scrollY>200)}"
    "addEventListener('scroll',u,{passive:true});addEventListener('resize',u);u()})</script>"
)


def blocks(css):
    """Divide el CSS en bloques de primer nivel (reglas y @media completos)."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    out, depth, start = [], 0, 0
    for i, ch in enumerate(css):
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                out.append(css[start:i + 1].strip())
                start = i + 1
    return [b for b in out if b]


def critical_css():
    css = open(os.path.join(ROOT, "estilos.css"), encoding="utf-8").read()
    keep = []
    for b in blocks(css):
        if b.startswith("@media"):
            inner = b[b.index("{") + 1:-1]
            if any(CRITICAL.search(r.split("{")[0].strip()) for r in blocks(inner)):
                keep.append(b)
        elif CRITICAL.search(b.split("{")[0].strip()):
            keep.append(b)
    out = "\n".join(re.sub(r"\s*\n\s*", "", k) for k in keep)
    return out.replace("</", "<\\/")


def hero_preload(s):
    m = re.search(r'<section class="p?hero"[^>]*>\s*<img ([^>]*)>', s)
    if not m:
        return ""
    attrs = dict(re.findall(r'(\w[\w-]*)="([^"]*)"', m.group(1)))
    tag = '<link rel="preload" as="image" href="%s"' % attrs["src"]
    if attrs.get("srcset"):
        tag += ' imagesrcset="%s" imagesizes="%s"' % (attrs["srcset"], attrs.get("sizes", "100vw"))
    return tag + ' fetchpriority="high">\n'


def css_version():
    # Versión en la URL: si cambia estilos.css, el celu no usa la copia vieja del caché.
    data = open(os.path.join(ROOT, "estilos.css"), "rb").read()
    return hashlib.md5(data).hexdigest()[:8]


def block(s, css):
    v = css_version()
    b = "<!-- perf:start -->\n"
    b += "".join('<link rel="preload" href="%s" as="font" type="font/woff2" crossorigin>\n' % f for f in FONTS)
    b += hero_preload(s)
    b += "<style>%s</style>\n" % css
    b += '<link rel="stylesheet" href="/estilos.css?v=%s" media="print" onload="this.media=\'all\'">\n' % v
    b += '<noscript><link rel="stylesheet" href="/estilos.css?v=%s"></noscript>\n' % v
    b += FAB_JS + "\n"
    b += "<!-- perf:end -->"
    return b


OLD = re.compile(
    r'<link rel="preconnect" href="https://fonts\.googleapis\.com">.*?<link rel="stylesheet" href="/estilos\.css">',
    re.S,
)
NEW = re.compile(r"<!-- perf:start -->.*?<!-- perf:end -->", re.S)


def process(path, css):
    s = open(path, encoding="utf-8").read()
    orig = s
    if NEW.search(s):
        s = NEW.sub(lambda m: block(s, css), s, count=1)
    elif OLD.search(s):
        s = OLD.sub(lambda m: block(s, css), s, count=1)
    else:
        print("perf.py: sin bloque de estilos en", os.path.relpath(path, ROOT))
        return False
    if s != orig:
        open(path, "w", encoding="utf-8").write(s)
        return True
    return False


def main():
    css = critical_css()
    files = sorted(glob.glob(os.path.join(ROOT, "*.html")) + glob.glob(os.path.join(ROOT, "blog", "*.html")))
    changed = [os.path.relpath(f, ROOT) for f in files if process(f, css)]
    print("perf.py: CSS crítico de", len(css), "bytes;", len(changed), "páginas actualizadas", changed)


if __name__ == "__main__":
    main()
