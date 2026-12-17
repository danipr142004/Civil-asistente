"""Genera docs/Catalogo_Andes_Civil.pdf (el documento que alimenta el RAG).

    python scripts/generate_pdf.py

Los precios y datos salen de andes_agent/data.py para que el PDF y las herramientas coincidan.
También escribe data/paginas_capitulos.json (página -> capítulo) que usa la ingesta.
"""
import json
import sys
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (BaseDocTemplate, Frame, KeepTogether, NextPageTemplate, PageBreak,
                                PageTemplate, Paragraph, Spacer, Table, TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from andes_agent import data as D  # noqa: E402

SALIDA = RAIZ / "docs" / "Catalogo_Andes_Civil.pdf"
MAPA = RAIZ / "data" / "paginas_capitulos.json"

NAVY, AMBER, GRIS, CLARO = colors.HexColor("#1b2a3a"), colors.HexColor("#f2a900"), colors.HexColor("#5b6670"), colors.HexColor("#eef1f4")

ss = getSampleStyleSheet()
E = {
    "p": ParagraphStyle("p", parent=ss["BodyText"], fontName="Helvetica", fontSize=10.5, leading=15.5,
                        alignment=TA_JUSTIFY, spaceAfter=8, textColor=colors.HexColor("#222222")),
    "h1": ParagraphStyle("h1", parent=ss["Heading1"], fontName="Helvetica-Bold", fontSize=21, leading=25,
                         textColor=NAVY, spaceBefore=0, spaceAfter=14),
    "h2": ParagraphStyle("h2", parent=ss["Heading2"], fontName="Helvetica-Bold", fontSize=13.5, leading=17,
                         textColor=NAVY, spaceBefore=12, spaceAfter=6),
    "li": ParagraphStyle("li", parent=ss["BodyText"], fontName="Helvetica", fontSize=10.5, leading=15,
                         leftIndent=16, bulletIndent=4, spaceAfter=3),
    "c": ParagraphStyle("c", parent=ss["BodyText"], fontName="Helvetica", fontSize=9.2, leading=12),
    "ch": ParagraphStyle("ch", parent=ss["BodyText"], fontName="Helvetica-Bold", fontSize=9.2, leading=12, textColor=colors.white),
    "q": ParagraphStyle("q", parent=ss["BodyText"], fontName="Helvetica-Bold", fontSize=10.5, leading=14.5,
                        textColor=NAVY, spaceBefore=6, spaceAfter=2),
    "toc": ParagraphStyle("toc", fontName="Helvetica", fontSize=11, leading=20, leftIndent=0),
}


def P(t): return Paragraph(t, E["p"])
def H1(t): return Paragraph(t, E["h1"])
def H2(t): return Paragraph(t, E["h2"])
def UL(items): return [Paragraph(i, E["li"], bulletText="\u2022") for i in items]
def money(x): return f"S/ {x:,.2f}"


def TABLA(filas, anchos, zebra=True):
    cab = [Paragraph(c, E["ch"]) for c in filas[0]]
    cuerpo = [[Paragraph(str(c), E["c"]) for c in f] for f in filas[1:]]
    t = Table([cab] + cuerpo, colWidths=[a * cm for a in anchos], repeatRows=1)
    est = [("BACKGROUND", (0, 0), (-1, 0), NAVY), ("VALIGN", (0, 0), (-1, -1), "TOP"),
           ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#c8ced4")),
           ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]
    if zebra:
        est += [("BACKGROUND", (0, i), (-1, i), CLARO) for i in range(2, len(filas), 2)]
    t.setStyle(TableStyle(est))
    return [t, Spacer(1, 10)]


class Doc(BaseDocTemplate):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.capitulos = []  # (pagina, titulo)

    def afterFlowable(self, f):
        if isinstance(f, Paragraph) and f.style.name == "h1":
            txt = f.getPlainText()
            self.capitulos.append((self.page, txt))
            self.notify("TOCEntry", (0, txt, self.page))


def portada(c, doc):
    w, h = A4
    c.setFillColor(NAVY); c.rect(0, 0, w, h, fill=1, stroke=0)
    c.setStrokeColor(colors.HexColor("#2c4056")); c.setLineWidth(0.5)
    for x in range(0, int(w), 28): c.line(x, 0, x, h)
    for y in range(0, int(h), 28): c.line(0, y, w, y)
    c.setFillColor(AMBER); c.rect(2 * cm, h - 9.2 * cm, 1.2 * cm, 0.35 * cm, fill=1, stroke=0)
    c.setFillColor(colors.white); c.setFont("Helvetica-Bold", 34)
    c.drawString(2 * cm, h - 11 * cm, "Andes Civil")
    c.drawString(2 * cm, h - 12.4 * cm, "Ingeniería")
    c.setFont("Helvetica", 15)
    c.drawString(2 * cm, h - 14.2 * cm, "Catálogo de servicios, tarifas y políticas de atención")
    c.setFillColor(AMBER); c.setFont("Helvetica-Bold", 11)
    c.drawString(2 * cm, 4.2 * cm, "Edición diciembre 2026  \u00b7  Lima, Perú")
    c.setFillColor(colors.HexColor("#b8c2cc")); c.setFont("Helvetica", 8.5)
    c.drawString(2 * cm, 3.4 * cm, "Empresa y datos FICTICIOS creados para un proyecto académico de agentes de IA.")


def pagina(c, doc):
    w, h = A4
    c.setStrokeColor(AMBER); c.setLineWidth(2); c.line(2 * cm, h - 1.5 * cm, 4.5 * cm, h - 1.5 * cm)
    c.setFont("Helvetica", 8.5); c.setFillColor(GRIS)
    c.drawString(2 * cm, h - 1.2 * cm, "Andes Civil Ingeniería S.A.C.")
    c.drawRightString(w - 2 * cm, 1.2 * cm, f"Página {doc.page}")
    c.drawString(2 * cm, 1.2 * cm, "Catálogo de servicios, tarifas y políticas de atención")


# ===================================================================== CONTENIDO
def contenido():
    s = []
    # ---------------------------------------------------------------- Índice
    s += [Paragraph("Contenido", ParagraphStyle("h1_indice", parent=E["h1"])), Spacer(1, 6)]
    toc = TableOfContents()
    toc.levelStyles = [E["toc"]]
    s += [toc, PageBreak()]

    # -------------------------------------------------------- 1. Quiénes somos
    s += [H1("1. Quiénes somos")]
    s += [P("Andes Civil Ingeniería S.A.C. es una consultora peruana de ingeniería civil con sede en San Isidro, Lima. "
            "Acompañamos a familias, constructores, inmobiliarias pequeñas y entidades privadas desde la primera idea "
            "del proyecto hasta la entrega de la obra terminada. Nuestro trabajo consiste en transformar un terreno y "
            "un deseo en una edificación segura, económica y construida conforme a las normas vigentes."),
          P("Fundada en 2012, hemos participado en más de 450 proyectos de vivienda unifamiliar, edificios multifamiliares "
            "de hasta ocho pisos, locales comerciales, almacenes y ampliaciones. Nuestro equipo está formado por "
            "ingenieros civiles colegiados, un topógrafo, técnicos de laboratorio, proyectistas CAD y un área "
            "administrativa que atiende a los clientes de lunes a sábado.")]
    s += [H2("1.1 Misión"),
          P("Brindar soluciones de ingeniería civil confiables y comprensibles, de modo que cada cliente tome decisiones "
            "informadas sobre su terreno y su obra, y construya con seguridad estructural y cuidado del presupuesto.")]
    s += [H2("1.2 Visión"),
          P("Ser la consultora de ingeniería civil de referencia para la vivienda formal en el Perú, reconocida por la "
            "calidad técnica de sus proyectos, por el trato transparente y por la reducción de errores constructivos "
            "en las viviendas de autoconstrucción asistida.")]
    s += [H2("1.3 Valores")]
    s += UL(["<b>Seguridad primero:</b> ningún ahorro justifica comprometer la estabilidad de una edificación.",
             "<b>Transparencia:</b> precios, plazos y alcances se explican por escrito antes de iniciar cualquier trabajo.",
             "<b>Rigor normativo:</b> aplicamos el Reglamento Nacional de Edificaciones (RNE) en todos los diseños.",
             "<b>Cercanía:</b> hablamos con lenguaje claro y respondemos las consultas en un máximo de un día hábil.",
             "<b>Responsabilidad:</b> respaldamos nuestros diseños con una garantía de doce meses."])
    s += [H2("1.4 Nuestro equipo")]
    s += TABLA([["Área", "Perfil", "Responsabilidad"],
                ["Dirección técnica", "Ingeniero civil colegiado, maestría en estructuras", "Revisión final y firma de planos y memorias"],
                ["Estructuras", "Cuatro ingenieros civiles colegiados", "Modelado, cálculo y diseño estructural"],
                ["Geotecnia", "Ingeniero geotécnico y técnicos de laboratorio", "Estudios de suelos y recomendaciones de cimentación"],
                ["Topografía", "Topógrafo y dos asistentes", "Levantamientos con estación total y GPS"],
                ["Supervisión", "Tres ingenieros residentes y supervisores", "Control de calidad y avance de obra"],
                ["Proyectos CAD y BIM", "Cinco proyectistas", "Elaboración de planos y metrados"],
                ["Atención al cliente", "Dos asesores administrativos", "Visitas, cotizaciones, contratos y facturación"]],
               [3.6, 6.2, 7.2])
    s += [H2("1.5 Cobertura geográfica"),
          P("Atendemos directamente en Lima Metropolitana y Callao. Para otras provincias del Perú trabajamos con "
            "desplazamiento del equipo técnico; en esos casos se cobra la movilidad y los viáticos según el destino, "
            "valores que se informan en la cotización antes de confirmar el servicio. Los servicios de gabinete "
            "(diseño, metrados, presupuestos) pueden realizarse de manera remota para cualquier ciudad.")]
    s += [PageBreak()]

    # ------------------------------------------------------- 2. Servicios
    s += [H1("2. Catálogo de servicios")]
    s += [P("Esta sección describe los ocho servicios que ofrece Andes Civil Ingeniería. Las tarifas indicadas son "
            "precios base en soles peruanos (S/) y <b>no incluyen IGV</b> (18 %). La cotización definitiva se emite "
            "después de la visita técnica, porque factores como el tipo de suelo, la forma del terreno y la "
            "complejidad del proyecto pueden modificar el alcance.")]
    s += TABLA([["Código", "Servicio", "Tarifa base", "Plazo"]] +
               [[x["codigo"], x["nombre"],
                 money(x["precio_unitario"]) + " / " + x["unidad"] +
                 (f" (mín. {money(x['precio_minimo'])})" if x["precio_minimo"] != x["precio_unitario"] else ""),
                 x["plazo"]] for x in D.SERVICIOS],
               [2.2, 5.6, 5.8, 3.4])

    detalles = {
        "DIS-EST": [
            "El diseño estructural define cómo se sostendrá la edificación frente a su propio peso, a las personas y "
            "mobiliario, y sobre todo frente a los sismos, que en el Perú son la principal amenaza. Trabajamos con "
            "modelos en computadora que verifican el comportamiento de la estructura según las normas E.020 (Cargas), "
            "E.030 (Diseño sismorresistente), E.050 (Suelos y cimentaciones), E.060 (Concreto armado) y E.070 (Albañilería).",
            "El cliente recibe el juego completo de planos estructurales y una memoria de cálculo firmada por ingeniero "
            "colegiado, documentos exigidos por la municipalidad para obtener la licencia de edificación. Se incluyen "
            "<b>dos rondas de ajustes</b> sin costo adicional; las rondas extra se cobran a S/ 120 por hora de trabajo."],
        "EMS": [
            "El estudio de mecánica de suelos revela qué tan resistente es el terreno donde se construirá. Se excavan "
            "calicatas (pozos de exploración) de hasta 3 metros de profundidad, se extraen muestras y se ensayan en "
            "laboratorio para conocer su clasificación, humedad, densidad y capacidad portante.",
            "Con esos resultados se recomienda el tipo y la profundidad de la cimentación y se advierte si existen suelos "
            "agresivos para el concreto, rellenos sanitarios o niveles freáticos altos. La norma E.050 exige este "
            "estudio para edificaciones de más de tres pisos o con área techada superior a 500 m²; para viviendas "
            "menores lo recomendamos igualmente, porque evita sobrecostos y fallas de cimentación."],
        "TOP": [
            "El levantamiento topográfico mide con estación total la forma, los linderos y los desniveles del lote. "
            "Es la base para ubicar correctamente la edificación, calcular movimientos de tierra y evitar conflictos "
            "con los vecinos. El plano se entrega georreferenciado y con cuadro de coordenadas UTM.",
            "El precio base cubre lotes de hasta 300 m². Por cada metro cuadrado adicional se cobra S/ 1.50. "
            "Si el terreno tiene pendientes pronunciadas, vegetación densa o difícil acceso, el plazo puede ampliarse un día."],
        "MET-PPTO": [
            "El metrado cuantifica cada partida de la obra (excavación, concreto, acero, ladrillo, tarrajeo, "
            "instalaciones, acabados) y el presupuesto asigna un costo unitario a cada una. Es la herramienta "
            "para saber cuánto dinero se necesita, comparar ofertas de constructores y controlar gastos durante la obra.",
            "El cronograma valorizado muestra cuánto se gastará mes a mes, de modo que el cliente pueda planificar "
            "sus desembolsos o los de su entidad financiera."],
        "EXP-TEC": [
            "El expediente técnico es el documento integral que permite construir una obra sin improvisaciones y, en "
            "el caso de obras con financiamiento público o bancario, es un requisito para su aprobación. Reúne "
            "memoria descriptiva, especificaciones técnicas, planos de todas las especialidades, metrados, presupuesto, "
            "análisis de precios unitarios, cronograma y plan de seguridad conforme a la norma G.050.",
            "El expediente se entrega en versión digital y en dos juegos impresos firmados."],
        "SUP-OBRA": [
            "La supervisión verifica que la obra se construya como indican los planos. Un ingeniero supervisor visita "
            "la obra <b>dos veces por semana</b>, revisa el armado de acero antes de cada vaciado, controla la "
            "calidad del concreto con probetas, valida valorizaciones y emite informes quincenales con fotografías.",
            "El servicio se contrata por mes. El mínimo de contratación es de dos meses y el pago de cada mes se "
            "realiza por adelantado. Si el cliente requiere visitas adicionales, cada una se cobra a S/ 450."],
        "EVA-EST": [
            "Está dirigido a propietarios de viviendas con grietas, humedad estructural, asentamientos o que desean "
            "ampliar un piso. El ingeniero inspecciona la edificación, mide fisuras, verifica la calidad del concreto "
            "con ensayos de esclerometría cuando es necesario y determina si la estructura es segura o requiere reparación o reforzamiento.",
            "El informe incluye recomendaciones priorizadas por urgencia. Si se detecta un riesgo inminente para las "
            "personas, el ingeniero lo comunica de inmediato y recomienda desalojar la zona afectada."],
        "LIC-EDI": [
            "Gestionamos el trámite de licencia de edificación y de conformidad de obra ante la municipalidad "
            "correspondiente, según la modalidad que corresponda al proyecto, de acuerdo con la normativa de "
            "edificaciones vigente. Armamos el expediente, lo presentamos, hacemos seguimiento semanal y levantamos "
            "las observaciones que formulen los revisores.",
            "No garantizamos el plazo municipal, que depende de cada entidad. Las tasas y derechos de revisión los "
            "paga el propietario directamente a la municipalidad."],
    }
    for x in D.SERVICIOS:
        bloque = [H2(f"2.{D.SERVICIOS.index(x) + 1} {x['nombre']} ({x['codigo']})")]
        bloque += [P(t) for t in detalles[x["codigo"]]]
        bloque += [P("<b>Qué incluye:</b> " + x["descripcion"])]
        bloque += UL([f"<b>Tarifa base:</b> {money(x['precio_unitario'])} por {x['unidad']}"
                      + (f"; mínimo {money(x['precio_minimo'])}" if x["precio_minimo"] != x["precio_unitario"] else ""),
                      f"<b>Plazo:</b> {x['plazo']}",
                      "<b>Entregables:</b> " + "; ".join(x["entregables"]),
                      "<b>Requisitos:</b> " + "; ".join(x["requisitos"])]
                     + ([f"<b>Nota:</b> {x['nota']}"] if x.get("nota") else []))
        s += [KeepTogether(bloque)]
    s += [PageBreak()]

    # --------------------------------------------------- 3. Proceso de trabajo
    s += [H1("3. Cómo trabajamos: el proceso en seis etapas")]
    s += [P("Todos los proyectos siguen el mismo recorrido para que el cliente sepa en qué etapa se encuentra y qué "
            "se espera de él. Los plazos de cada servicio se cuentan desde que se cumplen las condiciones de inicio "
            "indicadas en la etapa 3.")]
    etapas = [
        ("Etapa 1. Consulta inicial",
         "El cliente nos escribe, llama o conversa con el asistente virtual. Se le explican los servicios que necesita "
         "y se le entrega una estimación referencial. Esta etapa es gratuita y no genera compromiso."),
        ("Etapa 2. Visita técnica",
         "Un ingeniero visita el terreno o la edificación durante aproximadamente una hora, toma medidas, revisa el entorno y "
         "conversa con el cliente sobre el programa de necesidades. <b>La primera visita es gratuita en Lima "
         "Metropolitana y Callao.</b> Fuera de esa zona se cobra la movilidad."),
        ("Etapa 3. Cotización y contrato",
         "Con la información de la visita se emite una cotización formal con alcance, plazo y precio, válida por 15 "
         "días calendario. Al aceptarla se firma un contrato de servicios y se paga el anticipo del 50 %. El plazo "
         "comienza a contarse desde el día hábil siguiente a que se reciban el anticipo y los documentos requeridos."),
        ("Etapa 4. Desarrollo",
         "El equipo técnico ejecuta el trabajo. El cliente recibe un avance a la mitad del plazo y puede formular "
         "observaciones, que se incorporan dentro de las dos rondas de ajustes incluidas."),
        ("Etapa 5. Entrega y pago final",
         "Se entregan los documentos finales firmados, en formato digital y, si se acordó, impresos. El 50 % restante se "
         "cancela contra entrega. Los archivos editables (DWG) se entregan una vez cancelado el saldo."),
        ("Etapa 6. Postventa y garantía",
         "Durante doce meses atendemos sin costo cualquier corrección derivada de errores u omisiones propios. "
         "Después de la entrega realizamos una llamada de seguimiento para evaluar la satisfacción del cliente."),
    ]
    for t, d in etapas:
        s += [KeepTogether([H2(t), P(d)])]
    s += [H2("3.1 Documentos que suele pedir el equipo"),
          P("Según el servicio, pediremos algunos de los siguientes documentos. Si no los tienes todos, no te preocupes: "
            "podemos orientarte para conseguirlos.")]
    s += UL(["Copia del título de propiedad, minuta o partida registral del terreno.",
             "Certificado de parámetros urbanísticos y edificatorios del lote.",
             "Planos de arquitectura en versión final (para diseño estructural y presupuesto).",
             "Fotografías del terreno o de la edificación existente.",
             "Documento de identidad del propietario o representante legal y, si es una empresa, vigencia de poder.",
             "Planos existentes de la edificación, si se trata de una evaluación o ampliación."])
    s += [PageBreak()]

    # ------------------------------------------------------ 4. Tarifas y pagos
    s += [H1("4. Tarifas, formas de pago y facturación")]
    s += [P("Los precios de este catálogo están expresados en soles, no incluyen IGV y tienen vigencia hasta el 30 de "
            "junio de 2027, salvo que se informe lo contrario. Si la cotización formal se emite en una fecha posterior, se "
            "aplicará la tarifa vigente en ese momento.")]
    s += [H2("4.1 Tabla de tarifas base")]
    s += TABLA([["Servicio", "Tarifa base (sin IGV)", "Mínimo"]] +
               [[x["nombre"], f"{money(x['precio_unitario'])} / {x['unidad']}",
                 money(x["precio_minimo"])] for x in D.SERVICIOS], [7.4, 6.2, 3.4])
    s += [H2("4.2 Ejemplos de cálculo"),
          P("<b>Ejemplo 1 - Diseño estructural de una casa de 120 m².</b> 120 m² x S/ 18 = S/ 2,160. Como el monto "
            "es menor al mínimo del servicio (S/ 2,500), se cobra S/ 2,500 más IGV (S/ 450), es decir S/ 2,950."),
          P("<b>Ejemplo 2 - Diseño estructural de un edificio de 400 m².</b> 400 m² x S/ 18 = S/ 7,200 más IGV "
            "(S/ 1,296), es decir S/ 8,496."),
          P("<b>Ejemplo 3 - Estudio de suelos con 5 calicatas.</b> Estudio base con 3 calicatas S/ 2,800 más dos calicatas "
            "adicionales a S/ 450 cada una (S/ 900) = S/ 3,700 más IGV (S/ 666), es decir S/ 4,366."),
          P("<b>Ejemplo 4 - Supervisión de una obra de cuatro meses.</b> 4 meses x S/ 3,500 = S/ 14,000 más IGV "
            "(S/ 2,520), es decir S/ 16,520, pagados mes a mes por adelantado.")]
    s += [H2("4.3 Condiciones de pago")]
    s += UL(["<b>Servicios de gabinete y estudios:</b> 50 % de anticipo al firmar el contrato y 50 % contra entrega de los documentos finales.",
             "<b>Supervisión de obra:</b> pago mensual por adelantado, los primeros cinco días hábiles de cada mes.",
             "<b>Asesoría para licencia:</b> 60 % al iniciar y 40 % al presentar el expediente ante la municipalidad.",
             "<b>Medios de pago:</b> transferencia bancaria, depósito en cuenta, Yape o Plin (hasta S/ 2,000 por operación) y tarjeta de crédito con un recargo del 3.5 %.",
             "<b>Mora:</b> los pagos atrasados más de diez días calendario suspenden el servicio hasta regularizar la deuda."])
    s += [H2("4.4 Descuentos"),
          P("Ofrecemos descuentos sobre la tarifa base cuando se contratan servicios en conjunto: <b>5 %</b> al contratar "
            "dos servicios en el mismo proyecto y <b>10 %</b> al contratar tres o más. También aplicamos un <b>8 %</b> "
            "para clientes que recomiendan un proyecto nuevo y lo concretan. Los descuentos no son acumulables entre sí y "
            "no se aplican sobre el servicio de supervisión.")]
    s += [H2("4.5 Facturación"),
          P("Emitimos factura electrónica o boleta electrónica según el cliente lo solicite, dentro de los dos días hábiles "
            "posteriores a cada pago. Para recibir factura se necesita el RUC y la razón social. Los comprobantes se "
            "envían al correo indicado en el contrato.")]
    s += [H2("4.6 Costos no incluidos"),
          P("Las tarifas de este catálogo no cubren: tasas y derechos municipales, impresiones adicionales a los dos juegos "
            "incluidos, copias legalizadas, pruebas de laboratorio no contempladas en el alcance, movilidad fuera de Lima "
            "Metropolitana y Callao, ni honorarios de otras especialidades como arquitectura, instalaciones sanitarias o eléctricas.")]
    s += [PageBreak()]

    # ------------------------------------------- 5. Referencias de costos y obra
    s += [H1("5. Referencias de costos, plazos y materiales")]
    s += [P("Para ayudar al cliente a tomar decisiones antes de iniciar el proyecto, publicamos referencias de costos de "
            "construcción de vivienda y de consumo de materiales. Son valores <b>referenciales</b>: el presupuesto "
            "detallado, elaborado con planos definitivos y precios de mercado del día, puede variar.")]
    s += [H2("5.1 Costo referencial de construcción por metro cuadrado")]
    s += TABLA([["Nivel de acabados", "Costo por m² en Lima", "Qué incluye"],
                ["Económico", money(D.COSTO_M2["economico"]), "Estructura de concreto y albañilería, tarrajeo y pintura simple, pisos de cemento pulido o cerámico básico, instalaciones básicas."],
                ["Estándar", money(D.COSTO_M2["estandar"]), "Acabados de gama media: porcelanato, carpintería de madera, ventanas de aluminio, sanitarios de calidad media."],
                ["Premium", money(D.COSTO_M2["premium"]), "Acabados superiores, cocina equipada, carpintería fina, domótica básica y mayor área de vidrio."]],
               [3.4, 3.6, 10.0])
    s += [P("El costo incluye estructura, arquitectura, instalaciones y acabados de una vivienda nueva. No incluye terreno, "
            "mobiliario, licencias, impuestos ni obras exteriores especiales como piscinas o muros de contención de gran altura.")]
    s += [H2("5.2 Factor por región"),
          P("El costo de construcción cambia según la ubicación por el transporte de materiales y la disponibilidad de mano de obra. "
            "Aplicamos los siguientes factores multiplicadores sobre el costo en Lima:")]
    s += TABLA([["Región", "Factor", "Comentario"],
                ["Lima y Callao", f"{D.FACTOR_REGION['lima']:.2f}", "Referencia base."],
                ["Costa fuera de Lima", f"{D.FACTOR_REGION['costa']:.2f}", "Ciudades como Ica, Trujillo, Chiclayo o Piura."],
                ["Sierra", f"{D.FACTOR_REGION['sierra']:.2f}", "Incluye transporte por carretera de montaña y climas fríos."],
                ["Selva", f"{D.FACTOR_REGION['selva']:.2f}", "Mayor costo logístico y tratamientos por humedad."]],
               [4.4, 2.6, 10.0])
    s += [P("<b>Rango de variación:</b> toda estimación se presenta con un margen de más o menos 10 % respecto del valor central.")]
    s += [H2("5.3 Plazos de obra referenciales")]
    s += TABLA([["Área total construida", "Plazo aproximado de obra"],
                ["Hasta 100 m²", "4 a 6 meses"], ["De 101 a 250 m²", "6 a 9 meses"],
                ["De 251 a 500 m²", "9 a 14 meses"], ["Más de 500 m²", "Más de 14 meses, según cronograma del proyecto"]],
               [7.0, 10.0])
    s += [H2("5.4 Dosificación referencial del concreto por metro cúbico"),
          P("La tabla siguiente muestra los materiales aproximados para preparar un metro cúbico de concreto según su resistencia "
            "a la compresión (f'c, medida en kilogramos por centímetro cuadrado). El cemento se cuenta en bolsas de 42.5 kg.")]
    s += TABLA([["f'c", "Cemento", "Arena gruesa", "Piedra chancada", "Agua", "Uso típico"]] +
               [[str(fc), f"{v['cemento_bolsas']:.2f} bolsas", f"{v['arena_m3']:.2f} m³", f"{v['piedra_m3']:.2f} m³",
                 f"{v['agua_litros']} litros", D.USO_CONCRETO[fc]] for fc, v in D.DOSIFICACION_CONCRETO.items()],
               [1.5, 2.5, 2.4, 2.7, 2.1, 5.8])
    s += [P("Siempre se agrega un <b>5 % de desperdicio</b> al volumen calculado para cubrir pérdidas por derrames, "
            "irregularidades del encofrado y exceso de espesor. El diseño de mezcla definitivo debe ser validado por el "
            "ingeniero responsable y verificado en obra con probetas a los 7 y 28 días.")]
    s += [H2("5.5 Recomendaciones para ahorrar sin perder seguridad")]
    s += UL(["Contratar el estudio de suelos antes de diseñar: una cimentación bien dimensionada evita sobredimensionar el acero.",
             "Definir la arquitectura completa antes de calcular la estructura; los cambios posteriores generan retrabajos costosos.",
             "Comprar el acero y el cemento por etapas de obra, comparando al menos tres proveedores.",
             "No reducir secciones de columnas ni cantidad de estribos: es el ahorro más peligroso.",
             "Supervisar el vaciado de concreto y el armado de acero; los errores en esas actividades son difíciles de corregir después."])
    s += [PageBreak()]

    # -------------------------------------------------------- 6. Normativa
    s += [H1("6. Marco normativo y criterios técnicos")]
    s += [P("Todos los diseños de Andes Civil Ingeniería se elaboran siguiendo el Reglamento Nacional de Edificaciones (RNE), "
            "norma que regula las condiciones mínimas de seguridad y habitabilidad de las construcciones en el país. "
            "A continuación se resumen las normas técnicas que con más frecuencia aplicamos.")]
    s += TABLA([["Norma", "Tema", "Qué regula"],
                ["E.020", "Cargas", "Pesos de materiales, sobrecargas de uso, cargas de viento y de nieve."],
                ["E.030", "Diseño sismorresistente", "Zonificación sísmica del Perú, tipos de suelo, fuerzas sísmicas y límites de desplazamiento."],
                ["E.050", "Suelos y cimentaciones", "Estudios geotécnicos, capacidad portante, tipos de cimentación y asentamientos admisibles."],
                ["E.060", "Concreto armado", "Diseño de elementos de concreto: vigas, columnas, losas, zapatas y muros."],
                ["E.070", "Albañilería", "Diseño de muros de ladrillo, densidad mínima de muros y confinamiento."],
                ["E.090", "Estructuras metálicas", "Diseño y conexiones de estructuras de acero."],
                ["G.050", "Seguridad durante la construcción", "Medidas de seguridad en obra, equipos de protección y planes de seguridad."]],
               [2.0, 4.6, 10.4])
    s += [H2("6.1 El sismo como criterio principal"),
          P("El Perú se ubica en el Cinturón de Fuego del Pacífico, una de las zonas sísmicas más activas del mundo. La norma E.030 "
            "divide el territorio en cuatro zonas sísmicas, siendo la zona 4 la de mayor peligro, que incluye toda la costa. "
            "Un buen diseño sismorresistente no pretende que la edificación no sufra daños en un sismo severo, sino que "
            "no colapse, de modo que las personas puedan evacuar con seguridad."),
          P("Para lograrlo se cuidan tres aspectos: <b>rigidez</b> suficiente en ambas direcciones, mediante muros de "
            "concreto o albañilería confinada; <b>regularidad</b> en planta y en altura, evitando formas que concentren esfuerzos; "
            "y <b>ductilidad</b>, es decir, la capacidad de deformarse sin romperse gracias a un correcto armado de acero.")]
    s += [H2("6.2 Errores comunes en viviendas de autoconstrucción")]
    s += UL(["Construir sin estudio de suelos ni planos estructurales.",
             "Ampliar pisos adicionales sobre una cimentación que no fue diseñada para soportarlos.",
             "Colocar columnas cortas por ventanas altas que dejan el muro parcialmente libre.",
             "Usar concreto preparado sin control de proporciones ni de agua.",
             "Empalmar el acero de columnas en la zona de mayor esfuerzo.",
             "Dejar muros de albañilería sin columnas de confinamiento ni vigas soleras.",
             "Cortar o picar elementos estructurales para pasar tuberías sin consultar a un ingeniero."])
    s += [H2("6.3 Licencia de edificación y conformidad de obra"),
          P("Toda construcción nueva, ampliación o remodelación importante requiere licencia de edificación emitida por la "
            "municipalidad distrital. La modalidad del trámite depende del tamaño y la complejidad del proyecto. "
            "Construir sin licencia expone al propietario a multas y a la imposibilidad de inscribir la edificación en "
            "Registros Públicos, lo que dificulta vender o hipotecar el inmueble. Al terminar la obra se tramita la "
            "conformidad de obra y la declaratoria de edificación para regularizar la inscripción.")]
    s += [H2("6.4 Ensayos de control de calidad"),
          P("Durante la obra se realizan ensayos que verifican que los materiales cumplan las especificaciones. Los más comunes son: "
            "rotura de probetas de concreto a los 7 y 28 días, ensayo de tracción del acero, prueba de asentamiento (slump) "
            "del concreto fresco, y control de densidad de campo en rellenos compactados. Los resultados quedan "
            "registrados en el cuaderno de obra y en los informes de supervisión.")]
    s += [PageBreak()]

    # --------------------------------------------------- 7. Políticas de atención
    s += [H1("7. Políticas y condiciones de atención")]
    s += [P("Esta sección establece las reglas con las que atendemos a nuestros clientes. Al contratar cualquiera de los "
            "servicios del catálogo, el cliente acepta estas condiciones, que también se incluyen en el contrato de servicios.")]
    s += [H2("7.1 Horario y canales de atención"),
          P(f"Atendemos {D.EMPRESA['horario']}. Los domingos y feriados no hay atención presencial ni visitas técnicas. "
            "Las consultas recibidas fuera de horario se responden el siguiente día hábil, en un plazo máximo de 24 horas. "
            f"Puedes comunicarte por teléfono al {D.EMPRESA['telefono']}, por correo a {D.EMPRESA['correo']} o mediante "
            "el asistente virtual del sitio web, que funciona las 24 horas.")]
    s += [H2("7.2 Visitas técnicas")]
    s += UL(["La <b>primera visita técnica es gratuita</b> dentro de Lima Metropolitana y Callao y dura aproximadamente una hora.",
             "Fuera de esa zona se cobra movilidad y viáticos, informados antes de confirmar la visita.",
             "Las visitas se agendan <b>con al menos 24 horas de anticipación</b>, de lunes a viernes en los turnos de 9:00, 11:00, 15:00 y 17:00, y los sábados a las 9:00 y 11:00.",
             "El cliente o un representante debe estar presente y facilitar el acceso a todo el terreno o edificación.",
             "Cada visita adicional posterior a la primera, solicitada para ampliar la información, cuesta S/ 250 en Lima Metropolitana y Callao.",
             "Si el ingeniero llega y no es posible ingresar o no hay nadie, la visita se considera realizada."])
    s += [H2("7.3 Reprogramación de visitas y entregas"),
          P("El cliente puede reprogramar una visita técnica <b>sin costo si avisa con al menos 24 horas de anticipación</b>. "
            "Si el aviso se da con menos de 24 horas, se cobra un cargo de <b>S/ 80</b> por reprogramación. "
            "Cada visita puede reprogramarse hasta dos veces; después de la segunda reprogramación se considera cancelada. "
            "Si es Andes Civil quien necesita reprogramar por causas de fuerza mayor, como lluvias intensas, paros de transporte "
            "o emergencias, no se cobra ningún cargo y se ofrece un nuevo turno prioritario.")]
    s += [H2("7.4 Cancelación y reembolsos")]
    s += UL(["Si el cliente cancela <b>antes de que se inicie el trabajo</b>, se reembolsa el <b>90 %</b> del anticipo, descontando gastos administrativos.",
             "Una vez iniciado el trabajo técnico (visita realizada con contrato firmado, o inicio de exploración o cálculo), el anticipo <b>no es reembolsable</b>.",
             "En supervisión de obra, el cliente puede cancelar con aviso escrito de quince días calendario; el mes en curso no se reembolsa.",
             "Los reembolsos se realizan por la misma vía de pago en un plazo máximo de diez días hábiles."])
    s += [H2("7.5 Garantía"),
          P("Andes Civil Ingeniería ofrece una <b>garantía de doce meses</b> contados desde la entrega final de los documentos. "
            "Durante ese periodo corregimos sin costo cualquier error u omisión de nuestro trabajo que sea identificado, "
            "siempre que el proyecto se haya construido según los planos entregados. La garantía no cubre cambios solicitados por el "
            "cliente después de la entrega, modificaciones hechas por terceros ni daños derivados de una construcción distinta a lo diseñado.")]
    s += [H2("7.6 Revisiones y cambios de alcance"),
          P("Cada servicio de diseño incluye <b>dos rondas de ajustes</b> sobre el alcance acordado. Las rondas adicionales o los cambios que "
            "alteren el alcance (por ejemplo, agregar un piso al diseño) se cobran a S/ 120 por hora de trabajo o se cotizan como "
            "un adicional. Ningún cambio de alcance se ejecuta sin la aprobación escrita del cliente.")]
    s += [H2("7.7 Confidencialidad y propiedad intelectual"),
          P("La información entregada por el cliente es confidencial y solo se usa para prestar el servicio. Los planos, memorias y "
            "demás documentos son de propiedad del cliente una vez cancelado el 100 % del servicio. Andes Civil conserva el derecho a "
            "mostrar imágenes del proyecto en su portafolio, salvo que el cliente solicite por escrito lo contrario.")]
    s += [H2("7.8 Protección de datos personales"),
          P("Tratamos los datos personales conforme a la Ley de Protección de Datos Personales del Perú. Los datos del asistente virtual "
            "se usan únicamente para atender la consulta y agendar visitas. No vendemos ni compartimos datos con terceros, "
            "salvo obligación legal. El cliente puede solicitar el acceso, la corrección o la eliminación de sus datos escribiendo a "
            f"{D.EMPRESA['correo']}.")]
    s += [H2("7.9 Reclamos y sugerencias"),
          P("Si un cliente no está conforme con el servicio, puede presentar un reclamo por correo o por escrito en nuestra oficina. "
            "Acusamos recibo dentro de las 48 horas y damos una respuesta formal en un máximo de <b>quince días hábiles</b>. "
            "Cada reclamo recibe un número de seguimiento. Si el reclamo se resuelve a favor del cliente, se corrige el trabajo o se "
            "compensa económicamente según corresponda.")]
    s += [H2("7.10 Limitaciones del asistente virtual"),
          P("El asistente virtual del sitio web ofrece información general, cálculos referenciales y agenda de visitas. "
            "<b>No reemplaza el criterio de un ingeniero colegiado</b>: no emite diseños, dictámenes de seguridad ni cotizaciones "
            "formales. Las cifras que entrega son orientativas y la cotización definitiva se emite después de la visita técnica.")]
    s += [PageBreak()]

    # ------------------------------------------------------------------ 8. FAQ
    s += [H1("8. Preguntas frecuentes")]
    faqs = [
        ("¿Cuánto cuesta el diseño estructural de una casa de 120 m²?",
         "La tarifa es de S/ 18 por m², con un mínimo de S/ 2,500. Para 120 m² el cálculo da S/ 2,160, por lo que se aplica el mínimo: S/ 2,500 más IGV."),
        ("¿Es obligatorio hacer un estudio de suelos?",
         "La norma E.050 lo exige para edificaciones de más de tres pisos o con más de 500 m² techados. Para viviendas pequeñas no siempre es obligatorio, pero lo recomendamos porque define la cimentación correcta y evita gastos mayores."),
        ("¿Cuánto demora el estudio de mecánica de suelos?",
         "Entre 10 y 15 días hábiles desde que se confirma el anticipo y se tiene acceso libre al terreno."),
        ("¿La visita técnica tiene costo?",
         "La primera visita es gratuita en Lima Metropolitana y Callao. Fuera de esa zona se cobra movilidad. Cada visita adicional posterior cuesta S/ 250."),
        ("¿Con cuánta anticipación debo agendar una visita?",
         "Con al menos 24 horas de anticipación. Atendemos de lunes a viernes en los turnos de 9:00, 11:00, 15:00 y 17:00, y los sábados a las 9:00 y 11:00."),
        ("¿Puedo reprogramar mi visita técnica?",
         "Sí. Es gratis si avisas con 24 horas o más. Con menos de 24 horas se cobra S/ 80. Cada visita puede reprogramarse hasta dos veces."),
        ("¿Qué pasa si cancelo el servicio?",
         "Antes de iniciar el trabajo se reembolsa el 90 % del anticipo. Una vez iniciado, el anticipo no se reembolsa."),
        ("¿Cómo se paga?",
         "El 50 % como anticipo al firmar el contrato y el 50 % contra entrega. La supervisión se paga mes a mes por adelantado. Aceptamos transferencia, depósito, Yape o Plin (hasta S/ 2,000) y tarjeta con recargo de 3.5 %."),
        ("¿Los precios incluyen IGV?",
         "No. Todas las tarifas del catálogo se expresan sin IGV; se suma el 18 % al facturar."),
        ("¿Dan garantía por el trabajo?",
         "Sí, una garantía de doce meses desde la entrega para corregir sin costo errores u omisiones nuestras."),
        ("¿Cuántas revisiones incluye el diseño?",
         "Dos rondas de ajustes. Las rondas adicionales cuestan S/ 120 por hora de trabajo."),
        ("¿Hacen descuentos?",
         "Sí: 5 % al contratar dos servicios en un mismo proyecto, 10 % con tres o más servicios, y 8 % para clientes que recomiendan un proyecto nuevo que se concreta. Los descuentos no se acumulan y no aplican a la supervisión."),
        ("¿Pueden tramitar mi licencia de edificación?",
         "Sí, con el servicio de asesoría para licencia (S/ 1,800 base). Las tasas municipales las paga el propietario y el plazo depende de la municipalidad: entre 20 y 40 días hábiles."),
        ("¿Cada cuánto visita la obra el supervisor?",
         "Dos veces por semana, con informe quincenal con fotos. Una visita adicional cuesta S/ 450."),
        ("¿Cuánto cuesta construir una casa?",
         "Como referencia en Lima: S/ 1,600 por m² con acabados económicos, S/ 2,100 estándar y S/ 2,900 premium, sin terreno. Fuera de Lima se aplica un factor entre 1.05 y 1.18."),
        ("¿Qué resistencia de concreto debo usar para mi casa?",
         "En viviendas, lo más común es f'c = 210 kg/cm² para columnas, vigas, losas y zapatas. El f'c 175 se usa en falsos pisos y cimientos corridos. La decisión final la toma el ingeniero responsable."),
        ("¿Puedo construir un segundo piso sobre mi casa actual?",
         "Depende de si la cimentación y los elementos existentes lo soportan. Se necesita una evaluación estructural (desde S/ 1,500) antes de diseñar la ampliación."),
        ("Tengo grietas en mis paredes, ¿es peligroso?",
         "Puede serlo o no, según el tipo de grieta. Las inclinadas en esquinas de puertas y ventanas, o las que atraviesan columnas, requieren revisión urgente. Agenda una evaluación estructural."),
        ("¿Trabajan fuera de Lima?",
         "Sí, con cobro de movilidad y viáticos informados en la cotización. Los servicios de gabinete pueden hacerse de forma remota."),
        ("¿Qué entregan al terminar el diseño?",
         "Planos en PDF y DWG, memoria de cálculo y metrado, todo firmado por ingeniero colegiado. Los archivos DWG se entregan tras el pago total."),
        ("¿Por cuánto tiempo es válida una cotización?",
         "Quince días calendario desde su emisión."),
        ("¿Cómo presento un reclamo?",
         "Por correo o por escrito en la oficina. Acusamos recibo en 48 horas y respondemos en un máximo de quince días hábiles."),
        ("¿El asistente virtual puede darme la cotización formal?",
         "No. Da estimaciones referenciales. La cotización formal la emite un ingeniero después de la visita técnica."),
    ]
    for q, a in faqs:
        s += [KeepTogether([Paragraph(q, E["q"]), P(a)])]
    s += [PageBreak()]

    # -------------------------------------------------------------- 9. Glosario
    s += [H1("9. Glosario de términos técnicos")]
    glos = [
        ("Acero corrugado", "Barras de acero con resaltes que se insertan en el concreto para resistir tracciones; es el refuerzo del concreto armado."),
        ("Asentamiento (slump)", "Medida de la fluidez del concreto fresco, obtenida con el cono de Abrams."),
        ("Calicata", "Pozo de exploración que se excava para observar y muestrear las capas del suelo."),
        ("Capacidad portante", "Presión máxima que un suelo puede soportar sin fallar ni asentarse en exceso."),
        ("Carga muerta", "Peso propio de la estructura y de los elementos permanentes, como tabiques y acabados."),
        ("Carga viva", "Peso variable por el uso: personas, muebles, equipos."),
        ("Cimentación", "Parte de la estructura que transmite las cargas de la edificación al suelo."),
        ("Columna", "Elemento vertical que recibe cargas de vigas y losas y las lleva a la cimentación."),
        ("Concreto armado", "Combinación de concreto y acero de refuerzo."),
        ("Conformidad de obra", "Documento municipal que certifica que la obra se construyó según la licencia."),
        ("Confinamiento", "Encerrar un muro de albañilería con columnas y vigas de concreto para que resista mejor los sismos."),
        ("Cuaderno de obra", "Registro oficial donde el residente y el supervisor anotan avances, incidencias y decisiones."),
        ("DWG", "Formato de archivo de dibujo asistido por computadora, editable."),
        ("Ductilidad", "Capacidad de una estructura de deformarse sin romperse."),
        ("Encofrado", "Molde temporal en el que se vacía el concreto."),
        ("Esclerometría", "Ensayo no destructivo que estima la resistencia superficial del concreto con un esclerómetro."),
        ("Estación total", "Instrumento topográfico que mide ángulos y distancias con alta precisión."),
        ("f'c", "Resistencia a la compresión del concreto a los 28 días, expresada en kg/cm²."),
        ("Falso piso", "Capa de concreto pobre sobre el terreno compactado que sirve de base para el piso terminado."),
        ("Losa aligerada", "Techo de concreto con ladrillos huecos que reducen su peso."),
        ("Memoria de cálculo", "Documento que muestra los datos, métodos y resultados del diseño estructural."),
        ("Metrado", "Cuantificación de las cantidades de cada partida de una obra."),
        ("Nivel freático", "Profundidad a la que se encuentra el agua subterránea."),
        ("Probeta", "Cilindro de concreto que se rompe en laboratorio para verificar su resistencia."),
        ("Reforzamiento", "Intervención para aumentar la resistencia o rigidez de una estructura existente."),
        ("RNE", "Reglamento Nacional de Edificaciones del Perú."),
        ("Valorización", "Cálculo del avance de obra ejecutado y su costo, que sirve de base para pagar al constructor."),
        ("Viga", "Elemento horizontal que soporta las losas y transmite sus cargas a las columnas."),
        ("Zapata", "Base ensanchada de concreto bajo una columna que reparte la carga sobre el suelo."),
    ]
    s += [TABLA([["Término", "Significado"]] + [[a, b] for a, b in glos], [4.2, 12.8])[0]]
    s += [PageBreak()]

    # ------------------------------------------------------------- 10. Contacto
    s += [H1("10. Contacto y canales de atención")]
    s += TABLA([["Canal", "Detalle"],
                ["Dirección", D.EMPRESA["direccion"]],
                ["Teléfono", D.EMPRESA["telefono"]],
                ["Correo electrónico", D.EMPRESA["correo"]],
                ["Horario", D.EMPRESA["horario"]],
                ["Asistente virtual", "Disponible las 24 horas en la página web, sección Asistente."]],
               [4.2, 12.8])
    s += [H2("10.1 Cómo prepararte para tu primera consulta"),
          P("Para que tu primera conversación con nosotros sea más provechosa, ten a la mano la ubicación del terreno, "
            "su área aproximada, el uso que le darás (vivienda, comercio, almacén), el número de pisos que imaginas y el "
            "presupuesto de referencia con el que cuentas. Si ya tienes planos o fotografías, compártelos.")]
    s += [H2("10.2 Lista de verificación antes de construir")]
    s += UL(["Confirmar que el terreno tiene título de propiedad o documento que acredite la posesión.",
             "Solicitar el certificado de parámetros urbanísticos y edificatorios a la municipalidad.",
             "Contratar un levantamiento topográfico para conocer el área real.",
             "Hacer el estudio de mecánica de suelos.",
             "Elaborar la arquitectura y, después, el diseño estructural.",
             "Obtener la licencia de edificación antes de iniciar la obra.",
             "Elaborar metrados y presupuesto para comparar ofertas de constructores.",
             "Contratar supervisión técnica durante toda la ejecución.",
             "Tramitar la conformidad de obra al terminar."])
    s += [Spacer(1, 14),
          P("<i>Este documento describe una empresa y condiciones ficticias elaboradas con fines educativos. Los precios, "
            "plazos y políticas no corresponden a un negocio real.</i>")]
    return s


def construir():
    SALIDA.parent.mkdir(exist_ok=True)
    MAPA.parent.mkdir(exist_ok=True)
    doc = Doc(str(SALIDA), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2.3 * cm, bottomMargin=2 * cm,
              title="Catálogo de servicios, tarifas y políticas - Andes Civil Ingeniería", author="Andes Civil Ingeniería S.A.C.")
    marco = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="m")
    doc.addPageTemplates([PageTemplate(id="portada", frames=[marco], onPage=portada, autoNextPageTemplate="normal"),
                          PageTemplate(id="normal", frames=[marco], onPage=pagina)])
    historia = [Spacer(1, 1), PageBreak()] + contenido()
    doc.multiBuild(historia)

    # página -> capítulo (el capítulo vigente al inicio de cada página)
    from pypdf import PdfReader
    total = len(PdfReader(str(SALIDA)).pages)
    caps = sorted(doc.capitulos)
    mapa, actual = {}, "Portada e índice"
    for p in range(1, total + 1):
        for pag, titulo in caps:
            if pag <= p:
                actual = titulo
        mapa[p] = actual
    MAPA.write_text(json.dumps(mapa, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"PDF generado: {SALIDA}  ({total} páginas)")


if __name__ == "__main__":
    construir()
