# Asisten Pembersihan Data — Kelompok 04

Aplikasi berbasis Python + Streamlit yang membantu pengguna memeriksa kualitas dataset (CSV/Excel), memilih langkah pembersihan per kolom, melihat pratinjau sebelum–sesudah, lalu mengunduh data bersih — tanpa menulis kode.

Proyek ini dikerjakan untuk Praktikum **Vibe Coding dan Prompt Engineering** (Topik 3: Asisten Pembersihan Data).

> Status: Milestone M2 (`SPEC.md`, `requirements.txt`, dan kerangka `app.py` dengan stub tersedia; modul `src/` sedang dikembangkan paralel di M3).

## Anggota dan Peran

| Nama | Peran | Modul utama |
|---|---|---|
| Berwyn Izzut Taghyir | Prompt Engineer | `src/cleaner.py`, `PROMPT_LOG.md`, slide |
| Marshaniswah | Product Owner, Integrator | `SPEC.md`, `app.py`, `src/loader.py`, `src/history.py` |
| Naufal | Reviewer & Tester | `src/profiler.py`, `src/compare.py`, dataset uji, `TESTING.md` |

## Fitur

_Akan diisi setelah SPEC.md disepakati._

## Instalasi (Setup Guide)

Prasyarat: **Python 3.11+** dan **Git**.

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

4. **(Opsional) Siapkan `.env` untuk fitur saran LLM:**
   Salin `.env.example` menjadi `.env` lalu isi `LLM_API_KEY`. Jangan pernah men-commit file `.env`.
   `LLM_API_KEY` adalah API key Google AI Studio (aistudio.google.com), atau API key OpenRouter (openrouter.ai) bila `LLM_PROVIDER=openrouter`. `LLM_MODEL` opsional; kosong berarti `gemini-2.5-flash` (Google) atau `google/gemini-2.5-flash` (OpenRouter). Tanpa key, tombol "Minta Rekomendasi Pembersihan AI" tetap jalan dengan saran lokal (fallback).

## Cara Menjalankan

Pastikan virtual environment (`.venv`) sudah aktif, lalu jalankan satu perintah:

```bash
streamlit run app.py
```

Aplikasi akan terbuka otomatis di browser (bawaan `http://localhost:8501`).

## Pengujian

Pengujian dilakukan dalam dua lapis dan terdokumentasi lengkap (termasuk tabel skenario `T01–T24`, benchmark 50.000 baris, dan log bug `B01–B06`) di [`TESTING.md`](TESTING.md):

1. **Unit test & uji silang antarmodul (`pytest` — `295 passed`):**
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

_Akan diisi: alat yang dipakai dan untuk bagian apa._

## Dokumen Proyek

- `SPEC.md` — spesifikasi awal
- `PROMPT_LOG.md` — prompt log (minimal 15 entri)
- `TESTING.md` — skenario dan hasil pengujian
- `docs/` — screenshot dan slide presentasi
