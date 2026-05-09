# Migrazione Database da SQL Server A (Italiano) a PostgreSQL C (Inglese)

Questo progetto indipendente permette di migrare dati da un database SQL Server con nomi italiani (A) a un database PostgreSQL con nomi inglesi (C), rispettando l'ordine di importazione per le chiavi esterne.

## Panoramica delle Fasi

1. **Setup Ambiente**: Installa Python e dipendenze.
2. **Analisi Ordine Importazione**: Determina l'ordine corretto delle tabelle in C basato sulle FK.
3. **Configurazione Mapping**: Compila file JSON per mappare tabelle e colonne da italiano a inglese.
4. **Importazione Dati**: Esegui lo script per trasferire i dati.

## Prerequisiti

- Accesso ai database A (SQL Server) e C (PostgreSQL).
- Schema di C già creato (fornisci il file SQL dello schema, es. `schema_postgres.sql`).

## Fase 0: Setup Ambiente (per Principianti)

1. Scarica e installa Python 3.x da [python.org](https://www.python.org/downloads/).
2. Apri un terminale nella cartella del progetto.
3. Esegui `setup.bat` (doppio click su Windows) per installare dipendenze automaticamente.
   - Oppure manualmente: `pip install -r requirements.txt`.
   - Questo installa le librerie necessarie (`pyodbc`, `psycopg2-binary`).

Se non conosci Python, segui questi passi uno per uno. Se hai problemi, cerca "installare Python" su Google.

### Uso di `venv.zip` (Opzionale)

Se non riesci a installare le dipendenze con `pip` (es. rete bloccata o problemi di permessi), usa l'ambiente virtuale preconfigurato:

1. Estrai `venv.zip` nella cartella del progetto.
2. Apri un terminale nella cartella del progetto.
3. Su PowerShell esegui:
   ```powershell
   .\venv\Scripts\Activate.ps1
   ```
   Su CMD esegui:
   ```cmd
   .\venv\Scripts\activate.bat
   ```
4. Poi esegui `python main_migration.py` come descritto nelle fasi successive.

> Nota: questo ambiente è già configurato per Windows x64 con le librerie necessarie. Se sposti il progetto su un altro computer con lo stesso sistema operativo e architettura, puoi riutilizzarlo. Se cambi piattaforma, usa `python -m venv venv` e `pip install -r requirements.txt`.

## Fase 1: Analisi Ordine Importazione

1. Ottieni il file schema di C (es. copia `0.Infrastructures.Database.Schema.sql` dal progetto originale e rinominalo `schema_postgres.sql`).
2. Metti `schema_postgres.sql` nella cartella del progetto.
3. Modifica `analyze_dependencies.py` (linea ~160): cambia `'x.sql'` a `'schema_postgres.sql'`.
4. Esegui: `python analyze_dependencies.py`.
   - Output: `table_creation_order.txt` con ordine tabelle.
5. Crea `import_order.txt`: Copia da `table_creation_order.txt`, filtra solo tabelle da migrare (quelle in `table_mapping.json`).

Esempio `import_order.txt`:
```
MaintenanceType
Vendor
Dossier
ScheduledMaintenanceJob
```

## Fase 2: Configurazione Mapping

### table_mapping.json
Mappa nomi tabelle italiane (A) a inglesi (C).

Esempio:
```json
{
  "Dossier": "Dossier",
  "Fornitore": "Vendor",
  "ManutenzioneProgrammata": "ScheduledMaintenanceJob"
}
```

### tables_to_copy_ita.txt
Lista tabelle sorgente in italiano (da A).

Esempio:
```
Dossier
Fornitore
ManutenzioneProgrammata
```

### column_mapping_ita.json
Mappa colonne italiane a inglesi, per tabella.

Esempio:
```json
{
  "Dossier": {
    "DataCreazione": "CreatedDate",
    "CreatoDa": "CreatedBy"
  },
  "Fornitore": {
    "DataCreazione": "CreatedDate"
  }
}
```

### exclude_columns_ita.json
Colonne da escludere (se presenti in A ma non in C).

Esempio:
```json
{
  "Dossier": ["ColonnaInutile"]
}
```

Compila questi file confrontando schemi A e C (usa query SQL per estrarre colonne).

## Fase 3: Importazione Dati

1. Modifica connessioni in `main_migration.py`:
   - `sql_server_conn_str`: Inserisci host, DB, user, password di A.
   - `pg_conn_params`: Inserisci host, DB, user, password di C.
2. Esegui: `python main_migration.py`.
   - Leggerà `import_order.txt` per ordine.
   - Mapperà tabelle/colonne ITA→ENG.
   - Trasferirà dati in batch.

Monitora output per errori FK o mapping.

## Note
- Se cicli FK, risolvi in `import_order.txt`.
- Testa su subset dati prima.
- Backup C prima dell'import.
- Questo progetto è indipendente: puoi copiarlo in un repo separato senza dipendenze esterne. Includi `schema_postgres.sql` se vuoi un esempio.

Per aiuto, apri un issue nel tuo repo o consulta la documentazione Python.
