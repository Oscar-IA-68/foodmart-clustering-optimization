import sqlite3
import pandas as pd
import os
import sys

# Paths
db_path = r"c:\Users\yuvlo\OneDrive\Documentos\Proyectos\Segmentacion_de_clientes\resultados_optimizacion\Optimizador_bayesiano\optuna_umap_hdbscan.db"
old_study_name = "optuna_umap_hdbscan"
outdir = r"c:\Users\yuvlo\OneDrive\Documentos\Proyectos\Segmentacion_de_clientes\resultados_optimizacion\Optimizador_bayesiano"

if not os.path.exists(db_path):
    print("DB_NOT_FOUND", db_path)
    sys.exit(2)

con = sqlite3.connect(db_path)
try:
    cur = con.cursor()
    cur.execute("SELECT study_id FROM studies WHERE study_name=?", (old_study_name,))
    row = cur.fetchone()
    if row is None:
        print("NO_STUDY", old_study_name)
        sys.exit(3)
    study_id = row[0]

    # Inspect tables (debug) and get trials with value (value may be in trial_values)
    tbls = pd.read_sql_query("SELECT name FROM sqlite_master WHERE type='table'", con)
    print('TABLES_IN_DB', list(tbls['name']))

    # Build trials dataframe: try to get value from trials, otherwise from trial_values
    # Inspect trial_values schema
    cols_tv = pd.read_sql_query("PRAGMA table_info('trial_values')", con)
    print('TRIAL_VALUES_SCHEMA', cols_tv[['name','type']].to_dict(orient='records'))

    # Use a subquery to fetch one objective value from trial_values (no assumption on column names beyond 'value')
    sql_trials = (
        "SELECT t.trial_id, t.state, "
        "(SELECT tv.value FROM trial_values tv WHERE tv.trial_id = t.trial_id LIMIT 1) AS value, "
        "t.number FROM trials t WHERE t.study_id=? ORDER BY t.number ASC"
    )
    df_trials = pd.read_sql_query(sql_trials, con, params=(study_id,))

    # Params
    df_params = pd.read_sql_query(
        "SELECT tp.trial_id, tp.param_name, tp.param_value FROM trial_params tp JOIN trials t ON tp.trial_id=t.trial_id WHERE t.study_id=?",
        con, params=(study_id,)
    )
    if not df_params.empty:
        df_params_piv = df_params.pivot(index='trial_id', columns='param_name', values='param_value').reset_index()
    else:
        df_params_piv = pd.DataFrame()

    # User attrs: inspect schema to find value column
    cols_attrs = pd.read_sql_query("PRAGMA table_info('trial_user_attributes')", con)
    print('TRIAL_USER_ATTRS_SCHEMA', cols_attrs[['name','type']].to_dict(orient='records'))
    # Determine value column name
    attr_cols = cols_attrs['name'].tolist()
    if 'value' in attr_cols:
        val_col = 'value'
    elif 'value_json' in attr_cols:
        val_col = 'value_json'
    else:
        # fallback to take the last column that's not trial_id or key
        val_col = [c for c in attr_cols if c not in ('trial_id','key')][-1]

    sql_attrs = f"SELECT ua.trial_id, ua.key, ua.{val_col} as value FROM trial_user_attributes ua JOIN trials t ON ua.trial_id=t.trial_id WHERE t.study_id=?"
    df_attrs = pd.read_sql_query(sql_attrs, con, params=(study_id,))
    if not df_attrs.empty:
        df_attrs_piv = df_attrs.pivot(index='trial_id', columns='key', values='value').reset_index()
    else:
        df_attrs_piv = pd.DataFrame()

    # Merge
    df = df_trials.copy()
    if not df_params_piv.empty:
        df = df.merge(df_params_piv, left_on='trial_id', right_on='trial_id', how='left')
    if not df_attrs_piv.empty:
        df = df.merge(df_attrs_piv, left_on='trial_id', right_on='trial_id', how='left')

    # Rename columns to match previous CSV style where possible
    rename_map = {}
    for col in df.columns:
        if col not in ['trial_id', 'state', 'value', 'number']:
            if col in ['min_cluster_size', 'n_neighbors']:
                rename_map[col] = f'params_{col}'
            else:
                rename_map[col] = f'user_attrs_{col}'
    df = df.rename(columns=rename_map)

    out_old = os.path.join(outdir, 'optuna_results_100_trials.csv')
    df.to_csv(out_old, index=False)
    print('WROTE_OLD', out_old, len(df))

    # Merge with current CSV if exists
    current_csv = os.path.join(outdir, 'optuna_results.csv')
    if os.path.exists(current_csv):
        df_curr = pd.read_csv(current_csv)
        df_merged = pd.concat([df_curr, df], ignore_index=True)
        merged_csv = os.path.join(outdir, 'optuna_results_merged.csv')
        df_merged.to_csv(merged_csv, index=False)
        print('WROTE_MERGED', merged_csv, len(df_merged))
    else:
        print('NO_CURRENT_CSV', current_csv)

finally:
    con.close()

print('DONE')
