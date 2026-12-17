/* Oferta Lista: muestra las compras abiertas con la hora de Chile, las filtra y quita las que ya cerraron.
   La fila de cada compra tiene la misma estructura que arma fila() en oferta_lista/generar.py:
   si cambias una, cambia la otra.
   En la portada arma además el hero (cifra del día y oportunidad destacada), el explorador por rubro,
   el mapa por región y el ejemplo de «Cómo funciona», todo con los datos de oportunidades/hoy.json. */
(() => {
  "use strict";
  const BASE = new URL(".", document.currentScript.src).href;
  const DIAS = ["dom", "lun", "mar", "mié", "jue", "vie", "sáb"];
  const MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];
  const CLASES = { Postular: "postular", "No postular": "no-postular" };
  const PASO = 10;
  const QUIETO = window.matchMedia("(prefers-reduced-motion: reduce)");
  let minimas = {}; /* horas mínimas para cotizar, por tipo; vienen de config/rubros.json */
  const partes = new Intl.DateTimeFormat("en-US", {
    timeZone: "America/Santiago", year: "numeric", month: "numeric", day: "numeric",
    hour: "2-digit", minute: "2-digit", hourCycle: "h23"
  });
  const numero = new Intl.NumberFormat("es-CL", { maximumFractionDigits: 0 });
  const decimales = new Intl.NumberFormat("es-CL", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

  /* ---------- Ayudas ---------- */
  function el(etiqueta, atributos, ...hijos) {
    const n = document.createElement(etiqueta);
    for (const [k, v] of Object.entries(atributos || {})) {
      if (v != null && v !== false) n.setAttribute(k, v === true ? "" : v);
    }
    n.append(...hijos.filter((h) => h != null && h !== ""));
    return n;
  }
  function icono(nombre, clase) {
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg");
    const use = document.createElementNS(ns, "use");
    svg.setAttribute("class", "icono" + (clase ? " " + clase : ""));
    svg.setAttribute("aria-hidden", "true");
    use.setAttribute("href", BASE + "marca/iconos.svg#" + nombre);
    svg.append(use);
    return svg;
  }
  const normalizar = (t) => t.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().replace(/\s+/g, " ").trim();
  const mayuscula = (t) => t.charAt(0).toUpperCase() + t.slice(1);
  const plural = (n, uno, varios) => numero.format(n) + " " + (n === 1 ? uno : varios);
  const compras = (n) => plural(n, "compra abierta", "compras abiertas");
  const formulario = () => document.querySelector('a[href*="docs.google.com/forms"]').href;

  /* ---------- Fechas, en hora de Chile ---------- */
  function enChile(fecha) {
    const p = {};
    partes.formatToParts(fecha).forEach((x) => { p[x.type] = x.value; });
    const utc = Date.UTC(+p.year, p.month - 1, +p.day);
    return { clave: utc / 86400000, semana: new Date(utc).getUTCDay(), d: +p.day, m: p.month - 1, hora: p.hour + ":" + p.minute };
  }
  function fechaCorta(iso) {
    const fecha = new Date(iso);
    if (!iso || isNaN(fecha)) return "";
    const c = enChile(fecha);
    return DIAS[c.semana] + " " + c.d + " " + MESES[c.m] + ", " + c.hora;
  }
  function plazo(iso, ahora) {
    const fecha = new Date(iso);
    if (!iso || isNaN(fecha)) return null;
    const c = enChile(fecha);
    const dias = c.clave - enChile(ahora).clave;
    const horas = (fecha - ahora) / 3600000;
    const enteras = Math.floor(horas);
    let falta;
    if (horas < 1) falta = "quedan " + Math.max(1, Math.floor(horas * 60)) + " min";
    else if (horas < 48) falta = (enteras === 1 ? "queda " : "quedan ") + enteras + " h";
    else falta = "quedan " + Math.floor(horas / 24) + " días";
    const dia = dias === 0 ? "Hoy" : dias === 1 ? "Mañana" : mayuscula(DIAS[c.semana]) + " " + c.d + " " + MESES[c.m];
    /* parte: cuánto del reloj va lleno. 24 horas o más es el disco completo. */
    return { dias, horas, falta, texto: dia + " " + c.hora, cerrada: horas <= 0, parte: Math.max(4, Math.min(100, horas / 0.24)) };
  }
  const sigueAbierta = (op) => { const t = plazo(op.cierre, new Date()); return !!t && !t.cerrada; };
  const tieneTiempo = (op, ahora) => plazo(op.cierre, ahora).horas >= (minimas[op.tipo] || 0);

  /* ---------- Una compra ---------- */
  function textoMonto(op) {
    if (!(op.monto > 0)) return "Monto no informado";
    return op.moneda ? decimales.format(op.monto) + " " + op.moneda : "$" + numero.format(Math.round(op.monto));
  }

  function fila(op, rubro) {
    const rec = op.recomendacion || "Revisar";
    const cierre = fechaCorta(op.cierre) || "No informado";
    const datos = [
      ["Por qué", op.motivo], ["Estado", "Abierta"],
      ["Llamado", op.llamado === "segundo_llamado" ? "Segundo llamado: revisa el cierre en la ficha de Mercado Público" : ""],
      ["Cierre", cierre], ["Publicada", fechaCorta(op.publicada)],
      ["Monto", textoMonto(op)], ["Tipo", op.tipo], ["Rubro", rubro.nombre], ["Comuna", op.comuna], ["Código", op.codigo]
    ].filter((x) => x[1]).map(([t, v]) => el("div", { "data-codigo": t === "Código" }, el("dt", null, t), el("dd", null, v)));
    const ficha = op.url
      ? el("a", { class: "oscuro-boton ficha", href: op.url, rel: "noopener" }, "Ver la ficha en Mercado Público", icono("externo"))
      : el("p", { class: "ficha" }, "Esta compra no trae enlace en los datos públicos: copia el código y búscalo en Mercado Público.");
    return el("li", {
      class: "op", "data-tipo": op.tipo || "", "data-region": op.region || "", "data-lectura": rec,
      "data-rubro": rubro.id, "data-cierre": op.cierre, "data-codigo-op": op.codigo
    }, el("details", null,
      el("summary", null, el("span", { class: "op-fila" },
        el("span", { class: "op-plazo" },
          el("span", { class: "reloj", "aria-hidden": "true" }),
          el("span", null, el("span", { class: "solo-lector" }, "Cierra "), el("b", null, cierre), el("small", null, "Abierta"))),
        el("span", { class: "op-que" },
          el("b", null, op.nombre || ""),
          el("small", null, [op.organismo || "Organismo no informado", op.tipo].filter(Boolean).join(" · ") + " · ",
            el("span", { class: "codigo" }, op.codigo || ""))),
        el("span", { class: "op-region" }, op.region || ""),
        el("span", { class: "op-monto" }, textoMonto(op)),
        el("span", { class: "op-lectura" }, el("span", { class: "lectura " + (CLASES[rec] || "revisar") }, rec)),
        icono("abrir", "abrir"))),
      el("div", { class: "op-detalle" },
        op.descripcion ? el("p", { class: "op-descripcion" }, op.descripcion) : null,
        el("dl", null, ...datos), ficha)));
  }

  /* Pone la hora relativa y el reloj. Devuelve false si la compra ya cerró. */
  function ponerHora(li, ahora) {
    const t = plazo(li.dataset.cierre, ahora);
    const monto = li.querySelector(".op-monto");
    monto.classList.toggle("vacio", monto.textContent === "Monto no informado");
    if (!t) return true;
    if (t.cerrada) return false;
    li.querySelector(".op-plazo b").textContent = t.texto;
    li.querySelector(".op-plazo small").textContent = mayuscula(t.falta);
    const reloj = li.querySelector(".reloj");
    reloj.style.setProperty("--parte", t.parte.toFixed(1) + "%");
    reloj.classList.toggle("lleno", t.parte >= 100);
    li.classList.toggle("urgente", t.horas < 24);
    li.dias = t.dias;
    li.horas = t.horas;
    if (t.horas < (minimas[li.dataset.tipo] || 0) && li.dataset.lectura !== "No postular") {
      /* La lectura se calculó en la mañana: si ya no queda tiempo, no se puede seguir diciendo «Postular». */
      const sello = li.querySelector(".lectura");
      const motivo = li.querySelector(".op-detalle dd");
      li.dataset.lectura = sello.textContent = "No postular";
      sello.className = "lectura no-postular";
      if (motivo) motivo.textContent = "Queda muy poco tiempo para preparar una buena oferta.";
    }
    return true;
  }

  /* El código se puede copiar: las Compras Ágiles no traen enlace a su ficha. */
  document.addEventListener("toggle", (ev) => {
    const caja = ev.target.open && ev.target.querySelector("[data-codigo]");
    if (!caja || caja.querySelector("button") || !navigator.clipboard) return;
    const texto = el("span", { "aria-live": "polite" }, "Copiar código");
    const b = el("button", { type: "button", class: "copiar" }, icono("copiar"), texto);
    b.addEventListener("click", () => {
      navigator.clipboard.writeText(caja.querySelector("dd").textContent).then(() => {
        texto.textContent = "Copiado";
        b.firstChild.replaceWith(icono("listo"));
        setTimeout(() => { texto.textContent = "Copiar código"; b.firstChild.replaceWith(icono("copiar")); }, 2000);
      }, () => { texto.textContent = "No se pudo copiar"; });
    });
    caja.append(b);
  }, true);

  function estado(titulo, texto, ...acciones) {
    return el("div", { class: "estado" }, el("h3", null, titulo), el("p", null, texto), el("div", { class: "acciones" }, ...acciones));
  }
  const botonResumen = (clase) => el("a", { class: clase || "boton", href: formulario() }, "Recibe el resumen gratis");
  function boton(texto, clase, alHacerClic) {
    const b = el("button", { type: "button", class: clase }, texto);
    b.addEventListener("click", alHacerClic);
    return b;
  }
  /* Los conteos suben una sola vez al cargar; con «reducir movimiento», aparecen de inmediato. */
  function contar(nodo, valor) {
    if (QUIETO.matches || !window.requestAnimationFrame) { nodo.textContent = numero.format(valor); return; }
    const inicio = performance.now();
    const paso = (t) => {
      const k = Math.min(1, (t - inicio) / 700);
      nodo.textContent = numero.format(Math.round(valor * (1 - Math.pow(1 - k, 3))));
      if (k < 1) requestAnimationFrame(paso);
    };
    requestAnimationFrame(paso);
  }

  /* ---------- Páginas por rubro: lista con filtros ---------- */
  function listaConFiltros(ul, form) {
    const paso = +ul.dataset.limite || 30;
    const panel = ul.parentElement;
    const vacio = panel.querySelector("[data-vacio]");
    const cabezal = panel.querySelector(".lista-cabezal");
    let filas = [...ul.children];
    let limite = paso;

    const cuenta = el("p", { "aria-live": "polite" });
    function restablecer() {
      form.reset();
      limite = paso;
      aplicar();
      form.elements.texto.focus();
    }
    const limpiar = boton("Limpiar filtros", "", restablecer);
    const resultado = el("div", { class: "resultado" }, cuenta, limpiar);
    const sinCalce = estado("Ninguna compra abierta calza con estos filtros",
      "Prueba con otra región, un plazo más largo o menos palabras.", boton("Limpiar filtros", "linea", restablecer));
    const mas = el("div", { class: "mas" }, boton("", "linea", () => {
      const siguiente = filas.filter((li) => li.calza)[limite];
      limite += paso;
      aplicar();
      if (siguiente) siguiente.querySelector("summary").focus();
    }));
    form.after(resultado);
    ul.after(sinCalce, mas);

    const regiones = [...new Set(filas.map((li) => li.dataset.region).filter(Boolean))].sort((a, b) => a.localeCompare(b, "es"));
    form.elements.region.append(...regiones.map((r) => el("option", { value: r }, r)));
    filas.forEach(textoDeBusqueda);

    function aplicar() {
      const f = Object.fromEntries(new FormData(form));
      const palabras = normalizar(f.texto || "").split(" ").filter(Boolean);
      let n = 0;
      filas.forEach((li) => {
        const d = li.dataset;
        li.calza = (!f.tipo || d.tipo === f.tipo) && (!f.region || d.region === f.region) &&
          (!f.lectura || d.lectura === f.lectura) && (!f.plazo || li.dias <= +f.plazo) &&
          palabras.every((p) => li.texto.includes(p));
        li.hidden = !li.calza || n >= limite;
        if (li.calza) n++;
      });
      const filtrando = Object.values(f).some((v) => v.trim());
      cuenta.textContent = filtrando ? numero.format(n) + " de " + compras(filas.length) : compras(filas.length);
      limpiar.hidden = !filtrando;
      form.querySelectorAll("select").forEach((s) => s.classList.toggle("activo", !!s.value));
      form.hidden = resultado.hidden = !filas.length;
      sinCalce.hidden = n > 0 || !filas.length;
      if (cabezal) cabezal.hidden = !n;
      if (vacio) vacio.hidden = filas.length > 0;
      mas.hidden = n <= limite;
      mas.firstChild.textContent = "Mostrar " + Math.min(paso, n - limite) + " más";
      document.querySelectorAll("[data-cuenta-pagina]").forEach((x) => { x.textContent = numero.format(filas.length); });
    }
    function revisarHoras() {
      const ahora = new Date();
      filas = filas.filter((li) => {
        const abierta = ponerHora(li, ahora);
        if (!abierta) li.remove();
        return abierta;
      });
      aplicar();
    }
    form.addEventListener("input", () => { limite = paso; aplicar(); });
    form.addEventListener("submit", (ev) => ev.preventDefault());
    revisarHoras();
    setInterval(revisarHoras, 60000);
  }

  /* Se busca en el nombre, el código, el organismo, la región, la comuna y la descripción; no en el motivo ni en el estado */
  function textoDeBusqueda(li) {
    const campos = [...li.querySelectorAll(".op-que b, .op-que small, .op-region, .op-descripcion")];
    const comuna = [...li.querySelectorAll("dt")].find((dt) => dt.textContent === "Comuna");
    if (comuna) campos.push(comuna.nextSibling);
    li.texto = normalizar(campos.map((n) => n.textContent).join(" "));
  }

  /* ---------- Portada ---------- */
  /* Regiones de norte a sur, con su borde oeste y este en grados de longitud oeste (aproximados): dibujan el esquema de Chile. */
  const REGIONES = [
    ["Arica y Parinacota", "Región de Arica y Parinacota", 70.4, 69.0], ["Tarapacá", "Región de Tarapacá", 70.2, 68.4],
    ["Antofagasta", "Región de Antofagasta", 70.6, 67.0], ["Atacama", "Región de Atacama", 71.6, 68.3],
    ["Coquimbo", "Región de Coquimbo", 71.7, 69.8], ["Valparaíso", "Región de Valparaíso", 71.8, 70.0],
    ["Metropolitana", "Región Metropolitana", 71.7, 69.8], ["O'Higgins", "Región de O'Higgins", 72.1, 70.0],
    ["Maule", "Región del Maule", 72.8, 70.4], ["Ñuble", "Región de Ñuble", 73.0, 71.0],
    ["Biobío", "Región del Biobío", 73.6, 71.0], ["Araucanía", "Región de La Araucanía", 73.5, 70.8],
    ["Los Ríos", "Región de Los Ríos", 73.7, 71.6], ["Los Lagos", "Región de Los Lagos", 74.5, 71.6],
    ["Aysén", "Región de Aysén", 75.7, 71.5], ["Magallanes", "Región de Magallanes", 75.7, 68.6]
  ];
  const OESTE = 75.8, ESTE = 66.9;

  function portada(datos) {
    minimas = datos.horas_minimas || {};
    const rubros = datos.rubros.filter((r) => r.id && Array.isArray(r.items));
    const abiertas = (r) => r.items.filter(sigueAbierta);
    /* Todas las compras abiertas, una vez cada una aunque calce con dos rubros */
    const unicas = () => {
      const vistas = new Map();
      rubros.forEach((r) => abiertas(r).forEach((op) => { if (!vistas.has(op.codigo)) vistas.set(op.codigo, { op, rubros: [] }); vistas.get(op.codigo).rubros.push(r); }));
      return [...vistas.values()];
    };
    const total = () => unicas().length;
    const panel = document.getElementById("panel");
    panel.removeAttribute("aria-busy");
    panel.querySelector(".esqueleto").remove();

    /* Fecha de los datos */
    const act = plazo(datos.actualizado, new Date());
    const cuando = fechaCorta(datos.actualizado);
    if (cuando) {
      const fecha = document.getElementById("fecha-datos");
      fecha.replaceChildren("Datos al " + cuando, el("br"), "Fuente: Dirección ChileCompra");
      const vivo = document.getElementById("vivo");
      const viejo = act && -act.horas > 18;
      vivo.classList.toggle("viejo", !!viejo);
      vivo.textContent = (viejo ? "Sin actualizar desde el " + cuando.replace(", ", " a las ")
        : "Actualizado " + (act && act.dias === 0 ? "hoy a las " + cuando.slice(-5) : "el " + cuando.replace(", ", " a las "))) +
        " · Fuente: Dirección ChileCompra";
    }

    if (!unicas().length) {
      panel.replaceChildren(estado("Ahora no hay compras abiertas",
        "La lista se renueva cada mañana con lo que se publica en Mercado Público. Con el resumen gratis te llegan los lunes las que estén abiertas.",
        botonResumen()));
      document.querySelectorAll("[data-total]").forEach((n) => { n.textContent = "0"; });
      return;
    }
    document.querySelectorAll("[data-total]").forEach((n) => contar(n, total()));
    const revisadas = document.querySelector("[data-revisadas]");
    if (datos.revisadas > 0) contar(revisadas, datos.revisadas);
    else { revisadas.nextElementSibling.remove(); revisadas.nextElementSibling.remove(); revisadas.remove(); }

    destacada(unicas());
    ejemploCorreo(unicas());
    explorador(rubros, abiertas);
    mapa(unicas);
  }

  /* La oportunidad destacada: la licitación de mayor monto que recomendamos postular y que da al menos una semana de plazo. */
  function destacada(todas) {
    const ahora = new Date();
    const candidatas = (dias) => todas.filter(({ op }) => op.tipo === "Licitación" && op.url && op.monto > 0 &&
      op.recomendacion === "Postular" && plazo(op.cierre, ahora).horas >= dias * 24);
    const lista = candidatas(7).length ? candidatas(7) : candidatas(2);
    if (!lista.length) return;
    const { op, rubros } = lista.sort((a, b) => b.op.monto - a.op.monto)[0];
    const t = plazo(op.cierre, ahora);
    const caja = document.getElementById("destacada");
    const dato = (titulo, ...valor) => el("dl", { class: "dato" + (titulo === "Monto" ? " ancho" : "") }, el("dt", null, titulo), el("dd", null, ...valor));
    caja.replaceChildren(
      el("div", { class: "principal" },
        el("div", { class: "sellos" }, el("p", { class: "etiqueta" }, "Oportunidad destacada · " + rubros[0].nombre),
          el("span", { class: "lectura postular" }, "Postular")),
        el("h2", { id: "t-destacada" }, op.nombre),
        el("p", { class: "quien" }, [op.organismo, op.tipo, op.codigo].filter(Boolean).join(" · "))),
      dato("Monto", el("span", { class: "monto-grande" }, textoMonto(op))),
      dato("Cierra", fechaCorta(op.cierre).replace(/^./, (c) => c.toUpperCase()), el("small", null, t.falta)),
      dato("Lugar", [op.comuna, op.region].filter(Boolean).join(", ")),
      el("div", { class: "ir" }, el("a", { class: "oscuro-boton", href: op.url, rel: "noopener" }, "Ver ficha en Mercado Público", icono("externo"))));
    caja.hidden = false;
  }

  /* «Cómo funciona»: dos compras reales de hoy, como llegan en el correo. */
  function ejemploCorreo(todas) {
    const ahora = new Date();
    const destacadaCodigo = (document.querySelector("#destacada .quien") || {}).textContent || "";
    const lista = todas.map((x) => x.op).filter((op) => op.tipo === "Licitación" && op.recomendacion === "Postular" &&
      op.monto > 0 && plazo(op.cierre, ahora).horas >= 48 && !destacadaCodigo.includes(op.codigo))
      .sort((a, b) => a.cierre.localeCompare(b.cierre)).slice(0, 2);
    if (lista.length < 2) return;
    document.getElementById("correo-items").replaceChildren(...lista.map((op) => el("li", null,
      el("div", null, el("b", null, op.nombre), el("span", { class: "lectura postular" }, "Postular")),
      el("small", null, [op.organismo, textoMonto(op), "cierra " + fechaCorta(op.cierre)].filter(Boolean).join(" · ")))));
    document.getElementById("correo").hidden = false;
  }

  /* ---------- Explorador ---------- */
  function explorador(rubros, abiertas) {
    const caja = document.getElementById("pestanas");
    const form = document.getElementById("filtros");
    const ul = document.getElementById("lista");
    const panel = document.getElementById("panel");
    const cabezal = panel.querySelector(".lista-cabezal");
    const cuenta = document.getElementById("cuenta");
    const limpiar = document.getElementById("limpiar");
    const enlace = document.getElementById("enlace-rubro");
    let actual = rubros.slice().sort((a, b) => abiertas(b).length - abiertas(a).length)[0].id;
    let limite = PASO;
    let filas = [];

    const pestanas = rubros.map((r) => {
      const b = el("button", { type: "button", class: "pestana", "data-rubro": r.id, "aria-pressed": "false" },
        el("span", { class: "cifra" }), el("span", { class: "nombre" }, el("b", null, r.nombre), el("small")));
      b.addEventListener("click", () => elegir(r.id));
      return b;
    });
    caja.replaceChildren(...pestanas);
    const sinCalce = estado("Ninguna compra abierta calza con estos filtros",
      "Prueba con otra región, otra modalidad o menos palabras.", boton("Limpiar filtros", "linea", restablecer));
    const mas = el("div", { class: "mas" }, boton("", "linea", () => {
      const siguiente = filas.filter((li) => li.calza)[limite];
      limite += PASO;
      aplicar();
      if (siguiente) siguiente.querySelector("summary").focus();
    }));
    ul.after(sinCalce, mas);
    [caja, form, document.getElementById("atajos"), cabezal].forEach((n) => { n.hidden = false; });

    function pintarPestanas() {
      pestanas.forEach((b) => {
        const r = rubros.find((x) => x.id === b.dataset.rubro);
        const lista = abiertas(r);
        const ca = lista.filter((op) => op.tipo === "Compra Ágil").length;
        b.querySelector(".cifra").textContent = numero.format(lista.length);
        b.querySelector("small").textContent = plural(ca, "Compra Ágil", "Compras Ágiles") + " · " +
          plural(lista.length - ca, "licitación", "licitaciones");
        b.setAttribute("aria-pressed", String(r.id === actual));
      });
    }

    function construir() {
      const r = rubros.find((x) => x.id === actual);
      const ahora = new Date();
      filas = abiertas(r).map((op) => {
        const li = fila(op, r);
        li.op = op;
        ponerHora(li, ahora);
        textoDeBusqueda(li);
        return li;
      });
      const elegida = form.elements.region.value;
      const regiones = [...new Set(filas.map((li) => li.dataset.region).filter(Boolean))].sort((a, b) => a.localeCompare(b, "es"));
      form.elements.region.replaceChildren(el("option", { value: "" }, "Todas las regiones"), ...regiones.map((x) => el("option", { value: x }, x)));
      form.elements.region.value = regiones.includes(elegida) ? elegida : "";
      enlace.href = r.pagina;
      enlace.replaceChildren("Ver las " + numero.format(filas.length) + " en la página de " + r.nombre.toLowerCase(), icono("externo"));
      enlace.hidden = false;
      pintarPestanas();
    }

    function ordenadas() {
      const orden = form.elements.orden.value;
      const ahora = new Date();
      const copia = filas.slice();
      if (orden === "monto") copia.sort((a, b) => (b.op.monto || -1) - (a.op.monto || -1));
      else if (orden === "publicada") copia.sort((a, b) => (Date.parse(b.op.publicada) || 0) - (Date.parse(a.op.publicada) || 0));
      else {
        /* Primero las que cierran antes y todavía dan tiempo para cotizar; al final, las que ya no alcanzan */
        copia.sort((a, b) => (tieneTiempo(b.op, ahora) - tieneTiempo(a.op, ahora)) || a.op.cierre.localeCompare(b.op.cierre));
      }
      return copia;
    }

    function aplicar() {
      const f = Object.fromEntries(new FormData(form));
      const palabras = normalizar(f.texto || "").split(" ").filter(Boolean);
      const lista = ordenadas();
      let n = 0;
      lista.forEach((li) => {
        const d = li.dataset;
        li.calza = (!f.tipo || d.tipo === f.tipo) && (!f.region || d.region === f.region) &&
          (!f.hoy || li.dias === 0) && (!f.postular || d.lectura === "Postular") &&
          palabras.every((p) => li.texto.includes(p));
        li.hidden = !li.calza || n >= limite;
        if (li.calza) n++;
      });
      ul.replaceChildren(...lista);
      const r = rubros.find((x) => x.id === actual);
      const filtrando = !!(f.texto.trim() || f.region || f.tipo || f.hoy || f.postular);
      const orden = { cierre: "ordenadas por cierre", monto: "de mayor a menor monto", publicada: "de la última publicada a la primera" }[f.orden];
      cuenta.replaceChildren(el("b", null, filtrando ? numero.format(n) + " de " + compras(filas.length) : compras(filas.length)),
        " de " + r.nombre.toLowerCase() + ", " + orden);
      limpiar.hidden = !filtrando;
      form.querySelectorAll("select").forEach((s) => s.classList.toggle("activo", !!s.value && s.name !== "orden"));
      document.querySelector('[data-cuenta="hoy"]').textContent = numero.format(filas.filter((li) => li.dias === 0).length);
      document.querySelector('[data-cuenta="postular"]').textContent = numero.format(filas.filter((li) => li.dataset.lectura === "Postular").length);
      sinCalce.hidden = n > 0 || !filas.length;
      cabezal.hidden = !n;
      mas.hidden = n <= limite;
      mas.firstChild.textContent = "Mostrar " + Math.min(PASO, n - limite) + " más";
    }

    function restablecer() {
      form.reset();
      limite = PASO;
      aplicar();
      form.elements.texto.focus();
    }
    function elegir(id, sinAnimar) {
      actual = id;
      limite = PASO;
      construir();
      aplicar();
      if (!sinAnimar && !QUIETO.matches) { ul.classList.remove("cambiando"); void ul.offsetWidth; ul.classList.add("cambiando"); }
    }
    limpiar.addEventListener("click", restablecer);
    form.addEventListener("input", () => { limite = PASO; aplicar(); });
    form.addEventListener("change", () => { limite = PASO; aplicar(); });
    form.addEventListener("submit", (ev) => ev.preventDefault());
    /* Los atajos están fuera del formulario (form="filtros"): sus cambios no llegan al evento del formulario */
    document.getElementById("atajos").addEventListener("change", () => { limite = PASO; aplicar(); });
    elegir(actual, true);

    /* Cada minuto: horas relativas al día y fuera las que cerraron */
    setInterval(() => {
      const ahora = new Date();
      const antes = filas.length;
      filas = filas.filter((li) => ponerHora(li, ahora));
      if (filas.length !== antes) pintarPestanas();
      aplicar();
    }, 60000);

    /* El mapa manda a una región: se elige el rubro con más compras ahí y se filtra el explorador */
    window.ofertaListaIrARegion = (region, tipo) => {
      const enRegion = (r) => abiertas(r).filter((op) => op.region === region && (!tipo || op.tipo === tipo)).length;
      const mejor = rubros.slice().sort((a, b) => enRegion(b) - enRegion(a))[0];
      if (mejor.id !== actual) elegir(mejor.id);
      form.elements.region.value = region;
      form.querySelector(`input[name="tipo"][value="${tipo}"]`).checked = true;
      limite = PASO;
      aplicar();
      document.getElementById("explorar").scrollIntoView({ behavior: QUIETO.matches ? "auto" : "smooth" });
      form.elements.region.focus({ preventScroll: true });
    };
  }

  /* ---------- Mapa por región ---------- */
  function mapa(unicas) {
    const seccion = document.getElementById("mapa");
    const caja = document.getElementById("regiones");
    const tipos = [...document.querySelectorAll('input[name="tipo-mapa"]')];
    const ancho = OESTE - ESTE;
    let elegida = null;

    const botones = REGIONES.map(([corto, largo, oeste, este]) => {
      const x = ((OESTE - oeste) / ancho * 100).toFixed(1) + "%";
      const w = ((oeste - este) / ancho * 100).toFixed(1) + "%";
      const b = el("button", { type: "button", class: "region", "aria-pressed": "false", "data-region": corto },
        el("span", { class: "pista", "aria-hidden": "true" }, el("span", { class: "franja", style: `--x:${x};--w:${w}` }), el("span", { class: "guia", style: `--x:${x};--w:${w}` })),
        el("span", { class: "nombre" }, corto), el("span", { class: "n" }));
      b.addEventListener("click", () => { elegida = corto; pintar(); });
      return b;
    });
    caja.replaceChildren(...botones);

    function conteos() {
      const tipo = (tipos.find((t) => t.checked) || {}).value || "";
      const por = {};
      unicas().forEach(({ op, rubros }) => {
        if (tipo && op.tipo !== tipo) return;
        const c = por[op.region] || (por[op.region] = { total: 0, rubros: {} });
        c.total++;
        rubros.forEach((r) => {
          const x = c.rubros[r.id] || (c.rubros[r.id] = { r, total: 0, ca: 0 });
          x.total++;
          if (op.tipo === "Compra Ágil") x.ca++;
        });
      });
      return { por, tipo };
    }

    function pintar() {
      const { por, tipo } = conteos();
      const max = Math.max(1, ...REGIONES.map(([c]) => (por[c] || {}).total || 0));
      if (!elegida) elegida = REGIONES.map(([c]) => c).sort((a, b) => ((por[b] || {}).total || 0) - ((por[a] || {}).total || 0))[0];
      botones.forEach((b) => {
        const n = (por[b.dataset.region] || {}).total || 0;
        const k = n / max;
        const nivel = n === 0 ? "" : k >= 0.8 ? "n4" : k >= 0.45 ? "n3" : k >= 0.28 ? "n2" : k >= 0.14 ? "n1" : "";
        b.querySelector(".franja").className = "franja " + nivel;
        b.querySelector(".n").textContent = numero.format(n);
        b.setAttribute("aria-pressed", String(b.dataset.region === elegida));
        b.setAttribute("aria-label", b.dataset.region + ": " + compras(n));
      });
      const datos = por[elegida] || { total: 0, rubros: {} };
      document.getElementById("mapa-nombre").textContent = REGIONES.find(([c]) => c === elegida)[1];
      document.getElementById("mapa-total").textContent = numero.format(datos.total);
      const lista = Object.values(datos.rubros).sort((a, b) => b.total - a.total);
      const tope = Math.max(1, ...lista.map((x) => x.total));
      document.getElementById("mapa-barras").replaceChildren(...lista.map((x) => el("div", { class: "barra" },
        el("p", { class: "titulo" }, el("span", null, x.r.nombre), el("span", { class: "cifra" }, numero.format(x.total))),
        el("div", { class: "relleno", style: `width:${(x.total / tope * 100).toFixed(1)}%`, "aria-hidden": "true" },
          el("i", { style: `width:${(x.ca / x.total * 100).toFixed(1)}%` }), el("i")),
        el("p", null, el("span", null, plural(x.ca, "Compra Ágil", "Compras Ágiles")), el("span", null, plural(x.total - x.ca, "licitación", "licitaciones"))))));
      const ir = document.getElementById("mapa-ir");
      ir.hidden = !datos.total;
      ir.replaceChildren(datos.total === 1 ? "Ver la compra en el explorador" : "Ver las " + numero.format(datos.total) + " en el explorador");
      ir.onclick = () => window.ofertaListaIrARegion && window.ofertaListaIrARegion(elegida, tipo);
    }
    tipos.forEach((t) => t.addEventListener("change", pintar));
    pintar();
    seccion.hidden = false;
    setInterval(pintar, 60000);
  }

  function cargar() {
    const panel = document.getElementById("panel");
    const original = panel.cloneNode(true);
    fetch(BASE + "oportunidades/hoy.json", { cache: "no-cache" })
      .then((r) => { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); })
      .then((datos) => {
        if (!datos || !Array.isArray(datos.rubros)) throw new Error("Datos incompletos");
        return datos;
      })
      .then(portada, () => {
        panel.removeAttribute("aria-busy");
        document.getElementById("vivo").textContent = "No pudimos cargar la lista de hoy.";
        panel.replaceChildren(estado("No pudimos cargar la lista de hoy",
          "Revisa tu conexión y vuelve a intentarlo. También puedes recibir por correo las compras de tu rubro.",
          boton("Reintentar", "boton", () => { panel.replaceWith(original); cargar(); }),
          botonResumen("linea"), el("a", { class: "enlace", href: "oportunidades/" }, "Ver la lista por rubro")));
      });
  }

  function iniciar() {
    if (document.getElementById("panel") && document.getElementById("pestanas")) { cargar(); return; }
    const ul = document.querySelector("ul.lista[data-vivo]");
    const form = document.querySelector("[data-filtros]");
    if (!ul || !form) return;
    minimas = JSON.parse(ul.dataset.minimas || "{}");
    listaConFiltros(ul, form);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", iniciar);
  else iniciar();
})();
