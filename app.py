"""SensusAI - Aplikasi Sensus Penduduk berbasis AI (Streamlit + MongoDB + scikit-learn).

Catatan: tampilan (CSS, warna, tema grafik) ada di style.py; fungsi-fungsi halaman ada di file ini.
"""
from datetime import date, datetime
import random

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import ai_module as ai
import auth
import database as db
from constants import *
from generate_data import generate_penduduk
from style import CSS, PALET, WARNA_KEL, WARNA_JK, CHART_CFG
from utils import buat_nik, hitung_umur, validasi_nik, LABEL_UMUR

st.set_page_config(page_title="DataSensus", layout="wide", initial_sidebar_state="collapsed")
st.markdown(CSS, unsafe_allow_html=True)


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
        font=dict(family="Jakarta, sans-serif", size=12, color="#344054"),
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
    auth.setup(ucol)
    return ucol


@st.cache_resource
def get_log_col():
    return db.get_log_collection()


def log_aksi(aksi, detail=""):
    """Catat aktivitas pengguna yang sedang login."""
    auth.catat_log(get_log_col(), st.session_state.user["username"], aksi, detail)


def rupiah(x):
    return f"Rp {x:,.0f}".replace(",", ".")


# ============================================================== DASHBOARD
def halaman_dashboard(col, df):
    page_head("Ringkasan penduduk")
    n_kk = df["no_kk"].nunique()
    tanggungan = ((df.umur < 15) | (df.umur >= 65)).sum()
    produktif = ((df.umur >= 15) & (df.umur < 65)).sum()
    with st.container(key="kpi"):
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total Penduduk", f"{len(df):,}")
        c2.metric("Jumlah KK", f"{n_kk:,}")
        c3.metric("Rata-rata Umur", f"{df.umur.mean():.1f} th")
        c4.metric("Rasio Ketergantungan", f"{tanggungan / max(produktif, 1) * 100:.1f}%")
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
        fig = px.pie(db.agg_count(col, "agama"), names="agama", values="jumlah", hole=0.55,
                     color_discrete_sequence=PALET)
        fig.update_traces(textposition="inside", textinfo="percent", insidetextorientation="horizontal",
                          marker=dict(line=dict(color="white", width=2)))
        tampilkan(fig, 340)
    with b, kartu("pendidikan"):
        st.subheader("Tingkat Pendidikan")
        p = df["pendidikan"].value_counts().reindex(PENDIDIKAN).reset_index()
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
        k = df["pekerjaan"].value_counts().reset_index()
        k.columns = ["pekerjaan", "jumlah"]
        fig = px.bar(k, x="jumlah", y="pekerjaan", orientation="h", text="jumlah")
        fig.update_traces(marker_color=PALET[5], textposition="outside", cliponaxis=False)
        fig.update_yaxes(categoryorder="total ascending", title="", gridcolor="rgba(0,0,0,0)")
        fig.update_xaxes(title="Jumlah", range=[0, k["jumlah"].max() * 1.15], showgrid=True, gridcolor="#EEF2F6")
        tampilkan(fig, 460, legenda=False)
    with d, kartu("penghasilan"):
        st.subheader("Distribusi Penghasilan Bulanan")
        st.caption("Hanya penduduk yang berpenghasilan")
        fig = px.histogram(df[df.penghasilan_bulanan > 0], x="penghasilan_bulanan", nbins=30)
        fig.update_traces(marker_color=PALET[2], marker_line=dict(color="white", width=1))
        fig.update_layout(bargap=0.04)
        fig.update_xaxes(title="Penghasilan per bulan (Rp)", tickformat=",")
        fig.update_yaxes(title="Jumlah orang")
        tampilkan(fig, 400, legenda=False)


# ============================================================== DATA PENDUDUK
def halaman_data(df, role="user"):
    page_head("Penduduk", "Telusuri register berdasarkan nama dan wilayah.")
    if df.empty:
        return st.info("Register penduduk masih kosong.")
    cari = st.text_input("Cari penduduk", placeholder="Nama, NIK, atau nomor KK" if role == "admin" else "Nama penduduk")
    with st.expander("Filter penduduk"):
        f1, f2, f3 = st.columns(3)
        kec = f1.multiselect("Kecamatan", sorted(df.kecamatan.unique()))
        jk = f2.multiselect("Jenis kelamin", JK)
        kel_umur = f3.multiselect("Kelompok umur", LABEL_UMUR)
    h = df
    if kec:
        h = h[h.kecamatan.isin(kec)]
    if jk:
        h = h[h.jenis_kelamin.isin(jk)]
    if kel_umur:
        h = h[h.kelompok_umur.isin(kel_umur)]
    if cari:
        cocok = h.nama.str.contains(cari.strip(), case=False, regex=False)
        if role == "admin":
            cocok |= h.nik.str.contains(cari, regex=False) | h.no_kk.str.contains(cari, regex=False)
        h = h[cocok]

    st.write("")
    st.caption(f"Menampilkan **{len(h):,}** dari {len(df):,} penduduk")
    utama = ["nama", "kelurahan", "kecamatan", "umur", "nik", "no_kk"]
    tampil = h[utama + [k for k in h if k not in utama and k != "kelompok_umur"]].copy()
    if role != "admin":      # user: data sensitif disamarkan & penghasilan disembunyikan
        for k in ("nik", "no_kk"):
            tampil[k] = tampil[k].str[:6] + "******" + tampil[k].str[-4:]
        tampil = tampil.drop(columns=["penghasilan_bulanan"])
    if h.empty:
        return st.info("Tidak ada penduduk yang cocok. Coba nama lain atau ubah filter.")
    labels = {k: k.replace("_", " ").capitalize() for k in tampil}
    labels.update(nik="NIK", no_kk="Nomor KK", rt="RT", rw="RW", luas_rumah_m2="Luas rumah (m²)",
                  penghasilan_bulanan="Penghasilan per bulan (Rp)")
    st.dataframe(tampil, width="stretch", hide_index=True, height=490, column_config=labels)
    if role != "admin":
        return st.caption("NIK dan nomor KK disamarkan untuk akun petugas.")
    st.download_button("Unduh CSV", h.drop(columns=["kelompok_umur"]).to_csv(index=False).encode("utf-8"),
                       "data_penduduk.csv", "text/csv")



def edit_penduduk(col, h):
    with kartu("edit"):
        st.subheader("Keterangan data")
        if h.empty:
            st.info("Tidak ada data pada filter ini.")
            return
        opsi = dict(zip(h.nik, h.nik + " — " + h.nama))
        nik = st.selectbox("Pilih penduduk", list(opsi), format_func=opsi.get)
        r = h[h.nik == nik].iloc[0]
        with st.form(f"form_edit_{nik}"):
            e1, e2 = st.columns(2)
            nama = e1.text_input("Nama", r.nama)
            status = e2.selectbox("Status perkawinan", STATUS_KAWIN, STATUS_KAWIN.index(r.status_perkawinan))
            pend = e1.selectbox("Pendidikan", PENDIDIKAN, PENDIDIKAN.index(r.pendidikan))
            pek = e2.selectbox("Pekerjaan", PEKERJAAN, PEKERJAAN.index(r.pekerjaan))
            gaji = e1.number_input("Penghasilan bulanan (Rp)", 0, 500_000_000, int(r.penghasilan_bulanan), 100_000)
            alamat = e2.text_input("Alamat keluarga", r.alamat, help="Berlaku untuk seluruh anggota KK.")
            kiri, kanan = st.columns(2)
            coba = kiri.form_submit_button("Simulasi")
            simpan = kanan.form_submit_button("Simpan penduduk", type="primary")
        nilai = {"nama": nama.strip(), "status_perkawinan": status, "pendidikan": pend,
                 "pekerjaan": pek, "penghasilan_bulanan": int(gaji), "alamat": alamat}
        if coba:
            simulasi_isian(col, {**r.to_dict(), **nilai}, ganti=True)
        if simpan:
            if not nilai["nama"]:
                st.error("Nama wajib diisi.")
            else:
                db.update_by_nik(col, nik, nilai)
                log_aksi("ubah_data", nik)
                st.toast("Data berhasil diperbarui")
                st.rerun()
        with st.expander("Hapus catatan penduduk"):
            hapus_ok = st.checkbox(f"Saya yakin ingin menghapus {r.nama}", key=f"konfirmasi_{nik}")
            if st.button("Hapus data", disabled=not hapus_ok, key=f"hapus_{nik}"):
                db.delete_by_nik(col, nik)
                log_aksi("hapus_data", f"{nik} - {r.nama}")
                st.toast("Data dihapus")
                st.rerun()


# ============================================================== INPUT SENSUS
def halaman_input(col):
    st.subheader("Catat penduduk")
    no_kk = st.text_input("Nomor kartu keluarga", max_chars=16, placeholder="16 digit nomor KK").strip()
    if not no_kk:
        return
    if len(no_kk) != 16 or not no_kk.isascii() or not no_kk.isdigit():
        return st.error("Masukkan 16 digit nomor KK.")
    ada = db.find_kk_member(col, no_kk)
    if ada:
        kec = ada["kecamatan"]
        st.text(f"KK terdaftar · {ada['alamat']}, {ada['kelurahan']}, {kec}")
    else:
        st.caption("KK baru. Lengkapi wilayah dan kondisi rumah tangga.")
        kec = st.selectbox("Kecamatan", list(WILAYAH))
    with st.form(f"form_input_{no_kk}", clear_on_submit=False):
        st.markdown("**Data pribadi**")
        c1, c2, c3 = st.columns(3)
        nik = c2.text_input("NIK (16 digit, opsional)")
        nama = c3.text_input("Nama lengkap")
        jk = c1.selectbox("Jenis kelamin", JK)
        tempat = c2.text_input("Tempat lahir", "Bandung")
        tgl = c3.date_input("Tanggal lahir", date(1995, 1, 1), min_value=date(1900, 1, 1), max_value=date.today())
        agama = c1.selectbox("Agama", AGAMA)
        status = c2.selectbox("Status perkawinan", STATUS_KAWIN)
        hub = c3.selectbox("Hubungan dalam keluarga", HUBUNGAN)
        st.markdown("**Pendidikan & pekerjaan**")
        p1, p2, p3 = st.columns(3)
        pend = p1.selectbox("Pendidikan", PENDIDIKAN, 3)
        pek = p2.selectbox("Pekerjaan", PEKERJAAN)
        gaji = p3.number_input("Penghasilan bulanan (Rp)", 0, 500_000_000, 0, 100_000)
        if not ada:
            st.markdown("**Alamat & kondisi rumah tangga** (untuk KK baru)")
            d1, d2, d3, d4 = st.columns(4)
            kel = d1.selectbox("Kelurahan", WILAYAH[kec]["kelurahan"])
            alamat = d2.text_input("Alamat", "Jl. Contoh No. 1")
            rt = d3.number_input("RT", 1, 50, 1)
            rw = d4.number_input("RW", 1, 50, 1)
            e1, e2, e3, e4 = st.columns(4)
            s_rumah = e1.selectbox("Status rumah", STATUS_RUMAH, 2)
            daya = e2.selectbox("Daya listrik (VA)", DAYA_LISTRIK, 1)
            air = e3.selectbox("Sumber air minum", SUMBER_AIR, 3)
            luas = e4.number_input("Luas rumah (m²)", 6, 500, 36)
        kiri, kanan = st.columns(2)
        coba = kiri.form_submit_button("Simulasi")
        kirim = kanan.form_submit_button("Simpan penduduk", type="primary")

    if not (kirim or coba):
        return
    if not (no_kk.isdigit() and len(no_kk) == 16):
        return st.error("No. KK harus 16 digit angka.")
    if ada:
        rumah = {k: ada[k] for k in db.KOLOM_KK}
    else:
        rumah = {"alamat": alamat, "rt": int(rt), "rw": int(rw), "kelurahan": kel, "kecamatan": kec,
                 "kota": KOTA, "provinsi": PROVINSI, "status_rumah": s_rumah, "daya_listrik": int(daya),
                 "sumber_air": air, "luas_rumah_m2": int(luas)}
    doc = {"nik": nik, "no_kk": no_kk, "nama": nama.strip(), "jenis_kelamin": jk, "tempat_lahir": tempat,
           "tanggal_lahir": datetime.combine(tgl, datetime.min.time()), "agama": agama,
           "status_perkawinan": status, "hubungan_keluarga": hub, "pendidikan": pend, "pekerjaan": pek,
           "penghasilan_bulanan": int(gaji), "disabilitas": "Tidak", **rumah,
           "tanggal_sensus": datetime.combine(date.today(), datetime.min.time())}
    if coba:
        return simulasi_isian(col, doc)
    if not nama.strip():
        return st.error("Nama wajib diisi.")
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
    db.insert_one(col, doc)
    log_aksi("tambah_data", nik)
    st.success(f"Data {nama} tersimpan dengan NIK {nik}")

    # AI: cek validasi data langsung setelah input
    hasil = ai.deteksi_anomali(db.load_df(col, {"$or": [{"no_kk": no_kk}, {"nama": doc["nama"], "tanggal_lahir": doc["tanggal_lahir"]}]}), pakai_ml=False)
    baris = hasil[hasil.nik == nik].iloc[0]
    if baris.masalah:
        st.warning("AI menemukan kejanggalan pada data ini: " + baris.masalah)
    else:
        st.info("Pemeriksaan otomatis: tidak ditemukan kejanggalan.")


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
    st.header("Analisis rumah tangga")
    analisis = analisis_kelompok(df)
    if analisis is None:
        return
    model, hh = analisis
    urutan = model["urutan"]
    kiri, kanan = st.columns(2, gap="large")
    with kiri:
        st.subheader("Peta kelompok")
        st.caption("Satu titik mewakili satu KK. Titik yang berdekatan memiliki profil serupa.")
        fig = px.scatter(hh, x="pc1", y="pc2", color="kelompok", category_orders={"kelompok": urutan},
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
    if role != "admin":
        return
    with st.expander("Rincian kelompok dan daftar KK"):
        ring = hh.groupby("kelompok")[ai.FITUR].mean().reindex(urutan).round(2)
        ring.insert(0, "jumlah_kk", jumlah)
        st.dataframe(ring, width="stretch")
        st.caption(f"Skor silhouette: {model['silhouette']:.3f}")
        for kelompok, tab in zip(urutan, st.tabs(urutan)):
            with tab:
                daftar = hh[hh.kelompok == kelompok].sort_values("pendapatan_per_kapita")
                st.write(f"**Daftar KK kelompok {kelompok}** · {len(daftar)} KK")
                st.dataframe(daftar[["no_kk", "kecamatan", "kelurahan", "jumlah_art", "pendapatan_per_kapita",
                                    "rasio_ketergantungan", "status_rumah"]], hide_index=True, width="stretch")
                slug = kelompok.lower().replace(" ", "_")
                st.download_button(f"Unduh daftar {kelompok} (CSV)", daftar.to_csv(index=False).encode("utf-8"),
                                   f"kk_{slug}.csv", key=f"unduh_kk_{slug}")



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
    kelompok = ai.prediksi_kelompok(model, profil.iloc[0].to_dict())
    st.success(f"Prediksi kelompok KK: **{kelompok}**")
    st.caption("Simulasi memakai isian saat ini. Data penduduk tidak diubah.")


# ============================================================== VALIDASI DATA
def halaman_validasi(col, df):
    page_head("Pemeriksaan data",
              "Gabungan aturan logika (mis. anak <17 th berstatus kawin, NIK tidak cocok tanggal lahir, data ganda) "
              "dan Isolation Forest untuk mendeteksi outlier statistik.")
    hasil = ai.deteksi_anomali(df)
    bermasalah = hasil[hasil.status_validasi != "Normal"].sort_values("jumlah_masalah", ascending=False)
    with st.container(key="kpi"):
        c1, c2, c3 = st.columns(3)
        c1.metric("Total data diperiksa", len(hasil))
        c2.metric("Pelanggaran aturan", int((hasil.status_validasi == "Pelanggaran aturan").sum()))
        c3.metric("Outlier statistik", int((hasil.status_validasi == "Outlier statistik").sum()))
    st.write("")
    if bermasalah.empty:
        return st.success("Pemeriksaan selesai tanpa temuan.")
    pilihan = ["Semua temuan", "Pelanggaran aturan", "Outlier statistik"]
    jenis = st.selectbox("Jenis temuan", pilihan, index=pilihan.index(st.session_state.get("jenis_temuan", pilihan[0])))
    st.session_state.jenis_temuan = jenis
    if jenis != pilihan[0]:
        bermasalah = bermasalah[bermasalah.status_validasi == jenis]
    if bermasalah.empty:
        return st.info("Tidak ada temuan dalam kategori ini.")
    daftar = bermasalah.set_index("nik")
    target = st.selectbox("Pilih temuan", daftar.index, format_func=lambda n: f"{daftar.at[n, 'nama']} · {n[-4:]}")
    st.write(daftar.at[target, "masalah"] or "Pola statistik berbeda dari penduduk lain. Periksa kembali isian warga.")
    st.button("Buka data", on_click=pindah, args=("Tinjau penduduk", target))
    st.dataframe(bermasalah[["nik", "nama", "umur", "status_perkawinan", "pekerjaan", "penghasilan_bulanan",
                             "status_validasi", "masalah", "skor_anomali"]], hide_index=True, width="stretch")
    st.download_button("Unduh laporan (CSV)", bermasalah.drop(columns=["kelompok_umur"]).to_csv(index=False)
                       .encode("utf-8"), "laporan_validasi.csv")


# ============================================================== MANAJEMEN PENGGUNA (ADMIN)
def _hasil(ok, pesan):
    if ok:
        st.toast(pesan)
        st.rerun()
    else:
        st.error(pesan)


def halaman_pengguna(ucol, lcol, me):
    page_head("Pengaturan", "Kelola akun, hak akses, dan pantau aktivitas pengguna")
    t1, t2, t3 = st.tabs(["Akun dan hak akses", "Tambah akun", "Log aktivitas"])
    with t1:
        dfu = auth.list_pengguna(ucol)
        st.dataframe(dfu, hide_index=True, width="stretch")
        target = st.selectbox("Pilih pengguna", dfu.username.tolist())
        diri = target == me["username"]
        if diri:
            st.caption("Anda sedang memilih akun sendiri: role dan penghapusan dikunci.")
        role_skrg = dfu.set_index("username").loc[target, "role"]
        c1, c2, c3 = st.columns(3)
        with c1, kartu("ubahrole"):
            st.markdown("**Ubah role**")
            role_baru = st.selectbox("Role", auth.ROLES, auth.ROLES.index(role_skrg), key=f"role_{target}")
            if st.button("Simpan role", disabled=diri):
                ok, msg = auth.ubah_role(ucol, target, role_baru)
                if ok:
                    log_aksi("ubah_role", f"{target} -> {role_baru}")
                _hasil(ok, msg)
        with c2, kartu("resetpw"):
            st.markdown("**Reset password**")
            pw = st.text_input("Password baru", type="password", key=f"pw_{target}")
            if st.button("Reset password"):
                ok, msg = auth.reset_password(ucol, target, pw)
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
            pw = a.text_input("Password", type="password")
            role = b.selectbox("Role", auth.ROLES, 1)
            if st.form_submit_button("Tambah pengguna"):
                ok, msg = auth.buat_pengguna(ucol, uname, pw, role, nama)
                if ok:
                    log_aksi("tambah_pengguna", f"{uname.strip().lower()} ({role})")
                    st.success(msg)
                else:
                    st.error(msg)
    with t3:
        log = auth.ambil_log(lcol)
        if log.empty:
            st.info("Belum ada aktivitas.")
        else:
            st.dataframe(log, hide_index=True, width="stretch")


# ============================================================== LOGIN
MAX_GAGAL = 5


def halaman_login(ucol):
    st.markdown('<div class="masthead">DataSensus</div>', unsafe_allow_html=True)
    with st.container(key="loginbox"):
        st.markdown('<h1>Akses petugas</h1>', unsafe_allow_html=True)
        gagal = st.session_state.get("gagal_login", 0)
        if gagal >= MAX_GAGAL:
            return st.error("Terlalu banyak percobaan gagal. Muat ulang halaman untuk mencoba lagi.")
        with st.form("form_login", border=False):
            u = st.text_input("Nama pengguna")
            p = st.text_input("Kata sandi", type="password")
            masuk = st.form_submit_button("Masuk", width="stretch")
        if masuk:
            user = auth.autentikasi(ucol, u, p)
            if user:
                st.session_state.user = user
                st.session_state.gagal_login = 0
                st.session_state.pop("menu_nav", None)
                log_aksi("login")
                st.rerun()
            st.session_state.gagal_login = gagal + 1
            st.error(f"Username atau password salah (percobaan {gagal + 1}/{MAX_GAGAL}).")


# ============================================================== NAVBAR & MAIN
MENU = {
    "admin": ["Ringkasan", "Penduduk", "Kelola data", "Pemeriksaan data"],
    "user": ["Penduduk", "Ringkasan", "Kelola data"],
}


def pindah(menu, nik=None):
    st.session_state.menu_nav = menu
    st.session_state.nik_tinjau = nik


def navbar(user, role, ucol, col):
    """Navbar atas: logo | menu | profil pengguna (popover berisi ganti password, data fiktif, logout)."""
    with st.container(key="navbar"):
        c1, c2, c3 = st.columns([1.7, 7.6, 1.9], vertical_alignment="center")
        c1.markdown('<div class="brand">Data<b>Sensus</b></div>', unsafe_allow_html=True)
        menu = st.session_state.get("menu_nav", MENU[role][0])
        aktif = {"Tambah penduduk": "Penduduk", "Tinjau penduduk": "Pemeriksaan data"}.get(menu, menu)
        with c2, st.container(key="navlinks", horizontal=True, gap="small"):
            for tujuan in MENU[role]:
                st.button(
                    tujuan, key=f"nav_{tujuan}", type="primary" if tujuan == aktif else "secondary",
                    on_click=pindah, args=(tujuan,),
                )
        with c3, st.popover(f"{user['nama']}"):
            st.markdown(f"**{user['nama']}**  \n`{user['username']}` · "
                        f"{'Admin' if role == 'admin' else 'User'}")
            if auth.pakai_password_default(ucol, user["username"]):
                st.warning("Anda masih memakai password bawaan. Segera ganti di bawah!")
            with st.expander("Ganti password"):
                with st.form("form_ganti_pw", clear_on_submit=True, border=False):
                    lama = st.text_input("Password lama", type="password")
                    baru = st.text_input("Password baru", type="password")
                    ulang = st.text_input("Ulangi password baru", type="password")
                    if st.form_submit_button("Simpan"):
                        if baru != ulang:
                            st.error("Konfirmasi password tidak sama.")
                        else:
                            ok, msg = auth.ganti_password(ucol, user["username"], lama, baru)
                            (st.success if ok else st.error)(msg)
                            if ok:
                                log_aksi("ganti_password")
            if role == "admin":
                st.button("Pengaturan", on_click=pindah, args=("Pengaturan",), width="stretch")
                with st.expander("Data fiktif"):
                    jml = st.number_input("Jumlah penduduk", 500, 1000, 800, 50)
                    if st.button("Reset & isi ulang data fiktif"):
                        db.reset_penduduk(col)
                        db.insert_many(col, generate_penduduk(int(jml)))
                        log_aksi("reset_data", f"{int(jml)} penduduk fiktif")
                        st.rerun()
            if st.button("Logout", width="stretch"):
                log_aksi("logout")
                st.session_state.pop("user", None)
                st.session_state.pop("menu_nav", None)
                st.rerun()
    return menu


def main():
    try:
        col, ucol = get_col(), get_users_col()
    except Exception as e:
        st.error("Tidak dapat terhubung ke MongoDB. Pastikan MongoDB berjalan dan MONGO_URI benar.")
        st.code(str(e))
        st.stop()

    user = st.session_state.get("user")
    if not user:
        halaman_login(ucol)
        st.stop()
    role = user["role"]

    menu = navbar(user, role, ucol, col)
    if menu == "Kelola data":
        page_head("Kelola data")
        if role == "admin":
            daftar = db.load_df(col)
            if not daftar.empty:
                nama = daftar.set_index("nik").nama
                target = st.selectbox("Catatan penduduk", [None, *nama.index],
                                      format_func=lambda n: "Penduduk baru" if n is None else f"{nama[n]} · NIK {n}")
                if target is not None:
                    edit_penduduk(col, daftar[daftar.nik == target])
                else:
                    halaman_input(col)
            else:
                halaman_input(col)
        else:
            halaman_input(col)
    elif menu == "Pengaturan" and role == "admin":
        halaman_pengguna(ucol, get_log_col(), user)
    elif menu == "Tinjau penduduk" and role == "admin":
        st.button("Kembali ke pemeriksaan", on_click=pindah, args=("Pemeriksaan data",))
        page_head("Tinjau penduduk")
        warga = db.load_df(col, {"nik": st.session_state.get("nik_tinjau")})
        if warga.empty:
            st.info("Catatan sudah dihapus.")
        else:
            edit_penduduk(col, warga)
    elif menu not in MENU[role]:
        pindah(MENU[role][0])
        st.rerun()
    else:
        df = db.load_df(col)
        if menu == "Penduduk":
            halaman_data(df, role)
        elif df.empty:
            page_head(menu)
            st.info("Belum ada data untuk ditampilkan.")
            st.button("Tambah penduduk", on_click=pindah, args=("Kelola data",))
        else:
            if menu == "Ringkasan":
                halaman_dashboard(col, df)
                ringkasan_ai(df, role)
            else:
                halaman_validasi(col, df)

    st.caption("Data sensus fiktif untuk pembelajaran.")


main()
