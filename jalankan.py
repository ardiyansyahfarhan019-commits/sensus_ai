"""Peluncur SensusAI Windows. Jalankan dengan Python dari .venv."""
import argparse
from contextlib import contextmanager, ExitStack
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
import threading
import time
import webbrowser
from urllib.request import build_opener, ProxyHandler

import pymongo
from pymongo.errors import AutoReconnect, PyMongoError

import auth
import database as db
from generate_data import generate_penduduk

ROOT = Path(__file__).resolve().parent
STATE = ROOT / ".sensusai"
HOST = "127.0.0.1"
HTTP = build_opener(ProxyHandler({}))


class Gagal(RuntimeError):
    """Pesan aman yang dapat ditampilkan tanpa menyertakan rahasia."""


def port_bebas(port=0):
    with socket.socket() as sock:
        try:
            sock.bind((HOST, port))
        except OSError as exc:
            raise Gagal(f"Port {port} sedang dipakai. Tutup peluncur lama atau pilih --port lain.") from exc
        return sock.getsockname()[1]


def cari_mongod():
    exe = shutil.which("mongod")
    if exe:
        return exe
    basis = Path(os.getenv("ProgramFiles", r"C:\Program Files")) / "MongoDB" / "Server"
    pilihan = sorted(basis.glob("*/bin/mongod.exe"),
                     key=lambda p: tuple(map(int, re.findall(r"\d+", p.parents[1].name))), reverse=True)
    if not pilihan:
        raise Gagal("MongoDB Server belum ditemukan. Pasang MongoDB Community Server atau tambahkan mongod ke PATH.")
    return str(pilihan[0])


def hentikan(proc):
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(8)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()


@contextmanager
def mongo_demo(folder):
    """Hanya mengelola proses mongod milik peluncur ini."""
    folder.mkdir(exist_ok=True, parents=True)
    port = port_bebas()
    uri = f"mongodb://{HOST}:{port}"
    proc = subprocess.Popen([
        cari_mongod(), "--bind_ip", HOST, "--port", str(port), "--dbpath", str(folder),
        "--logpath", str(folder / "mongo.log"), "--logappend", "--wiredTigerCacheSizeGB", "0.25",
    ], stdout=subprocess.DEVNULL)
    siap = False
    try:
        with pymongo.MongoClient(uri, serverSelectionTimeoutMS=1000, connectTimeoutMS=800) as client:
            try:
                for _ in range(30):
                    if proc.poll() is not None:
                        raise Gagal("MongoDB berhenti. Periksa apakah demo sudah terbuka dan ruang disk tersedia.")
                    try:
                        # Jangan menulis atau menghentikan server lain jika port baru saja diambil.
                        if client.admin.command("serverStatus")["pid"] != proc.pid:
                            raise Gagal("Port MongoDB berubah. Buka kembali peluncur.")
                        siap = True
                        break
                    except AutoReconnect:
                        time.sleep(0.2)
                if not siap:
                    raise Gagal("MongoDB demo belum siap. Periksa log MongoDB di folder demo.")
                yield client, uri
            finally:
                if siap and proc.poll() is None:
                    try:
                        client.admin.command("shutdown", force=True, timeoutSecs=3)
                    except PyMongoError:
                        pass  # Koneksi diputus oleh mongod saat shutdown.
                    try:
                        proc.wait(12)
                    except subprocess.TimeoutExpired:
                        pass
    finally:
        hentikan(proc)


def siapkan_demo(basis, publik):
    col = basis.penduduk
    db.setup_indexes(col)
    sandi = {}
    if publik:
        if basis.pengguna.find_one() or col.find_one() or basis.keluarga.find_one():
            raise Gagal("Demo ngrok memerlukan database baru yang kosong.")
        for nama, label in (("admin", "Administrator"), ("user", "Petugas Sensus")):
            sandi[nama] = f"{secrets.randbelow(1_000_000):06d}" if nama == "admin" else secrets.token_urlsafe(15)
            rahasia = auth.PASSWORD_DEFAULT["admin"] if nama == "admin" else sandi[nama]
            ok, pesan = auth.buat_pengguna(basis.pengguna, nama, rahasia, nama, label)
            if not ok:
                raise Gagal(pesan)
            if nama == "admin":
                salt = secrets.token_bytes(16)
                basis.meta.insert_one({"_id": "kode_admin", "salt": salt.hex(),
                                       "hash": auth._hash(sandi[nama], salt)})
    auth.setup(basis.pengguna, demo=True, publik=publik)
    # Jangan isi ulang setelah pengguna sengaja mengosongkan register.
    if not basis.meta.find_one({"_id": "inisialisasi"}):
        if not col.find_one() and not basis.keluarga.find_one():
            db.insert_many(col, generate_penduduk(800))
        basis.meta.insert_one({"_id": "inisialisasi"})
    print(f"MongoDB siap. {col.count_documents({})} penduduk demo.")
    return sandi


@contextmanager
def jalankan_web(env, port):
    alamat = f"http://{HOST}:{port}"
    proc = subprocess.Popen([
        sys.executable, "-B", "-m", "streamlit", "run", "app.py",
        "--server.address", HOST, "--server.port", str(port), "--server.headless", "true",
        "--server.fileWatcherType", "none", "--server.enableCORS", "true",
        "--server.enableXsrfProtection", "true", "--server.baseUrlPath=",
    ], cwd=ROOT, env=env, stdout=subprocess.DEVNULL)
    try:
        for _ in range(90):
            if proc.poll() is not None:
                raise Gagal("Streamlit berhenti. Periksa port dan paket di .venv.")
            try:
                with HTTP.open(alamat + "/_stcore/health", timeout=1) as res:
                    if res.read().strip() == b"ok":
                        break
            except OSError:
                pass
            time.sleep(0.4)
        else:
            raise Gagal("Streamlit belum merespons. Coba jalankan kembali.")
        yield proc, alamat
    finally:
        hentikan(proc)


def argumen_ngrok():
    exe = shutil.which("ngrok")
    if not exe:
        raise Gagal("ngrok tidak ditemukan. Pasang ngrok untuk Windows dan periksa PATH.")
    # Profil Windows dapat berbeda dari LOCALAPPDATA saat dijalankan lewat IDE.
    kandidat = [Path.home() / "AppData/Local/ngrok/ngrok.yml", Path.home() / ".ngrok2/ngrok.yml"]
    if os.getenv("LOCALAPPDATA"):
        kandidat.insert(0, Path(os.environ["LOCALAPPDATA"]) / "ngrok/ngrok.yml")
    cfg = next((f for f in kandidat if f.is_file()), None)
    opsi = ["--config", str(cfg)] if cfg else []
    if not os.getenv("NGROK_AUTHTOKEN"):
        cek = subprocess.run([exe, "config", "check", *opsi], stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, timeout=20)
        if cek.returncode:
            raise Gagal("Konfigurasi ngrok belum valid. Periksa 'ngrok config check' pada terminal Windows.")
    return exe, opsi


def url_demo(event):
    """Kembalikan hanya URL HTTPS yang dilaporkan agen untuk tunnel baru."""
    if isinstance(event, dict) and event.get("msg") in {"started tunnel", "started endpoint"}:
        url = event.get("url")
        if isinstance(url, str) and re.fullmatch(r"https://[a-zA-Z0-9.-]+/?", url):
            return url
    return ""


@contextmanager
def buka_ngrok(alamat):
    exe, opsi = argumen_ngrok()
    proc = subprocess.Popen([exe, "http", alamat, *opsi, "--inspect=false", "--log=stdout",
                             "--log-format=json"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, encoding="utf-8", errors="replace")
    selesai = threading.Event()
    status = {"url": "", "error": ""}

    def baca_status():
        # Hanya URL dan kode galat yang boleh keluar dari log agen.
        for baris in proc.stdout:
            kode = re.search(r"ERR_NGROK_\d+", baris)
            if kode:
                status["error"] = kode.group()
            elif "no such host" in baris.lower() or "lookup " in baris.lower():
                status["error"] = "DNS"
            try:
                event = json.loads(baris)
            except ValueError:
                continue
            if url := url_demo(event):
                status["url"] = url
                selesai.set()
        selesai.set()

    pembaca = threading.Thread(target=baca_status, daemon=True)
    pembaca.start()
    try:
        selesai.wait(30)
        if not status["url"] or proc.poll() is not None:
            kode = status["error"] or "koneksi gagal"
            raise Gagal(f"ngrok belum tersambung ({kode}). Periksa internet dan DNS dengan 'ngrok diagnose'.")
        yield proc, status["url"]
    finally:
        hentikan(proc)
        pembaca.join(3)
        proc.stdout.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--ngrok", action="store_true", help="Demo sementara dengan data baru dan sandi acak")
    mode.add_argument("--operasional", action="store_true", help="MongoDB yang sudah ada, hanya akses lokal")
    parser.add_argument("--port", type=int)
    parser.add_argument("--browser", action="store_true", help="Buka halaman lokal saat server siap")
    args = parser.parse_args()
    if args.port is not None and not 1 <= args.port <= 65535:
        parser.error("Port harus antara 1 dan 65535.")
    try:
        port = port_bebas(args.port or 8501)
    except Gagal:
        if args.port or not args.ngrok:
            raise
        port = port_bebas()
        print(f"Port 8501 terpakai. Demo ngrok memakai port {port} sendiri.")
    env = os.environ.copy()
    env.pop("NGROK_AUTHTOKEN", None)
    env["SENSUS_DEMO_PUBLIK"] = "1" if args.ngrok else "0"
    tunnel = None
    with ExitStack() as stack:
        if args.operasional:
            env["SENSUS_DEMO"] = "0"
            if db.DB_NAME in {"sensus_demo", "sensus_demo_ngrok"}:
                raise Gagal("Pilih DB_NAME operasional yang terpisah dari demo.")
            basis = db.get_database()
            db.setup_indexes(basis.penduduk)
            auth.setup(basis.pengguna)
            print("MongoDB operasional siap.")
        else:
            STATE.mkdir(exist_ok=True)
            folder = STATE / "demo"
            nama_db = "sensus_demo"
            if args.ngrok:
                folder = Path(stack.enter_context(TemporaryDirectory(dir=STATE, prefix="ngrok-")))
                nama_db = "sensus_demo_ngrok"
            print("Menyiapkan MongoDB dan data demo ...")
            client, uri = stack.enter_context(mongo_demo(folder))
            env.pop("SENSUS_ADMIN_PASSWORD", None)
            env.update(SENSUS_DEMO="1", MONGO_URI=uri, DB_NAME=nama_db)
            sandi = siapkan_demo(client[nama_db], args.ngrok)
        print("Menjalankan Streamlit ...")
        web, alamat = stack.enter_context(jalankan_web(env, port))
        print(f"Buka SensusAI di {alamat}")
        if args.browser:
            try:
                terbuka = webbrowser.open_new_tab(alamat)
            except (OSError, webbrowser.Error):
                terbuka = False
            if not terbuka:
                print(f"Salin alamat ini ke browser: {alamat}")
        if args.ngrok:
            print("Demo sementara. Gunakan data fiktif. Bagikan hanya akun user kepada peserta.")
            print(f"  Kode admin (6 digit) = {sandi['admin']}")
            print(f"  Kata sandi user = {sandi['user']}")
            print("Menyambungkan ngrok ...")
            try:
                tunnel, url = stack.enter_context(buka_ngrok(alamat))
                print(f"URL demo ngrok: {url}")
            except (Gagal, OSError, subprocess.TimeoutExpired) as exc:
                print(str(exc) if isinstance(exc, Gagal) else "Agen ngrok gagal dimulai.")
                print("Demo sementara tetap dapat dipakai di alamat lokal.")
        elif not args.operasional:
            print("Demo lokal. Akun awal ada di README.md. Perubahan disimpan di komputer ini.")
        print("Biarkan jendela ini terbuka. Tekan Ctrl+C untuk berhenti.")
        while web.poll() is None:
            if tunnel and tunnel.poll() is not None:
                print("Agen ngrok berhenti. Alamat lokal masih dapat digunakan.")
                tunnel = None
            time.sleep(1)
        raise Gagal("Streamlit telah berhenti.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nSensusAI dihentikan.")
    except Gagal as exc:
        sys.exit(str(exc))
    except (PyMongoError, ValueError):
        sys.exit("Periksa MongoDB, MONGO_URI, DB_NAME dan sandi awal admin untuk database operasional baru.")
    except OSError as exc:
        sys.exit(f"Gagal menjalankan layanan ({type(exc).__name__}). Periksa izin folder, port dan instalasi.")
