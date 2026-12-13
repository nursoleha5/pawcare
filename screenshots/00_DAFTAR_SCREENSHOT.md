# Daftar Screenshot PawCare

Setiap gambar memiliki **pita keterangan berwarna di bagian atas** (nomor, judul, BAB, dan versi aplikasi).
Warna pita: **hijau** = versi 2 (setelah hardening), **cokelat** = versi 1 (sebelum hardening),
**abu-abu biru** = persiapan, **abu-abu** = kendala build.

Nama file: `SSxx` = nomor screenshot wajib sesuai instruksi, `BABx_xx` = urutan di dalam BAB laporan.


## 01_Screenshot_Wajib_14

| File | Isi | Dipakai di | Versi |
|---|---|---|---|
| `SS01_BAB2_Source_Code_Aplikasi.png` | Screenshot 1 - Source code aplikasi (app.py) | BAB 2 Perancangan Aplikasi | VERSI 2 - SETELAH HARDENING |
| `SS02_BAB3_Dockerfile.png` | Screenshot 2 - Dockerfile (non-root, healthcheck, gunicorn) | BAB 3 Containerization | VERSI 2 - SETELAH HARDENING |
| `SS03_BAB3_Proses_Docker_Build.png` | Screenshot 3 - Proses docker build (pawcare:v2) | BAB 3 Containerization | VERSI 2 - SETELAH HARDENING |
| `SS04_BAB3_Hasil_Docker_Images.png` | Screenshot 4 - Hasil docker images | BAB 3 Containerization | VERSI 2 - SETELAH HARDENING |
| `SS05_BAB3_Hasil_Docker_Ps.png` | Screenshot 5 - Hasil docker ps (status healthy) | BAB 3 Containerization | VERSI 2 - SETELAH HARDENING |
| `SS06_BAB3_Aplikasi_Berjalan_Di_Browser.png` | Screenshot 6 - Aplikasi berjalan melalui browser (localhost:5000) | BAB 3 Containerization | VERSI 2 - SETELAH HARDENING |
| `SS07_BAB5_Halaman_Login.png` | Screenshot 7 - Halaman login | BAB 5 Security Hardening | VERSI 2 - SETELAH HARDENING |
| `SS08_BAB6_Login_Berhasil.png` | Screenshot 8 - Login berhasil (Pengujian 1) | BAB 6 Pengujian | VERSI 2 - SETELAH HARDENING |
| `SS09_BAB6_Login_Gagal.png` | Screenshot 9 - Login gagal, password salah (Pengujian 2) | BAB 6 Pengujian | VERSI 2 - SETELAH HARDENING |
| `SS10_BAB5_Authorization_RBAC.png` | Screenshot 10 - Authorization / RBAC (perbedaan hak akses ADMIN dan USER) | BAB 5 Security Hardening | VERSI 2 - SETELAH HARDENING |
| `SS11_BAB6_Akses_Ditolak.png` | Screenshot 11 - Akses ditolak: USER membuka /admin (Pengujian 3) | BAB 6 Pengujian | VERSI 2 - SETELAH HARDENING |
| `SS12a_BAB5_Security_Container_Non_Root.png` | Screenshot 12a - Security container: non-root dan tanpa secret di kode (Pengujian 4 dan 5) | BAB 5 Security Hardening | VERSI 2 - SETELAH HARDENING |
| `SS12b_BAB5_Security_Container_Docker_Run.png` | Screenshot 12b - Security container: docker run dengan cap-drop ALL, no-new-privileges, volume | BAB 5 Security Hardening | VERSI 2 - SETELAH HARDENING |
| `SS13_BAB4_Security_Assessment_Matrix.png` | Screenshot 13 - Security assessment matrix | BAB 4 Security Assessment | VERSI 2 - SETELAH HARDENING |
| `SS14_BAB6_Hasil_Security_Testing.png` | Screenshot 14 - Hasil security testing | BAB 6 Pengujian | VERSI 2 - SETELAH HARDENING |

## 02_BAB2_Perancangan_Aplikasi

| File | Isi | Dipakai di | Versi |
|---|---|---|---|
| `BAB2_01_Dashboard_Akun_User.png` | Dashboard akun USER (hanya melihat data miliknya) | BAB 2 Perancangan Aplikasi | VERSI 2 - SETELAH HARDENING |
| `BAB2_02_Dashboard_Awal_Tanpa_Login.png` | Dashboard versi awal (belum ada login) | BAB 2 Perancangan Aplikasi | VERSI 1 - SEBELUM HARDENING |
| `BAB2_03_Halaman_Penitipan_Akun_Admin.png` | Halaman Data Penitipan akun ADMIN | BAB 2 Perancangan Aplikasi | VERSI 2 - SETELAH HARDENING |
| `BAB2_04_Halaman_Penitipan_Akun_User.png` | Halaman Penitipan Saya akun USER | BAB 2 Perancangan Aplikasi | VERSI 2 - SETELAH HARDENING |

## 03_BAB3_Containerization

| File | Isi | Dipakai di | Versi |
|---|---|---|---|
| `BAB3_01_Cek_Versi_Tools_Dan_Hello_World.png` | Pengecekan versi Python, pip, Docker, Git dan docker run hello-world | BAB 3 Containerization | PERSIAPAN LINGKUNGAN |
| `BAB3_02_Membuat_Venv_Dan_Install_Flask.png` | Membuat virtual environment dan install Flask | BAB 3 Containerization | PERSIAPAN LINGKUNGAN |
| `BAB3_03_Struktur_Folder_Dan_Flask_Berjalan.png` | Membuat struktur folder dan menjalankan Flask pertama kali | BAB 3 Containerization | PERSIAPAN LINGKUNGAN |
| `BAB3_04_Membuat_Folder_Templates_Dan_Static.png` | Membuat folder templates dan static | BAB 3 Containerization | PERSIAPAN LINGKUNGAN |
| `BAB3_05_Kendala_Build_Image_Python313_Bagian1.png` | Kendala: build dengan python:3.13 terlalu lama (bagian 1) | BAB 3 Containerization | KENDALA PROSES BUILD |
| `BAB3_06_Kendala_Build_Image_Python313_Bagian2.png` | Kendala: DeadlineExceeded saat mengunduh image (bagian 2) | BAB 3 Containerization | KENDALA PROSES BUILD |
| `BAB3_07_Versi1_Dockerfile_Awal.png` | Dockerfile versi 1 (python:3.13-slim, masih root) | BAB 3 Containerization | VERSI 1 - SEBELUM HARDENING |
| `BAB3_08_Versi1_Docker_Build_Bagian1.png` | Proses docker build versi 1 (bagian 1) | BAB 3 Containerization | VERSI 1 - SEBELUM HARDENING |
| `BAB3_09_Versi1_Docker_Build_Bagian2.png` | Proses docker build versi 1 (bagian 2) | BAB 3 Containerization | VERSI 1 - SEBELUM HARDENING |
| `BAB3_10_Versi1_Hasil_Docker_Images.png` | Hasil docker images versi 1 | BAB 3 Containerization | VERSI 1 - SEBELUM HARDENING |
| `BAB3_11_Versi1_Docker_Run_Dan_Ps.png` | docker run dan docker ps versi 1 | BAB 3 Containerization | VERSI 1 - SEBELUM HARDENING |
| `BAB3_12_Versi1_Log_Container.png` | Log container versi 1 (development server) | BAB 3 Containerization | VERSI 1 - SEBELUM HARDENING |
| `BAB3_13_Mengganti_Nama_Container_Versi1.png` | Menghentikan dan mengganti nama container versi 1 menjadi pawcare-v1 | BAB 3 Containerization | PERSIAPAN LINGKUNGAN |
| `BAB3_14_Versi2_Docker_Build_Awal.png` | Proses docker build versi 2 (bagian awal) | BAB 3 Containerization | VERSI 2 - SETELAH HARDENING |
| `BAB3_15_Versi2_Log_Container_Gunicorn.png` | Log container versi 2 (gunicorn) | BAB 3 Containerization | VERSI 2 - SETELAH HARDENING |
| `BAB3_16_Versi2_Struktur_Folder_Project.png` | Struktur folder project versi 2 | BAB 3 Containerization | VERSI 2 - SETELAH HARDENING |
| `BAB3_17_Versi2_Isi_Requirements.png` | Isi requirements.txt versi 2 (Flask dan gunicorn) | BAB 3 Containerization | VERSI 2 - SETELAH HARDENING |

## 04_BAB4_Security_Assessment_Sebelum

| File | Isi | Dipakai di | Versi |
|---|---|---|---|
| `BAB4_01_Temuan_Secret_Hardcode_Di_Source_Code.png` | Temuan: secret_key ditulis langsung di app.py | BAB 4 Security Assessment | VERSI 1 - SEBELUM HARDENING |
| `BAB4_02_Temuan_Secret_Hardcode_Root_Debug.png` | Temuan: secret hard-coded, container berjalan sebagai root, debug aktif | BAB 4 Security Assessment | VERSI 1 - SEBELUM HARDENING |
| `BAB4_03_Temuan_Debug_Mode_Aktif.png` | Temuan: Debug mode on dan server development | BAB 4 Security Assessment | VERSI 1 - SEBELUM HARDENING |
| `BAB4_04_Temuan_Tanpa_Authentication.png` | Temuan: data terbuka tanpa login (jendela Incognito) | BAB 4 Security Assessment | VERSI 1 - SEBELUM HARDENING |
| `BAB4_05_Temuan_Tanpa_RBAC_Form_Admin_Terbuka.png` | Temuan: form admin terbuka untuk siapa saja | BAB 4 Security Assessment | VERSI 1 - SEBELUM HARDENING |
| `BAB4_06_Temuan_Akses_Tanpa_Login_Via_Curl.png` | Temuan: curl ke /pets tanpa login mendapat HTTP 200 | BAB 4 Security Assessment | VERSI 1 - SEBELUM HARDENING |

## 05_BAB5_Security_Hardening

| File | Isi | Dipakai di | Versi |
|---|---|---|---|
| `BAB5_01_Authentication_Diarahkan_Ke_Login.png` | Authentication: akses tanpa login diarahkan ke halaman login | BAB 5 Security Hardening | VERSI 2 - SETELAH HARDENING |
| `BAB5_02_Monitoring_Panel_Admin_Dan_Audit_Log.png` | Monitoring: Panel Admin dan log aktivitas | BAB 5 Security Hardening | VERSI 2 - SETELAH HARDENING |
| `BAB5_03_Least_Privilege_User_Ditolak_Data_Orang_Lain.png` | Least privilege: USER ditolak membuka data hewan milik user lain | BAB 5 Security Hardening | VERSI 2 - SETELAH HARDENING |

## 06_BAB6_Pengujian

| File | Isi | Dipakai di | Versi |
|---|---|---|---|
| `BAB6_01_Pengujian_CSRF_Tanpa_Token.png` | Pengujian tambahan: form tanpa token CSRF ditolak (HTTP 400) | BAB 6 Pengujian | VERSI 2 - SETELAH HARDENING |
| `BAB6_02_Pengujian_Header_Keamanan.png` | Pengujian tambahan: header keamanan HTTP | BAB 6 Pengujian | VERSI 2 - SETELAH HARDENING |
| `BAB6_03_Pengujian_Lockout_Pesan_Terkunci.png` | Pengujian tambahan: akun terkunci setelah 5 kali gagal | BAB 6 Pengujian | VERSI 2 - SETELAH HARDENING |
| `BAB6_04_Pengujian_Lockout_Log_Admin.png` | Pengujian tambahan: log login_failed dan login_locked | BAB 6 Pengujian | VERSI 2 - SETELAH HARDENING |
| `BAB6_05_Pengujian_Persistensi_Log.png` | Pengujian tambahan: log tetap ada setelah container dibuat ulang | BAB 6 Pengujian | VERSI 2 - SETELAH HARDENING |
| `BAB6_06_Pengujian_Persistensi_Data_Hewan.png` | Pengujian tambahan: data hewan tetap ada setelah container dibuat ulang | BAB 6 Pengujian | VERSI 2 - SETELAH HARDENING |
| `BAB6_07_Vulnerability_Scan_Docker_Scout.png` | Vulnerability scanning dengan Docker Scout (0 Critical, 9 High pada image dasar) | BAB 6 Pengujian | VERSI 2 - SETELAH HARDENING |
