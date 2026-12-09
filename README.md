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

#### Endpoint API (DRF)

Dibangun menggunakan Django REST Framework (`RecommendationRequestViewSet`, `RecommendationRequestSerializer`, dan `RecommendationPlantsResponseSerializer`). Endpoint yang membutuhkan login menggunakan header `Authorization: Token <token>` (token didapat dari `/accounts/api/login/`).

**`GET /recommendation/api/options/`**
- Akses: semua pengguna
- Mengembalikan daftar pilihan form (`space_type`, `watering_frequency`, `experience_level`) dan filter (`sunlight_filters`, `difficulty_filters`) (`200`).

**`GET /recommendation/api/`**
- Akses: pengguna yang sudah login
- Query opsional: `?space_type=indoor|outdoor`
- Mengembalikan daftar riwayat permintaan rekomendasi milik pengguna (`200`).

**`POST /recommendation/api/`**
- Akses: pengguna yang sudah login
- Body: `{"location_name": "Depok", "space_type": "indoor|outdoor", "watering_frequency": "frequent|average|minimum", "experience_level": "beginner|intermediate|expert"}`
- Secara otomatis melakukan geocoding dan mengambil suhu/kelembapan terkini dari Open-Meteo (tetap tersimpan tanpa data cuaca jika API cuaca sedang tidak tersedia).
- Mengembalikan rekomendasi yang baru dibuat (`201`).

**`GET /recommendation/api/<uuid:id>/`**
- Akses: pemilik rekomendasi
- Mengembalikan detail satu permintaan rekomendasi (`200`).

**`PUT /recommendation/api/<uuid:id>/` & `PATCH /recommendation/api/<uuid:id>/`**
- Akses: pemilik rekomendasi
- Body: field preferensi yang ingin diperbarui (otomatis memperbarui koordinat dan data cuaca jika `location_name` diubah).
- Mengembalikan rekomendasi yang sudah diperbarui (`200`).

**`DELETE /recommendation/api/<uuid:id>/`**
- Akses: pemilik rekomendasi
- Menghapus riwayat rekomendasi (`204`, tanpa body).

**`GET /recommendation/api/<uuid:id>/plants/`**
- Akses: pemilik rekomendasi
- Query opsional: `?sunlight=full_sun|part_shade|shade` dan `?difficulty=low|medium|high`
- Response: `{"recommendation": {...}, "plants": [...], "lookup": {"enabled": true, "lookups_left": 2, "added": 0, "message": ""}}`
- Setiap item di `plants` memuat `id`, `detail_url`, `name`, `scientific_name`, `image_url`, `indoor`, `sunlight`, `watering`, `difficulty`, `score`, `match_percent`, dan `reasons` (dengan fallback otomatis ke Perenual API jika hasil lokal sedikit).

Isi respons rekomendasi: `id`, `user`, `location_name`, `city`, `latitude`, `longitude`, `space_type`, `space_type_display`, `watering_frequency`, `watering_frequency_display`, `watering_label`, `experience_level`, `experience_level_display`, `temperature`, `humidity`, `has_weather`, `created_at`, `updated_at`.

Status error:
- `400`: input tidak valid atau lokasi tidak ditemukan di geocoding Open-Meteo
- `401`: belum login atau token tidak valid
- `404`: rekomendasi tidak ditemukan atau milik pengguna lain

### 5. My Garden & Care Log

Memungkinkan pengguna mengelola tanaman yang dimiliki (termasuk pengelompokan ruangan/zona, pengingat penyiraman adaptif berbasis cuaca, dan penyiraman massal per zona) serta mencatat aktivitas perawatan lengkap dengan foto perkembangan (*Growth Journal*).

**PIC:** Kaysan Salman Ali Kusumah

#### Endpoint API (DRF)

Dibangun menggunakan Django REST Framework (`GardenPlantViewSet`, `GardenPlantSerializer`, `BulkWaterZoneSerializer`, `CareActivityViewSet`, `CareActivitySerializer`, dan `GrowthJournalAPIView`). Seluruh endpoint membutuhkan login dengan header `Authorization: Token <token>` (token didapat dari `/accounts/api/login/`).

##### My Garden (`/api/my-garden/`)

**`GET /api/my-garden/`**
- Akses: pengguna yang sudah login
- Query opsional: `?zone=living_room|balcony|bedroom|study_desk|terrace|outdoor|other`
- Mengembalikan daftar tanaman milik pengguna lengkap dengan status `watering_reminder` adaptif (`200`).

**`POST /api/my-garden/`**
- Akses: pengguna yang sudah login
- Body: `{"plant_id": "<plant_uuid>", "nickname": "...", "notes": "...", "watering_interval_days": 3, "is_outdoor": false, "zone": "living_room"}` (juga menerima alias `plant` selain `plant_id`; field selain `plant_id` bersifat opsional).
- Mengembalikan tanaman kebun yang baru ditambahkan (`201`) atau entri yang sudah ada jika tanaman tersebut sudah tersimpan (`200`).

**`GET /api/my-garden/<id>/`**
- Akses: pemilik tanaman
- Mengembalikan detail satu tanaman di kebun beserta `watering_reminder` (`200`).

**`PUT /api/my-garden/<id>/` & `PATCH /api/my-garden/<id>/`**
- Akses: pemilik tanaman
- Body: `nickname`, `notes`, `watering_interval_days` (1–60), `is_outdoor`, dan/atau `zone`.
- Mengembalikan data tanaman yang sudah diperbarui (`200`).

**`DELETE /api/my-garden/<id>/`**
- Akses: pemilik tanaman
- Menghapus tanaman dari My Garden (`204`, tanpa body).

**`GET /api/my-garden/reminders/`**
- Akses: pengguna yang sudah login
- Mengembalikan ringkasan cuaca kota pengguna (via Open-Meteo) dan daftar pengingat siram adaptif:
  `{"weather": {"city": "...", "temperature": 33.0, "humidity": 50} | null, "due_count": 1, "reminders": [...]}` (`200`).
- Status `watering_reminder`: `overdue`, `due_today`, `upcoming`, atau `weather_delayed`.

**`GET /api/my-garden/zones/`**
- Akses: pengguna yang sudah login
- Mengembalikan daftar pilihan zona ruangan beserta jumlah tanaman pengguna pada setiap zona:
  `{"total_plants": 3, "zones": [{"value": "living_room", "label": "Living Room", "count": 1}, ...]}` (`200`).

**`POST /api/my-garden/water-zone/`**
- Akses: pengguna yang sudah login
- Body: `{"zone": "balcony", "skip_already_watered_today": false}` (`skip_already_watered_today` opsional, default `false`).
- Mencatat aktivitas `watering` secara massal untuk seluruh tanaman milik pengguna di zona tersebut.
- Response: `{"zone": "balcony", "zone_display": "Balcony", "watered_count": 2, "activities": [...]}` (`201` jika ada yang disiram, `200` jika `watered_count` adalah `0`).

Isi respons `GardenPlant`: `id`, `plant_id`, `plant_name`, `scientific_name`, `image_url`, `nickname`, `notes`, `date_added`, `watering_interval_days`, `is_outdoor`, `zone`, `zone_display`, `watering_reminder` (`status`, `days_until_due`, `next_due_date`, `reason`).

##### Care Log & Growth Journal (`/api/care-logs/`)

**`GET /api/care-logs/`**
- Akses: pengguna yang sudah login
- Query opsional: `?garden_plant=<id>` (atau `?garden_plant_id=<id>`) dan `?activity_type=watering|fertilizing|pruning|repotting|pest_control|other`
- Mengembalikan daftar catatan perawatan milik pengguna (`200`).

**`POST /api/care-logs/`**
- Akses: pengguna yang sudah login
- Mendukung `application/json` (tanpa foto) maupun `multipart/form-data` (dengan upload foto opsional).
- Body/Form: `garden_plant` (atau `garden_plant_id`), `activity_type`, `activity_date` (ISO-8601), `notes` (opsional), dan `photo` (opsional, format `JPG`/`PNG`/`WEBP`, maksimal `5 MB`).
- Mengembalikan catatan perawatan yang baru dibuat (`201`).

**`GET /api/care-logs/<id>/`, `PATCH /api/care-logs/<id>/`, & `DELETE /api/care-logs/<id>/`**
- Akses: pemilik catatan
- Mengambil detail (`200`), memperbarui sebagian/seluruh field termasuk foto (`200`), atau menghapus catatan perawatan (`204`).

**`GET /api/care-logs/growth/<garden_plant_id>/`**
- Akses: pemilik tanaman
- Mengembalikan timeline foto perkembangan (*Before–After Growth Journal*) secara kronologis:
  `{"garden_plant_id": 1, "plant_name": "...", "first_photo": {...} | null, "latest_photo": {...} | null, "entries": [...]}` (`200`).

Isi respons `CareActivity`: `id`, `garden_plant`, `garden_plant_id`, `garden_plant_name`, `activity_type`, `activity_type_display`, `activity_date`, `notes`, `photo`, `photo_url`, `created_at`.

Status error:
- `400`: data tidak valid (zona tidak valid, `garden_plant` bukan milik user, format foto bukan JPG/PNG/WEBP, atau ukuran foto > 5 MB)
- `401`: belum login atau token tidak valid
- `404`: tanaman atau catatan perawatan tidak ditemukan / milik pengguna lain
- `405`: metode HTTP tidak diizinkan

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
