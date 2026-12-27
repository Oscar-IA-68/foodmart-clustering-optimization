# FoodMart · Clusterización con UMAP y HDBSCAN

¿Qué tan estables son las agrupaciones obtenidas al analizar **60,428 líneas de venta**?

Tras optimizar los hiperparámetros de UMAP y HDBSCAN, evalué 25 configuraciones. **Ninguna cumplió todos los filtros de factibilidad** del experimento. Sin modificar los umbrales, comparé las cinco mejor puntuadas y comprobé que **cuatro fueron estables** entre semillas.

[Experimento](04_Optimizacion_y_evaluacion_experimental_de_UMAP_y_HDBSCAN.ipynb) · [Auditoría](05_Auditoria_de_los_datos_y_aprendizajes_del_proyecto.ipynb) · [Reproducción](REPRODUCIBILIDAD.md)

## Estabilidad y tamaño de los grupos

Comparé las agrupaciones obtenidas con las semillas 42, 43, 44 y 45 mediante el índice de Rand ajustado (ARI). Cuanto más se acerca a 1, mayor es la concordancia. En cada par de ejecuciones incluí solo las líneas que ambas asignaron a un grupo.

[![Los ensayos 52, 63, 10 y 18 cumplieron los dos criterios de estabilidad. El ensayo 35 superó el límite de 0.10 de desviación estándar del ARI.](docs/estabilidad-entre-semillas.svg)](docs/estabilidad-entre-semillas.svg)

El ensayo 52 obtuvo el ARI medio más alto (0.9901). Para estudiar el ruido elegí el **ensayo 18 del estudio de Optuna con TPE** porque encabezó la clasificación técnica y mantuvo un ARI medio de **0.9869**.

Para superar los filtros de tamaño, cada grupo debía reunir entre el 3 % y el 45 % de las líneas. Con la semilla 42, el más pequeño reunió el **2.12 %** y el mayor, el **45.92 %**.

## Por qué agrupé líneas de venta

El desafío [Esencia del Cliente](https://github.com/Oscar-IA-68/Esencia_del_Cliente) del Bootcamp de Ciencia de Datos de Alura Latam proponía segmentar clientes con el [archivo de Kaggle](https://www.kaggle.com/datasets/ramjasmaurya/medias-cost-prediction-in-foodmart) proporcionado en el curso. El CSV carece de identificadores de cliente y de ticket.

Al retomar el proyecto por iniciativa propia, audité el CSV con [nueve tablas de FoodMart](https://github.com/hydromatic/foodmart-data/tree/4db9a1a04cf140a34eeeecd9341bbf96c0286e27/csv). El cruce por 38 atributos vinculó las 60,428 filas con **5,054 identificadores de cliente**. Cada fila describe una línea de venta de un producto. La muestra abarca ventas con promoción en tiendas con datos completos de superficie.

Las tiendas de México concentran el **29.08 % de las líneas** y están asociadas con el **16.19 % de los identificadores**. Quienes aportan más líneas tienen mayor peso en el primer porcentaje. Por eso ajusté el análisis exploratorio para describir líneas de venta y dejé fuera la caracterización comercial de clientes.

## Desarrollo del experimento

Seleccioné 21 variables, reduje la dimensionalidad con UMAP y agrupé las líneas por densidad con HDBSCAN. Exploré [81 configuraciones aleatorias](resultados_optimizacion/Random_Search/resultados_random_search_up_to_81.csv), [54 configuraciones en malla con tres semillas](resultados_optimizacion/Malla_busqueda/Grid_Results.csv) y [135 ensayos de Optuna](resultados_optimizacion/Optimizador_bayesiano/optuna_results_merged.csv) (100 con TPE y 35 con muestreo aleatorio).

### Recorrido por los notebooks

- [01 · Exploración](01_Exploracion_y_conocimiento_de_datos.ipynb) — Diccionario de las 40 columnas, cobertura y distribución de las ventas.
- [02 · Preparación](02_Preparacion_y_seleccion_de_variables.ipynb) — Codificación, estandarización y supuestos de la selección de variables.
- [03 · Modelos exploratorios](03_Baselines_y_modelos_exploratorios.ipynb) — Pruebas sintéticas y comparación de K-Means con 21 variables o dos componentes de FAMD.
- [04 · Optimización](04_Optimizacion_y_evaluacion_experimental_de_UMAP_y_HDBSCAN.ipynb) — Búsquedas, filtros de factibilidad, estabilidad y sensibilidad al umbral de pertenencia.
- [05 · Auditoría](05_Auditoria_de_los_datos_y_aprendizajes_del_proyecto.ipynb) — Emparejamiento con FoodMart y comprobación de la unidad de observación.

## Reproducción

El [ajuste histórico](resultados_optimizacion/Archivos_csv/df_etiquetado.parquet) y la [repetición en Linux](REPRODUCIBILIDAD.md#ajuste-de-referencia) produjeron seis grupos con la semilla 42. El ruido pasó de 30 a 54 líneas y la persistencia media cambió de 0.5097 a 0.4703. Para esta comprobación reutilicé los resultados de las búsquedas y repetí el ajuste de referencia con las codificaciones históricas.

```bash
git clone https://github.com/Oscar-IA-68/foodmart-clustering-optimization.git
cd foodmart-clustering-optimization
```

Sigue la [guía de reproducción](REPRODUCIBILIDAD.md) para configurar Python 3.12, instalar las [dependencias](requirements.txt) y abrir JupyterLab.

> **Antes de ejecutar el notebook 04**, revisa [qué celdas permiten consultar los resultados guardados](REPRODUCIBILIDAD.md#notebook-04). Ejecutar todas las celdas puede sobrescribir archivos, duplicar filas de la malla y añadir ensayos a Optuna.

[Oscar Miguel](https://github.com/Oscar-IA-68) · [Licencia MIT](LICENSE)
