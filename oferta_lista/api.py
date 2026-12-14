"""Cliente mínimo para las APIs públicas de Mercado Público (ChileCompra).

- Licitaciones (v1): https://api.mercadopublico.cl/servicios/v1/publico/licitaciones.json
  El ticket va como parámetro ?ticket=.
- Compra Ágil (v2): https://api2.mercadopublico.cl/v2/compra-agil
  El ticket va en el encabezado HTTP "ticket".

El ticket se lee de la variable de entorno MP_TICKET. Nunca se escribe en archivos
ni en mensajes de error: los errores muestran solo la dirección base.
"""
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import timezone

V1 = "https://api.mercadopublico.cl/servicios/v1/publico"
V2 = "https://api2.mercadopublico.cl/v2"


class ErrorAPI(Exception):
    pass


def iso_utc(dt):
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Cliente:
    def __init__(self, ticket=None, pausa=0.35, reintentos=3, timeout=40):
        self.ticket = (ticket or os.environ.get("MP_TICKET", "")).strip()
        if not self.ticket:
            raise ErrorAPI("Falta el ticket: define la variable de entorno MP_TICKET.")
        self.pausa = pausa
        self.reintentos = reintentos
        self.timeout = timeout
        self.llamadas = 0

    def _get(self, base, params, headers=None):
        consulta = urllib.parse.urlencode(params, doseq=True)
        url = f"{base}?{consulta}" if consulta else base
        encabezados = {"Accept": "application/json", "User-Agent": "oferta-lista/1.0"}
        encabezados.update(headers or {})
        req = urllib.request.Request(url, headers=encabezados)
        espera = 2.0
        for intento in range(self.reintentos + 1):
            time.sleep(self.pausa)
            self.llamadas += 1
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    return json.loads(r.read().decode("utf-8"))
            except urllib.error.HTTPError as e:
                if e.code in (429, 500, 502, 503, 504) and intento < self.reintentos:
                    ra = e.headers.get("Retry-After") if e.headers else None
                    time.sleep(min(float(ra), 120) if ra and ra.isdigit() else espera)
                    espera *= 2
                    continue
                raise ErrorAPI(f"HTTP {e.code} en {base}") from None
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
                if intento < self.reintentos:
                    time.sleep(espera)
                    espera *= 2
                    continue
                raise ErrorAPI(f"Sin respuesta válida de {base}: {type(e).__name__}") from None
        raise ErrorAPI(f"Sin respuesta de {base}")

    # Licitaciones (v1)
    def licitaciones_por_fecha(self, fecha):
        datos = self._get(f"{V1}/licitaciones.json", {"fecha": fecha.strftime("%d%m%Y"), "ticket": self.ticket})
        return datos.get("Listado") or []

    def licitacion(self, codigo):
        datos = self._get(f"{V1}/licitaciones.json", {"codigo": codigo, "ticket": self.ticket})
        listado = datos.get("Listado") or []
        return listado[0] if listado else None

    # Compra Ágil (v2)
    def compras_agiles(self, desde, hasta, estado="publicada", max_paginas=200):
        encabezado = {"ticket": self.ticket}
        pagina, total = 1, 1
        while pagina <= total and pagina <= max_paginas:
            datos = self._get(
                f"{V2}/compra-agil",
                {
                    "estado": estado,
                    "publicado_desde": iso_utc(desde),
                    "publicado_hasta": iso_utc(hasta),
                    "tamano_pagina": 50,
                    "numero_pagina": pagina,
                    "ordenar_por": "FechaPublicacion",
                },
                encabezado,
            )
            if datos.get("success") != "OK":
                raise ErrorAPI(f"Compra Ágil respondió con error: {datos.get('errors')}")
            carga = datos.get("payload") or {}
            for item in carga.get("items") or []:
                yield item
            total = int((carga.get("paginacion") or {}).get("total_paginas") or 1)
            pagina += 1

    def compra_agil(self, codigo):
        datos = self._get(f"{V2}/compra-agil/{urllib.parse.quote(codigo)}", {}, {"ticket": self.ticket})
        return datos.get("payload") if datos.get("success") == "OK" else None


class FuenteArchivos:
    """Lee respuestas guardadas en archivos JSON. Sirve para pruebas sin conexión."""

    def __init__(self, carpeta):
        self.carpeta = carpeta
        self.llamadas = 0

    def _leer(self, nombre):
        ruta = os.path.join(self.carpeta, nombre)
        if not os.path.exists(ruta):
            return None
        with open(ruta, encoding="utf-8") as f:
            return json.load(f)

    def licitaciones_por_fecha(self, fecha):
        datos = self._leer(f"licitaciones_{fecha.strftime('%d%m%Y')}.json") or {}
        return datos.get("Listado") or []

    def licitacion(self, codigo):
        datos = self._leer(f"licitacion_{codigo}.json") or {}
        listado = datos.get("Listado") or []
        return listado[0] if listado else None

    def compras_agiles(self, desde, hasta, estado="publicada", max_paginas=200):
        datos = self._leer("compra_agil_lista.json") or {}
        for item in (datos.get("payload") or {}).get("items") or []:
            yield item

    def compra_agil(self, codigo):
        datos = self._leer(f"compra_agil_{codigo}.json") or {}
        return datos.get("payload")
