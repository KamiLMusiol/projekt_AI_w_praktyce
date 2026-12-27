# Tryb Test

Ocena detektora na danych z etykietami (ground truth). Tryb Real nie korzysta
z niczego z tego folderu.

Poza folderem sa tylko dwie zmiany:
- `app.py` - wywolanie `tryb.przelacznik()` i dodatkowa zakladka Walidacja w trybie Test
  (pozostale zakladki sa te same co w Real),
- `backend_ml_llm/anomaly_d.py` - parametry `z_wynikami` (ciagle wyniki modeli, do
  ROC-AUC i PR-AUC) i `cechy_kroczace` (wylaczenie cech kroczacych). Domyslnie
  wylaczone, wiec tryb Real liczy tak samo jak wczesniej.

| Plik | Co robi |
|---|---|
| `tryb.py` | przelacznik Real/Test i zakladka Walidacja |
| `walidacja.py` | metryki: ROC-AUC, PR-AUC, precision, recall, F1, macierz pomylek, recall wg typu bledu |
| `zakladka_walidacja.py` | zakladka Walidacja |
| `wstrzyknij_anomalie.py` | wstawia do danych panelowych bledy z etykietami |
| `ocena.py` | walidacja z terminala (to samo co zakladka) |
| `zadania.py` | odtworzenie calej walidacji: `adbench`, `panel`, `detekcja` |
| `sprawdz_raport.py` | sprawdza, czy raport modelu jezykowego zgadza sie z danymi |

## Dane

- zwykle tabele: ADBench (https://github.com/Minqi824/ADBench, pliki `.npz`)
  i ODDS (https://odds.cs.stonybrook.edu, pliki `.mat`) - wgrywane wprost w trybie Test,
- dane panelowe: szwedzkie gminy ze wstawionymi bledami - opis i komenda w `data/Readme.md`.

## Wyniki

Gotowe wyniki walidacji i wnioski: [`../wyniki/README.md`](../wyniki/README.md).
Odtworzenie: `python3 tryb_test/zadania.py` z katalogu `anomaly_detector`.
