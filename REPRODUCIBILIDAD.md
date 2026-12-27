# Reproducción del estudio de FoodMart

Trabaja desde la raíz de una copia del repositorio y usa un kernel nuevo para cada notebook. Para reconstruir la matriz, ejecuta el 01 y el 02 en orden. Para consultar las búsquedas guardadas, ve al [notebook 04](#notebook-04).

## Entorno

La revisión se hizo en Linux x86-64 con Python 3.12.16. [requirements.txt](requirements.txt) fija las versiones probadas de las bibliotecas principales. El entorno original completo se desconoce. Los metadatos del Parquet registran pandas 3.0.2 y PyArrow 24.0.0, y la base de estudios registra Optuna 4.8.0.

**Windows con PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m jupyterlab
```

**Linux**

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMBA_NUM_THREADS=1
export BLIS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 SKLEARN_WORKING_MEMORY=192
python -m jupyterlab
```

Selecciona el kernel de `.venv`. Las dos líneas `export` replican los límites de hilos y memoria de trabajo usados en Linux. En Windows puedes ejecutar el exportador con `.\.venv\Scripts\python.exe`.

## Archivos y orden de ejecución

| Notebook | Entrada | Qué comprobar |
|---|---|---|
| [01. Exploración](01_Exploracion_y_conocimiento_de_datos.ipynb) | `media_prediction_and_its_cost.csv` | Genera `df_final.csv` con 60,428 líneas de venta y 40 columnas. |
| [02. Preparación](02_Preparacion_y_seleccion_de_variables.ipynb) | `df_final.csv` | Genera `scaler_guardado.pkl` y `resultados_optimizacion/Archivos_csv/df_transformado.parquet` con 306 columnas. |
| [03. Modelos exploratorios](03_Baselines_y_modelos_exploratorios.ipynb) | CSV del 01 y Parquet del 02 | Regenera las métricas y figuras sintéticas en `baseline_results_*` y `baseline_plots_*`. El cálculo de Silhouette para 60,428 filas es costoso. |
| [04. Optimización](04_Optimizacion_y_evaluacion_experimental_de_UMAP_y_HDBSCAN.ipynb) | Parquet del 02 y búsquedas guardadas | Usa 21 entradas. Puede consultar los experimentos sin ejecutar el 03. |
| [05. Auditoría](05_Auditoria_de_los_datos_y_aprendizajes_del_proyecto.ipynb) | CSV original y nueve tablas de referencia | Se ejecuta de forma independiente. El enlace con la referencia recupera 60,428 líneas, 5,054 identificadores de cliente y 331 promociones. |

El 05 comprueba las huellas SHA-256 del CSV y de las nueve tablas. Si faltan tablas locales, intenta descargarlas. Para trabajar sin conexión, coloca los nueve CSV de [esta revisión de FoodMart](https://github.com/hydromatic/foodmart-data/tree/4db9a1a04cf140a34eeeecd9341bbf96c0286e27/csv) directamente en `foodmart_ref/`.

## Notebook 04

**Evita «Ejecutar todo» sobre los resultados guardados.** La búsqueda aleatoria sobrescribe sus cortes, la malla añade filas y Optuna continúa los estudios existentes. Además, ambas fases de Optuna escriben sobre `optuna_results.csv`.

Para consultar el histórico en Jupyter, cuenta las celdas desde 1, incluidas las de texto. Ejecuta primero las celdas 3, 10 y 11 para cargar las bibliotecas y la matriz. Después elige el bloque de interés.

| Consulta | Celdas de código | Resultado esperado |
|---|---|---|
| Búsqueda aleatoria | 15, 20, 22, 25–27, 29, 31 y 33 | El resumen usa las primeras 60 de 81 pruebas. En 17 se dejó `min_samples=None`. |
| Cobertura de la malla | 36 y 40 | 54 configuraciones por 3 semillas. Las 162 claves están presentes sin duplicados. |
| Estudios y clasificación técnica | 47, 50, 51, 53 y 55 | El consolidado contiene 135 ensayos. Tras decodificar los parámetros, el ensayo 18 del estudio de 100 encabeza los 25 candidatos. |
| Nuevo ajuste de referencia | 66 y 69 | Reentrena únicamente la configuración de referencia con semilla 42. Conserva en memoria las etiquetas y las probabilidades. |

Las celdas 16, 38, 42, 46 y 49 pueden escribir resultados. Las celdas 56 y 61 vuelven a ajustar los candidatos para evaluar factibilidad y estabilidad. Para experimentar, conserva el original y trabaja en otra copia. La celda 46 solicita 50 ensayos por llamada. Una ejecución desde cero no reconstruye por sí sola el estudio histórico de 100.

### Recuperar los CSV de Optuna

Desde la raíz, con el entorno activo, ejecuta el [exportador](scripts/export_optuna_study.py).

```bash
python scripts/export_optuna_study.py
```

Abre `resultados_optimizacion/Optimizador_bayesiano/optuna_umap_hdbscan.db` en modo de solo lectura. Comprueba los estudios de 100 y 35 ensayos, verifica los tres CSV existentes y crea los que falten. Si alguno difiere, se detiene antes de escribir. Para generar una copia separada usa `python scripts/export_optuna_study.py --output-dir copia_optuna`.

La celda 51 cruza el nombre del estudio y el número de ensayo con SQLite en modo de solo lectura para recuperar cada `trial_id`. También traduce los códigos categóricos del estudio de 100 a sus valores reales. Las 135 ejecuciones corresponden a **106 configuraciones distintas** al comparar `min_cluster_size`, `n_neighbors`, `min_dist` y `n_components`.

La tabla de la celda 51 muestra las primeras 25 configuraciones por puntuación de Optuna. Para elegir los candidatos de la prueba de factibilidad, la celda 55 parte de los 135 ensayos, calcula la puntuación técnica y conserva la fila completa del mejor ensayo de cada grupo de similitud.

## Alcance de la comprobación

- **Preparación y búsqueda.** Se regeneraron byte por byte el CSV del 01, el escalador y el Parquet del 02, y los tres CSV de Optuna. También coincidió la tabla de 25 candidatos.
- **K-Means.** Se completaron las 16 pruebas con 3 a 10 grupos. Las ocho con FAMD coincidieron con las métricas publicadas a tres decimales. La celda de 21 variables carecía de salida guardada.
- **HDBSCAN en datos sintéticos.** Se mantuvieron el número de grupos y la configuración con mayor puntuación compuesta en los tres conjuntos. La proporción de ruido varió hasta 0.2 puntos porcentuales.

### Ajuste de referencia

El archivo [df_etiquetado.parquet](resultados_optimizacion/Archivos_csv/df_etiquetado.parquet) conserva las etiquetas históricas. La celda 69 permite repetir el ajuste sin sobrescribirlo.

| Ejecución con semilla 42 | Grupos | Líneas con etiqueta `-1` | Ruido | Persistencia media |
|---|---:|---:|---:|---:|
| Histórica, ensayo 18 | 6 | 30 | 0.0496 % | 0.5097 |
| Revisión en Linux | 6 | 54 | 0.0894 % | 0.4703 |

Dos ejecuciones en Linux produjeron las mismas etiquetas entre sí. Al compararlas con el histórico, las 30 líneas originales siguieron como ruido y otras 24 recibieron esa etiqueta. El índice de Rand ajustado (ARI) entre las dos particiones fue de **0.9994** sobre las 60,428 líneas, contando el ruido como una categoría. El ARI refleja la coincidencia de las asignaciones. La persistencia mide cuánto se mantienen los grupos a distintos niveles de densidad. Por eso, una coincidencia alta de las etiquetas es compatible con un cambio en la puntuación. El ARI medio de estabilidad del 04 compara distintas semillas solo sobre las líneas asignadas en cada par.

Para repetir la comparación, ejecuta este bloque después de la celda 69. La comprobación de las 40 columnas protege contra cambios de orden de las filas.

```python
historico = pd.read_parquet("resultados_optimizacion/Archivos_csv/df_etiquetado.parquet")
lineas = pd.read_csv("df_final.csv")
lineas["miembro"] = lineas["miembro"].fillna("sin membresia")
pd.testing.assert_frame_equal(lineas, historico.drop(columns="cluster"), check_exact=True)
previas = historico["cluster"].to_numpy()
print("Ruido histórico y actual", (previas == -1).sum(), (labels == -1).sum())
print("ARI con ruido", adjusted_rand_score(previas, labels))
```

La persistencia histórica procede de `user_attrs_avg_persistence` del ensayo 18. Para consultar la del nuevo ajuste, evalúa `clusterer.cluster_persistence_.mean()` tras la celda 69.

Las pruebas no permiten aislar la causa de la diferencia. Se revisaron las búsquedas guardadas y se repitió el ajuste de referencia. No se repitieron las búsquedas completas, la evaluación de factibilidad de los 25 candidatos ni la prueba de estabilidad con cuatro semillas.
