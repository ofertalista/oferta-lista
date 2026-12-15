"""Pruebas sin conexión. Ejecutar con: python -m unittest discover -s tests"""
import json
import shutil
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from oferta_lista.api import FuenteArchivos
from oferta_lista.filtros import Rubro
from oferta_lista.main import cargar_json, procesar
from oferta_lista.oportunidades import normalizar

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "tests" / "datos"
AHORA = datetime.fromisoformat("2026-12-15T09:00:00-03:00").astimezone(ZoneInfo("America/Santiago"))


class TestTexto(unittest.TestCase):
    def test_normalizar(self):
        self.assertEqual(normalizar("  Producción   de EVENTOS "), "produccion de eventos")


class TestRubros(unittest.TestCase):
    def setUp(self):
        cfg = cargar_json(RAIZ / "config" / "rubros.json", None)
        self.eventos = Rubro("produccion-eventos", cfg["rubros"]["produccion-eventos"])
        self.aseo = Rubro("aseo", cfg["rubros"]["aseo"])

    def test_calza_eventos(self):
        op = {"nombre": "Amplificación e iluminación para ceremonia", "descripcion": "", "productos": []}
        self.assertIsNotNone(self.eventos.evaluar(op))

    def test_excluye_eventos_adversos(self):
        op = {"nombre": "Notificación de eventos adversos", "descripcion": "", "productos": []}
        self.assertIsNone(self.eventos.evaluar(op))

    def test_no_confunde_palabras(self):
        op = {"nombre": "Compra de showroom y eventualidades", "descripcion": "", "productos": []}
        self.assertIsNone(self.eventos.evaluar(op))

    def test_aseo(self):
        op = {"nombre": "Artículos de aseo para escuela", "descripcion": "cloro", "productos": []}
        self.assertIsNotNone(self.aseo.evaluar(op))


class TestProcesoCompleto(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "config").mkdir()
        shutil.copy(RAIZ / "config" / "rubros.json", self.tmp / "config" / "rubros.json")
        self.cfg = cargar_json(self.tmp / "config" / "rubros.json", None)
        self.estado = procesar(self.tmp, FuenteArchivos(str(DATOS)), AHORA, self.cfg)
        self.ops = {o["codigo"]: o for o in json.loads((self.tmp / "data" / "oportunidades.json").read_text("utf-8"))}

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_quedan_las_correctas(self):
        self.assertEqual(
            sorted(self.ops),
            ["PRUEBA-1-LE26", "PRUEBA-11-COT26", "PRUEBA-12-COT26", "PRUEBA-13-COT26", "PRUEBA-2-LP26"],
        )

    def test_recomendaciones(self):
        self.assertEqual(self.ops["PRUEBA-1-LE26"]["recomendacion"], "Postular")
        self.assertEqual(self.ops["PRUEBA-11-COT26"]["recomendacion"], "Postular")
        self.assertEqual(self.ops["PRUEBA-12-COT26"]["recomendacion"], "Revisar")
        self.assertEqual(self.ops["PRUEBA-13-COT26"]["recomendacion"], "No postular")
        self.assertEqual(self.ops["PRUEBA-2-LP26"]["recomendacion"], "No postular")

    def test_rubros(self):
        self.assertIn("produccion-eventos", self.ops["PRUEBA-11-COT26"]["rubros"])
        self.assertIn("aseo", self.ops["PRUEBA-12-COT26"]["rubros"])
        self.assertNotIn("aseo", self.ops["PRUEBA-1-LE26"]["rubros"])

    def test_paginas_y_resumenes(self):
        for nombre in ("index.html", "produccion-eventos.html", "aseo.html"):
            texto = (self.tmp / "docs" / "oportunidades" / nombre).read_text("utf-8")
            self.assertTrue(texto.startswith("<!DOCTYPE html>"))
            self.assertNotIn("<script>", texto)
        eventos = (self.tmp / "docs" / "oportunidades" / "produccion-eventos.html").read_text("utf-8")
        self.assertIn("Dirección ChileCompra", eventos)
        self.assertIn("DetailsAcquisition.aspx?idlicitacion=PRUEBA-1-LE26", eventos)
        resumen = (self.tmp / "resumenes" / "2026-12-15-aseo.txt").read_text("utf-8")
        self.assertIn("PRUEBA-12-COT26", resumen)

    def test_datos_de_la_portada(self):
        hoy = json.loads((self.tmp / "docs" / "oportunidades" / "hoy.json").read_text("utf-8"))
        self.assertEqual([r["id"] for r in hoy["rubros"]], ["produccion-eventos", "aseo"])
        eventos = hoy["rubros"][0]
        self.assertEqual(eventos["publico"], "productoras de eventos")
        self.assertEqual(eventos["abiertas"], len(eventos["items"]))
        self.assertTrue(all(i["cierre"] and i["nombre"] for i in eventos["items"]))
        cierres = [i["cierre"] for i in eventos["items"]]
        self.assertEqual(cierres, sorted(cierres))

    def test_excluye_insumos_medicos_de_aseo(self):
        cfg = cargar_json(RAIZ / "config" / "rubros.json", None)
        aseo = Rubro("aseo", cfg["rubros"]["aseo"])
        op = {"nombre": "Cepillo para limpieza de endoscopio", "descripcion": "", "productos": []}
        self.assertIsNone(aseo.evaluar(op))

    def test_segunda_corrida_conserva_y_limpia(self):
        # Al día siguiente, sin datos nuevos: siguen las abiertas y salen las cerradas.
        manana = datetime.fromisoformat("2026-12-16T13:00:00-03:00").astimezone(ZoneInfo("America/Santiago"))
        vacia = Path(tempfile.mkdtemp())
        try:
            procesar(self.tmp, FuenteArchivos(str(vacia)), manana, self.cfg)
            ops = {o["codigo"] for o in json.loads((self.tmp / "data" / "oportunidades.json").read_text("utf-8"))}
            self.assertIn("PRUEBA-1-LE26", ops)
            self.assertNotIn("PRUEBA-2-LP26", ops)
            self.assertNotIn("PRUEBA-13-COT26", ops)
        finally:
            shutil.rmtree(vacia)


if __name__ == "__main__":
    unittest.main()
