"""Genera las páginas públicas por rubro y los resúmenes en texto."""
import html
import json
import re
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


def _pagina(titulo, cuerpo, actual, rubros, descripcion):
    ruta = "oportunidades/" + (f"{actual}.html" if actual else "")
    pestanas = [("./", "Todos", actual is None)]
    pestanas += [(f"{r.id}.html", r.nombre, actual == r.id) for r in rubros]
    enlaces = "".join(
        f'<a href="{e(url)}"{" aria-current=" + chr(34) + "page" + chr(34) if es_actual else ""}>{e(nombre)}</a>'
        for url, nombre, es_actual in pestanas
    )
    pie_rubros = "".join(f'<a href="{e(r.id)}.html">{e(r.nombre)}</a>' for r in rubros)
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
<nav class="menu" aria-label="Principal"><a href="./" aria-current="true">Oportunidades</a><a href="../#mapa">Regiones</a><a href="../#como">Cómo funciona</a><a href="../#planes">Planes</a><a href="../#preguntas">Preguntas</a></nav>
<a class="boton lima chico" href="{FORMULARIO}">Resumen gratis</a>
</div></header>
<main class="pagina contenedor" id="contenido">
<nav class="pestanas" aria-label="Rubros">{enlaces}</nav>
{cuerpo}
</main>
<footer class="pie"><div class="contenedor">
<a class="marca" href="../">{_logo("logo-fondo-oscuro.svg")}</a>
<nav aria-label="Pie de página">{pie_rubros}<a href="../#planes">Planes</a><a href="{FORMULARIO}">Recibe el resumen gratis</a></nav>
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


def pagina_rubro(rubro, ops, rubros, ahora, horas_minimas=None):
    """horas_minimas viene de config/rubros.json: con menos tiempo que eso, lista.js cambia la lectura a «No postular»."""
    lista = ordenar(ops)
    filas = "\n".join(fila(op, rubro.nombre) for op in lista)
    vacio = "" if not lista else " hidden"
    cuerpo = (
        f'<div class="titular"><p class="etiqueta">Compras abiertas · {e(rubro.nombre)}</p>'
        f'<h1>{e(rubro.nombre)}: <span data-cuenta-pagina>{len(lista)}</span> compras abiertas</h1>'
        '<p class="entrada">Compras Ágiles y licitaciones de Mercado Público que siguen abiertas, de la que cierra '
        f"primero a la última.</p><p class=\"nota\">Actualizado el {e(_actualizado(ahora))}. Fuente: Dirección ChileCompra.</p></div>"
        f"{filtros_html(getattr(rubro, 'subtipos', None)) if lista else ''}"
        f'<div class="panel">{CABEZAL if lista else ""}'
        f'<ul class="lista" data-vivo data-limite="30" data-minimas="{e(json.dumps(horas_minimas or {}, ensure_ascii=False))}" aria-label="Compras abiertas de {e(rubro.nombre.lower())}">{filas}</ul>'
        f'<div class="estado" data-vacio{vacio}><h2>Ahora no hay compras abiertas de este rubro</h2>'
        "<p>La lista se renueva cada mañana. Con el resumen gratis te llegan los lunes las que estén abiertas.</p>"
        f'<a class="boton" href="{FORMULARIO}">Recibe el resumen gratis</a></div></div>'
        f'<div class="pie-lista"><p>El disco se vacía durante las últimas 24 horas. Fuente: Dirección ChileCompra.</p></div>'
        f'<aside class="cierre"><h2>Recíbelas en tu correo</h2><p>Un resumen los lunes con las compras abiertas de tu rubro. Es gratis y sin llamadas.</p>'
        f'<a class="boton lima" href="{FORMULARIO}">Recibe el resumen gratis</a></aside>'
    )
    return _pagina(
        f"{rubro.nombre}: compras abiertas del Estado | Oferta Lista",
        cuerpo,
        rubro.id,
        rubros,
        f"Compras Ágiles y licitaciones abiertas de {rubro.nombre.lower()} en Mercado Público, actualizadas cada mañana.",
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
        '<aside class="cierre"><h2>Recíbelas en tu correo</h2><p>Un resumen los lunes con las compras abiertas de tu rubro. Es gratis y sin llamadas.</p>'
        f'<a class="boton lima" href="{FORMULARIO}">Recibe el resumen gratis</a></aside>'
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
