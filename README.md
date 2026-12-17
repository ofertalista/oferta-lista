# Oferta Lista

Programa que cada mañana revisa las Compras Ágiles y licitaciones de Mercado Público, se queda con las de cada rubro y publica una página con las que siguen abiertas. También deja un resumen en texto para el correo semanal gratis.

- Rubros iniciales: producción de eventos, y aseo y limpieza (se cambian en `config/rubros.json`).
- Costo: $0. Corre en GitHub Actions y la página se publica en GitHub Pages, en una dirección gratis: `https://TU-USUARIO.github.io/oferta-lista/`.
- Fuente de los datos: Dirección ChileCompra (API pública de Mercado Público). Las páginas lo indican, como piden sus términos de uso.

## Puesta en marcha (unos 30 minutos, una sola vez)

**Importante:** el ticket de la API es tuyo y está ligado a tu RUT. Nunca lo pegues en un chat, en un correo ni dentro de un archivo. Solo va en el paso 6.

1. **Pide el ticket de la API.** Entra a https://www.chilecompra.cl/api/ , acepta los términos de uso, inicia sesión con ClaveÚnica y llena el formulario. El ticket te llega por correo.
2. **Crea una cuenta gratis en GitHub** en https://github.com/signup . El nombre de usuario que elijas va a aparecer en la dirección pública de la página.
3. **Crea el repositorio.** Arriba a la derecha: botón **+** → **New repository**. Nombre: `oferta-lista`. Marca **Public**. Botón **Create repository**.
4. **Sube los archivos.** En la página del repositorio nuevo, haz clic en el enlace **uploading an existing file**. Descomprime el ZIP en tu computador y arrastra todo su contenido (carpetas incluidas) a la ventana. Abajo, botón **Commit changes**.
5. **Crea el archivo de la automatización.** La carpeta `.github` es invisible en el computador y no se sube arrastrando. En el repositorio: **Add file** → **Create new file**. En el nombre escribe exactamente `.github/workflows/diario.yml`. Copia y pega el contenido del archivo `configurar/diario.yml`. Botón **Commit changes**.
6. **Guarda el ticket como secreto.** En el repositorio: **Settings** → **Secrets and variables** → **Actions** → **New repository secret**. Name: `MP_TICKET`. Secret: pega tu ticket. Botón **Add secret**.
7. **Activa la página pública.** **Settings** → **Pages**. En *Build and deployment*, Source: **Deploy from a branch**. Branch: **main** y carpeta **/docs**. Botón **Save**. En uno o dos minutos la página queda en `https://TU-USUARIO.github.io/oferta-lista/`.
8. **Corre la primera actualización.** Pestaña **Actions**. Si aparece un aviso, acepta activar los flujos. Elige **Oportunidades diarias** → **Run workflow** → **Run workflow**. Espera el visto verde (unos minutos). Luego abre `https://TU-USUARIO.github.io/oferta-lista/oportunidades/`.
9. **Anota tu usuario de GitHub** donde lleves el seguimiento del proyecto. Solo el usuario, nunca el ticket.

Desde ahí corre solo seis veces al día, de madrugada, a mediodía y en la tarde (hora de Chile). GitHub puede atrasar las tareas programadas: por eso hay varias pasadas, y las que llegan cuando los datos tienen menos de 50 minutos no consultan la API.

## Si algo falla

- **El flujo termina en rojo con "HTTP 401" o "HTTP 403":** el secreto `MP_TICKET` falta o está mal copiado. Repite el paso 6.
- **"HTTP 429":** se acabó la cuota diaria de consultas del ticket. Se arregla solo al día siguiente.
- **La página no aparece:** revisa el paso 7 (rama **main**, carpeta **/docs**) y espera unos minutos.

## Qué hay en cada carpeta

| Carpeta | Qué contiene |
| --- | --- |
| `oferta_lista/` | El programa en Python, sin dependencias externas |
| `config/rubros.json` | Rubros y palabras clave: aquí se agrega o ajusta un rubro |
| `docs/` | La página pública: portada (`index.html`) y listas por rubro (`oportunidades/`) |
| `docs/marca/` | Logos, colores, íconos y piezas; la guía está en `index.html` |
| `data/` | Oportunidades abiertas en JSON y estado de la última corrida |
| `resumenes/` | Un resumen en texto por rubro y día, para el correo semanal; no aparece en el sitio |
| `tests/` | Pruebas con datos inventados marcados como PRUEBA |
| `configurar/` | Copia visible del archivo de automatización, para el paso 5 |

## Probar en un computador (opcional)

```
python -m unittest discover -s tests
python -m oferta_lista.main --raiz /tmp/prueba --archivos tests/datos --ahora 2026-12-15T09:00:00-03:00
```

Para rehacer las páginas con los datos que ya están en `data/`, sin ticket: `python -m oferta_lista.main --solo-paginas`.

La segunda línea usa datos de prueba y no necesita el ticket; antes copia `config/` dentro de `/tmp/prueba`.

## Límites conocidos

- La recomendación (Postular, Revisar, No postular) es automática y por reglas simples. Siempre hay que revisar el detalle en Mercado Público.
- Las Compras Ágiles se muestran con su código; el enlace directo a su ficha se puede agregar en `url_compra_agil` cuando se confirme el formato de la dirección pública.
- Los nombres de campos de la API de licitaciones se verifican con la primera corrida real.
