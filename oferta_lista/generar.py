"""Genera las páginas públicas por rubro y los resúmenes en texto."""
import html

from .oportunidades import leer_fecha

DIAS = ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"]
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
CLASE = {"Postular": "go", "Revisar": "wait", "No postular": "no"}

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


ESTILO = """:root{color-scheme:light dark;--bg:light-dark(#ffffff,#101418);--ink:light-dark(#101418,#eef1f4);--slate:light-dark(#4a5563,#aab4c0);--line:light-dark(#dfe3e8,#2b333d);--yellow:#ffd84a;--go:light-dark(#1f6b45,#7fd3a6);--wait:light-dark(#7a5a00,#ffd84a);--no:light-dark(#5b6470,#9aa4b0)}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Manrope,system-ui,sans-serif}
.wrap{max-width:980px;margin:0 auto;padding:0 20px}
header{border-bottom:1px solid var(--line)}header .wrap{display:flex;gap:16px;align-items:center;min-height:60px;flex-wrap:wrap}
.brand{font-weight:800;font-size:19px;text-decoration:none;color:inherit}.brand b{background:var(--yellow);color:#101418;padding:0 6px;border-radius:4px;margin-left:2px}
nav{margin-left:auto;display:flex;gap:14px;flex-wrap:wrap}nav a{color:var(--slate);font-weight:600;text-decoration:none}nav a[aria-current]{color:var(--ink);text-decoration:underline}
h1{font-size:clamp(28px,4vw,40px);line-height:1.1;margin:36px 0 8px}
.sub{color:var(--slate);margin:0 0 24px}
.opp{display:grid;gap:4px;padding:16px 0;border-bottom:1px solid var(--line)}
.tag{justify-self:start;font-size:13px;font-weight:800;padding:2px 10px;border-radius:999px;border:1.5px solid currentColor}
.tag.go{color:var(--go)}.tag.wait{color:var(--wait)}.tag.no{color:var(--no)}
.opp h2{font-size:18px;line-height:1.3;margin:0}.opp h2 a{color:inherit}
.meta{font-size:14px;color:var(--slate)}.why{font-size:15px}
.empty{padding:28px 0;color:var(--slate)}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:16px}
.card{border:1px solid var(--line);border-radius:14px;padding:20px;text-decoration:none;color:inherit}.card strong{font-size:34px;display:block}
footer{margin:40px 0;font-size:14px;color:var(--slate)}footer p{margin:4px 0}
@media (prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}}"""


def _pagina(titulo, cuerpo, nav_html, descripcion):
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(titulo)}</title>
<meta name="description" content="{e(descripcion)}">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Manrope:wght@400;600;700;800&display=swap">
<style>{ESTILO}</style>
</head>
<body>
<header><div class="wrap"><a class="brand" href="../">Oferta<b>Lista</b></a><nav aria-label="Rubros">{nav_html}</nav></div></header>
<main class="wrap">
{cuerpo}
</main>
<footer class="wrap"><p>{e(AVISO)}</p><p>{e(FUENTE)}</p><p><a href="../#contacto">Recibe gratis el resumen semanal de tu rubro</a></p></footer>
</body>
</html>
"""


def _nav(rubros, actual):
    inicio = ' aria-current="page"' if actual is None else ""
    partes = [f'<a href="./"{inicio}>Todos los rubros</a>']
    for r in rubros:
        marca = ' aria-current="page"' if actual == r.id else ""
        partes.append(f'<a href="{e(r.id)}.html"{marca}>{e(r.nombre)}</a>')
    return "".join(partes)


def articulo(op, ahora):
    etiqueta = op.get("recomendacion") or "Revisar"
    titulo = e(op.get("nombre"))
    if op.get("url"):
        titulo = f'<a href="{e(op["url"])}" rel="noopener">{titulo}</a>'
    lugar = " · ".join(x for x in (op.get("organismo"), op.get("region")) if x)
    meta = " · ".join(x for x in (op.get("tipo"), lugar, cierre_texto(op, ahora), monto_texto(op), f"Código {op.get('codigo')}") if x)
    return (
        f'<article class="opp"><span class="tag {CLASE.get(etiqueta, "wait")}">{e(etiqueta)}</span>'
        f"<h2>{titulo}</h2><div class=\"meta\">{e(meta)}</div><div class=\"why\">{e(op.get('motivo'))}</div></article>"
    )


def pagina_rubro(rubro, ops, rubros, ahora):
    lista = ordenar(ops)
    actualizado = f"{DIAS[ahora.weekday()]} {ahora.day} {MESES[ahora.month - 1]} {ahora:%Y}, {ahora:%H:%M}"
    if lista:
        cuerpo_lista = "\n".join(articulo(op, ahora) for op in lista)
    else:
        cuerpo_lista = '<p class="empty">Hoy no hay oportunidades abiertas de este rubro. La lista se actualiza cada mañana.</p>'
    cuerpo = (
        f"<h1>{e(rubro.nombre)}: oportunidades abiertas</h1>"
        f'<p class="sub">{len(lista)} Compras Ágiles y licitaciones abiertas, ordenadas por fecha de cierre. Actualizado el {e(actualizado)}.</p>'
        f"{cuerpo_lista}"
    )
    return _pagina(
        f"{rubro.nombre}: oportunidades abiertas · Oferta Lista",
        cuerpo,
        _nav(rubros, rubro.id),
        f"Compras Ágiles y licitaciones abiertas de {rubro.nombre.lower()} en Mercado Público, actualizadas cada mañana.",
    )


def pagina_indice(rubros, conteos, ahora):
    actualizado = f"{DIAS[ahora.weekday()]} {ahora.day} {MESES[ahora.month - 1]} {ahora:%Y}, {ahora:%H:%M}"
    tarjetas = "".join(
        f'<a class="card" href="{e(r.id)}.html"><strong>{conteos.get(r.id, 0)}</strong>{e(r.nombre)}</a>' for r in rubros
    )
    cuerpo = (
        "<h1>Oportunidades abiertas por rubro</h1>"
        f'<p class="sub">Compras Ágiles y licitaciones de Mercado Público que siguen abiertas. Actualizado el {e(actualizado)}.</p>'
        f'<div class="cards">{tarjetas}</div>'
    )
    return _pagina(
        "Oportunidades abiertas · Oferta Lista",
        cuerpo,
        _nav(rubros, None),
        "Compras Ágiles y licitaciones abiertas de Mercado Público, ordenadas por rubro y actualizadas cada mañana.",
    )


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
