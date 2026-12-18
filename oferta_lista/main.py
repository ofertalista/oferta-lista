"""Proceso diario: descarga, filtra, guarda y publica.

Uso:
    python -m oferta_lista.main                  # con la API real (necesita MP_TICKET)
    python -m oferta_lista.main --archivos tests/datos --ahora 2026-12-15T09:00:00-03:00
    python -m oferta_lista.main --solo-paginas   # rehace las páginas con data/, sin consultar la API
    python -m oferta_lista.main --saltar-si-fresco 50   # no consulta si los datos tienen menos de 50 min y no hubo errores

Códigos de salida: 0 bien; 1 fallaron las dos fuentes y no hay nada nuevo; 2 falta configuración o ticket;
3 se publicó, pero una de las dos fuentes falló (el workflow lo marca en rojo después de guardar).
"""
import argparse
import json
import os
import sys
import urllib.parse
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from . import generar
from .api import Cliente, ErrorAPI, FuenteArchivos
from .filtros import Rubro, clasificar, prefiltro_nombre, recomendar
from .oportunidades import al_dia_compra_agil, desde_compra_agil, desde_licitacion, leer_fecha

RAIZ = Path(__file__).resolve().parent.parent


def cargar_json(ruta, defecto):
    try:
        with open(ruta, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return defecto


def guardar(ruta, contenido):
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    texto = contenido if isinstance(contenido, str) else json.dumps(contenido, ensure_ascii=False, indent=1)
    ruta.write_text(texto, encoding="utf-8")


def recoger(fuente, cfg, rubros, ahora, errores):
    nuevas = []
    dias = int(cfg.get("dias_atras", 1))

    # Licitaciones (v1): lista por fecha, detalle solo de lo que puede calzar.
    try:
        vistos = set()
        for d in range(dias + 1):
            for x in fuente.licitaciones_por_fecha((ahora - timedelta(days=d)).date()):
                codigo = x.get("CodigoExterno")
                if not codigo or codigo in vistos:
                    continue
                vistos.add(codigo)
                if str(x.get("CodigoEstado", "5")) not in ("5", "Publicada", "publicada"):
                    continue
                if not prefiltro_nombre(x.get("Nombre"), rubros):
                    continue
                detalle = fuente.licitacion(codigo) or x
                nuevas.append(desde_licitacion(detalle))
    except ErrorAPI as ex:
        errores.append(f"Licitaciones: {ex}")

    # Compra Ágil (v2): la lista trae nombre y descripción, suficiente para filtrar.
    try:
        desde = ahora - timedelta(days=dias, hours=2)
        for item in fuente.compras_agiles(desde, ahora, max_paginas=int(cfg.get("max_paginas_compra_agil", 200))):
            try:
                op = desde_compra_agil(item, url_plantilla=cfg.get("url_compra_agil", ""))
            except (AttributeError, KeyError, TypeError, ValueError) as ex:
                # Una compra con un campo raro no puede botar la corrida entera (17-dic): se salta y queda en el log.
                print(f"Aviso: se saltó una Compra Ágil que no se pudo leer ({type(ex).__name__}: {ex})")
                continue
            if cfg.get("detalle_compra_agil") and clasificar(op, rubros, cfg["umbral_puntaje"]):
                det = fuente.compra_agil(op["codigo"])
                if det:
                    op = desde_compra_agil(item, det, cfg.get("url_compra_agil", ""))
            nuevas.append(op)
    except ErrorAPI as ex:
        errores.append(f"Compra Ágil: {ex}")
    llamados = {}
    for op in nuevas:
        if op.get("tipo") == "Compra Ágil":
            llamados[op.get("llamado") or "(vacío)"] = llamados.get(op.get("llamado") or "(vacío)", 0) + 1
    if llamados:
        # Para T-30: qué valores trae estado_convocatoria (sin datos privados ni el ticket).
        print("Compras Ágiles por estado_convocatoria:", dict(sorted(llamados.items())))
    return nuevas


def publicar(raiz, rubros, abiertas, ahora, cfg, revisadas=None):
    """Escribe docs/oportunidades/: una página por rubro, el índice y los datos de la portada."""
    carpeta = raiz / "docs" / "oportunidades"
    minimas = cfg.get("horas_minimas") or {}
    por_rubro = {r.id: [op for op in abiertas if r.id in op["rubros"]] for r in rubros}
    for r in rubros:
        # Una página por región del rubro (T-18): las 16 siempre, aunque hoy no tengan compras.
        por_region = {reg: [op for op in por_rubro[r.id] if generar.region_corta(op.get("region")) == reg]
                      for reg in generar.REGIONES}
        conteos_region = {reg: len(v) for reg, v in por_region.items()}
        guardar(carpeta / f"{r.id}.html",
                generar.pagina_rubro(r, por_rubro[r.id], rubros, ahora, minimas, conteos_region=conteos_region))
        for reg, lista in por_region.items():
            guardar(carpeta / generar.archivo_region(r.id, reg),
                    generar.pagina_rubro(r, lista, rubros, ahora, minimas, region=reg, conteos_region=conteos_region))
    conteos = {k: len(v) for k, v in por_rubro.items()}
    guardar(carpeta / "index.html", generar.pagina_indice(rubros, conteos, ahora))
    guardar(raiz / "docs" / "privacidad" / "index.html", generar.pagina_privacidad(rubros))
    guardar(raiz / "docs" / "aprende" / "index.html", generar.pagina_guias(rubros))
    for guia in generar.GUIAS:
        guardar(raiz / "docs" / "aprende" / guia["archivo"], generar.pagina_guia(guia, rubros))
    datos = generar.datos_portada(rubros, por_rubro, ahora, horas_minimas=minimas, revisadas=revisadas)
    guardar(carpeta / "hoy.json", json.dumps(datos, ensure_ascii=False, separators=(",", ":")))
    return por_rubro


def con_enlace(ops, cfg):
    """Pone el enlace a la ficha a las Compras Ágiles que no lo traen (las de corridas anteriores) y deja su llamado al día."""
    plantilla = cfg.get("url_compra_agil", "")
    for op in ops:
        if plantilla and op.get("tipo") == "Compra Ágil" and op.get("codigo") and not op.get("url"):
            op["url"] = plantilla.format(codigo=urllib.parse.quote(op["codigo"]))
        al_dia_compra_agil(op)
    return ops


def con_subtipo(ops, rubros):
    """Servicio o insumos en aseo (T-11): lo decide el rubro que tiene subtipos en config/rubros.json."""
    for op in ops:
        tipos = [r.subtipo(op) for r in rubros if r.subtipos and r.id in (op.get("rubros") or {})]
        tipos = [t for t in tipos if t]
        if tipos:
            op["subtipo"] = tipos[0]
        else:
            op.pop("subtipo", None)
    return ops


def solo_paginas(raiz, cfg, ahora=None):
    """Rehace las páginas con lo último guardado en data/. La fecha que muestran es la de esos datos."""
    estado = cargar_json(raiz / "data" / "estado.json", {})
    ahora = ahora or leer_fecha(estado.get("ejecutado"))
    if not ahora:
        return None
    rubros = [Rubro(k, v) for k, v in cfg["rubros"].items()]
    ops = con_subtipo(con_enlace(cargar_json(raiz / "data" / "oportunidades.json", []), cfg), rubros)
    return publicar(raiz, rubros, ops, ahora, cfg,
                    estado.get("nuevas_revisadas"))


FUENTES = {"licitaciones": "Licitaciones:", "compra_agil": "Compra Ágil:"}


def fuentes_con_error(errores):
    """Qué fuentes fallaron, según el prefijo con que recoger() anota cada error."""
    return {f for f, prefijo in FUENTES.items() if any(e.startswith(prefijo) for e in errores)}


def codigo_salida(estado):
    if estado["errores"] and estado["nuevas_revisadas"] == 0:
        return 1
    if estado["errores"]:
        return 3
    return 0


def procesar(raiz, fuente, ahora, cfg):
    rubros = [Rubro(k, v) for k, v in cfg["rubros"].items()]
    errores = []
    estado_previo = cargar_json(raiz / "data" / "estado.json", {})
    previas = cargar_json(raiz / "data" / "oportunidades.json", [])
    nuevas = recoger(fuente, cfg, rubros, ahora, errores)

    todas = {op["codigo"]: op for op in previas if op.get("codigo")}
    for op in nuevas:
        if op.get("codigo"):
            todas[op["codigo"]] = op

    con_enlace(todas.values(), cfg)
    abiertas = []
    for op in todas.values():
        cierre = leer_fecha(op.get("cierre"))
        if cierre and cierre <= ahora:
            continue
        calce = clasificar(op, rubros, cfg["umbral_puntaje"])
        if not calce:
            continue
        mejor = max(v["puntaje"] for v in calce.values())
        rec = recomendar(op, mejor, ahora, cfg)
        if rec is None:
            continue
        op["rubros"] = calce
        op["recomendacion"], op["motivo"] = rec
        abiertas.append(op)

    abiertas.sort(key=lambda o: (o.get("cierre") or "9999", o["codigo"]))
    con_subtipo(abiertas, rubros)
    guardar(raiz / "data" / "oportunidades.json", abiertas)

    por_rubro = publicar(raiz, rubros, abiertas, ahora, cfg, len(nuevas))
    conteos = {k: len(v) for k, v in por_rubro.items()}
    for r in rubros:
        recientes = [
            op for op in por_rubro[r.id]
            if (leer_fecha(op.get("publicada")) or ahora) >= ahora - timedelta(days=7)
        ]
        guardar(
            raiz / "resumenes" / f"{ahora:%Y-%m-%d}-{r.id}.txt",
            generar.resumen_texto(r, recientes, ahora, int(cfg.get("resumen_max_items", 15))),
        )

    # Último éxito de cada fuente: si una falla, conserva la hora de su última corrida buena.
    fallidas = fuentes_con_error(errores)
    ultimo_exito = dict(estado_previo.get("ultimo_exito") or {})
    for f in FUENTES:
        if f not in fallidas:
            ultimo_exito[f] = ahora.isoformat()

    estado = {
        "ejecutado": ahora.isoformat(),
        "nuevas_revisadas": len(nuevas),
        "abiertas_por_rubro": conteos,
        "llamadas_api": getattr(fuente, "llamadas", None),
        "errores": errores,
        "ultimo_exito": ultimo_exito,
    }
    guardar(raiz / "data" / "estado.json", estado)
    return estado


def main(argv=None):
    p = argparse.ArgumentParser(description="Oferta Lista: oportunidades diarias de Mercado Público")
    p.add_argument("--raiz", default=str(RAIZ), help="carpeta del proyecto")
    p.add_argument("--archivos", help="carpeta con respuestas guardadas (sin conexión)")
    p.add_argument("--ahora", help="fecha y hora ISO, para pruebas")
    p.add_argument("--solo-paginas", action="store_true", help="rehace las páginas con data/, sin consultar la API")
    p.add_argument("--saltar-si-fresco", type=int, metavar="MINUTOS",
                   help="no consulta la API si la última corrida fue hace menos de MINUTOS y no tuvo errores")
    a = p.parse_args(argv)

    raiz = Path(a.raiz)
    cfg = cargar_json(raiz / "config" / "rubros.json", None)
    if not cfg:
        print("No se pudo leer config/rubros.json", file=sys.stderr)
        return 2
    tz = ZoneInfo(cfg.get("zona_horaria", "America/Santiago"))
    ahora = datetime.fromisoformat(a.ahora).astimezone(tz) if a.ahora else datetime.now(tz)

    if a.solo_paginas:
        por_rubro = solo_paginas(raiz, cfg, ahora if a.ahora else None)
        if por_rubro is None:
            print("Falta data/estado.json: no se sabe de cuándo son los datos", file=sys.stderr)
            return 2
        print(json.dumps({k: len(v) for k, v in por_rubro.items()}, ensure_ascii=False))
        return 0

    if a.saltar_si_fresco:
        previo = cargar_json(raiz / "data" / "estado.json", {})
        hecho = leer_fecha(previo.get("ejecutado"))
        if hecho and not previo.get("errores") and timedelta(0) <= ahora - hecho < timedelta(minutes=a.saltar_si_fresco):
            minutos = int((ahora - hecho).total_seconds() // 60)
            print(f"Los datos son de hace {minutos} min y no tuvieron errores: esta corrida no consulta la API.")
            return 0

    try:
        fuente = FuenteArchivos(a.archivos) if a.archivos else Cliente()
    except ErrorAPI as ex:
        print(f"Error: {ex}", file=sys.stderr)
        return 2

    estado = procesar(raiz, fuente, ahora, cfg)
    print(json.dumps(estado, ensure_ascii=False, indent=1))
    return codigo_salida(estado)


if __name__ == "__main__":
    sys.exit(main())
