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

Jalankan seluruh unit test dengan `pytest`:

```bash
python -m pytest -q
```

## Dataset

Sumber dan lisensi setiap dataset dicantumkan di `data/README.md`.

## Alat LLM yang Digunakan

_Akan diisi: alat yang dipakai dan untuk bagian apa._

## Dokumen Proyek

- `SPEC.md` — spesifikasi awal
- `PROMPT_LOG.md` — prompt log (minimal 15 entri)
- `TESTING.md` — skenario dan hasil pengujian
- `docs/` — screenshot dan slide presentasi
