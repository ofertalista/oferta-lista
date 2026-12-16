"""Genera las páginas públicas por rubro y los resúmenes en texto."""
import html
from zoneinfo import ZoneInfo

from .oportunidades import leer_fecha

DIAS = ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"]
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]

FUENTE = "Fuente de los datos: Dirección ChileCompra (Mercado Público). Oferta Lista es un servicio independiente."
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


def region_corta(region):
    r = str(region or "")
    for prefijo in ("Región de la ", "Región del ", "Región de ", "Región "):
        if r.startswith(prefijo):
            r = r[len(prefijo):]
            break
    for sufijo in (" de Santiago", " y de la Antártica Chilena", " y de la Antártica"):
        if r.endswith(sufijo):
            r = r[: -len(sufijo)]
    return r[:1].upper() + r[1:]


def _pagina(titulo, cuerpo, actual, rubros, descripcion):
    enlaces = ['<a href="./"' + (' aria-current="page"' if actual is None else "") + ">Todos los rubros</a>"]
    for r in rubros:
        marca = ' aria-current="page"' if actual == r.id else ""
        enlaces.append(f'<a href="{e(r.id)}.html"{marca}>{e(r.nombre)}</a>')
    return f"""<!DOCTYPE html>
<html lang="es-CL">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(titulo)}</title>
<meta name="description" content="{e(descripcion)}">
<meta name="theme-color" content="#143a31">
<link rel="preload" href="../fuentes/archivo.woff2" as="font" type="font/woff2" crossorigin>
<link rel="icon" href="../marca/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="../estilo.css">
</head>
<body>
<header class="cabecera"><div class="contenedor"><a class="marca" href="../"><svg class="simbolo" aria-hidden="true" viewBox="0 0 82 69" width="31" height="26"><rect width="66" height="17" rx="3.2" fill="#143a31"/><rect x="16" y="26" width="66" height="17" rx="3.2" fill="#5a2d8c"/><rect y="52" width="44" height="17" rx="3.2" fill="#143a31"/><circle cx="6.5" cy="34.5" r="5.2" fill="none" stroke="#143a31" stroke-width="2.6"/></svg>Oferta Lista</a><nav class="menu" aria-label="Rubros">{"".join(enlaces)}<a class="boton chico" href="../#contacto">Pedir el resumen gratis</a></nav></div></header>
<main class="pagina contenedor">
{cuerpo}
</main>
<footer class="pie contenedor"><p>{e(AVISO)}</p><p>{e(FUENTE)}</p></footer>
<script src="../lista.js" defer></script>
</body>
</html>
"""


def fila(op):
    rec = op.get("recomendacion") or "Revisar"
    clase = {"Postular": "postular", "No postular": "no"}.get(rec, "revisar")
    nombre = e(op.get("nombre"))
    if op.get("url"):
        nombre = f'<a href="{e(op["url"])}" rel="noopener">{nombre}</a>'
    c = leer_fecha(op.get("cierre"))
    cierre = f"<b>{e(fecha_corta(c))}</b>" if c else "<b>No informado</b>"
    quien = e(op.get("organismo") or "Organismo no informado")
    if op.get("region"):
        quien += f"<small>{e(region_corta(op['region']))}</small>"
    atributo = f' data-cierre="{e(op.get("cierre"))}"' if c else ""
    return (
        f"<tr{atributo}>"
        f'<td class="cierra" data-campo="Cierra">{cierre}</td>'
        f'<td class="que">{nombre}<span class="detalle">{e(op.get("tipo"))} {e(op.get("codigo"))}</span></td>'
        f'<td class="quien" data-campo="Compra">{quien}</td>'
        f'<td class="num" data-campo="Monto">{e(monto_texto(op).replace("Monto no informado", "No informado"))}</td>'
        f'<td class="lectura"><span class="sello {clase}" title="{e(op.get("motivo"))}">{e(rec)}</span></td>'
        "</tr>"
    )


def pagina_rubro(rubro, ops, rubros, ahora):
    lista = ordenar(ops)
    actualizado = f"{DIAS[ahora.weekday()]} {ahora.day} {MESES[ahora.month - 1]} {ahora:%Y} a las {ahora:%H:%M}"
    if lista:
        filas = "\n".join(fila(op) for op in lista)
    else:
        filas = '<tr class="vacio"><td colspan="5">Hoy no hay compras abiertas de este rubro. La lista se renueva cada mañana.</td></tr>'
    cuerpo = (
        f'<h1>{e(rubro.nombre)}: <span data-cuenta-pagina>{len(lista)}</span> compras abiertas</h1>'
        f'<p class="entrada">Compras Ágiles y licitaciones de Mercado Público que siguen abiertas, ordenadas por cierre. '
        f"Actualizado el {e(actualizado)}.</p>"
        '<div class="invitacion"><a class="boton" href="../#contacto">Recibir estas compras en mi correo</a>'
        '<span class="nota">El resumen de los lunes es gratis.</span></div>'
        '<div class="listado" style="margin-top:36px"><div class="hoja"><table class="lista" data-vivo>'
        f"<caption>Compras abiertas de {e(rubro.nombre.lower())}, de la que cierra primero a la última.</caption>"
        '<thead><tr><th scope="col">Cierra</th><th scope="col">Qué piden</th><th scope="col">Quién compra</th>'
        '<th scope="col" class="num">Monto disponible</th><th scope="col">Nuestra lectura</th></tr></thead>'
        f"<tbody>{filas}</tbody></table></div></div>"
    )
    return _pagina(
        f"{rubro.nombre}: compras abiertas del Estado | Oferta Lista",
        cuerpo,
        rubro.id,
        rubros,
        f"Compras Ágiles y licitaciones abiertas de {rubro.nombre.lower()} en Mercado Público, actualizadas cada mañana.",
    )


def pagina_indice(rubros, conteos, ahora):
    actualizado = f"{DIAS[ahora.weekday()]} {ahora.day} {MESES[ahora.month - 1]} {ahora:%Y} a las {ahora:%H:%M}"
    filas = "".join(
        f'<li><a href="{e(r.id)}.html"><strong>{e(r.nombre)}</strong><span>{conteos.get(r.id, 0)} abiertas</span></a></li>'
        for r in rubros
    )
    cuerpo = (
        "<h1>Compras del Estado abiertas, por rubro</h1>"
        f'<p class="entrada">Compras Ágiles y licitaciones de Mercado Público que siguen abiertas. Actualizado el {e(actualizado)}.</p>'
        f'<ul class="rubros">{filas}</ul>'
        '<div class="invitacion"><a class="boton" href="../#contacto">Pedir el resumen gratis</a>'
        '<span class="nota">Te mandamos las de tu rubro cada lunes, sin costo.</span></div>'
    )
    return _pagina(
        "Compras del Estado abiertas por rubro | Oferta Lista",
        cuerpo,
        None,
        rubros,
        "Compras Ágiles y licitaciones abiertas de Mercado Público, ordenadas por rubro y actualizadas cada mañana.",
    )


def datos_portada(rubros, por_rubro, ahora, maximo=25):
    """Lo que la portada necesita para mostrar la lista de hoy (datos públicos de Mercado Público)."""
    salida = {"actualizado": ahora.isoformat(timespec="seconds"), "fuente": "Dirección ChileCompra", "rubros": []}
    for r in rubros:
        ops = ordenar(por_rubro.get(r.id, []))
        salida["rubros"].append({
            "id": r.id,
            "nombre": r.nombre,
            "publico": r.publico,
            "abiertas": len(ops),
            "pagina": f"oportunidades/{r.id}.html",
            "items": [
                {
                    "nombre": op.get("nombre"),
                    "organismo": op.get("organismo"),
                    "region": op.get("region"),
                    "monto": op.get("monto") if isinstance(op.get("monto"), (int, float)) and op.get("monto") > 0 else None,
                    "cierre": op.get("cierre"),
                    "tipo": op.get("tipo"),
                    "codigo": op.get("codigo"),
                    "url": op.get("url") or "",
                    "recomendacion": op.get("recomendacion"),
                }
                for op in ops[:maximo]
            ],
        })
    return salida


def resumen_texto(rubro, ops, ahora, maximo):
    """Texto plano para que el agente redacte el correo semanal (no se publica)."""
    lista = ordenar(ops)[:maximo]
    lineas = [
        f"Resumen de {rubro.nombre} — {ahora:%Y-%m-%d}",
        f"{len(ops)} oportunidades abiertas; se muestran {len(lista)}, por fecha de cierre.",
        "",
    ]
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
    lineas.append(FUENTE)
    return "\n".join(lineas)
