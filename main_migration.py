import pyodbc
import psycopg2
from psycopg2.extras import execute_values
from datetime import datetime, date
import json

# --- Configurazioni connessione SQL Server (A) ---
sql_server_conn_str = (
    "DRIVER={ODBC Driver 17 for SQL Server};"
    "SERVER=your_sql_server_host;"  # Modifica con host di A
    "DATABASE=your_database_A;"      # Modifica con DB di A
    "UID=your_username;"
    "PWD=your_password;"
)

# --- Configurazioni connessione PostgreSQL (C) ---
pg_conn_params = {
    "host": "your_postgres_host",     # Modifica con host di C
    "port": 5432,
    "dbname": "your_database_C",      # Modifica con DB di C
    "user": "your_username",
    "password": "your_password"
}

# --- Parametri di batch ---
BATCH_SIZE = 1000  # numero di righe per batch

# --- Schemi ---
source_schema = "A2A"  # Schema in A
target_schema = "A2A"  # Schema in C

# --- Funzione di normalizzazione ---
def normalize_key(val):
    if val is None:
        return None
    return str(val).strip().lower()

# --- Funzione di conversione valori in UTF-8 ---
def convert_row(row):
    new_row = []
    for val in row:
        if isinstance(val, pyodbc.Row):
            val = str(val)
        if isinstance(val, bytes):
            val = val.decode('latin1')
        if isinstance(val, str):
            val = val.replace('\x00', '')
        new_row.append(val)
    return tuple(new_row)

# --- Lettura configurazioni da file esterni ---
with open("import_order.txt") as f:
    import_order = [line.strip() for line in f if line.strip()]

with open("table_mapping.json") as f:
    table_mapping = json.load(f)

with open("tables_to_copy_ita.txt") as f:
    tables_to_copy = [line.strip() for line in f if line.strip()]

with open("exclude_columns_ita.json") as f:
    exclude_columns = json.load(f)

with open("column_mapping_ita.json") as f:
    column_mapping = json.load(f)

# Crea mapping inverso: target_table -> source_table
table_mapping_inverse = {v: k for k, v in table_mapping.items()}

# --- Avvio trasferimento ---
with pyodbc.connect(sql_server_conn_str) as sql_conn, psycopg2.connect(**pg_conn_params) as pg_conn:
    sql_cursor = sql_conn.cursor()
    pg_cursor = pg_conn.cursor()

    # Mappa i MaintenanceType esistenti in Postgres
    pg_cursor.execute(f'SELECT "Id", "MaintenanceTypeId" FROM "{target_schema}"."MaintenanceType"')
    maintenance_type_map = {normalize_key(row[1]): row[0] for row in pg_cursor.fetchall()}

    for target_table in import_order:
        source_table = table_mapping_inverse.get(target_table, target_table)
        if source_table not in tables_to_copy:
            continue  # Salta se non nella lista sorgente

        print(f"Trasferimento tabella {source_table} -> {target_table}...")

        # Lettura dati SQL Server
        sql_cursor.execute(f"SELECT * FROM {source_schema}.{source_table}")
        all_columns = [c[0] for c in sql_cursor.description]

        # Escludi eventuali colonne
        cols = [c for c in all_columns if c not in exclude_columns.get(source_table, [])]

        # Applica eventuale mappatura colonne
        mapped_cols = [column_mapping.get(source_table, {}).get(c, c) for c in cols]

        # Costruzione query INSERT
        cols_str = ', '.join([f'"{c}"' for c in mapped_cols])
        insert_query = f'INSERT INTO "{target_schema}"."{target_table}" ({cols_str}) VALUES %s'

        batch = []
        total_inserted = 0

        for row in sql_cursor:
            converted = convert_row(row)

            values_to_insert = []
            for c in cols:
                val = converted[all_columns.index(c)]

                # Se è ScheduledMaintenanceJob: trasformazione ScheduledMaintenanceType → MaintenanceTypeId
                if target_table == "ScheduledMaintenanceJob" and c == "ScheduledMaintenanceType":
                    key = normalize_key(val)
                    maintenance_type_id = maintenance_type_map.get(key)
                    val = maintenance_type_id

                # CreatedBy NULL -> System
                if c == "CreatedBy" and val is None:
                    val = "System"

                # CreatedDate NULL -> datetime corrente
                if c == "CreationDate" and val is None:
                    val = datetime.now()
                    
                # Trim stringhe
                if isinstance(val, str):
                    val = val.strip()
                
                values_to_insert.append(val)

            batch.append(tuple(values_to_insert))

            if len(batch) >= BATCH_SIZE:
                execute_values(pg_cursor, insert_query, batch)
                pg_conn.commit()
                total_inserted += len(batch)
                print(f"Inserite {total_inserted} righe...")
                batch = []

        if batch:
            execute_values(pg_cursor, insert_query, batch)
            pg_conn.commit()
            total_inserted += len(batch)
            print(f"Inserite {total_inserted} righe in totale")

        print(f"Trasferimento tabella {source_table} completato!\n")

print("Trasferimento di tutte le tabelle completato!")