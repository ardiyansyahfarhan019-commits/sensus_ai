"""Uji Windows lokal dengan mongod dan Streamlit asli, tanpa membuat URL publik."""
import os
from pathlib import Path
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

from streamlit.proto.BackMsg_pb2 import BackMsg
from streamlit.proto.ForwardMsg_pb2 import ForwardMsg
from websockets.sync.client import connect

import auth
import database as db
import jalankan as j


def layar(ws, alamat, isian=()):
    req = BackMsg()
    req.rerun_script.context_info.url = alamat
    for key, nilai in isian:
        widget = req.rerun_script.widget_states.widgets.add()
        widget.id = key
        if isinstance(nilai, bool):
            widget.trigger_value = nilai
        else:
            widget.string_value = nilai
    ws.send(req.SerializeToString())
    kontrol, tulisan = {}, []
    while True:
        msg = ForwardMsg.FromString(ws.recv(timeout=70))
        if msg.HasField("script_finished"):
            if msg.script_finished == ForwardMsg.FINISHED_EARLY_FOR_RERUN:
                continue
            assert msg.script_finished == ForwardMsg.FINISHED_SUCCESSFULLY
            return kontrol, tulisan
        if msg.HasField("delta"):
            d = msg.delta.new_element
            jenis = d.WhichOneof("type")
            assert jenis != "exception", d.exception.type
            if jenis in ("text_input", "button"):
                elemen = getattr(d, jenis)
                kontrol[elemen.label] = elemen.id
            if jenis in ("markdown", "alert"):
                tulisan.append(getattr(d, jenis).body)


def uji_web(env, user, sandi, publik, kode=None):
    port = j.port_bebas()
    with j.jalankan_web(env, port) as (proc, alamat):
        assert proc.poll() is None
        # Teruskan Host dan Origin yang sama seperti pada proksi HTTPS.
        host = "uji.ngrok.invalid" if publik else f"127.0.0.1:{port}"
        origin = ("https://" if publik else "http://") + host
        with socket.create_connection((j.HOST, port)) as sock, connect(
            f"ws://{host}/_stcore/stream", sock=sock, origin=origin, subprotocols=["streamlit"],
            max_size=8_000_000,
        ) as ws:
            kontrol, tulisan = layar(ws, origin)
            assert "Masuk" in kontrol, tulisan[-1:]
            isian = [
                (kontrol["Nama pengguna"], user), (kontrol["Kata sandi"], sandi), (kontrol["Masuk"], True),
            ]
            if kode:
                salah = str((int(kode)+1)%1000000).zfill(6)
                _, pesan = layar(ws, origin, isian + [(kontrol["Kode admin"], salah)])
                assert any("tidak sesuai" in s for s in pesan)
                isian.append((kontrol["Kode admin"], kode))
            kontrol, tulisan = layar(ws, origin, isian)
            assert "Keluar" in kontrol and "Penduduk" in kontrol, tulisan[-2:]
            assert ("Pemeriksaan data" in kontrol) == (user == "admin")
            print("WebSocket dan login OK", user, host)


def main():
    assert j.url_demo({"msg": "started tunnel", "url": "https://demo.ngrok.invalid"}) == "https://demo.ngrok.invalid"
    assert not j.url_demo({"msg": "started tunnel", "url": "https://demo.invalid/?token=contoh"})
    assert not j.url_demo({"msg": "error", "url": "https://demo.ngrok.invalid"})
    with socket.socket() as sibuk:
        sibuk.bind((j.HOST, 0))
        sibuk.listen()
        try:
            j.port_bebas(sibuk.getsockname()[1])
        except j.Gagal:
            print("Port terpakai ditolak OK")
        else:
            raise AssertionError("Port sedang dipakai")
    with TemporaryDirectory() as tempat:
        folder = Path(tempat)
        with j.mongo_demo(folder / "lokal") as (client, uri):
            basis = client.sensus_demo
            j.siapkan_demo(basis, False)
            jumlah = basis.penduduk.count_documents({})
            assert jumlah >= 800
            env = dict(os.environ, MONGO_URI=uri, DB_NAME=basis.name, SENSUS_DEMO="1", SENSUS_DEMO_PUBLIK="0")
            subprocess.run([sys.executable, "-B", "generate_data.py", "--jumlah", "800"], env=env, check=True)
            assert basis.penduduk.count_documents({}) == jumlah
            nik = basis.penduduk.find_one()["nik"]
            db.update_by_nik(basis.penduduk, nik, {"nama": "Uji Simpan"})
            uji_web(env, "admin", auth.PASSWORD_DEFAULT["admin"], False)
        with j.mongo_demo(folder / "lokal") as (client, uri):
            j.siapkan_demo(client.sensus_demo, False)
            col = client.sensus_demo.penduduk
            assert col.count_documents({}) == jumlah and col.find_one({"nik": nik})["nama"] == "Uji Simpan"
            print("Penyimpanan setelah restart OK")
            basis = client.sensus_uji_operasional
            sandi_awal = j.secrets.token_urlsafe(16)
            with patch.dict(os.environ, SENSUS_ADMIN_PASSWORD=sandi_awal):
                auth.setup(basis.pengguna)
            assert not basis.penduduk.find_one() and basis.pengguna.count_documents({}) == 1
            env.update(MONGO_URI=uri, DB_NAME=basis.name, SENSUS_DEMO="0")
            uji_web(env, "admin", sandi_awal, False)
            print("Login operasional pada database uji terpisah OK")
        with j.mongo_demo(folder / "publik") as (client, uri):
            basis = client.sensus_demo_ngrok
            sandi = j.siapkan_demo(basis, True)
            assert not basis.penduduk.find_one({"nama": "Uji Simpan"})
            assert len(sandi["admin"]) == 6 and len(sandi["user"]) >= 12
            try:
                j.siapkan_demo(basis, True)
            except j.Gagal:
                pass
            else:
                raise AssertionError("Database publik harus baru")
            env.update(MONGO_URI=uri, DB_NAME=basis.name, SENSUS_DEMO="1", SENSUS_DEMO_PUBLIK="1")
            uji_web(env, "user", sandi["user"], True)
            uji_web(env, "admin", "admin123", True, sandi["admin"])
    print("UJI STARTUP LULUS")


if __name__ == "__main__":
    main()
