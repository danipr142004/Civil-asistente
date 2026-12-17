"""Herramientas (tools) del agente.

Tipos de herramienta (requisito del curso: al menos 3 herramientas de 2 tipos):

  CONSULTA : consultar_servicios, consultar_disponibilidad_visitas
  CÁLCULO  : cotizar_servicio, calcular_concreto, estimar_costo_construccion
  ACCIÓN   : agendar_visita_tecnica
  RAG      : buscar_en_documentos  (vive en rag.py; no cuenta para el mínimo)
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import unicodedata
import urllib.request
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from langchain_core.tools import tool

from . import data
from .rag import buscar_en_documentos

TZ = ZoneInfo("America/Lima")


def ahora() -> datetime:
    return datetime.now(TZ)


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFD", s.lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def _soles(x: float) -> str:
    return f"S/ {x:,.2f}"


# ===================================================================== CONSULTA
@tool
def consultar_servicios(consulta: str = "") -> str:
    """Consulta el catálogo de servicios de Andes Civil Ingeniería: descripción,
    precio, plazo, entregables y requisitos. Úsala cuando el cliente pregunte qué
    servicios hay, cuánto cuesta un servicio o cuánto demora.

    Args:
        consulta: palabra o tema (por ejemplo "suelos", "supervisión", "licencia").
            Déjalo vacío para listar todos los servicios.
    """
    q = _norm(consulta or "")
    encontrados = []
    for s in data.SERVICIOS:
        texto = _norm(" ".join([s["codigo"], s["nombre"], s["descripcion"], *s["palabras"]]))
        if not q or any(tok in texto for tok in q.split() if len(tok) > 2):
            encontrados.append(s)
    if not encontrados:
        encontrados = data.SERVICIOS if not q else []
    if not encontrados:
        return "No encontré un servicio que coincida. Servicios disponibles: " + ", ".join(
            f"{s['nombre']} ({s['codigo']})" for s in data.SERVICIOS
        )
    salida = []
    for s in encontrados:
        precio = f"{_soles(s['precio_unitario'])} por {s['unidad']}"
        if s["precio_minimo"] != s["precio_unitario"]:
            precio += f" (mínimo {_soles(s['precio_minimo'])})"
        bloque = (
            f"[{s['codigo']}] {s['nombre']}\n"
            f"- Qué es: {s['descripcion']}\n"
            f"- Precio desde: {precio}\n"
            f"- Plazo: {s['plazo']}\n"
            f"- Entregables: {'; '.join(s['entregables'])}\n"
            f"- Requisitos: {'; '.join(s['requisitos'])}"
        )
        if s.get("nota"):
            bloque += f"\n- Nota: {s['nota']}"
        salida.append(bloque)
    return "\n\n".join(salida)


def _slot_ocupado(fecha: date, hora: str) -> bool:
    """Agenda SIMULADA: ocupa ~25 % de los turnos de forma determinista."""
    h = hashlib.md5(f"{fecha.isoformat()}-{hora}".encode()).hexdigest()
    return int(h, 16) % 4 == 0


def _parse_fecha(texto: str) -> date:
    return datetime.strptime(texto.strip(), "%Y-%m-%d").date()


def _turnos_libres(fecha: date) -> list[str]:
    limite = ahora() + timedelta(hours=data.ANTICIPACION_MIN_HORAS)
    libres = []
    for hora in data.HORARIOS_VISITA[fecha.weekday()]:
        inicio = datetime.combine(fecha, datetime.strptime(hora, "%H:%M").time(), tzinfo=TZ)
        if inicio >= limite and not _slot_ocupado(fecha, hora):
            libres.append(hora)
    return libres


@tool
def consultar_disponibilidad_visitas(fecha: str) -> str:
    """Consulta los horarios libres para una visita técnica en una fecha.
    Úsala ANTES de agendar para ofrecer opciones reales al cliente.

    Args:
        fecha: fecha en formato AAAA-MM-DD (por ejemplo 2026-12-21).
    """
    try:
        f = _parse_fecha(fecha)
    except ValueError:
        return "Fecha inválida. Usa el formato AAAA-MM-DD, por ejemplo 2026-12-21."
    dia = data.DIAS_ES[f.weekday()]
    if f.weekday() == 6:
        return f"El {fecha} es domingo: no hay visitas técnicas. Atendemos de lunes a sábado."
    libres = _turnos_libres(f)
    if not libres:
        return (
            f"No hay turnos libres el {dia} {fecha} (las visitas se agendan con al menos "
            f"{data.ANTICIPACION_MIN_HORAS} horas de anticipación). Prueba con otra fecha."
        )
    return f"Turnos libres el {dia} {fecha}: {', '.join(libres)}. La visita dura aproximadamente 1 hora."


# ===================================================================== CÁLCULO
@tool
def cotizar_servicio(codigo_servicio: str, cantidad: float = 1) -> str:
    """Calcula el precio de un servicio profesional según la cantidad (por ejemplo,
    m² construidos o meses de supervisión), aplicando el precio mínimo del servicio.

    Args:
        codigo_servicio: código del servicio: DIS-EST, EMS, TOP, MET-PPTO, EXP-TEC,
            SUP-OBRA, EVA-EST o LIC-EDI.
        cantidad: m² construidos (DIS-EST, MET-PPTO, EXP-TEC), meses (SUP-OBRA),
            calicatas totales (EMS) o m² del lote (TOP). Para EVA-EST y LIC-EDI usa 1.
    """
    cod = codigo_servicio.strip().upper()
    s = next((x for x in data.SERVICIOS if x["codigo"] == cod), None)
    if not s:
        return "Código desconocido. Códigos válidos: " + ", ".join(x["codigo"] for x in data.SERVICIOS)
    if cantidad <= 0:
        return "La cantidad debe ser mayor que cero."

    detalle = ""
    if cod == "EMS":
        extra = max(0, math.ceil(cantidad) - 3)
        total = s["precio_unitario"] + extra * 450.0
        detalle = f"Estudio base (3 calicatas) {_soles(s['precio_unitario'])} + {extra} calicata(s) adicional(es) x S/ 450.00"
    elif cod == "TOP":
        extra_m2 = max(0.0, cantidad - 300)
        total = s["precio_unitario"] + extra_m2 * 1.5
        detalle = f"Lote hasta 300 m² {_soles(s['precio_unitario'])} + {extra_m2:,.0f} m² adicionales x S/ 1.50"
    elif cod in ("EVA-EST", "LIC-EDI"):
        total = s["precio_unitario"]
        detalle = "Precio fijo por servicio"
    else:
        bruto = s["precio_unitario"] * cantidad
        total = max(bruto, s["precio_minimo"])
        detalle = f"{cantidad:g} x {_soles(s['precio_unitario'])} = {_soles(bruto)}"
        if bruto < s["precio_minimo"]:
            detalle += f" -> se aplica el mínimo del servicio ({_soles(s['precio_minimo'])})"

    igv = total * 0.18
    return (
        f"Cotización referencial de {s['nombre']} ({cod}):\n"
        f"- Cálculo: {detalle}\n"
        f"- Subtotal: {_soles(total)}\n"
        f"- IGV (18 %): {_soles(igv)}\n"
        f"- Total con IGV: {_soles(total + igv)}\n"
        f"- Plazo: {s['plazo']}\n"
        "Condición de pago: 50 % de anticipo y 50 % contra entrega. La cotización formal se emite tras la visita técnica."
    )


@tool
def calcular_concreto(
    largo_m: float,
    ancho_m: float,
    espesor_m: float,
    resistencia_fc: int = 210,
    cantidad_elementos: int = 1,
    desperdicio_pct: float = 5.0,
) -> str:
    """Calcula el volumen de concreto y los materiales necesarios (cemento, arena,
    piedra y agua) para un elemento rectangular: losa, columna, viga, zapata, falso piso.

    Args:
        largo_m: largo del elemento en metros.
        ancho_m: ancho del elemento en metros.
        espesor_m: espesor o altura del elemento en metros.
        resistencia_fc: resistencia del concreto f'c en kg/cm2: 175, 210 o 280.
        cantidad_elementos: cuántos elementos iguales se vaciarán.
        desperdicio_pct: porcentaje de desperdicio a sumar (por defecto 5).
    """
    if min(largo_m, ancho_m, espesor_m) <= 0 or cantidad_elementos < 1:
        return "Las dimensiones y la cantidad deben ser mayores que cero."
    if resistencia_fc not in data.DOSIFICACION_CONCRETO:
        return f"Resistencia no disponible. Usa una de: {sorted(data.DOSIFICACION_CONCRETO)} kg/cm2."
    if not 0 <= desperdicio_pct <= 30:
        return "El desperdicio debe estar entre 0 y 30 %."

    neto = largo_m * ancho_m * espesor_m * cantidad_elementos
    total = neto * (1 + desperdicio_pct / 100)
    d = data.DOSIFICACION_CONCRETO[resistencia_fc]
    return (
        f"Cálculo de concreto f'c = {resistencia_fc} kg/cm2 ({data.USO_CONCRETO[resistencia_fc]}):\n"
        f"- Volumen neto: {largo_m:g} x {ancho_m:g} x {espesor_m:g} x {cantidad_elementos} = {neto:.2f} m³\n"
        f"- Volumen con {desperdicio_pct:g} % de desperdicio: {total:.2f} m³\n"
        f"- Cemento: {math.ceil(d['cemento_bolsas'] * total)} bolsas de 42.5 kg\n"
        f"- Arena gruesa: {d['arena_m3'] * total:.2f} m³\n"
        f"- Piedra chancada: {d['piedra_m3'] * total:.2f} m³\n"
        f"- Agua: {d['agua_litros'] * total:,.0f} litros\n"
        "Valores referenciales de dosificación; el diseño de mezcla final lo define el ingeniero responsable."
    )


@tool
def estimar_costo_construccion(area_m2: float, calidad: str = "estandar", region: str = "lima") -> str:
    """Estima el costo referencial de construir una vivienda nueva (sin terreno ni
    mobiliario), con rango de variación y plazo aproximado de obra.

    Args:
        area_m2: área total a construir en m2 (suma de todos los pisos).
        calidad: nivel de acabados: "economico", "estandar" o "premium".
        region: "lima", "costa" (fuera de Lima), "sierra" o "selva".
    """
    cal, reg = _norm(calidad), _norm(region)
    if cal not in data.COSTO_M2:
        return f"Calidad inválida. Usa: {', '.join(data.COSTO_M2)}."
    if reg not in data.FACTOR_REGION:
        return f"Región inválida. Usa: {', '.join(data.FACTOR_REGION)}."
    if area_m2 <= 0:
        return "El área debe ser mayor que cero."

    m2 = data.COSTO_M2[cal] * data.FACTOR_REGION[reg]
    central = m2 * area_m2
    bajo, alto = central * (1 - data.RANGO_COSTO), central * (1 + data.RANGO_COSTO)
    plazo = next(t for tope, t in data.PLAZOS_OBRA if area_m2 <= tope)
    return (
        f"Estimación referencial para {area_m2:g} m² (calidad {cal}, región {reg}):\n"
        f"- Costo por m²: {_soles(m2)}\n"
        f"- Costo estimado: {_soles(central)}\n"
        f"- Rango probable (±{int(data.RANGO_COSTO * 100)} %): {_soles(bajo)} a {_soles(alto)}\n"
        f"- Plazo aproximado de obra: {plazo}\n"
        "No incluye terreno, mobiliario, licencias ni impuestos. Es una referencia previa al presupuesto detallado."
    )


# ====================================================================== ACCIÓN
@tool
def agendar_visita_tecnica(
    nombre: str, contacto: str, fecha: str, hora: str, distrito: str, servicio_interes: str
) -> str:
    """Agenda una visita técnica inicial (gratuita en Lima Metropolitana y Callao).
    Úsala SOLO cuando el cliente ya confirmó fecha, hora y entregó todos los datos.

    Args:
        nombre: nombre completo del cliente.
        contacto: teléfono o correo del cliente.
        fecha: fecha AAAA-MM-DD.
        hora: hora HH:MM en formato de 24 horas, debe ser un turno libre.
        distrito: distrito o dirección del terreno/obra.
        servicio_interes: servicio que motiva la visita (por ejemplo "diseño estructural").
    """
    if not nombre.strip() or not contacto.strip() or not distrito.strip():
        return "Faltan datos: se necesitan nombre, contacto y distrito del terreno."
    if not (re.search(r"@", contacto) or len(re.sub(r"\D", "", contacto)) >= 7):
        return "El contacto debe ser un correo o un teléfono válido."
    try:
        f = _parse_fecha(fecha)
        datetime.strptime(hora.strip(), "%H:%M")
    except ValueError:
        return "Formato inválido: usa fecha AAAA-MM-DD y hora HH:MM."
    hora = hora.strip()
    if hora not in _turnos_libres(f):
        return (
            f"El turno {fecha} {hora} no está disponible. "
            "Consulta la disponibilidad de esa fecha y ofrece otro horario."
        )

    codigo = "VT-" + f.strftime("%Y%m%d") + "-" + hashlib.md5(f"{nombre}{contacto}{fecha}{hora}".encode()).hexdigest()[:4].upper()
    registro = {
        "codigo": codigo,
        "nombre": nombre.strip(),
        "contacto": contacto.strip(),
        "fecha": fecha,
        "hora": hora,
        "distrito": distrito.strip(),
        "servicio": servicio_interes.strip(),
        "creado": ahora().isoformat(timespec="seconds"),
    }

    # Si se configura WEBHOOK_URL (n8n, Make, Google Apps Script...) la reserva se envía allí.
    webhook = os.environ.get("WEBHOOK_URL")
    estado_envio = "registrada en el sistema de la empresa"
    if webhook:
        try:
            req = urllib.request.Request(
                webhook,
                data=json.dumps(registro).encode(),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            urllib.request.urlopen(req, timeout=8).read()
        except Exception:
            estado_envio = "guardada, pero hubo un problema notificando al equipo; nos pondremos en contacto"

    dia = data.DIAS_ES[f.weekday()]
    return (
        f"Visita técnica confirmada ({estado_envio}).\n"
        f"- Código: {codigo}\n- Cliente: {registro['nombre']}\n- Cuándo: {dia} {fecha} a las {hora}\n"
        f"- Lugar: {registro['distrito']}\n- Servicio: {registro['servicio']}\n"
        "Reprogramación gratuita con 24 horas de anticipación."
    )


TOOLS = [
    consultar_servicios,
    consultar_disponibilidad_visitas,
    cotizar_servicio,
    calcular_concreto,
    estimar_costo_construccion,
    agendar_visita_tecnica,
    buscar_en_documentos,
]
