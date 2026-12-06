"""
Wejscie do trybu Test z app.py. Caly tryb Test siedzi w tym folderze - reszta
aplikacji (tryb Real) o nim nie wie, poza dwoma wywolaniami w app.py:

    tryb.przelacznik()     - przelacznik Real/Test i wgrywanie plikow .mat/.npz w panelu bocznym
    tryb.renderuj_walidacje() - dodatkowa zakladka Walidacja (reszta zakladek jak w Real)

Pliki w folderze:
    walidacja.py            - metryki na danych z etykietami (logika, bez interfejsu)
    zakladka_walidacja.py   - zakladka Walidacja (interfejs)
    pobierz_bdl.py          - skrypt: pobranie danych panelowych z BDL GUS
    wstrzyknij_anomalie.py  - skrypt: wstawienie bledow z etykietami do danych panelowych
    ocena.py                - skrypt: to samo co zakladka Walidacja, ale z terminala
"""

import streamlit as st

from frontend_streamlit.magazyn_danych import MagazynDanych
from tryb_test import zakladka_walidacja
from tryb_test.walidacja import walidacja

TRYBY = ["Real", "Test"]


def aktywny():
    """True, gdy uzytkownik wybral tryb Test."""
    return st.session_state.get("tryb_pracy", "Real") == "Test"


def przelacznik():
    """Panel boczny: wybor trybu i - tylko w trybie Test - wgrywanie benchmarkow
    .mat (ODDS) i .npz (ADBench). CSV i Excel wgrywa sie zwyklym polem ponizej."""
    st.session_state.setdefault("tryb_pracy", "Real")
    st.session_state.tryb_pracy = st.sidebar.radio(
        "Tryb pracy", TRYBY, horizontal=True,
        index=TRYBY.index(st.session_state.tryb_pracy),
        help="Real - wykrywanie anomalii w danych bez etykiet. Test - sprawdzenie, jak dobrze "
             "detektor trafia, na danych z oznaczonymi anomaliami (ODDS, ADBench, dane ze "
             "wstawionymi bledami).",
    )
    if not aktywny():
        return

    pliki = st.sidebar.file_uploader(
        "Benchmark z etykietami (.mat z ODDS, .npz z ADBench)", type=["mat", "npz"],
        accept_multiple_files=True, key="test_benchmark",
        help="Pliki z etykietami w CSV lub Excelu wgrywasz zwyklym polem ponizej.")
    if pliki and st.sidebar.button("Wczytaj benchmark", width="stretch"):
        for u in pliki:
            try:
                df = walidacja.wczytaj_benchmark(u, u.name)
                nazwa = MagazynDanych.dodaj(u.name.rsplit(".", 1)[0], df)
                st.sidebar.success(f"{nazwa}: {len(df)} wierszy, {int(df['label'].sum())} anomalii")
            except Exception as e:
                st.sidebar.error(f"{u.name} - blad wczytywania: {e}")
    st.sidebar.divider()


def renderuj_walidacje():
    """Zakladka Walidacja - jedyna rzecz, ktora tryb Test dodaje do zakladek trybu Real."""
    zakladka_walidacja.renderuj()
