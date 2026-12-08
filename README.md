# GrowMatch

## Deskripsi Aplikasi

**GrowMatch** adalah aplikasi web bertema **Urban Farming & Biodiversity** yang membantu pengguna menemukan tanaman yang sesuai dengan kondisi lingkungan dan kemampuan perawatannya. Pengguna dapat memasukkan lokasi tempat tinggal, jenis ruang (indoor atau outdoor), frekuensi penyiraman yang dapat dilakukan, serta tingkat pengalaman dalam merawat tanaman.

Berdasarkan informasi tersebut, GrowMatch akan menganalisis kondisi pengguna dan memberikan **rekomendasi tanaman yang sesuai**, sehingga pengguna dapat memilih tanaman yang lebih sesuai dengan lingkungan dan kemampuan perawatannya.


## Anggota Kelompok

1. **2506609132 - Aisyah Zayyana Hanifah**
2. **2506657094 - Muhammad Nararya Ardhana**
3. **2506590920 - Deodatus Kevin Sihaloho**
4. **2506540670 - Kaysan Salman Ali Kusumah**
5. **2506611856 - Leow Vincent Vintizel**


## Daftar Modul Rencana

### 1. Homepage

Menjadi halaman utama GrowMatch yang memperkenalkan aplikasi, menjelaskan cara kerja GrowMatch, dan menyediakan akses ke fitur-fitur utama.

**PIC:** Leow Vincent Vintizel

### 2. Profile Page & Authentication

Mengelola akun dan profil pengguna, termasuk register, login, logout, serta pengelolaan informasi profil.

**PIC:** Muhammad Nararya Ardhana

#### Endpoint API

Endpoint yang membutuhkan login menggunakan header `Authorization: Token <token>` (token didapat dari `/accounts/api/login/`).

**`POST /accounts/api/register/`**
- Akses: semua pengguna
- Body: `{"username": "...", "password1": "...", "password2": "..."}`
- Menggunakan `UserCreationForm` untuk validasi registrasi.
- Response: `{"status": "success", "message": "Account created successfully.", "username": "..."}`
- Mengembalikan status `201` jika berhasil.

**`POST /accounts/api/login/`**
- Akses: semua pengguna
- Body: `{"username": "...", "password": "..."}`
- Response: `{"status": "success", "message": "Login successful.", "username": "...", "token": "..."}`
- Mengembalikan status `200` jika berhasil.
- Jika kredensial salah, mengembalikan error (`400`).

**`POST /accounts/api/logout/`**
- Akses: pengguna yang sudah login
- Menghapus token autentikasi pengguna (`200`).

**`GET /accounts/api/me/`**
- Akses: pengguna yang sudah login
- Mengembalikan informasi profil berupa `username`, `email`, `location`, dan `bio`.

**`PATCH /accounts/api/me/`**
- Akses: pengguna yang sudah login
- Body: `username`, `email`, `location`, dan/atau `bio` (semua field opsional).
- Mengembalikan informasi profil yang sudah diperbarui (`200`).

**`POST /accounts/api/change-password/`**
- Akses: pengguna yang sudah login
- Body: `{"old_password": "...", "new_password": "..."}`
- Memvalidasi password lama dan password baru.
- Menghapus token lama setelah password berhasil diubah (`200`).

Status error:
- `400`: data tidak valid, kredensial salah, atau validasi gagal.
- `400`: password lama salah atau password baru tidak memenuhi validasi.
- `401`: pengguna belum login atau token tidak valid.

### 3. Plant Catalog

Menyediakan katalog tanaman yang dapat dilihat detail tanaman beserta informasi perawatannya oleh pengguna.

**PIC:** Aisyah Zayyana Hanifah

#### AI Declaration

AI (ChatGPT) digunakan sebagai alat bantu dalam pengembangan modul **Plant Catalog**, terutama dalam proses debugging, implementasi fitur, membantu memahami error, dan memberikan saran perbaikan kode. Seluruh hasil yang digunakan telah ditinjau, diuji, dan disesuaikan kembali dengan kebutuhan aplikasi GrowMatch.

### 4. Plant Recommendation

Memberikan rekomendasi tanaman berdasarkan kondisi dan preferensi yang dimasukkan oleh pengguna, seperti lokasi tempat tinggal dan frekuensi penyiraman.

**PIC:** Deodatus Kevin Sihaloho

### 5. My Garden & Care Log

Memungkinkan pengguna mengelola tanaman yang dimiliki serta mencatat aktivitas perawatan seperti penyiraman, pemupukan, dan pemangkasan.

**PIC:** Kaysan Salman Ali Kusumah

### 6. Plant Review

Memungkinkan pengguna memberikan rating dan review terhadap tanaman serta melihat review dari pengguna lain.

**PIC:** Leow Vincent Vintizel

#### Endpoint API

Endpoint yang butuh login memakai header `Authorization: Token <token>` (token didapat dari `/accounts/api/login/`).

**`GET /reviews/api/plants/<plant_id>/`**
- Akses: semua pengguna
- Mengembalikan daftar review untuk satu tanaman

**`POST /reviews/api/plants/<plant_id>/`**
- Akses: pengguna yang sudah login
- Body: `{"rating": 1-5, "comment": "..."}` (`comment` opsional)
- Mengembalikan review yang baru dibuat (`201`)

**`PATCH /reviews/api/<review_id>/`**
- Akses: pemilik review
- Body: `rating` dan/atau `comment`
- Mengembalikan review yang sudah diubah (`200`)

**`DELETE /reviews/api/<review_id>/`**
- Akses: pemilik review
- Menghapus review (`204`, tanpa body)

Isi respons review: `id`, `plant`, `user`, `username`, `rating`, `comment`, `created_at`, `updated_at`.

Status error:
- `400`: data tidak valid
- `401`: belum login
- `403`: review milik pengguna lain
- `404`: tanaman atau review tidak ditemukan

#### AI Declaration
AI (ChatGPT) digunakan sebagai alat bantu dalam implementasi unit test pada bagian review. AI juga digunakan untuk membantu menerapkan interaktivitas AJAX pada bagian tersebut.

## Public API

### 1. Perenual API 

Perenual API digunakan untuk memperoleh data dan karakteristik tanaman yang digunakan dalam Plant Catalog dan sistem rekomendasi.

Dokumentasi: https://www.perenual.com/docs/api 

### 2. Open-Meteo Weather API 

Open-Meteo Weather API digunakan untuk memperoleh data kondisi lingkungan berdasarkan lokasi pengguna yang digunakan dalam proses rekomendasi.

Dokumentasi: https://open-meteo.com/en/docs 


## Peran Pengguna

- **Guest:** Dapat mengakses Homepage dan melihat katalog serta informasi tanaman yang bersifat publik.
- **User:** Dapat menggunakan fitur rekomendasi, mengelola My Garden & Care Log, memberikan review, dan mengelola profil.
- **Admin:** Dapat mengelola data tanaman dan akses admin portal.


## Link
Link Figma : https://www.figma.com/design/QhkjJXSy9hQMjMsmLPqnjj/GrowMatch?node-id=4004-3&t=QkT7KyLLpikKZoTs-1
Link Web  :https://muhammad-nararya51-growmatch.pws.cs.ui.ac.id/
