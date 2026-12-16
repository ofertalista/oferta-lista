# Nueva marca y rediseño de Oferta Lista

Rama `rediseno`. Este archivo se completa a medida que avanza el trabajo.

## 1. Auditoría (16-dic-2026)

### Qué hay

- Sitio estático en `docs/`, sin framework. GitHub Pages lo publica desde `main`, en la subcarpeta `/oferta-lista/`.
- `oferta_lista/generar.py` escribe las páginas por rubro y `hoy.json` dos veces al día. Las 12 pruebas pasan antes de tocar nada.
- 169 compras abiertas en `data/oportunidades.json`: 133 Compras Ágiles y 36 licitaciones.

### Qué encontré

| # | Hallazgo | Qué voy a hacer |
|---|---|---|
| 1 | `hoy.json` trae solo las 25 que cierran primero. El 16-dic a las 01:47, esas 25 cerraban en 12 horas o menos (eventos) y 10 o menos (aseo). Por la tarde la portada queda vacía aunque haya decenas abiertas, y los filtros de 3 y 7 días no mostrarían nada. | Subir el tope e incluir los campos del detalle. Las 169 con esos campos pesan 97 KB, unos 16 KB comprimidas. |
| 2 | Las Compras Ágiles no traen enlace a su ficha (`url_compra_agil` está vacío en la configuración). Solo lo traen las 36 licitaciones. | En las Compras Ágiles, mostrar el código con un botón para copiarlo. No inventar una dirección. |
| 3 | Casi todas las Compras Ágiles vienen sin productos ni comuna. | Mostrar cada dato solo si existe. |
| 4 | Además de Postular y Revisar, el programa puede marcar «No postular». | Mostrarlo con su motivo; el filtro de lectura ofrece Postular y Revisar, como pide el encargo. |
| 5 | Muchos nombres vienen completos en mayúsculas y cuesta leerlos. | Pasarlos a minúsculas con mayúscula inicial, solo al mostrarlos. `data/` queda igual. |
| 6 | Las páginas por rubro no tienen `canonical` ni Open Graph, y la de todos los rubros publicada todavía no tiene el ícono. | Agregarlos en la plantilla. |
| 7 | El menú de la portada y el de las páginas por rubro son distintos. | Un solo encabezado para todo el sitio. |

### Qué no se toca

`docs/google191db4a9238edaf8.html`, `docs/fuentes/OFL.txt`, `.github/workflows/diario.yml`, `configurar/diario.yml`, `config/rubros.json`, `data/` y `resumenes/`.

## 2. Conceptos de marca

Cuatro conceptos en `docs/marca/conceptos.html`. Recomendado: C, monograma OL.
