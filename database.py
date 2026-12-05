"""Lapisan akses MongoDB (koneksi, index, CRUD, agregasi)."""
import os
import pandas as pd
from pymongo import MongoClient, ASCENDING

from utils import hitung_umur, BINS, LABEL_UMUR

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = os.getenv("DB_NAME", "sensus_db")
COLLECTION = "penduduk"


def get_database():
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=3000)
    return client[DB_NAME]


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


KOLOM_KK = ("alamat", "rt", "rw", "kelurahan", "kecamatan", "kota", "provinsi",
            "status_rumah", "daya_listrik", "sumber_air", "luas_rumah_m2")


def simpan_kk(col, doc):
    rumah = {k: doc[k] for k in KOLOM_KK}
    col.database["keluarga"].update_one({"_id": doc["no_kk"]}, {"$setOnInsert": rumah}, upsert=True)


def reset_penduduk(col):
    col.delete_many({})
    col.database["keluarga"].delete_many({})


def load_df(col, query=None):
    """Ambil data dari MongoDB -> DataFrame, lengkap dengan kolom umur."""
    docs = list(col.find(query or {}, {"_id": 0}))
    nomor = list({d["no_kk"] for d in docs})
    keluarga = {d["_id"]: d for d in col.database["keluarga"].find({"_id": {"$in": nomor}})}
    for doc in docs:
        if doc["no_kk"] in keluarga:
            rumah = keluarga[doc["no_kk"]]
            doc.update({k: rumah[k] for k in KOLOM_KK})
    df = pd.DataFrame(docs)
    if df.empty:
        return df
    df["tanggal_lahir"] = pd.to_datetime(df["tanggal_lahir"])
    df["umur"] = df["tanggal_lahir"].apply(hitung_umur)
    df["kelompok_umur"] = pd.cut(df["umur"], bins=BINS, labels=LABEL_UMUR, right=False)
    return df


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
    simpan_kk(col, doc)
    col.insert_one({k: v for k, v in doc.items() if k not in KOLOM_KK})


def insert_many(col, docs):
    keluarga = {}
    for doc in docs:
        keluarga.setdefault(doc["no_kk"], doc)
    for doc in keluarga.values():
        simpan_kk(col, doc)
    col.insert_many([{k: v for k, v in doc.items() if k not in KOLOM_KK} for doc in docs])


def update_by_nik(col, nik, values):
    values = dict(values)
    if "alamat" in values:
        anggota = col.find_one({"nik": nik}, {"no_kk": 1})
        if not anggota:
            return 0
        kk = anggota["no_kk"]
        rumah = find_kk_member(col, kk)
        simpan_kk(col, {**rumah, "no_kk": kk})
        col.database["keluarga"].update_one({"_id": kk}, {"$set": {"alamat": values.pop("alamat")}})
    return col.update_one({"nik": nik}, {"$set": values}).modified_count


def delete_by_nik(col, nik):
    return col.delete_one({"nik": nik}).deleted_count
