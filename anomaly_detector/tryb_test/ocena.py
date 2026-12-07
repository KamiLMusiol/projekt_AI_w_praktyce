"""
Puszcza detektor na danych z etykietami (gt_anomalia) i liczy, jak dobrze trafia.

Wypisuje:
  - precision / recall / F1 dla kazdego modelu (IF, LOF, SVM) i glosowania (Final)
  - ROC-AUC i PR-AUC liczone na liczbie glosow (0-3) jako "score"
  - recall osobno dla kazdego typu bledu - widac, czego model nie lapie

Uzycie:
    python3 ocena.py ../data/benchmark/szwecja_gminy_gt.csv --grupa municipality --czas year
    python3 ocena.py ../data/benchmark/szwecja_gminy_gt.csv --grupa municipality --czas year --zwykly   # ten sam plik w trybie zwyklym
    python3 ocena.py dane.csv --etykieta label          # plik bez panelu, np. z ODDS
"""
import argparse
import os
import sys

import pandas as pd
from sklearn.metrics import (average_precision_score, f1_score, precision_score,
                             recall_score, roc_auc_score)

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from backend_ml_llm.anomaly_d import anomaly_detector  # noqa: E402


def ocen(df, etykieta="gt_anomalia", grupa=None, czas=None, contamination=None, zwykly=False):
    """zwykly=True - tryb zwykly (bez cech per jednostka), do porownania z panelowym.
    Kolumny grupy i czasu i tak sa wykluczane z cech."""
    y = df[etykieta].astype(int)
    if contamination is None:                      # "uczciwy" prog = prawdziwy odsetek anomalii
        contamination = min(max(y.mean(), 0.001), 0.5)

    # kolumn z etykietami NIE MOZE byc w cechach - inaczej model "podglada" odpowiedz
    pomin = {etykieta, "gt_typ", "gt_kolumna", grupa, czas}
    cechy = [c for c in df.select_dtypes("number").columns if c not in pomin]

    wynik, _ = anomaly_detector.detect(df, contamination=contamination, feature_cols=cechy,
                                       group_col=None if zwykly else grupa,
                                       time_col=None if zwykly else czas)

    tabela = []
    for model in ["Anomaly_IF", "Anomaly_LOF", "Anomaly_SVM", "Anomaly_Final"]:
        pred = wynik[model]
        tabela.append({"model": model.replace("Anomaly_", ""),
                       "precision": precision_score(y, pred, zero_division=0),
                       "recall": recall_score(y, pred, zero_division=0),
                       "F1": f1_score(y, pred, zero_division=0),
                       "wykryte": int(pred.sum())})
    print(f"\nwierszy: {len(df)}, anomalii: {y.sum()}, contamination: {contamination:.3f}\n")
    print(pd.DataFrame(tabela).round(3).to_string(index=False))

    votes = wynik["Anomaly_Votes"]
    print(f"\nROC-AUC (glosy): {roc_auc_score(y, votes):.3f}")
    print(f"PR-AUC  (glosy): {average_precision_score(y, votes):.3f}   (losowy = {y.mean():.3f})")

    if "gt_typ" in df.columns:
        anom = wynik[wynik[etykieta] == 1]
        per_typ = anom.groupby("gt_typ")["Anomaly_Final"].agg(["count", "mean"])
        per_typ.columns = ["ile", "recall_Final"]
        print("\nrecall wg typu bledu:")
        print(per_typ.sort_values("recall_Final").round(3).to_string())

    return wynik


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("plik")
    p.add_argument("--etykieta", default="gt_anomalia")
    p.add_argument("--grupa")
    p.add_argument("--czas")
    p.add_argument("--contamination", type=float)
    p.add_argument("--zwykly", action="store_true", help="tryb zwykly zamiast panelowego (do porownania)")
    a = p.parse_args()

    df = pd.read_csv(a.plik)
    ocen(df, a.etykieta, a.grupa, a.czas, a.contamination, a.zwykly)
