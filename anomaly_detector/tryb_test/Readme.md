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
| `pobierz_bdl.py` | pobiera dane panelowe z BDL GUS |
| `wstrzyknij_anomalie.py` | wstawia do danych panelowych bledy z etykietami |
| `ocena.py` | walidacja z terminala (to samo co zakladka) |

## Dane

- zwykle tabele: ADBench (https://github.com/Minqi824/ADBench, pliki `.npz`)
  i ODDS (https://odds.cs.stonybrook.edu, pliki `.mat`) - wgrywane wprost w trybie Test,
- dane panelowe: BDL GUS ze wstawionymi bledami:

```bash
cd tryb_test
python3 pobierz_bdl.py szukaj "dochody"
python3 pobierz_bdl.py pobierz ID1 ID2 --poziom 6 --od 2010 --do 2023 --wyjscie bdl.csv
python3 wstrzyknij_anomalie.py bdl.csv bdl_gt.csv --odsetek 0.03
```
