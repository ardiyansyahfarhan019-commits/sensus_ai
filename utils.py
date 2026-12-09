"""Fungsi bantu: umur, kelompok umur, pembuatan & validasi NIK."""
from datetime import date, datetime

BINS = list(range(0, 80, 5)) + [200]
LABEL_UMUR = [f"{a}-{a + 4}" for a in range(0, 75, 5)] + ["75+"]


def hitung_umur(tgl, today=None):
    today = today or date.today()
    if isinstance(tgl, datetime):
        tgl = tgl.date()
    return today.year - tgl.year - ((today.month, today.day) < (tgl.month, tgl.day))


def buat_nik(kode_wilayah, tgl, jk, seq):
    """NIK = 6 digit wilayah + DDMMYY (tanggal +40 untuk perempuan) + 4 digit urut."""
    dd = tgl.day + (40 if jk == "Perempuan" else 0)
    return f"{kode_wilayah}{dd:02d}{tgl.month:02d}{tgl.year % 100:02d}{seq:04d}"


def validasi_nik(nik, tgl, jk):
    """Kembalikan daftar masalah pada NIK (list kosong = valid)."""
    nik = str(nik)
    if not (nik.isascii() and nik.isdigit() and len(nik) == 16):
        return ["NIK bukan 16 digit angka"]
    masalah = []
    dd, mm, yy = int(nik[6:8]), int(nik[8:10]), int(nik[10:12])
    jk_nik = "Laki-laki"
    if dd > 40:
        dd -= 40
        jk_nik = "Perempuan"
    if jk_nik != jk:
        masalah.append("NIK tidak cocok dengan jenis kelamin")
    if (dd, mm, yy) != (tgl.day, tgl.month, tgl.year % 100):
        masalah.append("NIK tidak cocok dengan tanggal lahir")
    return masalah
