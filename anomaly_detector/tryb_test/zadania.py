"""
Powtarzalne odtworzenie calej walidacji bez klikania w GUI. Liczy dokladnie to samo,
co zakladka Walidacja i zakladka Detekcja, i zapisuje wyniki do folderu `wyniki/`.

Uzycie (z katalogu anomaly_detector):
    python3 tryb_test/zadania.py                 # wszystko po kolei
    python3 tryb_test/zadania.py adbench         # walidacja na 6 zbiorach ADBench
    python3 tryb_test/zadania.py panel           # tryb panelowy a zwykly (szwedzkie gminy)
    python3 tryb_test/zadania.py detekcja        # detekcja pod raport modelu jezykowego

adbench   - 6 zbiorow ADBench jako zwykle tabele, cechy kroczace wylaczone,
            prog rowny prawdziwemu odsetkowi anomalii z etykiet.
panel     - szwecja_gminy_gt.csv policzony dwa razy: z jednostka municipality
            i okresem year, oraz jako zwykla tabela, do porownania.
detekcja  - detekcja na szwecja_gminy_gt.csv z ustawieniami zakladki Detekcja
            (prog 0.05) + zapis faktow, ktore dostaje model jezykowy.
            Raport generuje sie w aplikacji, sprawdza go tryb_test/sprawdz_raport.py.
"""
import os
import sys
import time

import pandas as pd

BAZA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, BAZA)
from backend_ml_llm.anomaly_d import anomaly_detector  # noqa: E402
from backend_ml_llm.mistral_raport_generator import report_generator  # noqa: E402
from tryb_test.walidacja import walidacja  # noqa: E402

WYJ = os.path.join(BAZA, "wyniki")
BENCH = os.path.join(BAZA, "data", "benchmark")
SZWECJA = os.path.join(BENCH, "szwecja_gminy_gt.csv")
ZBIORY = ["9_census", "5_campaign", "11_donors", "6_cardio", "38_thyroid", "2_annthyroid"]


def _zapisz(df, nazwa, index=False):
    os.makedirs(WYJ, exist_ok=True)
    df.to_csv(os.path.join(WYJ, nazwa), index=index)


def _contamination(y):
    """Prog jak w GUI: prawdziwy odsetek anomalii z etykiet, przyciety do 0.001-0.5."""
    return min(max(round(float((y > 0).mean()), 3), 0.001), 0.5)


def adbench():
    print("\n########## WALIDACJA NA ZBIORACH ADBENCH ##########")
    podsumowanie = []
    for nazwa in ZBIORY:
        t0 = time.time()
        df = walidacja.wczytaj_benchmark(os.path.join(BENCH, nazwa + ".npz"), nazwa + ".npz")
        probka = df.attrs.get("probka")
        kol_et = walidacja.zgadnij_etykiete(df)
        cechy = [c for c in df.select_dtypes(include="number").columns if c != kol_et]
        cont = _contamination(pd.to_numeric(df[kol_et], errors="coerce").fillna(0))

        out = walidacja.ocen(df, kol_et, cechy, cont, group_col=None, time_col=None,
                             cechy_kroczace=False, window=10)
        m = out["metryki"].round(3)
        _zapisz(m, f"metryki_{nazwa}.csv")
        czas = time.time() - t0

        print(f"\n===== {nazwa} =====")
        print(f"wierszy: {out['liczba_wierszy']}, anomalii: {out['liczba_anomalii']} "
              f"({out['liczba_anomalii'] / out['liczba_wierszy']:.1%}), cech: {len(cechy)}, "
              f"contamination: {cont}, czas: {czas:.0f}s"
              + (f", losowa probka z {probka[1]} wierszy" if probka else ""))
        print(m.to_string(index=False))

        g = m[m["Model"] == "Glosowanie 2/3"].iloc[0]
        podsumowanie.append({"zbior": nazwa, "wierszy": out["liczba_wierszy"], "cech": len(cechy),
                             "anomalii_%": round(100 * out["liczba_anomalii"] / out["liczba_wierszy"], 1),
                             "ROC-AUC": g["ROC-AUC"], "PR-AUC": g["PR-AUC"],
                             "Precision": g["Precision"], "Recall": g["Recall"], "F1": g["F1"],
                             "czas_s": round(czas)})

    pod = pd.DataFrame(podsumowanie)
    _zapisz(pod, "podsumowanie_adbench.csv")
    print("\n===== PODSUMOWANIE (glosowanie 2/3) =====")
    print(pod.to_string(index=False))


def panel():
    print("\n########## TRYB PANELOWY A ZWYKLY - SZWEDZKIE GMINY ##########")
    df = pd.read_csv(SZWECJA)
    kol_et, kol_typu, grupa, czas = "gt_anomalia", "gt_typ", "municipality", "year"
    pomin = {kol_et, kol_typu, "gt_kolumna"}
    cechy = [c for c in df.select_dtypes(include="number").columns if c not in pomin]
    cont = _contamination(df[kol_et])
    print(f"cechy: {cechy}, contamination: {cont}")

    przebiegi = {
        "panelowy": walidacja.ocen(df, kol_et, cechy, cont, grupa, czas,
                                   cechy_kroczace=False, window=10, kol_typu=kol_typu),
        "zwykly": walidacja.ocen(df, kol_et, [c for c in cechy if c not in (grupa, czas)], cont,
                                 cechy_kroczace=False, window=10, kol_typu=kol_typu),
    }
    for nazwa, out in przebiegi.items():
        print(f"\n===== TRYB {nazwa.upper()} =====")
        print(f"wierszy: {out['liczba_wierszy']}, anomalii: {out['liczba_anomalii']}")
        print(out["metryki"].round(3).to_string(index=False))
        print("\nmacierz pomylek (glosowanie 2/3):")
        print(out["macierz"].to_string())
        print("\nktore typy anomalii model lapie:")
        print(out["wg_typu"].round(3).to_string())
        _zapisz(out["metryki"].round(3), f"metryki_szwecja_{nazwa}.csv")
        _zapisz(out["wg_typu"].round(3), f"typy_anomalii_szwecja_{nazwa}.csv", index=True)

    por = przebiegi["panelowy"]["metryki"].merge(
        przebiegi["zwykly"]["metryki"], on="Model", suffixes=(" panel", " zwykly"))
    por = por[["Model"] + [f"{m} {t}" for m in ["ROC-AUC", "PR-AUC", "F1"]
                           for t in ["panel", "zwykly"]]].round(3)
    _zapisz(por, "porownanie_panel_zwykly.csv")
    print("\n===== PANEL vs ZWYKLY =====")
    print(por.to_string(index=False))


def detekcja():
    print("\n########## DETEKCJA POD RAPORT MODELU JEZYKOWEGO ##########")
    df = pd.read_csv(SZWECJA)
    # jak w zakladce Detekcja: gt_anomalia odznaczone, jednostka/okres ustawione, reszta domyslnie
    cechy = [c for c in df.select_dtypes(include="number").columns if c != "gt_anomalia"]
    print(f"cechy: {cechy}, contamination: 0.05 (domyslna w zakladce Detekcja)")
    wynik, num_cols = anomaly_detector.detect(
        df, window=10, contamination=0.05, fast_svm=False,
        feature_cols=cechy, group_col="municipality", time_col="year")

    _zapisz(wynik, "wynik_detekcji_szwecja.csv", index=True)
    print(f"wierszy: {len(wynik)}, anomalii (glosowanie 2/3): {int(wynik['Anomaly_Final'].sum())}")
    print(f"IF: {int(wynik.Anomaly_IF.sum())}, LOF: {int(wynik.Anomaly_LOF.sum())}, "
          f"SVM: {int(wynik.Anomaly_SVM.sum())}")
    print("\npokrycie prawdziwych anomalii (wiersze: prawda, kolumny: wskazanie modelu):")
    print(pd.crosstab(wynik.gt_anomalia, wynik.Anomaly_Final).to_string())

    fakty = report_generator.build_row_facts(wynik, num_cols)
    os.makedirs(WYJ, exist_ok=True)
    with open(os.path.join(WYJ, "fakty_wzorcowe_szwecja.txt"), "w", encoding="utf-8") as f:
        f.write(fakty)
    print(f"\nfaktow dla modelu jezykowego: {len(fakty.splitlines())}")
    print("Raport wygeneruj w zakladce Raport, potem sprawdz go skryptem:")
    print("  python3 tryb_test/sprawdz_raport.py raport_mistral.txt "
          "--wynik wyniki/wynik_detekcji_szwecja.csv --ile 30")


if __name__ == "__main__":
    KOMENDY = {"adbench": adbench, "panel": panel, "detekcja": detekcja}
    wybrane = [a.lower() for a in sys.argv[1:]] or list(KOMENDY)
    nieznane = [a for a in wybrane if a not in KOMENDY]
    if nieznane:
        sys.exit(f"Nieznana komenda: {', '.join(nieznane)}. "
                 f"Dostepne: {', '.join(KOMENDY)} (bez argumentu - wszystko).")
    for komenda in wybrane:
        KOMENDY[komenda]()
