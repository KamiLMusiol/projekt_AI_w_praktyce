"""
Pobiera prawdziwe dane panelowe z Banku Danych Lokalnych GUS (API BDL).
Wynik: CSV w ukladzie jednostka x rok x zmienne - taki jak dane, na ktorych
pracuje detektor w trybie szeregow czasowych.

Bez klucza API dziala (limit: 5 zapytan/s, 100 na 15 min).
Klucz (darmowy) z https://api.stat.gov.pl/Home/BdlApi -> zmienna srodowiskowa BDL_KEY.

Uzycie:
    python3 pobierz_bdl.py szukaj "dochody budzetow gmin"
    python3 pobierz_bdl.py pobierz 60270 60271 --poziom 6 --od 2010 --do 2023 --wyjscie bdl.csv

Poziomy jednostek: 2 = wojewodztwa, 5 = powiaty, 6 = gminy.
"""
import argparse
import os
import time

import pandas as pd
import requests

API = "https://bdl.stat.gov.pl/api/v1"
HEADERS = {"X-ClientId": os.environ["BDL_KEY"]} if os.environ.get("BDL_KEY") else {}


def get_all(url, params):
    """Pobiera wszystkie strony wyniku (API zwraca max 100 rekordow na strone)."""
    params = {**params, "format": "json", "page-size": 100, "lang": "pl"}
    results = []
    while url:
        r = requests.get(url, params=params, headers=HEADERS, timeout=60)
        if r.status_code == 429:          # przekroczony limit - czekamy i ponawiamy
            time.sleep(30)
            continue
        r.raise_for_status()
        data = r.json()
        results += data.get("results", [])
        url = data.get("links", {}).get("next")
        params = None                      # link "next" ma juz parametry w sobie
        time.sleep(0.3)
    return results


def szukaj(fraza):
    """Wypisuje id zmiennych pasujacych do frazy - te id podajesz potem do 'pobierz'."""
    for v in get_all(f"{API}/variables/search", {"name": fraza}):
        opis = " | ".join(str(v.get(k)) for k in ("n1", "n2", "n3") if v.get(k))
        print(v["id"], "|", opis, "|", v.get("measureUnitName", ""))


def pobierz(var_ids, poziom, rok_od, rok_do):
    """Zwraca DataFrame: id_jednostki, nazwa, rok, v<id> dla kazdej zmiennej."""
    lata = [("year", r) for r in range(rok_od, rok_do + 1)]
    tabele = []
    for var_id in var_ids:
        params = [("unit-level", poziom)] + lata
        wiersze = []
        for jedn in get_all(f"{API}/data/by-variable/{var_id}", params):
            for v in jedn["values"]:
                wiersze.append({"id_jednostki": jedn["id"], "nazwa": jedn["name"],
                                "rok": int(v["year"]), f"v{var_id}": v["val"]})
        tabele.append(pd.DataFrame(wiersze))
        print(f"zmienna {var_id}: {len(wiersze)} wartosci")

    df = tabele[0]
    for t in tabele[1:]:
        df = df.merge(t, on=["id_jednostki", "nazwa", "rok"], how="inner")
    return df.sort_values(["rok", "id_jednostki"]).reset_index(drop=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("szukaj")
    s.add_argument("fraza")
    d = sub.add_parser("pobierz")
    d.add_argument("zmienne", nargs="+", type=int)
    d.add_argument("--poziom", type=int, default=6)
    d.add_argument("--od", type=int, default=2010)
    d.add_argument("--do", type=int, default=2023)
    d.add_argument("--wyjscie", default="bdl.csv")
    a = p.parse_args()

    if a.cmd == "szukaj":
        szukaj(a.fraza)
    else:
        df = pobierz(a.zmienne, a.poziom, a.od, a.do)
        df.to_csv(a.wyjscie, index=False)
        print(f"zapisano {len(df)} wierszy -> {a.wyjscie}")
