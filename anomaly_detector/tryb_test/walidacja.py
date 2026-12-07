"""
Tryb Test - ocena detektora na danych z etykietami (ground truth).

Puszcza ten sam pipeline co tryb Real (anomaly_d.detect), ale na pliku, w ktorym
wiadomo, ktore wiersze sa anomaliami. Porownuje wskazania modeli z etykietami
i liczy metryki:
  - ROC-AUC i PR-AUC  - z ciaglych wynikow (Score_*), niezalezne od progu
  - Precision, Recall, F1 - z decyzji 0/1 (Anomaly_*), zalezne od contamination

Zrodla danych z etykietami, na ktorych to ma sens:
  - ODDS (odds.cs.stonybrook.edu) i ADBench (github.com/Minqi824/ADBench) - zwykle tabele
  - dane panelowe (szwedzkie gminy) ze wstawionymi bledami (tryb_test/wstrzyknij_anomalie.py)
"""

import numpy as np
import pandas as pd
from sklearn.metrics import (average_precision_score, confusion_matrix, f1_score,
                             precision_score, recall_score, roc_auc_score)

from backend_ml_llm.anomaly_d import anomaly_detector

MODELE = {"Isolation Forest": "IF", "LOF": "LOF", "One-Class SVM": "SVM"}


class walidacja:

    @staticmethod
    def zgadnij_etykiete(df: pd.DataFrame):
        """Typowe nazwy kolumny z etykieta - zeby uzytkownik nie musial jej szukac."""
        for c in ["label", "gt_anomalia", "y", "is_anomaly", "anomaly", "outlier"]:
            if c in df.columns:
                return c
        return None

    @staticmethod
    def metryki(df: pd.DataFrame, y) -> pd.DataFrame:
        """Tabela metryk: jeden wiersz na model + glosowanie 2/3.
        df musi miec kolumny Anomaly_* i Score_* (detect z z_wynikami=True)."""
        wiersze = []
        for nazwa, skrot in list(MODELE.items()) + [("Glosowanie 2/3", "Final")]:
            pred = df[f"Anomaly_{skrot}"]
            score = df["Score_Ensemble" if skrot == "Final" else f"Score_{skrot}"]
            wiersze.append({
                "Model": nazwa,
                "ROC-AUC": roc_auc_score(y, score),
                "PR-AUC": average_precision_score(y, score),
                "Precision": precision_score(y, pred, zero_division=0),
                "Recall": recall_score(y, pred, zero_division=0),
                "F1": f1_score(y, pred, zero_division=0),
                "Wskazane": int(pred.sum()),
            })
        return pd.DataFrame(wiersze)

    @staticmethod
    def macierz_pomylek(y, pred) -> pd.DataFrame:
        """Macierz pomylek (confusion matrix) dla decyzji koncowej."""
        tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
        return pd.DataFrame({"Model: norma": [tn, fn], "Model: anomalia": [fp, tp]},
                            index=["Prawda: norma", "Prawda: anomalia"])

    @staticmethod
    def recall_wg_typu(df: pd.DataFrame, y, kol_typu) -> pd.DataFrame:
        """Jaki odsetek anomalii danego typu zlapalo glosowanie. Ma sens tylko,
        gdy plik ma kolumne z typem bledu (np. gt_typ z wstrzyknij_anomalie.py)."""
        anom = df[y == 1]
        wynik = anom.groupby(kol_typu)["Anomaly_Final"].agg(["count", "mean"])
        wynik.columns = ["Liczba anomalii", "Recall (glosowanie)"]
        return wynik.sort_values("Recall (glosowanie)")

    @staticmethod
    def ocen(raw_df: pd.DataFrame, kol_etykiety, feature_cols, contamination,
             group_col=None, time_col=None, cechy_kroczace=False, window=10,
             fast_svm=False, kol_typu=None):
        """
        Glowna funkcja trybu Test. Zwraca slownik z wynikiem detekcji i metrykami.

        kol_etykiety - kolumna z prawda: 1/True = anomalia, reszta = norma.
        feature_cols - kolumny do modeli. Etykieta i kolumna typu sa z nich
                       zawsze usuwane - inaczej model widzialby odpowiedz.
        """
        y = pd.to_numeric(raw_df[kol_etykiety], errors="coerce").fillna(0)
        y = (y > 0).astype(int)
        if y.sum() == 0 or y.sum() == len(y):
            raise ValueError("Kolumna z etykieta musi zawierac i anomalie (1), i normy (0).")

        zakazane = {kol_etykiety, kol_typu}
        cechy = [c for c in feature_cols if c not in zakazane]
        if not cechy:
            raise ValueError("Po usunieciu etykiety nie zostala zadna kolumna do analizy.")

        df = raw_df.copy()
        df["_prawda"] = y.values  # detect moze przestawic wiersze - etykieta jedzie razem z nimi

        wynik, _ = anomaly_detector.detect(
            df, window=window, contamination=contamination, fast_svm=fast_svm,
            feature_cols=cechy, group_col=group_col, time_col=time_col,
            cechy_kroczace=cechy_kroczace, z_wynikami=True,
        )
        y = wynik["_prawda"].astype(int)

        out = {
            "wynik": wynik.drop(columns="_prawda"),
            "metryki": walidacja.metryki(wynik, y),
            "macierz": walidacja.macierz_pomylek(y, wynik["Anomaly_Final"]),
            "liczba_anomalii": int(y.sum()),
            "liczba_wierszy": len(y),
        }
        if kol_typu:
            out["wg_typu"] = walidacja.recall_wg_typu(wynik, y, kol_typu)
        return out

    @staticmethod
    def wczytaj_benchmark(plik, nazwa: str, max_wierszy: int = 20000) -> pd.DataFrame:
        """Pliki .mat (ODDS) i .npz (ADBench) -> DataFrame z kolumnami x0..xn i label.

        Duze zbiory (np. census 299 tys., donors 619 tys. wierszy) sa zmniejszane do
        max_wierszy losowa probka warstwowa (stratified): osobno z anomalii i z norm,
        w tych samych proporcjach, wiec odsetek anomalii sie nie zmienia.
        random_state=42 - za kazdym razem ta sama probka, wyniki sa powtarzalne.
        Bez tego One-Class SVM liczylby sie na takich zbiorach godzinami.

        W df.attrs["probka"] jest (wierszy_po, wierszy_przed) albo None, gdy zbior
        nie byl zmniejszany - tryb.py pokazuje to w komunikacie po wczytaniu.
        """
        if nazwa.lower().endswith(".npz"):
            d = np.load(plik, allow_pickle=False)
        else:
            from scipy.io import loadmat
            d = loadmat(plik)
        X, y = np.asarray(d["X"], dtype=float), np.asarray(d["y"]).ravel().astype(int)
        df = pd.DataFrame(X, columns=[f"x{i}" for i in range(X.shape[1])])
        df["label"] = y

        przed = len(df)
        if przed > max_wierszy:
            df = (df.groupby("label", group_keys=False)
                    .sample(frac=max_wierszy / przed, random_state=42)
                    .sort_index().reset_index(drop=True))
        df.attrs["probka"] = (len(df), przed) if len(df) < przed else None
        return df
