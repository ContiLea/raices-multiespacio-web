# Raíces Multiespacio

Sitio web estático del salón de eventos Raíces Multiespacio, en Corrientes. Presenta el salón, la galería cubierta con parrilla y el parque: hasta 140 personas, con fotos del lugar y consulta por WhatsApp.

**En vivo:** https://raicesmultiespacio.com

## Deploy

El sitio es HTML, CSS e imágenes estáticas. No hay framework ni paso de build.

Vercel despliega automáticamente cada push a `main`. `index.html` está en la raíz del repositorio, junto con las carpetas `fotos/` y `logos/`.

## Blog

Las notas están en `blog-src/` (una por archivo: encabezado entre `<!-- -->` y el cuerpo en HTML). Para sumar una:

1. Copiá una nota de `blog-src/` con el nombre que querés para la URL, por ejemplo `blog-src/cumple-de-15-de-sofia.html` queda en `/blog/cumple-de-15-de-sofia`.
2. Cambiá el encabezado (`title`, `h1`, `description`, `lead`, `date`, `image` sin extensión de `fotos/`, `image_alt`) y el cuerpo.
3. Corré `python3 tools/blog.py`: genera `blog/`, el índice `/blog` (con schema Blog y BlogPosting) y agrega las URLs a `sitemap.xml`.
4. Push a `main`.

El menú, el pie y los botones del blog se copian de `guia-elegir-salon-corrientes.html` cada vez que corrés el script. `blog-src/` y `tools/` no se publican (`.vercelignore`).

## SEO y GEO

`python3 tools/seo.py` ajusta todas las páginas: títulos cortos, meta robots, hreflang `es-AR`, tamaños de `og:image`, logo liviano en WebP y datos estructurados (salón `EventVenue`/`LocalBusiness` con servicios, precios desde y comodidades, `WebSite`, `Service` por tipo de evento, `Article` en la guía). Es idempotente y `tools/blog.py` lo corre al final. Si regenerás cualquier página, corrélo después.

`python3 tools/perf.py` acelera la carga en el celu: pone en cada página el CSS del primer pantallazo en línea (sacado de `estilos.css`), carga el resto sin bloquear, precarga las fuentes propias de `fonts/` y la foto principal, y hace que el botón flotante de WhatsApp aparezca recién al bajar. Si cambiás `estilos.css` o la foto principal de una página, corrélo de nuevo (`tools/blog.py` también lo corre).

`404.html` es la página de error, `robots.txt` abre el sitio a buscadores y asistentes de IA, y `vercel.json` define el caché de fotos y logos. Los datos pendientes están marcados con `TODO(Leandro)` en `tools/seo.py`.
