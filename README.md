# SensusAI

Aplikasi pembelajaran untuk mencatat penduduk dan keluarga, menampilkan ringkasan demografi, serta meninjau temuan dari pemeriksaan aturan dan analisis statistik.

## Jalankan demo di Windows

Klik dua kali salah satu peluncur di folder proyek. Biarkan jendela terminal terbuka selama aplikasi digunakan. Tekan **Ctrl+C** untuk menghentikan aplikasi beserta proses pendukungnya.

| Keperluan | Peluncur | Data dan akun |
|---|---|---|
| Belajar di komputer ini | **Demo_Lokal.bat** | Buka [SensusAI lokal](http://127.0.0.1:8501). Akun awal khusus lokal adalah `admin` / `admin123` dan `user` / `user123`. |
| Demo sementara lewat internet | **Demo_Ngrok.bat** | Admin memakai sandi awal yang sama dengan demo lokal ditambah kode admin enam digit dari terminal aktif. Terminal juga menampilkan sandi acak petugas dan URL HTTPS. Bagikan akun `user` kepada peserta melalui jalur terpisah. Simpan sandi admin untuk pengelola. |

Kedua peluncur menjalankan MongoDB pada port lokal tersendiri. Layanan Windows MongoDB tidak perlu aktif. Demo lokal menyimpan perubahan di `.sensusai/demo`. Database lama pada port 27017 tetap terpisah. Pengisian awal menargetkan 800 penduduk. Jumlah sebenarnya dapat sedikit lebih banyak karena keluarga dicatat utuh dan contoh anomali disertakan.

Demo ngrok selalu memakai database baru berisi data fiktif. Jangan masukkan data pribadi asli. Saat peluncur berhenti normal, folder sementara dibersihkan. Jika terminal ditutup paksa, folder tersebut mungkin tertinggal tetapi tidak dipakai ulang. Jangan membagikan tangkapan layar terminal atau menyimpan authtoken ngrok dalam proyek.

### Persiapan di komputer baru

Pasang Python 3.14 dan MongoDB Community Server. Untuk demo internet, siapkan juga ngrok dan konfigurasi akun di profil Windows. Jalankan perintah berikut satu kali dari PowerShell di folder proyek.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### Jika ada kendala

- **URL belum muncul** — Jalankan `ngrok config check` dan `ngrok diagnose` di PowerShell. Jika muncul [ERR_NGROK_8000](https://ngrok.com/docs/errors/err_ngrok_8000), periksa internet dan DNS. Setelah jaringan pulih, tekan Ctrl+C lalu buka **Demo_Ngrok.bat** lagi. Selama koneksi gagal, gunakan alamat lokal di terminal dengan kredensial demo ngrok sesi tersebut.
- **Port 8501 terpakai** — Mode ngrok memilih port kosong secara otomatis. Untuk demo lokal, tutup sesi sebelumnya atau jalankan `.\.venv\Scripts\python.exe -B -u jalankan.py --port 8502` dan ikuti alamat di terminal.
- **MongoDB tidak ditemukan** — Pastikan MongoDB Server terpasang. Peluncur mencari `mongod.exe` di PATH dan di `C:\Program Files\MongoDB\Server`.

### Menggunakan database yang sudah ada

Untuk data operasional, siapkan MongoDB sendiri, pilih database yang benar, lalu jalankan perintah berikut. Untuk database baru, atur `SENSUS_ADMIN_PASSWORD` minimal 12 karakter melalui pengelola rahasia. Mode ini hanya menerima akses lokal.

```powershell
$env:MONGO_URI = 'mongodb://127.0.0.1:27017'
$env:DB_NAME = 'sensus_db'
.\.venv\Scripts\python.exe -B -u jalankan.py --operasional
```

Untuk meneruskan demo lama di layanan MongoDB pada port 27017, gunakan perintah berikut. Generator melewati database yang sudah berisi data.

```powershell
$env:MONGO_URI = 'mongodb://127.0.0.1:27017'
$env:DB_NAME = 'sensus_demo'
$env:SENSUS_DEMO = '1'
.\.venv\Scripts\python.exe generate_data.py --jumlah 800
.\.venv\Scripts\python.exe -m streamlit run app.py --server.runOnSave true
```

Gunakan peluncur khusus demo ngrok untuk berbagi akses dari luar komputer. Mode lokal menolak permintaan dengan nama host publik.

## Alur dan hak akses

| Fitur | Petugas | Admin |
|---|---|---|
| Ringkasan wilayah dan analisis AI agregat | Ya | Ya |
| Register | Kolom terbatas, NIK dan nomor KK tersamarkan | Detail warga |
| Mencatat warga | Ya | Ya |
| Detail/edit KK dan koreksi warga | | Ya |
| Pemeriksaan data dan tindak lanjut | | Ya |
| Ekspor detail dan log aktivitas | | Ya |
| Penggantian data fiktif | | Mode demo |

Setelah menyimpan warga, gunakan **Tambah anggota KK ini** untuk membuka isian baru pada nomor KK yang sama. Admin dapat memilih **Detail KK** pada **Kelola data** untuk mengubah atribut rumah tangga sekaligus. Pada **Pemeriksaan data**, buka temuan dan simpan status tindak lanjut beserta alasan bila diperlukan. Catatan terakhir menjadi kedaluwarsa ketika isi warga yang relevan atau hasil pemeriksaannya berubah.

Filter wilayah pada **Ringkasan** berlaku untuk grafik, analisis, dan CSV agregat di halaman itu. Label kelompok K-Means relatif terhadap data pada cakupan aktif. Jumlah warga dengan temuan mengikuti filter wilayah dengan hasil pemeriksaan seluruh register. Isolation Forest memerlukan sedikitnya 50 warga dengan fitur lengkap. Pembaruan terakhir mengikuti waktu simpan terbaru pada data yang ditampilkan, atau tanggal sensus untuk catatan lama.

## Basis data dan akses

Koleksi utama adalah `penduduk`, `keluarga`, `pengguna`, `log_aktivitas`, `tinjauan_temuan`, dan `percobaan_login`. Gunakan basis data terpisah untuk demo dan kegiatan operasional. Untuk database operasional yang kosong, set `SENSUS_DEMO=0` dan isi variabel lingkungan `SENSUS_ADMIN_PASSWORD` melalui pengelola rahasia server. Kata sandi admin awal harus minimal 12 karakter. Untuk migrasi dari demo, ganti atau hapus akun bawaan sebelum memindahkan basis data. Nama basis data lama `sensus_live` dianggap demo untuk kompatibilitas, kecuali `SENSUS_DEMO=0` ditetapkan eksplisit.

Jalankan penggantian demo saat petugas lain sedang tidak mencatat data. Penggantian membuat koleksi `cadangan_<waktu>_*` dan mencoba memulihkan dari koleksi itu bila penulisan gagal. Identitas cadangan dicatat di log aktivitas setelah penggantian berhasil. Untuk penggunaan operasional, buat cadangan MongoDB terjadwal di penyimpanan terpisah dan uji pemulihannya di database kosong. Siapkan kebijakan akses, retensi cadangan, dan konfigurasi HTTPS sebelum membuka layanan ke pengguna.

## Pengujian

```powershell
.\.venv\Scripts\python.exe -m pip install mongomock==4.3.0
.\.venv\Scripts\python.exe -B test_run.py
.\.venv\Scripts\python.exe -B test_startup.py
```

`test_run.py` memakai Streamlit AppTest dan MongoDB tiruan. `test_startup.py` menjalankan MongoDB dan Streamlit asli pada port sementara, memeriksa penyimpanan setelah mulai ulang, serta menguji login melalui WebSocket dengan simulasi host ngrok. Pengujian ini tidak membuka URL publik.
