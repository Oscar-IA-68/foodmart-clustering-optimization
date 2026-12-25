"""Reconstruye los tres CSV históricos del notebook 04 desde SQLite, sin entrenar."""

import argparse
import json
import sqlite3
from contextlib import closing
from io import StringIO
from pathlib import Path

import pandas as pd


CARPETA = Path(__file__).resolve().parents[1] / "resultados_optimizacion" / "Optimizador_bayesiano"
BASE = CARPETA / "optuna_umap_hdbscan.db"
ESTUDIO = "optuna_umap_hdbscan"


def leer_estudio(conexion, nombre, cantidad):
    """Lee los ensayos, sus parámetros internos y los atributos de Optuna 4.8."""
    ensayos = pd.read_sql_query(
        """
        SELECT t.trial_id, t.state, v.value, t.number
        FROM studies s JOIN trials t USING (study_id)
        LEFT JOIN trial_values v ON v.trial_id = t.trial_id AND v.objective = 0
        WHERE s.study_name = ? ORDER BY t.number
        """,
        conexion, params=(nombre,), index_col="trial_id",
    )
    if (
        ensayos["number"].tolist() != list(range(cantidad))
        or not ensayos["state"].eq("COMPLETE").all()
        or ensayos["value"].isna().any()
    ):
        raise ValueError(f"Se esperaban {cantidad} ensayos completos en {nombre}. Revisa la base.")

    parametros = pd.read_sql_query(
        """SELECT trial_id, param_name, param_value FROM trial_params
           JOIN trials USING (trial_id) JOIN studies USING (study_id) WHERE study_name = ?""",
        conexion, params=(nombre,),
    ).pivot(index="trial_id", columns="param_name", values="param_value")
    atributos = pd.read_sql_query(
        """SELECT trial_id, key, value_json FROM trial_user_attributes
           JOIN trials USING (trial_id) JOIN studies USING (study_id) WHERE study_name = ?""",
        conexion, params=(nombre,),
    )
    atributos["valor"] = atributos["value_json"].map(json.loads)
    atributos = atributos.pivot(index="trial_id", columns="key", values="valor")
    datos = ensayos.join(parametros).join(atributos).reset_index()
    # min_samples=None es intencional en el estudio de exploración.
    if datos.drop(columns="min_samples", errors="ignore").isna().any().any():
        raise ValueError(f"Faltan parámetros o atributos en {nombre}. Revisa la base.")
    return datos


def reconstruir(conexion):
    base = leer_estudio(conexion, ESTUDIO, 100)
    exploracion = leer_estudio(conexion, ESTUDIO + "_exploracion", 35)
    # En el primer estudio, el notebook 04 decodifica tres índices categóricos.
    # En el segundo, espera los valores reales y las columnas trial_id y state vacías.
    nombres = {
        "min_cluster_size": "params_min_cluster_size",
        "n_neighbors": "params_n_neighbors",
        "min_dist": "user_attrs_min_dist",
        "min_samples": "user_attrs_min_samples",
        "n_components": "user_attrs_n_components",
        "avg_persistence": "user_attrs_avg_persistence",
        "n_clusters": "user_attrs_n_clusters",
        "outlier_fraction": "user_attrs_outlier_fraction",
    }
    historico = base[[
        "trial_id", "state", "value", "number", "min_cluster_size", "min_dist",
        "n_components", "n_neighbors", "avg_persistence", "n_clusters", "outlier_fraction",
    ]].astype({"n_clusters": int}).rename(columns=nombres)
    aleatorio = exploracion[[
        "number", "value", "min_cluster_size", "n_neighbors", "avg_persistence",
        "min_dist", "min_samples", "n_clusters", "n_components", "outlier_fraction",
    ]].astype({"min_cluster_size": int, "n_neighbors": int, "n_clusters": int,
               "n_components": int}).rename(columns=nombres)
    # La consolidación original leyó de nuevo el CSV de 35 antes de concatenarlo.
    csv_35 = aleatorio.to_csv(index=False, lineterminator="\n")
    combinado = pd.concat([pd.read_csv(StringIO(csv_35)), historico], ignore_index=True)
    return {
        "optuna_results.csv": csv_35,
        "optuna_results_100_trials.csv": historico.to_csv(index=False, lineterminator="\n"),
        "optuna_results_merged.csv": combinado.to_csv(index=False, lineterminator="\n"),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=CARPETA,
                        help="Carpeta de destino. Se conservan los archivos existentes.")
    destino = parser.parse_args().output_dir
    if not BASE.is_file():
        parser.error(f"No se encontró la base de Optuna en {BASE}.")
    try:
        with closing(sqlite3.connect(BASE.as_uri() + "?mode=ro", uri=True)) as conexion:
            archivos = reconstruir(conexion)
    except (sqlite3.Error, pd.errors.DatabaseError, KeyError, ValueError) as error:
        parser.error(f"No se pudo reconstruir el histórico de Optuna. {error}")

    for nombre, texto in archivos.items():
        ruta = destino / nombre
        if ruta.exists() and ruta.read_text(encoding="utf-8") != texto:
            parser.error(f"{ruta} difiere de la exportación. Usa --output-dir con otra carpeta.")
    destino.mkdir(parents=True, exist_ok=True)
    for nombre, texto in archivos.items():
        ruta = destino / nombre
        if ruta.exists():
            print(f"Verificado  {ruta}")
        else:
            with ruta.open("x", encoding="utf-8", newline="") as archivo:
                archivo.write(texto)
            print(f"Creado  {ruta}")


if __name__ == "__main__":
    main()
