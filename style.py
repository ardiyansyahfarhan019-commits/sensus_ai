"""Seluruh tampilan (CSS + tema grafik) dipusatkan di sini agar mudah diubah."""

PALET = ["#0F766E", "#3B82F6", "#F59E0B", "#EF4444", "#8B5CF6", "#10B981", "#EC4899", "#64748B"]
WARNA_KEL = {"Sangat Rentan": "#B91C1C", "Rentan": "#EF4444", "Menengah": "#F59E0B", "Sejahtera": "#10B981"}
WARNA_JK = {"Laki-laki": "#3B82F6", "Perempuan": "#EC4899"}
CHART_CFG = {"displayModeBar": False, "responsive": True}

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

:root{
  --c1:#0B3C5D; --c2:#0F766E; --bg:#F3F6F9; --card:#FFFFFF;
  --line:#E3E8EF; --txt:#1F2933; --mut:#667085;
  --shadow:0 2px 10px rgba(16,24,40,.06);
}
html, body, .stApp, [data-testid="stAppViewContainer"], button, input, textarea, select {
  font-family:'Inter','Segoe UI',system-ui,-apple-system,sans-serif !important;
}
.stApp{background:var(--bg);}

/* sembunyikan elemen bawaan Streamlit yang tidak dipakai */
[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"], #MainMenu, footer,
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="collapsedControl"]{
  display:none !important;
}
.block-container{padding:0 2rem 2rem !important; max-width:1400px;}

/* ================= NAVBAR ================= */
.st-key-navbar{
  position:sticky; top:.75rem; z-index:1000; margin:.9rem 0 1.4rem;
  background:linear-gradient(100deg,var(--c1),var(--c2));
  border-radius:16px; padding:.55rem 1rem; box-shadow:0 8px 24px rgba(11,60,93,.25);
}
.st-key-navbar [data-testid="stHorizontalBlock"]{align-items:center; gap:.75rem;}
.brand{color:#fff; font-size:1.35rem; font-weight:700; letter-spacing:-.3px; white-space:nowrap;}
.brand b{color:#7EE7D1;}
.st-key-navbar [data-testid="stRadio"] [role="radiogroup"]{
  gap:.15rem; flex-wrap:nowrap; overflow-x:auto; scrollbar-width:none; justify-content:flex-start;
}
.st-key-navbar [role="radiogroup"]::-webkit-scrollbar{display:none;}
.st-key-navbar label[data-testid="stRadioOption"], .st-key-navbar label[data-baseweb="radio"]{
  padding:.42rem .8rem !important; border-radius:999px; margin:0; cursor:pointer;
  transition:background .15s; white-space:nowrap;
}
/* sembunyikan bulatan radio -> tampil sebagai tab/pill */
.st-key-navbar label[data-testid="stRadioOption"] > div > div:first-child,
.st-key-navbar label[data-baseweb="radio"] > div:first-child{display:none !important;}
.st-key-navbar label[data-testid="stRadioOption"] p, .st-key-navbar label[data-baseweb="radio"] p{
  color:rgba(255,255,255,.92) !important; font-weight:600; font-size:.88rem; margin:0; white-space:nowrap;
}
.st-key-navbar label[data-testid="stRadioOption"]:hover, .st-key-navbar label[data-baseweb="radio"]:hover{
  background:rgba(255,255,255,.16);
}
.st-key-navbar label[data-testid="stRadioOption"][data-selected="true"],
.st-key-navbar label[data-baseweb="radio"]:has(input:checked){background:#fff;}
.st-key-navbar label[data-testid="stRadioOption"][data-selected="true"] p,
.st-key-navbar label[data-baseweb="radio"]:has(input:checked) p{color:var(--c2) !important;}
.st-key-navbar [data-testid="stPopover"]{display:flex; justify-content:flex-end;}
.st-key-navbar [data-testid="stPopover"] button{
  background:rgba(255,255,255,.14); border:1px solid rgba(255,255,255,.35);
  border-radius:999px; max-width:100%;
}
.st-key-navbar [data-testid="stPopover"] button *{color:#fff !important; font-weight:600;}
.st-key-navbar [data-testid="stPopover"] button:hover{background:rgba(255,255,255,.26);}

/* ================= JUDUL HALAMAN ================= */
.page-head{margin:.2rem 0 1.1rem;}
.page-head h1{font-size:1.7rem; font-weight:700; color:var(--c1); margin:0; padding:0; letter-spacing:-.4px;}
.page-head p{color:var(--mut); margin:.2rem 0 0; font-size:.95rem;}
h3{font-size:1.02rem !important; font-weight:700 !important; color:var(--c1) !important; padding:.2rem 0 .4rem !important;}

/* ================= KARTU ================= */
[class*="st-key-card_"]{
  background:var(--card); border:1px solid var(--line); border-radius:16px;
  padding:1rem 1.15rem 1.1rem; box-shadow:var(--shadow);
}
[data-testid="stMetric"]{
  background:var(--card); border:1px solid var(--line); border-left:5px solid var(--c2);
  border-radius:14px; padding:.85rem 1.1rem; box-shadow:var(--shadow);
}
[data-testid="stMetricLabel"] p{
  color:var(--mut); font-weight:600; font-size:.78rem; text-transform:uppercase; letter-spacing:.5px;
}
[data-testid="stMetricValue"]{color:var(--c1); font-weight:700; font-size:1.75rem;}
.st-key-kpi [data-testid="stColumn"]:nth-child(2) [data-testid="stMetric"]{border-left-color:#3B82F6;}
.st-key-kpi [data-testid="stColumn"]:nth-child(3) [data-testid="stMetric"]{border-left-color:#F59E0B;}
.st-key-kpi [data-testid="stColumn"]:nth-child(4) [data-testid="stMetric"]{border-left-color:#8B5CF6;}

/* ================= KOMPONEN ================= */
[data-baseweb="tab-list"]{gap:.4rem;}
button[data-baseweb="tab"]{font-weight:600; padding:.55rem 1rem;}
.stButton > button, .stDownloadButton > button, [data-testid="stFormSubmitButton"] > button{
  border-radius:10px; font-weight:600; padding:.45rem 1.15rem; transition:all .15s;
}
.stButton > button:hover, .stDownloadButton > button:hover{border-color:var(--c2); color:var(--c2);}
[data-testid="stFormSubmitButton"] > button{background:var(--c2); border:1px solid var(--c2);}
[data-testid="stFormSubmitButton"] > button *{color:#fff !important;}
[data-testid="stFormSubmitButton"] > button:hover{background:#0B5F58; border-color:#0B5F58;}
[data-baseweb="input"], [data-baseweb="select"] > div, [data-baseweb="textarea"]{border-radius:10px !important;}
[data-testid="stForm"]{background:var(--card); border:1px solid var(--line); border-radius:16px; padding:1.2rem;}
.st-key-loginbox [data-testid="stForm"], [data-testid="stPopoverBody"] [data-testid="stForm"]{
  border:none; padding:0; background:transparent;
}
[data-testid="stDataFrame"]{border:1px solid var(--line); border-radius:12px; overflow:hidden;}
[data-testid="stAlert"]{border-radius:12px;}
[data-testid="stExpander"]{border-radius:12px; background:var(--card);}

/* ================= LOGIN ================= */
.hero{
  background:linear-gradient(135deg,var(--c1),var(--c2)); color:#fff; border-radius:22px;
  padding:2.4rem 2.2rem; box-shadow:0 14px 34px rgba(11,60,93,.28);
}
.hero .brand{font-size:1.5rem; margin-bottom:1.2rem;}
.hero h2{color:#fff; font-size:1.9rem; line-height:1.25; font-weight:700; margin:0 0 .7rem; padding:0;}
.hero p{color:rgba(255,255,255,.88); font-size:1rem; line-height:1.6; margin:0 0 1.4rem;}
.hero ul{list-style:none !important; padding:0 !important; margin:0 !important; display:flex; flex-wrap:wrap; gap:.5rem;}
.hero li{margin:0 !important; list-style:none !important; background:rgba(255,255,255,.16); border:1px solid rgba(255,255,255,.28);
  border-radius:999px; padding:.35rem .9rem; font-size:.85rem; font-weight:600;}
.st-key-loginbox{
  background:var(--card); border:1px solid var(--line); border-radius:22px;
  padding:1.8rem 1.8rem 1.4rem; box-shadow:var(--shadow);
}
.login-title{font-size:1.5rem; font-weight:700; color:var(--c1); margin:0;}
.login-sub{color:var(--mut); margin:.2rem 0 1rem;}

.footer{text-align:center; color:var(--mut); font-size:.8rem; padding:1.8rem 0 .4rem;}

/* ================= RESPONSIF ================= */
@media (max-width:1000px){
  .block-container{padding:0 1.1rem 1.5rem !important;}
  .page-head h1{font-size:1.45rem;}
}
@media (max-width:760px){
  .block-container{padding:0 .75rem 1.2rem !important;}
  .st-key-navbar{padding:.5rem .65rem; top:.4rem; margin:.5rem 0 1rem;}
  .st-key-navbar [data-testid="stHorizontalBlock"]{flex-wrap:wrap; gap:.4rem;}
  .st-key-navbar [data-testid="stHorizontalBlock"] > div{min-width:0 !important;}
  .st-key-navbar [data-testid="stHorizontalBlock"] > div:nth-child(1){flex:1 1 40% !important; order:1;}
  .st-key-navbar [data-testid="stHorizontalBlock"] > div:nth-child(3){flex:1 1 50% !important; order:2;}
  .st-key-navbar [data-testid="stHorizontalBlock"] > div:nth-child(2){flex:1 1 100% !important; order:3;}
  .st-key-navbar [data-testid="stRadio"] [role="radiogroup"]{justify-content:flex-start;}
  .brand{font-size:1.15rem;}
  .st-key-kpi [data-testid="stHorizontalBlock"] > div,
  .st-key-card_filter [data-testid="stHorizontalBlock"] > div{min-width:calc(50% - .5rem) !important;}
  [data-testid="stMetricValue"]{font-size:1.35rem;}
  [data-testid="stMetricLabel"] p{white-space:normal !important; overflow:visible !important; text-overflow:clip !important; line-height:1.25;}
  [data-testid="stMetric"]{padding:.7rem .8rem;}
  [class*="st-key-card_"]{padding:.8rem .75rem;}
  .hero{padding:1.6rem 1.3rem;} .hero h2{font-size:1.45rem;}
  .st-key-loginbox{padding:1.3rem 1.1rem;}
}
</style>
"""
