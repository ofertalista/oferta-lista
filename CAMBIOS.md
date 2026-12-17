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
