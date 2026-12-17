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


def _llamado(valor):
    """En qué llamado está una Compra Ágil. La API real manda un número en `estado_convocatoria`
    (la corrida del 17-dic se cayó porque el código esperaba texto). Mientras no se confirme qué número
    es el segundo llamado (T-30), el número se guarda tal cual, como texto, y no se muestra ningún aviso."""
    if isinstance(valor, bool) or not valor:
        return ""
    if isinstance(valor, (int, float)):
        return str(int(valor))
    return str(valor).strip()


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
    monto_clp = _numero(montos.get("monto_disponible_clp"))
    return {
        "codigo": codigo,
        "tipo": "Compra Ágil",
        "nombre": (d.get("nombre") or item.get("nombre") or "").strip(),
        "descripcion": (d.get("descripcion") or convocatoria.get("descripcion") or "").strip(),
        "productos": [p for p in productos if p][:20],
        "organismo": (institucion.get("organismo_comprador") or "").strip(),
        "region": (institucion.get("nombre_region") or "").strip(),
        "comuna": "",
        "monto": monto_clp if monto_clp is not None else _numero(montos.get("monto_disponible")),
        "moneda": "CLP" if monto_clp is not None else (montos.get("moneda") or "CLP"),
        "publicada": fecha_iso(fechas.get("fecha_publicacion")),
        "cierre": fecha_iso(fechas.get("fecha_cierre")),
        "ofertas": (d.get("resumen") or item.get("resumen") or {}).get("total_ofertas_recibidas"),
        "llamado": _llamado(convocatoria.get("estado_convocatoria")),
        "url": url_plantilla.format(codigo=urllib.parse.quote(codigo)) if (url_plantilla and codigo) else "",
    }
