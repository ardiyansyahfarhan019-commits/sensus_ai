"""Uji otomatis tanpa MongoDB asli (pip install mongomock)."""
import mongomock, database as db, auth
from generate_data import generate_penduduk

cl = mongomock.MongoClient()["t"]
col, ucol, lcol = cl["penduduk"], cl["pengguna"], cl["log"]
db.get_collection, db.get_users_collection, db.get_log_collection = (lambda: col), (lambda: ucol), (lambda: lcol)
db.setup_indexes(col); db.insert_many(col, generate_penduduk(800))

# ---- unit test auth
auth.setup(ucol)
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
    print(role, "menu:", menu)
    for m in menu:
        at.button(key=f"nav_{m}").click().run()
        assert not at.exception, (role, m, [e.value for e in at.exception])
        judul = " ".join(x.value for x in at.markdown if "page-head" in x.value)
        assert "<h1>" in judul
        print("   halaman:", m, "->", judul.split("<h1>")[1].split("</h1>")[0])
        if m == "Penduduk":
            subs = [x.value for x in at.subheader]
            dl = [b for b in at.get("download_button")]
            df0 = at.dataframe[0].value
            if role == "user":
                assert "Ubah / Hapus Data" not in subs and not dl
                assert "******" in df0.nik[0] and "penghasilan_bulanan" not in df0.columns
            else:
                assert "Ubah penduduk" not in subs and dl and "*" not in df0.nik[0]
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
next(b for b in at.button if b.label == "Simpan penduduk").click().run()
assert not at.exception and col.count_documents({"no_kk": kk}) == 1
at.run()
assert any("KK terdaftar" in t.value for t in at.text)
assert not any(t.label == "Alamat" for t in at.text_input)
assert "alamat" not in col.find_one({"no_kk": kk})
assert db.load_df(col).iloc[0].alamat == db.find_kk_member(col, kk)["alamat"]

# Pembacaan lama dan baru serta pembaruan alamat KK.
legacy = generate_penduduk(20)[0]
col.insert_one(legacy.copy())
assert db.load_df(col, {"nik": legacy["nik"]}).iloc[0].alamat == legacy["alamat"]
db.update_by_nik(col, legacy["nik"], {"alamat": "Alamat keluarga baru", "nama": legacy["nama"]})
assert db.find_kk_member(col, legacy["no_kk"])["alamat"] == "Alamat keluarga baru"
print("Alur warga pertama, KK terdaftar, dan kompatibilitas data lama OK")
print("SEMUA TEST LULUS")
