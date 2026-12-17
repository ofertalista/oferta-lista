"""Decide a qué rubro calza cada oportunidad y qué recomendar.

La recomendación es automática y por reglas simples: ayuda a ordenar, pero no
reemplaza leer el detalle de cada compra.
"""
import re

from .oportunidades import leer_fecha, normalizar


def _patron(termino):
    t = normalizar(termino)
    return t, re.compile(r"(?<![a-z0-9])" + re.escape(t) + r"(?![a-z0-9])")


class Rubro:
    def __init__(self, ident, datos):
        self.id = ident
        self.nombre = datos["nombre"]
        self.publico = datos.get("publico") or f"empresas de {self.nombre.lower()}"
        self.fuertes = [_patron(t) for t in datos.get("fuertes", [])]
        self.incluir = [_patron(t) for t in datos.get("incluir", [])]
        self.excluir = [_patron(t) for t in datos.get("excluir", [])]
        # Subtipos (por ahora solo aseo: servicio o insumos, T-11)
        sub = {k: v for k, v in (datos.get("subtipos") or {}).items() if isinstance(v, dict)}
        self.subtipos = {k: v.get("nombre") or k.capitalize() for k, v in sub.items()}
        self._sub_fuertes = [(k, _patron(t)[1]) for k, v in sub.items() for t in v.get("fuertes", [])]
        self._sub_apoyo = [(k, _patron(t)[1]) for k, v in sub.items() for t in v.get("apoyo", [])]

    def todos_los_terminos(self):
        return self.fuertes + self.incluir

    def evaluar(self, op):
        """Devuelve (puntaje, términos encontrados) o None si no calza o está excluida."""
        titulo = normalizar(op.get("nombre"))
        resto = normalizar(" ".join([op.get("descripcion") or ""] + list(op.get("productos") or [])))
        todo = f"{titulo} {resto}"
        if any(p.search(todo) for _, p in self.excluir):
            return None
        puntaje, encontrados = 0, []
        for peso_titulo, peso_resto, lista in ((4, 3, self.fuertes), (2, 1, self.incluir)):
            for termino, patron in lista:
                if patron.search(titulo):
                    puntaje += peso_titulo
                    encontrados.append(termino)
                elif patron.search(resto):
                    puntaje += peso_resto
                    encontrados.append(termino)
        return (puntaje, encontrados) if puntaje else None


    def subtipo(self, op):
        """Servicio o insumos (o lo que diga config/rubros.json). Gana el término «fuerte» que aparece primero en el
        nombre, después en la descripción; si no hay, los de «apoyo». Sin calce devuelve ""."""
        if not self.subtipos:
            return ""
        titulo = normalizar(op.get("nombre"))
        resto = normalizar(" ".join([op.get("descripcion") or ""] + list(op.get("productos") or [])))
        for lista in (self._sub_fuertes, self._sub_apoyo):
            for texto in (titulo, resto):
                calces = [(m.start(), -len(m.group(0)), k) for k, p in lista for m in [p.search(texto)] if m]
                if calces:
                    return min(calces)[2]
        return ""


def prefiltro_nombre(nombre, rubros):
    """Filtro rápido por nombre, para pedir el detalle solo de lo que puede calzar."""
    t = normalizar(nombre)
    return any(p.search(t) for r in rubros for _, p in r.todos_los_terminos())


def clasificar(op, rubros, umbral):
    resultado = {}
    for r in rubros:
        ev = r.evaluar(op)
        if ev and ev[0] >= umbral:
            resultado[r.id] = {"puntaje": ev[0], "terminos": ev[1][:6]}
    return resultado


def horas_al_cierre(op, ahora):
    cierre = leer_fecha(op.get("cierre"))
    if not cierre:
        return None
    return (cierre - ahora).total_seconds() / 3600


def recomendar(op, puntaje, ahora, cfg):
    """Devuelve (etiqueta, motivo) o None si ya cerró."""
    horas = horas_al_cierre(op, ahora)
    if horas is not None and horas <= 0:
        return None
    minimo = (cfg.get("horas_minimas") or {}).get(op.get("tipo"), 24)
    if horas is not None and horas < minimo:
        return "No postular", f"Cierra en {max(1, int(horas))} horas: muy poco tiempo para preparar una buena oferta."
    ofertas = op.get("ofertas")
    if isinstance(ofertas, int) and ofertas >= cfg.get("ofertas_competencia_alta", 10):
        return "Revisar", f"Ya tiene {ofertas} ofertas: hay mucha competencia."
    if puntaje >= 6:
        return "Postular", "Calza claramente con el rubro y hay tiempo para cotizar."
    return "Revisar", "Calza en parte con el rubro: revisa el detalle antes de cotizar."
