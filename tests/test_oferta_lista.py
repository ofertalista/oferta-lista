"""Pruebas sin conexión. Ejecutar con: python -m unittest discover -s tests"""
import json
import re
import shutil
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from oferta_lista import generar
from oferta_lista.api import ErrorAPI, FuenteArchivos
from oferta_lista.filtros import Rubro
from oferta_lista.main import cargar_json, codigo_salida, guardar, main, procesar, solo_paginas
from oferta_lista.oportunidades import normalizar

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "tests" / "datos"
AHORA = datetime.fromisoformat("2026-12-15T09:00:00-03:00").astimezone(ZoneInfo("America/Santiago"))


class TestTexto(unittest.TestCase):
    def test_normalizar(self):
        self.assertEqual(normalizar("  Producción   de EVENTOS "), "produccion de eventos")


class TestNombresLegibles(unittest.TestCase):
    def test_solo_cambian_las_mayusculas(self):
        op = {
            "nombre": "SERV. DE ARRIENDO DE PANTALLA LED Nº135, CESFAM SAN PEDRO, NAVIDAD EN PUCÓN. INCLUYE MONTAJE",
            "organismo": "I MUNICIPALIDAD DE PUCON",
            "region": "Región de la Araucanía",
        }
        self.assertEqual(
            generar.nombre_legible(op),
            "Serv. de arriendo de pantalla LED Nº135, CESFAM San Pedro, Navidad en Pucón. Incluye montaje",
        )
        self.assertEqual(normalizar(generar.nombre_legible(op)), normalizar(op["nombre"]))
        self.assertEqual(generar.organismo_legible(op), "I Municipalidad de Pucon")
        self.assertEqual(generar.organismo_legible({"organismo": "I MUNICIPALIDAD DE EL QUISCO"}), "I Municipalidad de El Quisco")

    def test_no_toca_los_que_ya_vienen_bien(self):
        self.assertEqual(generar.legible("Servicio de Aseo INE Valparaíso"), "Servicio de Aseo INE Valparaíso")

    def test_region_corta(self):
        self.assertEqual(generar.region_corta("Región Metropolitana de Santiago"), "Metropolitana")
        self.assertEqual(generar.region_corta("Región Aysén del General Carlos Ibáñez del Campo"), "Aysén")
        self.assertEqual(generar.region_corta("Región del Libertador General Bernardo O´Higgins"), "O'Higgins")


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

    def test_servicio_o_insumos(self):
        # Nombres reales del 17-dic (T-11): gana el término fuerte que aparece primero; si no hay, los de apoyo.
        casos = {
            "ADQUISICIÓN DE: Insumos de Aseo para el Servicio de Alimentación, del C.C.P. Til Til": "insumos",
            "ADQUISICIÓN DE SERVICIO DE LIMPIEZA 03 FOSAS SEPTICAS DE 5M3": "servicio",
            "SUMINISTRO DE SERVICIO DE ASEO Y ESTAFETA EN DEPENDENCIAS DE LA DIRECCIÓN GENERAL DE AGUAS": "servicio",
            "CONVENIO DE SUMINISTRO DE ALCOHOL GEL": "insumos",
            "SE SOLICITA COTIZAR HERBICIDAD PARA FUMIGACIÓN CONTROL DE EXCESO DE MALEZA": "insumos",
            "1407039 TIP CLEAR E-2401 PARA LIMPIEZA ELECTROBISTURI": "insumos",
            "Desratización perimetral Edificio INFOR Valdivia": "servicio",
            "LIMPIEZA CAMARAS DESGRASADORAS EN COSAM ALERCE": "servicio",
            "PROVISION DE MANO DE OBRA PARA SERVICIO DE ASEO": "servicio",
            "COMPRA BOLSAS DE BASURA PARA CET CERRADO PUERTO AYSEN": "insumos",
            "Compra de resmas": "",
        }
        for nombre, esperado in casos.items():
            self.assertEqual(self.aseo.subtipo({"nombre": nombre, "descripcion": "", "productos": []}), esperado, nombre)
        # Sin pista en el nombre, decide la descripción
        self.assertEqual(self.aseo.subtipo({"nombre": "ASEO ODL y ACC. JUSTICIA", "descripcion": "Contratación del servicio de aseo"}), "servicio")
        self.assertEqual(self.eventos.subtipos, {})
        self.assertEqual(self.eventos.subtipo({"nombre": "Servicio de amplificación"}), "")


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
        for texto in (eventos, (self.tmp / "docs" / "oportunidades" / "index.html").read_text("utf-8")):
            self.assertIn("Fuente: Dirección ChileCompra", texto)
            self.assertIn("No es parte de ChileCompra ni de Mercado Público", texto)
            self.assertIn('rel="canonical"', texto)
            self.assertIn("docs.google.com/forms", texto)
            self.assertNotRegex(texto, r'(?:href|src)="/')  # el sitio vive en /oferta-lista/: solo rutas relativas
        resumen = (self.tmp / "resumenes" / "2026-12-15-aseo.txt").read_text("utf-8")
        self.assertIn("PRUEBA-12-COT26", resumen)

    def test_aseo_separa_servicio_e_insumos(self):
        # T-11: el dato se guarda, la página de aseo filtra por «Qué piden», la portada lo recibe y el resumen va en partes
        self.assertEqual(self.ops["PRUEBA-12-COT26"]["subtipo"], "insumos")
        self.assertNotIn("subtipo", self.ops["PRUEBA-11-COT26"])
        aseo = (self.tmp / "docs" / "oportunidades" / "aseo.html").read_text("utf-8")
        self.assertIn('<select name="subtipo"><option value="">Todo</option><option value="servicio">Servicio</option><option value="insumos">Insumos</option></select>', aseo)
        self.assertIn('data-subtipo="insumos"', aseo)
        eventos = (self.tmp / "docs" / "oportunidades" / "produccion-eventos.html").read_text("utf-8")
        self.assertNotIn('name="subtipo"', eventos)
        portada = json.loads((self.tmp / "docs" / "oportunidades" / "hoy.json").read_text("utf-8"))
        por_id = {r["id"]: r for r in portada["rubros"]}
        self.assertEqual(por_id["aseo"]["subtipos"], {"servicio": "Servicio", "insumos": "Insumos"})
        self.assertNotIn("subtipos", por_id["produccion-eventos"])
        self.assertTrue(all(i.get("subtipo") in ("servicio", "insumos") for i in por_id["aseo"]["items"]))
        self.assertFalse(any("subtipo" in i for i in por_id["produccion-eventos"]["items"]))
        resumen = (self.tmp / "resumenes" / "2026-12-15-aseo.txt").read_text("utf-8")
        self.assertIn("## Insumos:", resumen)
        self.assertEqual(resumen.count(generar.FUENTE), 1)
        self.assertTrue(resumen.rstrip().endswith(generar.INDEPENDIENTE))
        js = (RAIZ / "docs" / "lista.js").read_text("utf-8")
        self.assertIn("(!f.subtipo || d.subtipo === f.subtipo)", js)

    def test_filas_con_filtros_y_detalle(self):
        eventos = (self.tmp / "docs" / "oportunidades" / "produccion-eventos.html").read_text("utf-8")
        filas = re.findall(r'<li class="op".*?</li>', eventos, re.S)
        self.assertEqual(len(filas), sum("produccion-eventos" in o["rubros"] for o in self.ops.values()))
        for f in filas:
            for atributo in ("data-tipo=", "data-region=", "data-lectura=", "data-cierre="):
                self.assertIn(atributo, f)
            for dato in ("Por qué", "Estado", "Publicada", "Código", "Rubro"):
                self.assertIn(f"<dt>{dato}</dt>", f)
        self.assertIn("data-filtros", eventos)
        self.assertIn('data-minimas="{&quot;Compra Ágil&quot;: 6, &quot;Licitación&quot;: 48}"', eventos)

    def test_compras_agiles_con_enlace_a_su_ficha(self):
        # T-12: la ficha pública de una Compra Ágil abre en buscador.mercadopublico.cl/ficha?code=CÓDIGO.
        agil = self.ops["PRUEBA-12-COT26"]
        self.assertEqual(agil["url"], "https://buscador.mercadopublico.cl/ficha?code=PRUEBA-12-COT26")
        aseo = (self.tmp / "docs" / "oportunidades" / "aseo.html").read_text("utf-8")
        self.assertIn('href="https://buscador.mercadopublico.cl/ficha?code=PRUEBA-12-COT26"', aseo)

    def test_las_compras_agiles_anteriores_tambien_llevan_enlace(self):
        manana = datetime.fromisoformat("2026-12-16T09:00:00-03:00").astimezone(ZoneInfo("America/Santiago"))
        datos = self.tmp / "data" / "oportunidades.json"
        ops = json.loads(datos.read_text("utf-8"))
        for op in ops:
            if op["tipo"] == "Compra Ágil":
                op.pop("url", None)
        datos.write_text(json.dumps(ops, ensure_ascii=False), "utf-8")
        vacia = Path(tempfile.mkdtemp())
        try:
            procesar(self.tmp, FuenteArchivos(str(vacia)), manana, self.cfg)
            agiles = [o for o in json.loads(datos.read_text("utf-8")) if o["tipo"] == "Compra Ágil"]
            self.assertTrue(agiles)
            self.assertTrue(all(o["url"].endswith("ficha?code=" + o["codigo"]) for o in agiles))
        finally:
            shutil.rmtree(vacia)

    def test_aviso_de_segundo_llamado(self):
        op = {"nombre": "Aseo", "codigo": "X-1-COT26", "tipo": "Compra Ágil", "cierre": "2026-12-20T10:00:00-03:00",
              "llamado": "segundo_llamado"}
        self.assertIn("<dt>Llamado</dt><dd>Segundo llamado</dd>", generar.fila(op, "Aseo"))
        op["llamado"] = "primer_llamado"
        self.assertNotIn("<dt>Llamado</dt>", generar.fila(op, "Aseo"))
        js = (RAIZ / "docs" / "lista.js").read_text("utf-8")
        self.assertIn('op.llamado === "segundo_llamado" ? "Segundo llamado"', js)
        self.assertEqual(self.ops["PRUEBA-12-COT26"]["llamado"], "primer_llamado")
        self.assertEqual(self.ops["PRUEBA-13-COT26"]["llamado"], "segundo_llamado")
        # La etiqueta del llamado no se muestra como descripción de la compra
        self.assertEqual(self.ops["PRUEBA-12-COT26"]["descripcion"], "")

    def test_llamado_que_llega_como_numero(self):
        # La API real manda estado_convocatoria como número: 1 es el primer llamado y 2 el segundo (T-30, 17-dic).
        from oferta_lista.oportunidades import desde_compra_agil
        for valor, esperado in ((2, "segundo_llamado"), (1, "primer_llamado"), ("2", "segundo_llamado"), (7, "7"),
                                (0, ""), (None, ""), (" segundo_llamado ", "segundo_llamado")):
            op = desde_compra_agil({"codigo": "X-1-COT26", "nombre": "Aseo", "convocatoria": {"estado_convocatoria": valor}})
            self.assertEqual(op["llamado"], esperado)
        # Sin número, se usa la etiqueta; y la etiqueta nunca queda como descripción
        op = desde_compra_agil({"codigo": "X-1-COT26", "nombre": "Aseo", "convocatoria": {"descripcion": "Segundo llamado"}})
        self.assertEqual((op["llamado"], op["descripcion"]), ("segundo_llamado", ""))
        op = desde_compra_agil({"codigo": "X-1-COT26", "nombre": "Aseo", "convocatoria": {"estado_convocatoria": 1, "descripcion": "Retiro de basura"}})
        self.assertEqual((op["llamado"], op["descripcion"]), ("primer_llamado", "Retiro de basura"))

    def test_compras_agiles_guardadas_quedan_al_dia(self):
        # Las guardadas el 17-dic a las 09:49 traen el llamado como «1» o «2» y la etiqueta como descripción.
        from oferta_lista.main import con_enlace
        ops = [{"tipo": "Compra Ágil", "codigo": "X-1-COT26", "llamado": "2", "descripcion": "Segundo llamado"},
               {"tipo": "Compra Ágil", "codigo": "X-2-COT26", "llamado": "1", "descripcion": "Primer llamado"},
               {"tipo": "Compra Ágil", "codigo": "X-3-COT26", "descripcion": "Primer llamado"},
               {"tipo": "Licitación", "codigo": "1-1-LE26", "descripcion": "Primer llamado"}]
        con_enlace(ops, self.cfg)
        self.assertEqual([(o.get("llamado"), o["descripcion"]) for o in ops],
                         [("segundo_llamado", ""), ("primer_llamado", ""), ("primer_llamado", ""), (None, "Primer llamado")])

    def test_textos_de_la_api_van_escapados(self):
        op = {"nombre": "<script>alert(1)</script>", "descripcion": '"><img src=x>', "codigo": "X-1", "cierre": "2026-12-20T10:00:00-03:00"}
        fila = generar.fila(op, "Aseo")
        self.assertNotIn("<script>", fila)
        self.assertNotIn("<img", fila)

    def test_rubro_sin_compras(self):
        rubros = [Rubro(k, v) for k, v in self.cfg["rubros"].items()]
        pagina = generar.pagina_rubro(rubros[0], [], rubros, AHORA)
        self.assertIn("Ahora no hay compras abiertas de este rubro", pagina)
        self.assertNotIn('data-vacio hidden', pagina)
        self.assertNotIn("data-filtros", pagina)

    def test_paginas_por_region(self):
        """T-18: 16 páginas por rubro, cada una solo con las compras de su región."""
        carpeta = self.tmp / "docs" / "oportunidades"
        rubros = [Rubro(k, v) for k, v in self.cfg["rubros"].items()]
        for r in rubros:
            general = (carpeta / f"{r.id}.html").read_text("utf-8")
            self.assertIn('class="por-region"', general)
            for reg in generar.REGIONES:
                archivo = carpeta / generar.archivo_region(r.id, reg)
                self.assertTrue(archivo.exists(), archivo.name)
                pagina = archivo.read_text("utf-8")
                self.assertIn(f'href="{generar.SITIO}oportunidades/{archivo.name}"', pagina)
                self.assertIn('aria-current="page">' + generar.e(reg) + " <span>", pagina)
                regiones = set(re.findall(r'class="op[^"]*"[^>]*data-region="([^"]*)"', pagina))
                self.assertLessEqual(regiones, {generar.e(reg)}, archivo.name)

    def test_privacidad(self):
        """T-13: la página de privacidad sale con el resto, sin datos personales y con enlaces que funcionan desde su carpeta."""
        pagina = (self.tmp / "docs" / "privacidad" / "index.html").read_text("utf-8")
        self.assertIn("Cloudflare Web Analytics", pagina)
        self.assertIn('href="../oportunidades/aseo.html"', pagina)
        self.assertNotIn('class="pestanas"', pagina)
        for prohibido in ("dmotles", "@gmail.com", "Daniel"):
            self.assertNotIn(prohibido, pagina)

    def test_guias(self):
        """T-37: las guías salen con el resto, con su fuente, sin datos personales y enlazadas entre sí."""
        carpeta = self.tmp / "docs" / "aprende"
        indice = (carpeta / "index.html").read_text("utf-8")
        for guia in generar.GUIAS:
            self.assertIn(f'href="{guia["archivo"]}"', indice)
            pagina = (carpeta / guia["archivo"]).read_text("utf-8")
            self.assertIn("Fuente: Dirección ChileCompra", pagina)
            self.assertIn(f'href="{generar.SITIO}aprende/{guia["archivo"]}"', pagina)
            self.assertIn('href="../oportunidades/aseo.html"', pagina)
            for prohibido in ("dmotles", "@gmail.com", "Daniel"):
                self.assertNotIn(prohibido, pagina)

    def test_solo_paginas_no_toca_los_datos(self):
        carpeta = self.tmp / "docs" / "oportunidades"
        antes = {p.name: p.read_text("utf-8") for p in carpeta.iterdir()}
        datos = (self.tmp / "data" / "oportunidades.json").read_text("utf-8")
        for p in carpeta.iterdir():
            p.unlink()
        solo_paginas(self.tmp, self.cfg)
        self.assertEqual(antes, {p.name: p.read_text("utf-8") for p in carpeta.iterdir()})
        self.assertEqual(datos, (self.tmp / "data" / "oportunidades.json").read_text("utf-8"))

    def test_datos_de_la_portada(self):
        hoy = json.loads((self.tmp / "docs" / "oportunidades" / "hoy.json").read_text("utf-8"))
        self.assertEqual([r["id"] for r in hoy["rubros"]], ["produccion-eventos", "aseo"])
        eventos = hoy["rubros"][0]
        self.assertEqual(eventos["publico"], "productoras de eventos")
        self.assertEqual(eventos["abiertas"], len(eventos["items"]))
        self.assertTrue(all(i["cierre"] and i["nombre"] for i in eventos["items"]))
        cierres = [i["cierre"] for i in eventos["items"]]
        self.assertEqual(cierres, sorted(cierres))
        self.assertTrue(all(i["motivo"] and i["publicada"] and i["codigo"] for i in eventos["items"]))
        self.assertEqual(hoy["horas_minimas"], {"Compra Ágil": 6, "Licitación": 48})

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


class TestDireccion(unittest.TestCase):
    """El sitio vive en la organización ofertalista; la dirección vieja no debe volver a aparecer."""

    def test_sitio_en_la_organizacion(self):
        self.assertEqual(generar.SITIO, "https://ofertalista.github.io/oferta-lista/")

    def test_paginas_sin_la_direccion_vieja(self):
        for archivo in [*(RAIZ / "docs").rglob("*.html"), RAIZ / "docs" / "sitemap.xml"]:
            self.assertNotIn("dmotles95-png.github.io", archivo.read_text("utf-8"), archivo.name)

    def test_slug_de_regiones(self):
        self.assertEqual(generar.slug("O'Higgins"), "o-higgins")
        self.assertEqual(generar.slug("Ñuble"), "nuble")
        self.assertEqual(generar.slug("Los Ríos"), "los-rios")
        self.assertEqual(len({generar.slug(r) for r in generar.REGIONES}), 16)

    def test_sitemap_con_regiones_y_privacidad(self):
        texto = (RAIZ / "docs" / "sitemap.xml").read_text("utf-8")
        cfg = cargar_json(RAIZ / "config" / "rubros.json", None)
        for rubro_id in cfg["rubros"]:
            for reg in generar.REGIONES:
                self.assertIn(f"{generar.SITIO}oportunidades/{generar.archivo_region(rubro_id, reg)}", texto)
        self.assertIn(f"{generar.SITIO}privacidad/", texto)
        for guia in generar.GUIAS:
            self.assertIn(f"{generar.SITIO}aprende/{guia['archivo']}", texto)

    def test_sitemap_usa_el_sitio(self):
        direcciones = re.findall(r"<loc>([^<]+)</loc>", (RAIZ / "docs" / "sitemap.xml").read_text("utf-8"))
        self.assertTrue(direcciones)
        self.assertTrue(all(d.startswith(generar.SITIO) for d in direcciones))


class FuenteSinCompraAgil(FuenteArchivos):
    """Como FuenteArchivos, pero la API de Compra Ágil está caída."""

    def compras_agiles(self, desde, hasta, estado="publicada", max_paginas=200):
        raise ErrorAPI("caída de prueba")


class TestRobustez(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "config").mkdir()
        shutil.copy(RAIZ / "config" / "rubros.json", self.tmp / "config" / "rubros.json")
        self.cfg = cargar_json(self.tmp / "config" / "rubros.json", None)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_busca_al_menos_dos_dias_hacia_atras(self):
        # Con un día, un atraso largo de GitHub podía dejar Compras Ágiles sin revisar.
        self.assertGreaterEqual(self.cfg["dias_atras"], 2)

    def test_guarda_el_ultimo_exito_de_cada_fuente(self):
        estado = procesar(self.tmp, FuenteArchivos(str(DATOS)), AHORA, self.cfg)
        self.assertEqual(estado["ultimo_exito"], {"licitaciones": AHORA.isoformat(), "compra_agil": AHORA.isoformat()})
        self.assertEqual(codigo_salida(estado), 0)

    def test_si_falla_una_fuente_publica_lo_demas_y_avisa(self):
        antes = "2026-12-14T07:20:00-03:00"
        guardar(self.tmp / "data" / "estado.json", {"ejecutado": antes, "errores": [],
                                                    "ultimo_exito": {"licitaciones": antes, "compra_agil": antes}})
        estado = procesar(self.tmp, FuenteSinCompraAgil(str(DATOS)), AHORA, self.cfg)
        self.assertTrue(any(e.startswith("Compra Ágil:") for e in estado["errores"]))
        self.assertEqual(estado["ultimo_exito"]["compra_agil"], antes)
        self.assertEqual(estado["ultimo_exito"]["licitaciones"], AHORA.isoformat())
        self.assertEqual(codigo_salida(estado), 3)
        ops = {o["codigo"] for o in json.loads((self.tmp / "data" / "oportunidades.json").read_text("utf-8"))}
        self.assertIn("PRUEBA-1-LE26", ops)

    def test_codigos_de_salida(self):
        self.assertEqual(codigo_salida({"errores": [], "nuevas_revisadas": 0}), 0)
        self.assertEqual(codigo_salida({"errores": ["Licitaciones: x"], "nuevas_revisadas": 5}), 3)
        self.assertEqual(codigo_salida({"errores": ["Licitaciones: x", "Compra Ágil: y"], "nuevas_revisadas": 0}), 1)

    def test_salta_si_los_datos_son_frescos(self):
        hace_20 = "2026-12-15T08:40:00-03:00"
        guardar(self.tmp / "data" / "estado.json", {"ejecutado": hace_20, "errores": []})
        codigo = main(["--raiz", str(self.tmp), "--ahora", AHORA.isoformat(), "--saltar-si-fresco", "50"])
        self.assertEqual(codigo, 0)
        self.assertEqual(cargar_json(self.tmp / "data" / "estado.json", {})["ejecutado"], hace_20)
        self.assertFalse((self.tmp / "data" / "oportunidades.json").exists())

    def test_no_salta_si_la_corrida_anterior_tuvo_errores(self):
        hace_20 = "2026-12-15T08:40:00-03:00"
        guardar(self.tmp / "data" / "estado.json", {"ejecutado": hace_20, "errores": ["Compra Ágil: caída"]})
        codigo = main(["--raiz", str(self.tmp), "--archivos", str(DATOS), "--ahora", AHORA.isoformat(),
                       "--saltar-si-fresco", "50"])
        self.assertEqual(codigo, 0)
        self.assertEqual(cargar_json(self.tmp / "data" / "estado.json", {})["ejecutado"], AHORA.isoformat())

    def test_no_salta_si_los_datos_son_viejos(self):
        guardar(self.tmp / "data" / "estado.json", {"ejecutado": "2026-12-15T07:00:00-03:00", "errores": []})
        codigo = main(["--raiz", str(self.tmp), "--archivos", str(DATOS), "--ahora", AHORA.isoformat(),
                       "--saltar-si-fresco", "50"])
        self.assertEqual(codigo, 0)
        self.assertEqual(cargar_json(self.tmp / "data" / "estado.json", {})["ejecutado"], AHORA.isoformat())


class TestRediseno(unittest.TestCase):
    """Rediseño v2 (T-24): la portada y las páginas por rubro comparten la fila, las fotos y las letras."""

    def test_portada_trae_las_revisadas(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            (tmp / "config").mkdir()
            shutil.copy(RAIZ / "config" / "rubros.json", tmp / "config" / "rubros.json")
            cfg = cargar_json(tmp / "config" / "rubros.json", None)
            estado = procesar(tmp, FuenteArchivos(str(DATOS)), AHORA, cfg)
            hoy = json.loads((tmp / "docs" / "oportunidades" / "hoy.json").read_text("utf-8"))
            self.assertEqual(hoy["revisadas"], estado["nuevas_revisadas"])
            self.assertGreater(hoy["revisadas"], 0)
        finally:
            shutil.rmtree(tmp)

    def test_la_portada_cuenta_todas_las_compras(self):
        # Las cifras por rubro y por región salen de la lista: no puede quedar cortada en 100.
        rubro = Rubro("aseo", cargar_json(RAIZ / "config" / "rubros.json", None)["rubros"]["aseo"])
        ops = [{"codigo": f"X-{i}", "nombre": "Aseo", "cierre": "2026-12-20T10:00:00-03:00"} for i in range(150)]
        datos = generar.datos_portada([rubro], {"aseo": ops}, AHORA)
        self.assertEqual(len(datos["rubros"][0]["items"]), 150)
        self.assertNotIn("revisadas", datos)

    def test_fila_igual_en_python_y_en_javascript(self):
        op = {"nombre": "Aseo", "codigo": "X-1", "tipo": "Licitación", "cierre": "2026-12-20T10:00:00-03:00",
              "url": "https://www.mercadopublico.cl/x", "monto": 1000}
        clases = set(re.findall(r'class="([^"]+)"', generar.fila(op, "Aseo")))
        js = (RAIZ / "docs" / "lista.js").read_text("utf-8")
        for clase in {c for grupo in clases for c in grupo.split()} - {"icono", "postular", "revisar", "no-postular"}:
            self.assertIn(f'"{clase}', js, clase)

    def test_portada_con_fotos_y_letras_que_existen(self):
        portada = (RAIZ / "docs" / "index.html").read_text("utf-8")
        estilo = (RAIZ / "docs" / "estilo.css").read_text("utf-8")
        srcset = [r for grupo in re.findall(r'srcset="([^"]+)"', portada) for r in re.findall(r"(fotos/\S+)", grupo)]
        for ruta in re.findall(r'src="(fotos/[^"]+)"', portada) + srcset + re.findall(r'url\("(fuentes/[^"]+)"\)', estilo):
            self.assertTrue((RAIZ / "docs" / ruta).exists(), ruta)
        self.assertEqual(len(re.findall(r'src="fotos/', portada)), 2)
        for pieza in ('id="pestanas"', 'id="filtros"', 'id="lista"', 'id="regiones"', 'id="destacada"', "Fuente: Dirección ChileCompra",
                      "No es parte de ChileCompra ni de Mercado Público", "docs.google.com/forms", "$14.990", "$39.990", "$49.990", "$9.990"):
            self.assertIn(pieza, portada)
        self.assertNotRegex(portada, r'(?:href|src)="/')
        self.assertTrue((RAIZ / "docs" / "fuentes" / "OFL-BarlowCondensed.txt").exists())


if __name__ == "__main__":
    unittest.main()
