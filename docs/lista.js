/* Oferta Lista: muestra las compras abiertas con la hora de Chile, las filtra y quita las que ya cerraron.
   La fila de cada compra tiene la misma estructura que arma fila() en oferta_lista/generar.py:
   si cambias una, cambia la otra. */
(() => {
  "use strict";
  const BASE = new URL(".", document.currentScript.src).href;
  const DIAS = ["dom", "lun", "mar", "mié", "jue", "vie", "sáb"];
  const MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];
  const CLASES = { Postular: "postular", "No postular": "no-postular" };
  const EN_PORTADA = 5;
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
  function icono(nombre) {
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg");
    const use = document.createElementNS(ns, "use");
    svg.setAttribute("class", "icono");
    svg.setAttribute("aria-hidden", "true");
    use.setAttribute("href", BASE + "marca/iconos.svg#" + nombre);
    svg.append(use);
    return svg;
  }
  const normalizar = (t) => t.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().replace(/\s+/g, " ").trim();
  const mayuscula = (t) => t.charAt(0).toUpperCase() + t.slice(1);
  const compras = (n) => numero.format(n) + (n === 1 ? " compra abierta" : " compras abiertas");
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
    /* parte: cuánto del reloj va lleno. 24 horas o más es el reloj completo. */
    return { dias, horas, falta, texto: dia + " " + c.hora, cerrada: horas <= 0, parte: Math.max(4, Math.min(100, horas / 0.24)) };
  }
  function sigueAbierta(op) {
    const t = plazo(op.cierre, new Date());
    return !!t && !t.cerrada;
  }

  /* ---------- Una compra ---------- */
  function textoMonto(op) {
    if (!(op.monto > 0)) return "Monto no informado";
    return op.moneda ? decimales.format(op.monto) + " " + op.moneda : "$" + numero.format(Math.round(op.monto));
  }

  function fila(op, rubro) {
    const rec = op.recomendacion || "Revisar";
    const cierre = fechaCorta(op.cierre) || "No informado";
    const datos = [
      ["Por qué", op.motivo], ["Estado", "Abierta"], ["Cierre", cierre], ["Publicada", fechaCorta(op.publicada)],
      ["Monto", textoMonto(op)], ["Tipo", op.tipo], ["Rubro", rubro.nombre], ["Comuna", op.comuna], ["Código", op.codigo]
    ].filter((x) => x[1]).map(([t, v]) => el("div", { "data-codigo": t === "Código" }, el("dt", null, t), el("dd", null, v)));
    const ficha = op.url
      ? el("a", { class: "ficha", href: op.url, rel: "noopener" }, "Ver la ficha en Mercado Público", icono("externo"))
      : el("p", { class: "ficha" }, "Para ver la ficha, busca este código en Mercado Público.");
    return el("li", {
      class: "op", "data-tipo": op.tipo || "", "data-region": op.region || "", "data-lectura": rec,
      "data-rubro": rubro.id, "data-cierre": op.cierre
    }, el("details", null,
      el("summary", null,
        el("span", { class: "op-plazo" },
          el("span", { class: "reloj", "aria-hidden": "true" }), el("span", { class: "solo-lector" }, "Cierra "),
          el("b", null, cierre), el("small", null, "Abierta")),
        el("span", { class: "op-que" },
          el("b", null, op.nombre || ""),
          el("small", null, [op.tipo, op.codigo].filter(Boolean).join(" ") + ", " + rubro.nombre.toLowerCase())),
        el("span", { class: "op-quien" }, op.organismo || "Organismo no informado", el("small", null, op.region || "")),
        el("span", { class: "op-monto" }, textoMonto(op)),
        el("span", { class: "op-lectura" }, el("span", { class: "lectura " + (CLASES[rec] || "revisar") }, rec)),
        icono("abrir")),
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
    li.querySelector(".op-plazo small").textContent = "Abierta, " + t.falta;
    li.querySelector(".reloj").style.setProperty("--parte", t.parte.toFixed(1) + "%");
    li.dias = t.dias;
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

  /* ---------- Lista con filtros (portada y páginas por rubro) ---------- */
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
    const limpiar = boton("Limpiar filtros", "enlace", restablecer);
    const resultado = el("div", { class: "resultado" }, cuenta, limpiar);
    const sinCalce = estado("Ninguna compra abierta calza con estos filtros",
      "Prueba con otra región, un plazo más largo o menos palabras.", boton("Limpiar filtros", "boton", restablecer));
    const mas = el("div", { class: "mas" }, boton("", "boton linea", () => {
      const siguiente = filas.filter((li) => li.calza)[limite];
      limite += paso;
      aplicar();
      if (siguiente) siguiente.querySelector("summary").focus();
    }));
    form.after(resultado);
    ul.after(sinCalce, mas);

    const regiones = [...new Set(filas.map((li) => li.dataset.region).filter(Boolean))].sort((a, b) => a.localeCompare(b, "es"));
    form.elements.region.append(...regiones.map((r) => el("option", { value: r }, r)));
    /* Se busca en el nombre, el código, el organismo, el lugar y la descripción; no en el motivo ni en el estado */
    filas.forEach((li) => {
      const campos = [...li.querySelectorAll(".op-que b, .op-que small, .op-quien, .op-descripcion")];
      const comuna = [...li.querySelectorAll("dt")].find((dt) => dt.textContent === "Comuna");
      if (comuna) campos.push(comuna.nextSibling);
      li.texto = normalizar(campos.map((n) => n.textContent).join(" "));
    });

    function aplicar() {
      const f = Object.fromEntries(new FormData(form));
      const palabras = normalizar(f.texto || "").split(" ").filter(Boolean);
      let n = 0;
      filas.forEach((li) => {
        const d = li.dataset;
        li.calza = (!f.rubro || d.rubro === f.rubro) && (!f.tipo || d.tipo === f.tipo) &&
          (!f.region || d.region === f.region) && (!f.lectura || d.lectura === f.lectura) &&
          (!f.plazo || li.dias <= +f.plazo) && palabras.every((p) => li.texto.includes(p));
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

  /* ---------- Portada ---------- */
  function portada(datos) {
    const raiz = document.getElementById("lista-hoy");
    const seccion = document.getElementById("recientes");
    const rubros = datos.rubros.filter((r) => r.id && Array.isArray(r.items));
    const abiertas = (r) => r.items.filter(sigueAbierta);
    const total = (r) => abiertas(r).length + Math.max(0, r.abiertas - r.items.length);
    minimas = datos.horas_minimas || {};
    raiz.removeAttribute("aria-busy");

    if (!rubros.some((r) => abiertas(r).length)) {
      raiz.replaceChildren(estado("Ahora no hay compras abiertas",
        "La lista se renueva cada mañana con lo que se publica en Mercado Público. Con el resumen gratis te llegan los lunes las que estén abiertas.",
        botonResumen()));
      seccion.hidden = true;
      return;
    }

    /* Las que cierran primero, por rubro */
    const botones = [...document.querySelectorAll("button[data-rubro]")];
    const ul = raiz.querySelector("ul");
    let actual = rubros.find((r) => abiertas(r).length).id;
    let vistas = "";
    function mostrar() {
      botones.forEach((b) => {
        const r = rubros.find((x) => x.id === b.dataset.rubro);
        b.hidden = !r;
        b.setAttribute("aria-pressed", String(b.dataset.rubro === actual));
        if (r) b.querySelector("[data-cuenta]").textContent = numero.format(total(r));
      });
      const r = rubros.find((x) => x.id === actual);
      document.querySelectorAll("[data-enlace-rubro]").forEach((a) => {
        a.href = r.pagina;
        a.textContent = total(r) > 1 ? "Ver las " + compras(total(r)) + " para " + r.publico : "Ver la lista para " + r.publico;
      });
      /* Primero las que cierran antes y todavía dan tiempo para cotizar */
      const todas = abiertas(r);
      const conTiempo = todas.filter((op) => plazo(op.cierre, new Date()).horas >= (minimas[op.tipo] || 0));
      const muestra = conTiempo.concat(todas.filter((op) => !conTiempo.includes(op))).slice(0, EN_PORTADA);
      const clave = actual + muestra.map((op) => op.codigo).join();
      if (clave !== vistas) {
        vistas = clave;
        ul.replaceChildren(...muestra.map((op) => fila(op, r)));
        raiz.querySelectorAll(".estado").forEach((x) => x.remove());
        raiz.querySelector(".lista-cabezal").hidden = !muestra.length;
        if (!muestra.length) {
          raiz.append(estado("Ahora no hay compras abiertas de " + r.nombre.toLowerCase(), "La lista se renueva cada mañana.", botonResumen()));
        }
      }
      const ahora = new Date();
      [...ul.children].forEach((li) => ponerHora(li, ahora));
    }
    botones.forEach((b) => b.addEventListener("click", () => {
      actual = b.dataset.rubro;
      mostrar();
      const r = rubros.find((x) => x.id === actual);
      document.getElementById("aviso-rubro").textContent = r.nombre + ": " + compras(total(r));
    }));
    const act = plazo(datos.actualizado, new Date());
    if (act) {
      document.getElementById("actualizado").textContent = "Actualizado " +
        (act.dias === 0 ? "hoy a las " + act.texto.slice(4) : "el " + fechaCorta(datos.actualizado).replace(", ", " a las ")) + ".";
    }
    document.querySelectorAll(".con-datos").forEach((n) => { n.hidden = false; });
    document.querySelectorAll(".sin-datos").forEach((n) => { n.hidden = true; });
    mostrar();
    setInterval(mostrar, 60000);

    /* Recientes: todos los rubros juntos, de la última publicada a la primera */
    const recientes = document.getElementById("lista-recientes");
    const form = document.querySelector("[data-filtros]");
    const todas = rubros.flatMap((r) => r.items.map((op) => [op, r]));
    todas.sort((a, b) => (Date.parse(b[0].publicada) || 0) - (Date.parse(a[0].publicada) || 0));
    recientes.replaceChildren(...todas.map(([op, r]) => fila(op, r)));
    form.elements.rubro.append(...rubros.map((r) => el("option", { value: r.id }, r.nombre)));
    listaConFiltros(recientes, form);
    const cortados = rubros.filter((r) => r.abiertas > r.items.length);
    if (cortados.length) {
      document.getElementById("tope").textContent = "Aquí están las " + cortados[0].items.length +
        " que cierran primero de cada rubro; las demás están en la página del rubro.";
    }
  }

  function cargar() {
    const raiz = document.getElementById("lista-hoy");
    const seccion = document.getElementById("recientes");
    const original = raiz.cloneNode(true);
    fetch(BASE + "oportunidades/hoy.json", { cache: "no-cache" })
      .then((r) => { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); })
      .then((datos) => {
        if (!datos || !Array.isArray(datos.rubros)) throw new Error("Datos incompletos");
        return datos;
      })
      .then((datos) => { seccion.hidden = false; portada(datos); }, () => {
        seccion.hidden = true;
        raiz.removeAttribute("aria-busy");
        raiz.replaceChildren(estado("No pudimos cargar la lista de hoy",
          "Revisa tu conexión y vuelve a intentarlo. También puedes recibir por correo las compras de tu rubro.",
          boton("Reintentar", "boton", () => { raiz.replaceWith(original); cargar(); }),
          botonResumen("boton linea"), el("a", { href: "oportunidades/" }, "Ver la lista por rubro")));
      });
  }

  function iniciar() {
    if (document.getElementById("lista-hoy")) { cargar(); return; }
    const ul = document.querySelector("ul.lista[data-vivo]");
    const form = document.querySelector("[data-filtros]");
    if (!ul || !form) return;
    minimas = JSON.parse(ul.dataset.minimas || "{}");
    listaConFiltros(ul, form);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", iniciar);
  else iniciar();
})();
