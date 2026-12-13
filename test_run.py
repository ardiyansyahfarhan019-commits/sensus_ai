"""Uji otomatis tanpa MongoDB asli (pip install mongomock)."""
import mongomock, database as db, auth
from datetime import date
from unittest.mock import patch
from pymongo.errors import AutoReconnect
from generate_data import generate_penduduk

cl = mongomock.MongoClient()["t"]
col, ucol, lcol = cl["penduduk"], cl["pengguna"], cl["log"]
db.get_collection, db.get_users_collection, db.get_log_collection = (lambda: col), (lambda: ucol), (lambda: lcol)
db.MODE_DEMO = True
db.DEMO_PUBLIK = False
db.setup_indexes(col); db.insert_many(col, generate_penduduk(800))

# ---- unit test auth
auth.setup(ucol, demo=True)
assert auth.autentikasi(ucol, "admin", "admin123")["role"] == "admin"
assert auth.autentikasi(ucol, "user", "user123")["role"] == "user"
assert auth.autentikasi(ucol, "admin", "salah") is None and auth.autentikasi(ucol, "xx", "x") is None
assert "admin123" not in str(ucol.find_one({"username": "admin"}))      # password tidak disimpan polos
assert not auth.hapus_pengguna(ucol, "admin")[0]                         # admin terakhir terlindungi
assert not auth.ubah_role(ucol, "admin", "user")[0]
assert not auth.buat_pengguna(ucol, "admin", "abcdef", "user", "x")[0]   # username dobel
assert auth.buat_pengguna(ucol, "budi", "rahasia1", "user", "Budi")[0]
assert auth.ganti_password(ucol, "budi", "rahasia1", "baru1234")[0] and auth.autentikasi(ucol, "budi", "baru1234")
assert auth.hapus_pengguna(ucol, "budi")[0]
assert all(auth.izin_percobaan_login(ucol, "alamat_uji", maksimum=2) for _ in range(2))
assert not auth.izin_percobaan_login(ucol, "alamat_uji", maksimum=2)
for _ in range(8):
    assert auth.izin_percobaan_login(ucol, "sukses", "uji", maksimum=2)
    auth.login_berhasil(ucol, "sukses", "uji")
for n in (1, 2, 5, 20):
    assert len(generate_penduduk(n, seed=n)) >= n
print("unit test auth OK")

from streamlit.testing.v1 import AppTest
def app(): return AppTest.from_file("app.py", default_timeout=120).run()

# ---- alur login lewat form
at = app()
assert [t.label for t in at.text_input] == ["Nama pengguna", "Kata sandi"]
at.text_input[0].input("admin"); at.text_input[1].input("salah"); at.button[0].click().run()
assert any("salah" in e.value for e in at.error); print("login salah ditolak OK")
at.text_input[0].input("user"); at.text_input[1].input("user123"); at.button[0].click().run()
assert at.session_state["user"]["role"] == "user"; print("login user OK")

# ---- hak akses per role
for role, uname in [("admin", "admin"), ("user", "user")]:
    at = AppTest.from_file("app.py", default_timeout=120)
    at.session_state["user"] = {"username": uname, "role": role, "nama": uname}
    at.run()
    menu = [b.label for b in at.button if b.key and b.key.startswith("nav_")]
    if role == "admin":
        at.button(key="nav_Kelola data").click().run()
        at.pills(key="mode_kelola").set_value("Cari catatan").run()
        catatan = next(x for x in at.selectbox if x.label == "Pilih penduduk")
        catatan.set_value(col.find_one()["nik"]).run()
        sebelum = col.count_documents({})
        next(b for b in at.button if b.label == "Simulasi").click().run()
        assert any("Prediksi kelompok" in x.value for x in at.success)
        assert col.count_documents({}) == sebelum
        next(b for b in at.button if b.label == "Pengaturan").click().run()
        assert "Log aktivitas" in [t.label for t in at.tabs]
        target_demo = next(x for x in at.number_input if x.label == "Target jumlah penduduk fiktif")
        target_demo.set_value(2500).run()
        next(b for b in at.button if b.label == "Ganti data dengan data fiktif").click().run()
        assert not at.exception and any("2,500" in w.value for w in at.warning)
        next(b for b in at.button if b.key == "batal_reset_data").click().run()
        at.button(key="nav_Pemeriksaan data").click().run()
        next(b for b in at.button if b.label == "Tinjau").click().run()
        nik_tinjau = at.session_state["nik_tinjau"]
        next(x for x in at.selectbox if x.label == "Status tindak lanjut").select("Dikonfirmasi benar")
        next(x for x in at.text_area if x.label == "Catatan pemeriksa").input("Sudah dicek dengan catatan uji.")
        next(b for b in at.button if b.label == "Simpan tinjauan").click().run()
        assert not at.exception
        tinjauan = cl["tinjauan_temuan"].find_one({"_id": nik_tinjau})
        assert tinjauan["status"] == "Dikonfirmasi benar" and tinjauan["pemeriksa"] == "admin"
        col.update_one({"nik": nik_tinjau}, {"$set": {"nama": "Nama setelah tinjauan"}})
        at.run()
        assert any("sejak tinjauan terakhir" in x.value for x in at.info)
        at.button(key="nav_Pemeriksaan data").click().run()
        next(b for b in at.button if b.label == "Buka tinjauan").click().run()
        assert not at.exception and at.session_state["nik_tinjau"] == nik_tinjau
        at.button(key="nav_Kelola data").click().run()
        at.pills(key="mode_kelola").set_value("Detail KK").run()
        no_kk = col.find_one()["no_kk"]
        next(x for x in at.text_input if x.label == "Nomor kartu keluarga").input(no_kk).run()
        next(x for x in at.text_input if x.label == "Alamat keluarga").input("Alamat KK dari UI")
        next(b for b in at.button if b.label == "Simpan data keluarga").click().run()
        assert not at.exception and db.find_kk_member(col, no_kk)["alamat"] == "Alamat KK dari UI"
    print(role, "menu:", menu)
    for m in menu:
        at.button(key=f"nav_{m}").click().run()
        assert not at.exception, (role, m, [e.value for e in at.exception])
        judul = " ".join(x.value for x in at.markdown if "page-head" in x.value)
        assert "<h1>" in judul
        print("   halaman:", m, "->", judul.split("<h1>")[1].split("</h1>")[0])
        if m == "Ringkasan":
            kecamatan = db.daftar_kecamatan(col)[0]
            next(s for s in at.selectbox if s.label == "Kecamatan").select(kecamatan).run()
            assert not at.exception
            assert int(at.metric[0].value.replace(",", "")) == len(db.load_df(col).query("kecamatan == @kecamatan"))
            next(b for b in at.button if b.label == "Reset filter").click().run()
            assert not at.exception and int(at.metric[0].value.replace(",", "")) == col.count_documents({})
            assert at.metric[5].label == "Warga dengan temuan"
        if m == "Penduduk":
            subs = [x.value for x in at.subheader]
            dl = [b for b in at.get("download_button")]
            df0 = at.dataframe[0].value
            if role == "user":
                assert "Ubah / Hapus Data" not in subs and not dl
                assert "******" in df0.nik[0] and "penghasilan_bulanan" not in df0.columns
                assert "alamat" not in df0.columns and "tanggal_lahir" not in df0.columns
            else:
                assert "Ubah penduduk" not in subs and dl and "*" not in df0.nik[0]
            assert len(df0) == 50
            next(x for x in at.number_input if x.label == "Halaman").set_value(2).run()
            assert df0.nik[0] != at.dataframe[0].value.nik[0]
            if role == "admin":
                nomor = at.dataframe[0].value.no_kk[0]
                next(b for b in at.button if b.label == "Detail KK").click().run()
                assert not at.exception and at.text_input(key="detail_kk").value == nomor
                at.button(key="batal_kk").click().run()
                assert not at.exception
            print("  hak akses Data Penduduk sesuai untuk", role)
print("log aktivitas:", lcol.count_documents({}), "entri")
# Warga pertama dapat dicatat sebelum ada data analitik.
db.reset_penduduk(col)
at.button(key="nav_Penduduk").click().run()
assert at.info and not at.exception
at.button(key="nav_Kelola data").click().run()
kk = "3273000000000001"
next(t for t in at.text_input if t.label == "Nomor kartu keluarga").input(kk).run()
next(t for t in at.text_input if t.label == "Nama lengkap").input("Warga Uji")
next(t for t in at.text_input if t.label == "Tempat lahir").input("Bandung")
next(t for t in at.text_input if t.label == "Alamat").input("Jl. Uji")
next(t for t in at.date_input if t.label == "Tanggal lahir").set_value(date(1990, 1, 1))
next(b for b in at.button if b.label == "Simpan penduduk").click().run()
assert not at.exception and col.count_documents({"no_kk": kk}) == 1
next(b for b in at.button if b.label == "Tambah anggota KK ini").click().run()
assert any("KK terdaftar" in t.value for t in at.text)
assert not any(t.label == "Alamat" for t in at.text_input)
assert next(t for t in at.text_input if t.label == "Nama lengkap").value == ""
next(t for t in at.text_input if t.label == "Nama lengkap").input("Anggota Kedua")
next(t for t in at.text_input if t.label == "Tempat lahir").input("Bandung")
next(t for t in at.date_input if t.label == "Tanggal lahir").set_value(date(1992, 1, 1))
next(t for t in at.selectbox if t.label == "Hubungan dalam keluarga").select("Istri")
next(b for b in at.button if b.label == "Simpan penduduk").click().run()
assert not at.exception and col.count_documents({"no_kk": kk}) == 2
assert "alamat" not in col.find_one({"no_kk": kk})
assert db.load_df(col).iloc[0].alamat == db.find_kk_member(col, kk)["alamat"]

# Pembacaan lama dan baru serta pembaruan alamat KK.
legacy = generate_penduduk(20)[0]
col.insert_one(legacy.copy())
assert db.load_df(col, {"nik": legacy["nik"]}).iloc[0].alamat == legacy["alamat"]
db.update_by_nik(col, legacy["nik"], {"alamat": "Alamat keluarga baru", "nama": legacy["nama"]})
assert db.find_kk_member(col, legacy["no_kk"])["alamat"] == "Alamat keluarga baru"
assert db.ubah_keluarga(col, kk, {"alamat": "Alamat baru"})
assert set(db.load_df(col, {"no_kk": kk}).alamat) == {"Alamat baru"}

# Penyimpanan warga tetap terbaca bila penulisan atribut keluarga gagal.
doc = generate_penduduk(20, seed=100)[0]
with patch.object(db, "simpan_kk", side_effect=AutoReconnect("uji")):
    assert not db.insert_one(col, doc)
assert db.load_df(col, {"nik": doc["nik"]}).iloc[0].alamat == doc["alamat"]

# Cadangan demo dapat memulihkan dokumen saat pengisian baru gagal.
sebelum = list(col.find().sort("nik", 1))
with patch.object(db, "insert_many", side_effect=AutoReconnect("uji")):
    try:
        db.ganti_data_demo(col, generate_penduduk(20))
    except AutoReconnect:
        pass
    else:
        raise AssertionError("Penggantian demo seharusnya gagal")
assert list(col.find().sort("nik", 1)) == sebelum

# Perubahan role berlaku pada sesi yang sudah aktif.
at.session_state["user"] = {"username": "user", "role": "admin", "nama": "Petugas"}
at.run()
assert at.session_state["user"]["role"] == "user"
assert not any(b.key == "nav_Pemeriksaan data" for b in at.button)
with patch.object(auth, "pengguna_aktif", side_effect=AutoReconnect("uji")):
    at.run()
    assert not at.exception and any("MongoDB" in e.value for e in at.error)
next(b for b in at.button if b.label == "Coba lagi").click().run()
assert not at.exception and not at.error
next(b for b in at.button if b.label == "Keluar").click().run()
assert not at.exception and "user" not in at.session_state
db.reset_penduduk(col)
col.insert_one({"nik": "3273000000000002", "tanggal_lahir": "tidak valid", "no_kk": kk})
at.session_state["user"] = {"username": "admin", "role": "admin", "nama": "Admin"}
at.run()
assert not at.exception and at.metric[4].value == "1"
at.button(key="nav_Pemeriksaan data").click().run()
assert not at.exception
next(b for b in at.button if b.label == "Tinjau").click().run()
assert not at.exception
print("Reset, login berulang, gangguan MongoDB, logout dan data lama tidak lengkap OK")
print("Alur warga pertama, KK terdaftar, dan kompatibilitas data lama OK")
demo_besar = generate_penduduk(2500)
assert len({d["nik"] for d in demo_besar}) == len(demo_besar) >= 2500
print("SEMUA TEST LULUS")
