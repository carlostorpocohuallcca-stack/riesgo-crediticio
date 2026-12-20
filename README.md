# Riesgo crediticio y comportamiento de pago

Trabajo final de **Fundamentos de Ciencia de Datos** (ISIL, 2026-20) · Autor: Carlos Daniel Torpoco Huallcca

## Pregunta
¿Qué características de los clientes y qué hábitos de pago se asocian con un mayor incumplimiento
de la tarjeta de crédito en el mes siguiente?
Pensado para un analista o gerente de riesgo crediticio que debe priorizar la cobranza preventiva y revisar límites de crédito.

## Datos
- **Dataset:** Default of Credit Card Clients (30 000 clientes de Taiwan, abril–setiembre 2005, 23 variables).
- **Fuente:** UCI Machine Learning Repository, https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients
- **Licencia:** CC BY 4.0 (uso permitido citando la fuente). Datos anonimizados.
- **Cita (APA):** Yeh, I. (2009). *Default of Credit Card Clients* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C55S3H

## Cómo reproducirlo
```bash
pip install -r requirements.txt
python analisis.py
```
El script descarga los datos (`data/raw/`), los limpia (`data/clean/`), calcula las estadísticas,
genera los gráficos (`docs/figs/`) y construye la página (`docs/index.html`) y `docs/resultados.json`.

## Estructura
```
analisis.py          # todo el proceso: datos, limpieza, análisis, gráficos y página
generar_informe.py   # arma el informe PDF con los resultados
requirements.txt
data/raw/            # datos originales descargados por el script
data/clean/          # datos limpios
docs/                # página publicada (GitHub Pages), gráficos y resultados.json
```

## Herramientas
Python, pandas, NumPy, Matplotlib, Seaborn, ucimlrepo. Asistente de IA como apoyo para escribir y revisar el código.

## Página publicada
Enlace de GitHub Pages: https://carlostorpocohuallcca-stack.github.io/riesgo-crediticio/
