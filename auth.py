"""Autentikasi & otorisasi: password di-hash (PBKDF2-SHA256 + salt), role admin/user, log aktivitas."""
import hashlib
import hmac
import os
import re
from datetime import datetime

import pandas as pd

ITERASI = 200_000
ROLES = ["admin", "user"]
PASSWORD_DEFAULT = {"admin": "admin123", "user": "user123"}


# ------------------------------------------------------------ password
def _hash(password, salt: bytes):
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERASI).hex()


def _cocok(password, salt_hex, hash_hex):
    return hmac.compare_digest(_hash(password, bytes.fromhex(salt_hex)), hash_hex)


def _validasi_password(password):
    return None if len(password) >= 6 else "Password minimal 6 karakter"


# ------------------------------------------------------------ pengguna
def setup(ucol):
    """Index unik username + buat akun awal jika koleksi masih kosong."""
    ucol.create_index("username", unique=True)
    if ucol.count_documents({}) == 0:
        buat_pengguna(ucol, "admin", PASSWORD_DEFAULT["admin"], "admin", "Administrator")
        buat_pengguna(ucol, "user", PASSWORD_DEFAULT["user"], "user", "Petugas Sensus")


def buat_pengguna(ucol, username, password, role, nama):
    username = username.strip().lower()
    if not re.fullmatch(r"[a-z0-9_]{3,20}", username):
        return False, "Username 3-20 karakter: huruf kecil, angka, atau underscore"
    if err := _validasi_password(password):
        return False, err
    if role not in ROLES:
        return False, "Role tidak valid"
    if not nama.strip():
        return False, "Nama lengkap wajib diisi"
    if ucol.count_documents({"username": username}, limit=1):
        return False, "Username sudah dipakai"
    salt = os.urandom(16)
    ucol.insert_one({"username": username, "nama": nama.strip(), "role": role, "salt": salt.hex(),
                     "password_hash": _hash(password, salt), "dibuat": datetime.now()})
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


def ganti_password(ucol, username, lama, baru):
    u = ucol.find_one({"username": username})
    if not u or not _cocok(lama, u["salt"], u["password_hash"]):
        return False, "Password lama salah"
    if err := _validasi_password(baru):
        return False, err
    return reset_password(ucol, username, baru)


def reset_password(ucol, username, baru):
    if err := _validasi_password(baru):
        return False, err
    salt = os.urandom(16)
    ucol.update_one({"username": username}, {"$set": {"salt": salt.hex(), "password_hash": _hash(baru, salt)}})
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
