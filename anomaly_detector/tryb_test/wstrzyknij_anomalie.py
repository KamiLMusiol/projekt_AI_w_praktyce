"""
Wstrzykuje do czystych danych typowe bledy sprawozdawcze i zapisuje etykiety
(ground truth). Typy bledow odpowiadaja temu, co wylapuje sie przy kontroli
danych w statystyce publicznej (statistical data editing):

    x1000          - podanie w zl zamiast w tys. zl (blad jednostki)
    /1000          - odwrotny blad jednostki
    przestawienie  - przestawione dwie sasiednie cyfry (1234 -> 1324)
    zero           - zero zamiast wartosci (puste pole wpisane jako 0)
    skok           - jednorazowy skok x3-x6 w jednym okresie
    kopia          - wartosc przepisana z poprzedniego okresu (trudna do wykrycia!)
    zamiana_kolumn - wartosci dwoch kolumn zamienione miejscami

Kolumny wynikowe: gt_anomalia (0/1), gt_typ, gt_kolumna.

Uzycie:
    python3 wstrzyknij_anomalie.py ../data/real/szwecja_gminy_finanse.csv ../data/benchmark/szwecja_gminy_gt.csv \
        --grupa municipality --czas year --odsetek 0.03
"""
import argparse

import numpy as np
import pandas as pd

TYPY = ["x1000", "/1000", "przestawienie", "zero", "skok", "kopia", "zamiana_kolumn"]


def przestaw_cyfry(x, rng):
    s = str(int(abs(x)))
    if len(s) < 2:
        return x * 10
    i = rng.integers(0, len(s) - 1)
    s2 = s[:i] + s[i + 1] + s[i] + s[i + 2:]
    if s2 == s:                       # np. 1123 -> te same cyfry, wymuszamy zmiane
        return x * 10
    return float(s2) * np.sign(x)


def wstrzyknij(df, kolumny, grupa, czas, odsetek=0.03, seed=42):
    rng = np.random.default_rng(seed)
    df = df.sort_values([grupa, czas]).reset_index(drop=True)
    df["gt_anomalia"] = 0
    df["gt_typ"] = ""
    df["gt_kolumna"] = ""

    # wiersz poprzedniego okresu tej samej jednostki (potrzebne dla "kopia")
    poprzedni = df.groupby(grupa).cumcount() > 0

    n = int(len(df) * odsetek)
    wybrane = rng.choice(len(df), size=n, replace=False)

    for i in wybrane:
        typ = rng.choice(TYPY)
        kol = rng.choice(kolumny)
        x = df.at[i, kol]

        if typ == "zamiana_kolumn" and len(kolumny) < 2:
            typ = "skok"
        if typ == "kopia" and not poprzedni[i]:
            typ = "skok"
        if pd.isna(x) or (x == 0 and typ in ("x1000", "/1000", "skok", "zero")):
            continue

        if typ == "x1000":
            df.at[i, kol] = x * 1000
        elif typ == "/1000":
            df.at[i, kol] = x / 1000
        elif typ == "przestawienie":
            df.at[i, kol] = przestaw_cyfry(x, rng)
        elif typ == "zero":
            df.at[i, kol] = 0
        elif typ == "skok":
            df.at[i, kol] = x * rng.uniform(3, 6)
        elif typ == "kopia":
            df.at[i, kol] = df.at[i - 1, kol]
        elif typ == "zamiana_kolumn":
            kol2 = rng.choice([k for k in kolumny if k != kol])
            df.at[i, kol], df.at[i, kol2] = df.at[i, kol2], x
            kol = f"{kol}<->{kol2}"

        df.at[i, "gt_anomalia"] = 1
        df.at[i, "gt_typ"] = typ
        df.at[i, "gt_kolumna"] = kol

    return df


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("wejscie")
    p.add_argument("wyjscie")
    p.add_argument("--grupa", default="municipality")
    p.add_argument("--czas", default="year")
    p.add_argument("--kolumny", nargs="*", help="domyslnie wszystkie numeryczne poza grupa/czasem")
    p.add_argument("--odsetek", type=float, default=0.03)
    p.add_argument("--seed", type=int, default=42)
    a = p.parse_args()

    df = pd.read_csv(a.wejscie)
    kolumny = a.kolumny or [c for c in df.select_dtypes("number").columns
                            if c not in (a.grupa, a.czas)]
    df[kolumny] = df[kolumny].astype(float)
    wynik = wstrzyknij(df, kolumny, a.grupa, a.czas, a.odsetek, a.seed)
    wynik.to_csv(a.wyjscie, index=False)
    print(f"wstrzyknieto {wynik.gt_anomalia.sum()} anomalii w {len(wynik)} wierszach")
    print(wynik.loc[wynik.gt_anomalia == 1, "gt_typ"].value_counts().to_string())
