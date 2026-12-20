"""
Sprawdzenie, czy raport modelu jezykowego zgadza sie z danymi.

Raport powstaje z gotowych faktow policzonych w Pythonie (report_generator.build_row_facts)
- model ma je tylko przepisac na polski. Ten skrypt sprawdza automatycznie to samo, co
inaczej trzeba sprawdzac recznie w zakladce Anomalie: numer wiersza, nazwe kolumny, liczby
(z-score, roznica od sredniej kroczacej) i modele, ktore zaglosowaly.

Uzycie:
    python3 tryb_test/sprawdz_raport.py raport_mistral.txt --wynik wyniki/wynik_detekcji_szwecja.csv
    python3 tryb_test/sprawdz_raport.py raport_bielik.txt --wynik wyniki/wynik_detekcji_szwecja.csv --ile 30

--ile   ile pierwszych opisanych wierszy sprawdzic (domyslnie 30)
--csv   zapis szczegolow do pliku CSV

Wynik: tabela wiersz po wierszu (zgodny / co sie nie zgadza) i podsumowanie w stylu
"zgodnych 25/30" wraz z lista powtarzajacych sie bledow.
"""
import argparse
import os
import re
import sys

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from backend_ml_llm.mistral_raport_generator import report_generator  # noqa: E402

MODELE = {"Isolation Forest": r"isolation\s*forest",
          "LOF": r"\bLOF\b",
          "One-Class SVM": r"one[-\s]?class\s*svm|\bSVM\b"}
TOLERANCJA = 0.015  # fakty sa zaokraglone do 2 miejsc, model moze zaokraglic inaczej

# modele czesto pisza liczbe glosow slownie ("wykryta przez trzy modele") zamiast "3/3"
SLOWNIE = {1: r"1|jeden|jednego|jedna|jednym",
           2: r"2|dwa|dwie|dwoch|dw\u00f3ch|dwoma",
           3: r"3|trzy|trzech|trzema"}


def _liczby(tekst):
    """Wszystkie liczby z tekstu, z przecinkiem lub kropka jako separatorem."""
    out = []
    for s in re.findall(r"-?\d+(?:[.,]\d+)?", tekst):
        try:
            out.append(float(s.replace(",", ".")))
        except ValueError:
            pass
    return out


def _jest(wartosc, liczby):
    """Czy w tekscie pada ta liczba (z tolerancja na zaokraglenie)."""
    return any(abs(wartosc - x) <= TOLERANCJA for x in liczby)


def fakty_wzorcowe(wynik: pd.DataFrame) -> dict:
    """Numer wiersza -> rozlozone na czynniki fakty, ktore dostal model."""
    num_cols = [c for c in wynik.columns if f"{c}_zscore" in wynik.columns]
    wzor = {}
    for linia in report_generator.build_row_facts(wynik, num_cols).splitlines():
        m = re.match(r"Wiersz (\d+): .*kolumna '([^']+)' \(z-score=(-?[\d.]+), "
                     r"roznica od sredniej kroczacej=(-?[\d.]+), flaga outlier IQR=(\w+)\)\. "
                     r"Wykryta przez (\d)/3 modeli: ([^.]+)\.", linia)
        if not m:
            continue
        rodzaj = re.search(r"Rodzaj: ([^(]+) \(nagla zmiana=(-?[\d.]+), "
                           r"odstawanie od innych=(-?[\d.]+)\)", linia)
        wzor[int(m.group(1))] = {
            "kolumna": m.group(2), "zscore": float(m.group(3)),
            "diff": float(m.group(4)), "iqr": m.group(5),
            "glosy": int(m.group(6)),
            "modele": set(x.strip() for x in m.group(7).split(",")),
            "kolumny_zrodlowe": num_cols,
            "rodzaj": rodzaj.group(1).strip() if rodzaj else None,
            "nagla": float(rodzaj.group(2)) if rodzaj else None,
            "odstaje": float(rodzaj.group(3)) if rodzaj else None,
        }
    return wzor


def podziel_raport(tekst: str):
    """Tnie raport na fragmenty - jeden na opisany wiersz. Zwraca [(nr_wiersza, fragment)]."""
    kotwice = list(re.finditer(r"wiersz\w*\s+(?:nr\s*)?(\d+)", tekst, re.IGNORECASE))
    frag = []
    for i, k in enumerate(kotwice):
        koniec = kotwice[i + 1].start() if i + 1 < len(kotwice) else len(tekst)
        frag.append((int(k.group(1)), tekst[k.start():koniec]))
    return frag


def sprawdz_fragment(nr, tekst, wzor):
    """Porownuje jeden fragment raportu z wzorcem. Zwraca (status, lista bledow)."""
    if nr not in wzor:
        return "ZMYSLONY", ["wiersz nie jest anomalia w wyniku detekcji"]

    w = wzor[nr]
    niski = tekst.lower()
    liczby = _liczby(tekst)
    bledy = []

    # kolumna - ma padac wlasciwa, i nie ma byc podstawiona inna kolumna zrodlowa
    if w["kolumna"].lower() not in niski:
        inne = [c for c in w["kolumny_zrodlowe"]
                if c != w["kolumna"] and c.lower() in niski]
        bledy.append(f"zla kolumna (ma byc {w['kolumna']}"
                     + (f", jest {', '.join(inne)})" if inne else ", nie podano)"))

    if not _jest(w["zscore"], liczby):
        bledy.append(f"brak/zly z-score (ma byc {w['zscore']:.2f})")
    if not _jest(w["diff"], liczby):
        bledy.append(f"brak/zla roznica od sredniej kroczacej (ma byc {w['diff']:.2f})")

    podane = {n for n, wzorzec in MODELE.items() if re.search(wzorzec, tekst, re.IGNORECASE)}
    # "wykryta przez wszystkie trzy modele" wskazuje cala trojke jednoznacznie -
    # modele sa dokladnie trzy, wiec to poprawna parafraza, nie pominiecie nazw
    if w["glosy"] == 3 and re.search(r"wszystkie\s+trzy\s+model", tekst, re.IGNORECASE):
        podane = set(MODELE)
    if podane != w["modele"]:
        brak = w["modele"] - podane
        nadmiar = podane - w["modele"]
        opis = []
        if brak:
            opis.append("pominiete: " + ", ".join(sorted(brak)))
        if nadmiar:
            opis.append("dopisane: " + ", ".join(sorted(nadmiar)))
        bledy.append("zle modele (" + "; ".join(opis) + ")")

    # "3/3", "3 z 3", "3 na 3" albo liczba (cyfra lub slownie) tuz przed slowem "model"
    g = w["glosy"]
    wzorce = [rf"{g}\s*(?:/|z|na)\s*3",
              rf"(?:{SLOWNIE[g]})\s+model"]
    if not any(re.search(wz, tekst, re.IGNORECASE) for wz in wzorce):
        bledy.append(f"brak/zla liczba glosow (ma byc {g}/3)")

    # liczby opisujace rodzaj anomalii (tryb panelowy). Samej etykiety nie sprawdzamy -
    # modele odmieniaja ja po polsku ("odstaje"/"odstepowania"/"odstawanie"), a zadanie
    # wymaga zgodnosci liczb, nie konkretnego sformulowania.
    if w.get("nagla") is not None and not _jest(w["nagla"], liczby):
        bledy.append(f"brak/zla nagla zmiana (ma byc {w['nagla']:.2f})")
    if w.get("odstaje") is not None and not _jest(w["odstaje"], liczby):
        bledy.append(f"brak/zle odstawanie od innych (ma byc {w['odstaje']:.2f})")

    return ("ZGODNY" if not bledy else "NIEZGODNY"), bledy


def main():
    p = argparse.ArgumentParser()
    p.add_argument("raport", help="plik TXT z raportem pobranym z zakladki Raport")
    p.add_argument("--wynik", required=True, help="CSV z wynikiem detekcji (z indeksem wierszy)")
    p.add_argument("--ile", type=int, default=30, help="ile pierwszych opisanych wierszy sprawdzic")
    p.add_argument("--csv", help="zapis szczegolow do CSV")
    a = p.parse_args()

    wynik = pd.read_csv(a.wynik, index_col=0)
    wzor = fakty_wzorcowe(wynik)
    tekst = open(a.raport, encoding="utf-8").read()

    fragmenty = podziel_raport(tekst)
    if not fragmenty:
        print("Nie znalazlem w raporcie zadnego odwolania do numeru wiersza.")
        return

    # jeden wiersz moze byc wspomniany kilka razy - liczymy pierwsze wystapienie
    widziane, wybrane = set(), []
    for nr, frag in fragmenty:
        if nr in widziane:
            continue
        widziane.add(nr)
        wybrane.append((nr, frag))
        if len(wybrane) >= a.ile:
            break

    rzedy = []
    for nr, frag in wybrane:
        status, bledy = sprawdz_fragment(nr, frag, wzor)
        rzedy.append({"wiersz": nr, "status": status, "bledy": "; ".join(bledy)})

    tab = pd.DataFrame(rzedy)
    print(f"\nRaport: {os.path.basename(a.raport)}")
    print(f"Anomalii w wyniku detekcji: {len(wzor)} | opisanych wierszy w raporcie: "
          f"{len(widziane)} | sprawdzonych: {len(tab)}\n")
    print(tab.to_string(index=False, max_colwidth=90))

    zgodne = int((tab.status == "ZGODNY").sum())
    print(f"\nZGODNYCH: {zgodne}/{len(tab)} ({zgodne / len(tab):.0%})")

    licznik = {}
    for b in tab.bledy:
        for jeden in filter(None, b.split("; ")):
            klucz = re.sub(r"\(.*", "", jeden).strip()
            licznik[klucz] = licznik.get(klucz, 0) + 1
    if licznik:
        print("\nPowtarzajace sie bledy:")
        for k, v in sorted(licznik.items(), key=lambda x: -x[1]):
            print(f"  {v}x  {k}")

    if a.csv:
        tab.to_csv(a.csv, index=False)
        print(f"\nSzczegoly zapisane do {a.csv}")


if __name__ == "__main__":
    main()
