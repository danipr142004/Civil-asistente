// Menú móvil
const btn = document.querySelector(".menu-btn");
const nav = document.querySelector("nav");
if (btn && nav) {
  btn.addEventListener("click", () => {
    const abierto = nav.classList.toggle("open");
    btn.setAttribute("aria-expanded", abierto);
  });
}

// Tarjetas de servicios (página Servicios y resumen del Inicio)
const soles = (n) => "S/ " + Number(n).toLocaleString("es-PE", { minimumFractionDigits: 0, maximumFractionDigits: 2 });
const esc = (t) => String(t).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

async function pintarServicios(contenedor, resumen) {
  try {
    const r = await fetch("/data/servicios.json");
    const { servicios } = await r.json();
    const lista = resumen ? servicios.slice(0, 6) : servicios;
    contenedor.innerHTML = lista
      .map((s) => {
        const minimo = s.precio_minimo !== s.precio_unitario ? ` · mínimo ${soles(s.precio_minimo)}` : "";
        const detalle = resumen
          ? ""
          : `<ul>${s.entregables.map((e) => `<li>${esc(e)}</li>`).join("")}</ul>` +
            `<p class="note"><b>Requisitos:</b> ${esc(s.requisitos.join("; "))}${s.nota ? `<br>${esc(s.nota)}` : ""}</p>`;
        return `<article class="card">
          <div class="tag">${esc(s.codigo)}</div>
          <h3>${esc(s.nombre)}</h3>
          <p>${esc(s.descripcion)}</p>${detalle}
          <div class="price">Desde ${soles(s.precio_unitario)} <span style="font-weight:500">/ ${esc(s.unidad)}</span>${minimo}
            <small>Plazo: ${esc(s.plazo)} · precios sin IGV</small></div>
        </article>`;
      })
      .join("");
  } catch (e) {
    contenedor.innerHTML = "<p>No se pudo cargar el catálogo. Intenta recargar la página.</p>";
  }
}
const cont = document.getElementById("servicios-grid");
if (cont) pintarServicios(cont, cont.dataset.resumen === "true");

// Formulario de contacto: abre el correo del cliente con los datos precargados
const form = document.getElementById("form-contacto");
if (form) {
  form.addEventListener("submit", (e) => {
    e.preventDefault();
    const f = new FormData(form);
    const cuerpo = `Nombre: ${f.get("nombre")}\nTeléfono: ${f.get("telefono")}\nServicio: ${f.get("servicio")}\n\n${f.get("mensaje")}`;
    location.href = `mailto:${form.dataset.correo}?subject=${encodeURIComponent("Consulta: " + f.get("servicio"))}&body=${encodeURIComponent(cuerpo)}`;
  });
}
