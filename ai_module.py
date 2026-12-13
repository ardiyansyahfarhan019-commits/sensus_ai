"""Modul AI: (1) clustering tingkat kesejahteraan rumah tangga, (2) deteksi anomali data."""
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.ensemble import IsolationForest
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

from constants import IDX_PEND, STATUS_RUMAH, SUMBER_AIR
from utils import validasi_nik

FITUR = ["pendapatan_per_kapita", "rasio_ketergantungan", "rata_pendidikan",
         "luas_per_kapita", "daya_listrik", "status_rumah_ord", "air_ord"]
BATAS_SILHOUETTE = 1500
NAMA_KELOMPOK = {
    2: ["Rentan", "Sejahtera"],
    3: ["Rentan", "Menengah", "Sejahtera"],
    4: ["Sangat Rentan", "Rentan", "Menengah", "Sejahtera"],
}


# ---------------------------------------------------------------- 1. CLUSTERING
def buat_fitur_rumah_tangga(df):
    """Ubah data per-orang menjadi data per-KK (rumah tangga) untuk dianalisis."""
    d = df.copy()
    d["pend_ord"] = d["pendidikan"].map(IDX_PEND)
    d["tanggungan"] = ((d["umur"] < 15) | (d["umur"] >= 65)).astype(int)
    d["produktif"] = ((d["umur"] >= 15) & (d["umur"] < 65)).astype(int)
    d["pend_dewasa"] = d["pend_ord"].where(d["umur"] >= 15)
    g = d.groupby("no_kk").agg(
        kecamatan=("kecamatan", "first"), kelurahan=("kelurahan", "first"),
        jumlah_art=("nik", "count"), total_penghasilan=("penghasilan_bulanan", "sum"),
        tanggungan=("tanggungan", "sum"), produktif=("produktif", "sum"),
        rata_pendidikan=("pend_dewasa", "mean"), daya_listrik=("daya_listrik", "first"),
        luas_rumah_m2=("luas_rumah_m2", "first"), status_rumah=("status_rumah", "first"),
        sumber_air=("sumber_air", "first"),
    )
    g["pendapatan_per_kapita"] = g["total_penghasilan"] / g["jumlah_art"]
    g["rasio_ketergantungan"] = g["tanggungan"] / g["produktif"].clip(lower=1)
    g["rata_pendidikan"] = g["rata_pendidikan"].fillna(0)
    g["luas_per_kapita"] = g["luas_rumah_m2"] / g["jumlah_art"]
    g["status_rumah_ord"] = g["status_rumah"].map({s: i for i, s in enumerate(STATUS_RUMAH)})
    g["air_ord"] = g["sumber_air"].map({s: i for i, s in enumerate(SUMBER_AIR)})
    # Jangan mengisi atribut rumah yang hilang dengan angka fiktif.
    g = g.replace([np.inf, -np.inf], np.nan).dropna(subset=FITUR)
    lengkap = d[["umur", "penghasilan_bulanan", "pend_ord"]].notna().all(axis=1)
    cacat = d.loc[~lengkap, "no_kk"]
    return g.loc[(g.index != "") & ~g.index.isin(cacat)].reset_index()


def latih_model(hh, k=3):
    """K-Means pada fitur rumah tangga. Cluster diberi nama berdasarkan urutan pendapatan per kapita."""
    scaler = StandardScaler().fit(hh[FITUR])
    X = scaler.transform(hh[FITUR])
    km = KMeans(n_clusters=k, n_init=10, random_state=42).fit(X)
    urut = (hh.assign(c=km.labels_).groupby("c")["pendapatan_per_kapita"].mean().sort_values().index.tolist())
    mapping = {c: NAMA_KELOMPOK[k][i] for i, c in enumerate(urut)}
    pca = PCA(n_components=2, random_state=42).fit(X)
    labels = km.labels_
    indeks = np.arange(len(X))
    if len(indeks) > BATAS_SILHOUETTE:
        acak = np.random.default_rng(42).permutation(indeks)
        # Sertakan perwakilan setiap kelompok walau kelompoknya sangat kecil.
        _, pertama = np.unique(labels[acak], return_index=True)
        tetap = acak[pertama]
        sisa = acak[~np.isin(acak, tetap)]
        indeks = np.concatenate([tetap, sisa[:BATAS_SILHOUETTE - len(tetap)]])
    model = {"scaler": scaler, "km": km, "pca": pca, "mapping": mapping,
             "silhouette": float(silhouette_score(X[indeks], labels[indeks])),
             "jumlah_silhouette": len(indeks), "urutan": NAMA_KELOMPOK[k]}
    out = hh.copy()
    out["kelompok"] = [mapping[c] for c in km.labels_]
    out[["pc1", "pc2"]] = pca.transform(X)
    return model, out


def prediksi_kelompok(model, fitur: dict):
    """Prediksi kelompok kesejahteraan untuk rumah tangga baru (simulasi)."""
    x = model["scaler"].transform(pd.DataFrame([fitur])[FITUR])
    return model["mapping"][int(model["km"].predict(x)[0])]


# ---------------------------------------------------------------- 2. ANOMALI
def deteksi_anomali(df, pakai_ml=True):
    """Validasi data: aturan logika (rule-based) + outlier statistik (Isolation Forest)."""
    d = df.copy().reset_index(drop=True)
    d["pend_ord"] = d["pendidikan"].map(IDX_PEND)
    d["jumlah_art"] = d.groupby("no_kk")["nik"].transform("count")
    n_kepala = d.groupby("no_kk")["hubungan_keluarga"].transform(lambda s: (s == "Kepala Keluarga").sum())

    aturan = {
        "Identitas, tanggal lahir, atau nomor KK belum lengkap.":
            d["umur"].isna() | (d["umur"] < 0) | d["nama"].eq("") | d["no_kk"].eq(""),
        "Periksa status perkawinan untuk warga di bawah 17 tahun.":
            (d["umur"] < 17) & (d["status_perkawinan"] != "Belum Kawin"),
        "Periksa pekerjaan atau penghasilan untuk warga di bawah 15 tahun.":
            (d["umur"] < 15) & ((~d["pekerjaan"].isin(["Pelajar/Mahasiswa", "Belum/Tidak Bekerja"]))
                                | (d["penghasilan_bulanan"] > 0)),
        "Penghasilan tercatat untuk warga berstatus pelajar atau belum bekerja.":
            (d["penghasilan_bulanan"] > 0) & d["pekerjaan"].isin(["Belum/Tidak Bekerja", "Pelajar/Mahasiswa"]),
        "Pendidikan S2/S3 tercatat untuk warga di bawah 20 tahun.": (d["umur"] < 20) & (d["pend_ord"] >= 6),
        "Kepala keluarga tercatat berusia di bawah 17 tahun.":
            (d["umur"] < 17) & (d["hubungan_keluarga"] == "Kepala Keluarga"),
        "Nama dan tanggal lahir sama dengan catatan lain.":
            d.duplicated(["nama", "tanggal_lahir"], keep=False),
        "Jumlah kepala keluarga di KK ini tidak tepat satu.": n_kepala != 1,
    }
    pesan = [[] for _ in range(len(d))]
    for teks, mask in aturan.items():
        for i in np.flatnonzero(mask.to_numpy()):
            pesan[i].append(teks)
    for i, r in enumerate(d.itertuples()):
        if pd.notna(r.tanggal_lahir):
            pesan[i].extend(validasi_nik(r.nik, r.tanggal_lahir, r.jenis_kelamin))

    d["masalah"] = ["; ".join(p) for p in pesan]
    d["jumlah_masalah"] = [len(p) for p in pesan]

    d["outlier_ml"], d["skor_anomali"] = False, 0.0
    fitur = d[["umur", "penghasilan_bulanan", "pend_ord", "jumlah_art"]].replace([np.inf, -np.inf], np.nan).dropna()
    if pakai_ml and len(fitur) >= 50:
        X = StandardScaler().fit_transform(fitur)
        iso = IsolationForest(contamination=0.01, random_state=42).fit(X)
        d.loc[fitur.index, "outlier_ml"] = iso.predict(X) == -1
        d.loc[fitur.index, "skor_anomali"] = -iso.decision_function(X)
    d.attrs["jumlah_ml"] = len(fitur) if pakai_ml else 0
    d["status_validasi"] = np.where(d["jumlah_masalah"] > 0, "Pelanggaran aturan",
                                    np.where(d["outlier_ml"], "Outlier statistik", "Normal"))
    return d
