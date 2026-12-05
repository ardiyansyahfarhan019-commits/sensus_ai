"""Konstanta & master data yang dipakai seluruh aplikasi."""

JK = ["Laki-laki", "Perempuan"]
AGAMA = ["Islam", "Kristen", "Katolik", "Hindu", "Buddha", "Konghucu"]
STATUS_KAWIN = ["Belum Kawin", "Kawin", "Cerai Hidup", "Cerai Mati"]
HUBUNGAN = ["Kepala Keluarga", "Istri", "Suami", "Anak", "Orang Tua", "Famili Lain"]

# Urutan penting: index dipakai sebagai skor tingkat pendidikan (ordinal)
PENDIDIKAN = ["Tidak/Belum Sekolah", "SD", "SMP", "SMA", "Diploma", "S1", "S2/S3"]
IDX_PEND = {p: i for i, p in enumerate(PENDIDIKAN)}

# pekerjaan -> median penghasilan per bulan (rupiah), 0 = tidak berpenghasilan
PEKERJAAN_INCOME = {
    "Belum/Tidak Bekerja": 0,
    "Pelajar/Mahasiswa": 0,
    "Mengurus Rumah Tangga": 0,
    "Petani": 2_000_000,
    "Buruh": 2_800_000,
    "Sopir/Ojek": 3_000_000,
    "Pedagang": 3_500_000,
    "Pensiunan": 2_500_000,
    "Guru": 4_500_000,
    "Karyawan Swasta": 4_800_000,
    "Wiraswasta": 5_000_000,
    "TNI/Polri": 6_000_000,
    "PNS": 6_500_000,
    "Tenaga Kesehatan": 7_000_000,
}
PEKERJAAN = list(PEKERJAAN_INCOME.keys())

STATUS_RUMAH = ["Menumpang", "Kontrak/Sewa", "Milik Sendiri"]
SUMBER_AIR = ["Mata Air/Sungai", "Sumur Terlindungi", "Sumur Bor/Pompa", "Ledeng/PDAM"]
DAYA_LISTRIK = [450, 900, 1300, 2200, 3500]

PROVINSI = "Jawa Barat"
KOTA = "Kota Bandung"
WILAYAH = {
    "Coblong": {"kode": "327311", "kelurahan": ["Dago", "Lebak Gede", "Sekeloa", "Cipaganti"]},
    "Cicendo": {"kode": "327302", "kelurahan": ["Arjuna", "Pasirkaliki", "Husen Sastranegara"]},
    "Lengkong": {"kode": "327305", "kelurahan": ["Burangrang", "Malabar", "Turangga"]},
    "Antapani": {"kode": "327322", "kelurahan": ["Antapani Kidul", "Antapani Tengah", "Cisaranten Kulon"]},
}
