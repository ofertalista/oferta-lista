/* Oferta Lista: muestra las compras abiertas con la hora de Chile y quita las que ya cerraron. */
(function () {
  "use strict";
  var ZONA = "America/Santiago";
  var DIAS = ["dom", "lun", "mar", "mié", "jue", "vie", "sáb"];
  var MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];
  var partes = new Intl.DateTimeFormat("en-US", {
    timeZone: ZONA, year: "numeric", month: "numeric", day: "numeric",
    hour: "2-digit", minute: "2-digit", hourCycle: "h23"
  });
  var pesos = new Intl.NumberFormat("es-CL", { maximumFractionDigits: 0 });

  function enChile(fecha) {
    var p = {};
    partes.formatToParts(fecha).forEach(function (x) { p[x.type] = x.value; });
    return { y: +p.year, m: +p.month, d: +p.day, hh: p.hour, mm: p.minute };
  }
  function diaClave(c) { return Date.UTC(c.y, c.m - 1, c.d) / 86400000; }

  function textoCierre(iso, ahora) {
    var fecha = new Date(iso);
    if (isNaN(fecha)) return null;
    var c = enChile(fecha), h = enChile(ahora);
    var dias = diaClave(c) - diaClave(h);
    var hora = c.hh + ":" + c.mm;
    var dia;
    if (dias === 0) dia = "hoy";
    else if (dias === 1) dia = "mañana";
    else dia = DIAS[new Date(Date.UTC(c.y, c.m - 1, c.d)).getUTCDay()] + " " + c.d + " " + MESES[c.m - 1];
    var horas = (fecha - ahora) / 3600000;
    var falta;
    if (horas < 1) falta = "en menos de 1 hora";
    else if (horas < 48) falta = "en " + Math.floor(horas) + " h";
    else falta = "en " + Math.floor(horas / 24) + " días";
    return { dia: dia + " " + hora, falta: falta, pronto: horas < 24, cerrada: horas <= 0 };
  }

  function textoMonto(m) {
    return typeof m === "number" && m > 0 ? "$" + pesos.format(Math.round(m)) : "No informado";
  }

  function region(r) {
    return String(r || "")
      .replace(/^Regi[oó]n\s+(de\s+la\s+|del\s+|de\s+)?/i, "")
      .replace(/\s+de\s+Santiago$/i, "")
      .replace(/\s+y\s+de\s+la\s+Ant[aá]rtica(\s+Chilena)?$/i, "")
      .replace(/^./, function (c) { return c.toUpperCase(); });
  }

  function el(etiqueta, clase, texto) {
    var n = document.createElement(etiqueta);
    if (clase) n.className = clase;
    if (texto != null) n.textContent = texto;
    return n;
  }

  function celdaCierre(td, iso, ahora) {
    var t = textoCierre(iso, ahora);
    if (!t) return null;
    td.textContent = "";
    td.appendChild(el("b", null, t.dia));
    td.appendChild(el("small", null, t.falta));
    td.classList.toggle("pronto", t.pronto);
    return t;
  }

  function fila(op, ahora) {
    var tr = el("tr");
    var cierra = el("td", "cierra");
    cierra.setAttribute("data-campo", "Cierra");
    celdaCierre(cierra, op.cierre, ahora);

    var que = el("td", "que");
    if (op.url) {
      var a = el("a", null, op.nombre);
      a.href = op.url;
      a.rel = "noopener";
      que.appendChild(a);
    } else {
      que.appendChild(document.createTextNode(op.nombre));
    }
    que.appendChild(el("span", "detalle", (op.tipo || "") + " " + (op.codigo || "")));

    var quien = el("td", "quien", op.organismo || "Organismo no informado");
    quien.setAttribute("data-campo", "Compra");
    if (op.region) quien.appendChild(el("small", null, region(op.region)));

    var monto = el("td", "num", textoMonto(op.monto));
    monto.setAttribute("data-campo", "Monto");

    var lectura = el("td", "lectura");
    var rec = op.recomendacion || "Revisar";
    lectura.appendChild(el("span", "sello " + (rec === "Postular" ? "postular" : rec === "No postular" ? "no" : "revisar"), rec));

    [cierra, que, quien, monto, lectura].forEach(function (td) { tr.appendChild(td); });
    return tr;
  }

  /* Páginas por rubro: hora relativa y fuera las que ya cerraron. */
  function actualizarTablas() {
    var ahora = new Date();
    document.querySelectorAll("table.lista[data-vivo]").forEach(function (tabla) {
      var quedan = 0;
      tabla.querySelectorAll("tbody tr[data-cierre]").forEach(function (tr) {
        var t = celdaCierre(tr.querySelector(".cierra"), tr.getAttribute("data-cierre"), ahora);
        if (t && t.cerrada) tr.remove(); else quedan++;
      });
      document.querySelectorAll("[data-cuenta-pagina]").forEach(function (n) { n.textContent = quedan; });
    });
  }

  /* Portada: la lista de hoy, por rubro. */
  function portada(datos) {
    var raiz = document.getElementById("lista-hoy");
    if (!raiz || !datos || !datos.rubros || !datos.rubros.length) return;
    var ahora = new Date();
    var botones = document.querySelectorAll(".selector [data-rubro]");
    var cuerpo = raiz.querySelector("tbody");
    var tabla = raiz.querySelector("table");
    var aviso = document.getElementById("aviso-rubro");

    function mostrar(id, animar) {
      var r = datos.rubros.filter(function (x) { return x.id === id; })[0] || datos.rubros[0];
      var abiertas = r.items.filter(function (op) { var t = textoCierre(op.cierre, ahora); return t && !t.cerrada; });
      var cerradas = r.items.length - abiertas.length;
      var total = Math.max(abiertas.length, (r.abiertas || 0) - cerradas);

      botones.forEach(function (b) { b.setAttribute("aria-pressed", String(b.getAttribute("data-rubro") === r.id)); });
      document.querySelectorAll("[data-cuenta]").forEach(function (n) { n.textContent = total ? total + " " : ""; });
      document.querySelectorAll("[data-publico]").forEach(function (n) { n.textContent = r.publico; });
      document.querySelectorAll("[data-enlace-rubro]").forEach(function (a) {
        a.href = r.pagina;
        a.textContent = total ? "Ver las " + total + " abiertas" : "Ver la lista del rubro";
      });

      cuerpo.textContent = "";
      var muestra = abiertas.slice(0, 7);
      if (!muestra.length) {
        var tr = el("tr", "vacio"), td = el("td", null, "Ahora no hay compras abiertas de este rubro. La lista se renueva cada mañana.");
        td.colSpan = 5;
        tr.appendChild(td);
        cuerpo.appendChild(tr);
      }
      muestra.forEach(function (op, i) {
        var f = fila(op, ahora);
        f.style.animationDelay = (i * 55) + "ms";
        cuerpo.appendChild(f);
      });
      if (animar) {
        tabla.classList.remove("imprimiendo");
        void tabla.offsetWidth;
        tabla.classList.add("imprimiendo");
      }
      raiz.querySelector("caption").textContent = total
        ? "Las " + muestra.length + " que cierran primero, de " + total + " compras abiertas de " + r.nombre.toLowerCase() + "."
        : "Compras abiertas de " + r.nombre.toLowerCase() + ".";
      if (aviso) aviso.textContent = total + " compras abiertas de " + r.nombre.toLowerCase();
    }

    botones.forEach(function (b) {
      b.addEventListener("click", function () { mostrar(b.getAttribute("data-rubro"), true); });
    });
    var act = new Date(datos.actualizado);
    var cuando = document.getElementById("actualizado");
    if (cuando && !isNaN(act)) {
      var t = textoCierre(datos.actualizado, ahora);
      cuando.textContent = "Actualizado " + (t ? t.dia.replace(/^hoy /, "hoy a las ").replace(/^mañana /, "") : "");
    }
    raiz.hidden = false;
    document.querySelectorAll(".con-datos").forEach(function (n) { n.hidden = false; });
    document.querySelectorAll(".sin-datos").forEach(function (n) { n.hidden = true; });
    mostrar(datos.rubros[0].id, true);
  }

  function iniciar() {
    actualizarTablas();
    if (!document.getElementById("lista-hoy")) return;
    if (window.OFERTA_LISTA_DATOS) { portada(window.OFERTA_LISTA_DATOS); return; }
    fetch("oportunidades/hoy.json", { cache: "no-cache" })
      .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(portada)
      .catch(function () { /* Sin datos: queda el texto general y el enlace a la lista. */ });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", iniciar);
  else iniciar();
})();
