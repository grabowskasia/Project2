# Oncology Data Integration System

Oncology Database - System integracji i analizy danych klinicznych oraz genomicznych pacjentów onkologicznych z publicznych repozytoriów badawczych (cBioPortal).

## Struktura projektu

```
oncology-data-system/
├── input/                   # foldery z plikami wejściowymi (TSV/CSV)
│   └── breast_msk_2025/
├── output/
│   ├── reports/             # wykresy i raporty
│   └── huba_log.txt         # log przetwarzania HUBA
├── database/
│   └── oncology.db          # baza danych SQLite (tworzy się automatycznie)
├── src/
│   ├── huba.py              # HUBA — integracja i czyszczenie danych
│   ├── database.py          # schemat bazy danych i połączenie
│   ├── analysis.py          # analiza i wizualizacja
│   └── app.py               # UI (Streamlit)
└── README.md
```

## Instalacja i uruchomienie

1. Zainstaluj wymagane biblioteki:
```bash
pip install pandas sqlalchemy streamlit lifelines matplotlib
```

2. Umieść plik TSV z cBioPortal w folderze:
```
input/breast_msk_2025/
```

3. Uruchom aplikację:
```bash
streamlit run src/app.py
```

4. W zakładce **Import danych (HUBA)** kliknij "Uruchom HUBA" aby załadować dane do bazy.

5. Aplikacja dostępna pod adresem: `http://localhost:8501`

## Funkcjonalności

**Dashboard**
Przegląd statystyk podsumowujących bazę danych — liczba próbek, pacjentów, typów nowotworów, mediana przeżycia. Wykresy rozkładu typów nowotworu, MSI Type i liczby mutacji.

**Import danych (HUBA)**
Import plików TSV/CSV w dwóch trybach: wskazanie folderu z plikami lub wgrywanie plików pojedynczo przez interfejs. Moduł automatycznie waliduje pliki, standaryzuje niespójne wartości, usuwa redundantne kolumny i duplikaty, a następnie ładuje dane do bazy SQLite. Pomija rekordy już istniejące w bazie.

**Przeglądanie i filtrowanie**
Odpytywanie bazy według typu nowotworu, płci, typu próbki, MSI Type i Somatic Status. Eksport wyników do pliku CSV.

**Analiza przeżycia**
Generowanie krzywych przeżycia Kaplana-Meiera z możliwością grupowania pacjentów według wybranej zmiennej (typ nowotworu, MSI Type, typ próbki). Eksport wykresu do PNG.

**Log importu**
Historia wszystkich operacji importu — audit trail z datą, nazwą pliku, liczbą załadowanych rekordów i statusem operacji.

## Dane

Dane pochodzą z publicznej bazy **cBioPortal** (cbioportal.org):
- MSK Breast Cancer 2025 (breast_msk_2025) — 3879 próbek, 19 typów raka piersi

## Wykorzystanie narzędzi i modeli AI

W projekcie wykorzystano model Claude (Anthropic) na następujących etapach:

- Projektowanie architektury systemu 
- Analiza i interpretacja struktury danych wejściowych z cBioPortal (identyfikacja kolumn redundantnych, niespójności w wartościach)
- Pisanie i debugowanie kodu wszystkich modułów (HUBA, database, analysis, app)
- Przygotowanie dokumentacji i instrukcji uruchomienia