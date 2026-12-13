"""Generator data penduduk fiktif (500-1000 jiwa) berbasis rumah tangga/KK.

Jalankan:  python generate_data.py --jumlah 800 --reset
"""
import argparse
import random
from datetime import date, datetime
from math import log

from faker import Faker

from constants import *
from utils import hitung_umur, buat_nik

fake = Faker("id_ID")
KOTA_LAHIR = ["Bandung", "Jakarta", "Garut", "Cimahi", "Tasikmalaya", "Cirebon", "Bogor", "Semarang", "Surabaya", "Medan"]


def _tgl_lahir(umur, today):
    d = date(today.year - umur, random.randint(1, 12), random.randint(1, 28))
    if hitung_umur(d, today) < umur:
        d = d.replace(year=d.year - 1)
    return d


def _pendidikan(umur):
    if umur < 7:
        return PENDIDIKAN[0]
    if umur < 13:
        return "SD"
    if umur < 16:
        return "SMP"
    if umur < 19:
        return "SMA"
    w = [3, 20, 18, 34, 7, 16, 2]
    if umur >= 55:
        w = [10, 45, 15, 20, 3, 6, 1]
    return random.choices(PENDIDIKAN, w)[0]


def _pekerjaan(umur, pend, jk, menikah):
    if umur < 7:
        return "Belum/Tidak Bekerja"
    if umur < 19:
        return "Pelajar/Mahasiswa"
    if umur < 24 and random.random() < 0.35:
        return "Pelajar/Mahasiswa"
    if jk == "Perempuan" and menikah and random.random() < 0.45:
        return "Mengurus Rumah Tangga"
    if umur >= 60:
        return random.choices(["Pensiunan", "Petani", "Pedagang", "Belum/Tidak Bekerja"], [30, 20, 25, 25])[0]
    idx = IDX_PEND[pend]
    if idx >= 4:
        pool = [("Guru", 15), ("PNS", 20), ("Karyawan Swasta", 30), ("Tenaga Kesehatan", 10), ("Wiraswasta", 25)]
    elif idx == 3:
        pool = [("Karyawan Swasta", 28), ("Wiraswasta", 22), ("Pedagang", 15), ("Buruh", 12),
                ("Sopir/Ojek", 10), ("TNI/Polri", 5), ("Belum/Tidak Bekerja", 8)]
    else:
        pool = [("Buruh", 30), ("Petani", 15), ("Pedagang", 20), ("Sopir/Ojek", 15), ("Belum/Tidak Bekerja", 20)]
    return random.choices([p for p, _ in pool], [w for _, w in pool])[0]


def _penghasilan(pekerjaan):
    med = PEKERJAAN_INCOME[pekerjaan]
    return 0 if med == 0 else int(round(random.lognormvariate(log(med), 0.35), -4))


def _anggota_keluarga():
    """Susun komposisi anggota satu KK: (hubungan, jk, umur, status kawin)."""
    k_jk = "Laki-laki" if random.random() < 0.82 else "Perempuan"
    k_umur = random.randint(23, 72)
    k_status = random.choices(STATUS_KAWIN, [5, 82, 6, 7])[0]
    anggota = [("Kepala Keluarga", k_jk, k_umur, k_status)]
    ref = k_umur
    if k_status == "Kawin":
        s_jk = "Perempuan" if k_jk == "Laki-laki" else "Laki-laki"
        s_umur = min(90, max(20, k_umur + random.randint(-5, 6)))
        anggota.append(("Istri" if s_jk == "Perempuan" else "Suami", s_jk, s_umur, "Kawin"))
        ref = min(k_umur, s_umur)
    if k_status != "Belum Kawin":
        for _ in range(random.choices([0, 1, 2, 3, 4], [10, 25, 35, 22, 8])[0]):
            maks = min(ref - 20, 38)
            if maks < 0:
                break
            a = random.randint(0, maks)
            st = "Kawin" if a >= 22 and random.random() < 0.15 else "Belum Kawin"
            anggota.append(("Anak", random.choice(JK), a, st))
    if random.random() < 0.10:
        anggota.append(("Orang Tua", random.choice(JK), min(92, k_umur + random.randint(20, 28)),
                        random.choice(["Kawin", "Cerai Mati"])))
    return anggota


def _atribut_rumah(per_kapita, n_art):
    lvl = 0 if per_kapita < 1_000_000 else 1 if per_kapita < 2_500_000 else 2 if per_kapita < 4_500_000 else 3
    return {
        "status_rumah": random.choices(STATUS_RUMAH, [[25, 40, 35], [10, 35, 55], [3, 22, 75], [1, 10, 89]][lvl])[0],
        "daya_listrik": random.choices(DAYA_LISTRIK, [[60, 35, 5, 0, 0], [25, 55, 18, 2, 0],
                                                     [5, 40, 40, 14, 1], [0, 15, 40, 35, 10]][lvl])[0],
        "sumber_air": random.choices(SUMBER_AIR, [[25, 35, 30, 10], [8, 22, 35, 35],
                                                  [2, 10, 28, 60], [0, 4, 16, 80]][lvl])[0],
        "luas_rumah_m2": int(max(12, random.gauss(18 + 7 * n_art + per_kapita / 150_000, 6))),
    }


def _nik_unik(awalan, urutan_awal, nik_set):
    for pergeseran in range(9999):
        urutan = (urutan_awal - 1 + pergeseran) % 9999 + 1
        nik = f"{awalan}{urutan:04d}"
        if nik not in nik_set:
            nik_set.add(nik)
            return nik
    raise ValueError("Nomor urut NIK fiktif untuk wilayah dan tanggal lahir ini sudah habis.")


def _buat_kk(idx, today, nik_set):
    kec = random.choice(list(WILAYAH))
    wil = WILAYAH[kec]
    keluarga = fake.last_name()
    agama = random.choices(AGAMA, [88, 5, 3, 2, 1.5, 0.5])[0]
    lokasi = {
        "alamat": f"{fake.street_name()} No. {random.randint(1, 150)}",
        "rt": random.randint(1, 12), "rw": random.randint(1, 10),
        "kelurahan": random.choice(wil["kelurahan"]), "kecamatan": kec,
        "kota": KOTA, "provinsi": PROVINSI,
    }
    rows = []
    for hub, jk, umur, status in _anggota_keluarga():
        tgl = _tgl_lahir(umur, today)
        awalan = buat_nik(wil["kode"], tgl, jk, 1)[:-4]
        nik = _nik_unik(awalan, random.randint(1, 9999), nik_set)
        pend = _pendidikan(umur)
        pek = _pekerjaan(umur, pend, jk, status == "Kawin")
        depan = fake.first_name_male() if jk == "Laki-laki" else fake.first_name_female()
        rows.append({
            "nik": nik, "no_kk": f"{wil['kode']}{idx:010d}", "nama": f"{depan} {keluarga}",
            "jenis_kelamin": jk, "tempat_lahir": random.choice(KOTA_LAHIR),
            "tanggal_lahir": datetime.combine(tgl, datetime.min.time()),
            "agama": agama, "status_perkawinan": status, "hubungan_keluarga": hub,
            "pendidikan": pend, "pekerjaan": pek, "penghasilan_bulanan": _penghasilan(pek),
            "disabilitas": "Ya" if random.random() < 0.02 else "Tidak", **lokasi,
        })
    total = sum(r["penghasilan_bulanan"] for r in rows)
    rumah = _atribut_rumah(total / len(rows), len(rows))
    for r in rows:
        r.update(rumah)
        r["tanggal_sensus"] = datetime.combine(today, datetime.min.time())
    return rows


def _suntik_anomali(rows, today, nik_set):
    """Sisipkan beberapa data janggal agar fitur deteksi anomali AI punya bahan uji."""
    rnd = random.Random(7)
    umur = lambda r: hitung_umur(r["tanggal_lahir"], today)
    kandidat = [r for r in rows if umur(r) < 12]
    anak = rnd.sample(kandidat, min(len(kandidat), 4))
    for r in anak[:2]:
        r["status_perkawinan"] = "Kawin"
    for r in anak[2:]:
        r["pekerjaan"], r["penghasilan_bulanan"] = "PNS", 6_500_000
    kandidat = [r for r in rows if r["pekerjaan"] == "Belum/Tidak Bekerja" and umur(r) >= 20]
    for r in rnd.sample(kandidat, min(len(kandidat), 2)):
        r["penghasilan_bulanan"] = 25_000_000
    remaja = [r for r in rows if 14 <= umur(r) <= 18]
    if remaja:
        rnd.choice(remaja)["pendidikan"] = "S2/S3"
    dewasa = [r for r in rows if umur(r) >= 25]
    if not dewasa:
        return
    asli = rnd.choice(dewasa)
    dup = dict(asli)
    dup["nik"] = _nik_unik(asli["nik"][:-4], 9999, nik_set)
    rows.append(dup)
    salah = rnd.choice(dewasa)
    awalan_salah = salah["nik"][:6] + "00" + salah["nik"][8:12]
    salah["nik"] = _nik_unik(awalan_salah, int(salah["nik"][-4:]), nik_set)


def generate_penduduk(jumlah=800, seed=42):
    if jumlah < 1:
        raise ValueError("Jumlah penduduk harus positif.")
    random.seed(seed)
    Faker.seed(seed)
    today, rows, nik_set, idx = date.today(), [], set(), 1
    while len(rows) < jumlah:
        rows.extend(_buat_kk(idx, today, nik_set))
        idx += 1
    _suntik_anomali(rows, today, nik_set)
    return rows


if __name__ == "__main__":
    import database as db

    ap = argparse.ArgumentParser()
    ap.add_argument("--jumlah", type=int, default=800)
    ap.add_argument("--reset", action="store_true", help="hapus data lama dulu")
    a = ap.parse_args()
    if not db.MODE_DEMO:
        ap.error("Aktifkan SENSUS_DEMO=1 dan pilih database khusus demo.")
    if a.jumlah < 1:
        ap.error("Jumlah penduduk harus positif.")
    col = db.get_collection()
    db.setup_indexes(col)
    if not a.reset and (col.find_one({}, {"_id": 1}) or col.database.keluarga.find_one({}, {"_id": 1})):
        print("Database sudah berisi data. Tidak ada perubahan. Jalankan aplikasi untuk melanjutkan.")
        raise SystemExit(0)
    docs = generate_penduduk(a.jumlah)
    if a.reset:
        print(f"Cadangan demo: {db.ganti_data_demo(col, docs)}")
    else:
        db.insert_many(col, docs)
    print(f"Berhasil memasukkan {len(docs)} penduduk fiktif ke MongoDB ({db.DB_NAME}.{db.COLLECTION})")
