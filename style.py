"""Tema register penduduk untuk Streamlit dan Plotly."""

from base64 import b64encode
from pathlib import Path

FONT_DATA = b64encode((Path(__file__).parent / "assets/fonts/plus-jakarta-sans.woff2").read_bytes()).decode("ascii")

PALET = ["#08685a", "#377aa4", "#d68a31", "#c26144", "#80649d", "#387c63", "#aa774e", "#546d79"]
WARNA_KEL = {"Sangat Rentan": "#893d32", "Rentan": "#c93b36", "Menengah": "#dfad19", "Sejahtera": "#258653"}
WARNA_JK = {"Laki-laki": "#197a75", "Perempuan": "#db8258"}
CHART_CFG = {"displayModeBar": False, "responsive": True}

CSS = """
<style>
@font-face {font-family:Jakarta;src:url(data:font/woff2;base64,FONT_DATA) format("woff2");font-weight:200 800;font-display:swap}
:root {--ink:#1e302c;--accent:#166650;--line:#d8dfda}
.stApp, .stApp :is(h1,h2,h3,p,label,button,input,textarea), [data-testid="stMetricValue"] {font-family:Jakarta,sans-serif}
.stApp {background:#f8faf7;color:var(--ink)}
[data-testid="stHeader"], [data-testid="stToolbar"], #MainMenu, footer {display:none}
.block-container {max-width:1300px;padding:1.4rem clamp(1.1rem,4vw,3.5rem) 4rem}
.st-key-navbar,.masthead {background:#fff;border:1px solid var(--line);border-radius:12px;padding:.55rem 1rem}
.brand,.masthead {font:750 1.4rem/1.1 Jakarta,sans-serif;letter-spacing:-.065em;color:var(--ink);white-space:nowrap}
.brand b {color:var(--accent);font-weight:500}
.st-key-navbar [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]) {display:grid;grid-template-columns:auto minmax(0,1fr) auto;align-items:center;gap:1rem}
.st-key-navbar [data-testid="stColumn"] {width:100%;min-width:0}
.st-key-navlinks {display:flex;flex-direction:row;flex-wrap:nowrap;gap:.18rem;overflow-x:auto;scrollbar-width:thin}
.st-key-navlinks .stElementContainer {flex:0 0 auto}
.st-key-navlinks button {min-height:44px;padding:.45rem .65rem;background:transparent;color:#45544d;border:0;border-radius:6px;white-space:nowrap}
.st-key-navlinks button p {font-size:.83rem;font-weight:600}
.st-key-navlinks button[kind="primary"],.st-key-navlinks button[data-testid="stBaseButton-primary"] {background:#deeee5;color:#134e3d}
.st-key-navlinks button:hover {background:#edf3ee;color:var(--ink)}
.st-key-navbar [data-testid="stPopover"] button {min-height:44px;background:white;color:var(--ink);border-color:var(--line)}
.st-key-loginbox {max-width:25rem;margin:clamp(2rem,10vh,7rem) auto 0;padding-top:1.4rem}
.st-key-loginbox h1,.page-head h1 {font:650 clamp(2rem,4vw,3.25rem)/1.12 Jakarta,sans-serif;letter-spacing:-.055em;color:var(--ink);padding:0}
.page-head {margin:1.25rem 0 .65rem}
.page-head p {color:#526055;max-width:72ch;margin:.55rem 0 0}
.page-head p:empty {display:none}
.st-key-kpi {background:#eaf1ec;border-block:1px solid #d4e2d8;padding:1rem clamp(.8rem,2vw,1.6rem)}
[data-testid="stMetricValue"] {font-family:Jakarta,sans-serif;font-weight:600;letter-spacing:-.05em;color:var(--accent);font-variant-numeric:tabular-nums}
[class*="st-key-card_"] {border-top:1px solid var(--line);padding-top:.7rem}
h3 {font-size:1.12rem !important;color:var(--ink)}
[data-testid="stForm"] {border:0;padding:0}
[data-testid="stFormSubmitButton"] button {background:var(--accent);color:white;border-color:var(--accent)}
[data-testid="stFormSubmitButton"] button:hover {background:#173e32;color:white}
button:focus-visible {outline:2px solid var(--accent);outline-offset:2px}
@media(max-width:1100px){
  .st-key-navbar [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]) {grid-template-columns:minmax(0,1fr) auto;gap:.3rem .75rem}
  .st-key-navbar [data-testid="stColumn"]:nth-child(2) {grid-area:2 / 1 / 3 / -1;border-top:1px solid var(--line);padding-top:.3rem}
  .st-key-navbar [data-testid="stColumn"]:nth-child(3) {grid-area:1 / 2}
}
.st-key-intel_summary {background:#eaf1ec;border-inline-start:3px solid var(--accent);padding:1rem 1.25rem;margin:.4rem 0}
[data-testid="stDataFrame"] {border:1px solid var(--line);border-radius:8px}
[data-testid="stTabs"] [role="tab"] {min-height:44px}
.st-key-aksi_kelola {padding-bottom:.6rem;border-bottom:1px solid var(--line)}
@media(max-width:700px){
  .block-container{padding:.65rem .85rem 3rem}
  .st-key-navbar{padding:.45rem .65rem}
  .st-key-loginbox{margin-top:2rem}
  .st-key-kpi [data-testid="stHorizontalBlock"]{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1rem}
  .st-key-kpi [data-testid="stColumn"]{width:100%;min-width:0}
  [data-testid="stMetricLabel"] p{white-space:normal}
}
</style>
""".replace("FONT_DATA", FONT_DATA)
