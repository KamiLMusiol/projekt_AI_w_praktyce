"""
Wyglad aplikacji - kolory, wspolny styl wykresow plotly i CSS dla streamlita.

tu wpisywac kolory. Kolory tla/tekstu/akcentu dla samych widgetow siedza tez
w .streamlit/config.toml - jak zmieniasz palete, zmien w obu miejscach.
"""

import streamlit as st

# paleta "nowoczesny dashboard" - indygo, morski, czerwien dla anomalii, odcienie lupka
COL_PRIMARY = "#4F46E5"   # indygo - glowne serie, przyciski
COL_ACCENT = "#0D9488"    # morski - srednia kroczaca, drugi kolor
COL_ANOM = "#E11D48"      # malinowy - anomalie, zawsze ten sam
COL_GRID = "#E8ECF3"      # siatka wykresow
COL_TEXT = "#334155"      # tekst na wykresach

# kolejne serie na wykresach z wieloma kolumnami (liniowy, boxplot porownania)
COLORWAY = ["#4F46E5", "#0D9488", "#F59E0B", "#8B5CF6", "#0EA5E9", "#EC4899", "#84CC16", "#64748B"]

FONT_STACK = '"Source Sans Pro", "Source Sans 3", "Segoe UI", system-ui, -apple-system, sans-serif'

"""opis z-score uzywany w kilku miejscach (zakladka Anomalie, Detekcja) - zeby byl
 wszedzie taki sam tekst, trzymamy go w jednym miejscu zamiast kopiowac po plikach """
ZSCORE_HELP = (
    "Z-score mowi o ile odchylen standardowych dana wartosc odstaje od sredniej calej kolumny. "
    "0 = dokladnie srednia, 1 = jedno odchylenie powyzej, -2 = dwa odchylenia ponizej. "
    "Umownie |z| > 3 uznaje sie za wartosc nietypowa. "
    "Uwaga: srednia i odchylenie sa liczone z calej kolumny, wiec pojedyncza skrajna wartosc "
    "potrafi zawyzyc odchylenie i zaniżyc z-score pozostalych wierszy."
)

""" wspolny wyglad wszystkich wykresow - biala karta, lekka siatka, legenda nad wykresem.
uzywane przez kazdy wykres w wykresy.py (style_fig), wiec zmiana tutaj zmienia wszystkie"""
PLOT_LAYOUT = dict(
    plot_bgcolor="white",
    paper_bgcolor="white",
    colorway=COLORWAY,
    font=dict(family=FONT_STACK, color=COL_TEXT, size=12),
    title_font=dict(family=FONT_STACK, color="#0F172A", size=15),
    title_x=0.01,
    margin=dict(l=56, r=24, t=64, b=48),
    hoverlabel=dict(bgcolor="white", bordercolor="#CBD5E1", font_size=12,
                    font_family=FONT_STACK, font_color="#0F172A"),  # dymek
    legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="right", x=1,
                bgcolor="rgba(0,0,0,0)", borderwidth=0, font=dict(size=12)),
)

# osie - delikatna siatka, bez ramki dookola (mirror), bez linii zera
AXIS_STYLE = dict(showgrid=True, gridcolor=COL_GRID, gridwidth=1, zeroline=False,
                  showline=True, linecolor="#CBD5E1", linewidth=1, mirror=False,
                  ticks="outside", tickcolor="#CBD5E1", ticklen=4,
                  title_font=dict(size=12, color="#64748B"))


# CSS trzymany jako zwykly string, zeby bylo go latwo czytac i zmieniac.
# Selektory opieraja sie na data-testid streamlita (stabilne miedzy wersjami),
# nie na klasach st-emotion-cache-* (te zmieniaja sie przy kazdym wydaniu).
_CSS = """
<style>
:root {
    --ad-primary: #4F46E5;
    --ad-primary-dark: #4338CA;
    --ad-primary-soft: #EEF2FF;
    --ad-accent: #0D9488;
    --ad-anom: #E11D48;
    --ad-ink: #0F172A;
    --ad-muted: #64748B;
    --ad-border: #E2E8F0;
    --ad-card: #FFFFFF;
    --ad-shadow: 0 1px 2px rgba(15, 23, 42, .04), 0 4px 16px rgba(15, 23, 42, .05);
    --ad-shadow-hover: 0 2px 4px rgba(15, 23, 42, .06), 0 10px 28px rgba(15, 23, 42, .08);
}

/* Deploy i reszta opcji deweloperskich sa juz ukryte przez
[client] toolbarMode = "viewer" w .streamlit/config.toml */

/* zwijanie sidebara psulo sie (strzalka do przywrocenia znikala
razem z paskiem Deploy) - prosciej jest w ogole zablokowac
mozliwosc zwiniecia, sidebar zostaje zawsze widoczny.
Bez ograniczenia do konkretnego tagu, bo w skompilowanym froncie
ten sam data-testid moze byc na wrapperze, nie na <button> */
[data-testid="stSidebarCollapseButton"] { display: none !important; }
[data-testid="stSidebarCollapseButton"] * { display: none !important; }

/* ------------------------------------------------------------ uklad */
header[data-testid="stHeader"] { background: transparent; }
[data-testid="stMainBlockContainer"] {
    padding-top: 2.2rem;
    padding-bottom: 4rem;
    max-width: 1440px;
}

/* ------------------------------------------------------------ naglowek (st.title) */
[data-testid="stMain"] h1 {
    position: relative;
    margin: 0 0 1.4rem 0;
    padding: 1.7rem 2rem 2.9rem 2rem;
    border-radius: 18px;
    background:
        radial-gradient(circle at 92% 18%, rgba(129, 140, 248, .55) 0, rgba(129, 140, 248, 0) 38%),
        radial-gradient(circle at 70% 120%, rgba(13, 148, 136, .45) 0, rgba(13, 148, 136, 0) 45%),
        linear-gradient(120deg, #1E1B4B 0%, #312E81 45%, #4338CA 100%);
    color: #FFFFFF !important;
    font-size: 2.05rem;
    font-weight: 700;
    letter-spacing: -.01em;
    box-shadow: 0 10px 30px rgba(49, 46, 129, .25);
    overflow: hidden;
}
[data-testid="stMain"] h1 span { color: #FFFFFF !important; }
[data-testid="stMain"] h1::after {
    content: "Isolation Forest  \\00B7  LOF  \\00B7  One-Class SVM  \\00B7  raport z lokalnego modelu jezykowego";
    position: absolute;
    left: 2rem;
    bottom: 1.15rem;
    font-size: .95rem;
    font-weight: 400;
    letter-spacing: .01em;
    color: rgba(224, 231, 255, .85);
}
/* ikonka kotwicy (link do naglowka) - w naglowku zbedna */
[data-testid="stMain"] h1 [data-testid="stHeaderActionElements"] { display: none; }

/* ------------------------------------------------------------ naglowki sekcji */
[data-testid="stMain"] h2, [data-testid="stMain"] h3 {
    color: var(--ad-ink);
    font-weight: 700;
    letter-spacing: -.01em;
}
[data-testid="stMain"] h3 {
    display: flex;
    align-items: center;
    gap: .6rem;
}
[data-testid="stMain"] h3::before {
    content: "";
    display: inline-block;
    width: 6px;
    height: 1.15em;
    border-radius: 3px;
    background: linear-gradient(180deg, var(--ad-primary), var(--ad-accent));
    flex: none;
}
[data-testid="stMain"] h5 {
    color: var(--ad-muted);
    font-weight: 600;
    font-size: .92rem;
    text-transform: uppercase;
    letter-spacing: .04em;
}
[data-testid="stMain"] h4 {
    color: #334155;
    font-weight: 600;
    font-size: 1.08rem;
    padding-top: .8rem;
}

/* ------------------------------------------------------------ zakladki */
[data-testid="stTabs"] [role="tablist"] {
    gap: 4px;
    padding: 5px;
    background: var(--ad-card);
    border: 1px solid var(--ad-border);
    border-radius: 14px;
    box-shadow: var(--ad-shadow);
    margin-bottom: 1.2rem;
    overflow-x: auto;
}
[data-testid="stTab"] {
    padding: .5rem 1.05rem !important;
    border-radius: 10px;
    color: var(--ad-muted);
    font-weight: 600;
    transition: background-color .15s ease, color .15s ease;
}
[data-testid="stTab"] p { font-size: .98rem; font-weight: 600; }
[data-testid="stTab"]:hover { background: #F1F5F9; color: var(--ad-ink); }
[data-testid="stTab"][aria-selected="true"] {
    background: var(--ad-primary);
    color: #FFFFFF;
    box-shadow: 0 4px 12px rgba(79, 70, 229, .3);
}
[data-testid="stTab"][aria-selected="true"] p { color: #FFFFFF; }
[data-testid="stTabs"] .react-aria-SelectionIndicator { display: none; }

/* ------------------------------------------------------------ radio poziome = przelacznik "pigulki" */
[data-testid="stRadioGroup"][aria-orientation="horizontal"] {
    gap: 6px;
    flex-wrap: wrap;
}
[data-testid="stRadioGroup"][aria-orientation="horizontal"] [data-testid="stRadioOption"] {
    margin: 0;
    padding: .38rem .95rem;
    border: 1px solid var(--ad-border);
    border-radius: 999px;
    background: var(--ad-card);
    transition: all .15s ease;
}
[data-testid="stRadioGroup"][aria-orientation="horizontal"] [data-testid="stRadioOption"]:hover {
    border-color: #A5B4FC;
}
[data-testid="stRadioGroup"][aria-orientation="horizontal"] [data-testid="stRadioOption"][data-selected="true"] {
    background: var(--ad-primary-soft);
    border-color: var(--ad-primary);
}
[data-testid="stRadioGroup"][aria-orientation="horizontal"] [data-testid="stRadioOption"][data-selected="true"] p {
    color: var(--ad-primary-dark);
    font-weight: 600;
}
/* kolko radia w pigulce jest zbedne - zaznaczenie widac po kolorze
(label > [ukryty input] > div > [kolko] + [tekst]) */
[data-testid="stRadioGroup"][aria-orientation="horizontal"] [data-testid="stRadioOption"] > div > div:first-child:not([data-testid]) {
    display: none;
}

/* ------------------------------------------------------------ przyciski */
.stButton button, .stDownloadButton button {
    font-weight: 600;
    padding: .5rem 1.1rem;
    transition: transform .08s ease, box-shadow .15s ease, background-color .15s ease;
}
.stButton button[kind="primary"], .stDownloadButton button[kind="primary"] {
    background: linear-gradient(135deg, #6366F1 0%, #4F46E5 60%, #4338CA 100%);
    border: none;
    box-shadow: 0 4px 14px rgba(79, 70, 229, .28);
}
.stButton button[kind="primary"]:hover, .stDownloadButton button[kind="primary"]:hover {
    box-shadow: 0 6px 20px rgba(79, 70, 229, .38);
    transform: translateY(-1px);
}
[data-testid="stMain"] .stButton button[kind="secondary"],
[data-testid="stMain"] .stDownloadButton button[kind="secondary"] {
    background: var(--ad-card);
    box-shadow: var(--ad-shadow);
}
.stButton button:disabled { box-shadow: none !important; transform: none !important; }

/* ------------------------------------------------------------ metryki = karty KPI */
[data-testid="stMain"] div[data-testid="stMetric"] {
    position: relative;
    background: var(--ad-card);
    border: 1px solid var(--ad-border);
    border-radius: 14px;
    padding: 1rem 1.2rem 1rem 1.4rem;
    box-shadow: var(--ad-shadow);
    overflow: hidden;
    transition: box-shadow .15s ease;
}
[data-testid="stMain"] div[data-testid="stMetric"]:hover { box-shadow: var(--ad-shadow-hover); }
[data-testid="stMain"] div[data-testid="stMetric"]::before {
    content: "";
    position: absolute;
    left: 0; top: 0; bottom: 0;
    width: 4px;
    background: linear-gradient(180deg, var(--ad-primary), var(--ad-accent));
}
[data-testid="stMetricLabel"] p {
    color: var(--ad-muted);
    font-size: .8rem !important;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: .05em;
}
div[data-testid="stMetricValue"] {
    color: var(--ad-ink);
    font-weight: 700;
    font-variant-numeric: tabular-nums;
}

/* ------------------------------------------------------------ karty: tabele, wykresy, rozwijane */
[data-testid="stMain"] div[data-testid="stDataFrame"] {
    border-radius: 12px;
    box-shadow: var(--ad-shadow);
    overflow: hidden;
}
[data-testid="stMain"] div[data-testid="stPlotlyChart"] {
    background: var(--ad-card);
    border: 1px solid var(--ad-border);
    border-radius: 14px;
    padding: 6px 6px 2px 6px;
    box-shadow: var(--ad-shadow);
    overflow: hidden;
}
[data-testid="stMain"] div[data-testid="stExpander"] details {
    background: var(--ad-card);
    border: 1px solid var(--ad-border);
    border-radius: 12px;
    box-shadow: 0 1px 2px rgba(15, 23, 42, .03);
}
[data-testid="stMain"] div[data-testid="stExpander"] summary p { font-weight: 600; }
[data-testid="stMain"] div[data-testid="stExpander"] summary:hover p { color: var(--ad-primary); }

/* ------------------------------------------------------------ komunikaty */
div[data-testid="stAlert"] > div {
    border-radius: 12px;
    border-left: 4px solid currentColor;
}

/* pola formularzy sa biale dzieki secondaryBackgroundColor w config.toml */

/* pasek postepu generowania raportu */
[data-testid="stProgress"] [role="progressbar"] > div > div > div {
    background: linear-gradient(90deg, var(--ad-primary), var(--ad-accent)) !important;
}

hr { border-color: var(--ad-border) !important; }

/* ------------------------------------------------------------ panel boczny */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0F172A 0%, #111C36 60%, #172554 100%);
}
section[data-testid="stSidebar"] [data-testid="stSidebarHeader"] { min-height: 1rem; height: 1rem; }

/* tytul panelu ("Detekcja anomalii") jest rysowany po przelaczniku trybu -
przenosimy go wizualnie na sama gore, jak logo aplikacji */
[data-testid="stSidebarUserContent"] [data-testid="stVerticalBlock"] > div:has(h1) { order: -1; }
section[data-testid="stSidebar"] h1 {
    display: flex;
    align-items: center;
    gap: .65rem;
    font-size: 1.3rem;
    font-weight: 700;
    color: #FFFFFF;
    padding: .2rem 0 1rem 0;
    border-bottom: 1px solid rgba(148, 163, 184, .18);
}
section[data-testid="stSidebar"] h1::before {
    content: "";
    width: 30px; height: 30px;
    flex: none;
    border-radius: 9px;
    background:
        radial-gradient(circle at 70% 30%, #FDA4AF 0 3px, transparent 4px),
        linear-gradient(135deg, #818CF8, #0D9488);
    box-shadow: 0 4px 14px rgba(129, 140, 248, .45);
}
section[data-testid="stSidebar"] h1 [data-testid="stHeaderActionElements"] { display: none; }

section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {
    color: #CBD5E1;
    font-weight: 600;
    font-size: .86rem;
}
section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p { color: #94A3B8; }
section[data-testid="stSidebar"] hr { border-color: rgba(148, 163, 184, .18) !important; }

/* przelacznik Real/Test - segmentowy, na cala szerokosc */
section[data-testid="stSidebar"] [data-testid="stElementContainer"]:has([data-testid="stRadio"]),
section[data-testid="stSidebar"] [data-testid="stRadio"],
section[data-testid="stSidebar"] [data-testid="stRadio"] > div { width: 100% !important; }
section[data-testid="stSidebar"] [data-testid="stRadioGroup"][aria-orientation="horizontal"] {
    width: 100%;
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 4px;
    padding: 4px;
    background: rgba(15, 23, 42, .55);
    border: 1px solid #334155;
    border-radius: 12px;
}
section[data-testid="stSidebar"] [data-testid="stRadioGroup"][aria-orientation="horizontal"] [data-testid="stRadioOption"] {
    justify-content: center;
    background: transparent;
    border: none;
    border-radius: 9px;
}
section[data-testid="stSidebar"] [data-testid="stRadioGroup"][aria-orientation="horizontal"] [data-testid="stRadioOption"] > div {
    width: 100%;
    justify-content: center;
}
section[data-testid="stSidebar"] [data-testid="stRadioGroup"][aria-orientation="horizontal"] [data-testid="stRadioOption"] p {
    color: #94A3B8;
}
section[data-testid="stSidebar"] [data-testid="stRadioGroup"][aria-orientation="horizontal"] [data-testid="stRadioOption"][data-selected="true"] {
    background: #4F46E5;
    box-shadow: 0 4px 12px rgba(79, 70, 229, .45);
}
section[data-testid="stSidebar"] [data-testid="stRadioGroup"][aria-orientation="horizontal"] [data-testid="stRadioOption"][data-selected="true"] p {
    color: #FFFFFF;
}

section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] {
    background: rgba(30, 41, 59, .6);
    border: 1.5px dashed #475569;
    border-radius: 12px;
}
section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"]:hover { border-color: #818CF8; }
section[data-testid="stSidebar"] [data-testid="stFileChip"] { background: #1E293B; border-radius: 8px; }
section[data-testid="stSidebar"] .stButton button[kind="secondary"] {
    background: transparent;
    color: #C7D2FE;
    border: 1px solid #6366F1;
}
section[data-testid="stSidebar"] .stButton button[kind="secondary"]:hover {
    background: rgba(99, 102, 241, .15);
    color: #FFFFFF;
}
section[data-testid="stSidebar"] .stButton button[kind="primary"] {
    background: linear-gradient(135deg, #818CF8 0%, #6366F1 50%, #4F46E5 100%);
    color: #FFFFFF;
    box-shadow: 0 4px 16px rgba(99, 102, 241, .4);
}
</style>
"""


class Wyglad:
    """Caly CSS aplikacji w jednym miejscu. Wywolywane raz, na samej gorze app.py,
    zanim cokolwiek innego sie wyrysuje."""

    @staticmethod
    def zastosuj():
        """wstrzykuje CSS - kolory zgodne z .streamlit/config.toml"""
        st.markdown(_CSS, unsafe_allow_html=True)
