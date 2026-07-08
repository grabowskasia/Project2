"""
Baza danych - SQLite, schemat tabel, log importu
"""

from sqlalchemy import create_engine, text
from datetime import datetime
import os

DB_PATH = "database/oncology.db"


def get_engine():
    """połączenie z bazą SQLite"""
    os.makedirs("database", exist_ok=True)
    return create_engine(f"sqlite:///{DB_PATH}", echo=False)


def init_db(engine):
    """tworzy tabele jeśli jeszcze ich nie ma"""
    with engine.connect() as conn:

        # Tabela pacjentów / próbek
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS patients (
                "Sample ID"                  TEXT PRIMARY KEY,
                "Patient ID"                 TEXT,
                "Cancer Type Detailed"       TEXT,
                "Sex"                        TEXT,
                "Race"                       TEXT,
                "Ethnicity"                  TEXT,
                "Sample Type"                TEXT,
                "Metastatic Site"            TEXT,
                "Somatic Status"             TEXT,
                "MSI Type"                   TEXT,
                "MSI Score"                  REAL,
                "Mutation Count"             REAL,
                "Fraction Genome Altered"    REAL,
                "Tumor Purity"               REAL,
                "Overall Survival (Months)"  REAL,
                "Overall Survival Status"    TEXT
            )
        """))

        # Tabela logów (audit trail)
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS import_log (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                filename    TEXT,
                imported_at TEXT,
                records     INTEGER,
                status      TEXT
            )
        """))

        conn.commit()


def log_import(engine, filename: str, records: int, status: str):
    """zapisuje do logu"""
    with engine.connect() as conn:
        conn.execute(text("""
            INSERT INTO import_log (filename, imported_at, records, status)
            VALUES (:filename, :imported_at, :records, :status)
        """), {
            "filename": filename,
            "imported_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "records": records,
            "status": status,
        })
        conn.commit()
