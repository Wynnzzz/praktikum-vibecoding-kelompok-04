# Naskah Presentasi (±10–15 Menit) — Asisten Pembersihan Data (Kelompok 04)

> **Tanggal Presentasi:** 3 Desember 2026 | **Durasi:** ±10 menit paparan slide + 4–5 menit demo langsung (total ≤15 menit, 12 slide)  
> **Pembagian Pembicara:**
> - **Marshaniswah (Product Owner & Integrator):** Slide 1, 2, 4, 5, 6 (Live Demo), 12
> - **Berwyn Izzut Taghyir (Prompt Engineer):** Slide 3, 7, 8, 9
> - **Naufal (Reviewer & Tester):** Slide 10, 11
> *(Pembagian dapat disesuaikan antaranggota; setiap anggota siap menjelaskan modul & kode masing-masing.)*

---

## Slide 1 — Cover (0:00 – 0:25 | Marshaniswah)
- Sapa dosen dan teman-teman, perkenalkan **Kelompok 04** (Marshaniswah, Berwyn, Naufal) dan topik yang dipilih: **Topik 3 — Asisten Pembersihan Data**.
- Perkenalkan singkat **Kora**, maskot laut yang menjadi visualisasi skor kejernihan data di aplikasi.

## Slide 2 — Masalah & Solusi (0:25 – 1:10 | Marshaniswah)
- Soroti 4 tantangan nyata: format lokal Indonesia (`;`, desimal `,`, encoding `cp1252`/`latin-1`, tanggal campur), data kotor tersembunyi (missing, duplikat, `±inf`, outlier), hambatan non-programmer menulis pandas tanpa merusak file asli, serta perubahan manual yang tidak terekam.
- Paparkan solusi Kelompok 04: aplikasi Streamlit tanpa kode dengan seluruh fitur wajib **F1–F6**, **5 aksi murni** (`df_original` utuh), visualisasi Kora, **Undo + ekspor skrip `.py`**, serta **Saran Kora AI** yang hanya mengirim ringkasan agregat (`0` data mentah).

## Slide 3 — Peran Anggota, Alur Git & Alat LLM (1:10 – 1:55 | Berwyn)
- Jelaskan pembagian modul per anggota dan alat LLM yang digunakan (`Gemini 4 Neon`, `Claude Code Opus 5.5`, `Gemini 4 Carbon & Neon`).
- Soroti disiplin *vibe coding* 5 langkah: tulis `SPEC.md` dulu → 1 fitur = 1 branch → uji `pytest` → review PR silang → catat `PROMPT_LOG.md` di hari yang sama.

## Slide 4 — Arsitektur Modular (1:55 – 2:45 | Marshaniswah)
- Tunjukkan pemisahan tegas antara **`app.py`** (lapisan UI Streamlit: `st.session_state`, `@st.cache_data`, visual Kora SVG) dan **6 modul murni di `src/`** (`loader.py`, `profiler.py`, `cleaner.py`, `history.py`, `compare.py`, `llm_suggest.py`) yang bebas impor `streamlit` sehingga 100% dapat diuji langsung oleh `pytest`.
- Jelaskan singkat alur end-to-end: `Unggah (F1) → Profil & Outlier (F2–F3) → Kora AI / 5 Aksi + Undo (F4–F5) → Bandingkan (AC2) → Unduh (F6)`.

## Slide 5 — 6 Fitur Wajib & 4 Nilai Tambah (2:45 – 3:30 | Marshaniswah)
- Ringkas pemenuhan seluruh **F1–F6** tanpa stub, lalu tekankan 4 fitur nilai tambah:
  1. **Undo + Pulihkan Saran AI (`#58`):** membatalkan aksi terakhir sekaligus memulihkan sisa saran Kora AI tanpa memanggil API ulang.
  2. **Ekspor Skrip Pandas (`.py`):** memanggil fungsi `src.cleaner` asli sehingga 100% reproduksibel.
  3. **Visual Kora SVG:** Skor Kejernihan Laut `0–100%`, peta kelengkapan kolom, & diagram zona aman outlier.
  4. **Saran Kora AI (`#25`):** Google AI Studio / OpenRouter berbasis ringkasan agregat + fallback lokal aman.

## Slide 6 — LIVE DEMO (3:30 – 8:00 | Marshaniswah + dukungan Berwyn/Naufal)
> **Persiapan sebelum maju:** buka aplikasi live **https://kora-data-cleaner.streamlit.app** (atau backup lokal `streamlit run app.py` dengan `.env` terisi `LLM_MODEL=gemini-3.5-flash-lite`; mode fallback tetap siap bila jaringan terkendala).
1. **Unggah `data/sample/dirty_sales_id.csv`** (`300 × 11`, pemisah `;`, pilih desimal `,`) → tunjukkan Panggung Kejernihan Laut, 5 duplikat, dan 3 outlier IQR pada kolom `jumlah` (`250, 350, 500`) (F1–F3).
2. **Klik "Minta Rekomendasi Pembersihan AI"** → tunjukkan saran Kora AI muncul dalam `~4` detik, klik **Terapkan** pada `drop_duplicates`, lalu klik **Undo Langkah Terakhir** untuk membuktikan data & sisa saran AI pulih tanpa memanggil API ulang (F4–F5, `#58`).
3. Terapkan beberapa aksi pembersihan (`drop_duplicates`, `standardize_text` pada `kota`, `convert_type` `total_bayar` → `float` yang melaporkan tepat `13` nilai gagal, `handle_outliers` `cap` pada `jumlah`, `impute` `median`).
4. **Bandingkan Sebelum vs Sesudah (AC2)** di Bagian 6 lalu unduh **CSV bersih** & **skrip pandas (`.py`)** (F6).
5. *(±20 detik)* Unggah **`data/sample/titanic.csv`** (`891 × 15`, format `,`/`.`) untuk menunjukkan ketahanan lintas domain (AC3).

## Slide 7 — Prompt Log & 10 Teknik (8:00 – 8:40 | Berwyn)
- Tunjukkan **`PROMPT_LOG.md`** memuat **47+ entri kronologis** (melampaui minimum 15) dan **10 teknik** berbeda (melampaui minimum 4), lengkap dengan grafik frekuensi teknik (*Context setting*, *Constraint prompting*, *Role*, *Output formatting*, *Few-shot*, *Self-review*, hingga *Multimodal*).

## Slide 8 — Sebelum vs Sesudah Teknik Prompt (8:40 – 9:40 | Berwyn)
- Paparkan 3 pasangan nyata dari `PROMPT_LOG.md`:
  - **Few-shot + Constraint (`#8 → #9`):** dari lulus 5 contoh dasar menjadi 10 tes `pytest` yang mengunci `NaN`, `strip=False`, `123.0 → '123'`, & *immutability*.
  - **Self-Review Terstruktur (`#27 → #28`):** audit terpisah (*"JANGAN menulis ulang kode"*) menemukan 13 isu tepi (`Int64`, integer besar, tanggal angka) sebelum ditutup dengan 12 tes baru.
  - **Self-Review & Multimodal (`#4 → #11, #33`):** menutup 5 celah awal + umpan balik screenshot mengubah tampilan UI menjadi Panggung Kejernihan Kora.

## Slide 9 — Prompt Gagal & Solusinya (9:40 – 10:30 | Berwyn)
- Ceritakan jujur 3 kegagalan nyata:
  - **`src/loader.py` (`#5 → #6`):** `csv.Sniffer` salah delimiter, `'1.000'` jadi `1.0`, `cp1252` rusak → selesai dengan few-shot kasus gagal + 5 tes regresi (`20` tes lulus).
  - **`src/llm_suggest.py` (`#36 → #43`):** `SYSTEM_PROMPT` awal menyarankan `impute(mode)` pada tanggal/nama & `cap` >10% → diperbaiki dengan 5 metrik teks baru + guard kode `_terapkan_aturan_domain()`.
  - **Uji Live Google AI Studio:** `gemini-2.5-flash` kena `404` (akun baru) & `3.5-flash` timeout `504` → fallback lokal menjaga UX tetap aman, dan uji live menemukan `gemini-3.5-flash-lite` (`~4` detik).

## Slide 10 — Audit & Modifikasi Kode (10:30 – 11:20 | Naufal / Marshaniswah)
- Jelaskan 4 perbaikan sadar hasil review PR & self-audit (tidak ada keluaran LLM yang di-commit mentah):
  1. Info multi-sheet Excel (`#19`) & fix header tahun bertipe `int` `2024/2025` (PR `#50`).
  2. Ekspor skrip pandas memanggil `src.cleaner` asli (PR `#37`) & `handle_outliers` mendukung `Int64 → Float64` serta menolak `boolean`/`NaN` (PR `#63`).
  3. Hardening keamanan AI: redaksi API key `[REDACTED]`, anti-XSS `html.escape`, & sinkronisasi whitelist `st.secrets` untuk Streamlit Cloud (PR `#55`, `#66`).
  4. Perbaikan UX: widget key dinamis, CSS centering hero Kora, & `ai_suggestion_stack` pada Undo (`#58`).

## Slide 11 — Hasil Verifikasi & Pemenuhan AC1–AC3 (11:20 – 12:20 | Naufal)
- Soroti 4 angka bukti dari **`TESTING.md`**: **`298` `pytest` lulus** (12 berkas uji, 0 gagal), **`24/24` skenario `T01–T24` lulus** (`scripts/run_qa_t01_t24.py` + uji manual browser), **`17,54` detik E2E 50.000 baris** lewat `AppTest` (`4,77 MB`, 0 error), dan **`6/6` bug nyata (`B01–B06`) diperbaiki** dengan **`0` secret** di seluruh `git log -p --all` (`#23`).
- Tegaskan pemenuhan **AC1** (`dirty_sales_50k.csv`), **AC2** (`compare_summary`/`compare_reports`), dan **AC3** (`dirty_sales_id.csv` & `titanic.csv`).

## Slide 12 — Penutup, Refleksi & Tautan (12:20 – 13:00 | Marshaniswah)
- Tutup dengan 3 refleksi utama (*spesifikasi dulu*, *LLM adalah rekan bukan pengganti uji*, *iterasi terukur*), tampilkan tautan repositori GitHub dan aplikasi live **https://kora-data-cleaner.streamlit.app**, lalu buka sesi tanya jawab (±2 menit tersisa untuk Q&A).
