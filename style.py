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
.st-key-navbar {background:transparent;border-bottom:1px solid var(--line);padding:.1rem 0 .3rem}
.brand {font:750 1.4rem/1.1 Jakarta,sans-serif;letter-spacing:-.065em;color:var(--ink);white-space:nowrap}
.brand b {color:var(--accent);font-weight:500}
.st-key-navbar [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]) {display:grid;grid-template-columns:minmax(8rem,1fr) minmax(0,auto) minmax(8rem,1fr);align-items:center;gap:1rem}
.st-key-navbar [data-testid="stColumn"] {width:100%;min-width:0}
.st-key-navlinks {display:flex;flex-direction:row;flex-wrap:nowrap;gap:.18rem;overflow-x:auto;scrollbar-width:thin}
.st-key-navlinks {justify-content:safe center}
.st-key-navbar .st-key-navtools {width:max-content;max-width:100%;margin-inline-start:auto}
.st-key-navbar .brand {display:flex;align-items:center;gap:.45rem;min-height:44px;margin:0}
.st-key-navbar [data-testid="stMarkdownContainer"]:has(.brand) {display:flex;align-items:center}
.brand-symbol {position:relative;display:inline-block;width:27px;height:27px;flex:none;
               border-radius:6px;background:var(--accent);color:var(--background-color,#fff)}
.brand-symbol::before {content:"";position:absolute;left:5px;top:5px;width:17px;height:17px;
                       background:currentColor;clip-path:polygon(50% 0,100% 38%,100% 100%,0 100%,0 38%)}
.brand-symbol::after {content:"";position:absolute;left:9px;top:13px;width:4px;height:4px;
                      border-radius:50%;background:var(--accent);box-shadow:5px 0 var(--accent),2.5px 5px var(--accent)}
.st-key-navlinks .stElementContainer {flex:0 0 auto}
.st-key-navlinks button {min-height:44px;padding:.45rem .65rem;background:transparent;color:#45544d;border:0;border-radius:6px;white-space:nowrap}
.st-key-navlinks button p {font-size:.83rem;font-weight:600}
.st-key-navlinks button[kind="primary"],.st-key-navlinks button[data-testid="stBaseButton-primary"] {background:#deeee5;color:#134e3d}
.st-key-navlinks button:hover {background:#edf3ee;color:var(--ink)}
.st-key-navbar [data-testid="stPopover"] button {min-height:44px;background:white;color:var(--ink);border-color:var(--line)}
.st-key-navtools {flex-wrap:nowrap;gap:0;border-inline-start:1px solid var(--line);padding-inline-start:.4rem}
.st-key-navbar .st-key-navtools button {
  width:44px;min-height:44px;border:0;border-radius:7px;padding:0;background:transparent;color:var(--ink)
}
.st-key-navbar .st-key-navtools button:hover,
.st-key-navbar .st-key-navtools button:active,
.st-key-navbar .st-key-navtools button[aria-expanded="true"] {
  background:color-mix(in srgb,var(--accent) 13%,transparent);color:var(--accent)
}
.st-key-navbar .st-key-navtools button:focus-visible {outline:2px solid var(--accent);outline-offset:-2px}
.st-key-navtools [data-testid="stPopover"] button [data-testid="stIconMaterial"]:last-child:not(:first-child) {display:none}
.st-key-loginbox {
  max-width:29rem;margin:clamp(1.5rem,9vh,6rem) auto 0;
  padding:clamp(1.15rem,5vw,2.5rem);background:#fff;border:1px solid var(--line);
  border-top:3px solid var(--accent);border-radius:10px
}
.st-key-loginbox .brand {display:inline-flex;align-items:center;gap:.45rem;margin-bottom:.6rem}
.st-key-loginbox h1 {font-size:clamp(1.75rem,5.4vw,2.45rem)}
.st-key-loginbox input {min-height:44px}
.st-key-loginbox [data-testid="stFormSubmitButton"] button {min-height:44px}
.st-key-loginbox h1,.page-head h1 {font-family:Jakarta,sans-serif;font-weight:650;line-height:1.12;letter-spacing:-.055em;color:var(--ink);padding:0}
.page-head h1 {font-size:clamp(2rem,4vw,3.25rem)}
.page-head {margin:1.25rem 0 .65rem}
.page-head p {color:#526055;max-width:72ch;margin:.55rem 0 0}
.page-head p:empty {display:none}
.st-key-kpi {background:#eaf1ec;border-block:1px solid #d4e2d8;padding:1rem clamp(.8rem,2vw,1.6rem)}
[data-testid="stMetricValue"] {font-family:Jakarta,sans-serif;font-weight:600;letter-spacing:-.05em;color:var(--accent);font-variant-numeric:tabular-nums}
[class*="st-key-card_"] {border-top:1px solid var(--line);padding-top:.7rem}
h3 {font-size:1.12rem !important;color:var(--ink)}
[data-testid="stForm"] {border:0;padding:0}
[data-testid="stFormSubmitButton"] button[kind="primaryFormSubmit"],
[data-testid="stFormSubmitButton"] button[kind="primary"] {background:var(--accent);color:white;border-color:var(--accent)}
.st-key-hapus_warga button {color:#a8372b;border-color:#d4928d}
button:focus-visible {outline:2px solid var(--accent);outline-offset:2px}
@media(max-width:1100px){
  .st-key-navbar [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]) {grid-template-columns:minmax(0,1fr) auto;gap:0 .75rem}
  .st-key-navbar [data-testid="stColumn"]:nth-child(2) {grid-area:2 / 1 / 3 / -1}
  .st-key-navbar [data-testid="stColumn"]:nth-child(3) {grid-area:1 / 2}
}
.st-key-intel_summary {background:#eaf1ec;border-inline-start:3px solid var(--accent);padding:1rem 1.25rem;margin:.4rem 0}
[data-testid="stDataFrame"] {border:1px solid var(--line);border-radius:8px}
[data-testid="stTabs"] [role="tab"] {min-height:44px}
.st-key-aksi_kelola {padding-bottom:.6rem;border-bottom:1px solid var(--line)}
.st-key-penduduk_toolbar {max-width:40rem}
.st-key-penduduk_toolbar [data-testid="stHorizontalBlock"] {
  display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:center;gap:.55rem
}
.st-key-penduduk_toolbar [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:nth-child(3)) {
  grid-template-columns:minmax(0,1fr) auto auto
}
.st-key-penduduk_toolbar [data-testid="stDownloadButton"] button {min-height:44px;white-space:nowrap}
.st-key-penduduk_toolbar [data-testid="stColumn"] {width:100%;min-width:0}
.st-key-penduduk_toolbar [data-testid="stPopover"] button {min-height:44px;white-space:nowrap}
.st-key-mode_kelola button {
  min-height:44px;border-radius:4px;padding:.45rem .8rem;border:1px solid var(--line)
}
.st-key-mode_kelola button[aria-checked="true"] {
  background:#deeee5;color:#134e3d;border-color:var(--accent)
}
.st-key-edit_actions,.st-key-input_actions {flex-wrap:wrap;gap:.5rem}
:is(.st-key-edit_actions,.st-key-input_actions) button {min-height:44px;padding-inline:.65rem}
.st-key-filter_temuan button {min-height:44px;border-radius:4px}
.st-key-filter_temuan button[kind="primary"] {background:#deeee5;color:#134e3d;border-color:var(--accent)}
@media(max-width:1100px){
  .st-key-kpi [data-testid="stHorizontalBlock"]{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:1rem}
  .st-key-kpi [data-testid="stColumn"]{width:100%;min-width:0}
}
@media(max-width:700px){
  .block-container{padding:.65rem .85rem 3rem}
  .st-key-loginbox{margin-top:2rem}
  .st-key-navlinks {display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.25rem;overflow:visible}
  .st-key-navlinks :is(.stElementContainer,.stButton,button){width:100%;min-width:0}
  .st-key-navlinks button {white-space:normal;padding:.35rem}
  .st-key-navlinks button p {font-size:.8rem}
  .st-key-penduduk_toolbar [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:nth-child(3)) {
    grid-template-columns:minmax(0,1fr) auto
  }
  .st-key-penduduk_toolbar [data-testid="stColumn"]:first-child {grid-column:1/-1}
  .st-key-filter_temuan,.st-key-edit_actions,.st-key-input_actions {flex-wrap:wrap}
  [data-testid="stDataFrame"] {max-width:100%;overflow-x:auto}
  .st-key-kpi [data-testid="stHorizontalBlock"]{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1rem}
  .st-key-kpi [data-testid="stColumn"]{width:100%;min-width:0}
  [data-testid="stMetricLabel"] p{white-space:normal}
  [data-testid="stMetricValue"]{font-size:clamp(1.35rem,5.5vw,1.75rem)}
}
</style>
""".replace("FONT_DATA", FONT_DATA)

CSS_GELAP = """
<style>
:root {--ink:#e3eee8;--accent:#8ddbb7;--line:#40564c;--text-color:#e3eee8;
       --background-color:#14201c;--secondary-background-color:#23352d;--primary-color:#8ddbb7}
.stApp {color-scheme:dark;background:#14201c;color:var(--ink)}
.stApp :is(p,label,small),.stApp [data-testid="stMetricLabel"] {color:inherit}
.st-key-loginbox,.st-key-kpi,.st-key-intel_summary {background:#23352d;border-color:var(--line)}
.st-key-navbar [data-testid="stPopover"] button,
.stApp [data-testid="stBaseButton-secondary"] {background:#23352d;color:var(--ink);border-color:var(--line)}
.st-key-navlinks button[kind="primary"],.st-key-filter_temuan button[kind="primary"],
.st-key-mode_kelola button[aria-checked="true"] {background:#315b4b;color:#effff6}
.stApp [data-testid="stFormSubmitButton"] button:is([kind="primary"],[kind="primaryFormSubmit"]) {color:#102a20}
.stApp .st-key-hapus_warga button {color:#ffb6aa;border-color:#d4928d}
:is(.stApp,[data-testid="stPopoverBody"],[role="dialog"]) [data-baseweb="input"],
:is(.stApp,[data-testid="stPopoverBody"],[role="dialog"]) [data-baseweb="select"] > div,
[data-testid="stPopoverBody"],[role="dialog"],[role="listbox"] {background:#23352d;color:var(--ink)}
.stApp input,[role="dialog"] input,[data-testid="stPopoverBody"] input {color:var(--ink)}
</style>
"""
