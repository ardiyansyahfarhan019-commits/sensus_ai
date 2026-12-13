"""Autentikasi & otorisasi: password di-hash (PBKDF2-SHA256 + salt), role admin/user, log aktivitas."""
import hashlib
import hmac
import os
import re
from datetime import datetime, timedelta, timezone

import pandas as pd
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

ITERASI = 200_000
ROLES = ["admin", "user"]
PASSWORD_DEFAULT = {"admin": "admin123", "user": "user123"}


# ------------------------------------------------------------ password
def _hash(password, salt: bytes):
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERASI).hex()


def _cocok(password, salt_hex, hash_hex):
    return hmac.compare_digest(_hash(password, bytes.fromhex(salt_hex)), hash_hex)


def _validasi_password(password, minimum):
    return None if len(password) >= minimum else f"Kata sandi minimal {minimum} karakter"


# ------------------------------------------------------------ pengguna
def setup(ucol, *, demo=False, publik=False):
    """Index unik username + buat akun awal jika koleksi masih kosong."""
    ucol.create_index("username", unique=True)
    if ucol.count_documents({}, limit=1):
        return
    if publik:
        raise ValueError("Akun demo publik belum siap. Jalankan ulang peluncur ngrok.")
    if demo:
        buat_pengguna(ucol, "admin", PASSWORD_DEFAULT["admin"], "admin", "Administrator")
        buat_pengguna(ucol, "user", PASSWORD_DEFAULT["user"], "user", "Petugas Sensus")
        return
    password = os.getenv("SENSUS_ADMIN_PASSWORD", "")
    if len(password) < 12 or password in PASSWORD_DEFAULT.values():
        raise ValueError("Untuk database baru, set SENSUS_ADMIN_PASSWORD dengan minimal 12 karakter.")
    buat_pengguna(ucol, "admin", password, "admin", "Administrator")


def pengguna_aktif(ucol, username):
    return ucol.find_one({"username": username}, {"_id": 0, "username": 1, "nama": 1, "role": 1})


def _batas_login(username, alamat, maksimum):
    jendela = int(datetime.now(timezone.utc).timestamp()) // 600
    if alamat:
        yield f"{jendela}:jaringan:{alamat}", maksimum * 6, jendela
    yield f"{jendela}:akun:{username.strip().lower()[:64]}", maksimum, jendela


def izin_percobaan_login(ucol, username, alamat="", maksimum=5):
    """Batasi percobaan lintas sesi dalam jendela 10 menit."""
    col = ucol.database["percobaan_login"]
    col.create_index("kedaluwarsa", expireAfterSeconds=0)
    for kunci, limit, jendela in _batas_login(username, alamat, maksimum):
        batas = datetime.fromtimestamp((jendela + 1) * 600, timezone.utc) + timedelta(minutes=10)
        query = {"_id": kunci}
        perubahan = {"$inc": {"jumlah": 1}, "$setOnInsert": {"kedaluwarsa": batas}}
        try:
            d = col.find_one_and_update(query, perubahan, upsert=True, return_document=ReturnDocument.AFTER)
        except DuplicateKeyError:
            d = col.find_one_and_update(query, perubahan, return_document=ReturnDocument.AFTER)
        if d["jumlah"] > limit:
            return False
    return True


def login_berhasil(ucol, username, alamat=""):
    """Kembalikan kuota satu login sukses tanpa menghapus kegagalan pengguna lain."""
    col = ucol.database["percobaan_login"]
    for kunci, _, _ in _batas_login(username, alamat, 5):
        col.update_one({"_id": kunci, "jumlah": {"$gt": 0}}, {"$inc": {"jumlah": -1}})


def buat_pengguna(ucol, username, password, role, nama, *, minimum=6):
    username = username.strip().lower()
    if not re.fullmatch(r"[a-z0-9_]{3,20}", username):
        return False, "Username 3-20 karakter: huruf kecil, angka, atau underscore"
    if err := _validasi_password(password, minimum):
        return False, err
    if role not in ROLES:
        return False, "Role tidak valid"
    if not nama.strip():
        return False, "Nama lengkap wajib diisi"
    if ucol.count_documents({"username": username}, limit=1):
        return False, "Username sudah dipakai"
    salt = os.urandom(16)
    try:
        ucol.insert_one({"username": username, "nama": nama.strip(), "role": role, "salt": salt.hex(),
                         "password_hash": _hash(password, salt), "dibuat": datetime.now()})
    except DuplicateKeyError:
        return False, "Username sudah dipakai"
    return True, f"Pengguna '{username}' berhasil dibuat"


def autentikasi(ucol, username, password):
    """Kembalikan dict user jika login benar, None jika salah."""
    u = ucol.find_one({"username": username.strip().lower()}, {"_id": 0})
    if u and _cocok(password, u["salt"], u["password_hash"]):
        return {"username": u["username"], "role": u["role"], "nama": u["nama"]}
    if not u:                       # samakan waktu proses agar username tidak bisa ditebak
        _hash(password, b"0" * 16)
    return None


def pakai_password_default(ucol, username):
    u = ucol.find_one({"username": username}, {"_id": 0})
    d = PASSWORD_DEFAULT.get(username)
    return bool(u and d and _cocok(d, u["salt"], u["password_hash"]))


def ganti_password(ucol, username, lama, baru, *, minimum=6):
    u = ucol.find_one({"username": username})
    if not u or not _cocok(lama, u["salt"], u["password_hash"]):
        return False, "Password lama salah"
    return reset_password(ucol, username, baru, minimum=minimum)


def reset_password(ucol, username, baru, *, minimum=6):
    if err := _validasi_password(baru, minimum):
        return False, err
    salt = os.urandom(16)
    hasil = ucol.update_one({"username": username}, {"$set": {"salt": salt.hex(), "password_hash": _hash(baru, salt)}})
    if not hasil.matched_count:
        return False, "Pengguna tidak ditemukan"
    return True, "Password berhasil diubah"


def _admin_terakhir(ucol, username):
    u = ucol.find_one({"username": username})
    return bool(u and u["role"] == "admin" and ucol.count_documents({"role": "admin"}) <= 1)


def ubah_role(ucol, username, role):
    if role not in ROLES:
        return False, "Role tidak valid"
    if role != "admin" and _admin_terakhir(ucol, username):
        return False, "Tidak bisa: ini satu-satunya admin"
    ucol.update_one({"username": username}, {"$set": {"role": role}})
    return True, f"Role '{username}' diubah menjadi {role}"


def hapus_pengguna(ucol, username):
    if _admin_terakhir(ucol, username):
        return False, "Tidak bisa: ini satu-satunya admin"
    ucol.delete_one({"username": username})
    return True, f"Pengguna '{username}' dihapus"


def list_pengguna(ucol):
    return pd.DataFrame(list(ucol.find({}, {"_id": 0, "username": 1, "nama": 1, "role": 1, "dibuat": 1})))


# ------------------------------------------------------------ log aktivitas
def catat_log(lcol, username, aksi, detail=""):
    lcol.insert_one({"waktu": datetime.now(), "username": username, "aksi": aksi, "detail": detail})


def ambil_log(lcol, limit=300):
    return pd.DataFrame(list(lcol.find({}, {"_id": 0}).sort("waktu", -1).limit(limit)))
