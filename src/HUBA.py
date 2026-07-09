"""
HUBA - Hybrid Unified Batch Analyzer - walidacja, czyszczenie i ładowanie danych do bazy
"""

import os
import pandas as pd
from datetime import datetime
from database import get_engine, init_db, log_import
from sqlalchemy import text


# kolumny które zostają (reszta jest usuwana)
COLUMNS_TO_KEEP = [
    "Patient ID",
    "Sample ID",
    "Cancer Type Detailed",
    "Sex",
    "Race",
    "Ethnicity",
    "Sample Type",
    "Metastatic Site",
    "Somatic Status",
    "MSI Type",
    "MSI Score",
    "Mutation Count",
    "Fraction Genome Altered",
    "Tumor Purity",
    "Overall Survival (Months)",
    "Overall Survival Status",
]

# identyfikacja niespójnych wartości aby je ujednolicić
STANDARDIZE_MAP = {
    "Sex": {
        "FEMALE": "Female",
        "MALE": "Male",
        "female": "Female",
        "male": "Male",
    },
    "Primary Tumor Site": {
        "breast": "Breast",
    },
    "Race": {
        "WHITE": "White",
        "BLACK": "Black",
        "ASIAN": "Asian",
    },
    "Overall Survival Status": {
        "1:DECEASED": "Deceased",
        "0:LIVING": "Living",
    },
}


def scan_input_folder(input_path: str) -> list[str]:
    """skanuje folder wejściowy i zwraca listę plików TSV/CSV"""
    files = []
    for root, _, filenames in os.walk(input_path):
        for fname in filenames:
            # print(fname)
            if fname.endswith(".tsv") or fname.endswith(".csv"):
                files.append(os.path.join(root, fname))
    return files


def validate_file(df: pd.DataFrame, filepath: str) -> list[str]:
    """sprawdza poprawność plików, zwraca listę ostrzeżeń"""
    warnings = []

    required = ["Patient ID", "Sample ID", "Overall Survival (Months)", "Overall Survival Status"]
    missing = [col for col in required if col not in df.columns]
    if missing:
        warnings.append(f"Brakuje kluczowych kolumn: {missing}")

    if len(df) == 0:
        warnings.append("Plik jest pusty")

    for col in ["Patient ID", "Sample ID"]:
        if col in df.columns and df[col].isna().sum() > 0:
            warnings.append(f"Kolumna '{col}' ma {df[col].isna().sum()} brakujących wartości")

    return warnings


def standardize(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """ujednolica wartości w kolumnach, zwraca df i listę zmian"""
    changes = []

    for col, mapping in STANDARDIZE_MAP.items():
        if col not in df.columns:
            continue
        before = df[col].value_counts().to_dict()
        df[col] = df[col].replace(mapping)
        after = df[col].value_counts().to_dict()
        if before != after:
            changes.append(f"Kolumna '{col}': ujednolicono wartości ({mapping})")

    return df, changes


def remove_redundant_columns(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """Usuwa kolumny redundantne lub bez wartości analitycznej."""
    removed = []

    for col in list(df.columns):
        if df[col].nunique() == 1:
            df = df.drop(columns=[col])
            removed.append(f"Usunięto '{col}' - tylko jedna unikalna wartość")

    cols_present = [c for c in COLUMNS_TO_KEEP if c in df.columns]
    dropped = [c for c in df.columns if c not in cols_present]
    for c in dropped:
        removed.append(f"Usunięto '{c}' - kolumna techniczna lub redundantna")
    df = df[cols_present]

    return df, removed


def clean_data(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """czyści dane: usuwa duplikaty, obsługuje braki itd., zwraca df i raport"""
    report = {}

    dupes_before = len(df)
    df = df.drop_duplicates(subset=["Sample ID"])
    report["duplikaty_usuniete"] = dupes_before - len(df)

    missing_report = {}
    for col in df.columns:
        n_missing = df[col].isna().sum()
        if n_missing > 0:
            missing_report[col] = n_missing
    report["braki_danych"] = missing_report

    if "Tumor Purity" in df.columns:
        df["Tumor Purity"] = pd.to_numeric(df["Tumor Purity"], errors="coerce")

    return df, report


def load_to_database(df: pd.DataFrame, engine) -> tuple[int, int]:
    """
    ładuje oczyszczone dane do bazy SQLite
    pomija rekordy które już istnieją (na podstawie Sample ID)
    zwraca - liczba załadowanych, liczba pominiętych
    """
    with engine.connect() as conn:
        existing = pd.read_sql('SELECT "Sample ID" FROM patients', con=conn)
        existing_ids = set(existing["Sample ID"].tolist())

    df_new = df[~df["Sample ID"].isin(existing_ids)]
    skipped = len(df) - len(df_new)

    if len(df_new) == 0:
        return 0, skipped

    df_new.to_sql("patients", con=engine, if_exists="append", index=False)
    return len(df_new), skipped


def run_huba(input_path: str, output_log_path: str = "output/huba_log.txt"):
    """główna funkcja HUBA - przetwarza wszystkie pliki z folderu wejściowego"""

    engine = get_engine()
    init_db(engine)

    files = scan_input_folder(input_path)

    if not files:
        print(f"Brak plików TSV/CSV w folderze: {input_path}")
        return

    print(f"\n{'='*60}")
    print(f"HUBA - start przetwarzania: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Znaleziono {len(files)} plik(ów) do przetworzenia")
    print(f"{'='*60}\n")

    log_lines = []

    for filepath in files:
        fname = os.path.basename(filepath)
        print(f"▶ Przetwarzanie: {fname}")
        log_lines.append(f"\n--- {fname} ---")

        try:
            sep = "\t" if filepath.endswith(".tsv") else ","
            df = pd.read_csv(filepath, sep=sep)
            print(f"  Wczytano: {len(df)} wierszy, {len(df.columns)} kolumn")
            log_lines.append(f"Wczytano: {len(df)} wierszy, {len(df.columns)} kolumn")

            warnings = validate_file(df, filepath)
            if warnings:
                for w in warnings:
                    print(f"  ⚠ {w}")
                    log_lines.append(f"OSTRZEŻENIE: {w}")

            df, changes = standardize(df)
            for c in changes:
                print(f"  ✓ {c}")
                log_lines.append(c)

            df, removed = remove_redundant_columns(df)
            for r in removed:
                log_lines.append(r)
            print(f"  ✓ Usunięto {len(removed)} redundantnych kolumn")

            df, clean_report = clean_data(df)
            print(f"  ✓ Usunięto duplikatów: {clean_report['duplikaty_usuniete']}")
            if clean_report["braki_danych"]:
                log_lines.append(f"Braki danych: {clean_report['braki_danych']}")

            n_loaded, n_skipped = load_to_database(df, engine)

            if n_skipped > 0:
                print(f"  ℹ Pominięto {n_skipped} rekordów (już istnieją w bazie)")
                log_lines.append(f"Pominięto {n_skipped} rekordów (już istnieją w bazie)")

            print(f"  ✓ Załadowano do bazy: {n_loaded} rekordów")
            log_lines.append(f"Załadowano do bazy: {n_loaded} rekordów")

            log_import(engine, fname, n_loaded, status="OK")

        except Exception as e:
            print(f"  ✗ Błąd: {e}")
            log_lines.append(f"BŁĄD: {e}")
            log_import(engine, fname, 0, status=f"BŁĄD: {e}")

    os.makedirs(os.path.dirname(output_log_path), exist_ok=True)
    with open(output_log_path, "w", encoding="utf-8") as f:
        f.write(f"HUBA Log - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("\n".join(log_lines))

    print(f"\n{'='*60}")
    print(f"HUBA - zakończono. Log zapisano: {output_log_path}")
    print(f"{'='*60}\n")


# if __name__ == "__main__":
#    run_huba(input_path="temp") # path to directory
