// Chat con el agente: envía el historial a /api/chat y muestra respuesta, herramientas y fuentes.
const $msgs = document.getElementById("messages");
const $form = document.getElementById("chat-form");
const $input = document.getElementById("chat-text");
const $send = document.getElementById("chat-send");
const CLAVE = "andes-chat-v1";

const SALUDO = "¡Hola! Soy **Andi**, el asistente virtual de Andes Civil Ingeniería. Puedo explicarte nuestros servicios, calcular concreto, estimar el costo de construir, resolver dudas sobre políticas y agendar tu visita técnica. ¿En qué te ayudo?";

// Tipo de cada herramienta, para mostrar la insignia
const TOOL_INFO = {
  consultar_servicios: ["Consulta", "t-consulta", "Catálogo de servicios"],
  consultar_disponibilidad_visitas: ["Consulta", "t-consulta", "Disponibilidad de visitas"],
  cotizar_servicio: ["Cálculo", "t-calculo", "Cotización de servicio"],
  calcular_concreto: ["Cálculo", "t-calculo", "Cálculo de concreto"],
  estimar_costo_construccion: ["Cálculo", "t-calculo", "Costo de construcción"],
  agendar_visita_tecnica: ["Acción", "t-accion", "Agendar visita técnica"],
  buscar_en_documentos: ["RAG", "t-rag", "Búsqueda en el catálogo PDF"],
};

let historial = [];
try { historial = JSON.parse(sessionStorage.getItem(CLAVE) || "[]"); } catch (e) { historial = []; }

const escHtml = (t) => String(t).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

// Markdown mínimo y seguro: negritas, cursivas, listas y párrafos
function md(texto) {
  const inline = (s) => escHtml(s).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>").replace(/(^|[^*])\*(?!\s)(.+?)\*/g, "$1<i>$2</i>");
  const out = [];
  let lista = null;
  const cerrar = () => { if (lista) { out.push(`</${lista}>`); lista = null; } };
  for (const linea of texto.split("\n")) {
    let m;
    if ((m = linea.match(/^\s*[-*•]\s+(.*)/))) {
      if (lista !== "ul") { cerrar(); out.push("<ul>"); lista = "ul"; }
      out.push(`<li>${inline(m[1])}</li>`);
    } else if ((m = linea.match(/^\s*\d+[.)]\s+(.*)/))) {
      if (lista !== "ol") { cerrar(); out.push("<ol>"); lista = "ol"; }
      out.push(`<li>${inline(m[1])}</li>`);
    } else if (linea.trim() === "") {
      cerrar();
    } else {
      cerrar();
      out.push(`<p>${inline(linea.replace(/^#+\s*/, ""))}</p>`);
    }
  }
  cerrar();
  return out.join("");
}

function pintar(rol, texto, extra) {
  const div = document.createElement("div");
  div.className = "msg " + rol;
  div.innerHTML = rol === "user" ? `<p>${escHtml(texto)}</p>` : md(texto);
  if (extra && ((extra.tools && extra.tools.length) || (extra.sources && extra.sources.length))) {
    const meta = document.createElement("div");
    meta.className = "meta";
    if (extra.tools && extra.tools.length) {
      const nombres = [...new Set(extra.tools.map((t) => t.nombre))];
      meta.innerHTML += `<div class="badges"><span>Herramientas usadas:</span>${nombres
        .map((n) => { const [tipo, cls, desc] = TOOL_INFO[n] || ["Tool", "", n]; return `<span class="badge ${cls}" title="${escHtml(n)}"><i>${tipo}</i>${escHtml(desc)}</span>`; })
        .join("")}</div>`;
    }
    (extra.sources || []).forEach((s) => {
      meta.innerHTML += `<details class="source"><summary>Fuente: ${escHtml(s.documento)} · página ${s.pagina}</summary>
        <div><b>${escHtml(s.capitulo || "")}</b></div><blockquote>“${escHtml(s.extracto)}”</blockquote></details>`;
    });
    div.appendChild(meta);
  }
  $msgs.appendChild(div);
  $msgs.scrollTop = $msgs.scrollHeight;
}

function guardar() { try { sessionStorage.setItem(CLAVE, JSON.stringify(historial.slice(-30))); } catch (e) {} }

function reiniciar() {
  historial = [];
  guardar();
  $msgs.innerHTML = "";
  pintar("bot", SALUDO);
}

function escribiendo(on) {
  const previo = document.getElementById("typing");
  if (previo) previo.remove();
  if (on) {
    const t = document.createElement("div");
    t.id = "typing"; t.className = "typing"; t.innerHTML = "<span></span><span></span><span></span>";
    $msgs.appendChild(t); $msgs.scrollTop = $msgs.scrollHeight;
  }
}

async function enviar(texto) {
  texto = texto.trim();
  if (!texto) return;
  pintar("user", texto);
  historial.push({ role: "user", content: texto });
  guardar();
  $send.disabled = true; $input.value = ""; $input.style.height = "auto";
  escribiendo(true);
  try {
    const r = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ messages: historial.slice(-16) }),
    });
    const datos = await r.json().catch(() => ({}));
    escribiendo(false);
    if (!r.ok) throw new Error(datos.error || "Error " + r.status);
    pintar("bot", datos.reply, datos);
    historial.push({ role: "assistant", content: datos.reply });
    guardar();
  } catch (e) {
    escribiendo(false);
    pintar("error", "No pude responder: " + e.message);
    historial.pop(); // permite reintentar sin duplicar
    guardar();
  } finally {
    $send.disabled = false; $input.focus();
  }
}

$form.addEventListener("submit", (e) => { e.preventDefault(); enviar($input.value); });
$input.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); enviar($input.value); } });
$input.addEventListener("input", () => { $input.style.height = "auto"; $input.style.height = Math.min($input.scrollHeight, 130) + "px"; });
document.querySelectorAll(".chip").forEach((c) => c.addEventListener("click", () => enviar(c.dataset.q || c.textContent)));
document.getElementById("chat-reset").addEventListener("click", reiniciar);

// Restaurar conversación de la sesión
if (historial.length) {
  pintar("bot", SALUDO);
  historial.forEach((m) => pintar(m.role === "user" ? "user" : "bot", m.content));
} else {
  pintar("bot", SALUDO);
}
