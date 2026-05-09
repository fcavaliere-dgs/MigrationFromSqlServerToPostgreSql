#!/usr/bin/env python3
"""
Script per analizzare le dipendenze delle foreign key nel file SQL
e determinare l'ordine corretto di creazione delle tabelle.
"""

import re
from collections import defaultdict, deque
import sys

def parse_foreign_keys(sql_file):
    """Estrae tutte le foreign key dal file SQL"""
    foreign_keys = []
    
    with open(sql_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Pattern per trovare i constraint FOREIGN KEY
    pattern = r'ADD CONSTRAINT\s+"[^"]+"\s+FOREIGN KEY\s+\("([^"]+)"\)\s+REFERENCES\s+"([^"]+)"\.?"([^"]+)"\("([^"]+)"\)'
    
    matches = re.findall(pattern, content)
    
    for match in matches:
        foreign_column = match[0]
        ref_schema = match[1]
        ref_table = match[2]
        ref_column = match[3]
        foreign_keys.append((ref_schema, ref_table, foreign_column, ref_column))
    
    return foreign_keys

def extract_tables_from_sql(sql_file):
    """Estrae tutti i nomi delle tabelle CREATE TABLE dal file SQL"""
    tables = set()
    
    with open(sql_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Pattern per trovare CREATE TABLE statements
    pattern = r'CREATE TABLE\s+"([^"]+)"\.?"([^"]+)"\s*\('
    
    matches = re.findall(pattern, content)
    
    for match in matches:
        schema = match[0]
        table = match[1]
        tables.add((schema, table))
    
    return tables

def build_dependency_graph(foreign_keys, all_tables):
    """Costruisce il grafo delle dipendenze"""
    # Grafo: table -> set di tabelle da cui dipende
    dependencies = defaultdict(set)
    # Grafo inverso: table -> set di tabelle che dipendono da essa
    dependents = defaultdict(set)
    
    # Inizializza tutte le tabelle
    for schema, table in all_tables:
        full_name = f'"{schema}"."{table}"'
        dependencies[full_name] = set()
        dependents[full_name] = set()
    
    # Aggiungi le dipendenze dalle foreign key
    for ref_schema, ref_table, foreign_col, ref_col in foreign_keys:
        ref_full_name = f'"{ref_schema}"."{ref_table}"'
        
        # Trova la tabella che contiene la foreign key
        # Questo richiede di cercare nel file SQL quale tabella ha quella colonna
        # Per semplicità, assumiamo che possiamo inferire dalla struttura
        
        # Per ora, aggiungiamo solo le dipendenze che conosciamo
        if ref_full_name in dependencies:
            # Nota: dobbiamo ancora determinare quale tabella ha la foreign key
            pass
    
    return dependencies, dependents

def parse_detailed_foreign_keys(sql_file):
    """Estrae foreign key con informazioni complete sulla tabella sorgente"""
    foreign_keys = []
    
    with open(sql_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Pattern più specifico che cattura anche la tabella che ha la foreign key
    pattern = r'ALTER TABLE ONLY\s+"([^"]+)"\.?"([^"]+)"\s+ADD CONSTRAINT\s+"[^"]+"\s+FOREIGN KEY\s+\("([^"]+)"\)\s+REFERENCES\s+"([^"]+)"\.?"([^"]+)"\("([^"]+)"\)'
    
    matches = re.findall(pattern, content)
    
    for match in matches:
        source_schema = match[0]
        source_table = match[1]
        foreign_column = match[2]
        ref_schema = match[3]
        ref_table = match[4]
        ref_column = match[5]
        
        foreign_keys.append({
            'source_schema': source_schema,
            'source_table': source_table,
            'foreign_column': foreign_column,
            'ref_schema': ref_schema,
            'ref_table': ref_table,
            'ref_column': ref_column
        })
    
    return foreign_keys

def build_complete_dependency_graph(foreign_keys, all_tables):
    """Costruisce il grafo completo delle dipendenze"""
    dependencies = defaultdict(set)
    dependents = defaultdict(set)
    
    # Inizializza tutte le tabelle
    for schema, table in all_tables:
        full_name = f'"{schema}"."{table}"'
        dependencies[full_name] = set()
        dependents[full_name] = set()
    
    # Aggiungi le dipendenze dalle foreign key
    for fk in foreign_keys:
        source_full = f'"{fk["source_schema"]}"."{fk["source_table"]}"'
        ref_full = f'"{fk["ref_schema"]}"."{fk["ref_table"]}"'
        
        if source_full in dependencies and ref_full in dependencies:
            # source_table dipende da ref_table
            dependencies[source_full].add(ref_full)
            dependents[ref_full].add(source_full)
    
    return dependencies, dependents

def topological_sort(dependencies):
    """Esegue un ordinamento topologico per determinare l'ordine di creazione"""
    # Copia le dipendenze per non modificare l'originale
    deps = {k: v.copy() for k, v in dependencies.items()}
    result = []
    
    # Trova i nodi senza dipendenze
    queue = deque([table for table, deps_set in deps.items() if not deps_set])
    
    while queue:
        # Prendi una tabella senza dipendenze
        current = queue.popleft()
        result.append(current)
        
        # Rimuovi questa tabella dalle dipendenze di tutte le altre
        for table in deps:
            if current in deps[table]:
                deps[table].remove(current)
                # Se non ha più dipendenze, aggiungila alla coda
                if not deps[table]:
                    queue.append(table)
    
    # Controlla se ci sono cicli
    remaining = [table for table, deps_set in deps.items() if deps_set]
    if remaining:
        print("ATTENZIONE: Rilevati possibili cicli nelle dipendenze:")
        for table in remaining:
            print(f"  {table} dipende da: {deps[table]}")
    
    return result

def main():
    sql_file = 'schema_postgres.sql'
    
    try:
        print("Analisi delle dipendenze delle tabelle...")
        print("=" * 50)
        
        # Estrai tabelle e foreign key
        all_tables = extract_tables_from_sql(sql_file)
        foreign_keys = parse_detailed_foreign_keys(sql_file)
        
        print(f"Tabelle trovate: {len(all_tables)}")
        print(f"Foreign key trovate: {len(foreign_keys)}")
        print()
        
        # Costruisci il grafo delle dipendenze
        dependencies, dependents = build_complete_dependency_graph(foreign_keys, all_tables)
        
        # Esegui l'ordinamento topologico
        creation_order = topological_sort(dependencies)
        
        print("ORDINE DI CREAZIONE DELLE TABELLE:")
        print("=" * 50)
        
        # Raggruppa per schema
        by_schema = defaultdict(list)
        for table in creation_order:
            # Estrai schema e nome tabella
            parts = table.replace('"', '').split('.')
            if len(parts) == 2:
                schema, table_name = parts
                by_schema[schema].append(table_name)
        
        # Stampa l'ordine per schema
        for schema in sorted(by_schema.keys()):
            print(f"\nSchema: {schema}")
            print("-" * 30)
            for i, table in enumerate(by_schema[schema], 1):
                print(f"{i:3d}. {table}")
        
        # Salva l'ordine completo in un file
        with open('table_creation_order.txt', 'w', encoding='utf-8') as f:
            f.write("ORDINE DI CREAZIONE DELLE TABELLE\n")
            f.write("=" * 50 + "\n\n")
            
            for schema in sorted(by_schema.keys()):
                f.write(f"Schema: {schema}\n")
                f.write("-" * 30 + "\n")
                for i, table in enumerate(by_schema[schema], 1):
                    f.write(f"{i:3d}. {table}\n")
                f.write("\n")
        
        print(f"\nL'ordine completo è stato salvato in 'table_creation_order.txt'")
        
        # Stampa alcune statistiche
        print("\nSTATISTICHE:")
        print("=" * 50)
        print(f"Totale tabelle: {len(creation_order)}")
        
        # Tabelle senza dipendenze (possono essere create per prime)
        no_deps = [t for t, deps in dependencies.items() if not deps]
        print(f"Tabelle senza dipendenze: {len(no_deps)}")
        
        # Tabelle con più dipendenze
        max_deps = max(len(deps) for deps in dependencies.values()) if dependencies else 0
        most_dependent = [t for t, deps in dependencies.items() if len(deps) == max_deps]
        print(f"Massimo numero di dipendenze per una tabella: {max_deps}")
        if most_dependent:
            print(f"Tabelle con più dipendenze: {[t.replace('\"', '') for t in most_dependent]}")
    
    except FileNotFoundError:
        print(f"Errore: File '{sql_file}' non trovato!")
        sys.exit(1)
    except Exception as e:
        print(f"Errore durante l'analisi: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()