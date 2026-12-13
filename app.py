"""SensusAI - Aplikasi Sensus Penduduk berbasis AI (Streamlit + MongoDB + scikit-learn).

Catatan: tampilan (CSS, warna, tema grafik) ada di style.py; fungsi-fungsi halaman ada di file ini.
"""
from datetime import date, datetime
import random
import re
from urllib.parse import urlsplit
from hashlib import sha256

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from pymongo.errors import DuplicateKeyError, PyMongoError

import ai_module as ai
import auth
import database as db
from constants import *
from generate_data import generate_penduduk
from style import CSS, CSS_GELAP, PALET, WARNA_KEL, WARNA_JK, CHART_CFG
from utils import buat_nik, hitung_umur, validasi_nik, LABEL_UMUR

DEMO_LOKAL = db.MODE_DEMO and not db.DEMO_PUBLIK
MINIMUM_PASSWORD = 6 if DEMO_LOKAL else 12

st.set_page_config(page_title="SensusAI", layout="wide", initial_sidebar_state="collapsed")
st.markdown(CSS + (CSS_GELAP if st.session_state.get("gelap") else ""), unsafe_allow_html=True)


# ============================================================== KOMPONEN UI
def page_head(judul, sub=""):
    st.markdown(f'<div class="page-head"><h1>{judul}</h1><p>{sub}</p></div>', unsafe_allow_html=True)


def kartu(nama):
    """Bagian konten dengan gaya bersama."""
    return st.container(key=f"card_{nama}")


def rapikan(fig, tinggi=340, legenda=True):
    """Tema seragam untuk semua grafik Plotly."""
    fig.update_layout(
        height=tinggi, margin=dict(l=10, r=10, t=40 if legenda else 10, b=10),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Jakarta, sans-serif", size=12, color="#d6e5df" if st.session_state.get("gelap") else "#344054"),
        colorway=PALET, showlegend=legenda,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, title_text=""),
        hoverlabel=dict(bgcolor="white", font_size=12),
    )
    fig.update_xaxes(showgrid=False, zeroline=False, linecolor="#D0D5DD", title_font_size=12, automargin=True)
    fig.update_yaxes(gridcolor="#EEF2F6", zeroline=False, title_font_size=12, automargin=True)
    return fig


def tampilkan(fig, tinggi=340, legenda=True):
    st.plotly_chart(rapikan(fig, tinggi, legenda), width="stretch", theme=None, config=CHART_CFG)


@st.cache_resource
def get_col():
    col = db.get_collection()
    db.setup_indexes(col)
    return col


@st.cache_resource
def get_users_col():
    ucol = db.get_users_collection()
    auth.setup(ucol, demo=db.MODE_DEMO, publik=db.DEMO_PUBLIK)
    return ucol


@st.cache_resource
def get_log_col():
    return db.get_log_collection()


def log_aksi(aksi, detail=""):
    """Catat aktivitas pengguna yang sedang login."""
    try:
        auth.catat_log(get_log_col(), st.session_state.user["username"], aksi, detail)
    except PyMongoError:
        st.session_state.log_gagal = True


def admin_aktif():
    sesi = st.session_state.get("user")
    akun = auth.pengguna_aktif(get_users_col(), sesi["username"]) if sesi else None
    return bool(akun and akun["role"] == "admin")


def rupiah(x):
    return f"Rp {x:,.0f}".replace(",", ".")


# ============================================================== DASHBOARD
KOLOM_RINGKASAN = (
    "nik", "no_kk", "nama", "tanggal_lahir", "jenis_kelamin", "kelurahan", "kecamatan", "agama",
    "pendidikan", "pekerjaan", "penghasilan_bulanan", "daya_listrik", "luas_rumah_m2", "status_rumah", "sumber_air",
    "status_perkawinan", "hubungan_keluarga", "tanggal_sensus", "diperbarui",
)


def reset_wilayah():
    for k in list(st.session_state):
        if k == "ringkasan_kec" or k.startswith("ringkasan_kel_"):
            del st.session_state[k]


@st.cache_data(max_entries=4, show_spinner=False)
def pemeriksaan(df):
    hasil = ai.deteksi_anomali(df)
    hasil.attrs["waktu_periksa"] = datetime.now()
    return hasil


def halaman_dashboard(df):
    page_head("Ringkasan penduduk", "Pantau jumlah penduduk, keluarga, dan kondisi data berdasarkan wilayah.")
    # Jalankan deteksi pada populasi yang sama dengan halaman Pemeriksaan data.
    temuan = pemeriksaan(df).status_validasi.ne("Normal")
    kiri, kanan, reset, aksi = st.columns([3, 3, 2, 3], vertical_alignment="bottom")
    kec = kiri.selectbox("Kecamatan", ["Semua kecamatan", *sorted(set(df.kecamatan) - {""})], key="ringkasan_kec")
    if kec != "Semua kecamatan":
        df = df[df.kecamatan == kec]
    kel = kanan.selectbox("Kelurahan", ["Semua kelurahan", *sorted(set(df.kelurahan) - {""})], key=f"ringkasan_kel_{kec}")
    if kel != "Semua kelurahan":
        df = df[df.kelurahan == kel]
    reset.button("Reset filter", on_click=reset_wilayah, width="stretch")
    if df.empty:
        st.info("Tidak ada data di wilayah ini. Gunakan Reset filter untuk menampilkan semua wilayah.")
        return df
    utama = df[["nik", "nama", "tanggal_lahir", "jenis_kelamin", "kelurahan", "kecamatan", "no_kk"]]
    kosong = (utama.isna() | utama.eq("")).any(axis=1).sum()
    if kosong:
        st.warning(f"{kosong} catatan belum lengkap pada kolom identitas atau wilayah.")
    agregat = df.assign(no_kk=df.no_kk.replace("", None)).groupby(["kecamatan", "kelurahan"], dropna=False).agg(
        penduduk=("nik", "size"), keluarga=("no_kk", "nunique")
    ).reset_index()
    cakupan = " · ".join(v for v in (kec, kel) if v not in {"Semua kecamatan", "Semua kelurahan"}) or "Semua wilayah"
    slug = re.sub(r"[^a-z0-9]+", "_", cakupan.lower()).strip("_")
    aksi.download_button("Unduh ringkasan CSV", csv_penduduk(agregat), f"ringkasan_{slug}_{date.today():%Y%m%d}.csv",
                         mime="text/csv", on_click="ignore", width="stretch")
    waktu = pd.to_datetime(df.diperbarui.fillna(df.tanggal_sensus), errors="coerce").max()
    terakhir = waktu.strftime("%d/%m/%Y %H:%M") if pd.notna(waktu) else "belum tersedia"
    st.caption(f"Cakupan aktif · {cakupan}   |   Pembaruan terakhir · {terakhir}")
    n_kk = df.loc[df.no_kk != "", "no_kk"].nunique()
    tanggungan = ((df.umur < 15) | (df.umur >= 65)).sum()
    produktif = ((df.umur >= 15) & (df.umur < 65)).sum()
    with st.container(key="kpi"):
        c1, c2, c3, c4, c5, c6 = st.columns(6)
        c1.metric("Total Penduduk", f"{len(df):,}")
        c2.metric("Jumlah KK", f"{n_kk:,}")
        c3.metric("Rata-rata Umur", f"{df.umur.mean():.1f} th" if df.umur.notna().any() else "—")
        c4.metric("Rasio Ketergantungan", f"{tanggungan / produktif * 100:.1f}%" if produktif else "—")
        c5.metric("Data belum lengkap", f"{kosong:,}")
        c6.metric("Warga dengan temuan", f"{temuan.loc[df.index].sum():,}")
    wilayah_terbanyak = df["kecamatan"].value_counts().index[0] or "belum tersedia"
    st.info(f"**{len(df):,} penduduk** dalam cakupan ini. Kecamatan dengan penduduk terbanyak adalah **{wilayah_terbanyak}**.")
    st.write("")

    wilayah, usia = st.columns([3, 2], gap="large")
    with wilayah, kartu("kecamatan"):
        st.subheader("Penduduk per Kecamatan")
        kec = df.groupby("kecamatan").size().sort_values(ascending=False).reset_index(name="jumlah")
        fig = px.bar(kec, x="kecamatan", y="jumlah", text="jumlah")
        fig.update_traces(marker_color=PALET[0], textposition="outside", cliponaxis=False)
        fig.update_yaxes(range=[0, kec["jumlah"].max() * 1.18], title="Jumlah")
        fig.update_xaxes(title="")
        tampilkan(fig, 400, legenda=False)

    with usia, kartu("piramida"):
        st.subheader("Piramida Penduduk")
        g = (df.groupby(["kelompok_umur", "jenis_kelamin"], observed=False).size()
             .unstack(fill_value=0).reindex(columns=JK, fill_value=0))
        mx = int(g.to_numpy().max()) or 1
        langkah = max(1, int(np.ceil(mx / 3)))
        tv = list(range(-langkah * 3, langkah * 3 + 1, langkah))
        fig = go.Figure()
        fig.add_bar(y=g.index.astype(str), x=-g["Laki-laki"], name="Laki-laki", orientation="h",
                    marker_color=WARNA_JK["Laki-laki"], customdata=g["Laki-laki"],
                    hovertemplate="%{y} th · Laki-laki: %{customdata}<extra></extra>")
        fig.add_bar(y=g.index.astype(str), x=g["Perempuan"], name="Perempuan", orientation="h",
                    marker_color=WARNA_JK["Perempuan"],
                    hovertemplate="%{y} th · Perempuan: %{x}<extra></extra>")
        fig.update_layout(barmode="relative", bargap=0.15)
        fig.update_xaxes(tickvals=tv, ticktext=[abs(t) for t in tv], range=[tv[0] * 1.05, tv[-1] * 1.05],
                         title="Jumlah penduduk")
        tampilkan(fig, 400)
    st.write("")
    a, b = st.columns(2)
    with a, kartu("agama"):
        st.subheader("Komposisi Agama")
        agama = df["agama"].fillna("Belum diisi").value_counts().rename_axis("agama").reset_index(name="jumlah")
        fig = px.pie(agama, names="agama", values="jumlah", hole=0.55,
                     color_discrete_sequence=PALET)
        fig.update_traces(textposition="inside", textinfo="percent", insidetextorientation="horizontal",
                          marker=dict(line=dict(color="white", width=2)))
        tampilkan(fig, 340)
    with b, kartu("pendidikan"):
        st.subheader("Tingkat Pendidikan")
        p = df["pendidikan"].value_counts().reindex(PENDIDIKAN, fill_value=0).reset_index()
        p.columns = ["pendidikan", "jumlah"]
        fig = px.bar(p, x="jumlah", y="pendidikan", orientation="h", text="jumlah")
        fig.update_traces(marker_color=PALET[1], textposition="outside", cliponaxis=False)
        fig.update_yaxes(autorange="reversed", title="", gridcolor="rgba(0,0,0,0)")
        fig.update_xaxes(title="Jumlah", range=[0, p["jumlah"].max() * 1.18], showgrid=True, gridcolor="#EEF2F6")
        tampilkan(fig, 340, legenda=False)

    st.write("")
    c, d = st.columns(2)
    with c, kartu("pekerjaan"):
        st.subheader("Jenis Pekerjaan")
        k = df["pekerjaan"].fillna("Belum diisi").value_counts().reset_index()
        k.columns = ["pekerjaan", "jumlah"]
        fig = px.bar(k, x="jumlah", y="pekerjaan", orientation="h", text="jumlah")
        fig.update_traces(marker_color=PALET[5], textposition="outside", cliponaxis=False)
        fig.update_yaxes(categoryorder="total ascending", title="", gridcolor="rgba(0,0,0,0)")
        fig.update_xaxes(title="Jumlah", range=[0, k["jumlah"].max() * 1.15], showgrid=True, gridcolor="#EEF2F6")
        tampilkan(fig, 460, legenda=False)
    with d, kartu("penghasilan"):
        st.subheader("Distribusi Penghasilan Bulanan")
        st.caption("Hanya penduduk yang berpenghasilan")
        penghasilan = df.loc[df.penghasilan_bulanan > 0, "penghasilan_bulanan"]
        if penghasilan.empty:
            st.info("Belum ada penduduk berpenghasilan pada wilayah ini.")
        else:
            jumlah, tepi = np.histogram(penghasilan, bins=30 if penghasilan.nunique() > 1 else 1)
            lebar = np.diff(tepi)
            fig = go.Figure(go.Bar(
                x=tepi[:-1] + lebar / 2, y=jumlah, width=lebar * 0.96,
                customdata=np.column_stack((tepi[:-1], tepi[1:])),
                hovertemplate="Rp %{customdata[0]:,.0f}–%{customdata[1]:,.0f}<br>%{y} orang<extra></extra>",
                marker=dict(color=PALET[2], line=dict(color="white", width=1)),
            ))
            fig.update_xaxes(title="Penghasilan per bulan (Rp)", tickformat=",")
            fig.update_yaxes(title="Jumlah orang")
            tampilkan(fig, 400, legenda=False)
    return df


# ============================================================== DATA PENDUDUK
KOLOM_PETUGAS = ["nama", "kelurahan", "kecamatan", "umur", "nik", "no_kk", "jenis_kelamin"]
KOLOM_EKSPOR = [*KOLOM_PETUGAS, "hubungan_keluarga", "pendidikan", "pekerjaan", "penghasilan_bulanan"]


def csv_penduduk(df):
    # Perlakukan nilai yang bisa dibaca sebagai rumus spreadsheet sebagai teks.
    data = df.copy()
    for kolom in data.select_dtypes(include=["object", "string"]):
        data[kolom] = data[kolom].map(
            lambda nilai: "'" + nilai if isinstance(nilai, str) and nilai.lstrip().startswith(("=", "+", "-", "@")) else nilai
        )
    return data.to_csv(index=False).encode("utf-8-sig")


def ekspor_admin(data, aksi):
    username = st.session_state.user["username"]
    pengguna, log = get_users_col(), get_log_col()

    def buat_csv():
        akun = auth.pengguna_aktif(pengguna, username)
        if not akun or akun["role"] != "admin":
            raise PermissionError("Hak akses ekspor telah berubah.")
        df = data()
        hasil = csv_penduduk(df)
        auth.catat_log(log, username, aksi, f"{len(df)} catatan")
        return hasil

    return buat_csv


def halaman_data(col, role="user"):
    page_head("Penduduk", "Telusuri register berdasarkan nama dan wilayah, lalu buka data untuk ditinjau.")
    if not col.count_documents({}, limit=1):
        st.info("Register penduduk masih kosong.")
        st.button("Tambah penduduk", on_click=buka_kelola, args=("Tambah penduduk",))
        return
    filter_keys = ("penduduk_kecamatan", "penduduk_jk", "penduduk_umur")
    aktif = sum(bool(st.session_state.get(k)) for k in filter_keys)
    with st.container(key="penduduk_toolbar"):
        kolom = st.columns([5, 1, 1] if role == "admin" else [5, 1], vertical_alignment="center")
        pencarian, filter_box = kolom[:2]
        if role == "admin":
            with kolom[2]:
                unduhan = st.empty()
        cari = pencarian.text_input(
            "Cari penduduk", label_visibility="collapsed",
            placeholder="Cari nama, NIK, atau nomor KK" if role == "admin" else "Cari nama penduduk",
            key="cari_register",
        )
        with filter_box.popover(f"Filter ({aktif})" if aktif else "Filter"):
            kec = st.multiselect("Kecamatan", db.daftar_kecamatan(col), key=filter_keys[0])
            jk = st.multiselect("Jenis kelamin", JK, key=filter_keys[1])
            kel_umur = st.multiselect("Kelompok umur", LABEL_UMUR, key=filter_keys[2])
            st.button("Reset filter", disabled=not aktif, on_click=st.session_state.update,
                      args=(dict.fromkeys(filter_keys, []),))
    query = db.filter_penduduk(col, cari.strip(), kec, jk, kel_umur, role == "admin")
    jumlah = col.count_documents(query)
    if not jumlah:
        st.info("Tidak ada penduduk yang cocok. Coba nama lain atau ubah filter.")
        st.button("Hapus pencarian dan filter", on_click=st.session_state.update,
                  args=({**dict.fromkeys(filter_keys, []), "cari_register": ""},))
        return
    ukuran = 50
    batas = (jumlah + ukuran - 1) // ukuran
    identitas = sha256(repr((cari, kec, jk, kel_umur, batas)).encode()).hexdigest()[:16]
    halaman = st.number_input("Halaman", 1, batas, key=f"register_{identitas}") if batas > 1 else 1
    h = db.load_df(col, query, skip=(halaman - 1) * ukuran, limit=ukuran,
                   fields=None if role == "admin" else KOLOM_PETUGAS)
    if h.empty:
        return st.info("Data berubah. Muat ulang register untuk melihat hasil terbaru.")
    if role == "admin":
        unduhan.download_button(
            "Unduh CSV", ekspor_admin(
                lambda: db.load_df(col, query, fields=KOLOM_EKSPOR).reindex(columns=KOLOM_EKSPOR),
                "ekspor_penduduk",
            ), "data_penduduk.csv", "text/csv",
        )
    st.caption(f"Menampilkan {len(h)} dari {jumlah:,} hasil · halaman {halaman} dari {batas}")
    utama = ["nama", "kelurahan", "kecamatan", "umur", "nik", "no_kk"]
    tampil = h[utama + [k for k in h if k not in utama and k != "kelompok_umur"]].copy()
    if role != "admin":      # user: data sensitif disamarkan & penghasilan disembunyikan
        for k in ("nik", "no_kk"):
            tampil[k] = (tampil[k].str[:6] + "******" + tampil[k].str[-4:]).where(tampil[k].str.len() == 16, "—")
        tampil = tampil[KOLOM_PETUGAS]
    labels = {k: k.replace("_", " ").capitalize() for k in tampil}
    labels.update(nik="NIK", no_kk="Nomor KK", rt="RT", rw="RW", luas_rumah_m2="Luas rumah (m²)",
                  penghasilan_bulanan="Penghasilan per bulan (Rp)")
    labels["nama"] = st.column_config.TextColumn("Nama", width=145, pinned=True)
    st.caption("Geser tabel ke samping untuk melihat kolom lainnya. Kolom nama tetap terlihat.")
    st.dataframe(tampil, width="stretch", hide_index=True, height=490, column_config=labels)
    if role != "admin":
        return st.caption("NIK dan nomor KK disamarkan untuk akun petugas.")
    with st.expander("Buka detail warga atau keluarga"):
        warga = h.set_index("nik")
        terpilih = st.selectbox("Penduduk di halaman ini", list(warga.index),
                                format_func=lambda n: f"{warga.at[n, 'nama']} · NIK …{n[-4:]}")
        nomor = warga.at[terpilih, "no_kk"]
        with st.container(horizontal=True):
            st.button("Ubah data warga", on_click=buka_kelola, args=("Cari catatan", terpilih))
            st.button("Detail KK", on_click=buka_kelola, args=("Detail KK", nomor), disabled=not nomor)
            st.button("Tambah anggota KK", on_click=buka_kelola, args=("Tambah penduduk", nomor), disabled=not nomor)


def buka_kelola(mode, nilai=""):
    st.session_state.mode_kelola = mode
    kunci = {"Cari catatan": "cari_catatan", "Detail KK": "detail_kk", "Tambah penduduk": "input_kk"}
    st.session_state[kunci[mode]] = nilai
    st.session_state.pop("hasil_simpan_penduduk", None)
    pindah("Kelola data")


def pilihan_lama(opsi, nilai):
    return opsi.index(nilai) if pd.notna(nilai) and nilai in opsi else None


def edit_penduduk(col, h):
    with kartu("edit"):
        st.subheader("Ubah data penduduk")
        st.caption("Pilih satu catatan, periksa perubahan, lalu simpan. Gunakan Simulasi untuk melihat dampak pada kelompok KK.")
        if h.empty:
            st.info("Tidak ada data pada filter ini.")
            return
        opsi = dict(zip(h.nik, h.nama + " · " + h.kelurahan + " · NIK …" + h.nik.str[-4:]))
        nik = st.selectbox("Pilih penduduk", list(opsi), format_func=opsi.get)
        r = h[h.nik == nik].iloc[0]
        st.text(f"{r.nama} · {r.kelurahan} · KK {r.no_kk}")
        lahir_awal = r.tanggal_lahir.date() if pd.notna(r.tanggal_lahir) else None
        if lahir_awal and not date(1900, 1, 1) <= lahir_awal <= date.today():
            lahir_awal = None
        penghasilan = int(r.penghasilan_bulanan) if pd.notna(r.penghasilan_bulanan) and 0 <= r.penghasilan_bulanan <= 500_000_000 else None
        with st.form(f"form_edit_{nik}"):
            e1, e2 = st.columns(2)
            nama = e1.text_input("Nama", r.nama)
            status = e2.selectbox("Status perkawinan", STATUS_KAWIN, pilihan_lama(STATUS_KAWIN, r.status_perkawinan))
            pend = e1.selectbox("Pendidikan", PENDIDIKAN, pilihan_lama(PENDIDIKAN, r.pendidikan))
            pek = e2.selectbox("Pekerjaan", PEKERJAAN, pilihan_lama(PEKERJAAN, r.pekerjaan))
            gaji = e1.number_input("Penghasilan bulanan (Rp)", 0, 500_000_000, penghasilan, 100_000)
            hubungan = e2.selectbox("Hubungan dalam keluarga", HUBUNGAN, pilihan_lama(HUBUNGAN, r.hubungan_keluarga))
            lahir = e1.date_input("Tanggal lahir", lahir_awal, min_value=date(1900, 1, 1), max_value=date.today())
            jk = e2.selectbox("Jenis kelamin", JK, pilihan_lama(JK, r.jenis_kelamin))
            nik_baru = e1.text_input("NIK", nik, max_chars=16).strip()
            alamat = e2.text_input("Alamat keluarga", r.alamat if pd.notna(r.alamat) else "", help="Berlaku untuk seluruh anggota KK.")
            with st.container(key="edit_actions", horizontal=True, gap="small"):
                coba = st.form_submit_button("Simulasi")
                simpan = st.form_submit_button("Ubah data penduduk", type="primary")
                hapus = st.form_submit_button("Hapus", key="hapus_warga")
        st.button("Batal", key="batal_edit", on_click=pindah, args=("Penduduk",))
        if hapus:
            return konfirmasi_hapus_penduduk(col, nik, r.nama)
        if not (coba or simpan):
            return
        if None in (lahir, status, pend, pek, gaji, hubungan, jk) or not r.no_kk:
            return st.error("Lengkapi identitas, nomor KK, pendidikan, pekerjaan dan penghasilan sebelum melanjutkan.")
        nilai = {"nama": nama.strip(), "status_perkawinan": status, "pendidikan": pend,
                 "pekerjaan": pek, "penghasilan_bulanan": int(gaji), "alamat": alamat.strip(),
                 "hubungan_keluarga": hubungan, "tanggal_lahir": datetime.combine(lahir, datetime.min.time()),
                 "jenis_kelamin": jk}
        if coba:
            simulasi_isian(col, {**r.to_dict(), **nilai}, ganti=True)
        if simpan:
            if not nilai["nama"] or not nilai["alamat"]:
                return st.error("Nama dan alamat wajib diisi.")
            if (nik_baru, lahir, jk) != (nik, lahir_awal, r.jenis_kelamin):
                masalah = validasi_nik(nik_baru, lahir, jk)
                if masalah:
                    return st.error(" · ".join(masalah))
                nilai["nik"] = nik_baru
            try:
                if not db.update_by_nik(col, nik, nilai):
                    return st.error("Catatan telah berubah atau dihapus. Muat ulang register.")
            except DuplicateKeyError:
                return st.error("NIK sudah digunakan warga lain.")
            log_aksi("ubah_data", nik)
            if st.session_state.get("nik_tinjau") == nik:
                st.session_state.nik_tinjau = nik_baru
            st.toast("Data berhasil diperbarui")
            st.rerun()


def detail_keluarga(col):
    st.subheader("Detail keluarga")
    st.caption("Perubahan alamat dan kondisi rumah akan diterapkan ke seluruh anggota KK.")
    no_kk = st.text_input("Nomor kartu keluarga", max_chars=16, placeholder="Contoh 3273110000000001", key="detail_kk").strip()
    if not no_kk:
        return
    if not re.fullmatch("[0-9]{16}", no_kk):
        return st.error("Masukkan 16 digit nomor KK.")
    keluarga = db.find_kk_member(col, no_kk)
    if not keluarga:
        return st.info("KK belum terdaftar.")
    anggota = db.load_df(col, {"no_kk": no_kk})
    st.subheader(f"Anggota keluarga ({len(anggota)})")
    if anggota.empty:
        st.info("Belum ada anggota yang tercatat.")
    else:
        st.dataframe(anggota[["nama", "nik", "hubungan_keluarga", "umur", "jenis_kelamin"]],
                     hide_index=True, width="stretch")
    st.subheader("Alamat dan kondisi rumah")
    kecamatan = list(WILAYAH)
    kec = st.selectbox("Kecamatan", kecamatan, index=pilihan_lama(kecamatan, keluarga.get("kecamatan")),
                       key=f"kec_kk_{no_kk}", placeholder="Pilih kecamatan")
    if not kec:
        return st.info("Pilih kecamatan untuk melengkapi data keluarga.")
    kelurahan = WILAYAH[kec]["kelurahan"]
    def angka(k):
        try:
            nilai = int(keluarga.get(k))
            return nilai if nilai > 0 else None
        except (TypeError, ValueError):
            return None

    with st.form(f"ubah_kk_{no_kk}"):
        kiri, kanan = st.columns(2)
        kel = kiri.selectbox("Kelurahan", kelurahan, index=pilihan_lama(kelurahan, keluarga.get("kelurahan")))
        alamat = kanan.text_input("Alamat keluarga", keluarga.get("alamat") or "", required=True).strip()
        rt = kiri.number_input("RT", min_value=1, value=angka("rt"))
        rw = kanan.number_input("RW", min_value=1, value=angka("rw"))
        status = kiri.selectbox("Status rumah", STATUS_RUMAH, index=pilihan_lama(STATUS_RUMAH, keluarga.get("status_rumah")))
        listrik = kanan.selectbox("Daya listrik (VA)", DAYA_LISTRIK, index=pilihan_lama(DAYA_LISTRIK, angka("daya_listrik")))
        air = kiri.selectbox("Sumber air minum", SUMBER_AIR, index=pilihan_lama(SUMBER_AIR, keluarga.get("sumber_air")))
        luas = kanan.number_input("Luas rumah (m²)", min_value=1, value=angka("luas_rumah_m2"))
        st.caption(f"Perubahan ini berlaku untuk {len(anggota)} anggota KK.")
        simpan = st.form_submit_button("Simpan data keluarga", type="primary")
    st.button("Batal", key="batal_kk", on_click=pindah, args=("Penduduk",))
    if simpan:
        if None in (kel, rt, rw, status, listrik, air, luas):
            return st.error("Lengkapi kelurahan, RT, RW, dan kondisi rumah.")
        if not alamat:
            return st.error("Alamat wajib diisi.")
        nilai = {"alamat": alamat, "rt": rt, "rw": rw, "kecamatan": kec, "kelurahan": kel,
                 "status_rumah": status, "daya_listrik": listrik, "sumber_air": air, "luas_rumah_m2": luas,
                 "kota": keluarga.get("kota") or KOTA, "provinsi": keluarga.get("provinsi") or PROVINSI}
        if db.ubah_keluarga(col, no_kk, nilai):
            log_aksi("ubah_keluarga", no_kk)
            st.success("Data keluarga diperbarui.")


@st.dialog("Hapus catatan penduduk")
def konfirmasi_hapus_penduduk(col, nik, nama):
    if not admin_aktif():
        st.stop()
    st.text(f"Yakin ingin menghapus catatan {nama}?")
    st.caption("Catatan yang dihapus tidak bisa dikembalikan dari aplikasi.")
    with st.container(horizontal=True, gap="small"):
        batal = st.button("Batal")
        yakin = st.button("Ya, hapus", type="primary")
    if batal:
        st.rerun()
    if yakin:
        if db.delete_by_nik(col, nik):
            log_aksi("hapus_data", f"{nik} - {nama}")
            st.toast("Data dihapus")
        else:
            st.toast("Catatan sudah tidak tersedia.")
        st.rerun()


# ============================================================== INPUT SENSUS
def halaman_input(col):
    st.subheader("Catat penduduk")
    no_kk = st.text_input("Nomor kartu keluarga", max_chars=16, placeholder="Contoh 3273110000000001", key="input_kk").strip()
    if not no_kk:
        return
    if len(no_kk) != 16 or not no_kk.isascii() or not no_kk.isdigit():
        return st.error("Masukkan 16 digit nomor KK.")
    ada = db.find_kk_member(col, no_kk)
    if ada:
        if ada.get("kecamatan") not in WILAYAH or any(ada.get(k) in ("", None) for k in db.KOLOM_KK):
            return st.warning("Data keluarga belum lengkap. Minta admin memperbaruinya melalui Detail KK.")
        kec = ada["kecamatan"]
        st.text(f"KK terdaftar · {ada['alamat']}, {ada['kelurahan']}, {kec}")
        st.caption(f"{col.count_documents({'no_kk': no_kk})} anggota tercatat")
    else:
        st.caption("KK baru. Lengkapi wilayah dan kondisi rumah tangga.")
        kec = st.selectbox("Kecamatan", list(WILAYAH))
    urutan_form = st.session_state.get("urutan_form_penduduk", 0)
    hasil_simpan = st.session_state.get("hasil_simpan_penduduk")
    if hasil_simpan and hasil_simpan["no_kk"] == no_kk:
        st.success(f"Data {hasil_simpan['nama']} tersimpan.")
        if hasil_simpan["peringatan"]:
            st.warning(hasil_simpan["peringatan"])
        kiri, kanan = st.columns(2)
        kiri.button("Tambah anggota KK ini", on_click=st.session_state.update,
                    args=({"urutan_form_penduduk": urutan_form + 1, "hasil_simpan_penduduk": None},))
        if kanan.button("Lihat catatan warga"):
            role = st.session_state.user["role"]
            st.session_state.cari_register = hasil_simpan["nik" if role == "admin" else "nama"]
            st.session_state.update(penduduk_kecamatan=[], penduduk_jk=[], penduduk_umur=[])
            pindah("Penduduk")
            st.rerun()
        return
    with st.form(f"form_input_{no_kk}_{urutan_form}", clear_on_submit=False):
        st.subheader("Identitas penduduk")
        nama = st.text_input("Nama lengkap", required=True)
        jk = st.selectbox("Jenis kelamin", JK)
        kiri, kanan = st.columns(2)
        tempat = kiri.text_input("Tempat lahir", required=True)
        tgl = kanan.date_input("Tanggal lahir", None, min_value=date(1900, 1, 1), max_value=date.today(),
                               format="DD/MM/YYYY", required=True)
        nik = st.text_input("NIK (16 digit, opsional)" if db.MODE_DEMO else "NIK (16 digit)",
                            max_chars=16, placeholder="Contoh 3273110101900001", required=not db.MODE_DEMO,
                            validate=("[0-9]{16}", "Masukkan tepat 16 digit angka."),
                            help="Kosongkan untuk membuat NIK fiktif." if db.MODE_DEMO else "Gunakan NIK sesuai identitas.")
        st.subheader("Keluarga")
        kiri, kanan = st.columns(2)
        hub = kiri.selectbox("Hubungan dalam keluarga", HUBUNGAN, index=None if ada else 0,
                             placeholder="Pilih hubungan", required=True)
        status = kanan.selectbox("Status perkawinan", STATUS_KAWIN)
        agama = st.selectbox("Agama", AGAMA)
        st.subheader("Pendidikan dan pekerjaan")
        kiri, kanan = st.columns(2)
        pend = kiri.selectbox("Pendidikan", PENDIDIKAN, 3)
        pek = kanan.selectbox("Pekerjaan", PEKERJAAN)
        gaji = st.number_input("Penghasilan bulanan (Rp)", 0, 500_000_000, 0, 100_000)
        if not ada:
            st.subheader("Alamat dan kondisi rumah")
            d1, d2 = st.columns(2)
            d3, d4 = st.columns(2)
            kel = d1.selectbox("Kelurahan", WILAYAH[kec]["kelurahan"])
            alamat = d2.text_input("Alamat", placeholder="Jl. Contoh No. 1", required=True)
            rt = d3.number_input("RT", 1, 50, 1)
            rw = d4.number_input("RW", 1, 50, 1)
            e1, e2 = st.columns(2)
            e3, e4 = st.columns(2)
            s_rumah = e1.selectbox("Status rumah", STATUS_RUMAH, 2)
            daya = e2.selectbox("Daya listrik (VA)", DAYA_LISTRIK, 1)
            air = e3.selectbox("Sumber air minum", SUMBER_AIR, 3)
            luas = e4.number_input("Luas rumah (m²)", 6, 500, 36)
        konfirmasi = st.checkbox("Lanjutkan jika hanya ada peringatan pemeriksaan")
        with st.container(key="input_actions", horizontal=True, gap="small"):
            coba = st.form_submit_button("Simulasi")
            kirim = st.form_submit_button("Simpan penduduk", type="primary")

    st.button("Batal", key="batal_input", on_click=pindah, args=("Penduduk",))
    if not (kirim or coba):
        return
    if tgl is None:
        return st.error("Tanggal lahir wajib diisi.")
    if not hub:
        return st.error("Pilih hubungan dalam keluarga.")
    if not ada and not alamat.strip():
        return st.error("Alamat KK baru wajib diisi.")
    if ada:
        rumah = {k: ada[k] for k in db.KOLOM_KK}
    else:
        rumah = {"alamat": alamat.strip(), "rt": int(rt), "rw": int(rw), "kelurahan": kel, "kecamatan": kec,
                 "kota": KOTA, "provinsi": PROVINSI, "status_rumah": s_rumah, "daya_listrik": int(daya),
                 "sumber_air": air, "luas_rumah_m2": int(luas)}
    nik = nik.strip()
    doc = {"nik": nik, "no_kk": no_kk, "nama": nama.strip(), "jenis_kelamin": jk, "tempat_lahir": tempat.strip(),
           "tanggal_lahir": datetime.combine(tgl, datetime.min.time()), "agama": agama,
           "status_perkawinan": status, "hubungan_keluarga": hub, "pendidikan": pend, "pekerjaan": pek,
           "penghasilan_bulanan": int(gaji), "disabilitas": "Tidak", **rumah,
           "tanggal_sensus": datetime.combine(date.today(), datetime.min.time())}
    if coba:
        return simulasi_isian(col, doc)
    if not doc["nama"] or not doc["tempat_lahir"]:
        return st.error("Nama dan tempat lahir wajib diisi.")
    if not nik and not db.MODE_DEMO:
        return st.error("NIK wajib diisi.")
    if not nik:
        while True:
            nik = buat_nik(WILAYAH[kec]["kode"], tgl, jk, random.randint(1, 9999))
            if not db.nik_exists(col, nik):
                break
    if db.nik_exists(col, nik):
        return st.error("NIK sudah terdaftar di database.")
    masalah_nik = validasi_nik(nik, tgl, jk)
    if masalah_nik:
        return st.error("NIK tidak valid: " + "; ".join(masalah_nik))

    doc["nik"] = nik
    sekitar = db.load_df(col, {"$or": [{"no_kk": no_kk}, {"nama": doc["nama"], "tanggal_lahir": doc["tanggal_lahir"]}]})
    calon = pd.DataFrame([{**doc, "umur": hitung_umur(tgl)}])
    hasil = ai.deteksi_anomali(pd.concat([sekitar, calon], ignore_index=True), pakai_ml=False)
    peringatan = hasil.iloc[-1].masalah
    if peringatan and not konfirmasi:
        return st.warning(peringatan + " Periksa isian atau centang konfirmasi untuk melanjutkan.")
    try:
        lengkap = db.insert_one(col, doc)
    except DuplicateKeyError:
        return st.error("NIK sudah terdaftar. Periksa catatan sebelum mencoba lagi.")
    except PyMongoError:
        return st.error("Penyimpanan belum dapat dikonfirmasi. Cari nama warga di register sebelum mengulang.")
    if not lengkap:
        peringatan = "Data warga tersimpan. Atribut KK masih terbaca dari catatan warga."
    st.session_state.hasil_simpan_penduduk = {"no_kk": no_kk, "nama": doc["nama"], "nik": nik, "peringatan": peringatan}
    log_aksi("tambah_data", nik)
    st.rerun()


# ============================================================== ANALISIS AI
@st.cache_data(max_entries=8, show_spinner=False)
def model_kelompok(hh, k):
    return ai.latih_model(hh, k)


def analisis_kelompok(df):
    if df.empty:
        st.info("Belum ada data rumah tangga untuk dianalisis.")
        return None
    hh = ai.buat_fitur_rumah_tangga(df)
    maksimum = min(4, len(hh) - 1, len(hh[ai.FITUR].drop_duplicates()))
    if maksimum < 2:
        st.info("Analisis memerlukan minimal tiga KK dan dua profil rumah tangga berbeda.")
        return None
    k = min(3, maksimum)
    return model_kelompok(hh, k)


def ringkasan_ai(df, role):
    st.header("Analisis AI (Scikit-learn)")
    analisis = analisis_kelompok(df)
    if analisis is None:
        return
    model, hh = analisis
    urutan = model["urutan"]
    kiri, kanan = st.columns(2, gap="large")
    with kiri:
        st.subheader("Peta kelompok")
        if len(hh) > 1500:
            titik = pd.concat([g.sample(n=min(len(g), 500), random_state=42)
                               for _, g in hh.groupby("kelompok", sort=False)])
            st.caption(f"Peta menampilkan {len(titik):,} dari {len(hh):,} KK, hingga 500 per kelompok.")
        else:
            titik = hh
            st.caption("Satu titik mewakili satu KK. Titik yang berdekatan memiliki profil serupa.")
        fig = px.scatter(titik, x="pc1", y="pc2", color="kelompok", category_orders={"kelompok": urutan},
                         color_discrete_map=WARNA_KEL,
                         hover_data=["kecamatan", "jumlah_art"])
        fig.update_traces(marker=dict(size=9, opacity=0.8, line=dict(width=1, color="white")))
        fig.update_xaxes(title="Komponen utama 1", showgrid=True, gridcolor="#EEF2F6")
        fig.update_yaxes(title="Komponen utama 2")
        tampilkan(fig, 360)
    with kanan:
        st.subheader("Sebaran wilayah")
        st.caption("Jumlah KK dalam setiap kelompok, menurut kecamatan.")
        s = hh.groupby(["kecamatan", "kelompok"]).size().reset_index(name="jumlah_kk")
        fig = px.bar(s, x="kecamatan", y="jumlah_kk", color="kelompok", barmode="group", text="jumlah_kk",
                     category_orders={"kelompok": urutan}, color_discrete_map=WARNA_KEL)
        fig.update_traces(textposition="outside", cliponaxis=False)
        fig.update_xaxes(title="")
        fig.update_yaxes(title="Jumlah KK", range=[0, s["jumlah_kk"].max() * 1.18])
        tampilkan(fig, 360)
    jumlah = hh.kelompok.value_counts()
    terbesar = " dan ".join(jumlah[jumlah == jumlah.max()].index)
    rentan_wilayah = hh.loc[hh.kelompok == urutan[0], "kecamatan"].value_counts()
    wilayah = ", ".join(rentan_wilayah[rentan_wilayah == rentan_wilayah.max()].index)
    with st.container(key="intel_summary"):
        st.subheader("Ringkasan AI")
        st.write(f"Model membagi {len(hh)} KK menjadi {len(jumlah)} kelompok. "
                 f"Jumlah terbanyak ada pada kelompok {terbesar} ({jumlah.max()} KK per kelompok). "
                 f"Untuk kelompok {urutan[0]}, jumlah tertinggi tercatat di {wilayah} "
                 f"({rentan_wilayah.max()} KK per kecamatan).")
        st.caption("Label bersifat relatif terhadap data sensus ini. Urutannya mengikuti rata-rata pendapatan per kapita tiap kelompok.")
        banding = hh.groupby("kelompok").agg(
            **{"Jumlah KK": ("no_kk", "size"),
               "Rata-rata pendapatan per kapita (Rp)": ("pendapatan_per_kapita", "mean"),
               "Rata-rata tanggungan per 100 usia produktif": ("rasio_ketergantungan", "mean")}
        ).reindex(urutan)
        banding.iloc[:, 2] *= 100
        st.dataframe(banding.round(1), width="stretch")
    if role != "admin":
        return
    detail = st.expander("Rincian kelompok dan daftar KK", key="rincian_kelompok", on_change="rerun")
    if not detail.open:
        return
    with detail:
        ring = hh.groupby("kelompok")[ai.FITUR].mean().reindex(urutan).round(2)
        ring.insert(0, "jumlah_kk", jumlah)
        st.dataframe(ring, width="stretch")
        st.caption(f"Skor silhouette: {model['silhouette']:.3f}")
        if model["jumlah_silhouette"] < len(hh):
            st.caption(f"Skor dihitung dari sampel {model['jumlah_silhouette']:,} KK.")
        for kelompok, tab in zip(urutan, st.tabs(urutan)):
            with tab:
                daftar = hh[hh.kelompok == kelompok].sort_values("pendapatan_per_kapita")
                st.write(f"**Daftar KK kelompok {kelompok}** · {len(daftar)} KK")
                slug = kelompok.lower().replace(" ", "_")
                batas_halaman = (len(daftar) + 49) // 50
                halaman = st.number_input("Halaman", 1, batas_halaman, key=f"halaman_ai_{slug}_{batas_halaman}") if batas_halaman > 1 else 1
                tampil = daftar.iloc[(halaman - 1) * 50:halaman * 50]
                st.dataframe(tampil[["no_kk", "kecamatan", "kelurahan", "jumlah_art", "pendapatan_per_kapita",
                                     "rasio_ketergantungan", "status_rumah"]], hide_index=True, width="stretch")
                st.download_button(f"Unduh daftar {kelompok} (CSV)",
                                   ekspor_admin(lambda data=daftar: data, "ekspor_kelompok"),
                                   f"kk_{slug}.csv", "text/csv", key=f"unduh_kk_{slug}")



def simulasi_isian(col, doc, ganti=False):
    df = db.load_df(col)
    st.subheader("Hasil simulasi")
    if df.empty:
        return st.info("Belum ada data rumah tangga untuk melatih model.")
    hh = ai.buat_fitur_rumah_tangga(df)
    k = min(3, len(hh) - 1, len(hh[ai.FITUR].drop_duplicates()))
    if k < 2:
        return st.info("Simulasi memerlukan minimal tiga KK dan dua profil berbeda.")
    model, _ = model_kelompok(hh, k)
    doc = {**doc, "umur": hitung_umur(doc["tanggal_lahir"]), "nik": doc["nik"] or "simulasi"}
    anggota = df[df.no_kk == doc["no_kk"]]
    if ganti:
        anggota = anggota[anggota.nik != doc["nik"]]
    profil = ai.buat_fitur_rumah_tangga(pd.concat([anggota, pd.DataFrame([doc])], ignore_index=True))
    if profil.empty:
        return st.warning("Lengkapi data anggota dan kondisi rumah untuk menyimulasikan KK ini.")
    kelompok = ai.prediksi_kelompok(model, profil.iloc[0].to_dict())
    st.success(f"Prediksi kelompok KK: **{kelompok}**")
    st.caption("Simulasi memakai isian saat ini. Data penduduk tidak diubah.")


# ============================================================== VALIDASI DATA
STATUS_TINJAUAN = ["Perlu diperiksa", "Dikonfirmasi benar", "Diperbaiki"]


def sidik_temuan(baris):
    bidang = ("nik", "no_kk", "nama", "tanggal_lahir", "jenis_kelamin", "hubungan_keluarga",
              "status_perkawinan", "pendidikan", "pekerjaan", "penghasilan_bulanan", "jumlah_art",
              "masalah", "outlier_ml")
    return sha256(repr(tuple(str(baris[k]) for k in bidang)).encode()).hexdigest()


def tinjau_temuan(col, nik):
    data = db.load_df(col)
    if data.empty or nik not in data.nik.values:
        return
    hasil = pemeriksaan(data)
    baris = hasil[hasil.nik == nik].iloc[0]
    riwayat = col.database["tinjauan_temuan"]
    versi = sidik_temuan(baris)
    lama = riwayat.find_one({"_id": nik})
    aktif = lama if lama and lama["versi"] == versi else None
    st.subheader("Tindak lanjut pemeriksaan")
    st.text(baris.masalah or baris.status_validasi)
    if lama:
        st.caption(f"Tinjauan terakhir: {lama['status']} oleh {lama['pemeriksa']} pada {lama['waktu']:%d-%m-%Y %H:%M}")
        st.text(lama["catatan"])
        if not aktif:
            st.info("Data atau hasil pemeriksaan telah berubah sejak tinjauan terakhir.")
    with st.form(f"tinjauan_{nik}_{versi}"):
        status = st.selectbox("Status tindak lanjut", STATUS_TINJAUAN,
                              index=STATUS_TINJAUAN.index(aktif["status"]) if aktif else 0)
        catatan = st.text_area("Catatan pemeriksa", aktif["catatan"] if aktif else "", max_chars=1000).strip()
        simpan = st.form_submit_button("Simpan tinjauan")
    if simpan:
        if status == "Diperbaiki" and baris.status_validasi != "Normal":
            return st.error("Temuan masih muncul. Perbarui catatan warga atau pilih status lain.")
        if status != "Perlu diperiksa" and not catatan:
            return st.error("Isi catatan untuk menjelaskan keputusan pemeriksaan.")
        riwayat.update_one({"_id": nik}, {"$set": {
            "versi": versi, "status": status, "catatan": catatan,
            "pemeriksa": st.session_state.user["username"], "waktu": datetime.now(),
        }}, upsert=True)
        log_aksi("tinjau_data", f"{nik} · {status}")
        st.success("Tinjauan tersimpan.")


def halaman_validasi(col, df):
    page_head("Pemeriksaan data",
              "Gabungan aturan logika (mis. anak <17 th berstatus kawin, NIK tidak cocok tanggal lahir, data ganda) "
              "dan Isolation Forest untuk mendeteksi outlier statistik.")
    st.button("Periksa ulang", on_click=pemeriksaan.clear)
    hasil = pemeriksaan(df)
    bermasalah = hasil[hasil.status_validasi != "Normal"].sort_values("jumlah_masalah", ascending=False).copy()
    jumlah_ml = hasil.attrs["jumlah_ml"]
    st.caption(f"Pemeriksaan {hasil.attrs['waktu_periksa']:%d/%m/%Y %H:%M} · " + (
        f"Isolation Forest menganalisis {jumlah_ml} warga. Pola tidak biasa perlu dikonfirmasi petugas."
        if jumlah_ml >= 50 else f"Aturan aktif. Isolation Forest memerlukan 50 warga dengan data lengkap, tersedia {jumlah_ml}."))
    tersimpan = {d["_id"]: d for d in col.database["tinjauan_temuan"].find()}
    riwayat = [{k: d[k] for k in ("status", "catatan", "pemeriksa", "waktu")} | {"NIK": nik}
               for nik, d in tersimpan.items()]
    if riwayat:
        with st.expander("Riwayat tinjauan terakhir per warga"):
            st.dataframe(riwayat, hide_index=True, width="stretch")
            aktif = sorted(set(tersimpan).intersection(hasil.nik))
            if aktif:
                nik = st.selectbox("Buka kembali tinjauan warga", aktif)
                st.button("Buka tinjauan", on_click=pindah, args=("Tinjau penduduk", nik))
    with st.container(key="kpi"):
        c1, c2, c3 = st.columns(3)
        c1.metric("Total data diperiksa", len(hasil))
        c2.metric("Pelanggaran aturan", int((hasil.status_validasi == "Pelanggaran aturan").sum()))
        c3.metric("Pola tidak biasa", int((hasil.status_validasi == "Outlier statistik").sum()))
    if bermasalah.empty:
        return st.success("Pemeriksaan selesai tanpa temuan. Periksa ulang setelah data berubah.")
    def status_tinjauan(baris):
        d = tersimpan.get(baris.nik)
        return d["status"] if d and d["versi"] == sidik_temuan(baris) else STATUS_TINJAUAN[0]

    bermasalah["tindak_lanjut"] = bermasalah.apply(status_tinjauan, axis=1)
    st.caption(" · ".join(f"{s} ({(bermasalah.tindak_lanjut == s).sum()})" for s in STATUS_TINJAUAN))

    kategori = {"Semua": "Semua", "Pelanggaran aturan": "Pelanggaran aturan",
                "Outlier statistik": "Pola tidak biasa"}
    jumlah = bermasalah.status_validasi.value_counts().to_dict()
    jumlah["Semua"] = len(bermasalah)
    jenis = st.session_state.get("jenis_temuan", "Semua")
    if jenis not in kategori:
        jenis = "Semua"
    with st.container(key="filter_temuan", horizontal=True, gap="small"):
        for kode, label in kategori.items():
            st.button(f"{label} ({jumlah.get(kode, 0)})", key=f"kategori_{kode}",
                      type="primary" if jenis == kode else "secondary",
                      on_click=st.session_state.update,
                      args=({"jenis_temuan": kode, "halaman_temuan": 1},))
    cari, wilayah = st.columns(2)
    nama = cari.text_input("Cari temuan", placeholder="Nama atau NIK", key="cari_temuan",
                          on_change=st.session_state.update, args=({"halaman_temuan": 1},))
    kec = wilayah.selectbox("Kecamatan", ["Semua kecamatan", *sorted(bermasalah.kecamatan.unique())],
                           key="kecamatan_temuan", on_change=st.session_state.update,
                           args=({"halaman_temuan": 1},))
    if jenis != "Semua":
        bermasalah = bermasalah[bermasalah.status_validasi == jenis]
    if kec != "Semua kecamatan":
        bermasalah = bermasalah[bermasalah.kecamatan == kec]
    if nama.strip():
        kata = nama.strip()
        bermasalah = bermasalah[bermasalah.nama.str.contains(kata, case=False, regex=False)
                                | bermasalah.nik.str.contains(kata, regex=False)]
    tindak_lanjut = st.selectbox("Status tindak lanjut", ["Semua status", *STATUS_TINJAUAN])
    if tindak_lanjut != "Semua status":
        bermasalah = bermasalah[bermasalah.tindak_lanjut == tindak_lanjut]
    if bermasalah.empty:
        return st.info("Tidak ada temuan yang cocok dengan filter.")

    rincian = bermasalah.assign(alasan=bermasalah.masalah.str.split("; ")).explode("alasan")
    rincian["alasan"] = rincian.alasan.str.strip().str.rstrip(".")
    rincian.loc[rincian.alasan == "", "alasan"] = "Pola data berbeda dari warga lain"
    kelompok = list(rincian.groupby("alasan", sort=False))
    kelompok.sort(key=lambda item: (-item[1].nik.nunique(), item[0]))
    batas = (len(kelompok) + 5) // 6
    halaman = min(st.session_state.get("halaman_temuan", 1), batas)
    st.caption(f"{len(bermasalah)} warga dengan temuan · {len(kelompok)} jenis masalah")
    for nomor, (alasan, daftar) in enumerate(kelompok[(halaman - 1) * 6:halaman * 6], start=(halaman - 1) * 6):
        daftar = daftar.drop_duplicates("nik")
        with st.expander(f"{alasan} · {len(daftar)} warga"):
            pilihan = daftar.set_index("nik")
            target = st.selectbox(
                "Pilih warga", pilihan.index, key=f"warga_temuan_{nomor}",
                format_func=lambda nik, data=pilihan: f"{data.at[nik, 'nama']} · {data.at[nik, 'tindak_lanjut']} · NIK …{nik[-4:]}",
            )
            st.button("Tinjau", key=f"tinjau_kelompok_{nomor}", on_click=pindah,
                      args=("Tinjau penduduk", target))

    if batas > 1:
        with st.container(horizontal=True, gap="small", vertical_alignment="center"):
            st.button("Sebelumnya", disabled=halaman == 1, on_click=st.session_state.update,
                      args=({"halaman_temuan": halaman - 1},))
            st.caption(f"Halaman {halaman} dari {batas}")
            st.button("Berikutnya", disabled=halaman == batas, on_click=st.session_state.update,
                      args=({"halaman_temuan": halaman + 1},))
    bidang = ["nik", "kecamatan", "kelurahan", "masalah", "status_validasi", "tindak_lanjut"]
    st.download_button("Unduh laporan (CSV)", ekspor_admin(lambda: bermasalah[bidang], "ekspor_temuan"),
                       "laporan_validasi.csv", mime="text/csv")


# ============================================================== MANAJEMEN PENGGUNA (ADMIN)
def _hasil(ok, pesan):
    if ok:
        st.toast(pesan)
        st.rerun()
    else:
        st.error(pesan)


def ganti_kata_sandi(ucol, user):
    if auth.pakai_password_default(ucol, user["username"]):
        st.warning("Ganti kata sandi bawaan akun Anda.")
    with st.form("form_ganti_pw", clear_on_submit=True):
        lama = st.text_input("Kata sandi saat ini", type="password")
        baru = st.text_input("Kata sandi baru", type="password")
        ulang = st.text_input("Ulangi kata sandi baru", type="password")
        simpan = st.form_submit_button("Simpan kata sandi", type="primary")
    if simpan:
        if baru != ulang:
            return st.error("Konfirmasi kata sandi tidak sama.")
        ok, pesan = auth.ganti_password(ucol, user["username"], lama, baru, minimum=MINIMUM_PASSWORD)
        if ok:
            log_aksi("ganti_password")
            st.success("Kata sandi berhasil diganti.")
        else:
            st.error(pesan)


@st.dialog("Ganti data dengan data fiktif")
def konfirmasi_data_fiktif(col, jumlah):
    if not db.MODE_DEMO or not admin_aktif():
        st.stop()
    st.warning(f"Semua catatan penduduk dan keluarga saat ini akan diganti. Target: {jumlah:,} penduduk fiktif.")
    with st.container(horizontal=True, gap="small"):
        batal = st.button("Batal", key="batal_reset_data")
        konfirmasi = st.button("Ya, ganti data", type="primary")
    if batal:
        st.rerun()
    if konfirmasi:
        try:
            with st.spinner("Membuat data fiktif dan menyimpan cadangan..."):
                data = generate_penduduk(jumlah)
                cadangan = db.ganti_data_demo(col, data)
        except (PyMongoError, ValueError):
            return st.error("Penggantian gagal. Periksa database dan cadangan sebelum mencoba lagi.")
        log_aksi("reset_data", f"{len(data)} penduduk fiktif · cadangan {cadangan}")
        st.toast(f"{len(data)} catatan fiktif dimasukkan.")
        st.rerun()


def halaman_pengaturan(col, ucol, me):
    page_head("Pengaturan")
    if me["role"] != "admin":
        ganti_kata_sandi(ucol, me)
        return
    tab = ["Akun saya", "Pengguna", "Tambah akun", "Log aktivitas"]
    if db.MODE_DEMO:
        tab.append("Data fiktif")
    akun, t1, t2, t3, *demo = st.tabs(tab)
    with akun:
        ganti_kata_sandi(ucol, me)
    if demo:
        with demo[0]:
            st.metric("Catatan penduduk saat ini", col.count_documents({}))
            jumlah = st.number_input("Target jumlah penduduk fiktif", min_value=500, value=800, step=50)
            if st.button("Ganti data dengan data fiktif"):
                konfirmasi_data_fiktif(col, int(jumlah))
    with t1:
        dfu = auth.list_pengguna(ucol)
        st.dataframe(dfu, hide_index=True, width="stretch")
        target = st.selectbox("Pilih pengguna", dfu.username.tolist())
        diri = target == me["username"]
        if diri:
            st.caption("Anda sedang memilih akun sendiri: hak akses dan penghapusan dikunci.")
        role_skrg = dfu.set_index("username").loc[target, "role"]
        c1, c2, c3 = st.columns(3)
        with c1, kartu("ubahrole"):
            st.markdown("**Ubah hak akses**")
            role_baru = st.selectbox("Hak akses", auth.ROLES, auth.ROLES.index(role_skrg), key=f"role_{target}")
            if st.button("Simpan hak akses", disabled=diri):
                ok, msg = auth.ubah_role(ucol, target, role_baru)
                if ok:
                    log_aksi("ubah_role", f"{target} -> {role_baru}")
                _hasil(ok, msg)
        with c2, kartu("resetpw"):
            st.markdown("**Reset kata sandi**")
            pw = st.text_input("Kata sandi baru", type="password", key=f"pw_{target}")
            if st.button("Reset kata sandi"):
                ok, msg = auth.reset_password(ucol, target, pw, minimum=MINIMUM_PASSWORD)
                if ok:
                    log_aksi("reset_password", target)
                _hasil(ok, msg)
        with c3, kartu("hapususer"):
            st.markdown("**Hapus pengguna**")
            yakin = st.checkbox("Saya yakin", key=f"yakin_{target}")
            if st.button("Hapus", disabled=diri or not yakin):
                ok, msg = auth.hapus_pengguna(ucol, target)
                if ok:
                    log_aksi("hapus_pengguna", target)
                _hasil(ok, msg)
    with t2:
        with st.form("form_tambah_user", clear_on_submit=True):
            a, b = st.columns(2)
            uname = a.text_input("Username")
            nama = b.text_input("Nama lengkap")
            pw = a.text_input("Kata sandi", type="password")
            role = b.selectbox("Hak akses", auth.ROLES, 1)
            if st.form_submit_button("Tambah pengguna"):
                ok, msg = auth.buat_pengguna(ucol, uname, pw, role, nama, minimum=MINIMUM_PASSWORD)
                if ok:
                    log_aksi("tambah_pengguna", f"{uname.strip().lower()} ({role})")
                    st.success(msg)
                else:
                    st.error(msg)
    with t3:
        log = auth.ambil_log(get_log_col())
        if log.empty:
            st.info("Belum ada aktivitas.")
        else:
            cari = st.text_input("Cari aktivitas", placeholder="Pengguna atau tindakan").strip()
            if cari:
                log = log[log.astype(str).apply(
                    lambda kolom: kolom.str.contains(cari, case=False, regex=False)
                ).any(axis=1)]
            st.dataframe(log, hide_index=True, width="stretch")


# ============================================================== LOGIN
MAX_GAGAL = 5
BRAND = '<div class="brand"><span class="brand-symbol" aria-hidden="true"></span><span>Sensus<b>AI</b></span></div>'


def halaman_login(ucol):
    with st.container(key="loginbox"):
        st.markdown(BRAND, unsafe_allow_html=True)
        st.title("Masuk ke SensusAI", anchor=False)
        st.caption("Gunakan akun petugas atau admin untuk mengelola data penduduk dan keluarga.")
        if db.DEMO_PUBLIK:
            st.info("Demo sementara. Gunakan hanya data fiktif dan akun dari penyelenggara.")
        with st.form("form_login", border=False):
            u = st.text_input("Nama pengguna", max_chars=20, autocomplete="username").strip()
            p = st.text_input("Kata sandi", type="password", autocomplete="current-password")
            if db.DEMO_PUBLIK and db.MODE_DEMO:
                kode = st.text_input("Kode admin", type="password", max_chars=6,
                                     placeholder="6 digit dari terminal. Kosongkan untuk user.").strip()
            masuk = st.form_submit_button("Masuk", width="stretch", type="primary")
        if masuk:
            if not u or not p:
                return st.error("Isi nama pengguna dan kata sandi.")
            alamat = st.context.ip_address or ""
            if not auth.izin_percobaan_login(ucol, u, alamat, MAX_GAGAL):
                return st.error("Terlalu banyak percobaan. Coba lagi dalam beberapa menit.")
            admin_demo = db.DEMO_PUBLIK and db.MODE_DEMO and u.lower() == "admin"
            if admin_demo and not re.fullmatch("[0-9]{6}", kode):
                return st.error("Masukkan kode admin 6 digit dari terminal demo yang sedang berjalan.")
            if admin_demo:
                kunci = ucol.database.meta.find_one({"_id": "kode_admin"})
                if not kunci or not auth._cocok(kode, kunci["salt"], kunci["hash"]):
                    return st.error("Kode admin tidak sesuai. Gunakan kode dari terminal yang aktif.")
            user = auth.autentikasi(ucol, u, p)
            if user and (DEMO_LOKAL or admin_demo or p not in auth.PASSWORD_DEFAULT.values()):
                auth.login_berhasil(ucol, u, alamat)
                st.session_state.user = user
                for k in ("menu_nav", "hasil_simpan_penduduk", "nik_tinjau", "cari_register"):
                    st.session_state.pop(k, None)
                log_aksi("login")
                st.rerun()
            st.error("Nama pengguna atau kata sandi salah.")


# ============================================================== NAVBAR & MAIN
MENU = {
    "admin": ["Ringkasan", "Penduduk", "Kelola data", "Pemeriksaan data"],
    "user": ["Penduduk", "Ringkasan", "Kelola data"],
}


def pindah(menu, nik=None):
    st.session_state.menu_nav = menu
    st.session_state.nik_tinjau = nik


def navbar(user, role):
    """Navbar atas dengan menu dan dropdown profil."""
    with st.container(key="navbar"):
        c1, c2, c3 = st.columns([1.7, 7.6, 1.9], vertical_alignment="center")
        c1.markdown(BRAND, unsafe_allow_html=True)
        menu = st.session_state.get("menu_nav", MENU[role][0])
        aktif = {"Tambah penduduk": "Penduduk", "Tinjau penduduk": "Pemeriksaan data"}.get(menu, menu)
        with c2, st.container(key="navlinks", horizontal=True, gap="small"):
            for tujuan in MENU[role]:
                st.button(
                    tujuan, key=f"nav_{tujuan}", type="primary" if tujuan == aktif else "secondary",
                    on_click=pindah, args=(tujuan,),
                )
        with c3, st.container(key="navtools", horizontal=True, gap="small"):
            gelap = st.session_state.get("gelap", False)
            st.button(
                "", key="toggle_tema", icon=":material/light_mode:" if gelap else ":material/dark_mode:",
                help="Aktifkan tema terang" if gelap else "Aktifkan tema gelap",
                on_click=st.session_state.update, args=({"gelap": not gelap},),
            )
            with st.popover("", icon=":material/settings:", help="Pengaturan akun"):
                st.markdown(f"**{user['nama']}**  \n`{user['username']}` · "
                            f"{'Admin' if role == 'admin' else 'User'}")
                st.button("Pengaturan", on_click=pindah, args=("Pengaturan",), width="stretch")
                if st.button("Keluar", width="stretch"):
                    log_aksi("logout")
                    st.session_state.clear()
                    st.rerun()
    return menu


def main():
    if db.DEMO_PUBLIK and (not db.MODE_DEMO or db.DB_NAME != "sensus_demo_ngrok"):
        return st.error("Konfigurasi demo publik tidak sesuai. Gunakan peluncur ngrok.")
    # Hindari publikasi tak sengaja dari mode lokal melalui perintah ngrok manual.
    if not db.DEMO_PUBLIK:
        try:
            host = urlsplit("//" + st.context.headers.get("Host", "")).hostname
        except ValueError:
            return st.error("Alamat server tidak valid.")
        if (host and host not in {"localhost", "127.0.0.1", "::1"}) or st.context.headers.get("X-Forwarded-Host"):
            return st.error("Akses lokal saja. Untuk demo publik jalankan Demo_Ngrok.bat.")
    try:
        col, ucol = get_col(), get_users_col()
    except ValueError:
        return st.error("Periksa konfigurasi MongoDB dan SENSUS_ADMIN_PASSWORD untuk database baru.")

    if st.session_state.pop("log_gagal", False):
        st.warning("Log aktivitas gagal dicatat. Periksa hasil tindakan di register sebelum mengulang.")

    sesi = st.session_state.get("user")
    user = auth.pengguna_aktif(ucol, sesi["username"]) if sesi else None
    if not user:
        if sesi:
            st.session_state.clear()
        halaman_login(ucol)
        st.stop()
    st.session_state.user = user
    role = user["role"]

    menu = navbar(user, role)
    if db.DEMO_PUBLIK:
        st.caption("Demo sementara · Hanya masukkan data fiktif. Data sesi ini hilang saat peluncur ditutup.")
    if menu == "Kelola data":
        page_head("Kelola data")
        mode = "Tambah penduduk"
        if role == "admin":
            mode = st.pills("Tugas", ["Tambah penduduk", "Cari catatan", "Detail KK"], default=mode,
                            key="mode_kelola") or mode
        if mode == "Tambah penduduk":
            halaman_input(col)
        elif mode == "Detail KK":
            detail_keluarga(col)
        else:
            daftar = db.load_df(col)
            cari = st.text_input("Cari catatan", placeholder="Nama atau NIK", key="cari_catatan").strip()
            if not daftar.empty and cari:
                cocok = daftar.nama.str.contains(cari, case=False, regex=False)
                daftar = daftar[cocok | daftar.nik.str.contains(cari, regex=False)]
            edit_penduduk(col, daftar)
    elif menu == "Pengaturan":
        halaman_pengaturan(col, ucol, user)
    elif menu == "Tinjau penduduk" and role == "admin":
        st.button("Kembali ke pemeriksaan", on_click=pindah, args=("Pemeriksaan data",))
        page_head("Tinjau penduduk")
        warga = db.load_df(col, {"nik": st.session_state.get("nik_tinjau")})
        if warga.empty:
            st.info("Catatan sudah dihapus.")
        else:
            edit_penduduk(col, warga)
            tinjau_temuan(col, st.session_state.nik_tinjau)
    elif menu not in MENU[role]:
        pindah(MENU[role][0])
        st.rerun()
    elif menu == "Penduduk":
        halaman_data(col, role)
    else:
        df = db.load_df(col, fields=KOLOM_RINGKASAN if menu == "Ringkasan" else None)
        if df.empty:
            page_head(menu)
            st.info("Belum ada data untuk ditampilkan.")
            st.button("Tambah penduduk", on_click=buka_kelola, args=("Tambah penduduk",))
        else:
            if menu == "Ringkasan":
                ringkasan_ai(halaman_dashboard(df), role)
            else:
                halaman_validasi(col, df)

    if db.MODE_DEMO:
        st.caption("Data sensus untuk pembelajaran.")


try:
    main()
except PyMongoError:
    st.error("MongoDB tidak dapat diakses. Periksa layanan dan konfigurasi database, lalu coba lagi.")
    st.caption("Jika baru menyimpan, periksa register sebelum mengulangi tindakan.")
    if st.button("Coba lagi"):
        st.rerun()
