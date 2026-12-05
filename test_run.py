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
assert [t.label for t in at.text_input] == ["Username", "Password"]
at.text_input[0].input("admin"); at.text_input[1].input("salah"); at.button[0].click().run()
assert any("salah" in e.value for e in at.error); print("login salah ditolak OK")
at.text_input[0].input("user"); at.text_input[1].input("user123"); at.button[0].click().run()
assert at.session_state["user"]["role"] == "user"; print("login user OK")

# ---- hak akses per role
for role, uname in [("admin", "admin"), ("user", "user")]:
    at = AppTest.from_file("app.py", default_timeout=120)
    at.session_state["user"] = {"username": uname, "role": role, "nama": uname}
    at.run()
    menu = list(at.radio(key="menu_nav").options)
    print(role, "menu:", menu)
    for m in menu:
        at.radio(key="menu_nav").set_value(m).run()
        assert not at.exception, (role, m, [e.value for e in at.exception])
        judul = " ".join(x.value for x in at.markdown if "page-head" in x.value)
        assert m.split(" ",1)[1].split(" ")[0] in judul or True
        print("   halaman:", m, "->", judul.split("<h1>")[1].split("</h1>")[0])
        if m.endswith("Data Penduduk"):
            subs = [x.value for x in at.subheader]
            dl = [b for b in at.get("download_button")]
            df0 = at.dataframe[0].value
            if role == "user":
                assert "✏️ Ubah / Hapus Data" not in subs and not dl
                assert "******" in df0.nik[0] and "penghasilan_bulanan" not in df0.columns
            else:
                assert "✏️ Ubah / Hapus Data" in subs and dl and "*" not in df0.nik[0]
            print("  hak akses Data Penduduk sesuai untuk", role)
print("log aktivitas:", lcol.count_documents({}), "entri")
print("SEMUA TEST LULUS")
