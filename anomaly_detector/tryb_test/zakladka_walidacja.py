"""
Zakladka Walidacja - widoczna tylko w trybie Test (renderowana przez tryb.py). Puszcza detektor na pliku
z etykietami (ground truth) i pokazuje, jak dobrze modele trafiaja.
Logika liczenia siedzi w backend_ml_llm/walidacja.py, tu jest tylko interfejs.
"""

import pandas as pd
import streamlit as st

from tryb_test.walidacja import walidacja
from frontend_streamlit.magazyn_danych import MagazynDanych
from frontend_streamlit.narzedzia import Narzedzia
from frontend_streamlit.pola import Pola


def _pokaz_wynik(out, tytul):
    """Tabela metryk, macierz pomylek i recall wg typu bledu dla jednego przebiegu."""
    st.markdown(f"#### {tytul}")
    st.caption(f"Wierszy: {out['liczba_wierszy']} | prawdziwych anomalii: {out['liczba_anomalii']} "
               f"({out['liczba_anomalii'] / out['liczba_wierszy']:.1%})")

    st.dataframe(out["metryki"].round(3), width="stretch", hide_index=True)

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("##### Macierz pomylek (glosowanie 2/3)")
        st.dataframe(out["macierz"], width="stretch")
    if "wg_typu" in out:
        with c2:
            st.markdown("##### Ktore typy anomalii model lapie")
            st.dataframe(out["wg_typu"].round(3), width="stretch")


def renderuj():
    raw_df = MagazynDanych.aktywny_df()
    # klucze pol z nazwa zbioru - inaczej po zmianie zbioru pola pamietalyby
    # kolumny poprzedniego pliku
    zb = st.session_state.aktywny
    st.subheader("Walidacja na danych z etykietami")
    st.caption("Plik musi miec kolumne z prawda: 1 = anomalia, 0 = norma. Detektor jej nie widzi - "
               "sluzy tylko do porownania z jego wskazaniami.")

    kolumny = list(raw_df.columns)
    zgadnieta = walidacja.zgadnij_etykiete(raw_df)
    if zgadnieta is None:
        st.warning("Nie znalazlem kolumny z etykieta (label, gt_anomalia, y, ...). Ten plik "
                   "chyba jej nie ma - walidacja potrzebuje danych z oznaczonymi anomaliami. "
                   "Wybierz kolumne recznie albo wgraj plik z etykietami.")

    c1, c2 = st.columns(2)
    with c1:
        kol_etykiety = st.selectbox(
            "Kolumna z etykieta (ground truth)", kolumny,
            index=kolumny.index(zgadnieta) if zgadnieta else 0, key=f"wal_etykieta_{zb}")
    with c2:
        opcje_typu = ["(brak)"] + [c for c in kolumny if c != kol_etykiety]
        kol_typu = st.selectbox(
            "Kolumna z typem anomalii (opcjonalnie)", opcje_typu,
            index=opcje_typu.index("gt_typ") if "gt_typ" in opcje_typu else 0, key=f"wal_typ_{zb}",
            help="Np. gt_typ z danych ze wstawionymi bledami. Pokazuje recall osobno dla kazdego typu.")
    kol_typu = None if kol_typu == "(brak)" else kol_typu

    # kolumny pomocnicze z ground truth nie moga trafic do modeli
    pomin = {kol_etykiety, kol_typu, "gt_kolumna"}
    num_cols = [c for c in raw_df.select_dtypes(include="number").columns if c not in pomin]
    feature_cols = st.multiselect("Kolumny do analizy", num_cols, default=num_cols, key=f"wal_cechy_{zb}",
                                  help="Etykieta jest wykluczona automatycznie.")

    tryb = st.radio("Rodzaj danych", ["Zwykla tabela (np. ODDS, ADBench)",
                                      "Szereg czasowy z podzialem na jednostki"], key=f"wal_tryb_{zb}")
    group_col = time_col = None
    cechy_kroczace = False
    porownaj = False

    if tryb.startswith("Szereg"):
        cg1, cg2 = st.columns(2)
        with cg1:
            group_col = st.selectbox("Kolumna z jednostka", kolumny, key=f"wal_group_{zb}")
        with cg2:
            time_col = st.selectbox("Kolumna z okresem", kolumny,
                                    index=min(1, len(kolumny) - 1), key=f"wal_time_{zb}")
        porownaj = st.checkbox(
            "Porownaj z trybem zwyklym", value=True, key=f"wal_porownaj_{zb}",
            help="Ten sam plik drugi raz, ale bez cech liczonych per jednostka. "
                 "Pokazuje, ile daje uwzglednienie czasu.")
    else:
        cechy_kroczace = st.checkbox(
            "Cechy kroczace (srednie, roznice miedzy wierszami)", value=False, key=f"wal_rolling_{zb}",
            help="Domyslnie wylaczone - w zbiorach typu ODDS kolejnosc wierszy nic nie znaczy.")

    # to_numeric zamiast astype(float) - jesli ktos wybierze kolumne tekstowa, nie wywala sie
    y = (pd.to_numeric(raw_df[kol_etykiety], errors="coerce").fillna(0) > 0) if kol_etykiety in raw_df else None
    prawdziwy_odsetek = float(y.mean()) if y is not None else 0.05
    domyslny = min(max(round(prawdziwy_odsetek, 3), 0.001), 0.5)

    c1, c2 = st.columns(2)
    with c1:
        contamination = Pola.num_field(
            "Oczekiwany odsetek anomalii", 0.001, 0.5, domyslny, 0.01, f"wal_contamination_{zb}",
            is_int=False,
            help=f"Domyslnie prawdziwy odsetek z etykiet ({prawdziwy_odsetek:.1%}). Wtedy precision "
                 "i recall sa porownywalne miedzy modelami. ROC-AUC i PR-AUC od tego nie zaleza.")
    with c2:
        window = Pola.num_field("Okno sredniej kroczacej", 2, max(len(raw_df), 2), 10, 1, f"wal_window_{zb}")

    if st.button("Uruchom walidacje", type="primary"):
        if not feature_cols:
            st.error("Wybierz przynajmniej jedna kolumne do analizy.")
            return
        if group_col is not None and group_col == time_col:
            st.error("Kolumna z jednostka i kolumna z okresem musza byc rozne.")
            return
        with st.spinner("Licze..."):
            try:
                wyniki = {"glowny": walidacja.ocen(
                    raw_df, kol_etykiety, feature_cols, contamination, group_col, time_col,
                    cechy_kroczace, window, kol_typu=kol_typu)}
                if porownaj:
                    # w trybie zwyklym kolumny jednostki i okresu nie moga byc cechami
                    cechy_zw = [c for c in feature_cols if c not in (group_col, time_col)]
                    wyniki["zwykly"] = walidacja.ocen(
                        raw_df, kol_etykiety, cechy_zw, contamination,
                        cechy_kroczace=False, window=window, kol_typu=kol_typu)
                wyniki["zbior"] = st.session_state.aktywny
                st.session_state.walidacja = wyniki
            except Exception as e:
                st.error(f"Blad walidacji: {e}")
                return

    wyniki = st.session_state.get("walidacja")
    if not wyniki or wyniki.get("zbior") != st.session_state.aktywny:
        return  # brak wyniku albo wynik dotyczy innego zbioru

    _pokaz_wynik(wyniki["glowny"], "Wyniki" if "zwykly" not in wyniki else "Tryb panelowy")
    if "zwykly" in wyniki:
        _pokaz_wynik(wyniki["zwykly"], "Tryb zwykly (bez cech per jednostka)")

    st.caption("ROC-AUC i PR-AUC licza sie z ciaglych wynikow modeli, wiec nie zaleza od progu. "
               "Losowy model ma ROC-AUC = 0.5 i PR-AUC = odsetek anomalii. Precision, recall i F1 "
               "licza sie z decyzji 0/1, wiec zaleza od ustawionego odsetka anomalii.")

    # dwa przyciski obok siebie - mniej przewijania pod tabelami
    c1, c2, _ = st.columns([1, 1, 2])
    with c1:
        Narzedzia.przycisk_pobierania(
            "Pobierz metryki (CSV)", Narzedzia.to_csv_bytes(wyniki["glowny"]["metryki"]),
            "metryki_walidacji.csv", "text/csv", key="wal_pob_metryki")
    with c2:
        Narzedzia.przycisk_pobierania(
            "Pobierz pelny wynik (CSV)", Narzedzia.to_csv_bytes(wyniki["glowny"]["wynik"]),
            "wynik_walidacji.csv", "text/csv", key="wal_pob_wynik")
