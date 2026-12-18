# El informe gratis es uno solo por empresa (A-035)

Rama `informe-muestra`, 18 de diciembre de 2026. Va encima de `guias` (pull request #13): al fusionarla se fusionan las dos.

## Por qué

Daniel (18-dic, 10:20): que reciban el informe gratis una sola vez, explicándoles cómo funciona, y que después paguen, para que no se acostumbren a recibir gratis los lunes. Después del informe se les invita al plan Básico ($14.990 al mes; los primeros 10 pagan $9.990 el primer mes). El cobro es por transferencia con aviso por correo (A-010).

## Qué cambió

| Qué | Dónde |
|---|---|
| «Resumen gratis cada lunes» pasa a «Informe gratis», una vez por empresa: descripción, botón de la cabecera, portada, «Cómo funciona», tarjeta de planes, nota de pago, cierre y pie | `docs/index.html` |
| Pregunta nueva «¿El informe gratis llega todas las semanas?» y el pago por transferencia en «¿Cómo pago y cómo cancelo?» | `docs/index.html` |
| Botón, lista vacía, cierre y pie de las páginas por rubro y región; cierre de las guías; privacidad (para qué usamos los datos) | `oferta_lista/generar.py` |
| Textos del botón y de la lista vacía que arma el navegador | `docs/lista.js` |

No cambian los datos, la API, el workflow ni el ticket. Las páginas de `docs/oportunidades/` toman los textos nuevos en la primera corrida después de fusionar.

## Pruebas

`python -m unittest discover -s tests`: 45 de 45. Capturas en Chrome sin ventana a 1440 y 390 px: sin errores ni desborde.

---

# Guías para Google: Compra Ágil y letras de una licitación (T-37)

Rama `guias`, 17 de diciembre de 2026. Plan para crecer (A-028): las piezas educativas de LinkedIn también como páginas del sitio, para que Google las muestre.

## Qué cambió

| Qué | Dónde |
|---|---|
| `GUIAS`: las dos piezas aprobadas por Daniel («¿Qué es una Compra Ágil?» y «¿Qué dicen las letras de una licitación?»), con sus datos fechados y su fuente, tal como en la hoja Contenido | `oferta_lista/generar.py` |
| `pagina_guia()` y `pagina_guias()`: `docs/aprende/compra-agil.html`, `docs/aprende/letras-de-una-licitacion.html` y el índice `docs/aprende/`, con la misma plantilla que privacidad (un nivel bajo `docs/`) | `oferta_lista/generar.py`, `oferta_lista/main.py` |
| Enlace «Guías» en el pie de todas las páginas | `oferta_lista/generar.py`, `docs/index.html` |
| Tabla de letras, recuadro de cierre y lista de guías | `docs/estilo.css` |
| Las tres páginas en el sitemap | `docs/sitemap.xml` |
| Una prueba nueva | `tests/test_oferta_lista.py` |

Las guías son texto fijo: no cambian entre corridas. Las páginas de `docs/oportunidades/` no se regeneran en la rama; la primera corrida después de fusionar les pone el enlace «Guías» en el pie.

## Pruebas

`python -m unittest discover -s tests`: 45 de 45. Capturas en Chrome sin ventana a 1440 y 390 px: sin errores ni desborde.

---

# Páginas por región, privacidad y una línea para preguntar (T-18, T-13, T-34)

Rama `regiones-privacidad`, 17 de diciembre de 2026. Plan para crecer (A-028), con el sí de Daniel del 17-dic a las 20:12.

## Por qué

- **Páginas por región (T-18):** una pyme busca en Google «compras de aseo en Valparaíso». Hoy no tenemos una página para eso. Ahora hay una por rubro y región: 2 rubros por 16 regiones, 32 páginas que se rehacen cada mañana con el resto.
- **Privacidad (T-13):** con la medición de visitas y más inscritos, el sitio dice en simple qué datos guardamos, para qué y cómo darse de baja. Sin nombres ni correos personales.
- **Pregúntanos (T-34):** Daniel lo quiere «chiquitito, que no moleste»: una sola línea de texto chico bajo la lista, «¿Dudas con unas bases? Mándanos el código y te respondemos por escrito, sin costo», con enlace al formulario.

## Qué cambió

| Qué | Dónde |
|---|---|
| Lista de las 16 regiones (nombre corto del sitio), `slug()` y `archivo_region()`: `aseo-valparaiso.html`, `aseo-o-higgins.html`… | `oferta_lista/generar.py` |
| `pagina_rubro()` acepta `region`: título, h1, descripción y `canonical` de la región; la lista trae solo esa región | `oferta_lista/generar.py` |
| Franja chica «Por región» con las 16 regiones y cuántas compras tiene cada una, en la página del rubro y en las de región (la actual marcada) | `regiones_html()` en `oferta_lista/generar.py`; `docs/estilo.css` |
| `publicar()` escribe las 32 páginas siempre, aunque una región no tenga compras ese día (muestran el aviso de lista vacía) | `oferta_lista/main.py` |
| Página de privacidad en `docs/privacidad/`, generada con la misma plantilla (sin pestañas de rubro) y enlazada en el pie de todas las páginas | `pagina_privacidad()` y `_pagina(…, ruta, en_oportunidades)` en `oferta_lista/generar.py`; `docs/index.html` |
| Línea «¿Dudas con unas bases?» bajo la lista, en la portada y en las páginas de rubro y región | `PREGUNTA` en `oferta_lista/generar.py`; `docs/index.html`; `docs/estilo.css` |
| Sitemap con las 32 páginas por región y la de privacidad | `docs/sitemap.xml` |
| Cuatro pruebas nuevas | `tests/test_oferta_lista.py` |

Las 32 páginas por región y la de privacidad van en la rama con los datos del 17-dic 16:58. Las páginas por rubro que ya existían no se regeneran aquí, para no chocar con las corridas del bot: la primera corrida después de fusionar las rehace todas (con la franja «Por región» y la línea para preguntar). El workflow agrega `docs/oportunidades`, así que las páginas por región quedan al día cada mañana; `docs/privacidad/` no cambia entre corridas. No cambian la consulta a la API, los filtros, el workflow, el ticket ni `docs/google191db4a9238edaf8.html`.

## Pruebas

`python -m unittest discover -s tests`: 44 de 44. Con los datos del 17-dic 16:58 en Chrome sin ventana a 1440 y 390 px: portada, `aseo-valparaiso.html` (16 compras, todas de Valparaíso) y privacidad, sin errores en la consola ni desborde.

---

# Medir las visitas del sitio (T-17)

Rama `medicion-visitas`, 17 de diciembre de 2026. Aprobado por Daniel en A-028.

## Por qué

Hoy no sabemos cuánta gente entra al sitio ni desde dónde llega. Sin ese dato no se puede saber qué canal (correo, LinkedIn, aliados) trae inscritos. Se usa Cloudflare Web Analytics: es gratis, no usa cookies ni guarda nada en el navegador del visitante, así que no hace falta aviso de cookies. La cuenta es de listafacil911 y el sitio registrado es `ofertalista.github.io`.

## Qué cambió

| Qué | Dónde |
|---|---|
| El código de medición (`MEDICION`, con el token del sitio; el token no es secreto: va visible en la página) | `oferta_lista/generar.py`, antes de `</body>` en la plantilla de las páginas por rubro y del índice de oportunidades |
| El mismo código en la portada | `docs/index.html`, antes de `</body>` |

Las páginas de `docs/oportunidades/` no se regeneran en esta rama, para no chocar con las corridas del bot: la primera corrida después de fusionar las rehace con el código. No cambian la consulta a la API, los filtros, el workflow, el ticket ni `docs/google191db4a9238edaf8.html`.

## Pruebas

`python -m unittest discover -s tests`: 40 de 40. Con `--solo-paginas` en una copia, las tres páginas de `docs/oportunidades/` quedan con el código una sola vez y sin otro cambio.

---

# Aseo: separar servicio e insumos (T-11)

Rama `servicio-insumos`, 17 de diciembre de 2026. Va encima de `llamado-numero` (pull request #9): al fusionarla se fusionan las dos.

## Por qué

En aseo se mezclan dos negocios distintos: empresas que prestan el servicio (aseo, fumigación, sanitización, limpieza de fosas) y empresas que venden insumos (artículos de aseo, papel, jabón, bolsas). Para un prospecto de servicio, una compra de insumos es ruido, y al revés.

## La regla

En `config/rubros.json`, aseo tiene `subtipos`: servicio e insumos. Gana el término «fuerte» que aparece **primero** en el nombre (servicio, contratación, mano de obra; o insumos, artículos, útiles, materiales, bolsas, papel, jabón, alcohol gel…); si el nombre no trae ninguno, la descripción; si tampoco, los de «apoyo» (fumigación, desratización, sanitización, limpieza, aseo…), que cuentan como servicio. Así, «Insumos de aseo para el Servicio de Alimentación» es insumos y «Adquisición de servicio de limpieza de fosas» es servicio. Con los datos del 17-dic 09:49: 66 de servicio y 45 de insumos de 111, sin ninguna sin clasificar, revisadas una por una.

## Qué cambió

| Qué | Dónde |
|---|---|
| La regla y sus términos | `config/rubros.json` (`subtipos` de aseo); `Rubro.subtipo()` en `oferta_lista/filtros.py` |
| Cada compra de aseo guarda `subtipo` (`servicio` o `insumos`) en `data/oportunidades.json`, también al rehacer las páginas | `con_subtipo()` en `oferta_lista/main.py` |
| Página de aseo: filtro «Qué piden» (Todo, Servicio, Insumos); el buscador pasa a su propia fila | `filtros_html()` y `fila()` en `oferta_lista/generar.py`; `docs/lista.js`; `docs/estilo.css` |
| Portada: en aseo aparecen dos atajos más, «Servicio 66» e «Insumos 41», junto a «Cierran hoy» y «Solo «Postular»». Tocar el elegido lo suelta; «Limpiar filtros» los suelta; en eventos no aparecen | `explorador()` en `docs/lista.js`; `docs/estilo.css` |
| `hoy.json` lleva los subtipos del rubro y el de cada compra de aseo | `datos_portada()` en `oferta_lista/generar.py` |
| El resumen de aseo (`resumenes/`) va en dos partes, Servicio e Insumos, cada una con hasta 15 compras | `resumen_texto()` en `oferta_lista/generar.py` |
| Dos pruebas nuevas | `tests/test_oferta_lista.py` |

No cambian la consulta a la API, el filtro de rubros, el workflow, el ticket ni `docs/google191db4a9238edaf8.html`. Las instrucciones del agente diario no cambian: si Daniel quiere que la prospección cruce cada empresa con su subtipo, se cambia la tarea con su sí.

## Pruebas

`python -m unittest discover -s tests`: 40 de 40. Con los datos del 17-dic 09:49 en Chrome sin ventana a 1440 y 390 px: «Servicio 66» filtra 66 de 107 e «Insumos 41» filtra 41; tocar de nuevo suelta el filtro; en eventos no aparecen; sin errores en la consola ni desborde. La página de aseo filtra con «Qué piden» (41 de 107 con Insumos) y la de eventos queda igual.

---

# Compra Ágil: el número del llamado y la descripción (T-30)

Rama `llamado-numero`, 17 de diciembre de 2026.

## Por qué

Con el arreglo #7 la corrida manual del 17-dic a las 09:49 quedó en verde y guardó el valor de `convocatoria.estado_convocatoria` de cada Compra Ágil. En las 124 abiertas hay dos números: 1 (121) y 2 (3). Los dos calzan siempre con `convocatoria.descripcion`, que dice «Primer llamado» o «Segundo llamado». Se comprobó en Chrome con la ficha de 3479-1599-COT26 (número 2): dice «SEGUNDO LLAMADO» y su «Fecha de cierre segundo llamado» (17-dic 16:58) es la misma que trae la lista de la API. Además, 1430-39-COT26, que el 17-dic a las 00:24 tenía cierre 17-dic 10:00 en la lista, ahora trae el cierre movido (18-dic 09:00). O sea, el cierre de la lista ya es el del llamado vigente: no hace falta leer el detalle ni hay riesgo de sacar una compra antes de tiempo.

De paso apareció otro problema: el programa usaba `convocatoria.descripcion` como descripción de la compra, así que en el sitio cada Compra Ágil mostraba «Primer llamado» al abrirla (121 en `hoy.json` y 70 en la página de aseo).

## Qué cambió

| Qué | Dónde |
|---|---|
| `estado_convocatoria` 1 pasa a `primer_llamado` y 2 a `segundo_llamado`; un número desconocido se guarda tal cual; sin número se usa la etiqueta | `_llamado()` en `oferta_lista/oportunidades.py` |
| La etiqueta «Primer llamado» o «Segundo llamado» deja de usarse como descripción | `desde_compra_agil()` en `oferta_lista/oportunidades.py` |
| Las Compras Ágiles guardadas antes (llamado «1» o «2», etiqueta como descripción) se ponen al día al leerlas | `al_dia_compra_agil()`, llamada desde `con_enlace()` en `oferta_lista/main.py` (en `procesar` y en `--solo-paginas`) |
| El aviso de la fila abierta queda en «Segundo llamado», sin mandar a revisar el cierre en la ficha (el cierre que se muestra ya es el de ese llamado) | `AVISO_SEGUNDO_LLAMADO` en `oferta_lista/generar.py` y `fila()` en `docs/lista.js` |
| Datos de prueba con la forma real: `estado_convocatoria` como número y `convocatoria.descripcion` con la etiqueta (PRUEBA-13 en segundo llamado) | `tests/datos/compra_agil_lista.json` |
| Pruebas: números 1, 2, «2», 7, 0 y vacío; etiqueta sin número; descripción real que se mantiene; compras guardadas que se ponen al día | `tests/test_oferta_lista.py` |

No cambiaron la consulta a la API, los filtros, el workflow, el ticket ni `docs/google191db4a9238edaf8.html`. Las páginas de `docs/oportunidades/` no se regeneran en esta rama: la primera corrida después de fusionar las rehace.

## Pruebas

`python -m unittest discover -s tests`: 38 de 38 (37 anteriores y 1 nueva). Con los datos del 17-dic 09:49 y `--solo-paginas` en una copia: 3 Compras Ágiles con «Segundo llamado» (1057498-2988-COT26, 2905-791-COT26 y 3479-1599-COT26) y ninguna con «Primer llamado» como descripción.

---

# Portada compacta: menos scroll, buscar y encontrar simple

Rama `sitio-compacto`, 17 de diciembre de 2026. Pedido de Daniel (02:47): todo más chico y con menos información, porque distrae y hay que scrollear mucho; franjas en vez de bloques enteros, sin perder la esencia ni el diseño.

## Qué cambió

| Qué | Dónde |
|---|---|
| Hero en franja: titular de hasta 46 px en dos líneas, una bajada, un botón y el símbolo de 220 px con la cifra del día. En el teléfono, sin el símbolo | `docs/index.html`, `docs/estilo.css` |
| La destacada pasa a una franja verde de una línea sobre la lista (nombre, monto, cierre y ficha) | `docs/estilo.css` |
| Explorador más denso: rubros como dos botones chicos, filtros en una fila sin títulos, filas más bajas (el nombre corta en 2 líneas y se lee entero al abrir) | `docs/index.html`, `docs/estilo.css` |
| El mapa pasa a una franja de 16 regiones de norte a sur, con su cifra; al tocar una, la lista se filtra por esa región | `mapa()` en `docs/lista.js`, `docs/estilo.css` |
| «Cómo funciona» en tres cifras en una línea (revisadas, abiertas, lunes); sin el ejemplo de correo ni las fichas | `docs/index.html`, `docs/lista.js` |
| Se saca «Por qué Oferta Lista» (repetía lo de arriba) y su foto | `docs/index.html` |
| Planes en cuatro tarjetas chicas en una fila; el lanzamiento va junto al título | `docs/index.html`, `docs/estilo.css` |
| Preguntas en dos columnas, todas cerradas («¿Cómo pago?» y «¿Puedo cancelar?» quedan en una) | `docs/index.html`, `docs/estilo.css` |
| Cierre en una franja verde con la foto del edificio a un lado | `docs/index.html`, `docs/estilo.css` |
| El menú dice «Regiones» en vez de «Mapa» (también en las páginas por rubro, desde la próxima corrida) | `docs/index.html`, `oferta_lista/generar.py` |
| La prueba de fotos cuenta 2 en la portada | `tests/test_oferta_lista.py` |

Alto de la portada con los datos del 17-dic 00:24: de 9.102 a 3.873 px en computador (1440 px de ancho) y de 14.851 a 6.584 px en el teléfono (390 px). No cambian los textos legales, los precios, el formulario, los datos, el workflow, el ticket ni `docs/google191db4a9238edaf8.html`.

## Pruebas

`python -m unittest discover -s tests`: 36 de 36; 37 de 37 después de rebasar sobre el arreglo #7. En Chrome sin ventana a 1440 y 390 px: sin errores en la consola ni desborde horizontal; tocar una región filtra la lista, la búsqueda y «Limpiar filtros» funcionan, y la página de aseo se ve bien con las filas nuevas.

---

# Arreglo: la actualización diaria se caía con el llamado de las Compras Ágiles

Rama `arreglo-llamado`, 17 de diciembre de 2026.

## Por qué

La primera corrida después de fusionar el pull request #5 (17-dic, 02:50, manual) se cayó en «Descargar, filtrar y publicar oportunidades» con `AttributeError: 'int' object has no attribute 'strip'`: la API real manda `convocatoria.estado_convocatoria` como **número**, y el código (y los datos de prueba) lo esperaban como texto (`primer_llamado`). No se publicó nada: el sitio sigue con los datos de las 00:24. Las corridas programadas se caerían igual hasta arreglarlo.

## Qué cambió

| Qué | Dónde |
|---|---|
| `estado_convocatoria` se lee sea número o texto. El número se guarda tal cual, como texto («1», «2»), y no se muestra el aviso de segundo llamado hasta confirmar qué número es (T-30) | `_llamado()` en `oferta_lista/oportunidades.py` |
| Una Compra Ágil con un campo raro se salta y queda en el log, en vez de botar la corrida entera | `recoger()` en `oferta_lista/main.py` |
| El log de cada corrida muestra cuántas Compras Ágiles hay por valor de `estado_convocatoria`, para T-30 (sin el ticket ni datos privados) | `recoger()` en `oferta_lista/main.py` |
| Una prueba nueva con el valor como número | `tests/test_oferta_lista.py` |

No cambiaron la consulta a la API, los filtros, el workflow, el ticket ni `docs/google191db4a9238edaf8.html`.

## Pruebas

`python -m unittest discover -s tests`: 37 de 37 (36 anteriores y 1 nueva).

---

# Compra Ágil: enlace a la ficha y aviso de segundo llamado (T-12)

Rama `compra-agil-ficha`, 17 de diciembre de 2026.

## Por qué

Las Compras Ágiles se mostraban sin enlace, solo con su código. El 17-dic se comprobó en Chrome que la ficha pública abre en `https://buscador.mercadopublico.cl/ficha?code=CÓDIGO`, y en cuatro compras abiertas se comparó su cierre con el de nuestros datos: tres calzaban exacto con el «cierre del primer llamado» de la ficha (1746-289-COT26, 1538637-30-COT26 y 759-462-COT26). La que no calzaba, 1430-39-COT26, había pasado a **segundo llamado** por un proceso automático (su historial lo dice): la ficha mostraba el primer llamado movido al 18-dic 09:00 y un segundo llamado hasta el 21-dic 07:09, mientras la lista de la API seguía diciendo 17-dic 10:00.

## Qué cambió

| Qué | Dónde |
|---|---|
| Cada Compra Ágil lleva el enlace a su ficha (`url_compra_agil`) | `config/rubros.json` |
| Las Compras Ágiles que vienen de corridas anteriores también reciben el enlace | `con_enlace()` en `oferta_lista/main.py` (en `procesar` y en `--solo-paginas`) |
| Se guarda en qué llamado está cada Compra Ágil (`llamado`: `primer_llamado` o `segundo_llamado`, de `convocatoria.estado_convocatoria`) | `desde_compra_agil()` en `oferta_lista/oportunidades.py`; `hoy.json` lo lleva solo si es segundo llamado |
| Si está en segundo llamado, la fila abierta dice «Segundo llamado: revisa el cierre en la ficha de Mercado Público» | `fila()` en `oferta_lista/generar.py` y en `docs/lista.js` |
| Texto para una compra sin enlace: «Esta compra no trae enlace en los datos públicos…» | `fila()` en los dos archivos |
| Tres pruebas nuevas | `tests/test_oferta_lista.py` |

No cambiaron la consulta a la API, los filtros, el workflow, el ticket ni `docs/google191db4a9238edaf8.html`. Las páginas de `docs/oportunidades/` no se regeneran en esta rama, para no chocar con el bot: la primera corrida después de fusionar las rehace con los enlaces.

## Pendiente

Una compra en segundo llamado puede quedar abierta después del cierre que trae la lista de la API, y hoy sale de la lista a esa hora. Para leer su cierre real falta ver el detalle de la API (`/v2/compra-agil/CÓDIGO`) de una compra en segundo llamado, y para eso hace falta el ticket: se hará en una corrida de GitHub, sin mostrarlo nunca.

Las instrucciones del agente diario dicen que las Compras Ágiles «se citan con su código». Pueden seguir así; si Daniel quiere que los correos también lleven el enlace a la ficha, se cambia la tarea con su sí.

## Pruebas

`python -m unittest discover -s tests`: 36 de 36 (33 anteriores y 3 nuevas). Con los datos del 17-dic 00:24 y `--solo-paginas` en una copia: las 117 Compras Ágiles de la portada llevan su enlace, la página de aseo muestra 68, y en Chrome la fila abierta de 4247-812-COT26 lleva a su ficha, sin errores en la consola.

---

# Sitio más liviano y fotos en alta resolución

Rama `sitio-mas-ligero`, 17 de diciembre de 2026. Pedido de Daniel (02:31): «está todo muy grande; centrarlo para que sea más ligero», cambiar el reloj del hero y que las fotos se vean en muy alta calidad.

## Qué cambió

| Qué | Dónde |
|---|---|
| Contenido más angosto y centrado: ancho máximo de 1240 a 1120 px | `--ancho` en `docs/estilo.css` |
| Letra de titulares y cifras más chica: titular de la portada de 92 a 64 px como máximo, títulos de sección de 84 a 56 px, cifras del mapa, de las pestañas, de «Cómo funciona», de los planes y del cierre entre 25 y 35 % más chicas | `docs/estilo.css` |
| El símbolo de la portada y la foto de «Por qué Oferta Lista» pasan de 540 y 480 px a 400 px | `docs/estilo.css` |
| Foto del hero: pasillo con carro de aseo, en duotono nítido (1600 px, y 800 px para pantallas normales) en vez del reloj | `docs/fotos/pasillo.jpg`, `docs/fotos/pasillo-800.jpg`, `docs/index.html` |
| Fotos de «Por qué Oferta Lista» (1200 × 1500) y del cierre (1920 × 1200, y 1200 px para pantallas chicas) rehechas desde los originales de 2048 px, más nítidas | `docs/fotos/maquina.jpg`, `docs/fotos/edificio.jpg`, `docs/fotos/edificio-1200.jpg` |
| La prueba de fotos también revisa los archivos de `srcset` | `tests/test_oferta_lista.py` |

No cambian textos, datos, filtros, el workflow, el ticket ni `docs/google191db4a9238edaf8.html`.

## Pruebas

`python -m unittest discover -s tests`: 33 de 33. En Chrome a 1680, 1440, 1024, 768 y 390 px: sin errores en la consola y sin desborde horizontal; la portada carga la foto de 800 px en pantallas normales.

---

# Rediseño v2: el sitio con la cara de las publicaciones

Rama `rediseno-v2`, 17 de diciembre de 2026. Pantallas aprobadas por Daniel el 17-dic (A-016, hero A): https://claude.ai/artifact/Nm4eDe8SsPrhUG3hTWiTEP

## Por qué

Daniel pidió que el sitio siga el estilo de las dos publicaciones de LinkedIn (foto realista en duotono, cifra gigante, banda lima) y su prompt «Editorial procurement intelligence»: una marca con carácter editorial, datos reales y la funcionalidad por encima de la decoración.

## Qué cambió

| Qué | Dónde |
|---|---|
| Portada nueva: hero con el titular «Las oportunidades del Estado, antes que tu competencia», una foto suave de un reloj dentro del símbolo del logo, que queda detrás de la cifra del día en el cuarto lima; oportunidad destacada real | `docs/index.html`, `docs/lista.js` |
| Explorador: pestañas por rubro con sus conteos, búsqueda, región, modalidad, orden (cierre, monto, publicadas recién), atajos «Cierran hoy» y «Solo Postular», filas que se abren en el lugar y «Mostrar 10 más» | `docs/index.html`, `docs/lista.js` |
| Mapa de Chile propio: una franja por región, de norte a sur, con las compras abiertas; filtro por modalidad y botón que lleva al explorador con esa región | `docs/lista.js`, `docs/estilo.css` |
| «Cómo funciona» sin números 1-2-3: compras revisadas en la última actualización, compras abiertas y dos compras reales como ejemplo del correo | `docs/index.html`, `docs/lista.js` |
| Beneficios, planes (mismos precios y condiciones), preguntas (mismo contenido) y cierre con el formulario | `docs/index.html` |
| Estilos nuevos: verde #0B2E25, crema #EDE9DE, blanco cálido #FAF9F5, negro #0E0E0E y lima #D8FF35; Barlow Condensed para titulares e Instrument Sans para el texto | `docs/estilo.css` |
| La fila de cada compra (estructura nueva, misma información y los mismos atributos para filtrar) | `fila()` en `oferta_lista/generar.py` y en `docs/lista.js` |
| Páginas por rubro y el índice con la misma cabecera, pie y estilo | `oferta_lista/generar.py` |
| `hoy.json` trae todas las compras abiertas (antes, hasta 100 por rubro: aseo mostraba 100 de 107) y `revisadas`, cuántas compras leyó la última actualización | `datos_portada()` en `oferta_lista/generar.py`; `publicar()` y `solo_paginas()` en `oferta_lista/main.py` |
| Fotos en duotono de `02 LinkedIn › Fotos`, reducidas para la web (una por sección). La del hero va en un duotono suave (sombras verde aclarado, luces casi crema, poco contraste) para que no compita con el titular ni con la cifra: pedido de Daniel el 17-dic, que encontró invasiva la foto del escenario | `docs/fotos/` |
| Barlow Condensed 700 y 800 (subconjunto latino, licencia OFL) | `docs/fuentes/` |
| Cuatro pruebas nuevas: `revisadas` en la portada, lista completa, la fila igual en Python y JavaScript, y fotos y letras que existen | `tests/test_oferta_lista.py` |
| Capturas nuevas | `capturas/` |
| La guía de marca queda con su estilo de antes | `docs/marca/guia.css`, `docs/marca/index.html` |

No cambiaron la consulta a Mercado Público, los filtros por rubro, el workflow, el ticket, `docs/google191db4a9238edaf8.html` ni los datos de `data/`. El logo es el mismo. La guía de marca (`docs/marca/index.html`) se ve igual que antes: usa `docs/marca/guia.css`, una copia de los estilos anteriores, y `docs/marca/colores.css`; el sitio ya no usa ninguno de los dos.

## Pruebas

`python -m unittest discover -s tests`: 33 de 33 (29 anteriores y 4 nuevas). Además, en Chrome con los datos del 17-dic 00:24, a 1440, 1024, 768 y 390 px: sin errores en la consola, sin desborde horizontal, pestañas, búsqueda, región, modalidad, orden, atajos, fila abierta con enlace a la ficha y botón para copiar el código, «Mostrar 10 más», mapa con su filtro y su botón al explorador, página de aseo con sus filtros, y con «reducir movimiento» activado.

## Antes de fusionar

El bot actualiza `docs/oportunidades/` varias veces al día. Si GitHub avisa de un conflicto en esos archivos, pídele a Claude que traiga lo último de `main` y vuelva a generar las páginas con `python -m oferta_lista.main --solo-paginas` antes de fusionar.

## Si algo sale mal

En el pull request ya fusionado, presiona **Revert** y aprueba el pull request que crea GitHub. La siguiente actualización del bot vuelve a generar las páginas por rubro.

---

# Actualización diaria más robusta

Rama `robustez-diaria`, 16 de diciembre de 2026.

## Por qué

GitHub atrasa varias horas las tareas programadas: las tres primeras partieron a la 1:47, a las 16:57 y a las 19:46, nunca cerca de las 07:17. Además, el programa miraba solo un día hacia atrás, así que un atraso largo podía dejar Compras Ágiles sin revisar, y si fallaba una de las dos fuentes se publicaba media lista sin aviso.

## Qué cambió

| Qué | Dónde | Efecto |
|---|---|---|
| Seis pasadas al día: 04:17, 05:17, 06:17, 07:17, 12:43 y 18:43 (verano) | `.github/workflows/diario.yml` y su copia `configurar/diario.yml` | Alguna llega antes de la mañana aunque GitHub atrase las demás |
| `--saltar-si-fresco 50` en las pasadas programadas | `oferta_lista/main.py` | Si la última corrida fue hace menos de 50 minutos y sin errores, no consulta la API. Las corridas a mano consultan siempre |
| `dias_atras` de 1 a 2 | `config/rubros.json` | Licitaciones de hoy y de los dos días anteriores; Compras Ágiles de las últimas 50 horas |
| `ultimo_exito` por fuente | `data/estado.json` | Dice cuándo funcionó por última vez cada fuente, aunque la otra falle. Los agentes lo usan para no citar compras con datos viejos |
| Código de salida 3 | `oferta_lista/main.py` y el workflow | Si falla una sola fuente, se publica lo que llegó y la corrida termina en rojo, así que GitHub avisa |
| `git pull --rebase` antes de subir | Workflow | Si alguien fusiona un cambio durante la corrida, el bot no choca |

No cambiaron las páginas, el diseño, los filtros ni el ticket.

## Pruebas

`python -m unittest discover -s tests`: 26 de 26 (19 anteriores y 7 nuevas: fuente caída, último éxito, códigos de salida, saltar si los datos son frescos, no saltar si hubo errores o si son viejos, y búsqueda de al menos dos días). También se probó el programa completo con los datos de `tests/datos`.

## Si algo sale mal

En el pull request ya fusionado, presiona **Revert** y aprueba el pull request que crea GitHub.

---

# Dirección nueva: ofertalista.github.io

Rama `direccion-ofertalista`, 17 de diciembre de 2026.

## Por qué

El repositorio pasó de la cuenta personal a la organización gratuita «ofertalista», así que el sitio se publica en https://ofertalista.github.io/oferta-lista/ y la dirección ya no muestra un nombre de usuario personal.

## Qué cambió

| Qué | Dónde |
|---|---|
| `SITIO` apunta a la dirección nueva | `oferta_lista/generar.py` |
| `canonical`, `og:url` y `og:image` | `docs/index.html` y las páginas de `docs/oportunidades/` |
| Las cuatro direcciones del mapa del sitio | `docs/sitemap.xml` |
| Tres pruebas nuevas: `SITIO`, ninguna página con la dirección vieja y mapa del sitio coherente | `tests/test_oferta_lista.py` |

No cambiaron el diseño, los datos, el workflow, el ticket ni `docs/google191db4a9238edaf8.html`.

## Antes de fusionar

1. El repositorio ya debe estar en la organización (Settings → Transfer).
2. En la organización, **Settings → Pages** debe mostrar el sitio publicado desde `main`.
3. Después de fusionar, abre https://ofertalista.github.io/oferta-lista/ y recarga con Ctrl + F5.

## Si algo sale mal

En el pull request ya fusionado, presiona **Revert** y aprueba el pull request que crea GitHub.

---

# Nueva marca y rediseño de Oferta Lista

Rama `rediseno`, diciembre de 2026.

## Publicar

1. Abre el pull request y revisa las capturas de la carpeta `capturas/`.
2. Presiona **Merge pull request** y después **Confirm merge**.
3. Espera uno o dos minutos. Cuando el despliegue de Pages termine (pestaña **Actions**), abre https://ofertalista.github.io/oferta-lista/ y recarga con Ctrl + F5.

La actualización diaria sigue igual: no cambió el workflow ni el ticket.

**Si algo sale mal:** entra al pull request ya cerrado y presiona **Revert**. GitHub crea otro pull request que deja el sitio como estaba; apruébalo y espera el despliegue. Si el botón avisa de un conflicto, es porque el bot ya actualizó las páginas: pídele a Claude «revierte el rediseño y vuelve a generar las páginas».

## Qué cambió y por qué

### Marca

- Logo nuevo, concepto C: un disco (la O) con una L recortada, que también se lee como reloj. Los cuatro conceptos están en `docs/marca/conceptos.html`.
- Se retiraron el violeta, la letra Archivo y las piezas `post-dato.png` y `post-lanzamiento.png`, que eran de la marca anterior. Siguen en el historial de git.
- `logo.svg`, `logo.png`, `logo-blanco.svg`, `avatar.png` y `firma.png` conservan su nombre y muestran el logo nuevo, por si los usas en el correo o en un perfil.
- Paleta: la del encargo, sin cambios. Se agregaron cuatro apoyos: gris `#55615B` (texto secundario), línea `#D3D9CF`, realce `#E9EDE3` (fila bajo el mouse) y blanco.
- Letra: Instrument Sans, una sola familia, con licencia OFL en `docs/fuentes/OFL-InstrumentSans.txt`. `docs/fuentes/OFL.txt` queda porque pediste no tocarlo, aunque su fuente ya no se usa.

### Sitio

- Portada nueva en el orden pedido, con dos listas reales: arriba, las próximas en cerrar que todavía dan tiempo; más abajo, las últimas publicadas, con filtros.
- Filtros por rubro, tipo, región, plazo, lectura y texto en la portada, y los mismos en cada página por rubro.
- Cada compra se abre y muestra descripción, motivo, fechas, comuna y código para copiar.
- Reloj de plazo en cada fila: lleno si queda un día o más, se vacía en las últimas 24 horas.
- Mensajes para cuando no hay compras, cuando ninguna calza con los filtros y cuando la lista no carga, con botón para reintentar.
- Las páginas por rubro ahora tienen `canonical`, Open Graph e ícono.

### Decisiones que conviene que conozcas

| Qué | Por qué |
|---|---|
| `hoy.json` pasó de 25 a 100 compras por rubro | Con 25, por la tarde ya habían cerrado todas y la portada quedaba vacía. Pesa 84 KB, unos 14 KB al descargarse comprimido. |
| La lectura cambia a «No postular» cuando queda poco tiempo | Es tu misma regla de `config/rubros.json` (6 horas en Compra Ágil, 48 en licitación), aplicada también en vivo. Antes decía «Postular» en compras que cerraban en 10 minutos. |
| Los nombres en mayúsculas se muestran en minúsculas | 122 de los 169 venían así. Cambian solo las mayúsculas, no las palabras, y `data/` queda igual. Algún nombre propio puede salir en minúscula. |
| Las Compras Ágiles no tienen enlace a su ficha | La API no lo entrega. Se muestra el código con un botón para copiarlo. Si confirmas el formato de la dirección, va en `url_compra_agil` de `config/rubros.json` y el enlace aparece solo. |

### Programa

- `oferta_lista/generar.py`: plantilla nueva. El diseño de las páginas por rubro se cambia ahí.
- `python -m oferta_lista.main --solo-paginas`: opción nueva que rehace las páginas con lo que hay en `data/`, sin ticket ni consultas.
- La fila de cada compra se arma en dos partes: `fila()` en `generar.py` y `fila()` en `docs/lista.js`. Si cambias una, cambia la otra.

## Cómo se usa la marca

La guía completa está en `docs/marca/index.html`. Lo esencial:

- **Logo:** siempre de un solo color. Usa `logo-principal.svg` sobre fondos claros y `logo-fondo-oscuro.svg` sobre verde. En espacios chicos, `simbolo.svg`.
- **Color:** verde profundo para titulares y botones. El verde claro marca lo que conviene postular.
- **Formas:** lo redondo se toca (botones, filtros); lo recto se lee (listas, paneles).
- **Piezas:** LinkedIn, post cuadrado, imagen para compartir y encabezado de correo, en SVG y PNG.
- **Portada de PDF:** abre `docs/marca/portada-pdf.html`, haz clic en los textos para cambiarlos e imprime como PDF tamaño carta.

## Pruebas

| Prueba | Resultado |
|---|---|
| `python -m unittest discover -s tests` | 19 de 19 (12 originales y 7 nuevas), en Python 3.11 y 3.13; el servidor usa 3.12 |
| Generación con los datos de prueba, en carpeta aparte | Correcta: 3 de eventos y 2 de aseo |
| Filtros contra un cálculo independiente | 18 combinaciones en la portada y 15 en cada página por rubro, todas iguales |
| Detalle, copiar código y teclado | Correctos. La copia se probó simulando el portapapeles |
| Lista vacía, rubro vacío, archivo roto, error 404 y reintento | Correctos |
| Página abierta seis horas | Las cerradas salen solas |
| Sin JavaScript | Se ven las compras por rubro y no los filtros |
| Enlaces internos, con el sitio servido en `/oferta-lista/` | 33 direcciones, ninguna rota; sin rutas absolutas |
| Formulario, fuente de ChileCompra y una ficha de licitación | Responden |
| Sitemap y `canonical` | Coinciden en las 4 páginas |
| Desborde horizontal a 360, 390, 768, 1024 y 1440 px | Ninguno |
| Contraste AA | El menor es 5,95 (se pide 4,5) |
| Consola del navegador | Sin errores |

**Lo que no se probó:** solo se revisó en Chrome, con tamaños de pantalla simulados; falta mirarlo en un teléfono real y en Safari. La corrida con la API real se verá en la primera actualización después de publicar.

## Auditoría inicial (16-dic-2026)

- Sitio estático en `docs/`, publicado por GitHub Pages desde `main`. Las 12 pruebas pasaban antes de empezar.
- 169 compras abiertas: 133 Compras Ágiles y 36 licitaciones. Solo las licitaciones traen enlace y comuna.
- Las 25 compras de `hoy.json` cerraban en 12 horas o menos, así que los filtros de 3 y 7 días no habrían mostrado nada.
- El menú de la portada y el de las páginas por rubro eran distintos; ahora hay uno solo.
- No se tocaron `docs/google191db4a9238edaf8.html`, `docs/fuentes/OFL.txt`, `.github/workflows/diario.yml`, `configurar/diario.yml`, `config/rubros.json`, `data/` ni `resumenes/`.
