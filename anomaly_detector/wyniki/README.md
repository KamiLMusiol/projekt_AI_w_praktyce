# Walidacja detektora - wyniki

Wyniki sprawdzenia, jak dobrze detektor trafia. Wszystko policzone na danych
z etykietami, czyli takich, gdzie z gory wiadomo, ktore wiersze sa anomaliami.
Pliki CSV w tym folderze to surowe wyniki, ten plik je opisuje.

## Jak to odtworzyc

Z katalogu `anomaly_detector` (ze wlaczonym srodowiskiem wirtualnym):

```bash
python3 tryb_test/zadania.py             # wszystko po kolei
python3 tryb_test/zadania.py adbench     # walidacja na zbiorach ADBench
python3 tryb_test/zadania.py panel       # tryb panelowy a zwykly
python3 tryb_test/zadania.py detekcja    # detekcja pod raport
```

Skrypt liczy dokladnie to samo, co zakladka **Walidacja** w trybie Test - tyle ze
bez klikania. Zbior `9_census` liczy sie okolo 2 minut, reszta po kilka sekund.

## Na czym testowano

| Zbior | Wierszy | Cech | Anomalii | Skad |
|---|---|---|---|---|
| `9_census` | 20 000 (probka z 299 285) | 500 | 6,2 % | ADBench |
| `5_campaign` | 20 000 (probka z 41 188) | 62 | 11,3 % | ADBench |
| `11_donors` | 20 000 (probka z 619 326) | 10 | 5,9 % | ADBench |
| `6_cardio` | 1 831 | 21 | 9,6 % | ADBench |
| `38_thyroid` | 3 772 | 6 | 2,5 % | ADBench |
| `2_annthyroid` | 7 200 | 6 | 7,4 % | ADBench |
| `szwecja_gminy_gt` | 2 385 | 3 + jednostka i rok | 71 bledow (3,0 %) | prawdziwe finanse gmin ze wstawionymi bledami |

Zbiory powyzej 20 tys. wierszy sa zmniejszane losowa probka warstwowa
(`random_state=42`), wiec odsetek anomalii sie nie zmienia, a One-Class SVM nie
liczy sie godzinami. Pelny opis zrodel, licencji i sposobu wstawiania bledow jest
w [`data/Readme.md`](../data/Readme.md).

## Co znacza metryki

Dwie pierwsze licza sie z ciaglych wynikow modeli, wiec **nie zaleza od progu**
(ustawionego odsetka anomalii). Trzy kolejne licza sie z decyzji 0/1, wiec od progu
zaleza.

| Metryka | Co mowi | Model losowy |
|---|---|---|
| **ROC-AUC** | szansa, ze losowa anomalia dostanie wyzszy wynik niz losowa norma | 0,5 |
| **PR-AUC** | to samo, ale liczone tylko wzgledem anomalii - uczciwsze przy rzadkiej klasie | = odsetek anomalii |
| **Precision** | ile ze wskazanych wierszy to naprawde anomalie | = odsetek anomalii |
| **Recall** | ile z prawdziwych anomalii model znalazl | = ustawiony prog |
| **F1** | srednia harmoniczna precision i recall - jedna liczba na oba naraz | - |

Przy rzadkich anomaliach PR-AUC jest wazniejsze od ROC-AUC: zbior z 3 % anomalii ma
PR-AUC losowego modelu rowne 0,03, wiec 0,53 to realna przewaga, a ROC-AUC 0,93
wyglada efektownie, ale samo w sobie jeszcze niewiele znaczy.

We wszystkich przebiegach walidacji `contamination` jest ustawione na **prawdziwy
odsetek anomalii** z etykiet. Dzieki temu kazdy model wskazuje tyle samo wierszy
i precision, recall oraz F1 sa miedzy modelami porownywalne.

## Walidacja na zbiorach ADBench

`python3 tryb_test/zadania.py adbench`

Glosowanie 2/3 (`podsumowanie_adbench.csv`, pelne tabele w `metryki_<zbior>.csv`):

| Zbior | ROC-AUC | PR-AUC | Precision | Recall | F1 |
|---|---|---|---|---|---|
| `9_census` | 0,612 | 0,077 | 0,046 | 0,023 | 0,030 |
| `5_campaign` | 0,725 | 0,259 | 0,362 | 0,276 | 0,313 |
| `11_donors` | 0,651 | 0,107 | 0,142 | 0,111 | 0,124 |
| `6_cardio` | 0,842 | 0,346 | 0,370 | 0,324 | 0,345 |
| `38_thyroid` | 0,888 | 0,201 | 0,264 | 0,151 | 0,192 |
| `2_annthyroid` | 0,742 | 0,188 | 0,278 | 0,247 | 0,262 |

**Wnioski:**

1. **Wynik zalezy przede wszystkim od zbioru, nie od modelu.** Od `6_cardio`
   (ROC-AUC 0,842) po `9_census` (0,612, czyli niewiele ponad losowanie).
2. **Isolation Forest wygrywa prawie wszedzie** - `38_thyroid` 0,975, `6_cardio` 0,933,
   `2_annthyroid` 0,861, `11_donors` 0,798. Na czterech z szesciu zbiorow jest lepszy
   niz glosowanie calej trojki.
3. **LOF ciagnie glosowanie w dol.** ROC-AUC 0,531-0,648 na pieciu zbiorach, czyli
   niemal losowo. Ze wzrostem liczby wymiarow odleglosci miedzy punktami robia sie
   do siebie podobne i pojecie "lokalnej gestosci" przestaje cokolwiek znaczyc.
4. **One-Class SVM potrafi wypasc gorzej niz losowanie** - `11_donors` ROC-AUC 0,405.
5. **Glosowanie 2/3 to kompromis, nie wzmocnienie.** Usrednia ranking trzech modeli,
   wiec slaby LOF obniza wynik najlepszego. Za to na `5_campaign` glosowanie dalo
   najwyzsze ROC-AUC ze wszystkich (0,725) - przy podobnej sile modeli faktycznie pomaga.
6. **500 cech to za duzo.** `9_census` ma ich 500 i to jedyny zbior, na ktorym zaden
   model nie dziala sensownie. Przy takiej liczbie wymiarow odleglosci przestaja
   rozrozniac punkty.

## Tryb panelowy a zwykly - szwedzkie gminy

`python3 tryb_test/zadania.py panel`

Ten sam plik `szwecja_gminy_gt.csv` policzony dwa razy: raz z jednostka `municipality`
i okresem `year` (cechy liczone osobno dla kazdej gminy), raz jako zwykla tabela.
Pelne tabele w `metryki_szwecja_panelowy.csv` i `metryki_szwecja_zwykly.csv`.

| Model | ROC-AUC panel | ROC-AUC zwykly | PR-AUC panel | PR-AUC zwykly | F1 panel | F1 zwykly |
|---|---|---|---|---|---|---|
| Isolation Forest | 0,923 | 0,946 | 0,486 | 0,582 | 0,434 | 0,531 |
| LOF | 0,886 | 0,806 | 0,348 | 0,576 | 0,531 | 0,643 |
| One-Class SVM | 0,921 | 0,781 | 0,516 | 0,590 | 0,570 | 0,635 |
| **Glosowanie 2/3** | **0,930** | **0,887** | **0,529** | **0,540** | **0,543** | **0,671** |

Macierz pomylek dla glosowania 2/3:

| | panel: norma | panel: anomalia | | zwykly: norma | zwykly: anomalia |
|---|---|---|---|---|---|
| **prawda: norma** | 2283 | 31 | | 2292 | 22 |
| **prawda: anomalia** | 33 | 38 | | 24 | 47 |

**Wnioski:**

1. **Tryb panelowy ma wyzsze ROC-AUC (0,930 vs 0,887), ale nizsze F1 (0,543 vs 0,671).**
   Dokladnie tak, jak zapowiadala instrukcja. Panel lepiej **ustawia anomalie w kolejnosci**,
   zwykly lepiej **trafia w progu**: 38 wykrytych bledow wobec 47.
2. **Panel wyrownuje modele.** W trybie panelowym wszystkie trzy maja ROC-AUC
   0,886-0,923, w zwyklym rozrzut jest od 0,781 do 0,946. Cechy liczone per gmina
   (odchylenie od wlasnej historii, pozycja na tle innych gmin w tym samym roku)
   daja wszystkim modelom ten sam, mocniejszy sygnal - i dlatego glosowanie 2/3 wlasnie
   w trybie panelowym jest najlepsze z calej czworki (0,930).
3. **Przy ocenie trybu panelowego patrz na ROC-AUC i PR-AUC, nie na F1.** F1 zalezy od
   progu, a 3 % anomalii przy progu 3 % to sytuacja, w ktorej kilka wierszy roznicy
   przesuwa metryke mocno.

### Ktore typy bledow model lapie

Recall glosowania 2/3 osobno dla kazdego typu wstawionego bledu
(`typy_anomalii_szwecja_*.csv`):

| Typ bledu | Co to jest | Ile | Panel | Zwykly |
|---|---|---|---|---|
| `x1000` | wartosc pomnozona przez 1000 | 12 | 1,000 | 1,000 |
| `przestawienie` | przestawione cyfry | 8 | 0,625 | 1,000 |
| `/1000` | wartosc podzielona przez 1000 | 10 | 0,400 | 0,900 |
| `zamiana_kolumn` | zamienione miejscami dwie kolumny | 5 | 0,600 | 0,800 |
| `zero` | wartosc wyzerowana | 16 | 0,500 | 0,688 |
| `skok` | nagly skok wartosci | 11 | 0,545 | 0,273 |
| `kopia` | wartosc przepisana z poprzedniego roku | 9 | **0,000** | **0,000** |

**Wnioski:**

1. **Zawyzone wartosci sa latwe, zanizone trudne.** `x1000` to 100 % w obu trybach,
   `/1000` i `zero` wyraznie gorzej. Zanizona wartosc nie odstaje od reszty rozkladu -
   po prostu laduje blizej zera, gdzie i tak jest duzo zwyklych obserwacji.
2. **`kopia` nie jest wykrywana w ogole - 0/9 w obu trybach.** Wartosc przepisana
   z poprzedniego roku jest poprawna co do rzedu wielkosci i miesci sie w rozkladzie.
   Zaden z trzech modeli nie patrzy na to, ze wartosc **nie zmienila sie wcale** -
   a wlasnie to jest tu jedynym sygnalem.
3. **Tryb panelowy pomaga tylko przy `skok`** (0,545 vs 0,273) - jedynym typie bledu,
   ktory z definicji jest odchyleniem od wlasnej historii jednostki. Przy pozostalych
   typach cechy per gmina rozmywaja sygnal i zwykly tryb wypada lepiej.

## Zgodnosc raportow modelu jezykowego z danymi

Model jezykowy **nie liczy niczego sam**. `report_generator.build_row_facts` liczy
w pandasie gotowe fakty dla kazdej anomalii (kolumna o najwyzszym `|z-score|`,
roznica od sredniej kroczacej, flaga IQR, ktore modele zaglosowaly), a model ma je
tylko przepisac na plynny polski. Sprawdzamy wiec jedno: **czy przepisal je wiernie,
czy cos pozmienial.**

`python3 tryb_test/zadania.py detekcja`

Przebieg detekcji pod raport: `szwecja_gminy_gt.csv`,
`gt_anomalia` odznaczone w kolumnach do analizy, jednostka `municipality`, okres `year`,
`contamination` 0,05 (domyslna w zakladce Detekcja).

Wynik: **106 anomalii** na 2385 wierszy. Z 71 wstawionych bledow glosowanie zlapalo 48,
przy 58 falszywych alarmach. Fakty podane modelowi leza w
`fakty_wzorcowe_szwecja.txt` (106 akapitow), pelny wynik w `wynik_detekcji_szwecja.csv`.

### Jak sprawdzic raport

```bash
# 1. w aplikacji: zakladka Raport -> wybierz model -> wygeneruj -> pobierz TXT
# 2. sprawdzenie zgodnosci:
python3 tryb_test/sprawdz_raport.py raport_mistral.txt \
        --wynik wyniki/wynik_detekcji_szwecja.csv --ile 30 --csv wyniki/zgodnosc_mistral.csv
python3 tryb_test/sprawdz_raport.py raport_bielik.txt \
        --wynik wyniki/wynik_detekcji_szwecja.csv --ile 30 --csv wyniki/zgodnosc_bielik.csv
```

Skrypt robi automatycznie to, co inaczej trzeba sprawdzac recznie w zakladce Anomalie:
tnie raport na fragmenty po numerach wierszy i dla pierwszych 30 opisanych anomalii
sprawdza cztery rzeczy - **nazwe kolumny**, **z-score i roznice od sredniej kroczacej**
(z tolerancja 0,015 na zaokraglenie), **ktore modele zaglosowaly** i **liczbe glosow**.
Osobno wylapuje wiersze, ktorych w ogole nie ma wsrod anomalii (zmyslone przez model).
Na koniec wypisuje `ZGODNYCH: n/30` i liste powtarzajacych sie bledow.

Skrypt byl sprawdzony na dwoch sztucznych raportach zbudowanych z faktow wzorcowych:
wiernej parafrazie (30/30) i tej samej parafrazie z wstrzyknietymi bledami - wylapal
kazdy podmieniony wiersz i kazdy zmyslony numer.

### Zmierzona zgodnosc

Sprawdzane sa cztery rzeczy z kazdego opisu: numer wiersza, nazwa kolumny, liczby
(z-score, roznica od sredniej kroczacej, obie liczby rodzaju anomalii) i modele,
ktore zaglosowaly. Liczby licza sie z tolerancja 0,015 na zaokraglenie.

| Model | Parametry | Rozmiar | Opisow | Zgodnych |
| --- | --- | --- | --- | --- |
| `mistral` | 7B | 4,1 GB | 15 | **15/15 (100%)** |
| `SpeakLeash/bielik-1.5b-v3.0-instruct:Q8_0` | 1,5B | 1,7 GB | 20 | **20/20 (100%)** |

**Wnioski:**

1. **Oba modele przepisuja fakty bez bledu.** Zaden nie przekrecil liczby, nie podmienil
   nazwy kolumny i nie zmyslil numeru wiersza. Zadne z opisanych wierszy nie bylo spoza
   zbioru anomalii.
2. **Rozmiar modelu nie ma tu znaczenia.** Model 1,5B poradzil sobie tak samo dobrze jak
   7B, bo zadanie nie polega na rozumowaniu: cala analiza liczy sie w pandasie
   (`report_generator.build_row_facts`), a model dostaje gotowe fakty i ma je tylko ubrac
   w zdania. To argument za trzymaniem obliczen po stronie kodu, a nie modelu.
3. **Roznica miedzy modelami jest jakosciowa, nie liczbowa.** Bielik w 2 z 20 opisow
   (wiersze 977 i 1017) przyklada liczbie zla etykiete: pisze `"odstawanie od innych"
   (2.00) i "odstawanie od innych" (5.49)`, podczas gdy 2.00 to nagla zmiana, a dopiero
   5.49 to odstawanie. Liczby sa poprawne, pomylone sa ich nazwy. Mistral w zadnym
   opisie tego nie zrobil. Mniejszy model gubi wiec przyporzadkowanie wartosci do pojec,
   mimo ze same wartosci przepisuje wiernie.
4. **Bielik skraca liste modeli.** Zamiast wymieniac `Isolation Forest, LOF, One-Class SVM`
   czesto pisze "wykryta przez wszystkie trzy modele". To poprawna parafraza - modeli sa
   dokladnie trzy - ale czytelnik raportu nie dowiaduje sie, ktore konkretnie zaglosowaly,
   gdy glosy sa 2/3.

**Czego nie udalo sie sprawdzic:** modeli `qwen3:8b` i `gemma4:31b` z instrukcji projektu.
`gemma4:31b` to 20 GB pobrania i okolo 30 GB RAM-u, czyli poza zasiegiem maszyny testowej
(8 GB). `qwen3` w obu rozmiarach jest modelem rozumujacym - przed kazda odpowiedzia
generuje dluga sciezke rozumowania, przez co partia 5 anomalii nie zmiescila sie
w 10-minutowym limicie zapytania (`read timeout=600` w `ask_mistral`). Ollama ma
przelacznik `think`, ktory to wylacza, ale `mistral_raport_generator.py` go nie wysyla.
Instrukcja projektu dopuszcza inne modele, wiec porownanie zostalo zrobione na modelach
nierozumujacych.

**Uwaga metodyczna:** `mistral` ma 15 opisow, a nie 20-30 jak reszta. Zeby domknac
porownanie, wystarczy wygenerowac jedna partie wiecej i powtorzyc sprawdzenie.

## Ograniczenia

1. **Zanizone wartosci i wartosci przepisane z poprzedniego roku wykrywane sa slabo
   albo wcale.** `kopia` to 0/9 w obu trybach, `zero` 0,50-0,69, `/1000` 0,40 w trybie
   panelowym. Zaden z trzech modeli nie bada braku zmiany w czasie.
2. **W zbiorach ADBench "anomalia" to rzadsza klasa, a nie blad w danych.** Etykieta
   mowi na przyklad "pacjent chory", a nie "wartosc wpisana bledznie". Niskie PR-AUC na
   `9_census` czy `11_donors` nie znaczy wiec, ze detektor zle szuka bledow - znaczy,
   ze rzadsza klasa w tych zbiorach nie odstaje geometrycznie od reszty. Do oceny
   wykrywania bledow w danych miarodajny jest `szwecja_gminy_gt.csv`, gdzie etykieta
   jest wstawionym bledem.
3. **Precision, recall i F1 zaleza od ustawionego odsetka anomalii.** Modele tna wynik
   dokladnie na tym progu. Porownujac przebiegi, trzeba miec ten sam `contamination`.
4. **Duze zbiory sa probkowane do 20 tys. wierszy**, wiec wyniki dla `9_census`,
   `5_campaign` i `11_donors` dotycza probki, nie pelnego zbioru.
5. **LOF na danych wielowymiarowych dziala niemal losowo** i obniza glosowanie 2/3.
   Przy zbiorach o wielu cechach sam Isolation Forest bywa lepszy niz cala trojka.
6. **Jeden przebieg na zbior.** Isolation Forest i probkowanie maja ustalony
   `random_state`, wiec wyniki sa powtarzalne, ale nie ma tu rozrzutu z wielu losowan.

---

Zrodla danych, licencje i sposob wstawiania bledow: [`data/Readme.md`](../data/Readme.md).
