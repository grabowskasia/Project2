"""
UI - Streamlit
Uruchomienie: streamlit run src/app.py
"""
import streamlit as st
import pandas as pd
import os
import sys
import shutil

# dodaj folder src do ścieżki
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database import get_engine, init_db
from analysis import (
    get_all_patients,
    get_import_log,
    filter_patients,
    get_unique_values,
    get_summary_stats,
    plot_cancer_type_distribution,
    plot_msi_distribution,
    plot_mutation_count,
    plot_kaplan_meier,
)
from HUBA import run_huba

#  widok strony
st.set_page_config(
    page_title="Oncology Data System",
    page_icon="🧬",
    layout="wide",
)

engine = get_engine()
init_db(engine)

# pasek boczny
st.sidebar.title("🧬 Oncology Data System")
st.sidebar.markdown("---")
page = st.sidebar.radio(
    "Nawigacja",
    ["Dashboard", "Import danych (HUBA)", "Przeglądanie i filtrowanie", "Analiza przeżycia", "Log importu"],
)

# dashboard
if page == "Dashboard":
    st.title("Dashboard")
    st.markdown("Przegląd danych w bazie.")

    df = get_all_patients(engine)

    if df.empty:
        st.warning("Baza jest pusta. Przejdź do zakładki **Import danych (HUBA)** żeby załadować dane.")
    else:
        stats = get_summary_stats(df)
        cols = st.columns(len(stats))
        for col, (label, value) in zip(cols, stats.items()):
            col.metric(label, value)

        st.markdown("---")
        col1, col2 = st.columns(2)

        with col1:
            st.subheader("Rozkład typów nowotworu")
            path = plot_cancer_type_distribution(df)
            st.image(path)

        with col2:
            st.subheader("Rozkład MSI Type")
            path = plot_msi_distribution(df)
            st.image(path)

        st.subheader("Rozkład liczby mutacji")
        path = plot_mutation_count(df)
        st.image(path)


# import danych (HUBA)

elif page == "Import danych (HUBA)":
    st.title("Import danych — moduł HUBA")

    import_mode = st.radio(
        "Wybierz sposób importu",
        ["📁 Wskaż folder z plikami", "📄 Wgraj pliki pojedynczo"],
        horizontal=True,
    )

    # folder z plikami
    if import_mode == "📁 Wskaż folder z plikami":
        st.markdown("Podaj ścieżkę do folderu zawierającego pliki TSV/CSV.")
        input_path = st.text_input("Ścieżka do folderu wejściowego", value="input")

        if st.button("▶ Uruchom HUBA", type="primary", key="huba_folder"):
            if not os.path.exists(input_path):
                st.error(f"Folder nie istnieje: {input_path}")
            else:
                log_path = "output/huba_log.txt"
                with st.spinner("HUBA przetwarza dane..."):
                    run_huba(input_path=input_path, output_log_path=log_path)

                st.success("Import zakończony!")

                if os.path.exists(log_path):
                    with open(log_path, encoding="utf-8") as f:
                        log_content = f.read()
                    st.subheader("Log przetwarzania")
                    st.code(log_content, language="text")

    # pojedyncze pliki
    else:
        st.markdown("Wgraj pliki TSV/CSV z danymi klinicznymi.")

        if "uploaded_files" not in st.session_state:
            st.session_state.uploaded_files = []

        # wyświetlanie już dodanych plików
        if st.session_state.uploaded_files:
            st.subheader(f"Dodane pliki ({len(st.session_state.uploaded_files)})")
            for i, uf in enumerate(st.session_state.uploaded_files):
                col1, col2 = st.columns([4, 1])
                col1.markdown(f"📄 **{uf['name']}** ({uf['size']:.0f} KB)")
                if col2.button("✕ Usuń", key=f"remove_{i}"):
                    st.session_state.uploaded_files.pop(i)
                    st.rerun()
            st.markdown("---")

        # dodanie kolejnego pliku
        new_file = st.file_uploader(
            "Dodaj plik (TSV lub CSV)",
            type=["tsv", "csv"],
            key=f"uploader_{len(st.session_state.uploaded_files)}",
        )

        if new_file is not None:
            existing_names = [uf["name"] for uf in st.session_state.uploaded_files]
            if new_file.name not in existing_names:
                st.session_state.uploaded_files.append({
                    "name": new_file.name,
                    "size": new_file.size / 1024,
                    "data": new_file.getvalue(),
                })
                st.rerun()
            else:
                st.warning(f"Plik **{new_file.name}** został już dodany.")

        # uruchomienie HUBA
        if st.session_state.uploaded_files:
            st.markdown("---")
            if st.button("Uruchom HUBA", type="primary", key="huba_upload"):
                # czuszczenie folderu tymczasowego przed zapisaniem
                temp_input = "input/_uploaded"
                if os.path.exists(temp_input):
                    shutil.rmtree(temp_input)
                os.makedirs(temp_input, exist_ok=True)

                # zapisanie tylko wgranych plików
                for uf in st.session_state.uploaded_files:
                    filepath = os.path.join(temp_input, uf["name"])
                    with open(filepath, "wb") as out:
                        out.write(uf["data"])

                files_count = len(st.session_state.uploaded_files)
                log_path = "output/huba_log.txt"

                with st.spinner("HUBA przetwarza dane..."):
                    run_huba(input_path=temp_input, output_log_path=log_path)

                # czyszczenie po imporcie
                shutil.rmtree(temp_input)
                st.session_state.uploaded_files = []

                st.success(f"Import zakończony! Przetworzono {files_count} plik(ów).")

                if os.path.exists(log_path):
                    with open(log_path, encoding="utf-8") as lf:
                        log_content = lf.read()
                    st.subheader("Log przetwarzania")
                    st.code(log_content, language="text")

# przeglądanie i filtrowanie

elif page == "Przeglądanie i filtrowanie":
    st.title("Przeglądanie i filtrowanie danych")

    df_all = get_all_patients(engine)
    if df_all.empty:
        st.warning("Baza jest pusta. Najpierw zaimportuj dane.")
    else:
        st.sidebar.markdown("### Filtry")

        cancer_types = ["Wszystkie"] + get_unique_values(engine, "Cancer Type Detailed")
        selected_cancer = st.sidebar.selectbox("Typ nowotworu", cancer_types)

        sexes = ["Wszystkie"] + get_unique_values(engine, "Sex")
        selected_sex = st.sidebar.selectbox("Płeć", sexes)

        sample_types = ["Wszystkie"] + get_unique_values(engine, "Sample Type")
        selected_sample = st.sidebar.selectbox("Typ próbki", sample_types)

        msi_types = ["Wszystkie"] + get_unique_values(engine, "MSI Type")
        selected_msi = st.sidebar.selectbox("MSI Type", msi_types)

        somatic = ["Wszystkie"] + get_unique_values(engine, "Somatic Status")
        selected_somatic = st.sidebar.selectbox("Somatic Status", somatic)

        df = filter_patients(
            engine,
            cancer_type=None if selected_cancer == "Wszystkie" else selected_cancer,
            sex=None if selected_sex == "Wszystkie" else selected_sex,
            sample_type=None if selected_sample == "Wszystkie" else selected_sample,
            msi_type=None if selected_msi == "Wszystkie" else selected_msi,
            somatic_status=None if selected_somatic == "Wszystkie" else selected_somatic,
        )

        st.markdown(f"**Znaleziono {len(df)} rekordów**")
        st.dataframe(df, use_container_width=True)

        # eksport do CSV
        csv = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="⬇ Pobierz wyniki jako CSV",
            data=csv,
            file_name="filtered_results.csv",
            mime="text/csv",
        )

# przeżycie

elif page == "Analiza przeżycia":
    st.title("Analiza przeżycia - krzywa Kaplana-Meiera")

    df = get_all_patients(engine)
    if df.empty:
        st.warning("Baza jest pusta. Najpierw zaimportuj dane.")
    else:
        st.markdown("Wybierz zmienną grupującą aby porównać przeżycie między grupami.")

        group_options = {
            "Brak grupowania (wszyscy pacjenci)": None,
            "Typ nowotworu": "Cancer Type Detailed",
            "MSI Type": "MSI Type",
            "Typ próbki": "Sample Type",
            "Somatic Status": "Somatic Status",
        }

        selected_group_label = st.selectbox("Grupuj według", list(group_options.keys()))
        group_col = group_options[selected_group_label]

        group_values = None
        if group_col:
            available = get_unique_values(engine, group_col)
            group_values = st.multiselect(
                f"Wybierz wartości ({group_col})",
                available,
                default=available[:3] if len(available) >= 3 else available,
            )

        if st.button("▶ Generuj krzywą", type="primary"):
            with st.spinner("Generowanie wykresu..."):
                title = (
                    f"Krzywa przeżycia - {selected_group_label}"
                    if group_col
                    else "Krzywa przeżycia - wszyscy pacjenci"
                )
                path = plot_kaplan_meier(
                    df,
                    group_col=group_col,
                    group_values=group_values if group_values else None,
                    title=title,
                )
            st.image(path)

            with open(path, "rb") as f:
                st.download_button(
                    label="⬇ Pobierz wykres (PNG)",
                    data=f,
                    file_name="kaplan_meier.png",
                    mime="image/png",
                )


# log importu

elif page == "Log importu":
    st.title("Historia importów")
    st.markdown("Audit trail - wszystkie operacje importu danych.")

    log_df = get_import_log(engine)

    if log_df.empty:
        st.info("Brak historii importów. Uruchom moduł HUBA żeby załadować dane.")
    else:
        st.dataframe(log_df, use_container_width=True)

        csv = log_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="⬇ Pobierz log jako CSV",
            data=csv,
            file_name="import_log.csv",
            mime="text/csv",
        )