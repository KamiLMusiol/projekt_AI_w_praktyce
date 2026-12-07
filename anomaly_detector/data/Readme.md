# Dane

Wszystkie komendy uruchamiamy z katalogu `anomaly_detector/`.

| Folder | Co zawiera | Tryb aplikacji |
|---|---|---|
| `data/*.csv` | male pliki testowe z poczatku projektu | Real |
| `data/real/` | prawdziwe dane bez etykiet (Rdatasets) | Real |
| `data/benchmark/` | dane z etykietami anomalii (ADBench, ODDS, dane ze wstawionymi bledami) | Test |

## data/benchmark - dane z etykietami (tryb Test)

### ADBench - zwykle tabele

Zrodlo: https://github.com/Minqi824/ADBench (Han i in., *ADBench: Anomaly Detection
Benchmark*, NeurIPS 2022). Pliki `.npz` (`X` = dane, `y` = etykieta, 1 = anomalia)
wgrywa sie wprost w trybie Test polem "Benchmark z etykietami".

```bash
mkdir -p data/benchmark && cd data/benchmark
B=https://raw.githubusercontent.com/Minqi824/ADBench/main/adbench/datasets/Classical
for f in 9_census 5_campaign 11_donors 6_cardio 38_thyroid 2_annthyroid; do curl -L -o $f.npz $B/$f.npz; done
cd ../..
```

| Plik | Co to jest |
|---|---|
| `9_census.npz` | ankieta U.S. Census Bureau (CPS 1994-95), anomalia = rzadsza klasa (dochod > 50 tys. USD) |
| `5_campaign.npz` | kampania marketingowa banku |
| `11_donors.npz` | darczyncy |
| `6_cardio.npz`, `38_thyroid.npz`, `2_annthyroid.npz` | klasyczne male zbiory, latwe do porownania z literatura |

Uwaga: w ADBench "anomalia" to rzadsza klasa w zbiorze, a nie blad w danych.

### ODDS - zwykle tabele (opcjonalnie)

Zrodlo: https://odds.cs.stonybrook.edu (Rayana, *ODDS Library*, Stony Brook University, 2016).
Pliki `.mat` pobiera sie recznie ze strony do `data/benchmark/` i wgrywa tak samo jak `.npz`.
Czesc duzych zbiorow (np. http, smtp) jest w formacie MATLAB v7.3 i wymaga `pip install h5py`.

### Dane panelowe ze wstawionymi bledami

Publicznie nie ma danych GUS z oznaczonymi bledami, wiec bierzemy prawdziwe dane
panelowe (jednostka x rok) i wstawiamy do nich typowe bledy sprawozdawcze z zapisana
etykieta (`gt_anomalia`, `gt_typ`, `gt_kolumna`). Wystarczy jeden z dwoch wariantow.

**Wariant A - BDL GUS** (https://bdl.stat.gov.pl, darmowe API, bez klucza limit 100
zapytan na 15 minut):

```bash
cd tryb_test
python3 pobierz_bdl.py szukaj "dochody"
python3 pobierz_bdl.py pobierz ID1 ID2 --poziom 6 --od 2010 --do 2023 --wyjscie ../data/benchmark/bdl.csv
python3 wstrzyknij_anomalie.py ../data/benchmark/bdl.csv ../data/benchmark/bdl_gt.csv --odsetek 0.03
cd ..
```

**Wariant B - szwedzkie gminy** (bez pobierania, plik jest w `data/real/`):

```bash
cd tryb_test
python3 wstrzyknij_anomalie.py ../data/real/szwecja_gminy_finanse.csv ../data/benchmark/szwecja_gminy_gt.csv --grupa municipality --czas year --odsetek 0.03
cd ..
```

W trybie Test: Walidacja -> "Szereg czasowy z podzialem na jednostki" -> zaznaczone
"Porownaj z trybem zwyklym".

## data/real - prawdziwe dane bez etykiet (tryb Real)

Zrodlo: Rdatasets (https://github.com/vincentarelbundock/Rdatasets). Pliki sa
skopiowane bez kolumny `rownames`. Pobranie od nowa:

```bash
mkdir -p data/real && cd data/real
R=https://raw.githubusercontent.com/vincentarelbundock/Rdatasets/master/csv
curl -L -o szwecja_gminy_finanse.csv  $R/AER/Municipalities.csv
curl -L -o usa_stany_gospodarka.csv   $R/plm/Produc.csv
curl -L -o uk_firmy_zatrudnienie.csv  $R/plm/EmplUK.csv
curl -L -o holandia_handel_sbs.csv    $R/validate/SBS2000.csv
curl -L -o usa_ankieta_cps1988.csv    $R/AER/CPS1988.csv
cd ../..
```

Pobrane w ten sposob pliki maja dodatkowa kolumne `rownames` - odznacz ja w "Kolumnach do analizy".

| Plik | Co to jest | Ustawienia | Opis zrodla |
|---|---|---|---|
| `szwecja_gminy_finanse.csv` | finanse 265 szwedzkich gmin 1979-1987 (Statistics Sweden) | panel: `municipality` x `year` | [doc](https://vincentarelbundock.github.io/Rdatasets/doc/AER/Municipalities.html) |
| `usa_stany_gospodarka.csv` | dane regionalne 48 stanow USA 1970-1986 | panel: `state` x `year`, bez `region` | [doc](https://vincentarelbundock.github.io/Rdatasets/doc/plm/Produc.html) |
| `uk_firmy_zatrudnienie.csv` | zatrudnienie i place w firmach w UK | panel: `firm` x `year`, bez `sector` | [doc](https://vincentarelbundock.github.io/Rdatasets/doc/plm/EmplUK.html) |
| `holandia_handel_sbs.csv` | przychody i koszty 60 sklepow, z brakami danych | zwykly | [doc](https://vincentarelbundock.github.io/Rdatasets/doc/validate/SBS2000.html) |
| `usa_ankieta_cps1988.csv` | ankieta placowa, 28 tys. osob | zwykly | [doc](https://vincentarelbundock.github.io/Rdatasets/doc/AER/CPS1988.html) |
