"""Datos del negocio (FICTICIO): Andes Civil Ingeniería S.A.C.

Esta es la ÚNICA fuente de verdad para precios, servicios y reglas.
La usan tanto las herramientas del agente como el generador del PDF,
así el PDF (RAG) y las herramientas nunca se contradicen.
"""

EMPRESA = {
    "nombre": "Andes Civil Ingeniería S.A.C.",
    "ciudad": "Lima, Perú",
    "direccion": "Av. Ejemplo 123, Of. 405, San Isidro, Lima",
    "telefono": "+51 900 000 000",
    "correo": "contacto@andescivil.example",
    "horario": "Lunes a viernes de 8:30 a 18:00 y sábados de 9:00 a 13:00",
}

SERVICIOS = [
    {
        "codigo": "DIS-EST",
        "nombre": "Diseño estructural de viviendas y edificaciones",
        "palabras": ["diseño", "estructural", "estructura", "planos estructurales", "columnas", "vigas", "cimentación"],
        "descripcion": (
            "Cálculo y diseño de la estructura (cimentación, columnas, vigas, losas y muros) "
            "conforme al Reglamento Nacional de Edificaciones, con planos y memoria de cálculo."
        ),
        "unidad": "m² construido",
        "precio_unitario": 18.0,
        "precio_minimo": 2500.0,
        "plazo": "15 a 25 días hábiles",
        "entregables": [
            "Memoria de cálculo estructural",
            "Planos de cimentación, encofrados y detalles en formato PDF y DWG",
            "Metrado de acero y concreto",
        ],
        "requisitos": ["Planos de arquitectura aprobados o en versión final", "Estudio de mecánica de suelos"],
    },
    {
        "codigo": "EMS",
        "nombre": "Estudio de mecánica de suelos (EMS)",
        "palabras": ["suelo", "suelos", "ems", "calicata", "calicatas", "mecánica de suelos", "capacidad portante"],
        "descripcion": (
            "Exploración del terreno mediante calicatas, ensayos de laboratorio y determinación de "
            "la capacidad portante y la profundidad de cimentación recomendada."
        ),
        "unidad": "estudio (hasta 3 calicatas)",
        "precio_unitario": 2800.0,
        "precio_minimo": 2800.0,
        "plazo": "10 a 15 días hábiles",
        "entregables": [
            "Informe técnico firmado por ingeniero colegiado",
            "Perfiles estratigráficos y resultados de laboratorio",
            "Recomendaciones de cimentación y agresividad del suelo",
        ],
        "requisitos": ["Acceso libre al terreno", "Ubicación y área aproximada del lote"],
        "nota": "Cada calicata adicional a las 3 incluidas cuesta S/ 450.",
    },
    {
        "codigo": "TOP",
        "nombre": "Levantamiento topográfico",
        "palabras": ["topografía", "topografico", "topográfico", "levantamiento", "curvas de nivel", "lote", "terreno"],
        "descripcion": (
            "Medición del terreno con estación total para obtener linderos, áreas, curvas de nivel y "
            "el plano topográfico georreferenciado."
        ),
        "unidad": "lote de hasta 300 m²",
        "precio_unitario": 900.0,
        "precio_minimo": 900.0,
        "plazo": "3 a 5 días hábiles",
        "entregables": ["Plano topográfico en PDF y DWG", "Cuadro de coordenadas y áreas"],
        "requisitos": ["Acceso libre al terreno", "Título de propiedad o documento que indique linderos"],
        "nota": "Por cada m² adicional sobre los 300 m² se cobra S/ 1.50.",
    },
    {
        "codigo": "MET-PPTO",
        "nombre": "Metrados, costos y presupuesto de obra",
        "palabras": ["presupuesto", "metrado", "metrados", "costos", "cotización de obra", "partidas"],
        "descripcion": (
            "Cuantificación de partidas y análisis de costos unitarios para obtener el presupuesto "
            "detallado y el cronograma valorizado de la obra."
        ),
        "unidad": "m² construido",
        "precio_unitario": 8.0,
        "precio_minimo": 800.0,
        "plazo": "5 a 10 días hábiles",
        "entregables": ["Presupuesto por partidas", "Análisis de costos unitarios", "Cronograma valorizado"],
        "requisitos": ["Planos de arquitectura y estructuras", "Especificaciones técnicas básicas"],
    },
    {
        "codigo": "EXP-TEC",
        "nombre": "Expediente técnico de obra",
        "palabras": ["expediente", "expediente técnico", "obra pública", "licitación"],
        "descripcion": (
            "Documento completo de ejecución de obra: memoria descriptiva, especificaciones técnicas, "
            "planos, metrados, presupuesto, cronograma y plan de seguridad."
        ),
        "unidad": "m² construido",
        "precio_unitario": 30.0,
        "precio_minimo": 6000.0,
        "plazo": "30 a 45 días hábiles",
        "entregables": [
            "Memoria descriptiva y especificaciones técnicas",
            "Juego completo de planos",
            "Metrados, presupuesto y cronograma",
            "Plan de seguridad y salud en el trabajo",
        ],
        "requisitos": ["Estudios básicos (suelos y topografía)", "Anteproyecto aprobado por el cliente"],
    },
    {
        "codigo": "SUP-OBRA",
        "nombre": "Supervisión de obra",
        "palabras": ["supervisión", "supervision", "supervisar", "inspección", "control de obra", "residente"],
        "descripcion": (
            "Control técnico, de calidad y de avance de la obra con dos visitas semanales de un "
            "ingeniero supervisor, informes quincenales y control de materiales."
        ),
        "unidad": "mes de supervisión",
        "precio_unitario": 3500.0,
        "precio_minimo": 7000.0,
        "plazo": "Durante toda la ejecución de la obra (mínimo 2 meses)",
        "entregables": ["Informe quincenal con fotos", "Cuaderno de obra", "Control de calidad de concreto y acero"],
        "requisitos": ["Contrato con el constructor", "Planos y especificaciones vigentes"],
    },
    {
        "codigo": "EVA-EST",
        "nombre": "Evaluación estructural de edificaciones existentes",
        "palabras": ["evaluación", "evaluacion", "grietas", "fisuras", "patología", "reforzamiento", "ampliación", "segundo piso"],
        "descripcion": (
            "Diagnóstico del estado de una edificación existente: inspección visual, ensayos no "
            "destructivos y recomendaciones de reparación, reforzamiento o ampliación."
        ),
        "unidad": "evaluación (vivienda de hasta 150 m²)",
        "precio_unitario": 1500.0,
        "precio_minimo": 1500.0,
        "plazo": "7 a 12 días hábiles",
        "entregables": ["Informe de diagnóstico", "Registro fotográfico y de fisuras", "Propuesta de solución técnica"],
        "requisitos": ["Planos existentes (si los hay)", "Acceso a toda la edificación"],
        "nota": "Para áreas mayores a 150 m² se cotiza aparte según la visita técnica.",
    },
    {
        "codigo": "LIC-EDI",
        "nombre": "Asesoría para licencia de edificación",
        "palabras": ["licencia", "municipalidad", "trámite", "tramite", "permiso", "conformidad de obra", "regularización"],
        "descripcion": (
            "Acompañamiento en el trámite de licencia de edificación y conformidad de obra ante la "
            "municipalidad: armado del expediente, seguimiento y levantamiento de observaciones."
        ),
        "unidad": "trámite",
        "precio_unitario": 1800.0,
        "precio_minimo": 1800.0,
        "plazo": "20 a 40 días hábiles (depende de la municipalidad)",
        "entregables": ["Expediente completo presentado", "Seguimiento semanal del trámite"],
        "requisitos": ["Título de propiedad", "Planos firmados por arquitecto e ingeniero"],
        "nota": "Las tasas municipales y los derechos de revisión no están incluidos.",
    },
]

# ---------------------------------------------------------------- Concreto
# Dosificación referencial por m³ de concreto (cantidades de materiales).
DOSIFICACION_CONCRETO = {
    175: {"cemento_bolsas": 8.43, "arena_m3": 0.54, "piedra_m3": 0.55, "agua_litros": 185},
    210: {"cemento_bolsas": 9.73, "arena_m3": 0.52, "piedra_m3": 0.53, "agua_litros": 186},
    280: {"cemento_bolsas": 11.50, "arena_m3": 0.50, "piedra_m3": 0.51, "agua_litros": 190},
}
USO_CONCRETO = {
    175: "falsos pisos, cimientos corridos y elementos no estructurales",
    210: "zapatas, columnas, vigas y losas de viviendas (uso más común)",
    280: "edificaciones de mayor exigencia, elementos pretensados o ambientes agresivos",
}

# ------------------------------------------------- Costo de construcción
# Costo referencial por m² (soles) para vivienda, sin terreno ni mobiliario.
COSTO_M2 = {"economico": 1600.0, "estandar": 2100.0, "premium": 2900.0}
FACTOR_REGION = {"lima": 1.00, "costa": 1.05, "sierra": 1.12, "selva": 1.18}
RANGO_COSTO = 0.10  # ±10 %
PLAZOS_OBRA = [  # (área máxima en m², texto)
    (100, "4 a 6 meses"),
    (250, "6 a 9 meses"),
    (500, "9 a 14 meses"),
    (10**9, "más de 14 meses (se define con el cronograma del proyecto)"),
]

# ----------------------------------------------------------- Visitas técnicas
HORARIOS_VISITA = {
    # weekday(): lunes=0 ... domingo=6
    0: ["09:00", "11:00", "15:00", "17:00"],
    1: ["09:00", "11:00", "15:00", "17:00"],
    2: ["09:00", "11:00", "15:00", "17:00"],
    3: ["09:00", "11:00", "15:00", "17:00"],
    4: ["09:00", "11:00", "15:00", "17:00"],
    5: ["09:00", "11:00"],
    6: [],
}
DIAS_ES = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
ANTICIPACION_MIN_HORAS = 24
