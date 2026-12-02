# Asisten Pembersihan Data — Kelompok 04

Aplikasi berbasis **Python + Streamlit** bersama maskot laut **Kora** yang membantu pengguna memeriksa kualitas dataset tabular (CSV atau Excel `.xlsx`), mendeteksi outlier secara visual, menerapkan langkah pembersihan data per kolom dengan pratinjau sebelum–sesudah, membandingkan hasil akhir, serta mengunduh data bersih dan skrip reproduksinya — tanpa perlu menulis kode.

Proyek ini dikerjakan untuk **Praktikum Vibe Coding dan Prompt Engineering** (Topik 3: Asisten Pembersihan Data).

> **Aplikasi Live (Streamlit Community Cloud):** https://kora-data-cleaner.streamlit.app  
> **Status Rilis:** Final — seluruh fitur wajib (**F1–F6**), fitur opsional (**Undo**, **Ekspor Skrip Pandas**, **Saran Kora AI**, **Deployment Cloud**), serta kriteria penerimaan (**AC1–AC3**) terpenuhi dan terverifikasi (`328 passed` di `pytest`, `24/24` skenario `T01–T24` lulus, `0` secret di riwayat git).

## Anggota dan Peran

| Nama | NIM | Peran | Kontribusi & Modul Utama |
|---|---|---|---|
| **Marshaniswah Syamsul** | `28426001` | Product Owner & Integrator | `SPEC.md`, `requirements.txt`, `app.py` (integrasi penuh, tema & visualisasi Kora SVG, slot AI, fix Undo `#58`, sinkronisasi `st.secrets` `#26`), `src/loader.py`, `src/history.py`, uji silang `profiler`/`compare`, slide presentasi (`docs/presentasi.pdf`), `README.md`, & deployment Streamlit Cloud |
| **Berwyn Izzut Taghyir** | `28426003` | Prompt Engineer | `src/cleaner.py` (5 fungsi pembersihan murni + self-review), `src/llm_suggest.py` (Google AI Studio / OpenRouter + aturan domain), `src/date_formats.py` (`#24`), uji silang `loader.py`, ringkasan & kurasi `PROMPT_LOG.md` (`#20`), & review PR |
| **Muhammad Naufal Izza Fikry** | `28426013` | Reviewer & Tester | `src/profiler.py`, `src/compare.py`, dataset uji (`dirty_sales_id.csv`, `titanic.csv`), generator 50.000 baris (`scripts/generate_dirty_data.py`), `tests/conftest.py`, uji silang `cleaner.py`, `TESTING.md` + `scripts/run_qa_t01_t24.py` (`#18`), `docs/screenshots/` & audit rahasia (`#23`) |

## Fitur

### Fitur Wajib (F1–F6)
- **F1 — Unggah & Pratinjau Data (`src/loader.py`):** Mendukung CSV dan Excel (`.xlsx`), deteksi delimiter otomatis (`,`, `;`, tab), opsi pemisah desimal koma (`,`) untuk format angka Indonesia, fallback encoding (`utf-8-sig` → `utf-8` → `cp1252` → `latin-1`), deteksi multi-sheet Excel, dan pesan error ramah pengguna untuk file kosong/format tidak didukung.
- **F2 — Laporan Kualitas Data (`src/profiler.py`):** Profil 10 metrik per kolom (`dtype`, jumlah & persentase kosong, jumlah unik, `mean`, `median`, `std`, `min`, `max`), jumlah baris duplikat, deteksi nilai tak hingga (`±inf`), serta peta kelengkapan kolom visual.
- **F3 — Deteksi Outlier (`src/profiler.py`):** Mendukung metode **IQR** dan **Z-Score** (aman untuk kolom konstan tanpa pembagian nol), pratinjau baris outlier, dan **Diagram Zona Aman & Outlier** berbasis SVG.
- **F4 — 5 Aksi Pembersihan Murni (`src/cleaner.py`):**
  1. Imputasi nilai kosong (`mean`, `median`, `mode`, atau `drop` baris).
  2. Hapus baris duplikat (seluruh kolom atau subset kolom).
  3. Tangani outlier (`cap` ke batas bawah/atas atau `remove` baris).
  4. Standarisasi teks (huruf kecil, hapus spasi tepi & spasi ganda).
  5. Konversi tipe data (`int`, `float`, `datetime`, `str`) disertai pelaporan jumlah nilai yang gagal dikonversi. Konversi ke `datetime` membaca setiap nilai sesuai formatnya (`src/date_formats.py`), sehingga `2026-08-06` tetap 6 Agustus dan nama bulan Indonesia (`7 Mei 2026`, `12 Okt 2026`) ikut terbaca.
- **F5 — Pratinjau Sebelum–Sesudah & Log Langkah (`src/history.py`):** Pratinjau berdampingan setiap aksi serta catatan riwayat langkah berurutan dengan label ramah pengguna.
- **F6 — Unduh Data Bersih & Integritas Data Asli:** Ekspor hasil akhir ke CSV; `df_original` bersifat *immutable* dan tidak pernah ikut berubah.

### Fitur Nilai Tambah (Opsional)
- **Deteksi Format Tanggal Tidak Seragam (`src/date_formats.py`, `#24`):** Laporan kualitas menampilkan kolom tanggal yang mencampur beberapa format (`YYYY-MM-DD`, `YYYY/MM/DD`, `DD/MM/YYYY`, `DD-MM-YYYY`, `DD.MM.YYYY`, `D Bulan YYYY`) beserta jumlah, persentase, dan contoh per format, lalu menyeragamkannya lewat aksi **Konversi Tipe Data → Tanggal & Waktu**.
- **Undo + Pelestarian Saran AI (`src/history.py`, `app.py`):** Membatalkan langkah terakhir sekaligus memulihkan daftar saran Kora AI sebelumnya tanpa memanggil ulang API LLM (`#58`).
- **Ekspor Skrip Pandas Reproduksibel (`src/history.py`):** Menghasilkan berkas `.py` yang memanggil fungsi `src.cleaner` asli sehingga keluaran CSV 100% identik saat dijalankan ulang.
- **Saran Pembersihan Kora AI (`src/llm_suggest.py`):** Mengirim **hanya ringkasan statistik agregat** (0 data mentah) ke Google AI Studio atau OpenRouter, dilengkapi penjagaan aturan domain, tombol **Terapkan** per saran, dan *fallback* rekomendasi lokal otomatis bila API key belum diatur atau layanan tidak tersedia.
- **Pengalaman Visual Kora & SVG:** Tema laut pastel hangat (`.streamlit/config.toml`) dengan maskot lokal Kora (`assets/maskot_*.jpg`), **Skor Kejernihan Laut (`0–100%`)**, dan kartu perbandingan sebelum–sesudah (**AC2**).
- **Deployment Online (`#26`):** Live di [kora-data-cleaner.streamlit.app](https://kora-data-cleaner.streamlit.app) dengan sinkronisasi aman `st.secrets` → `os.environ` di `app.py`.

## Tangkapan Layar

Berikut cuplikan antarmuka aplikasi dari [`docs/screenshots/`](docs/screenshots/README.md) (seluruh 13 tangkapan layar termasuk uji 50.000 baris dan `titanic.csv` tersedia di indeks lengkap):

| Unggah & Pratinjau (F1) | Deteksi Outlier & Diagram SVG (F3) |
|---|---|
| ![Unggah & Pratinjau](docs/screenshots/01_unggah_pratinjau.jpeg) | ![Deteksi Outlier SVG](docs/screenshots/02_laporan_kualitas_outlier_2.jpeg) |

| Saran Kora AI & Tombol Terapkan (`#25`) | Perbandingan Sebelum–Sesudah & Unduh (AC2 & F6) |
|---|---|
| ![Saran Kora AI](docs/screenshots/03_saran_kora_ai.jpeg) | ![Perbandingan Sebelum–Sesudah](docs/screenshots/05_bandingkan_summary.jpeg) |

## Instalasi (Setup Guide)

Prasyarat: **Python 3.11+** (dikembangkan & diuji pada **Python 3.12**) dan **Git**.

1. **Clone repositori dan masuk ke folder proyek:**
   ```bash
   git clone https://github.com/Wynnzzz/praktikum-vibecoding-kelompok-04.git
   cd praktikum-vibecoding-kelompok-04
   ```

2. **Buat dan aktifkan virtual environment (`.venv`):**
   - **Windows (PowerShell):**
     ```powershell
     python -m venv .venv
     .\.venv\Scripts\Activate.ps1
     ```
   - **macOS / Linux:**
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```

3. **Pasang seluruh dependensi:**
   ```bash
   pip install -r requirements.txt
   ```

4. **(Opsional) Siapkan `.env` untuk fitur Saran Kora AI:**
   Salin [`.env.example`](.env.example) menjadi `.env` lalu isi `LLM_API_KEY`. **Jangan pernah meng-commit file `.env` atau `.streamlit/secrets.toml`** (keduanya sudah dikecualikan di [`.gitignore`](.gitignore)).
   - `LLM_API_KEY`: API key Google AI Studio (`aistudio.google.com`), atau API key OpenRouter (`openrouter.ai`) bila `LLM_PROVIDER=openrouter`.
   - `LLM_MODEL` *(opsional)*: kosong berarti `gemini-2.5-flash` (Google) / `google/gemini-2.5-flash` (OpenRouter). Untuk akun Google AI Studio baru yang sudah tidak mendukung `gemini-2.5-flash`, atur `LLM_MODEL=gemini-3.5-flash-lite`.
   - Tanpa API key, aplikasi dan tombol **"Minta Rekomendasi Pembersihan AI"** tetap berjalan normal menggunakan rekomendasi lokal (*fallback*).

## Cara Menjalankan

Pastikan virtual environment (`.venv`) sudah aktif, lalu jalankan satu perintah:

```bash
streamlit run app.py
```

Aplikasi akan terbuka otomatis di browser (bawaan `http://localhost:8501`), atau dapat langsung dicoba online di **https://kora-data-cleaner.streamlit.app**.

## Pengujian

Pengujian dilakukan dalam dua lapis dan terdokumentasi lengkap (termasuk tabel skenario `T01–T24`, benchmark 50.000 baris, dan log bug `B01–B06`) di [`TESTING.md`](TESTING.md):

1. **Unit test & uji silang antarmodul (`pytest` — `328 passed`):**
   ```bash
   python -m pytest -q
   ```
2. **Verifikasi otomatis skenario aplikasi terintegrasi (`T01–T24`, termasuk AC1 50.000 baris & audit rahasia `git log`):**
   ```bash
   python scripts/run_qa_t01_t24.py
   ```

## Dataset

Aplikasi diuji pada **2 dataset berbeda domain dan format** (memenuhi **AC3**) ditambah **generator 50.000 baris** (memenuhi **AC1**). Rincian lengkap sumber, lisensi, dan daftar kekotoran tertanam tersedia di [`data/README.md`](data/README.md):

| Dataset | Sumber / Jenis | Ukuran & Format | Tujuan Pengujian |
|---|---|---|---|
| `data/sample/dirty_sales_id.csv` | Buatan kelompok sendiri (transaksi fiktif Indonesia) | `300 × 11`, pemisah `;`, desimal `,`, UTF-8 | Demo utama & skenario `T02`, `T06–T17`, `T19`, `T21–T22` |
| `data/sample/titanic.csv` | Publik (`mwaskom/seaborn-data`, asal Kaggle Titanic) | `891 × 15`, pemisah `,`, desimal `.`, UTF-8 | Dataset kedua berbeda domain (**AC3** / `T01`, `T20`) |
| `data/sample/dirty_sales_50k.csv` *(di-ignore git)* | Dibangkitkan lewat `python scripts/generate_dirty_data.py` | `50.000 × 11` (`4,71 MB`), `;`, desimal `,`, seed `42` | Uji performa & kestabilan skala besar (**AC1** / `T18`) |

## Alat LLM yang Digunakan

Seluruh penggunaan LLM selama pengembangan dicatat kronologis beserta analisis keberhasilan/kegagalannya di [`PROMPT_LOG.md`](PROMPT_LOG.md):

| Alat / Model LLM | Pengguna | Peran Utama dalam Proyek |
|---|---|---|
| **Gemini 4 Neon** | Marshaniswah, Naufal | Penyusunan `SPEC.md`, implementasi `src/loader.py`, `src/history.py`, `src/profiler.py`, `src/compare.py`, integrasi & visualisasi Kora di `app.py`, dataset uji & generator 50k, perbaikan Undo (`#58`), kesiapan deploy (`#26`), skrip QA & `TESTING.md` (`#18`), slide presentasi (`#22`), dan finalisasi `README.md` (`#21`) |
| **Claude (Claude Code — Opus 5.5 & Sonnet 5.5)** | Berwyn Izzut Taghyir | Implementasi 5 fungsi murni `src/cleaner.py`, self-review tepi, implementasi `src/llm_suggest.py` & aturan domain (`#25`, `#59`), uji silang `loader.py`, serta ringkasan teknik & pasangan sebelum/sesudah di `PROMPT_LOG.md` (`#20`) |
| **Gemini 4 Carbon** | Naufal | Perencanaan arsitektur & audit modul `src/profiler.py`, `src/compare.py`, uji silang `cleaner.py` (`#19`), dan rencana pengujian `T01–T24` |
| **Google AI Studio (`google-genai`, model `gemini-3.5-flash-lite`) / OpenRouter** | Runtime aplikasi (`src/llm_suggest.py`) | Fitur opsional **Saran Kora AI** di dalam aplikasi (hanya menerima ringkasan statistik agregat, dengan *fallback* lokal otomatis) |

## Dokumen Proyek

- [`SPEC.md`](SPEC.md) — spesifikasi awal, kontrak fungsi per modul, dan kriteria penerimaan (**F1–F6**, **AC1–AC3**)
- [`PROMPT_LOG.md`](PROMPT_LOG.md) — log prompt lengkap (`48+` entri, `10` teknik, dan pasangan sebelum–sesudah)
- [`TESTING.md`](TESTING.md) — laporan pengujian otomatis (`pytest` & `T01–T24`), benchmark 50.000 baris, dan log bug (`B01–B06`)
- [`data/README.md`](data/README.md) — dokumentasi sumber, lisensi, dan rincian kekotoran dataset uji
- [`docs/screenshots/README.md`](docs/screenshots/README.md) — galeri & indeks lengkap 13 tangkapan layar aplikasi
- [`docs/presentasi.pdf`](docs/presentasi.pdf) & [`docs/naskah_presentasi.md`](docs/naskah_presentasi.md) — slide presentasi (12 slide) dan naskah presentasi (sumber editable: [`docs/presentasi.pptx`](docs/presentasi.pptx))
