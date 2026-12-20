"""
Proyecto final - Fundamentos de Ciencia de Datos (ISIL 2026-20)
Riesgo crediticio y comportamiento de pago: ¿qué características y hábitos de pago
se asocian con el incumplimiento de la tarjeta de crédito al mes siguiente?

Este script hace TODO el proceso con código:
  1) obtiene los datos (UCI Machine Learning Repository, dataset 350),
  2) los limpia y registra cuántos registros hay antes y después,
  3) calcula estadísticas descriptivas,
  4) genera las gráficas (docs/figs/*.png),
  5) construye la página web (docs/index.html) solo con resultados calculados aquí.

Uso:  python analisis.py
"""
from datetime import date
from pathlib import Path
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

# ----------------------------------------------------------------------------
# CONFIGURACIÓN (edita solo estas dos líneas antes de publicar)
# ----------------------------------------------------------------------------
AUTOR = "Carlos Daniel Torpoco Huallcca"
REPO_URL = "https://github.com/carlostorpocohuallcca-stack/riesgo-crediticio"   # <-- cambia esto

FUENTE = "Fuente: Yeh (2009), UCI Machine Learning Repository"
CITA_APA = ("Yeh, I. (2009). Default of Credit Card Clients [Dataset]. "
            "UCI Machine Learning Repository. https://doi.org/10.24432/C55S3H")
URL_DATOS = "https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients"

BASE = Path(__file__).resolve().parent
RAW = BASE / "data" / "raw" / "credit_default_raw.csv"
CLEAN = BASE / "data" / "clean" / "credit_default_clean.csv"
DOCS = BASE / "docs"
FIGS = DOCS / "figs"

# Orden oficial de las 23 variables X1..X23 según la documentación de UCI
NOMBRES = (["LIMIT_BAL", "SEX", "EDUCATION", "MARRIAGE", "AGE"]
           + [f"PAY_{i}" for i in range(1, 7)]          # X6..X11 (PAY_1 = setiembre 2005)
           + [f"BILL_AMT{i}" for i in range(1, 7)]      # X12..X17
           + [f"PAY_AMT{i}" for i in range(1, 7)])      # X18..X23
COLS_PAY = [f"PAY_{i}" for i in range(1, 7)]

sns.set_theme(style="whitegrid")


# ----------------------------------------------------------------------------
# 1) OBTENCIÓN DE DATOS
# ----------------------------------------------------------------------------
def obtener_datos() -> pd.DataFrame:
    """Descarga el dataset de UCI (id 350) la primera vez y lo guarda en data/raw."""
    if RAW.exists():
        return pd.read_csv(RAW)
    from ucimlrepo import fetch_ucirepo
    ds = fetch_ucirepo(id=350)
    X = ds.data.features.copy()
    y = ds.data.targets.copy()
    if X.shape[1] != 23:
        raise ValueError(f"Se esperaban 23 variables y llegaron {X.shape[1]}")
    X.columns = NOMBRES                      # UCI las entrega como X1..X23
    X["default"] = y.iloc[:, 0].values       # 1 = incumple el mes siguiente
    RAW.parent.mkdir(parents=True, exist_ok=True)
    X.to_csv(RAW, index=False)
    return X


# ----------------------------------------------------------------------------
# 2) LIMPIEZA (con conteo de registros antes y después de cada paso)
# ----------------------------------------------------------------------------
def limpiar(df: pd.DataFrame):
    pasos = []
    n0 = len(df)

    # Paso 1: valores faltantes
    faltantes = int(df.isna().sum().sum())
    df = df.dropna()
    pasos.append(("Valores faltantes", n0, len(df), f"{faltantes} celdas vacías encontradas"))

    # Paso 2: tipos de datos
    n = len(df)
    df = df.astype("int64")
    pasos.append(("Tipos de datos", n, len(df), "Todas las columnas convertidas a entero"))

    # Paso 3: duplicados
    n = len(df)
    dup = int(df.duplicated().sum())
    df = df.drop_duplicates().reset_index(drop=True)
    pasos.append(("Duplicados", n, len(df), f"{dup} filas idénticas eliminadas"))

    # Paso 4: categorías no documentadas por la fuente
    n = len(df)
    a = int(df["EDUCATION"].isin([0, 5, 6]).sum())
    b = int((df["MARRIAGE"] == 0).sum())
    df["EDUCATION"] = df["EDUCATION"].replace({0: 4, 5: 4, 6: 4})
    df["MARRIAGE"] = df["MARRIAGE"].replace({0: 3})
    pasos.append(("Formatos / categorías", n, len(df),
                  f"EDUCATION 0, 5 y 6 → 4 «Otros» ({a} filas); MARRIAGE 0 → 3 «Otros» ({b} filas)"))

    # Paso 5: validación de rangos
    n = len(df)
    df = df[(df["AGE"] >= 18) & (df["LIMIT_BAL"] > 0)].reset_index(drop=True)
    pasos.append(("Validación de rangos", n, len(df), "Edad ≥ 18 y límite de crédito > 0"))

    # Variables derivadas (en español, para gráficos y página)
    df["sexo"] = df["SEX"].map({1: "Hombre", 2: "Mujer"})
    df["nivel_educativo"] = pd.Categorical(
        df["EDUCATION"].map({1: "Posgrado", 2: "Universidad", 3: "Secundaria", 4: "Otros"}),
        categories=["Posgrado", "Universidad", "Secundaria", "Otros"], ordered=True)
    df["estado_civil"] = df["MARRIAGE"].map({1: "Casado/a", 2: "Soltero/a", 3: "Otros"})
    etiquetas_edad = ["Hasta 29", "30-39", "40-49", "50-59", "60 o más"]
    df["grupo_edad"] = pd.cut(df["AGE"], [0, 29, 39, 49, 59, 200], labels=etiquetas_edad)
    # PAY_1 <= 0 (-2, -1, 0) se agrupa como "sin atraso": -2 y 0 no están documentados en la fuente
    df["atraso_ultimo_mes"] = pd.cut(df["PAY_1"], [-10, 0, 1, 2, 100],
                                     labels=["Sin atraso", "1 mes", "2 meses", "3 meses o más"])
    df["max_atraso"] = df[COLS_PAY].max(axis=1).clip(lower=0)
    _, cortes = pd.qcut(df["LIMIT_BAL"], q=5, retbins=True, duplicates="drop")
    et_lim = [f"{cortes[i] / 1000:.0f}–{cortes[i + 1] / 1000:.0f} mil" for i in range(len(cortes) - 1)]
    df["grupo_limite"] = pd.cut(df["LIMIT_BAL"], bins=cortes, labels=et_lim, include_lowest=True)

    return df, pasos


def tasa(df: pd.DataFrame, col: str) -> pd.DataFrame:
    g = df.groupby(col, observed=True)["default"].agg(["mean", "count"])
    g["tasa"] = g["mean"] * 100
    return g.rename(columns={"count": "n"})[["tasa", "n"]]


def extremos(t: pd.DataFrame):
    return t["tasa"].idxmax(), t["tasa"].max(), t["tasa"].idxmin(), t["tasa"].min()


# ----------------------------------------------------------------------------
# 3) GRÁFICOS
# ----------------------------------------------------------------------------
def guardar(fig, nombre):
    fig.text(0.01, 0.01, FUENTE, fontsize=8, color="gray", ha="left")
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(FIGS / nombre, dpi=130)
    plt.close(fig)


def barras_tasa(ax, t, titulo, xlabel, tasa_global, rotar=0):
    barras = ax.bar(t.index.astype(str), t["tasa"], color="#2b6cb0")
    ax.axhline(tasa_global, ls="--", color="gray", lw=1, label=f"Promedio general: {tasa_global:.1f}%")
    ax.legend(loc="upper left", fontsize=8)
    ax.bar_label(barras, labels=[f"{v:.1f}%\n(n={n:,})" for v, n in zip(t["tasa"], t["n"])], fontsize=8)
    ax.set_ylim(0, t["tasa"].max() * 1.4)
    ax.set_title(titulo, fontsize=11, fontweight="bold")
    ax.set_xlabel(xlabel)
    ax.set_ylabel("Clientes que incumplen (%)")
    ax.tick_params(axis="x", rotation=rotar)


def generar_graficos(df, tasa_global):
    FIGS.mkdir(parents=True, exist_ok=True)

    # G1: distribución general
    conteo = df["default"].value_counts().sort_index()
    fig, ax = plt.subplots(figsize=(6, 4.2))
    barras = ax.bar(["Cumple el pago", "Incumple el pago"], conteo.values, color=["#38a169", "#e53e3e"])
    ax.bar_label(barras, labels=[f"{v:,}\n({v / len(df) * 100:.1f}%)" for v in conteo.values])
    ax.set_ylim(0, conteo.max() * 1.2)
    ax.set_title("Clientes según pago del mes siguiente", fontweight="bold")
    ax.set_xlabel("Resultado del pago")
    ax.set_ylabel("Número de clientes")
    guardar(fig, "g1_distribucion.png")

    # G2: atraso del último mes
    t2 = tasa(df, "atraso_ultimo_mes")
    fig, ax = plt.subplots(figsize=(7, 4.5))
    barras_tasa(ax, t2, "Incumplimiento según el atraso de pago del mes anterior",
                "Atraso en el último mes registrado (setiembre 2005)", tasa_global)
    guardar(fig, "g2_atraso.png")

    # G3: límite de crédito
    t3 = tasa(df, "grupo_limite")
    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    barras_tasa(ax, t3, "Incumplimiento según el límite de crédito (quintiles)",
                "Límite de crédito (NT$)", tasa_global)
    guardar(fig, "g3_limite.png")

    # G4: edad y nivel educativo
    t4a, t4b = tasa(df, "grupo_edad"), tasa(df, "nivel_educativo")
    fig, axs = plt.subplots(1, 2, figsize=(11, 4.5))
    barras_tasa(axs[0], t4a, "Por grupo de edad", "Edad (años)", tasa_global)
    barras_tasa(axs[1], t4b, "Por nivel educativo", "Nivel educativo", tasa_global)
    fig.suptitle("Incumplimiento según perfil del cliente", fontweight="bold")
    guardar(fig, "g4_perfil.png")

    # G5: correlación con el incumplimiento
    numericas = ["LIMIT_BAL", "AGE", "max_atraso"] + COLS_PAY \
        + [f"BILL_AMT{i}" for i in range(1, 7)] + [f"PAY_AMT{i}" for i in range(1, 7)]
    corr = df[numericas].corrwith(df["default"])
    top = corr.reindex(corr.abs().sort_values(ascending=False).index).head(10)[::-1]
    fig, ax = plt.subplots(figsize=(7, 4.8))
    ax.barh(top.index, top.values, color=["#e53e3e" if v > 0 else "#2b6cb0" for v in top.values])
    for i, v in enumerate(top.values):
        ax.text(v, i, f" {v:+.2f}", va="center", ha="left" if v >= 0 else "right", fontsize=8)
    ax.axvline(0, color="black", lw=0.8)
    ax.set_title("Variables más correlacionadas con el incumplimiento", fontweight="bold")
    ax.set_xlabel("Correlación de Pearson con «incumple» (0/1)")
    ax.set_ylabel("Variable")
    ax.margins(x=0.15)
    guardar(fig, "g5_correlacion.png")

    return t2, t3, t4a, t4b, top


# ----------------------------------------------------------------------------
# 4) PÁGINA WEB (todo el texto con cifras sale de los cálculos de arriba)
# ----------------------------------------------------------------------------
CSS = """
body{font-family:system-ui,Segoe UI,Arial,sans-serif;max-width:900px;margin:0 auto;padding:1.2rem;
line-height:1.55;color:#1a202c;background:#fff}
h1{font-size:1.7rem;margin-bottom:.2rem} h2{margin-top:2.2rem;border-bottom:2px solid #bee3f8;padding-bottom:.2rem}
.sub{color:#4a5568;margin-top:0} figure{margin:1.2rem 0} img{max-width:100%;height:auto;border:1px solid #e2e8f0}
figcaption{font-size:.9rem;color:#4a5568} table{border-collapse:collapse;width:100%;font-size:.9rem;display:block;overflow-x:auto}
th,td{border:1px solid #cbd5e0;padding:.35rem .5rem;text-align:left} th{background:#ebf8ff}
.nota{background:#f7fafc;border-left:4px solid #3182ce;padding:.6rem .9rem}
footer{margin-top:3rem;font-size:.85rem;color:#718096}
@media (prefers-color-scheme: dark){body{background:#1a202c;color:#edf2f7}th{background:#2a4365}
th,td{border-color:#4a5568}.nota{background:#2d3748}img{background:#fff}.sub,figcaption{color:#a0aec0}}
"""


def construir_pagina(r, pasos, desc_html, interp):
    fila = "".join(f"<tr><td>{p}</td><td>{a:,}</td><td>{d:,}</td><td>{t}</td></tr>" for p, a, d, t in pasos)
    figs = [
        ("g1_distribucion.png", "Gráfico 1. Distribución general", interp["g1"]),
        ("g2_atraso.png", "Gráfico 2. Atraso del mes anterior", interp["g2"]),
        ("g3_limite.png", "Gráfico 3. Límite de crédito", interp["g3"]),
        ("g4_perfil.png", "Gráfico 4. Edad y nivel educativo", interp["g4"]),
        ("g5_correlacion.png", "Gráfico 5. Correlaciones", interp["g5"]),
    ]
    bloques = "".join(
        f'<figure><img src="figs/{f}" alt="{t}"><figcaption>{t}. {FUENTE}.</figcaption></figure><p>{i}</p>'
        for f, t, i in figs)
    return f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Riesgo crediticio y comportamiento de pago</title><style>{CSS}</style></head><body>
<h1>Riesgo crediticio y comportamiento de pago</h1>
<p class="sub">Trabajo final · Fundamentos de Ciencia de Datos · ISIL 2026-20 · {AUTOR}</p>

<h2>1. Pregunta, público y decisión</h2>
<p><strong>Pregunta:</strong> ¿Qué características de los clientes y qué hábitos de pago se asocian con un mayor
incumplimiento de la tarjeta de crédito en el mes siguiente?</p>
<p><strong>Quién lo usa:</strong> un analista o gerente de riesgo crediticio de un banco o financiera.
<strong>Decisión que apoya:</strong> a qué clientes priorizar con cobranza preventiva y cómo revisar los límites de crédito.</p>

<h2>2. Datos</h2>
<p>Dataset <em>Default of Credit Card Clients</em>: pagos de {r['n_inicial']:,} clientes de un banco de Taiwan entre abril y
setiembre de 2005. Licencia CC BY 4.0 (uso permitido citando la fuente). Los datos están anonimizados (sin nombres ni documentos).
Se descargan por código con la librería <code>ucimlrepo</code>.</p>
<p class="nota">{CITA_APA}. <a href="{URL_DATOS}">Ver fuente</a></p>

<h2>3. Limpieza de datos</h2>
<p>Se partió con <strong>{r['n_inicial']:,}</strong> registros y se terminó con <strong>{r['n_final']:,}</strong>.</p>
<table><tr><th>Paso</th><th>Registros antes</th><th>Registros después</th><th>Detalle</th></tr>{fila}</table>
<p>Decisión: en la variable de atraso, los valores −2, −1 y 0 se agruparon como «sin atraso», porque −2 y 0 no están documentados por la fuente.</p>

<h2>4. Estadísticas descriptivas</h2>
{desc_html}

<h2>5. Visualizaciones e interpretación</h2>
{bloques}

<h2>6. Hallazgos</h2>
<ol><li>{r['h1']}</li><li>{r['h2']}</li><li>{r['h3']}</li></ol>

<h2>7. Limitaciones y consideración ética</h2>
<ul>
<li>Los datos son de un solo banco de Taiwan y de 2005: no representan a clientes del Perú de hoy.</li>
<li>Solo cubren seis meses y miden el incumplimiento del mes siguiente; no hay ingresos ni deudas en otras entidades.</li>
<li>Las asociaciones encontradas no prueban causalidad.</li>
<li>Los códigos −2 y 0 de atraso y algunas categorías de educación y estado civil no están documentados en la fuente.</li>
<li><strong>Ética:</strong> variables como sexo, edad o estado civil podrían generar discriminación si se usaran para negar crédito.
Este análisis es descriptivo y no debe usarse para decisiones automáticas sobre personas.</li>
</ul>

<h2>8. Herramientas</h2>
<p>Python, pandas, NumPy, Matplotlib, Seaborn, ucimlrepo. Asistente de IA usado como apoyo para escribir y revisar el código.</p>

<h2>9. Repositorio</h2>
<p><a href="{REPO_URL}">Código y datos en GitHub</a></p>
<footer>Página generada automáticamente por <code>analisis.py</code> el {date.today().isoformat()}.</footer>
</body></html>"""


# ----------------------------------------------------------------------------
# PRINCIPAL
# ----------------------------------------------------------------------------
def main():
    crudo = obtener_datos()
    df, pasos = limpiar(crudo)
    CLEAN.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(CLEAN, index=False)

    n_ini, n_fin = len(crudo), len(df)
    tasa_global = df["default"].mean() * 100
    n_def = int(df["default"].sum())

    t2, t3, t4a, t4b, top = generar_graficos(df, tasa_global)

    # Estadísticas descriptivas
    cols = ["LIMIT_BAL", "AGE", "BILL_AMT1", "PAY_AMT1", "max_atraso"]
    desc = df[cols].describe().T[["count", "mean", "std", "min", "50%", "max"]].round(1)
    desc.columns = ["n", "media", "desv. est.", "mínimo", "mediana", "máximo"]
    desc.index = ["Límite de crédito (NT$)", "Edad (años)", "Monto de factura sept. (NT$)",
                  "Pago realizado sept. (NT$)", "Máximo de meses de atraso (6 meses)"]
    desc_html = desc.to_html(float_format=lambda x: f"{x:,.1f}")

    # Textos con cifras calculadas
    sin, tres = t2.loc["Sin atraso", "tasa"], t2.loc["3 meses o más", "tasa"]
    veces = tres / sin if sin else float("nan")
    g_lim_hi, v_lim_hi, g_lim_lo, v_lim_lo = extremos(t3)
    ge_hi, ve_hi, ge_lo, ve_lo = extremos(t4a)
    # En educación se comparan solo grupos con al menos 1 000 clientes (evita sobreinterpretar grupos pequeños)
    t4b_grande = t4b[t4b["n"] >= 1000]
    ed_hi, ved_hi, ed_lo, ved_lo = extremos(t4b_grande if len(t4b_grande) >= 2 else t4b)
    mejor = top.index[-1]

    interp = {
        "g1": f"De {n_fin:,} clientes, {n_def:,} ({tasa_global:.1f}%) no pagaron el mes siguiente. Las clases están desbalanceadas: la mayoría cumple.",
        "g2": f"Quienes no tenían atraso incumplen en {sin:.1f}%; con 3 meses o más de atraso la tasa es {tres:.1f}%, unas {veces:.1f} veces mayor.",
        "g3": f"La tasa va de {t3['tasa'].iloc[0]:.1f}% en el grupo de menor límite ({t3.index[0]}) a {t3['tasa'].iloc[-1]:.1f}% en el de mayor límite ({t3.index[-1]}).",
        "g4": f"Por edad, la tasa más alta es del grupo «{ge_hi}» ({ve_hi:.1f}%) y la más baja del grupo «{ge_lo}» ({ve_lo:.1f}%). Por educación (grupos con 1 000 clientes o más), «{ed_hi}» tiene {ved_hi:.1f}% y «{ed_lo}» {ved_lo:.1f}%.",
        "g5": f"La variable con mayor correlación absoluta es {mejor} (r = {top.iloc[-1]:+.2f}). Correlación no implica causalidad.",
    }
    h1 = f"El historial de pago es la señal más fuerte: con 3 meses o más de atraso el incumplimiento es {tres:.1f}%, frente a {sin:.1f}% sin atraso."
    h2 = f"El límite de crédito también se asocia con el riesgo: {v_lim_lo:.1f}% en el grupo con menor tasa ({g_lim_lo}) y {v_lim_hi:.1f}% en el de mayor tasa ({g_lim_hi})."
    h3 = (f"El perfil del cliente también marca diferencias, aunque menores que el historial de pago: "
          f"{ve_hi - ve_lo:.1f} puntos porcentuales entre grupos de edad y {ved_hi - ved_lo:.1f} entre niveles educativos "
          f"(grupos con 1 000 clientes o más).")

    r = dict(n_inicial=n_ini, n_final=n_fin, h1=h1, h2=h2, h3=h3)
    pagina = construir_pagina(r, pasos, desc_html, interp)
    DOCS.mkdir(exist_ok=True)
    (DOCS / "index.html").write_text(pagina, encoding="utf-8")

    resultados = {
        "registros_antes": n_ini, "registros_despues": n_fin,
        "pasos_limpieza": [dict(paso=p, antes=a, despues=d, detalle=t) for p, a, d, t in pasos],
        "incumplen": n_def, "tasa_global_pct": round(tasa_global, 2),
        "tasa_por_atraso": t2["tasa"].round(2).to_dict(),
        "tasa_por_limite": t3["tasa"].round(2).to_dict(),
        "tasa_por_edad": t4a["tasa"].round(2).to_dict(),
        "tasa_por_educacion": t4b["tasa"].round(2).to_dict(),
        "correlaciones_top10": top.round(3).to_dict(),
        "estadisticas": desc.to_dict(orient="index"),
        "hallazgos": [h1, h2, h3], "interpretaciones": interp,
    }
    (DOCS / "resultados.json").write_text(json.dumps(resultados, ensure_ascii=False, indent=2), encoding="utf-8")

    print("=" * 60)
    print(f"Registros antes: {n_ini:,} | después: {n_fin:,}")
    for p, a, d, t in pasos:
        print(f"  - {p}: {a:,} -> {d:,} ({t})")
    print(f"Tasa global de incumplimiento: {tasa_global:.2f}%")
    for h in (h1, h2, h3):
        print("HALLAZGO:", h)
    print("Listo: abre docs/index.html y revisa docs/resultados.json")


if __name__ == "__main__":
    main()
