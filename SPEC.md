# Spesifikasi Aplikasi — Asisten Pembersihan Data

> **Kelompok 04** — Praktikum Vibe Coding dan Prompt Engineering (Topik 3: Asisten Pembersihan Data)  
> **Status:** Draf v1 (disusun sebelum penulisan kode dimulai)

---

## 1. Tujuan Aplikasi

Aplikasi **Asisten Pembersihan Data** bertujuan membantu pengguna memeriksa kualitas dataset tabular (CSV atau Excel), memilih dan menerapkan langkah pembersihan data per kolom, meninjau hasil sebelum–sesudah setiap langkah, membandingkan kualitas data sebelum dan sesudah pembersihan, lalu mengunduh data bersih dalam format CSV tanpa perlu menulis kode. Aplikasi ini dirancang untuk memangkas waktu yang umumnya habis pada tahap pembersihan data sebelum analisis.

---

## 2. Pengguna Sasaran

- Mahasiswa, analis data pemula, atau pengguna umum yang perlu memeriksa kualitas dan membersihkan dataset tabular (CSV/Excel) sebelum analisis tanpa menulis skrip pemrograman.
- Pengguna yang bekerja dengan dataset lokal maupun data bergaya Indonesia yang kerap memiliki masalah encoding (`utf-8`/`latin-1`), pemisah titik koma (`;`), desimal koma (`,`), kolom bertipe campuran, dan format tanggal tidak seragam.

---

## 3. Fitur Wajib (F1–F6) dan Fitur Opsional

### Fitur Wajib (F1–F6)

| Kode | Fitur Wajib |
|---|---|
| **F1** | Unggah file CSV atau Excel (`.xlsx`) dan tampilkan pratinjau data (termasuk penanganan encoding, delimiter, dan opsi desimal koma). |
| **F2** | Laporan kualitas data per kolom: tipe data (`dtype`), jumlah dan persentase nilai kosong, jumlah nilai unik, statistik dasar (`mean`, `median`, `std`, `min`, `max` untuk kolom numerik), serta jumlah baris duplikat. |
| **F3** | Deteksi outlier pada kolom numerik menggunakan metode **IQR** atau **z-score**. |
| **F4** | Aksi pembersihan data (minimal 3 dari daftar, ditargetkan kelima aksi sesuai prioritas urutan: imputasi → hapus duplikat → tangani outlier → standarisasi teks → konversi tipe):<br>1. Imputasi nilai kosong (`mean`, `median`, `mode`, atau `drop` baris).<br>2. Hapus duplikat (seluruh kolom atau subset kolom).<br>3. Tangani outlier (`remove` baris atau `cap`/capping ke batas bawah/atas).<br>4. Standarisasi teks (huruf kecil, hapus spasi awal/akhir dan spasi berlebih).<br>5. Konversi tipe data (`int`, `float`, `datetime`, `str`) beserta pelaporan jumlah nilai yang gagal dikonversi. |
| **F5** | Pratinjau sebelum–sesudah setiap aksi serta log langkah pembersihan yang sudah diterapkan. |
| **F6** | Unduh data bersih dalam format CSV; data asli tidak boleh ikut berubah. |

### Fitur Opsional (Nilai Tambah, sesuai Prioritas Ruang Lingkup)

- **Prioritas 1:**
  - Tombol **undo** untuk membatalkan langkah pembersihan terakhir.
  - **Ekspor skrip pandas** yang mereproduksi seluruh langkah pembersihan yang telah diterapkan.
- **Prioritas 2:**
  - **Deteksi format tanggal** yang tidak seragam.
- **Prioritas 3 (hanya jika waktu cukup):**
  - **Saran pembersihan otomatis dari LLM** berdasarkan ringkasan laporan kualitas data.
  - **Deployment online** (Streamlit Community Cloud / Hugging Face Spaces).

---

## 4. Alur Pengguna

1. **Unggah file & pratinjau (F1):** Pengguna mengunggah file CSV atau Excel (`.xlsx`), menyesuaikan opsi pembacaan bila diperlukan (delimiter dan pemisah desimal koma), lalu melihat pratinjau data. Sistem menyimpan data awal pada `df_original` dan menyiapkan salinan kerja `df_current`.
2. **Tinjau laporan kualitas & outlier (F2, F3):** Pengguna memeriksa laporan kualitas per kolom, jumlah baris duplikat, serta menjalankan deteksi outlier (IQR atau z-score) pada kolom numerik untuk melihat jumlah outlier dan batas bawah/atasnya.
3. **Pilih & terapkan aksi pembersihan per kolom (F4):** Pengguna memilih kolom target, jenis aksi pembersihan, serta parameternya, lalu menerapkan aksi ke `df_current`.
4. **Periksa pratinjau sebelum–sesudah & log langkah (F5):** Sistem menampilkan pratinjau data sebelum dan sesudah aksi dijalankan, serta menambahkan catatan langkah ke `history` (pengguna dapat mengulangi langkah 3–4 atau membatalkan langkah terakhir jika fitur opsional *undo* aktif).
5. **Bandingkan laporan & unduh data bersih (AC2, F6):** Pengguna membandingkan laporan kualitas awal (`df_original`) dengan kondisi setelah pembersihan (`df_current`), kemudian mengunduh hasilnya dalam format CSV (dan opsional mengekspor skrip pandas), sementara data asli tetap tidak berubah.

---

## 5. Struktur Data

### 5.1 `df_original` (`pd.DataFrame`)
- DataFrame hasil pembacaan file unggahan awal yang disimpan sekali di `st.session_state`.
- Bersifat **tidak boleh diubah (*immutable* secara konvensi)** dan tidak pernah dioper langsung ke fungsi pembersihan.
- Digunakan sebagai acuan laporan kualitas awal dan bukti bahwa data asli tetap utuh.

### 5.2 `df_current` (`pd.DataFrame`)
- Salinan kerja awal dari `df_original.copy()` yang disimpan di `st.session_state`.
- Diperbarui menjadi DataFrame baru setiap kali aksi pembersihan berhasil diterapkan atau dibatalkan melalui `History`.

### 5.3 `History` dan `Step` (`src/history.py`)
- **`Step`** merepresentasikan satu langkah pembersihan yang diterapkan dengan atribut:
  - `action: str` — nama aksi (`"impute"`, `"drop_duplicates"`, `"handle_outliers"`, `"standardize_text"`, `"convert_type"`).
  - `column: str | list[str] | None` — kolom target aksi (atau daftar kolom untuk `subset`, `None` jika berlaku untuk seluruh kolom).
  - `params: dict` — parameter aksi yang digunakan (misalnya `{"strategy": "median"}`, `{"lower": 0.0, "upper": 100.0, "action": "cap"}`, `{"target": "float"}`).
  - `rows_before: int` — jumlah baris sebelum aksi diterapkan.
  - `rows_after: int` — jumlah baris sesudah aksi diterapkan.
  - `timestamp: str` — waktu penerapan aksi.
- **`History`** mengelola urutan objek `Step` beserta riwayat state/snapshot DataFrame untuk mendukung penerapan langkah (`apply`), pembatalan (`undo`), tampilan log terstruktur (`to_log`), dan pembuatan skrip reproduksi (`to_pandas_script`).

### 5.4 Laporan Kualitas & Perbandingan (`src/profiler.py`, `src/compare.py`)
- **Laporan kualitas per kolom** berbentuk `pd.DataFrame` dengan skema kolom tetap:
  - `kolom`, `dtype`, `n_missing`, `pct_missing`, `n_unique`, `mean`, `median`, `std`, `min`, `max`.
  - Untuk kolom non-numerik, kolom statistik numerik (`mean`, `median`, `std`, `min`, `max`) diisi nilai kosong (`NaN`/`None`), bukan error.
- **Ringkasan duplikat** berupa bilangan bulat (`int`) jumlah baris duplikat pada dataset.
- **Hasil deteksi outlier** berupa mask boolean (`pd.Series[bool]`) sepanjang baris DataFrame beserta nilai batas bawah (`lower`) dan batas atas (`upper`).
- **Laporan perbandingan sebelum–sesudah** berbentuk `pd.DataFrame` selisih metrik per kolom (`n_missing`, `pct_missing`, `n_unique`, serta perubahan jumlah baris/duplikat) antara laporan awal dan laporan terkini.

---

## 6. Kontrak Fungsi per Modul

Seluruh modul di dalam `src/` bersifat independen terhadap antarmuka (tidak mengimpor `streamlit`) dan saling berinteraksi berdasarkan kontrak berikut.

| Modul | Fungsi | Parameter | Kembalian | Error |
|---|---|---|---|---|
| `src/loader.py` | `load_file` | `file`, `filename: str`, `sep: str \| None = None`, `decimal: str \| None = None`, `encoding: str \| None = None` | `pd.DataFrame` | `LoadError` dengan pesan jelas jika ekstensi tidak didukung, file kosong/rusak, atau gagal membaca encoding |
| `src/profiler.py` | `profile_columns` | `df: pd.DataFrame` | `pd.DataFrame` (`kolom`, `dtype`, `n_missing`, `pct_missing`, `n_unique`, `mean`, `median`, `std`, `min`, `max`) | `ValueError` jika input bukan `pd.DataFrame` atau DataFrame tidak memiliki kolom |
| `src/profiler.py` | `count_duplicates` | `df: pd.DataFrame` | `int` (jumlah baris duplikat) | `ValueError` jika input bukan `pd.DataFrame` |
| `src/profiler.py` | `detect_outliers` | `df: pd.DataFrame`, `col: str`, `method: str = "iqr"`, `threshold: float = 1.5` | `tuple[pd.Series, float, float]` berupa `(mask_bool, lower, upper)` *(untuk kolom konstan `std == 0` atau data kosong, mask bernilai `False` semua tanpa error pembagian nol)* | `KeyError` jika `col` tidak ada; `ValueError` jika `col` non-numerik, `method` bukan `"iqr"`/`"zscore"`, atau `threshold <= 0` |
| `src/cleaner.py` | `impute` | `df: pd.DataFrame`, `col: str`, `strategy: str` (`"mean" \| "median" \| "mode" \| "drop"`) | `pd.DataFrame` baru (input tidak berubah) | `KeyError` jika `col` tidak ada; `ValueError` jika `strategy` tidak valid atau `"mean"`/`"median"` diterapkan pada kolom non-numerik |
| `src/cleaner.py` | `drop_duplicates` | `df: pd.DataFrame`, `subset: list[str] \| None = None` | `pd.DataFrame` baru (input tidak berubah) | `KeyError` jika ada kolom pada `subset` yang tidak ditemukan di `df` |
| `src/cleaner.py` | `handle_outliers` | `df: pd.DataFrame`, `col: str`, `lower: float`, `upper: float`, `action: str` (`"remove" \| "cap"`) | `pd.DataFrame` baru (input tidak berubah) | `KeyError` jika `col` tidak ada; `ValueError` jika `col` non-numerik, `lower > upper`, atau `action` bukan `"remove"`/`"cap"` |
| `src/cleaner.py` | `standardize_text` | `df: pd.DataFrame`, `col: str`, `lower: bool = True`, `strip: bool = True` | `pd.DataFrame` baru (input tidak berubah; nilai `NaN` tetap `NaN`; spasi ganda disatukan saat `strip=True`) | `KeyError` jika `col` tidak ada |
| `src/cleaner.py` | `convert_type` | `df: pd.DataFrame`, `col: str`, `target: str` (`"int" \| "float" \| "datetime" \| "str"`) | `tuple[pd.DataFrame, int]` berupa `(df_baru, n_gagal)` (input tidak berubah) | `KeyError` jika `col` tidak ada; `ValueError` jika `target` tidak valid |
| `src/history.py` | `History.apply` | `df: pd.DataFrame`, `step: Step` | `pd.DataFrame` baru hasil penerapan `step` | `ValueError` / meneruskan error validasi fungsi `cleaner` jika aksi atau parameter tidak valid (state riwayat tidak berubah bila gagal) |
| `src/history.py` | `History.undo` | *(tanpa parameter)* | `pd.DataFrame` kondisi sebelum langkah terakhir | `IndexError` atau `ValueError` jika belum ada langkah yang dapat dibatalkan |
| `src/history.py` | `History.to_log` | *(tanpa parameter)* | `list[dict]` (daftar langkah berurutan) | Tidak melempar error (mengembalikan `[]` jika riwayat kosong) |
| `src/history.py` | `History.to_pandas_script` | *(tanpa parameter)* | `str` (skrip pandas yang mereproduksi seluruh langkah) | Tidak melempar error (mengembalikan kerangka dasar jika riwayat kosong) |
| `src/compare.py` | `compare_reports` | `before: pd.DataFrame`, `after: pd.DataFrame` | `pd.DataFrame` selisih metrik per kolom sebelum vs sesudah | `ValueError` jika skema kolom `before` atau `after` tidak sesuai keluaran `profile_columns` |
| `src/date_formats.py` | `detect_date_formats` | `df: pd.DataFrame`, `min_pct: float = 50.0` | `pd.DataFrame` kolom `kolom, format, jumlah, persen, contoh` per kolom teks yang ≥ `min_pct`% nilainya berformat tanggal; lebih dari satu baris per kolom berarti format tidak seragam (format dikenali: `YYYY-MM-DD`, `YYYY/MM/DD`, `DD/MM/YYYY`, `DD-MM-YYYY`, `DD.MM.YYYY`, `D Bulan YYYY` Indonesia/Inggris; sisanya `lainnya`) | Tidak melempar error (DataFrame kosong bila tidak ada kolom tanggal berbentuk teks) |
| `src/date_formats.py` | `parse_tanggal` | `seri: pd.Series` | `pd.Series` `datetime64`; tiap nilai dibaca sesuai formatnya (`YYYY-MM-DD` tetap tahun-bulan-hari, format bergaris miring/strip/titik hari di depan), sisanya `pd.to_datetime(dayfirst=True, format="mixed")`; tak terbaca → `NaT`. Dipakai `convert_type(..., "datetime")` | Tidak melempar error |

> **Catatan modul opsional:** Jika fitur opsional prioritas 3 (saran pembersihan dari LLM) dikerjakan, logikanya ditempatkan terpisah di `src/llm_suggest.py`, hanya mengirim ringkasan laporan kualitas (bukan data mentah), membaca `LLM_API_KEY` dari `.env`, dan memberikan pesan *fallback* jika key tidak tersedia atau panggilan API gagal.

---

## 7. Acceptance Criteria (AC1–AC3)

| Kode | Kriteria Penerimaan |
|---|---|
| **AC1** | Aplikasi mampu memproses file hingga **50.000 baris** tanpa error (mulai dari unggah, laporan kualitas, penerapan aksi pembersihan, hingga unduh CSV). |
| **AC2** | Laporan kualitas data **sebelum dan sesudah** pembersihan dapat dibandingkan secara jelas. |
| **AC3** | Aplikasi diuji pada **minimal 2 dataset berbeda**, salah satunya adalah dataset kotor buatan kelompok sendiri (dengan sumber setiap dataset dicantumkan). |

---

## 8. Batasan Teknis

- **Bahasa & UI:** Python dengan antarmuka **Streamlit**. `app.py` adalah satu-satunya file UI; seluruh modul di `src/` tidak boleh mengimpor `streamlit` agar dapat diuji langsung dengan `pytest`.
- **Library & Dependensi:** `streamlit`, `pandas`, `numpy`, `openpyxl` (pembacaan `.xlsx`), `pytest` (pengujian), serta `python-dotenv` (hanya jika fitur opsional saran LLM dikerjakan). Semua dependensi dicantumkan di `requirements.txt` dengan versi dipin sehingga aplikasi dapat dijalankan dari repositori melalui instalasi `requirements.txt` lalu satu perintah (`streamlit run app.py`).
- **Rahasia & `.env`:** Tidak boleh ada API key atau rahasia di repositori maupun riwayat commit. Konfigurasi rahasia (jika fitur opsional LLM dipakai) wajib memakai file `.env` yang dikecualikan di `.gitignore`, disertai template kosong pada `.env.example`.
- **Integritas Data Asli:** Data asli (`df_original`) **tidak boleh ikut berubah**. Setiap fungsi di `src/cleaner.py` wajib berupa **fungsi murni** yang menyalin DataFrame (`df.copy()`) dan mengembalikan DataFrame baru tanpa memodifikasi input.
- **Ketahanan Data Indonesia & Skala 50.000 Baris:**
  - `loader.py` menangani fallback encoding (BOM `utf-8-sig` / `utf-8` → `cp1252` → `latin-1`), deteksi delimiter otomatis (termasuk `;`), dan opsi pemisah desimal koma (`,`).
  - Kolom bertipe campuran ditangani aman saat konversi (`errors="coerce"`) dengan melaporkan jumlah nilai yang gagal dikonversi (`n_gagal`).
  - Pratinjau UI dibatasi (`head(100)`) dan proses profiling memakai caching (`st.cache_data`) agar tetap lancar pada 50.000 baris.

---

## 9. Di Luar Ruang Lingkup

- Pelatihan model machine learning/deep learning atau pemodelan prediktif terhadap dataset.
- Koneksi langsung ke basis data eksternal (SQL/NoSQL) atau penyimpanan cloud; sumber data hanya melalui unggah file CSV atau Excel (`.xlsx`).
- Ekspor data bersih ke format selain CSV atau penimpaan langsung file asli pengguna.
- Penggabungan banyak file sekaligus (`merge`/`join` antardataset).
- Autentikasi pengguna, manajemen akun, atau penyimpanan sesi/riwayat lintas pengguna di server.
- Fitur opsional yang belum selesai saat batas triage (1 Desember 2026 malam) akan dipotong demi menjaga stabilitas seluruh fitur wajib F1–F6.
