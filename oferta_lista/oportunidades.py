"""Convierte las respuestas de la API en un formato común de oportunidad."""
import re
import unicodedata
import urllib.parse
from datetime import datetime
from zoneinfo import ZoneInfo

TZ = ZoneInfo("America/Santiago")
URL_LICITACION = "https://www.mercadopublico.cl/Procurement/Modules/RFB/DetailsAcquisition.aspx?idlicitacion={codigo}"


def normalizar(texto):
    """Minúsculas, sin tildes y con espacios simples, para comparar palabras."""
    t = unicodedata.normalize("NFKD", str(texto or ""))
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    return re.sub(r"\s+", " ", t).strip()


def leer_fecha(valor):
    if not valor:
        return None
    s = str(valor).strip().replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(s)
    except ValueError:
        dt = None
        for formato in ("%d-%m-%Y %H:%M:%S", "%d-%m-%Y %H:%M", "%d/%m/%Y %H:%M", "%Y-%m-%d"):
            try:
                dt = datetime.strptime(s, formato)
                break
            except ValueError:
                continue
        if dt is None:
            return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=TZ)
    return dt


def fecha_iso(valor):
    dt = valor if isinstance(valor, datetime) else leer_fecha(valor)
    return dt.astimezone(TZ).isoformat() if dt else None


def _numero(v):
    if isinstance(v, (int, float)):
        return v
    try:
        return float(str(v).replace(".", "").replace(",", "."))
    except (TypeError, ValueError):
        return None


def desde_licitacion(d):
    comprador = d.get("Comprador") or {}
    fechas = d.get("Fechas") or {}
    items = (d.get("Items") or {}).get("Listado") or []
    productos = [" ".join(x for x in (i.get("NombreProducto"), i.get("Descripcion")) if x) for i in items]
    codigo = (d.get("CodigoExterno") or "").strip()
    return {
        "codigo": codigo,
        "tipo": "Licitación",
        "nombre": (d.get("Nombre") or "").strip(),
        "descripcion": (d.get("Descripcion") or "").strip(),
        "productos": [p for p in productos if p][:20],
        "organismo": (comprador.get("NombreOrganismo") or "").strip(),
        "region": (comprador.get("RegionUnidad") or "").strip(),
        "comuna": (comprador.get("ComunaUnidad") or "").strip(),
        "monto": _numero(d.get("MontoEstimado")),
        "moneda": (d.get("Moneda") or "CLP").strip() or "CLP",
        "publicada": fecha_iso(fechas.get("FechaPublicacion")),
        "cierre": fecha_iso(fechas.get("FechaCierre") or d.get("FechaCierre")),
        "ofertas": None,
        "url": URL_LICITACION.format(codigo=urllib.parse.quote(codigo)) if codigo else "",
    }


LLAMADOS = {1: "primer_llamado", 2: "segundo_llamado"}
_ETIQUETA_LLAMADO = re.compile(r"^\s*(primer|segundo)\s+llamado\s*$", re.IGNORECASE)


def es_etiqueta_de_llamado(texto):
    """La lista de Compra Ágil trae en `convocatoria.descripcion` solo «Primer llamado» o «Segundo llamado»."""
    return bool(_ETIQUETA_LLAMADO.match(texto or ""))


def _llamado(valor, etiqueta=""):
    """En qué llamado está una Compra Ágil. La API manda `estado_convocatoria` como número: 1 es el primer
    llamado y 2 el segundo. Comprobado el 17-dic: en las 124 Compras Ágiles abiertas, el número calza con
    `convocatoria.descripcion` («Primer llamado» o «Segundo llamado»), y la ficha de 3479-1599-COT26 (número 2)
    dice «Segundo llamado». Un número desconocido se guarda tal cual; sin número, se usa la etiqueta."""
    if isinstance(valor, bool):
        valor = None
    if isinstance(valor, (int, float)) or (isinstance(valor, str) and valor.strip().isdigit()):
        n = int(valor)
        return LLAMADOS.get(n, str(n) if n else "")
    texto = str(valor or "").strip()
    if texto:
        return texto
    m = _ETIQUETA_LLAMADO.match(etiqueta or "")
    return f"{m.group(1).lower()}_llamado" if m else ""


def al_dia_compra_agil(op):
    """Pone al día una Compra Ágil guardada por una versión anterior del programa: el llamado como «1» o «2»
    pasa a primer_llamado o segundo_llamado, y la etiqueta del llamado deja de usarse como descripción."""
    if op.get("tipo") != "Compra Ágil":
        return op
    llamado = op.get("llamado")
    if isinstance(llamado, str) and llamado.strip().isdigit():
        op["llamado"] = _llamado(llamado)
    if es_etiqueta_de_llamado(op.get("descripcion")):
        if not op.get("llamado"):
            op["llamado"] = _llamado(None, op["descripcion"])
        op["descripcion"] = ""
    return op


def desde_compra_agil(item, detalle=None, url_plantilla=""):
    d = detalle or item
    institucion = d.get("institucion") or item.get("institucion") or {}
    fechas = d.get("fechas") or item.get("fechas") or {}
    montos = d.get("presupuesto") or d.get("montos") or item.get("montos") or {}
    convocatoria = d.get("convocatoria") or item.get("convocatoria") or {}
    productos = [
        " ".join(x for x in (p.get("nombre"), p.get("descripcion")) if x)
        for p in (d.get("productos_solicitados") or [])
    ]
    codigo = (d.get("codigo") or item.get("codigo") or "").strip()
    # En la lista, convocatoria.descripcion es la etiqueta del llamado, no una descripción de la compra.
    etiqueta = (convocatoria.get("descripcion") or "").strip()
    if not es_etiqueta_de_llamado(etiqueta):
        etiqueta = ""
    monto_clp = _numero(montos.get("monto_disponible_clp"))
    return {
        "codigo": codigo,
        "tipo": "Compra Ágil",
        "nombre": (d.get("nombre") or item.get("nombre") or "").strip(),
        "descripcion": (d.get("descripcion") or ("" if etiqueta else convocatoria.get("descripcion")) or "").strip(),
        "productos": [p for p in productos if p][:20],
        "organismo": (institucion.get("organismo_comprador") or "").strip(),
        "region": (institucion.get("nombre_region") or "").strip(),
        "comuna": "",
        "monto": monto_clp if monto_clp is not None else _numero(montos.get("monto_disponible")),
        "moneda": "CLP" if monto_clp is not None else (montos.get("moneda") or "CLP"),
        "publicada": fecha_iso(fechas.get("fecha_publicacion")),
        "cierre": fecha_iso(fechas.get("fecha_cierre")),
        "ofertas": (d.get("resumen") or item.get("resumen") or {}).get("total_ofertas_recibidas"),
        "llamado": _llamado(convocatoria.get("estado_convocatoria"), etiqueta),
        "url": url_plantilla.format(codigo=urllib.parse.quote(codigo)) if (url_plantilla and codigo) else "",
    }
