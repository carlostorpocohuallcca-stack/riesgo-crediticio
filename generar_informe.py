"""
Genera el informe PDF del trabajo final usando los resultados reales de analisis.py
(docs/resultados.json) y los gráficos de docs/figs/.

Antes de ejecutar:  pip install reportlab
Uso:                python generar_informe.py      ->  crea informe_final.pdf
"""
import json
import re
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph,
                                SimpleDocTemplate, Spacer, Table, TableStyle)

# ============================================================================
# COMPLETA ESTOS DATOS ANTES DE EJECUTAR
# ============================================================================
CURSO = "Fundamentos de Ciencia de Datos"
NRC = "3000"
DOCENTE = "EDDY SANTIAGO ZEVALLOS QUISPE"
ESTUDIANTE = "Carlos Daniel Torpoco Huallcca"
PERIODO = "2026-20"
FECHA = "19 de diciembre de 2026"
REPO_URL = "https://github.com/carlostorpocohuallcca-stack/riesgo-crediticio"
PAGINA_URL = "https://carlostorpocohuallcca-stack.github.io/riesgo-crediticio/"
VIDEO_URL = "COMPLETAR_ENLACE_DEL_VIDEO"
# ============================================================================

BASE = Path(__file__).resolve().parent
R = json.loads((BASE / "docs" / "resultados.json").read_text(encoding="utf-8"))
FIGS = BASE / "docs" / "figs"
SALIDA = BASE / "informe_final.pdf"


def limpio(t: str) -> str:
    """La fuente estándar del PDF no tiene algunos símbolos; se reemplazan por texto."""
    return t.replace("→", "pasa a").replace("≥", "mayor o igual a")


# ---- cifras tomadas de resultados.json --------------------------------------
n0, n1 = R["registros_antes"], R["registros_despues"]
pasos = R["pasos_limpieza"]
dups = pasos[2]["antes"] - pasos[2]["despues"]
educ_n, marr_n = re.findall(r"\((\d+) filas\)", pasos[3]["detalle"])
inc, tg = R["incumplen"], R["tasa_global_pct"]
ta, tl, te, tdu = (R["tasa_por_atraso"], R["tasa_por_limite"],
                   R["tasa_por_edad"], R["tasa_por_educacion"])
co = R["correlaciones_top10"]
f1 = lambda x: f"{x:.1f}"
veces = ta["3 meses o más"] / ta["Sin atraso"]
dif_edad = max(te.values()) - min(te.values())
edu_g = {k: v for k, v in tdu.items() if k != "Otros"}      # «Otros» tiene menos de 1 000 clientes
dif_edu = max(edu_g.values()) - min(edu_g.values())
edad_alta, edad_baja = max(te, key=te.get), min(te, key=te.get)

# ---- estilos -----------------------------------------------------------------
ss = getSampleStyleSheet()
CUERPO = ParagraphStyle("cuerpo", parent=ss["Normal"], fontName="Helvetica", fontSize=10,
                        leading=13.5, alignment=TA_JUSTIFY, spaceAfter=6)
H1 = ParagraphStyle("h1", parent=ss["Heading1"], fontName="Helvetica-Bold", fontSize=14,
                    textColor=colors.HexColor("#1a5f8f"), spaceBefore=10, spaceAfter=6, keepWithNext=1)
H2 = ParagraphStyle("h2", parent=ss["Heading2"], fontName="Helvetica-Bold", fontSize=11.5,
                    spaceBefore=8, spaceAfter=4, keepWithNext=1)
PIE = ParagraphStyle("pie", parent=CUERPO, fontSize=8.5, leading=11, alignment=TA_CENTER,
                     textColor=colors.HexColor("#4a5568"), spaceAfter=8)
CELDA = ParagraphStyle("celda", parent=ss["Normal"], fontName="Helvetica", fontSize=8.5, leading=10.5)
CELDA_B = ParagraphStyle("celdab", parent=CELDA, fontName="Helvetica-Bold")
PORT_T = ParagraphStyle("pt", parent=ss["Title"], fontName="Helvetica-Bold", fontSize=20,
                        leading=26, textColor=colors.HexColor("#1a5f8f"))
PORT = ParagraphStyle("p", parent=ss["Normal"], fontName="Helvetica", fontSize=13, leading=22,
                      alignment=TA_CENTER)


def P(t, st=CUERPO):
    return Paragraph(limpio(t), st)


def tabla(filas, anchos, cab=True):
    datos = [[Paragraph(limpio(str(c)), CELDA_B if (cab and i == 0) else CELDA) for c in f]
             for i, f in enumerate(filas)]
    t = Table(datos, colWidths=anchos, repeatRows=1 if cab else 0)
    t.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#a0aec0")),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e2f0fa")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    return t


def figura(archivo, ancho_cm, num, titulo):
    ruta = FIGS / archivo
    w, h = ImageReader(str(ruta)).getSize()
    img = Image(str(ruta), width=ancho_cm * cm, height=ancho_cm * cm * h / w)
    return KeepTogether([img, P(f"<b>Figura {num}.</b> {titulo}. Fuente: Yeh (2009), UCI Machine "
                                f"Learning Repository. Elaboración propia con Python.", PIE)])


def enlace(url):
    return f'<link href="{url}" color="#1a5f8f">{url}</link>'


# ============================================================================
# CONTENIDO
# ============================================================================
h = []

# ---- Portada ----------------------------------------------------------------
h += [Spacer(1, 3 * cm), P("TRABAJO FINAL", PORT_T), Spacer(1, 0.4 * cm),
      P(f"<b>{CURSO}</b>", PORT), Spacer(1, 1.2 * cm),
      P("<b>Riesgo crediticio y comportamiento de pago: factores asociados al incumplimiento "
        "de pago de tarjetas de crédito</b>", PORT), Spacer(1, 2 * cm)]
for etiqueta, valor in [("Curso", CURSO), ("NRC", NRC), ("Docente", DOCENTE),
                        ("Estudiante", ESTUDIANTE), ("Periodo de estudio", PERIODO)]:
    h.append(P(f"<b>{etiqueta}:</b> {valor}", PORT))
h += [Spacer(1, 2.5 * cm), P(FECHA, PORT), PageBreak()]

# ---- 1. Pregunta, datos y alcance --------------------------------------------
h.append(P("1. Pregunta, datos y alcance", H1))
h.append(P(
    "La pregunta que quise responder es: <b>¿qué características de los clientes y qué hábitos de pago "
    "se asocian con un mayor incumplimiento de la tarjeta de crédito en el mes siguiente?</b> Elegí este "
    "tema porque el riesgo crediticio es un problema real de cualquier banco o financiera: prestar a quien "
    "no va a pagar genera pérdidas, pero negar el crédito a quien sí pagaría hace perder clientes."))
h.append(P(
    "El resultado está pensado para un analista o gerente de riesgo crediticio. La decisión que le ayuda a "
    "tomar es a qué clientes darles seguimiento preventivo (recordatorios, llamadas, ofertas de "
    "refinanciamiento) y qué señales mirar al revisar los límites de crédito."))
h.append(P("1.1 Fuente de los datos", H2))
h.append(P(
    f"Usé el dataset público <i>Default of Credit Card Clients</i>, creado por I-Cheng Yeh y publicado en el "
    f"UCI Machine Learning Repository ({enlace('https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients')}). "
    f"Contiene {n0:,} clientes de tarjeta de crédito de un banco de Taiwan, con sus pagos de abril a setiembre "
    f"de 2005. Los datos los obtuve por código: el script <font face='Courier'>analisis.py</font> los descarga con la "
    f"librería <font face='Courier'>ucimlrepo</font> y guarda una copia en <font face='Courier'>data/raw</font>. No hice web scraping."))
h.append(P(
    "<b>Permiso de uso:</b> el dataset tiene licencia Creative Commons Atribución 4.0 (CC BY 4.0), que permite "
    "usarlo y adaptarlo para cualquier fin siempre que se cite la fuente. Además, los datos están anonimizados: "
    "no incluyen nombres, documentos ni otros datos personales."))
h.append(P("1.2 Variables principales", H2))
h.append(tabla([
    ["Variable", "Descripción"],
    ["default", "Variable objetivo: 1 si el cliente no pagó el mes siguiente, 0 si cumplió."],
    ["LIMIT_BAL", "Límite de crédito otorgado, en dólares taiwaneses (NT$)."],
    ["SEX, EDUCATION, MARRIAGE, AGE", "Sexo, nivel educativo, estado civil y edad del cliente."],
    ["PAY_1 a PAY_6", "Estado de pago de cada mes (PAY_1 = setiembre, PAY_6 = abril): -1 pagó a tiempo; "
                      "1, 2, 3... meses de atraso."],
    ["BILL_AMT1 a BILL_AMT6", "Monto de la factura de cada mes (NT$)."],
    ["PAY_AMT1 a PAY_AMT6", "Monto pagado cada mes (NT$)."]],
    [5 * cm, 11 * cm]))
h.append(Spacer(1, 6))
h.append(P(
    "<b>Alcance:</b> el trabajo es descriptivo. Busca asociaciones entre variables y el incumplimiento; "
    "no construye un modelo predictivo ni demuestra causas."))

# ---- 2. Procesamiento y análisis ---------------------------------------------
h.append(P("2. Procesamiento y análisis", H1))
h.append(P("2.1 Herramientas utilizadas", H2))
h.append(P(
    "Todo el procesamiento se hizo con código en <b>Python 3.12</b>, escrito y ejecutado en Visual Studio Code. "
    "Usé las librerías <b>pandas</b> y <b>NumPy</b> (limpieza y cálculos), <b>Matplotlib</b> y <b>Seaborn</b> "
    "(gráficos) y <b>ucimlrepo</b> (descarga del dataset). Para la página web, el mismo script genera un archivo HTML "
    "con los resultados, publicado en GitHub Pages. Como apoyo para escribir y revisar el código usé el asistente de IA "
    "Claude (Anthropic). No utilicé skills ni servidores MCP adicionales."))
h.append(P("2.2 Limpieza de datos", H2))
h.append(P(
    f"Partí con <b>{n0:,}</b> registros y terminé con <b>{n1:,}</b>. La siguiente tabla resume cada paso con el "
    f"número de registros antes y después."))
h.append(tabla([
    ["Paso", "Antes", "Después", "Qué hice"],
    ["1. Valores faltantes", f"{pasos[0]['antes']:,}", f"{pasos[0]['despues']:,}",
     "Revisé celdas vacías: no había ninguna."],
    ["2. Tipos de datos", f"{pasos[1]['antes']:,}", f"{pasos[1]['despues']:,}",
     "Convertí todas las columnas a enteros."],
    ["3. Duplicados", f"{pasos[2]['antes']:,}", f"{pasos[2]['despues']:,}",
     f"Eliminé {dups} filas idénticas."],
    ["4. Formatos y categorías", f"{pasos[3]['antes']:,}", f"{pasos[3]['despues']:,}",
     f"Recodifiqué categorías no documentadas: EDUCATION 0, 5 y 6 pasan a 4 «Otros» ({educ_n} filas) y "
     f"MARRIAGE 0 pasa a 3 «Otros» ({marr_n} filas)."],
    ["5. Rangos válidos", f"{pasos[4]['antes']:,}", f"{pasos[4]['despues']:,}",
     "Verifiqué edad mayor o igual a 18 y límite de crédito mayor que 0: todos cumplían."]],
    [4 * cm, 1.8 * cm, 2 * cm, 8.2 * cm]))
h.append(Spacer(1, 6))
h.append(P(
    f"Una decisión importante fue agrupar los estados de pago -2, -1 y 0 como «sin atraso», porque la documentación "
    f"de la fuente no explica los valores -2 y 0. Los {dups} duplicados representan solo el {dups / n0 * 100:.2f}% de los datos; "
    f"es posible que algunos fueran clientes distintos con valores iguales, pero el efecto en los resultados es mínimo."))
h.append(P("2.3 Cálculos realizados", H2))
h.append(P(
    "Calculé estadísticas descriptivas de las variables numéricas (tabla siguiente). La métrica central es la "
    "<b>tasa de incumplimiento</b>: el porcentaje de clientes de un grupo que no pagó el mes siguiente (el promedio de "
    "la variable <i>default</i> por grupo). La calculé por atraso del último mes, por límite de crédito (en cinco tramos "
    "con igual cantidad de clientes), por grupo de edad y por nivel educativo. También calculé la correlación de Pearson de "
    "cada variable numérica con el incumplimiento, y creé la variable <i>max_atraso</i>, el mayor atraso registrado en los seis meses."))
est = R["estadisticas"]
filas = [["Variable", "n", "Media", "Desv. est.", "Mínimo", "Mediana", "Máximo"]]
for nombre, v in est.items():
    filas.append([nombre, f"{v['n']:,.0f}", f"{v['media']:,.1f}", f"{v['desv. est.']:,.1f}",
                  f"{v['mínimo']:,.1f}", f"{v['mediana']:,.1f}", f"{v['máximo']:,.1f}"])
h.append(tabla(filas, [4.2 * cm, 1.6 * cm, 2.1 * cm, 2.1 * cm, 2.1 * cm, 1.9 * cm, 2.5 * cm]))
h.append(Spacer(1, 4))
h.append(P(
    f"La edad promedio es {est['Edad (años)']['media']:.1f} años y el límite de crédito promedio es de "
    f"NT$ {est['Límite de crédito (NT$)']['media']:,.0f}, aunque la mediana ({est['Límite de crédito (NT$)']['mediana']:,.0f}) es menor, "
    f"lo que indica que unos pocos clientes tienen límites muy altos. El monto de factura llega a valores negativos "
    f"(mínimo {est['Monto de factura sept. (NT$)']['mínimo']:,.0f}), que corresponden a saldos a favor del cliente."))

h.append(P("2.4 Visualizaciones e interpretación", H2))
h.append(figura("g1_distribucion.png", 7, 1, "Clientes según el pago del mes siguiente"))
h.append(P(
    f"De {n1:,} clientes, {inc:,} (<b>{f1(tg)}%</b>) no pagaron el mes siguiente: aproximadamente uno de cada cinco. "
    f"Las clases están desbalanceadas, y por eso comparar tasas por grupo es más útil que comparar cantidades."))
h.append(figura("g2_atraso.png", 9.5, 2, "Incumplimiento según el atraso de pago del mes anterior"))
h.append(P(
    f"Responde si el historial reciente avisa del riesgo. Quienes no tenían atraso incumplen en {f1(ta['Sin atraso'])}%; con "
    f"1 mes de atraso la tasa sube a {f1(ta['1 mes'])}%, con 2 meses a {f1(ta['2 meses'])}% y con 3 meses o más a "
    f"{f1(ta['3 meses o más'])}%, unas {f1(veces)} veces la tasa de quienes estaban al día. El salto más fuerte ocurre entre el primer y el segundo mes de atraso."))
h.append(figura("g3_limite.png", 10, 3, "Incumplimiento según el límite de crédito (cinco tramos)"))
h.append(P(
    f"Responde si el límite de crédito se relaciona con el riesgo. La tasa baja en cada tramo: de {f1(tl['10–50 mil'])}% en el "
    f"grupo con menor límite (NT$ 10 a 50 mil) a {f1(tl['270–1000 mil'])}% en el de mayor límite (NT$ 270 mil a 1 millón). "
    f"Los clientes con límites bajos concentran más incumplimientos."))
h.append(figura("g4_perfil.png", 15, 4, "Incumplimiento según grupo de edad y nivel educativo"))
h.append(P(
    f"Responde si el perfil del cliente marca diferencias. Por edad, la tasa más alta es la del grupo «{edad_alta}» "
    f"({f1(te[edad_alta])}%) y la más baja la del grupo «{edad_baja}» ({f1(te[edad_baja])}%), sin un patrón lineal. "
    f"Por nivel educativo, Secundaria tiene {f1(tdu['Secundaria'])}% y Posgrado {f1(tdu['Posgrado'])}%. El grupo «Otros» "
    f"({f1(tdu['Otros'])}%) es muy pequeño (menos de 1 000 clientes), por lo que no lo usé para sacar conclusiones."))
h.append(figura("g5_correlacion.png", 9.5, 5, "Variables más correlacionadas con el incumplimiento"))
h.append(P(
    f"La variable más asociada es <i>max_atraso</i> (r = {co['max_atraso']:+.2f}), seguida de PAY_1 (r = {co['PAY_1']:+.2f}) y "
    f"PAY_2 (r = {co['PAY_2']:+.2f}). El límite de crédito tiene una correlación negativa (r = {co['LIMIT_BAL']:+.2f}) y los montos "
    f"pagados también (PAY_AMT1: {co['PAY_AMT1']:+.2f}). Ninguna correlación supera 0,4, así que son asociaciones moderadas."))

# ---- 3. Hallazgos y limitaciones ---------------------------------------------
h.append(P("3. Hallazgos y limitaciones", H1))
h.append(P("3.1 Hallazgos", H2))
h.append(P(
    f"<b>Hallazgo 1: el historial de pago es la señal más fuerte.</b> Con 3 meses o más de atraso, el incumplimiento es "
    f"{f1(ta['3 meses o más'])}%, frente a {f1(ta['Sin atraso'])}% sin atraso. Incluso un solo mes de atraso ya eleva la tasa a "
    f"{f1(ta['1 mes'])}%, lo que lo convierte en una alerta temprana."))
h.append(P(
    f"<b>Hallazgo 2: a menor límite de crédito, mayor incumplimiento.</b> El grupo de menor límite incumple en "
    f"{f1(tl['10–50 mil'])}% y el de mayor límite en {f1(tl['270–1000 mil'])}%."))
h.append(P(
    f"<b>Hallazgo 3: el perfil del cliente marca diferencias menores.</b> Entre grupos de edad hay {f1(dif_edad)} puntos "
    f"porcentuales de diferencia y entre niveles educativos {f1(dif_edu)}, menos que las diferencias por historial de pago."))
h.append(P(
    "<b>Respuesta a la pregunta:</b> lo que mejor se asocia con el incumplimiento del mes siguiente es el comportamiento de pago "
    "reciente, seguido por el límite de crédito. Para la decisión planteada, un analista podría priorizar el seguimiento de "
    "clientes con atrasos de uno o más meses, sin esperar a que lleguen a tres."))
h.append(P("3.2 Limitaciones", H2))
h.append(P(
    "(1) Los datos son de un solo banco de Taiwan y de 2005, por lo que no representan a clientes del Perú ni a la situación actual. "
    "(2) Cubren solo seis meses y miden el incumplimiento de un único mes siguiente. (3) No incluyen ingresos, empleo ni deudas "
    "en otras entidades, que son datos clave en un análisis real. (4) Los valores -2 y 0 de atraso y algunas categorías de educación y "
    "estado civil no están documentados, y tuve que tomar decisiones sobre ellos. (5) Las asociaciones no prueban causalidad: "
    "un atraso no «causa» el incumplimiento, puede ser un síntoma de una dificultad de pago de fondo. (6) El 22% de incumplimiento "
    "es una tasa de ese banco y periodo, no una tasa general."))
h.append(P("3.3 Consideración ética", H2))
h.append(P(
    "Aunque los datos están anonimizados, el análisis trata de decisiones que afectan a personas. Variables como edad, sexo o estado "
    "civil no deberían usarse para negar un crédito, porque se discriminaría a grupos y en muchos países eso es ilegal. Por eso, en "
    "los hallazgos me concentré en el comportamiento de pago, y solo describí edad y nivel educativo sin proponer reglas sobre ellos; "
    "sexo y estado civil se limpiaron pero no se usaron en las conclusiones. Este trabajo es descriptivo y no debe usarse para "
    "tomar decisiones automáticas sobre personas concretas."))

# ---- 4. Aprendizaje y aporte de la IA ------------------------------------------
h.append(P("4. Aprendizaje del curso y aporte de la IA", H1))
h.append(P("4.1 Contribución del curso", H2))
h.append(P(
    "El curso me dio las bases para hacer este proyecto de principio a fin: cargar y explorar datos con pandas, revisar tipos, "
    "valores faltantes y duplicados, calcular estadísticas descriptivas, agrupar y resumir información, y representar los "
    "resultados con gráficos. Lo que antes practicaba con ejercicios guiados lo apliqué aquí a un dataset real de casi 30 mil "
    "registros y a una pregunta que elegí yo, lo que me obligó a tomar decisiones propias, como qué hacer con los valores no documentados."))
h.append(P("4.2 Aporte específico de la IA", H2))
h.append(P(
    "Usé Claude (Anthropic) como asistente. Su aporte más importante fue escribir el script <font face='Courier'>analisis.py</font>, que "
    "descarga los datos, aplica la limpieza, calcula las tasas y correlaciones, genera los cinco gráficos y construye la página web. "
    "También me ayudó a elegir un dataset abierto con licencia clara y a ordenar el proyecto en un repositorio."))
h.append(P(
    "<b>Qué acepté y qué modifiqué.</b> Acepté la estructura general de la limpieza y de los gráficos. Lo que corregí fue el tercer "
    "hallazgo: el borrador automático decía que el perfil demográfico mostraba «diferencias más moderadas», pero al ver mis "
    "resultados la diferencia por nivel educativo era de 18.1 puntos, mucho más alta que lo moderado. La causa era el grupo «Otros», "
    "que es muy pequeño. Pedí corregirlo y el código pasó a comparar solo grupos con 1 000 clientes o más, con lo que la diferencia "
    f"bajó a {f1(dif_edu)} puntos y el texto dejó de afirmar algo que los datos no respaldaban."))
h.append(P(
    "<b>Cómo comprobé que el resultado era correcto.</b> Hice dos verificaciones por mi cuenta. Primero, revisé el archivo original "
    f"descargado con una línea de código: tiene {n0:,} filas, 6,636 clientes que incumplen y {dups} filas duplicadas, lo que coincide con "
    f"la ficha del dataset y con el paso de limpieza (de {n0:,} a {n1:,} registros). Segundo, recalculé a mano un valor del análisis: "
    f"la tasa de incumplimiento de los clientes con 3 meses o más de atraso en el archivo limpio, y obtuve {f1(ta['3 meses o más'])}%, "
    f"igual que en el gráfico 2. Además, la tasa global ({f1(tg)}%) coincide con el 22% que reporta la documentación del dataset."))

# ---- 5. Enlaces ----------------------------------------------------------------
h.append(P("5. Enlaces del proyecto", H1))
h.append(P(f"<b>Repositorio de GitHub</b> (código y datos): {enlace(REPO_URL)}"))
h.append(P(f"<b>Página publicada</b> con los resultados: {enlace(PAGINA_URL)}"))
h.append(P("Referencias", H2))
h.append(P("Anthropic. (2026). <i>Claude</i> [Modelo de lenguaje]. https://claude.ai", CUERPO))
h.append(P("Yeh, I. (2009). <i>Default of Credit Card Clients</i> [Conjunto de datos]. UCI Machine Learning Repository. "
           "https://doi.org/10.24432/C55S3H", CUERPO))
h.append(P("Yeh, I. C., &amp; Lien, C. H. (2009). The comparisons of data mining techniques for the predictive accuracy of "
           "probability of default of credit card clients. <i>Expert Systems with Applications, 36</i>(2), 2473-2480.", CUERPO))

# ---- Anexo ----------------------------------------------------------------------
h += [PageBreak(), P("Anexo A. Video de presentación", H1),
      P(f"Enlace al video (2 a 3 minutos): {enlace(VIDEO_URL)}"),
      P("Anexo B. Estructura del repositorio", H1),
      tabla([["Archivo o carpeta", "Contenido"],
             ["analisis.py", "Descarga, limpieza, análisis, gráficos y generación de la página."],
             ["generar_informe.py", "Genera este informe en PDF a partir de los resultados."],
             ["data/raw, data/clean", "Datos originales y datos limpios."],
             ["docs/", "Página publicada (index.html), gráficos (figs) y resultados.json."],
             ["README.md, requirements.txt", "Descripción del proyecto y librerías necesarias."]],
            [5 * cm, 11 * cm])]


def pie_pagina(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#718096"))
    canvas.drawString(2.2 * cm, 1.2 * cm, f"{CURSO} - Trabajo final - {ESTUDIANTE}")
    canvas.drawRightString(A4[0] - 2.2 * cm, 1.2 * cm, f"Página {doc.page}")
    canvas.restoreState()


doc = SimpleDocTemplate(str(SALIDA), pagesize=A4, leftMargin=2.2 * cm, rightMargin=2.2 * cm,
                        topMargin=2 * cm, bottomMargin=2 * cm,
                        title="Trabajo final - Riesgo crediticio", author=ESTUDIANTE)
doc.build(h, onFirstPage=lambda c, d: None, onLaterPages=pie_pagina)

pendientes = [n for n, v in [("NRC", NRC), ("DOCENTE", DOCENTE), ("REPO_URL", REPO_URL),
                              ("PAGINA_URL", PAGINA_URL), ("VIDEO_URL", VIDEO_URL)]
              if "COMPLETAR" in v or "TU_USUARIO" in v]
print(f"Informe creado: {SALIDA}")
if pendientes:
    print("OJO, aún debes completar en generar_informe.py:", ", ".join(pendientes))
