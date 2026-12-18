"""Genera las páginas públicas por rubro y los resúmenes en texto."""
import html
import json
import re
import unicodedata
from zoneinfo import ZoneInfo

from .oportunidades import leer_fecha, normalizar

DIAS = ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"]
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]

SITIO = "https://ofertalista.github.io/oferta-lista/"
FORMULARIO = "https://docs.google.com/forms/d/e/1FAIpQLScutPZaN6u9BPjESEaiCnEQ6wfg-EMu_vJ6bNJPMdN9sow_LQ/viewform"

# Medición de visitas (T-17, A-028): Cloudflare Web Analytics, gratis y sin cookies.
# El token no es secreto: va visible en cada página.
MEDICION = '<!-- Cloudflare Web Analytics --><script type=\'module\' src=\'https://static.cloudflareinsights.com/beacon.min.js\' data-cf-beacon=\'{"token": "13700f5883ea472d835d980b1e4a2664"}\'></script><!-- End Cloudflare Web Analytics -->'
FUENTE = "Fuente: Dirección ChileCompra, con datos de la API pública de Mercado Público."
INDEPENDIENTE = "Oferta Lista es un servicio independiente. No es parte de ChileCompra ni de Mercado Público."
ANCHO_LOGO, ALTO_LOGO = 170, 26
AVISO = "La recomendación es automática: revisa siempre el detalle en Mercado Público antes de ofertar."


def e(texto):
    return html.escape(str(texto or ""), quote=True)


def monto_texto(op):
    m = op.get("monto")
    if not isinstance(m, (int, float)) or m <= 0:
        return "Monto no informado"
    if (op.get("moneda") or "CLP").upper() in ("CLP", "PESO", "PESOS"):
        return "$" + f"{round(m):,}".replace(",", ".")
    return f"{m:,.2f} {op.get('moneda')}".replace(",", "X").replace(".", ",").replace("X", ".")


def cierre_texto(op, ahora):
    c = leer_fecha(op.get("cierre"))
    if not c:
        return "Cierre no informado"
    c = c.astimezone(ahora.tzinfo)
    horas = (c - ahora).total_seconds() / 3600
    cuando = f"{DIAS[c.weekday()]} {c.day} {MESES[c.month - 1]}, {c:%H:%M}"
    if horas < 24:
        return f"Cierra en {max(1, int(horas))} horas ({cuando})"
    return f"Cierra en {int(horas // 24)} días ({cuando})"


def ordenar(ops):
    return sorted(ops, key=lambda o: (o.get("cierre") or "9999", o.get("codigo") or ""))


ZONA = ZoneInfo("America/Santiago")


def fecha_corta(fecha):
    fecha = fecha.astimezone(ZONA)
    return f"{DIAS[fecha.weekday()]} {fecha.day} {MESES[fecha.month - 1]}, {fecha:%H:%M}"


REGIONES_CORTAS = {
    "Aysén del General Carlos Ibáñez del Campo": "Aysén",
    "Libertador General Bernardo O´Higgins": "O'Higgins",
    "Libertador General Bernardo O'Higgins": "O'Higgins",
}


def region_corta(region):
    r = str(region or "").strip()
    for prefijo in ("Región de la ", "Región del ", "Región de ", "Región "):
        if r.startswith(prefijo):
            r = r[len(prefijo):]
            break
    for sufijo in (" de Santiago", " y de la Antártica Chilena", " y de la Antártica"):
        if r.endswith(sufijo):
            r = r[: -len(sufijo)]
    return REGIONES_CORTAS.get(r, r[:1].upper() + r[1:])



# Las 16 regiones, en orden de norte a sur, con el nombre corto que usa el sitio (T-18).
REGIONES = [
    "Arica y Parinacota", "Tarapacá", "Antofagasta", "Atacama", "Coquimbo", "Valparaíso",
    "Metropolitana", "O'Higgins", "Maule", "Ñuble", "Biobío", "Araucanía",
    "Los Ríos", "Los Lagos", "Aysén", "Magallanes",
]
EN_REGION = {"Metropolitana": "la Región Metropolitana", "Araucanía": "La Araucanía"}


def slug(texto):
    """«O'Higgins» → «o-higgins», «Ñuble» → «nuble»: para los nombres de archivo de las páginas por región."""
    plano = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", plano.lower()).strip("-")


def archivo_region(rubro_id, region):
    return f"{rubro_id}-{slug(region)}.html"


def regiones_html(rubro, conteos, actual=None):
    """Enlaces chicos a las 16 páginas por región del rubro, con cuántas compras abiertas tiene cada una."""
    enlaces = "".join(
        f'<a href="{e(archivo_region(rubro.id, r))}"{" aria-current=" + chr(34) + "page" + chr(34) if r == actual else ""}>'
        f'{e(r)} <span>{conteos.get(r, 0)}</span></a>'
        for r in REGIONES
    )
    return f'<nav class="por-region" aria-label="{e(rubro.nombre)} por región"><h2>Por región</h2><div>{enlaces}</div></nav>'


PREGUNTA = (
    '<p class="pregunta">¿Dudas con unas bases? '
    f'<a href="{FORMULARIO}">Mándanos el código</a> y te respondemos por escrito, sin costo.</p>'
)

# Nombres legibles: muchos organismos publican todo en mayúsculas. Solo cambian las
# mayúsculas y minúsculas al mostrar; las palabras y los datos guardados quedan igual.
PALABRA = re.compile(r"[^\W\d_]+")
ROMANO = re.compile(r"^(?=[IVX]{2,}$)X{0,3}(?:IX|IV|V?I{0,3})$")
NEXOS = set("a al con contra de del desde e el en entre la las los o para por que se según segun sin sobre su sus u un una y".split())
PROPIOS = set("chile navidad".split())
ABREVIATURAS = set("adq aprox art av cant corp depto dpto dr dra gral hosp inst nac pob prog ref reg serv sra sr sta sto".split())
SIGLAS = set(
    "AIDIA ANFA CAJ CCP CDP CEDAM CESCOF CET CESFAM CONADI CONAF COSAM COTRISA DAEM DAF DIDECO DIPRECA FNDR GORE "
    "INDAP INE INFOR OO JUNAEB JUNJI LED MINEDUC MINSAL MINVU ODEL OMIL ONG OPD PAIM PRODESAL SAG SAPU SECPLAN SENAMA "
    "SENCE SENDA SEREMI SERNAGEOMIN SERVIU SLEP SNAC SPA TIC UTM".split()
)


def _en_mayusculas(texto):
    letras = [c for c in texto if c.isalpha()]
    return len(letras) > 3 and sum(c.isupper() for c in letras) / len(letras) > 0.7


def _es_sigla(palabra):
    return len(palabra) > 1 and (
        palabra in SIGLAS or bool(ROMANO.match(palabra)) or not re.search("[AEIOUÁÉÍÓÚÜ]", palabra)
    )


def _lugares(op):
    """Palabras que son nombres de lugares, según la comuna, la región y la municipalidad."""
    textos = [op.get("comuna") or "", region_corta(op.get("region"))]
    m = re.search(r"municipalidad\s+de\s+(.+)$", op.get("organismo") or "", re.I)
    if m:
        textos.append(m.group(1))
    return {normalizar(p) for t in textos for p in PALABRA.findall(t)} - NEXOS


def legible(texto, lugares=frozenset(), titulo=False):
    """Pasa a minúsculas un texto publicado en mayúsculas. Con titulo=True, cada palabra parte con mayúscula."""
    texto = re.sub(r"\s+", " ", str(texto or "")).strip()
    if not _en_mayusculas(texto):
        return texto
    santo = False

    def cambiar(m):
        nonlocal santo
        palabra, inicio = m.group(), m.start()
        baja = palabra.lower()
        antes, despues = texto[:inicio].rstrip(' "\'“«(¡¿'), texto[m.end():m.end() + 1]
        propio = santo or normalizar(baja) in lugares or baja in PROPIOS
        santo = baja in ("san", "santa", "santo") and not antes.lower().endswith("semana")
        anterior = PALABRA.findall(antes.lower())[-1:]
        abreviado = antes.endswith(".") and anterior and anterior[0] in ABREVIATURAS
        if _es_sigla(palabra) or (len(palabra) == 1 and despues in ("°", "º")):
            return palabra
        if titulo and len(palabra) == 1 and baja not in NEXOS:
            return palabra
        if not antes or (antes[-1] in ".:?!" and not abreviado):
            return baja.capitalize()
        if titulo and antes.lower().endswith("municipalidad de"):
            return baja.capitalize()
        if baja in NEXOS:
            return baja
        return baja.capitalize() if (titulo or propio or santo) else baja

    return PALABRA.sub(cambiar, texto)


def nombre_legible(op):
    return legible(op.get("nombre"), _lugares(op))


def organismo_legible(op):
    return legible(op.get("organismo"), titulo=True)


def descripcion_legible(op, maximo=None):
    texto = legible(op.get("descripcion"), _lugares(op))
    if texto.lower() == nombre_legible(op).lower():
        return ""
    if maximo and len(texto) > maximo:
        texto = texto[:maximo].rsplit(" ", 1)[0].rstrip(" ,.;:") + "…"
    return texto


def icono(nombre, clase=""):
    return f'<svg class="icono{" " + clase if clase else ""}" aria-hidden="true"><use href="../marca/iconos.svg#{nombre}"/></svg>'


def _logo(archivo="logo-principal.svg"):
    return f'<img src="../marca/{archivo}" alt="Oferta Lista" width="{ANCHO_LOGO}" height="{ALTO_LOGO}">'


def _pagina(titulo, cuerpo, actual, rubros, descripcion, ruta=None, en_oportunidades=True):
    """Toda página generada vive a un nivel de docs/: en oportunidades/ (las listas) o en privacidad/."""
    ruta = ruta or "oportunidades/" + (f"{actual}.html" if actual else "")
    op = "" if en_oportunidades else "../oportunidades/"
    pestanas = [("./", "Todos", actual is None)]
    pestanas += [(f"{r.id}.html", r.nombre, actual == r.id) for r in rubros]
    enlaces = "".join(
        f'<a href="{e(url)}"{" aria-current=" + chr(34) + "page" + chr(34) if es_actual else ""}>{e(nombre)}</a>'
        for url, nombre, es_actual in pestanas
    )
    nav_rubros = f'<nav class="pestanas" aria-label="Rubros">{enlaces}</nav>' if en_oportunidades else ""
    actual_op = ' aria-current="true"' if en_oportunidades else ""
    pie_rubros = "".join(f'<a href="{op}{e(r.id)}.html">{e(r.nombre)}</a>' for r in rubros)
    return f"""<!DOCTYPE html>
<html lang="es-CL">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(titulo)}</title>
<meta name="description" content="{e(descripcion)}">
<meta name="theme-color" content="#0B2E25">
<link rel="canonical" href="{SITIO}{e(ruta)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Oferta Lista">
<meta property="og:locale" content="es_CL">
<meta property="og:title" content="{e(titulo)}">
<meta property="og:description" content="{e(descripcion)}">
<meta property="og:url" content="{SITIO}{e(ruta)}">
<meta property="og:image" content="{SITIO}marca/compartir.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Oferta Lista: las oportunidades públicas, antes que nadie.">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="../marca/favicon.svg" type="image/svg+xml">
<link rel="icon" href="../marca/favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="../marca/favicon-180.png">
<link rel="preload" href="../fuentes/instrument-sans.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="../fuentes/barlow-condensed-800.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="../estilo.css">
</head>
<body>
<a class="saltar" href="#contenido">Ir al contenido</a>
<header class="cabecera"><div class="contenedor">
<a class="marca" href="../">{_logo("logo-fondo-oscuro.svg")}</a>
<nav class="menu" aria-label="Principal"><a href="{op or './'}"{actual_op}>Oportunidades</a><a href="../#mapa">Regiones</a><a href="../#como">Cómo funciona</a><a href="../#planes">Planes</a><a href="../#preguntas">Preguntas</a></nav>
<a class="boton lima chico" href="{FORMULARIO}">Informe gratis</a>
</div></header>
<main class="pagina contenedor" id="contenido">
{nav_rubros}
{cuerpo}
</main>
<footer class="pie"><div class="contenedor">
<a class="marca" href="../">{_logo("logo-fondo-oscuro.svg")}</a>
<nav aria-label="Pie de página">{pie_rubros}<a href="../#planes">Planes</a><a href="{FORMULARIO}">Pide tu informe gratis</a><a href="../aprende/">Guías</a><a href="../privacidad/">Privacidad</a></nav>
<div class="pie-texto"><p>{e(AVISO)}</p><p>{e(FUENTE)} {e(INDEPENDIENTE)}</p></div>
</div></footer>
<script src="../lista.js" defer></script>
{MEDICION}
</body>
</html>
"""


AVISO_SEGUNDO_LLAMADO = "Segundo llamado"  # el cierre de la API ya es el de este llamado (T-30, 17-dic)


def fila(op, rubro=""):
    """Una compra: se lee de una mirada y se abre para ver el detalle. lista.js arma la misma estructura en la portada."""
    rec = op.get("recomendacion") or "Revisar"
    clase = {"Postular": "postular", "No postular": "no-postular"}.get(rec, "revisar")
    tipo = op.get("tipo") or ""
    region = region_corta(op.get("region"))
    c = leer_fecha(op.get("cierre"))
    cierre = fecha_corta(c) if c else "No informado"
    publicada = leer_fecha(op.get("publicada"))
    datos = [
        ("Por qué", op.get("motivo")),
        ("Estado", "Abierta"),
        ("Llamado", AVISO_SEGUNDO_LLAMADO if op.get("llamado") == "segundo_llamado" else ""),
        ("Cierre", cierre),
        ("Publicada", fecha_corta(publicada) if publicada else ""),
        ("Monto", monto_texto(op)),
        ("Tipo", tipo),
        ("Rubro", rubro),
        ("Comuna", op.get("comuna")),
        ("Código", op.get("codigo")),
    ]
    lista = "".join(
        f'<div{" data-codigo" if t == "Código" else ""}><dt>{e(t)}</dt><dd>{e(v)}</dd></div>' for t, v in datos if v
    )
    descripcion = descripcion_legible(op)
    if op.get("url"):
        ficha = f'<a class="oscuro-boton ficha" href="{e(op["url"])}" rel="noopener">Ver la ficha en Mercado Público{icono("externo")}</a>'
    else:
        ficha = '<p class="ficha">Esta compra no trae enlace en los datos públicos: copia el código y búscalo en Mercado Público.</p>'
    atributos = f' data-cierre="{e(op.get("cierre"))}"' if c else ""
    if op.get("subtipo"):
        atributos += f' data-subtipo="{e(op["subtipo"])}"'
    quien = " · ".join(x for x in (organismo_legible(op) or "Organismo no informado", tipo) if x)
    return (
        f'<li class="op" data-tipo="{e(tipo)}" data-region="{e(region)}" data-lectura="{e(rec)}"{atributos}><details><summary>'
        f'<span class="op-fila"><span class="op-plazo"><span class="reloj" aria-hidden="true"></span>'
        f'<span><span class="solo-lector">Cierra </span><b>{e(cierre)}</b><small>Abierta</small></span></span>'
        f'<span class="op-que"><b>{e(nombre_legible(op))}</b><small>{e(quien)} · <span class="codigo">{e(op.get("codigo"))}</span></small></span>'
        f'<span class="op-region">{e(region)}</span>'
        f'<span class="op-monto">{e(monto_texto(op))}</span>'
        f'<span class="op-lectura"><span class="lectura {clase}">{e(rec)}</span></span>'
        f'{icono("abrir", "abrir")}</span></summary><div class="op-detalle">'
        + (f'<p class="op-descripcion">{e(descripcion)}</p>' if descripcion else "")
        + f"<dl>{lista}</dl>{ficha}</div></details></li>"
    )


CABEZAL = (
    '<div class="lista-cabezal" aria-hidden="true"><span>Cierra</span><span>Qué piden y quién compra</span>'
    "<span>Región</span><span>Monto</span><span>Lectura</span></div>"
)


def filtros_html(subtipos=None):
    """Filtros de las páginas por rubro. lista.js los muestra y carga las regiones que hay en la lista.
    subtipos: {"servicio": "Servicio", "insumos": "Insumos"} en aseo (T-11); agrega «Qué piden»."""

    def lista(nombre, etiqueta, opciones):
        ops = "".join(f'<option value="{v}">{t}</option>' for v, t in opciones)
        return f'<label class="campo"><span>{etiqueta}</span><select name="{nombre}">{ops}</select></label>'

    return (
        '<form class="filtros" data-filtros hidden role="search" aria-label="Filtrar compras">'
        f'<label class="campo busca"><span>Buscar</span>{icono("buscar")}'
        '<input type="search" name="texto" placeholder="Nombre, organismo o código" autocomplete="off"></label>'
        + (lista("subtipo", "Qué piden", [("", "Todo")] + [(k, e(v)) for k, v in subtipos.items()]) if subtipos else "")
        + lista("tipo", "Tipo", [("", "Todos"), ("Compra Ágil", "Compra Ágil"), ("Licitación", "Licitación")])
        + lista("region", "Región", [("", "Todas")])
        + lista("plazo", "Cierra en", [("", "Cualquier plazo"), ("0", "Hoy"), ("3", "3 días"), ("7", "7 días")])
        + lista("lectura", "Nuestra lectura", [("", "Todas"), ("Postular", "Postular"), ("Revisar", "Revisar")])
        + "</form>"
    )


def _actualizado(ahora):
    return f"{DIAS[ahora.weekday()]} {ahora.day} {MESES[ahora.month - 1]} {ahora:%Y} a las {ahora:%H:%M}"


def pagina_rubro(rubro, ops, rubros, ahora, horas_minimas=None, region=None, conteos_region=None):
    """horas_minimas viene de config/rubros.json: con menos tiempo que eso, lista.js cambia la lectura a «No postular».
    Con region, es la página de ese rubro en esa región (T-18): ops ya viene filtrada."""
    lista = ordenar(ops)
    donde = f" en {EN_REGION.get(region, region)}" if region else ""
    nombre = f"{rubro.nombre}{donde}"
    filas = "\n".join(fila(op, rubro.nombre) for op in lista)
    vacio = "" if not lista else " hidden"
    cuerpo = (
        f'<div class="titular"><p class="etiqueta">Compras abiertas · {e(rubro.nombre)}{" · " + e(region) if region else ""}</p>'
        f'<h1>{e(nombre)}: <span data-cuenta-pagina>{len(lista)}</span> compras abiertas</h1>'
        '<p class="entrada">Compras Ágiles y licitaciones de Mercado Público que siguen abiertas, de la que cierra '
        f"primero a la última.</p><p class=\"nota\">Actualizado el {e(_actualizado(ahora))}. Fuente: Dirección ChileCompra.</p></div>"
        f"{filtros_html(getattr(rubro, 'subtipos', None)) if lista else ''}"
        f'<div class="panel">{CABEZAL if lista else ""}'
        f'<ul class="lista" data-vivo data-limite="30" data-minimas="{e(json.dumps(horas_minimas or {}, ensure_ascii=False))}" aria-label="Compras abiertas de {e(rubro.nombre.lower())}">{filas}</ul>'
        f'<div class="estado" data-vacio{vacio}><h2>Ahora no hay compras abiertas de este rubro{" en esta región" if region else ""}</h2>'
        "<p>La lista se renueva cada mañana. Pide un informe gratis y te mandamos las que estén abiertas en tu rubro y región.</p>"
        f'<a class="boton" href="{FORMULARIO}">Pide tu informe gratis</a></div></div>'
        f'<div class="pie-lista"><p>El disco se vacía durante las últimas 24 horas. Fuente: Dirección ChileCompra.</p>{PREGUNTA}</div>'
        f"{regiones_html(rubro, conteos_region, region) if conteos_region is not None else ''}"
        f'<aside class="cierre"><h2>Recíbelas en tu correo</h2><p>Pide un informe gratis con las compras abiertas de tu rubro y región. Una vez, sin compromiso y sin llamadas.</p>'
        f'<a class="boton lima" href="{FORMULARIO}">Pide tu informe gratis</a></aside>'
    )
    return _pagina(
        f"{nombre}: compras abiertas del Estado | Oferta Lista",
        cuerpo,
        rubro.id,
        rubros,
        f"Compras Ágiles y licitaciones abiertas de {rubro.nombre.lower()}{donde} en Mercado Público, actualizadas cada mañana.",
        ruta=f"oportunidades/{archivo_region(rubro.id, region)}" if region else None,
    )



# Guías (T-37): las piezas educativas de LinkedIn, como páginas para Google.
# Texto fijo con datos fechados y su fuente. Viven en docs/aprende/ (un nivel, como privacidad).
GUIAS = [
    {
        "archivo": "compra-agil.html",
        "titulo": "¿Qué es una Compra Ágil?",
        "corto": "Compra Ágil",
        "descripcion": "Qué es una Compra Ágil de Mercado Público, hasta qué monto cubre, quién puede cotizar en el primer llamado y por qué hay que revisarlas a diario.",
        "entrada": "La forma más corta de venderle al Estado, explicada en simple.",
        "cuerpo": (
            "<h2>Qué es</h2>"
            "<p>Un organismo público publica lo que necesita en Mercado Público, las empresas cotizan en línea y el organismo elige.</p>"
            "<h2>Tres datos que conviene tener claros</h2>"
            "<ol>"
            "<li>Desde el 12 de diciembre de 2024 cubre compras de hasta 100 UTM. Antes eran 30.</li>"
            "<li>El primer llamado de cada Compra Ágil es solo para empresas de menor tamaño.</li>"
            "<li>Se cotiza en el mismo formulario: monto, plazo de entrega y ficha técnica, más una declaración de que no hay conflicto de interés.</li>"
            "</ol>"
            "<h2>Lo difícil es enterarse a tiempo</h2>"
            "<p>En aseo, de las 67 Compras Ágiles abiertas el 16 de diciembre de 2026, 47 cerraban en menos de 24 horas: siete de cada diez. "
            "La mitad pedía $600.000 o menos.</p>"
            "<p>En nuestras listas, las que pasaron a segundo llamado llevan el aviso «Segundo llamado», con su nuevo cierre.</p>"
        ),
        "fuente": "Fuente: Dirección ChileCompra (chilecompra.cl). Conteo de Oferta Lista con su filtro de aseo, al 16 de diciembre de 2026 a las 19:46.",
    },
    {
        "archivo": "letras-de-una-licitacion.html",
        "titulo": "¿Qué dicen las letras de una licitación?",
        "corto": "Letras de una licitación",
        "descripcion": "Qué significan L1, LE, LP y LR en el código de una licitación de Mercado Público, sus tramos en UTM y el plazo mínimo para ofertar.",
        "entrada": "El código de cada licitación dice de qué tamaño es la compra y cuánto tiempo hay para ofertar.",
        "cuerpo": (
            "<p>Cada licitación de Mercado Público tiene un código, como 2123-30-<strong>LE</strong>26. Las letras indican el tamaño de la compra, en UTM, "
            "y el tamaño fija el plazo mínimo para ofertar.</p>"
            '<div class="tabla-guia"><table>'
            "<thead><tr><th>Letras</th><th>Tamaño de la compra</th><th>Plazo mínimo para ofertar</th></tr></thead>"
            "<tbody>"
            "<tr><td>L1</td><td>Menos de 100 UTM</td><td>5 días corridos</td></tr>"
            "<tr><td>LE</td><td>Desde 100 y menos de 1.000 UTM</td><td>10 días corridos (se puede rebajar hasta 5)</td></tr>"
            "<tr><td>LP</td><td>Desde 1.000 y menos de 5.000 UTM</td><td>20 días corridos (se puede rebajar hasta 10)</td></tr>"
            "<tr><td>LR</td><td>5.000 UTM o más</td><td>30 días corridos</td></tr>"
            "</tbody></table></div>"
            "<p>La LQ ya no existe: ChileCompra la eliminó el 23 de octubre de 2025.</p>"
            "<h2>En aseo, la mayoría son LE</h2>"
            "<p>De las 39 licitaciones de aseo abiertas el 17 de diciembre de 2026, 26 eran LE, 5 LP, 4 L1 y 4 LR.</p>"
            "<p>Mirar la letra es la forma más rápida de saber de qué tamaño es el contrato y cuánto tiempo hay para preparar la oferta.</p>"
        ),
        "fuente": "Fuente: Dirección ChileCompra (glosario de tipos de licitación y noticia del 24 de octubre de 2025) y Decreto 661 de 2024 de Hacienda, artículos 36 y 46. "
                  "Conteo de Oferta Lista con su filtro de aseo, con datos al 17 de diciembre de 2026 a las 00:24.",
    },
]


def _cierre_guia():
    return (
        '<div class="guia-sigue"><p>Mira las compras abiertas hoy: '
        '<a href="../oportunidades/aseo.html">Aseo y limpieza</a> · '
        '<a href="../oportunidades/produccion-eventos.html">Producción de eventos</a>.</p>'
        f'<p>¿Quieres ver las de tu rubro y región? <a href="{FORMULARIO}">Pide un informe gratis en el formulario</a>.</p></div>'
    )


def pagina_guia(guia, rubros):
    otras = "".join(
        f'<a href="{e(g["archivo"])}">{e(g["titulo"])}</a>' for g in GUIAS if g is not guia
    )
    cuerpo = (
        f'<div class="titular"><p class="etiqueta">Guías · {e(guia["corto"])}</p><h1>{e(guia["titulo"])}</h1>'
        f'<p class="entrada">{e(guia["entrada"])}</p></div>'
        f'<article class="texto-legal guia">{guia["cuerpo"]}{_cierre_guia()}'
        f'<p class="nota">{e(guia["fuente"])} {e(INDEPENDIENTE)}</p>'
        f'<p class="otras-guias">Otra guía: {otras}</p></article>'
    )
    return _pagina(
        f"{guia['titulo']} | Oferta Lista", cuerpo, None, rubros, guia["descripcion"],
        ruta=f"aprende/{guia['archivo']}", en_oportunidades=False,
    )


def pagina_guias(rubros):
    items = "".join(
        f'<li><a href="{e(g["archivo"])}"><strong>{e(g["titulo"])}</strong><span>{e(g["entrada"])}</span></a></li>'
        for g in GUIAS
    )
    cuerpo = (
        '<div class="titular"><p class="etiqueta">Guías</p><h1>Lo básico para venderle al Estado</h1>'
        '<p class="entrada">Explicaciones cortas, con datos reales y su fuente.</p></div>'
        f'<ul class="lista-guias">{items}</ul>'
    )
    return _pagina(
        "Guías para venderle al Estado | Oferta Lista", cuerpo, None, rubros,
        "Guías cortas sobre Mercado Público: qué es una Compra Ágil y qué dicen las letras de una licitación.",
        ruta="aprende/", en_oportunidades=False,
    )

def pagina_privacidad(rubros):
    """docs/privacidad/: qué datos guardamos y para qué (T-13). Sin nombres ni correos personales."""
    cuerpo = (
        '<div class="titular"><p class="etiqueta">Privacidad</p><h1>Tus datos, en simple</h1>'
        '<p class="entrada">Qué guardamos, para qué y cómo dejar de recibir correos.</p></div>'
        '<div class="texto-legal">'
        '<h2>Qué datos pedimos</h2>'
        '<p>En el formulario de inscripción, que es de Google Forms, pedimos el nombre de tu empresa, tu correo, tu rubro y tus regiones. '
        'Los usamos solo para mandarte el informe que pediste, los avisos si contratas un plan y las respuestas a lo que nos preguntes, por ejemplo el análisis de unas bases.</p>'
        '<h2>Qué no hacemos</h2>'
        '<p>No vendemos ni compartimos tus datos. No te llamamos: todo es por escrito.</p>'
        '<h2>Cómo dejar de recibir correos</h2>'
        '<p>Responde «no» a cualquiera de nuestros correos y te sacamos de la lista. No te volvemos a escribir.</p>'
        '<h2>Correos a empresas</h2>'
        '<p>A veces escribimos a una empresa a su correo de contacto, publicado en su propio sitio, para contarle de una compra pública abierta que puede servirle. '
        'Si responde «no», no le volvemos a escribir.</p>'
        '<h2>Visitas al sitio</h2>'
        '<p>Contamos las visitas con Cloudflare Web Analytics, que no usa cookies, no guarda nada en tu navegador y no sigue a cada persona. '
        'Solo vemos totales: qué páginas se visitan y desde dónde llegan.</p>'
        '<h2>De dónde salen las compras</h2>'
        f'<p>{e(FUENTE)} {e(INDEPENDIENTE)}</p>'
        '<h2>Preguntas o borrar tus datos</h2>'
        f'<p>Escríbenos por el <a href="{FORMULARIO}">formulario</a> o responde a uno de nuestros correos, y borramos tus datos.</p>'
        '<p class="nota">Actualizada el 17 de diciembre de 2026.</p>'
        '</div>'
    )
    return _pagina(
        "Privacidad | Oferta Lista",
        cuerpo,
        None,
        rubros,
        "Qué datos guarda Oferta Lista, para qué los usa y cómo dejar de recibir correos.",
        ruta="privacidad/",
        en_oportunidades=False,
    )


def pagina_indice(rubros, conteos, ahora):
    filas = "".join(
        f'<li><a href="{e(r.id)}.html"><strong>{e(r.nombre)}</strong><span>{conteos.get(r.id, 0)} abiertas</span></a></li>'
        for r in rubros
    )
    cuerpo = (
        '<div class="titular"><p class="etiqueta">Compras abiertas</p><h1>Compras del Estado abiertas, por rubro</h1>'
        '<p class="entrada">Compras Ágiles y licitaciones de Mercado Público que siguen abiertas.</p>'
        f'<p class="nota">Actualizado el {e(_actualizado(ahora))}. Fuente: Dirección ChileCompra.</p></div>'
        f'<ul class="rubros">{filas}</ul>'
        '<aside class="cierre"><h2>Recíbelas en tu correo</h2><p>Pide un informe gratis con las compras abiertas de tu rubro y región. Una vez, sin compromiso y sin llamadas.</p>'
        f'<a class="boton lima" href="{FORMULARIO}">Pide tu informe gratis</a></aside>'
    )
    return _pagina(
        "Compras del Estado abiertas por rubro | Oferta Lista",
        cuerpo,
        None,
        rubros,
        "Compras Ágiles y licitaciones abiertas de Mercado Público, ordenadas por rubro y actualizadas cada mañana.",
    )


def datos_portada(rubros, por_rubro, ahora, maximo=400, horas_minimas=None, revisadas=None):
    """Lo que la portada necesita para mostrar y filtrar las compras abiertas (datos públicos de Mercado Público).

    El tope es alto a propósito: la portada cuenta las compras por rubro y por región, y esas cifras tienen que
    salir de la lista completa (con 100, aseo mostraba 100 de 107). Los campos sin dato no se escriben, para que
    el archivo pese menos. revisadas: cuántas compras nuevas leyó la última actualización (va en «Cómo funciona»).
    """
    salida = {"actualizado": ahora.isoformat(timespec="seconds"), "fuente": "Dirección ChileCompra",
              "horas_minimas": horas_minimas or {}, "rubros": []}
    if isinstance(revisadas, int) and revisadas > 0:
        salida["revisadas"] = revisadas
    for r in rubros:
        ops = ordenar(por_rubro.get(r.id, []))
        items = []
        for op in ops[:maximo]:
            monto = op.get("monto")
            moneda = (op.get("moneda") or "CLP").upper()
            item = {
                "nombre": nombre_legible(op),
                "organismo": organismo_legible(op),
                "region": region_corta(op.get("region")),
                "comuna": op.get("comuna"),
                "monto": monto if isinstance(monto, (int, float)) and monto > 0 else None,
                "moneda": None if moneda in ("CLP", "PESO", "PESOS") else op.get("moneda"),
                "publicada": op.get("publicada"),
                "cierre": op.get("cierre"),
                "tipo": op.get("tipo"),
                "codigo": op.get("codigo"),
                "url": op.get("url"),
                "llamado": op.get("llamado") if op.get("llamado") == "segundo_llamado" else None,
                "subtipo": op.get("subtipo") if getattr(r, "subtipos", None) else None,
                "recomendacion": op.get("recomendacion"),
                "motivo": op.get("motivo"),
                "descripcion": descripcion_legible(op, 400),
            }
            items.append({k: v for k, v in item.items() if v})
        salida["rubros"].append({
            "id": r.id,
            "nombre": r.nombre,
            "publico": r.publico,
            "abiertas": len(ops),
            "pagina": f"oportunidades/{r.id}.html",
            **({"subtipos": r.subtipos} if getattr(r, "subtipos", None) else {}),
            "items": items,
        })
    return salida


def resumen_texto(rubro, ops, ahora, maximo):
    """Texto plano para que el agente redacte el correo semanal (no se publica).
    En un rubro con subtipos (aseo: servicio e insumos, T-11) va una parte por subtipo, cada una con hasta `maximo`."""
    subtipos = getattr(rubro, "subtipos", None) or {}
    if not subtipos:
        lista = ordenar(ops)[:maximo]
        lineas = [
            f"Resumen de {rubro.nombre} — {ahora:%Y-%m-%d}",
            f"{len(ops)} oportunidades abiertas; se muestran {len(lista)}, por fecha de cierre.",
            "",
        ]
        lineas += _lineas_resumen(lista, ahora)
        return "\n".join(lineas + [FUENTE, INDEPENDIENTE])
    partes = [(k, v) for k, v in subtipos.items()] + [("", "Sin clasificar")]
    lineas = [f"Resumen de {rubro.nombre} — {ahora:%Y-%m-%d}",
              f"{len(ops)} oportunidades abiertas, separadas en " + " y ".join(v.lower() for v in subtipos.values()) + ".", ""]
    for clave, nombre in partes:
        grupo = [op for op in ops if (op.get("subtipo") or "") == clave]
        if not grupo:
            continue
        lista = ordenar(grupo)[:maximo]
        lineas += [f"## {nombre}: {len(grupo)} abiertas; se muestran {len(lista)}, por fecha de cierre.", ""]
        lineas += _lineas_resumen(lista, ahora)
    return "\n".join(lineas + [FUENTE, INDEPENDIENTE])


def _lineas_resumen(lista, ahora):
    lineas = []
    for op in lista:
        lineas += [
            f"- [{op.get('recomendacion')}] {op.get('nombre')}",
            f"  {op.get('tipo')} · {op.get('organismo')} · {op.get('region')}",
            f"  {cierre_texto(op, ahora)} · {monto_texto(op)} · Código {op.get('codigo')}",
            f"  Motivo: {op.get('motivo')}",
        ]
        if op.get("url"):
            lineas.append(f"  Enlace: {op['url']}")
        lineas.append("")
    return lineas
