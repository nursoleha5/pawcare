# 🐾 PawCare — Secure Containerized Application

Sistem penitipan dan perawatan hewan berbasis web yang dibangun dengan Flask,
dijalankan di dalam Docker container, dan dilengkapi kontrol keamanan dasar
(authentication, RBAC, least privilege, secret management, container security).

Tugas Akhir (UAS) mata kuliah **Cloud Computing**.

- Nama: Nur Soleha
- NIM: 241351044
- Kelas: Pagi C

---

## 1. Deskripsi Aplikasi

PawCare membantu pengelola tempat penitipan hewan mencatat data hewan, layanan,
dan penitipan, sekaligus memberi pemilik hewan akses baca terhadap status
hewan miliknya sendiri.

### Fitur utama

| Fitur | Keterangan |
|---|---|
| Dashboard | Statistik, grafik layanan, status penitipan, tren pendapatan, jadwal hari ini |
| Data Hewan | Tambah, lihat, ubah, hapus, cari, dan filter hewan |
| Layanan | Katalog layanan (Daycare, Boarding, Grooming, Perawatan Kesehatan, Paket Lengkap) dengan tarif per hari |
| Penitipan | Buat penitipan, estimasi biaya otomatis, ubah status, nota yang bisa dicetak |
| Panel Admin | Manajemen akun dan log aktivitas keamanan |

### Role

| Role | Hak akses |
|---|---|
| **ADMIN** | Mengelola semua data (hewan, layanan, penitipan, akun) dan melihat log |
| **USER** | Hanya melihat (read-only) hewan dan penitipan **miliknya sendiri**, serta katalog layanan |

---

## 2. Teknologi

- Python 3.13, Flask 3.1
- SQLite (database)
- Gunicorn (server produksi)
- Docker (image `python:3.13-slim`)

---

## 3. Struktur Project

```
PawCare/
├── app.py                # aplikasi Flask (route, auth, RBAC, CSRF, audit log)
├── Dockerfile            # instruksi pembuatan image (non-root, healthcheck)
├── requirements.txt      # dependency Python
├── .dockerignore         # file yang tidak ikut masuk ke image
├── .gitignore            # file yang tidak ikut masuk ke Git
├── .env.example          # contoh environment variable (tanpa nilai rahasia)
├── templates/            # halaman HTML (Jinja2)
├── static/               # CSS
└── screenshots/          # bukti pengujian dan screenshot aplikasi
```

---

## 4. Cara Menjalankan

### Prasyarat

- Docker Desktop sudah terpasang dan berjalan
- Git

### Langkah

**1. Clone repository**

```bash
git clone https://github.com/nursoleha5/pawcare.git
cd pawcare
```

**2. Buat file `.env` dari template**

```bash
cp .env.example .env          # Windows PowerShell: Copy-Item .env.example .env
```

Isi nilainya (tanpa tanda kutip dan tanpa spasi di sekitar `=`):

| Variabel | Fungsi |
|---|---|
| `SECRET_KEY` | Kunci untuk menandatangani sesi. Buat dengan `python -c "import secrets; print(secrets.token_hex(32))"` |
| `ADMIN_USERNAME` | Username akun admin |
| `ADMIN_PASSWORD` | Password akun admin (minimal 8 karakter, huruf dan angka) |
| `USER_USERNAME` | Username akun USER contoh |
| `USER_PASSWORD` | Password akun USER contoh |

> File `.env` berisi rahasia. **Jangan** di-commit ke Git. File ini sudah masuk
> `.gitignore` dan `.dockerignore`.

**3. Build image**

```bash
docker build -t pawcare:v2 .
```

**4. Jalankan container**

```bash
docker run -d -p 5000:5000 --name pawcare --restart unless-stopped \
  --env-file .env -v pawcare_data:/data \
  --cap-drop ALL --security-opt no-new-privileges pawcare:v2
```

(Di PowerShell, tulis perintah di atas dalam **satu baris**, tanpa tanda `\`.)

**5. Buka aplikasi**

Buka <http://localhost:5000> lalu login memakai akun dari file `.env`.

### Perintah berguna

```bash
docker ps                      # cek status container (harus healthy)
docker logs pawcare            # lihat log aplikasi
docker exec pawcare whoami     # harus menampilkan: app
docker stop pawcare            # hentikan container
docker start pawcare           # nyalakan lagi (data tetap ada di volume)
```

> Akun awal hanya dibuat saat database pertama kali dibuat. Untuk memulai dari
> nol: `docker rm -f pawcare` lalu `docker volume rm pawcare_data`.

---

## 5. Kontrol Keamanan yang Diterapkan

| Area | Implementasi |
|---|---|
| Authentication | Login dengan password ter-hash, sesi 30 menit, cookie `HttpOnly` dan `SameSite=Lax`, session di-reset saat login |
| Authorization (RBAC) | Role ADMIN dan USER, pengecekan di setiap route sensitif, respons **ACCESS DENIED** (403) |
| Least privilege | USER hanya mengakses data miliknya, aksi tulis hanya untuk ADMIN |
| Secret management | Semua secret dari environment variable, tidak ada credential di source code atau image |
| Brute force | Akun terkunci 10 menit setelah 5 kali login gagal |
| CSRF | Token pada semua form POST |
| Validasi input | Query berparameter (anti SQL injection), validasi tanggal, layanan, role, dan password |
| Monitoring | Audit log: login berhasil/gagal, akses ditolak, perubahan data (terlihat di Panel Admin) |
| Header HTTP | `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Cache-Control: no-store` |
| Container | Image minimal (`slim`), non-root user (`app`), `--cap-drop ALL`, `no-new-privileges`, `.dockerignore`, healthcheck, gunicorn (bukan server development), data di volume terpisah |

---

## 6. Hasil Pengujian Keamanan

| Test | Skenario | Hasil |
|---|---|---|
| 1 | Login dengan username dan password benar | Berhasil masuk dashboard |
| 2 | Login dengan password salah | Ditolak |
| 3 | USER membuka `/admin` | ACCESS DENIED |
| 4 | Mencari credential di source code dalam container | Tidak ditemukan |
| 5 | Cek user container | Berjalan sebagai `app` (bukan root) |

Bukti berupa screenshot tersedia di folder [`screenshots/`](screenshots/).

---

## 7. Keterbatasan dan Pengembangan Selanjutnya

- Cookie sesi belum memakai flag `Secure` karena aplikasi berjalan lewat HTTP di lokal. Untuk produksi diperlukan HTTPS.
- Belum ada Content Security Policy dan MFA.
- Database memakai SQLite, cocok untuk skala kecil; untuk skala besar disarankan PostgreSQL atau MySQL.
- Hasil Docker Scout menunjukkan temuan kerentanan pada paket image dasar; pembaruan image dasar secara berkala diperlukan.
