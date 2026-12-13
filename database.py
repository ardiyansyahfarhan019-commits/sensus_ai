"""Lapisan akses MongoDB (koneksi, index, CRUD, agregasi)."""
import os
import re
from datetime import date, datetime
from functools import lru_cache
import pandas as pd
from pymongo import MongoClient, ASCENDING
from pymongo.errors import PyMongoError

from utils import hitung_umur, BINS, LABEL_UMUR

MONGO_URI = os.getenv("MONGO_URI", "mongodb://127.0.0.1:27017")
DB_NAME = os.getenv("DB_NAME", "sensus_db")
COLLECTION = "penduduk"
MODE_DEMO = os.getenv("SENSUS_DEMO", "1" if DB_NAME == "sensus_live" else "0") == "1"
DEMO_PUBLIK = os.getenv("SENSUS_DEMO_PUBLIK") == "1"


@lru_cache(maxsize=1)
def get_client():
    """Satu pool koneksi untuk seluruh koleksi dan sesi Streamlit."""
    return MongoClient(MONGO_URI, serverSelectionTimeoutMS=4000, connectTimeoutMS=3000,
                       appname="SensusAI")


def get_database():
    return get_client()[DB_NAME]


def get_collection():
    return get_database()[COLLECTION]


def get_users_collection():
    return get_database()["pengguna"]


def get_log_collection():
    return get_database()["log_aktivitas"]


def setup_indexes(col):
    col.create_index("nik", unique=True)          # NIK tidak boleh dobel
    col.create_index("no_kk")
    col.create_index([("kecamatan", ASCENDING), ("kelurahan", ASCENDING)])
    col.create_index([("nama", ASCENDING), ("nik", ASCENDING)])


KOLOM_KK = ("alamat", "rt", "rw", "kelurahan", "kecamatan", "kota", "provinsi",
            "status_rumah", "daya_listrik", "sumber_air", "luas_rumah_m2")


def simpan_kk(col, doc):
    rumah = {k: doc[k] for k in KOLOM_KK}
    col.database["keluarga"].update_one({"_id": doc["no_kk"]}, {"$setOnInsert": rumah}, upsert=True)


def reset_penduduk(col):
    col.delete_many({})
    col.database["keluarga"].delete_many({})
    col.database["tinjauan_temuan"].delete_many({})


def ganti_data_demo(col, docs):
    if not MODE_DEMO:
        raise ValueError("Penggantian data hanya tersedia dalam mode demo.")
    if not docs or len({d["nik"] for d in docs}) != len(docs):
        raise ValueError("Data fiktif kosong atau berisi NIK ganda.")
    tag = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    basis = col.database
    koleksi = (col, basis["keluarga"], basis["tinjauan_temuan"])
    cadangan = {}
    for sumber in koleksi:
        target = basis[f"cadangan_{tag}_{sumber.name}"]
        data = list(sumber.find())
        if data:
            target.insert_many(data)
            if target.count_documents({}) != len(data):
                raise ValueError("Cadangan tidak lengkap.")
        cadangan[sumber.name] = target
    try:
        reset_penduduk(col)
        insert_many(col, docs)
    except PyMongoError:
        for sumber in koleksi:
            data = list(cadangan[sumber.name].find())
            sumber.delete_many({})
            if data:
                sumber.insert_many(data)
        raise
    return tag


def load_df(col, query=None, *, skip=0, limit=0, fields=None):
    """Ambil data dari MongoDB -> DataFrame, lengkap dengan kolom umur."""
    projection = {"_id": 0}
    if fields is not None:
        projection.update(dict.fromkeys({*fields, "no_kk", "tanggal_lahir"} - {"umur"}, 1))
    cursor = col.find(query or {}, projection)
    if limit:
        cursor = cursor.sort([("nama", ASCENDING), ("nik", ASCENDING)]).skip(skip).limit(limit)
    docs = list(cursor)
    nomor = list({d["no_kk"] for d in docs if d.get("no_kk")})
    keluarga = {d["_id"]: d for d in col.database["keluarga"].find({"_id": {"$in": nomor}})}
    for doc in docs:
        if doc.get("no_kk") in keluarga:
            rumah = keluarga[doc["no_kk"]]
            doc.update({k: rumah[k] for k in KOLOM_KK if k in rumah and (fields is None or k in fields)})
            if (fields is None or "diperbarui" in fields) and rumah.get("diperbarui"):
                doc["diperbarui"] = max(doc.get("diperbarui") or datetime.min, rumah["diperbarui"])
    df = pd.DataFrame(docs)
    if df.empty:
        return df
    wajib = set(fields or (*KOLOM_KK, "nama", "jenis_kelamin", "agama", "pendidikan", "pekerjaan",
                            "hubungan_keluarga", "status_perkawinan", "penghasilan_bulanan"))
    for k in sorted(wajib | {"nik", "no_kk", "tanggal_lahir"}):
        if k not in df:
            df[k] = None
    for k in ("nik", "no_kk", "nama", "kecamatan", "kelurahan", "jenis_kelamin", "pendidikan", "pekerjaan", "agama"):
        if k in df:
            df[k] = df[k].astype("str").fillna("")
    for k in ("penghasilan_bulanan", "daya_listrik", "luas_rumah_m2"):
        if k in df:
            df[k] = pd.to_numeric(df[k], errors="coerce")
    df["tanggal_lahir"] = pd.to_datetime(df["tanggal_lahir"], errors="coerce", format="mixed")
    df["umur"] = df["tanggal_lahir"].apply(lambda t: hitung_umur(t) if pd.notna(t) else float("nan"))
    df["kelompok_umur"] = pd.cut(df["umur"], bins=BINS, labels=LABEL_UMUR, right=False)
    return df


def daftar_kecamatan(col):
    return sorted({k for k in col.distinct("kecamatan") + col.database["keluarga"].distinct("kecamatan") if k})


def filter_penduduk(col, kata, kecamatan, jk, kelompok_umur, admin):
    bagian = []
    if kata:
        regex = {"$regex": re.escape(kata), "$options": "i"}
        bidang = ("nama", "nik", "no_kk") if admin else ("nama",)
        bagian.append({"$or": [{k: regex} for k in bidang]})
    if kecamatan:
        wilayah = {"$in": kecamatan}
        nomor = col.database["keluarga"].distinct("_id", {"kecamatan": wilayah})
        lama = col.distinct("no_kk", {"kecamatan": wilayah})
        punya_kk = col.database["keluarga"].distinct("_id", {"_id": {"$in": lama}})
        bagian.append({"no_kk": {"$in": [*nomor, *sorted(set(lama) - set(punya_kk))]}})
    if jk:
        bagian.append({"jenis_kelamin": {"$in": jk}})
    if kelompok_umur:
        hari = date.today()

        def batas(umur):
            try:
                return datetime(hari.year - umur, hari.month, hari.day)
            except ValueError:
                return datetime(hari.year - umur, 2, 28)

        rentang = []
        for label in kelompok_umur:
            i = LABEL_UMUR.index(label)
            rentang.append({"tanggal_lahir": {"$gt": batas(BINS[i + 1]), "$lte": batas(BINS[i])}})
        bagian.append({"$or": rentang})
    return {"$and": bagian} if bagian else {}


def agg_count(col, field):
    """Contoh Aggregation Pipeline MongoDB: hitung penduduk per field."""
    hasil = col.aggregate([
        {"$group": {"_id": f"${field}", "jumlah": {"$sum": 1}}},
        {"$sort": {"jumlah": -1}},
    ])
    return pd.DataFrame(list(hasil)).rename(columns={"_id": field})


def nik_exists(col, nik):
    return col.count_documents({"nik": nik}, limit=1) > 0


def find_kk_member(col, no_kk):
    return (col.database["keluarga"].find_one({"_id": no_kk}, {"_id": 0})
            or col.find_one({"no_kk": no_kk}, {"_id": 0}, sort=[("_id", 1)]))


def insert_one(col, doc):
    # Simpan warga dengan atribut rumah sementara agar tetap terbaca jika
    # penulisan koleksi keluarga gagal atau proses berhenti di tengah jalan.
    hasil = col.insert_one({**doc, "diperbarui": datetime.now()})
    try:
        simpan_kk(col, doc)
        col.update_one({"_id": hasil.inserted_id}, {"$unset": dict.fromkeys(KOLOM_KK, "")})
    except PyMongoError:
        return False
    return True


def ubah_keluarga(col, nomor, nilai):
    lama = find_kk_member(col, nomor)
    if not lama:
        return False
    rumah = {k: nilai.get(k, lama.get(k)) for k in KOLOM_KK}
    rumah["diperbarui"] = datetime.now()
    col.database["keluarga"].update_one({"_id": nomor}, {"$set": rumah}, upsert=True)
    return True


def insert_many(col, docs):
    keluarga = {}
    for doc in docs:
        keluarga.setdefault(doc["no_kk"], doc)
    for doc in keluarga.values():
        simpan_kk(col, doc)
    kini = datetime.now()
    col.insert_many([{**{k: v for k, v in doc.items() if k not in KOLOM_KK}, "diperbarui": kini} for doc in docs])


def update_by_nik(col, nik, values):
    values = dict(values)
    alamat = values.pop("alamat", None)
    anggota = col.find_one({"nik": nik}, {"no_kk": 1})
    if not anggota:
        return 0
    values["diperbarui"] = datetime.now()
    hasil = col.update_one({"_id": anggota["_id"]}, {"$set": values})
    if alamat is not None and (find_kk_member(col, anggota["no_kk"]) or {}).get("alamat") != alamat:
        ubah_keluarga(col, anggota["no_kk"], {"alamat": alamat})
    return hasil.matched_count


def delete_by_nik(col, nik):
    return col.delete_one({"nik": nik}).deleted_count
