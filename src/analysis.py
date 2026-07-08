"""
Analiza - zapytania do bazy, statystyki i krzywe przeżycia
"""

import pandas as pd
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use("Agg")  # dla Streamlit)
from lifelines import KaplanMeierFitter
from sqlalchemy import text
import os

OUTPUT_DIR = "output"


def get_all_patients(engine) -> pd.DataFrame:
    """zwraca wszystkich pacjentów z bazy"""
    return pd.read_sql("SELECT * FROM patients", con=engine)


def get_import_log(engine) -> pd.DataFrame:
    """zwraca historię importów"""
    return pd.read_sql("SELECT * FROM import_log ORDER BY imported_at DESC", con=engine)


def filter_patients(
    engine,
    cancer_type: str = None,
    sex: str = None,
    sample_type: str = None,
    msi_type: str = None,
    somatic_status: str = None,
) -> pd.DataFrame:
    """filtruje pacjentów po podanych kryteriach"""
    query = "SELECT * FROM patients WHERE 1=1"
    params = {}

    if cancer_type:
        query += ' AND "Cancer Type Detailed" = :cancer_type'
        params["cancer_type"] = cancer_type
    if sex:
        query += ' AND "Sex" = :sex'
        params["sex"] = sex
    if sample_type:
        query += ' AND "Sample Type" = :sample_type'
        params["sample_type"] = sample_type
    if msi_type:
        query += ' AND "MSI Type" = :msi_type'
        params["msi_type"] = msi_type
    if somatic_status:
        query += ' AND "Somatic Status" = :somatic_status'
        params["somatic_status"] = somatic_status

    with engine.connect() as conn:
        return pd.read_sql(text(query), con=conn, params=params)


def get_unique_values(engine, column: str) -> list:
    """oddaje unikalne wartości dla danej kolumny - wypełnienie filtrów w UI"""
    with engine.connect() as conn:
        result = conn.execute(
            text(f'SELECT DISTINCT "{column}" FROM patients WHERE "{column}" IS NOT NULL ORDER BY "{column}"')
        )
        return [row[0] for row in result]


def plot_cancer_type_distribution(df: pd.DataFrame, save_path: str = None) -> str:
    """wykres słupkowy - rozkład typów nowotworów"""
    counts = df["Cancer Type Detailed"].value_counts().head(10)

    fig, ax = plt.subplots(figsize=(10, 5))
    counts.plot(kind="barh", ax=ax, color="#2E86AB")
    ax.set_title("Rozkład typów nowotworu (top 10)", fontsize=14, fontweight="bold")
    ax.set_xlabel("Liczba próbek")
    ax.set_ylabel("")
    ax.invert_yaxis()
    plt.tight_layout()

    path = save_path or os.path.join(OUTPUT_DIR, "reports", "cancer_type_distribution.png")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def plot_msi_distribution(df: pd.DataFrame, save_path: str = None) -> str:
    """wykres kołowy - rozkład MSI Type"""
    counts = df["MSI Type"].value_counts().dropna()

    fig, ax = plt.subplots(figsize=(6, 6))
    colors = ["#2E86AB", "#A23B72", "#F18F01", "#C73E1D"]
    counts.plot(kind="pie", ax=ax, autopct="%1.1f%%", colors=colors[:len(counts)], startangle=90)
    ax.set_title("Rozkład MSI Type", fontsize=14, fontweight="bold")
    ax.set_ylabel("")
    plt.tight_layout()

    path = save_path or os.path.join(OUTPUT_DIR, "reports", "msi_distribution.png")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def plot_mutation_count(df: pd.DataFrame, save_path: str = None) -> str:
    """histogram dla liczby mutacji"""
    data = df["Mutation Count"].dropna()

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.hist(data, bins=30, color="#2E86AB", edgecolor="white")
    ax.set_title("Rozkład liczby mutacji na próbkę", fontsize=14, fontweight="bold")
    ax.set_xlabel("Liczba mutacji")
    ax.set_ylabel("Liczba próbek")
    plt.tight_layout()

    path = save_path or os.path.join(OUTPUT_DIR, "reports", "mutation_count.png")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def plot_kaplan_meier(
    df: pd.DataFrame,
    group_col: str = None,
    group_values: list = None,
    title: str = "Krzywa przeżycia Kaplana-Meiera",
    save_path: str = None,
) -> str:
    """krzywa przeżycia Kaplana-Meiera, jeśli są group_col i group_values - porównuje grupy """
    df = df.dropna(subset=["Overall Survival (Months)", "Overall Survival Status"]).copy()
    df["event"] = df["Overall Survival Status"].apply(lambda x: 1 if x == "Deceased" else 0)

    fig, ax = plt.subplots(figsize=(10, 6))
    colors = ["#2E86AB", "#A23B72", "#F18F01", "#C73E1D", "#44BBA4"]

    kmf = KaplanMeierFitter()

    if group_col and group_values:
        for i, val in enumerate(group_values):
            subset = df[df[group_col] == val]
            if len(subset) < 5:
                continue
            kmf.fit(
                subset["Overall Survival (Months)"],
                event_observed=subset["event"],
                label=f"{val} (n={len(subset)})",
            )
            kmf.plot_survival_function(ax=ax, ci_show=True, color=colors[i % len(colors)])
    else:
        kmf.fit(
            df["Overall Survival (Months)"],
            event_observed=df["event"],
            label=f"Wszyscy pacjenci (n={len(df)})",
        )
        kmf.plot_survival_function(ax=ax, ci_show=True, color=colors[0])

    ax.set_title(title, fontsize=14, fontweight="bold")
    ax.set_xlabel("Czas przeżycia (miesiące)")
    ax.set_ylabel("Prawdopodobieństwo przeżycia")
    ax.set_ylim(0, 1.05)
    ax.legend(loc="upper right")
    ax.grid(True, alpha=0.3)
    plt.tight_layout()

    path = save_path or os.path.join(OUTPUT_DIR, "reports", "kaplan_meier.png")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def get_summary_stats(df: pd.DataFrame) -> dict:
    """podstawowe statystyki podsumowujące zbiór danych"""
    return {
        "Liczba próbek": len(df),
        "Liczba unikalnych pacjentów": df["Patient ID"].nunique() if "Patient ID" in df.columns else "-",
        "Typy nowotworów": df["Cancer Type Detailed"].nunique() if "Cancer Type Detailed" in df.columns else "-",
        "Mediana mutacji": round(df["Mutation Count"].median(), 1) if "Mutation Count" in df.columns else "-",
        "Mediana przeżycia (mies.)": round(df["Overall Survival (Months)"].median(), 1) if "Overall Survival (Months)" in df.columns else "-",
        "Odsetek zgonów": f"{round(df[df['Overall Survival Status'] == 'Deceased'].shape[0] / len(df) * 100, 1)}%" if "Overall Survival Status" in df.columns else "-",
    }
