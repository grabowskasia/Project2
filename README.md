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
## Część integracyjna — opis wykonanych działań

Dane wejściowe pochodzą z publicznej bazy cBioPortal — plik z danymi klinicznymi zbioru MSK Breast Cancer 2025 (3879 próbek, 25 kolumn oryginalnie).

**Napotkane problemy w danych źródłowych:**
- Niespójne zapisy tej samej wartości, np. kolumna Sex zawierała jednocześnie "Female", "FEMALE" i "female"
- Niespójne kodowanie statusu przeżycia — wartości typu "1:DECEASED" i "0:LIVING" zamiast czytelnych etykiet
- Kolumny techniczne bez wartości analitycznej — np. Study ID i Sample Class miały jedną, identyczną wartość dla wszystkich 3879 wierszy
- Kolumny zduplikowane semantycznie — np. MSI Comment powielał informację już zawartą w MSI Type, a Oncotree Code był skróconą wersją Cancer Type Detailed
- Znaczące braki danych w niektórych kolumnach, np. Metastatic Site było puste dla prawie połowy próbek (pacjenci bez przerzutów)
- Ryzyko zduplikowania danych przy wielokrotnym imporcie tego samego pliku

**Zastosowane rozwiązania:**
- Standaryzacja wartości poprzez mapowanie do jednej spójnej formy dla każdej niespójnej kolumny
- Automatyczne wykrywanie i usuwanie kolumn z tylko jedną unikalną wartością w całym zbiorze
- Ograniczenie zbioru kolumn do zdefiniowanej listy kolumn istotnych analitycznie i klinicznie
- Usuwanie duplikatów na podstawie unikalnego identyfikatora próbki (Sample ID)
- Sprawdzanie przed zapisem do bazy, czy dany rekord już istnieje — ponowny import tego samego pliku nie powoduje duplikacji ani błędu
- Pełne logowanie każdego etapu przetwarzania (wykryte problemy, wykonane zmiany, liczba załadowanych i pominiętych rekordów) zapisywane zarówno do bazy danych (tabela audytowa), jak i do pliku tekstowego z logiem

System obsługuje wiele plików jednocześnie — automatycznie skanuje wskazany folder wraz z podfolderami i przetwarza każdy znaleziony plik TSV/CSV niezależnie, kontynuując pracę nawet jeśli jeden z plików zawiera błąd.

Testowo sprawdzono również innych zbiorów danych z cBioPortal — plik został przetworzony przez HUBA bez żadnych zmian w kodzie, co potwierdza że moduł integracyjny nie jest napisany pod jeden konkretny zbiór danych.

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
