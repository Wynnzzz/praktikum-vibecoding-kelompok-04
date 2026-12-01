# Prompt Log — Kelompok 04

## Teknik yang Diterapkan
Disusun hanya dari kolom **Teknik** dan isi setiap entri di bawah (Entri 1–49). Satu entri bisa memakai lebih dari satu teknik.

| Teknik | Nomor entri | Contoh singkat penggunaannya |
|---|---|---|
| Role prompting | 1, 3, 10, 11, 13, 14, 15, 16, 17, 19, 24, 27, 30, 32, 35, 36, 42, 43, 45, 47, 49 | Entri 1: "Kamu adalah senior Python developer yang ahli pandas dan menulis kode yang mudah diuji."; Entri 42: "now you're a planner" |
| Context setting | 1, 2, 3, 6, 7, 9, 10, 11, 12, 13, 14, 15, 16, 17, 19, 21, 22, 23, 24, 25, 28, 30, 31, 32, 33, 35, 36, 40, 41, 43, 45, 47, 48, 49 | Entri 22: implementasi `detect_outliers` "sesuai hasil audit Entri 21"; Entri 28 melanjutkan tabel temuan Entri 27 |
| Constraint prompting | 1, 2, 3, 7, 9, 10, 11, 12, 13, 14, 15, 18, 20, 22, 25, 27, 28, 29, 30, 32, 33, 35, 36, 39, 43, 45, 47, 48, 49 | Entri 27: "JANGAN menulis ulang kodenya"; Entri 29: hanya pandas dan openpyxl; Entri 39: "TANPA menambah fakta yang tidak ada di log"; Entri 43: JANGAN mengubah signature fungsi publik |
| Output formatting | 1, 2, 3, 10, 11, 13, 14, 15, 27, 29, 30, 32, 35, 36, 39, 43, 45, 47, 49 | Entri 2: "Format jawaban: HANYA fungsi baru dan tes pytest baru untuk ditambahkan"; Entri 27: jawaban berupa tabel No / Fungsi / Masalah / Tingkat / Saran perbaikan |
| Few-shot | 6, 9, 10, 12, 13, 15, 30, 31, 32, 34, 45 | Entri 9: "Contoh yang HARUS dipenuhi" untuk `standardize_text`; Entri 6: menyertakan contoh input gagal dari review PR #35; Entri 45: "CONTOH PERILAKU YANG DIHARAPKAN (FEW-SHOT)" untuk Undo saran Kora AI |
| Chain of thought | 7, 18, 19, 21, 24, 26, 40, 42, 46, 47, 49 | Entri 7: "Sebelum menulis kode, sebutkan dulu dalam poin singkat" perlakuan NaN, `lower > upper`, dan tes; Entri 19/21/24: audit rencana sebelum menulis kode; Entri 40: "buat steps dan plannya"; Entri 42: "planning dulu mau dan perlu ngapain aja"; Entri 46: "Mulai planning what to do" sebelum menulis kode |
| Self-review | 11, 18, 20, 21, 23, 26, 27, 35 | Entri 27: LLM meninjau `src/cleaner.py` dan menemukan 13 masalah (1 tinggi, 4 sedang, 8 rendah); Entri 11: meninjau `app.py` hasil Entri 4 dan menemukan 5 celah |
| Iterative refinement | 6, 13, 14, 20, 22, 25, 26, 31, 33, 34, 37, 38, 43, 44, 46, 48 | Entri 6, 13, 14, 31, 38: memperbaiki temuan review PR; Entri 33: beberapa iterasi tampilan UI; Entri 43: iterasi 2 menambah aturan `kolom_identitas` setelah LLM menunjukkan celah |
| Multimodal (screenshot, PDF, render slide) | 33, 48 | Entri 33: "Iterasi 3 — Umpan balik multimodal (melampirkan screenshot halaman awal)"; Entri 48: referensi PDF 25 halaman dan inspeksi render slide PNG |
| Prompt singkat tanpa teknik (baseline) | 4, 5, 8 | Entri 8: permintaan singkat `standardize_text` tanpa contoh, batasan, maupun konteks proyek, sengaja dibuat sebagai pembanding Entri 9 |

## Perbandingan Sebelum vs Sesudah
Hanya pasangan yang memang tercatat di log. Rencana proyek (bagian 9.3) meminta empat pasangan: constraint (loader), few-shot (`standardize_text`), chain of thought (profiler), dan self-review (cleaner).

| Pasangan | Entri sebelum | Entri sesudah | Apa yang berubah | Pelajaran |
|---|---|---|---|---|
| Few-shot — `standardize_text` | 8 (baseline tanpa teknik) | 9 (few-shot + constraint + context) | Pada 5 contoh data `kota`, kedua versi sama-sama benar. Entri 8 hanya menghasilkan fungsi tanpa tes. Entri 9 menghasilkan 10 tes pytest yang mengunci `strip=False`, angka float (`123.0` → `"123"`), kolom tidak ada, dan input tidak berubah; nilai kosong menjadi NaN, konsisten dengan fungsi cleaner lain (Entri 8: `<NA>`). | Hasil yang benar pada contoh belum berarti perilakunya terkunci. Contoh wajib + tes membuat perilaku tepi eksplisit (Entri 9, analisis). |
| Self-review — `src/cleaner.py` | 27 (self-review, tanpa menulis ulang kode) | 28 (perbaikan temuan tinggi–sedang) | Entri 27 menemukan 13 masalah lewat 21 kasus uji tepi (mis. `impute` mean pada `Int64` melempar `TypeError`, `20261127` terbaca sebagai 1970). Entri 28 menulis 12 tes lebih dulu (9 gagal sebelum perbaikan), lalu memperbaiki `impute`, `convert_type` int, dan `convert_type` datetime. | Batasan "JANGAN menulis ulang kodenya" membuat jawaban fokus pada temuan, sehingga perbaikan bisa dipilih berdasarkan tingkat risiko (Entri 27, analisis). |
| Self-review — `app.py` | 4 (prompt singkat "03 dulu") | 11 (self-review terstruktur) | Entri 4 menghasilkan kerangka cepat dengan 5 celah: `cp1252` tertinggal, state lama tidak di-reset, `handle_outliers` mengizinkan kolom teks + batas `0.0`, potensi `StreamlitDuplicateElementId`, `undo()` tanpa `.copy()`. Entri 11 menemukan dan menutup kelimanya, terverifikasi `AppTest`. | Prompt singkat cepat untuk kerangka awal, tetapi meninggalkan celah yang baru tertangkap lewat self-review terstruktur (Entri 11, analisis). |
| Contoh kasus gagal — `src/loader.py` | 5 (prompt singkat) | 6 (iterative refinement + context + few-shot contoh input gagal) | Entri 5: 1 tes gagal pada run pertama, lalu 4 kasus data berubah diam-diam ditemukan saat review PR #35. Entri 6 memperbaiki keempatnya plus 2 catatan minor, menambah 5 tes regresi (38 passed). | Prompt singkat tanpa daftar edge case melewatkan kasus format Indonesia (Entri 5). Menyertakan contoh input gagal dan akar penyebab membuat perbaikan tepat dalam satu iterasi (Entri 6). |
| Chain of thought — `src/profiler.py` & `src/compare.py` | 19, 21, 24 (audit/rencana sebelum menulis kode) | 20, 22, 25 (implementasi berdasarkan audit) | Audit menemukan masalah sebelum kode ditulis: 5 potensi masalah (Entri 19), 5 penajaman desain + 1 bug silang `handle_outliers` `Int64` (Entri 21), 4 celah desain (Entri 24). Implementasinya lalu lulus 127, 138, dan 156 tes total (Entri 20, 22, 25). | Audit sebelum kode menangkap masalah lebih awal (Entri 19, 24), tetapi belum semuanya: Entri 20 masih menemukan 2 celah tambahan lewat audit adversarial. **Catatan:** log tidak memuat entri pembanding "langsung minta kode tanpa rencana" untuk profiler, jadi ini perbandingan rencana → implementasi, bukan tanpa CoT → dengan CoT. |
| Constraint — `SYSTEM_PROMPT` saran LLM (`src/llm_suggest.py`) | 36 (aturan format & daftar aksi, "Maksimal 6 saran", tanpa aturan domain) | 43 (constraint domain + metrik teks + penjagaan kode) | Dengan prompt Entri 36, penguji mendapat 6 saran pada `dirty_sales_id.csv`: `impute(mode)` pada `tanggal`, `nama_pelanggan`, `kota`, `kategori` dan `cap` pada `jumlah` serta `harga_satuan` (34/295 = 11,5%), tanpa `standardize_text` untuk `nama_pelanggan`/`produk` (dikutip di prompt Entri 43). Entri 43 menambah metrik `pct_dirty_whitespace`, `case_inconsistent`, `pct_date_like`, `unique_ratio`, `kolom_identitas` dan aturan domain; 6 saran yang sama diuji ulang: `impute(mode)` pada `tanggal`/`nama_pelanggan` dan `cap` pada `harga_satuan` dibuang, 3 lainnya dipertahankan. | Batasan domain harus eksplisit, dan aturan di prompt saja tidak cukup kuat sehingga perlu penjagaan di kode (Entri 43, analisis poin 3). **Catatan:** keluaran "sebelum" berasal dari laporan penguji yang dikutip di Entri 43 (Issue #59), bukan dari isi Entri 36 sendiri. |
| Constraint — loader tanpa vs dengan batasan (rencana 9.3 no. 1) | BELUM ADA | BELUM ADA | Tidak ada entri loader tanpa batasan yang dibandingkan dengan versi berbatasan (mis. kasus `chardet`) di log. Pasangan loader yang tercatat adalah Entri 5 → 6 di atas, dengan teknik berbeda. Pasangan constraint yang tercatat ada pada `SYSTEM_PROMPT` (Entri 36 → 43) di atas. | BELUM ADA |

## Ringkasan
| No | Tanggal | Anggota | Alat LLM | Tujuan Prompt | Prompt | Ringkasan Respons | Hasil | Tindak Lanjut |
|---|---|---|---|---|---|---|---|---|
| 1 | 26 Nov 2026 | Berwyn | Claude | Membuat `impute` di cleaner.py + tes | [lihat #1](#entri-1) | `impute` sebagai fungsi murni + 12 tes pytest | Berhasil | Lanjut `drop_duplicates` |
| 2 | 26 Nov 2026 | Berwyn | Claude | Menambah `drop_duplicates` tanpa menulis ulang cleaner.py | [lihat #2](#entri-2) | Fungsi baru + 6 tes pytest, hanya bagian yang ditambahkan | Berhasil | Lanjut `handle_outliers` (#7) |
| 3 | 26 Nov 2026 | Marshaniswah | Gemini 4 Neon | Menyusun `SPEC.md` awal dari dokumen rencana & kontrak cleaner | [lihat #3](#entri-3) | `SPEC.md` lengkap 9 bagian sesuai kontrak cleaner terbaru | Berhasil | Merge via PR #28 setelah selesaikan konflik dengan PR #27 |
| 4 | 27 Nov 2026 | Marshaniswah | Gemini 4 Neon | Menyiapkan `requirements.txt` dipin + kerangka `app.py` stub (#3) | [lihat #4](#entri-4) | `requirements.txt` (6 paket) + `app.py` 7 bagian UI; peringatan `use_container_width` diperbaiki saat `AppTest` | Berhasil | Push `feat/marsha-setup`, buka PR review Berwyn (#3) |
| 5 | 27 Nov 2026 | Marshaniswah | Gemini 4 Neon | Mengimplementasikan `src/loader.py` + 15 unit test (#10) | [lihat #5](#entri-5) | `load_file` + `LoadError` + 15 tes; 1 tes CSV satu kolom sempat gagal akibat `csv.Sniffer`, diperbaiki hingga 33/33 lulus | Berhasil sebagian | Perbaiki guard delimiter 1 kolom, push `feat/marsha-loader`, buka PR review Berwyn (#10) |
| 6 | 27 Nov 2026 | Marshaniswah | Gemini 4 Neon | Memperbaiki 4 temuan review PR #35 pada `src/loader.py` + 5 tes regresi | [lihat #6](#entri-6) | Perbaikan `dtype=str` saat desimal koma, pemisah tunggal 1 kolom, `cp1252` sebelum `latin-1`, fallback delimiter header, update `SPEC.md` + 20 tes loader (38/38 lulus) | Berhasil | Push ke `feat/marsha-loader`, minta review ulang Berwyn di PR #35 |
| 7 | 26 Nov 2026 | Berwyn | Claude | Membuat `handle_outliers` dengan rencana edge case dulu | [lihat #7](#entri-7) | Rencana 3 poin, lalu fungsi + 12 tes; bug NA pada kolom `Int64` ditemukan dan diperbaiki saat pengujian | Berhasil | Lanjut `standardize_text` (#8) |
| 8 | 27 Nov 2026 | Berwyn | Claude (chat baru) | Baseline: prompt singkat `standardize_text` tanpa teknik | [lihat #8](#entri-8) | Fungsi lulus 5 contoh data `kota` di Colab, tanpa tes dan tanpa aturan tepi | Berhasil | Perbaiki dengan few-shot + constraint (Entri 9) |
| 9 | 27 Nov 2026 | Berwyn | Claude | Perbaikan Entri 8: `standardize_text` dengan contoh wajib + tes | [lihat #9](#entri-9) | Fungsi + 10 tes pytest; perilaku `strip=False`, NaN, dan angka terkunci oleh tes | Berhasil | PR `Closes #8`; lanjut `convert_type` (#9) |
| 10 | 27 Nov 2026 | Marshaniswah | Gemini 4 Neon | Mengimplementasikan `src/history.py` (`Step`, `History`) + 9 unit test (#11) | [lihat #10](#entri-10) | `Step` + `History` (`apply`, `undo`, `to_log`, `to_pandas_script`) dan 9 tes pytest langsung lulus 47/47 di percobaan pertama | Berhasil | Push `feat/marsha-history`, buka PR review (#11) |
| 11 | 27 Nov 2026 | Marshaniswah | Gemini 4 Neon | Perbaikan Entri 4 (Sesudah): self-review & perbaikan `app.py` | [lihat #11](#entri-11) | 5 temuan nyata di `app.py` diperbaiki (`cp1252`, reset state, `handle_outliers` numerik, `key` unik, undo aman); `AppTest` & `pytest` lulus | Berhasil | Push `fix/marsha-app-self-review` (PR #38) |
| 12 | 28 Nov 2026 | Berwyn | Claude | Membuat `convert_type` untuk format angka Indonesia | [lihat #12](#entri-12) | Fungsi + 14 tes pytest; `format="mixed"` ditambahkan karena tanggal format campur gagal terbaca | Berhasil | PR `Closes #9`; modul cleaner F4 lengkap |
| 13 | 28 Nov 2026 | Marshaniswah | Gemini 4 Neon | Memperbaiki PR #37 (`history.py` panggil `src.cleaner` asli + normalisasi numpy + konflik log) | [lihat #13](#entri-13) | `to_pandas_script()` memanggil fungsi asli `src.cleaner`, normalisasi scalar numpy, seluruh `fake_*` diganti tes cleaner asli + regresi (89/89 lulus) | Berhasil | Push ke `feat/marsha-history`, minta review ulang di PR #37 |
| 14 | 28 Nov 2026 | Marshaniswah | Gemini 4 Neon | Memperbaiki regresi key threshold outlier & deskripsi PR #38 | [lihat #14](#entri-14) | Key `number_input` diubah memakai nama metode (`_{metode}`), terverifikasi `AppTest` 1.5 ↔ 3.0 dan `pytest` 89/89 lulus; deskripsi PR #38 dilengkapi | Berhasil | Push ke `fix/marsha-app-self-review`, minta review ulang Berwyn di PR #38 |
| 15 | 28 Nov 2026 | Marshaniswah | Gemini 4 Neon | Integrasi Tahap 1 Issue #17: hubungkan `loader`, `cleaner`, `history` asli ke `app.py` | [lihat #15](#entri-15) | Stub loader/cleaner/history dihapus & diganti modul asli (`src/loader.py`, `src/history.py`, `src/cleaner.py`), error UI + `last_failed_count` aktif; `AppTest` 8 skenario & `pytest` 89/89 lulus | Berhasil | Push `feat/marsha-ui`, buka PR Tahap 1 (review Berwyn); tunggu `profiler` & `compare` untuk Tahap 2 (#17) |
| 16 | 29 Nov 2026 | Naufal | Claude Sonnet 5.5 | Menyusun spesifikasi teknis & rencana implementasi 6 issue (#4, #12–#16) | [lihat #16](#entri-16) | Dokumen spesifikasi teknis lengkap (kontrak, edge case pandas 3 & z-score `n<=10`, desain fixture & dataset, urutan branch) | Berhasil | Konfirmasi keputusan desain & mulai dari `#16` |
| 17 | 29 Nov 2026 | Naufal | Gemini 4 Neon | Mengimplementasikan `tests/conftest.py` (7 fixture DataFrame kotor kecil, #16) | [lihat #17](#entri-17) | 7 fixture deterministik + docstring hitungan manual; 89/89 tes existing lulus & angka manual terverifikasi | Berhasil | Tambah unit test khusus `conftest.py` sebelum commit |
| 18 | 29 Nov 2026 | Naufal | Gemini 4 Neon | Review objectives/I-O & buat unit test `tests/test_conftest.py` (normal, edge, failed, isolasi) | [lihat #18](#entri-18) | 12 tes di `tests/test_conftest.py` lulus; total `pytest` 101/101 lulus | Berhasil | Commit `tests/conftest.py` & `tests/test_conftest.py`, buka PR `#16` |
| 19 | 29 Nov 2026 | Naufal | Gemini 4 Carbon | Review arsitektur & audit potensi bug rencana #12 sebelum coding | [lihat #19](#entri-19) | Menemukan 5 isu teknis (`pd.NA`, `ArrowInvalid` header campuran, kolom kembar, `±inf`/`bool`, dtype); keputusan `count_inf` terpisah | Berhasil | Terapkan seluruh mitigasi saat implementasi `#12` |
| 20 | 29 Nov 2026 | Naufal | Gemini 4 Neon | Implementasi `src/profiler.py` (#12), unit test, & perbaikan hasil adversarial audit | [lihat #20](#entri-20) | `profile_columns`, `count_duplicates`, `count_inf` + 21 tes (`127/127` total lulus); diperbaiki overflow `1e308` & fallback unhashable | Berhasil | Commit kode, isi hash di log, buka PR `#12` |
| 21 | 29 Nov 2026 | Naufal | Gemini 4 Carbon | Audit spesifikasi & tradeoff desain `detect_outliers` (#13) sebelum coding | [lihat #21](#entri-21) | Menemukan 5 penajaman desain (`±inf`, validasi `threshold`, `n_finite==1`, kolom kembar, overflow) + bug silang `Int64` di `cleaner.py` | Berhasil | Lanjut implementasi `detect_outliers` sesuai hasil audit |
| 22 | 29 Nov 2026 | Naufal | Gemini 4 Neon | Implementasi `detect_outliers` (#13) di `src/profiler.py` + 11 unit test | [lihat #22](#entri-22) | `detect_outliers` (IQR & z-score) + 11 tes baru; 1 tes konstruksi `Int64` diperbaiki (`pd.array`); 32 tes profiler (`138/138` total lulus) | Berhasil | Commit `PROMPT_LOG.md`, push & buka PR `#13` |
| 23 | 29 Nov 2026 | Berwyn | Claude | Review PR #45 (`detect_outliers`) dan perbaiki `handle_outliers` cap pada kolom `Int64` | [lihat #23](#entri-23) | Review + bukti uji gabungan; bug cap `Int64` diperbaiki (cast `Float64` bila batas pecahan) + 3 tes; 141 passed | Berhasil | PR `fix/berwyn-cleaner-int64-cap` (terkait #19) |
| 24 | 29 Nov 2026 | Naufal | Gemini 4 Carbon | Audit rencana & skema `compare_reports` / `compare_summary` (#14) sebelum coding | [lihat #24](#entri-24) | Menemukan 4 celah draf desain (`status` netral vs `"membaik"`/`"memburuk"`, kolom kembar, `Int64` nullable, validasi skema) | Berhasil | Implementasikan `src/compare.py` sesuai hasil audit |
| 25 | 29 Nov 2026 | Naufal | Gemini 4 Neon | Implementasi `src/compare.py` (#14) dan 15 unit test awal di `tests/test_compare.py` | [lihat #25](#entri-25) | `compare_reports` + `compare_summary` + 15 tes (`156/156` total lulus); diperbaiki urutan kolom `outer` merge | Berhasil | Lanjut audit ulang seluruh kasus uji & validasi |
| 26 | 29 Nov 2026 | Naufal | Gemini 4 Carbon / Neon | Audit ulang, hardening validasi, & 3 tes tambahan `src/compare.py` (#14) | [lihat #26](#entri-26) | Menemukan 3 celah (`n_missing=inf`, skema kembar/kosong, overflow `selisih_mean`) & 2 skenario uji; diperbaiki + 18/18 tes compare (`159/159` lulus) | Berhasil | Commit `PROMPT_LOG.md`, push & buka PR `#14` |
| 27 | 29 Nov 2026 | Berwyn | Claude | Self-review `src/cleaner.py`: mutasi input, NaN/tipe campuran, kontrak SPEC, kasus belum dites | [lihat #27](#entri-27) | Tabel 13 temuan (1 tinggi, 4 sedang, 8 rendah), semua dibuktikan dengan menjalankan kode; tidak ada fungsi yang mengubah input | Berhasil | Perbaiki temuan tinggi–sedang (Entri 28) |
| 28 | 29 Nov 2026 | Berwyn | Claude | Memperbaiki temuan self-review berisiko tinggi–sedang di `cleaner.py` | [lihat #28](#entri-28) | 4 perbaikan (`impute` Int64/boolean, `convert_type` int besar & datetime numerik) + 12 tes; 171 passed | Berhasil | PR `fix/berwyn-cleaner-self-review` |
| 29 | 29 Nov 2026 | Berwyn | Claude | Skrip pembuat 4 file uji untuk uji silang `loader.py` (#19) | [lihat #29](#entri-29) | `scripts/buat_file_uji.py` + hasil muat 4 file: 3 lulus, 1 lulus dengan catatan (multi-sheet) | Berhasil | Hasil dicatat di komentar #19; saran info multi-sheet untuk #17 |
| 30 | 29 Nov 2026 | Marshaniswah | Gemini 4 Neon | Integrasi Tahap 2 / Final Issue #17: hubungkan `profiler` & `compare` asli ke `app.py` (hapus seluruh stub) | [lihat #30](#entri-30) | Seluruh stub dihapus; `profile_columns`, `count_duplicates`, `count_inf`, `detect_outliers`, `compare_summary`, `compare_reports`, serta info multi-sheet `.xlsx` aktif; `pytest` 171/171, `AppTest`, dan benchmark 50.000 baris (0,54 dtk) lulus | Berhasil | Push `feat/marsha-ui-full`, buka PR `Closes #17` (reviewer: Berwyn) |
| 31 | 29 Nov 2026 | Marshaniswah | Gemini 4 Neon | Memperbaiki 3 temuan review PR #50 (kolom bernama angka, pesan sukses lama, & catatan z-score data kecil) | [lihat #31](#entri-31) | `_kolom_numerik_riil` & `History.apply` mempertahankan tipe nama kolom asli (`int` Excel), format `KeyError` rapi, `last_info`/`last_warning` dibersihkan saat gagal, caption z-score data kecil ditambahkan + 1 tes regresi (`172/172` pytest & `AppTest` lulus) | Berhasil | Push ke `feat/marsha-ui-full`, minta review ulang Berwyn di PR #50 |
| 32 | 29 Nov 2026 | Marshaniswah | Gemini 4 Neon | Menyusun uji silang antarmodul untuk `src/profiler.py` & `src/compare.py` (#19) | [lihat #32](#entri-32) | 12 tes uji silang di `tests/test_crosstest_profiler_compare.py` + tabel hasil uji untuk #19/#18; `pytest` 184/184 lulus (uji 50.000 baris 0,19 dtk); 2 catatan kecil non-memblokir | Berhasil | Push `test/marsha-profiler-compare-crosstest`, buka PR review Naufal, tempel tabel hasil di komentar #19 |
| 33 | 29 Nov 2026 | Marshaniswah | Gemini 4 Neon | Polish UI bertema laut pastel, maskot Kora, & visualisasi SVG interaktif (#52) | [lihat #33](#entri-33) | 5 ilustrasi lokal Kora (~90 KB total), `.streamlit/config.toml`, Panggung Kejernihan Laut (skor 0–100% + gauge SVG), peta kelengkapan kolom, diagram zona outlier SVG, kartu reaksi & Before→After; iterasi dari feedback visual & screenshot (`184/184` pytest, 5 state `AppTest`, benchmark 50k 0,74 dtk lulus) | Berhasil | Push `feat/marsha-ui-ponyo`, buka PR `Closes #52` (reviewer: Berwyn) |
| 34 | 30 Nov 2026 | Marshaniswah | Gemini 4 Neon | Merapikan label snake_case pada dropdown, log langkah, & header tabel di `app.py` | [lihat #34](#entri-34) | Seluruh opsi aksi/strategi/metode/tipe/sidebar memakai `format_func` ramah pengguna, parameter log diformat rapi (`_format_parameter_log`), dan header tabel memakai `column_config` + `hide_index=True` tanpa mengubah nilai internal (`184/184` pytest, `AppTest`, 50k 0,62 dtk lulus) | Berhasil | Push `fix/marsha-ui-labels`, buka PR review Berwyn sebelum integrasi `#25` (`src/llm_suggest.py`) |
| 35 | 30 Nov 2026 | Marshaniswah | Gemini 4 Neon | Self-review & hardening slot tombol Rekomendasi AI (`app.py`) untuk persiapan `#25` | [lihat #35](#entri-35) | Menemukan & memperbaiki 4 celah nyata (bedakan `ModuleNotFoundError` modul vs dependensi, normalisasi `suggestions` non-list, fallback respons kosong, dan redaksi token/API key pada error); terverifikasi `184/184` pytest, XSS/adversarial `AppTest`, dan 50k 0,53 dtk | Berhasil | Push `feat/marsha-ui-ai-slot`, buka PR review Berwyn, kirim kontrak `suggest_cleaning` di Issue `#25` |
| 36 | 30 Nov 2026 | Berwyn | Claude (Opus 5.5) | Membuat `src/llm_suggest.py` + tes untuk saran LLM (#25) dan menyesuaikannya dengan slot UI PR #55 | [lihat #36](#entri-36) | `build_summary` (metrik `n_unique_normalized`, `pct_numeric_like`, `n_outliers`), `get_suggestions` via `google-genai`, `validate_suggestions`, dan `suggest_cleaning` sesuai kontrak `app.py`; `214` pytest lulus | Berhasil | Buka PR setelah #55 di-merge (`Closes #25`) |
| 37 | 30 Nov 2026 | Berwyn | Claude (Opus 5.5) | Tombol "Terapkan" pada tiap saran Kora AI & route OpenRouter di `src/llm_suggest.py` (#25) | [lihat #37](#entri-37) | Saran LLM diterapkan lewat `History.apply` (masuk log, bisa Undo & diekspor; batas outlier dihitung ulang IQR); `LLM_PROVIDER` = `google`/`openrouter`, bug `LLM_MODEL` kosong diperbaiki; `221` pytest & `AppTest` lulus | Berhasil | Uji dengan key asli, sertakan di PR `llm_suggest` (`Closes #25`) |
| 38 | 30 Nov 2026 | Berwyn | Claude (Opus 5.5) | Memperbaiki temuan review PR #56 (batas NaN, kolom/parameter null, kolom bernama angka, banner lama) | [lihat #38](#entri-38) | Normalisasi `kolom`/`parameter` null di `validate_suggestions`, `SYSTEM_PROMPT` menyebut `"(semua)"`, guard batas tak terhingga & reset banner di `app.py`, 11 tes regresi; `232` pytest & `AppTest` lulus | Berhasil | Push & minta review ulang Marshaniswah |
| 39 | 30 Nov 2026 | Berwyn | Claude (Opus 5.5) | Ringkasan teknik & pasangan sebelum/sesudah di atas PROMPT_LOG (#20) | [lihat #39](#entri-39) | Tabel 10 teknik dari Entri 1–38 dan 5 pasangan sebelum/sesudah yang tercatat, plus 1 baris BELUM ADA (constraint loader) | Berhasil | PR `Closes #20` |
| 40 | 1 Des 2026 | Naufal | Gemini 4 Neon | Membuat dataset kotor kecil `dirty_sales_id.csv` (#4), `data/README.md`, & tes pengunci | [lihat #40](#entri-40) | CSV 300 baris (`;`, desimal `,`, 5 duplikat, 3 outlier IQR, 4 format tanggal, tipe campur `13` gagal) + `data/README.md` + 2 tes (`234/234` total lulus) | Berhasil | Commit `PROMPT_LOG.md`, push & buka PR `#4` |
| 41 | 1 Des 2026 | Naufal | Gemini 4 Neon | Generator dataset kotor 50.000 baris (`scripts/generate_dirty_data.py`), dataset publik `titanic.csv`, & tes (#15) | [lihat #41](#entri-41) | Generator deterministik 50k (`~0,43` dtk, di-ignore git), benchmark load+profile+outlier `~1,08` dtk, `titanic.csv` (`891×15`), `data/README.md`, & 5 tes (`239/239` lulus) | Berhasil | Commit `PROMPT_LOG.md`, push `feat/naufal-generator-50k`, buka PR `#15` |
| 42 | 1 Des 2026 | Naufal | Gemini 4 Carbon / Neon | Merencanakan dan menulis uji silang antarmodul `src/cleaner.py` di `tests/test_crosstest_cleaner.py` (#19) | [lihat #42](#entri-42) | Rencana 6 kelompok uji silang → 14 tes (`loader`/`profiler`/`history`/`compare`/PyArrow/50k + 2 `xfail` kontrak `boolean` & `NaN`) hijau (`253` total) | Berhasil | Commit `PROMPT_LOG.md`, push PR `#62`, tempel tabel hasil di Issue `#19` |
| 43 | 1 Des 2026 | Berwyn | Claude (Opus 5.5) | Memperbaiki saran Kora AI yang tidak tepat (`standardize_text` tak muncul, `impute(mode)` pada tanggal/nama, `cap` pada outlier >10%) | [lihat #43](#entri-43) | 5 metrik teks baru di `build_summary`, aturan domain di `SYSTEM_PROMPT`, penjagaan kode `_terapkan_aturan_domain` + logging, 21 tes baru; `255` pytest lulus | Berhasil | PR ke `main` dari `fix/berwyn-llm-domain-rules` |
| 44 | 1 Des 2026 | Berwyn | Claude (Opus 5.5) | Menindaklanjuti PR #63 (saran UX Naufal, nomor entri) & 2 temuan uji silang `handle_outliers` dari PR #62 | [lihat #44](#entri-44) | Caption "bertahap" & label model di UI, `model_aktif()`, `handle_outliers` menolak kolom boolean & batas `NaN`, Entri 42 → 43; 17 tes baru, `277` pytest & `AppTest` lulus | Berhasil | Push ke `fix/berwyn-llm-domain-rules` (PR #63) |
| 45 | 1 Des 2026 | Marshaniswah | Gemini 4 Neon | Memperbaiki bug Undo menghapus sisa saran Kora AI di `app.py` (#58) | [lihat #45](#entri-45) | Menambahkan `ai_suggestion_stack` (snapshot deep copy per langkah) + helper `_pulihkan_saran_setelah_undo` (jaga field `model`, perbarui `notice`, tanpa panggil LLM ulang) + 4 tes unit/`AppTest` regresi (`295/295` pytest lulus) | Berhasil | Push `fix/marsha-undo-keep-ai`, buka PR `Closes #58` (reviewer: Naufal & Berwyn) |
| 46 | 1 Des 2026 | Naufal | Gemini 4 Carbon / Neon | Merencanakan & menjalankan verifikasi otomatis `T01–T24`, menyusun `TESTING.md` + `scripts/run_qa_t01_t24.py`, dan melengkapi `README.md` (#18) | [lihat #46](#entri-46) | Skrip `scripts/run_qa_t01_t24.py` (`24/24` lulus, `50k` `17,54` dtk, `0` secret), `TESTING.md` (`295` pytest + `T01–T24` + `B01–B06`), update seksi *Pengujian* & *Dataset* `README.md`, plus cek manual browser | Berhasil | Commit `PROMPT_LOG.md` & update manual browser, push `docs/naufal-testing`, buka PR `Closes #18` |
| 47 | 1 Des 2026 | Marshaniswah | Gemini 4 Neon | Audit kesiapan deploy Linux (Streamlit Community Cloud), jembatan aman `st.secrets` → `os.environ` di `app.py`, & panduan deployment (#26) | [lihat #47](#entri-47) | Audit path/aset/dependensi/`.gitignore` lolos; menambahkan `_sinkronkan_secrets_llm()` di `app.py` (whitelist 3 kunci LLM, dukung top-level & `[llm]`, aman tanpa `secrets.toml`) + 3 unit test (`298/298` pytest lulus) & panduan klik-demi-klik | Berhasil | Push `feat/marsha-deploy-cloud`, buka PR (`Part of #26`), lalu deploy & smoke test URL live di Streamlit Community Cloud |
| 48 | 1 Des 2026 | Marshaniswah | Gemini 4 Neon | Redesign editorial 12 slide presentasi (`docs/presentasi.pptx` & `.pdf`) berbasis referensi PDF, penyederhanaan poin keynote ±10 menit, & naskah (#22) | [lihat #48](#entri-48) | 12 slide editable beridentitas warna Kora + tipografi condensed (`Bahnschrift SemiBold Condensed` & `Segoe UI`), tata letak editorial variatif, Slide 6 khusus `LIVE DEMO`, data final `TESTING.md` (`298` pytest, `24/24`, `17,54s`), ekspor `presentasi.pdf`, & `naskah_presentasi.md` | Berhasil | Commit `PROMPT_LOG.md`, push `docs/marsha-presentasi`, buka PR `Closes #22` (reviewer: Berwyn & Naufal) |
| 49 | 1 Des 2026 | Marshaniswah | Gemini 4 Neon | Finalisasi `README.md` (fitur, screenshot, alat LLM, live URL, dokumen proyek) & uji `git clone` bersih di folder temporer (#21) | [lihat #49](#entri-49) | Seluruh seksi `README.md` final tanpa placeholder (`18/18` tautan & gambar internal valid); uji clone bersih (`venv` baru → `pip install -r requirements.txt` → `298 passed` `10,52s` → `app.py` start `0` error) | Berhasil | Commit `PROMPT_LOG.md`, push `docs/marsha-readme-final`, buka PR `Closes #21` (reviewer: Naufal & Berwyn) |

## Detail

### Entri 1
- **Tanggal:** 26 Nov 2026
- **Anggota:** Berwyn Izzut Taghyir
- **Alat LLM:** Claude (Claude Code, model Opus 5.5)
- **Teknik:** Role prompting, Context setting, Constraint prompting, Output formatting
- **Tujuan prompt:** membuat fungsi `impute` di `src/cleaner.py` sebagai fungsi murni sesuai kontrak SPEC.md, beserta unit test pytest
- **Prompt lengkap:**
  ```
  Kamu adalah senior Python developer yang ahli pandas dan menulis kode yang mudah diuji.

  KONTEKS
  Kami membuat aplikasi Streamlit "Asisten Pembersihan Data". Logika ada di
  folder src/ dan TIDAK boleh mengimpor streamlit. File yang sedang dibuat:
  src/cleaner.py. Kontrak dari SPEC.md:
    impute(df: pd.DataFrame, col: str, strategy: str) -> pd.DataFrame
    strategy: "mean" | "median" | "mode" | "drop"

  BATASAN
  - Python <versi>, pandas <versi>, tanpa library lain.
  - Fungsi murni: jangan mengubah df input; kerjakan pada df.copy().
  - mean/median hanya untuk kolom numerik; selain itu raise ValueError
    berbahasa Indonesia, mis. "Kolom 'kota' bukan numerik, gunakan modus".
  - Kolom tidak ada -> raise KeyError berbahasa Indonesia.
  - strategy tidak dikenal -> raise ValueError.
  - mode: jika modus tidak ada (kolom semua NaN), kembalikan salinan tanpa perubahan.
  - drop: hapus baris yang NaN di kolom tersebut, lalu reset_index(drop=True).
  - Sertakan type hints dan docstring berbahasa Indonesia.

  OUTPUT
  1) Isi src/cleaner.py (import + fungsi impute saja).
  2) tests/test_cleaner.py dengan pytest: kasus mean, median, mode, drop,
     kolom teks + mean (error), kolom tidak ada, dan tes bahwa df input tidak berubah.
  Tanpa penjelasan panjang.
  ```
- **Ringkasan respons:** LLM menulis `src/cleaner.py` berisi `impute` (validasi kolom & strategi, `df.copy()`, mean/median hanya untuk kolom numerik, modus mengembalikan salinan bila kolom semua NaN, drop + `reset_index(drop=True)`) serta `src/__init__.py` kosong agar `src` bisa diimpor. `tests/test_cleaner.py` berisi tes mean, median, mode, drop, mean pada kolom teks, kolom tidak ada, ditambah dua tes di luar daftar (strategi tidak dikenal, modus pada kolom semua NaN), dan tes "input tidak berubah" untuk keempat strategi. Hasil `python -m pytest tests/test_cleaner.py`: 12 passed.
- **Hasil:** Berhasil
- **Analisis error (jika ada):** placeholder `<versi>` untuk Python dan pandas terkirim tanpa diisi; kode diuji dengan versi yang terpasang di laptop (Python 3.15.2, pandas 3.1.1). Versi final perlu dikunci di `requirements.txt`.
- **Modifikasi manual:** belum ada
- **Tindak lanjut:** isi versi di `requirements.txt`; lanjut prompt `drop_duplicates`
- **Commit terkait:** `02fa076` feat: implement mean, median, mode imputation

### Entri 2
- **Tanggal:** 26 Nov 2026
- **Anggota:** Berwyn Izzut Taghyir
- **Alat LLM:** Claude (Claude Code, model Opus 5.5)
- **Teknik:** Context setting, Constraint prompting, Output formatting
- **Tujuan prompt:** menambahkan `drop_duplicates(df, subset=None)` ke `src/cleaner.py` dengan gaya yang sama seperti `impute`, tanpa LLM menulis ulang fungsi yang sudah ada
- **Prompt lengkap:**
  ```
  Berikut isi src/cleaner.py saat ini:

  """Aksi pembersihan data (F4). Semua fungsi murni: input tidak pernah diubah."""

  from __future__ import annotations

  import pandas as pd
  from pandas.api.types import is_numeric_dtype

  STRATEGI_IMPUTASI = ("mean", "median", "mode", "drop")


  def impute(df: pd.DataFrame, col: str, strategy: str) -> pd.DataFrame:
      """Mengisi atau membuang nilai kosong (NaN) pada satu kolom.

      Args:
          df: DataFrame sumber. Tidak diubah.
          col: Nama kolom yang diimputasi.
          strategy: "mean" atau "median" (khusus kolom numerik), "mode"
              (semua tipe), atau "drop" (hapus baris yang kosong di kolom ini).

      Returns:
          DataFrame baru hasil imputasi. Untuk "drop", indeks di-reset.
          Untuk "mode" pada kolom tanpa modus (semua NaN), dikembalikan
          salinan tanpa perubahan.

      Raises:
          KeyError: Kolom tidak ada di DataFrame.
          ValueError: Strategi tidak dikenal, atau mean/median pada kolom
              non-numerik.
      """
      if col not in df.columns:
          raise KeyError(f"Kolom '{col}' tidak ditemukan di data")
      if strategy not in STRATEGI_IMPUTASI:
          raise ValueError(
              f"Strategi '{strategy}' tidak dikenal, pilih salah satu: "
              + ", ".join(STRATEGI_IMPUTASI)
          )

      hasil = df.copy()

      if strategy == "drop":
          return hasil.dropna(subset=[col]).reset_index(drop=True)

      if strategy in ("mean", "median"):
          if not is_numeric_dtype(hasil[col]):
              raise ValueError(f"Kolom '{col}' bukan numerik, gunakan modus")
          nilai = hasil[col].mean() if strategy == "mean" else hasil[col].median()
      else:
          modus = hasil[col].mode(dropna=True)
          if modus.empty:
              return hasil
          nilai = modus.iloc[0]

      hasil[col] = hasil[col].fillna(nilai)
      return hasil

  Tambahkan fungsi drop_duplicates(df, subset=None) -> pd.DataFrame dengan gaya
  yang sama (fungsi murni, docstring, pesan error Indonesia). subset boleh None
  (semua kolom) atau list nama kolom; jika ada kolom di subset yang tidak ada,
  raise KeyError yang menyebut nama kolomnya. Pertahankan baris pertama (keep="first")
  dan reset_index(drop=True).

  Format jawaban: HANYA fungsi baru dan tes pytest baru untuk ditambahkan,
  jangan menulis ulang fungsi yang sudah ada.
  ```
- **Ringkasan respons:** LLM hanya memberikan fungsi `drop_duplicates` (docstring, `df.copy()`, `KeyError` yang menyebut semua kolom subset yang hilang, `keep="first"`, `reset_index(drop=True)`) dan 6 tes baru: semua kolom, subset + baris pertama dipertahankan, tanpa duplikat, kolom subset tidak ada, serta input tidak berubah untuk `subset=None` dan `["id"]`. Di luar permintaan, LLM menambahkan normalisasi `subset` berupa string menjadi list (agar `"id"` tidak diperiksa per huruf) dan memberi tahu bahwa baris itu boleh dihapus. LLM juga mengingatkan agar baris import di tes diubah menjadi `from src.cleaner import drop_duplicates, impute`. Hasil `python -m pytest tests/test_cleaner.py`: 18 passed.
- **Hasil:** Berhasil
- **Analisis error (jika ada):** tidak ada error. Dibanding Entri 1, menempelkan isi file saat ini + membatasi format jawaban membuat LLM tidak menulis ulang `impute`, sehingga diff hanya berisi fungsi baru.
- **Modifikasi manual:** tidak ada; kode ditempel apa adanya, normalisasi `subset` string dipertahankan
- **Tindak lanjut:** PR `feat/berwyn-drop-duplicates` → `main` dengan `Closes #6`; lanjut `handle_outliers` (#7)
- **Commit terkait:** `76931ad` feat: add drop_duplicates to cleaner

### Entri 3
- **Tanggal:** 26 Nov 2026, 19.27 WIB
- **Anggota:** Marshaniswah
- **Alat LLM:** Gemini 4 Neon
- **Teknik:** Role prompting, Context setting, Constraint prompting, Output formatting
- **Tujuan prompt:** menyusun `SPEC.md` lengkap 9 bagian untuk aplikasi Asisten Pembersihan Data berdasarkan Bagian 1.1–1.3 dan 2.2–2.4 dokumen rencana serta kontrak `cleaner.py` yang disepakati
- **Prompt lengkap:**
  ```
  Kamu adalah product owner berpengalaman untuk aplikasi data berbasis Python.

  Susun SPEC.md untuk aplikasi "Asisten Pembersihan Data" (Streamlit + pandas)
  berdasarkan bahan berikut:
  < @Rencana Proyek Praktikum Vibe CodingBagian 1.1–1.3 dan 2.2–2.4 dokumen rencana>

  Kontrak cleaner yang disepakati dengan Prompt Engineer:
  impute(df, col, strategy)                       strategy: mean | median | mode | drop
  drop_duplicates(df, subset=None)
  handle_outliers(df, col, lower, upper, action)  action: remove | cap
  standardize_text(df, col, lower=True, strip=True)
  convert_type(df, col, target) -> (df_baru, n_gagal)   target: int | float | datetime | str

  Isi wajib SPEC.md (pakai heading ini):
  1. Tujuan aplikasi
  2. Pengguna sasaran
  3. Fitur wajib (F1–F6) dan fitur opsional
  4. Alur pengguna (langkah bernomor)
  5. Struktur data (df_original, df_current, history/Step, laporan kualitas)
  6. Kontrak fungsi per modul (tabel: modul | fungsi | parameter | kembalian | error)
  7. Acceptance criteria (AC1–AC3)
  8. Batasan teknis (Python, library, .env, data asli tidak boleh berubah)
  9. Di luar ruang lingkup

  Jangan menambah fitur yang tidak ada di bahan. Tulis dalam bahasa Indonesia, format Markdown.
  ```
- **Ringkasan respons:** LLM membaca dokumen PDF rencana proyek di workspace, lalu menulis `SPEC.md` 9 bagian berbahasa Indonesia dengan kontrak `cleaner.py` terbaru (`handle_outliers` menerima `lower, upper` dan `convert_type` mengembalikan `(df_baru, n_gagal)`), tanpa menambah fitur di luar bahan.
- **Hasil:** Berhasil
- **Analisis error (jika ada):** saat membuat PR #28 terjadi add/add conflict pada `SPEC.md` karena PR #27 (`docs/berwyn-prompt-log`) lebih dulu ter-merge ke `main` dengan draf `SPEC.md` lama. Diselesaikan dengan merge `origin/main` ke `docs/marsha-spec` dan mempertahankan versi PO (`--ours`).
- **Modifikasi manual:** pengecekan isi 9 bagian dan penyelesaian merge conflict di `docs/marsha-spec` (`f7cd535`).
- **Tindak lanjut:** merge PR #28 ke `main`, lalu lanjut Issue #3 (`requirements.txt` + kerangka `app.py`).
- **Commit terkait:** `dd40943` docs: add initial project specification (merge PR #28: `0b47c32`)

### Entri 4
- **Tanggal:** 27 Nov 2026, 13.54 WIB
- **Anggota:** Marshaniswah
- **Alat LLM:** Gemini 4 Neon
- **Teknik:** Prompt singkat (mengandalkan konteks sesi sebelumnya)
- **Tujuan prompt:** mengerjakan Issue #3 (`requirements.txt` versi dipin + kerangka `app.py` dengan stub seluruh modul sesuai kontrak `SPEC.md`)
- **Prompt lengkap:**
  ```
  03 dulu
  ```
  *(Dikirim pada sesi yang sama setelah membaca `gh issue view 3`, `SPEC.md`, dan dokumen rencana proyek Bagian 2.1–2.3.)*
- **Ringkasan respons:** LLM mengecek versi paket di PyPI yang kompatibel lintas Python 3.11–3.15 (menyesuaikan `pandas==3.1.1` yang dipakai Berwyn), menulis `requirements.txt` versi dipin (`streamlit==1.67.0`, `pandas==3.1.1`, `numpy==2.5.5`, `openpyxl==3.1.5`, `pytest==9.2.0`, `python-dotenv==1.2.4`), serta membuat kerangka `app.py` 7 bagian UI dengan stub seluruh modul (`loader`, `profiler`, `cleaner`, `history`, `compare`) sesuai `SPEC.md`. Instalasi bersih di `.venv` berhasil tanpa konflik dan `pytest` lulus 18/18 tes.
- **Hasil:** Berhasil
- **Analisis error (jika ada):** karena prompt sangat singkat tanpa batasan versi API Streamlit terbaru, `app.py` memakai `use_container_width=True` yang memunculkan peringatan deprecation di Streamlit 1.67 saat diverifikasi dengan `AppTest` (dan timeout default 3 detik pada cold start Windows diatasi dengan `default_timeout=30`).
- **Modifikasi manual:** mengganti seluruh 6 pemanggilan `use_container_width=True` di `app.py` menjadi `width="stretch"`, lalu memverifikasi ulang `AppTest` dan `pytest` hingga nol error dan nol peringatan deprecation.
- **Tindak lanjut:** commit `PROMPT_LOG.md`, push branch `feat/marsha-setup`, dan buka PR ke `main` dengan `Closes #3` (reviewer: Berwyn).
- **Commit terkait:** `eee056c` feat: add pinned requirements and app.py skeleton with stubs

### Entri 5
- **Tanggal:** 27 Nov 2026, 14.26 WIB
- **Anggota:** Marshaniswah
- **Alat LLM:** Gemini 4 Neon
- **Teknik:** Prompt singkat (mengandalkan konteks sesi sebelumnya)
- **Tujuan prompt:** mengimplementasikan `load_file(file, filename, sep=None, decimal=None, encoding=None)` dan `LoadError` di `src/loader.py` beserta unit test `tests/test_loader.py` sesuai kontrak `SPEC.md` bagian 6 dan Issue #10
- **Prompt lengkap:**
  ```
  lanjut issue ke #10
  ```
  *(Dikirim pada sesi yang sama setelah `SPEC.md` bagian 6 dan hasil `gh issue view 10` tersedia di konteks percakapan.)*
- **Ringkasan respons:** LLM menulis `src/loader.py` (deteksi ekstensi `.csv`/`.xlsx` via `openpyxl`, fallback encoding `utf-8` → `utf-8-sig` dengan penanganan BOM → `latin-1`, deteksi delimiter otomatis `sep=None, engine="python"`, opsi desimal koma termasuk ribuan Indonesia `"1.234,5"` tanpa mengubah tanggal bertitik, dan `LoadError` untuk file kosong/rusak/format salah) serta 15 unit test di `tests/test_loader.py`. Pada run pertama 32/33 tes lulus dan 1 tes gagal (`test_load_csv_satu_kolom_sep_otomatis`). Setelah perbaikan guard delimiter, 33/33 tes lulus — namun review PR #35 (lihat Entri 6) menemukan 4 kasus edge case tambahan yang tidak tercakup tes awal.
- **Hasil:** Berhasil sebagian (1 edge case gagal pada run pertama, dan 4 kasus data berubah diam-diam baru ditemukan saat review PR #35)
- **Analisis error (jika ada):** pada CSV satu kolom (`kota\nBandung\nSurabaya\n`) tanpa karakter delimiter standar, `csv.Sniffer` yang dipakai `pd.read_csv(..., sep=None, engine="python")` keliru menebak huruf `'t'` sebagai delimiter sehingga header `"kota"` terpecah menjadi `['ko', 'a']`. Pelajaran: prompt singkat tanpa daftar edge case eksplisit melewatkan beberapa kasus format Indonesia dan CSV satu kolom berkoma (ditindaklanjuti di Entri 6).
- **Modifikasi manual:** menambahkan pemeriksaan `DELIMITER_UMUM = (",", ";", "\t", "|")` pada baris header sebelum memakai `sep=None, engine="python"`.
- **Tindak lanjut:** merge `origin/main` (PR #34) ke `feat/marsha-loader`, buka PR #35, lalu perbaiki temuan review di Entri 6.
- **Commit terkait:** `d20cf1e` feat: implement csv and excel loader with encoding fallback

### Entri 6
- **Tanggal:** 27 Nov 2026, 14.47 WIB
- **Anggota:** Marshaniswah
- **Alat LLM:** Gemini 4 Neon
- **Teknik:** Iterative refinement, Context setting, Few-shot prompting (menyertakan contoh input gagal & output yang diharapkan dari hasil review PR #35)
- **Tujuan prompt:** memperbaiki 4 bug perubahan data diam-diam dan 2 catatan minor hasil review Berwyn pada PR #35 (`src/loader.py`, `tests/test_loader.py`, dan `SPEC.md`)
- **Prompt lengkap:**
  ```
  Terima kasih, struktur loader dan tesnya sudah rapi. Sebelum merge, ada beberapa kasus yang membuat data berubah diam-diam tanpa error. Semua di bawah sudah saya coba langsung di branch feat/marsha-loader. Tes yang ada tetap lulus karena tidak mencakup kasus-kasus ini.
  Perlu diperbaiki
  1. Angka ribuan tanpa desimal terbaca 1000× lebih kecil (_muat_csv)
  load_file(io.BytesIO(b"a;b\n1.000;x\n2.000;y\n"), "x.csv", decimal=",") # kolom a = [1.0, 2.0] (float64), seharusnya [1000, 2000]
  read_csv(..., decimal=",") dengan engine python tetap mengurai "1.000" sebagai float bertitik desimal. Akibatnya kolom sudah numerik sebelum _konversi_ribuan_desimal_koma sempat jalan.
  2. Kolom campuran ribuan dan desimal biasa tetap jadi teks (_konversi_ribuan_desimal_koma)
  load_file(io.BytesIO(b"a;b\n1.234,5;x\n2,5;y\n"), "x.csv", decimal=",") # kolom a bertipe str: ['1.234,5', '2.5']
  read_csv sudah mengubah "2,5" menjadi "2.5" di kolom object. "2.5" tidak cocok dengan _POLA_ANGKA_ID, sehingga syarat .all() gagal dan seluruh kolom dilewati. Kasus yang sama terjadi pada "-1.234,5" bersama "+2,0". Ini justru bentuk data harga yang paling umum.
  Usulan untuk #1 dan #2: bila desimal == ",", baca CSV dengan dtype=str. Setelah itu _konversi_ribuan_desimal_koma melihat semua nilai dalam format aslinya. Tambahkan tes untuk kedua contoh di atas.
  3. Fallback CSV satu kolom (sep=",") memecah nilai berkoma
  load_file(io.BytesIO(b"harga\n1,5\n2,5\n"), "x.csv", decimal=",") # harga = [5, 5] dengan index 1, 2
  load_file(io.BytesIO(b"nama\nBudi, Ani\n"), "x.csv") # nama = [' Ani'], "Budi" hilang menjadi index
  Header hanya punya 1 field, sedangkan baris data punya 2 field. Pandas lalu menjadikan field pertama sebagai index. Usulan: untuk header tanpa delimiter umum, baca dengan index_col=False atau dengan pemisah yang tidak muncul di data, lalu tambahkan tes nilai berkoma.
  4. File Windows-1252 terbaca sebagai latin-1, karakter rusak (URUTAN_ENCODING)
  File cp1252 berisi "Kopi – Toraja" dimuat menjadi 'Kopi \x96 Toraja'. latin-1 selalu berhasil, tetapi byte 0x80–0x9F dipetakan ke karakter kontrol, bukan ke – “ ” ’ €. Padahal CSV hasil ekspor Excel di Windows umumnya memakai cp1252. Usulan: coba cp1252 sebelum latin-1 (rencana bagian 2.5 menyebut Windows-1252), lalu sesuaikan urutan di SPEC.md.
  Catatan kecil (tidak memblokir)
  Saat csv.Sniffer gagal, kode langsung kembali ke sep="," tanpa pemberitahuan. File bertitik koma bisa terbaca sebagai satu kolom gabungan. Lebih aman memilih delimiter dari DELIMITER_UMUM yang paling sering muncul di header.
  utf-8-sig di dalam loop tidak pernah terpakai: kasus BOM sudah ditangani di atasnya, dan utf-8-sig hanya berhasil jika utf-8 juga berhasil. raise LoadError encoding di akhir juga tidak terjangkau karena latin-1 selalu berhasil.
  Setelah poin 1–4 diperbaiki dan tesnya ditambahkan, saya review ulang.

  perbaikin ini dulu ya yg pr35
  ```
- **Ringkasan respons:** LLM menerapkan seluruh 4 perbaikan wajib dan 2 catatan minor: (1–2) saat `desimal == ","`, `pd.read_csv` membaca dengan `dtype=str` agar format asli (`"1.000"`, `"1.234,5"`, `"2,5"`, `"-1.234,5"`, `"+2,0"`) utuh sebelum dikonversi oleh `_konversi_ribuan_desimal_koma`; (3) CSV satu kolom dibaca dengan karakter pemisah kontrol yang tidak muncul di teks (`\x1f`, dkk.) agar nilai berkoma (`"1,5"`, `"Budi, Ani"`) tidak terpecah atau masuk index; (4) urutan encoding otomatis diubah menjadi BOM `utf-8-sig` / `utf-8` → `cp1252` → `latin-1` (menghapus dead code `utf-8-sig` di loop & `LoadError` tak terjangkau) sekaligus memperbarui `SPEC.md`; (5) fallback saat `csv.Sniffer` gagal memilih delimiter terbanyak pada header. Ditambahkan 5 tes regresi baru di `tests/test_loader.py` (total 20 tes loader). Hasil `python -m pytest -v`: 38 passed dalam 4,34 detik; muat 50.000 baris selesai dalam 0,75 detik (`id: int64`, `harga: float64`).
- **Hasil:** Berhasil
- **Analisis error (jika ada):** keempat bug sebelumnya terjadi diam-diam karena `read_csv(..., decimal=",")` tetap mengubah sebagian angka sebelum konversi ribuan, fallback `sep=","` pada 1 kolom menggeser nilai sebelum koma ke index, dan `latin-1` selalu berhasil sehingga byte Windows-1252 (`0x80–0x9F`) berubah jadi karakter kontrol. Menyertakan contoh input gagal dan analisis akar penyebab pada prompt membuat perbaikan langsung tepat sasaran dalam satu iterasi.
- **Modifikasi manual:** tidak ada perubahan tambahan setelah seluruh 38 tes dan uji 50.000 baris lulus.
- **Tindak lanjut:** push commit perbaikan + `PROMPT_LOG.md` ke `feat/marsha-loader` dan balas review Berwyn di PR #35 untuk review ulang.
- **Commit terkait:** `76f3fb9` fix: handle thousands-only decimals, single-column commas, and cp1252 in loader

### Entri 7
- **Tanggal:** 26 Nov 2026
- **Anggota:** Berwyn Izzut Taghyir
- **Alat LLM:** Claude (Claude Code, model Opus 5.5)
- **Teknik:** Chain of thought, Context setting, Constraint prompting
- **Tujuan prompt:** membuat `handle_outliers(df, col, lower, upper, action)` di `src/cleaner.py`, dengan meminta LLM menjelaskan dulu perlakuan NaN, input tidak valid, dan daftar tes sebelum menulis kode
- **Prompt lengkap:**
  ```
  Kontrak (dari SPEC.md):
    handle_outliers(df, col, lower, upper, action) -> pd.DataFrame
    action: "remove" (hapus baris di luar [lower, upper]) | "cap" (clip ke batas)
  Batas lower/upper dihitung modul lain (IQR/z-score) dan dikirim sebagai angka.

  Sebelum menulis kode, sebutkan dulu dalam poin singkat:
  1. Bagaimana NaN diperlakukan pada remove dan cap (usulan: NaN dibiarkan).
  2. Apa yang terjadi jika lower > upper atau kolom bukan numerik.
  3. Tes apa saja yang dibutuhkan.
  Setelah itu tulis fungsinya dengan gaya yang sama seperti kode berikut, beserta tesnya:

  """Aksi pembersihan data (F4). Semua fungsi murni: input tidak pernah diubah."""

  from __future__ import annotations

  import pandas as pd
  from pandas.api.types import is_numeric_dtype

  STRATEGI_IMPUTASI = ("mean", "median", "mode", "drop")


  def impute(df: pd.DataFrame, col: str, strategy: str) -> pd.DataFrame:
      """Mengisi atau membuang nilai kosong (NaN) pada satu kolom.

      Args:
          df: DataFrame sumber. Tidak diubah.
          col: Nama kolom yang diimputasi.
          strategy: "mean" atau "median" (khusus kolom numerik), "mode"
              (semua tipe), atau "drop" (hapus baris yang kosong di kolom ini).

      Returns:
          DataFrame baru hasil imputasi. Untuk "drop", indeks di-reset.
          Untuk "mode" pada kolom tanpa modus (semua NaN), dikembalikan
          salinan tanpa perubahan.

      Raises:
          KeyError: Kolom tidak ada di DataFrame.
          ValueError: Strategi tidak dikenal, atau mean/median pada kolom
              non-numerik.
      """
      if col not in df.columns:
          raise KeyError(f"Kolom '{col}' tidak ditemukan di data")
      if strategy not in STRATEGI_IMPUTASI:
          raise ValueError(
              f"Strategi '{strategy}' tidak dikenal, pilih salah satu: "
              + ", ".join(STRATEGI_IMPUTASI)
          )

      hasil = df.copy()

      if strategy == "drop":
          return hasil.dropna(subset=[col]).reset_index(drop=True)

      if strategy in ("mean", "median"):
          if not is_numeric_dtype(hasil[col]):
              raise ValueError(f"Kolom '{col}' bukan numerik, gunakan modus")
          nilai = hasil[col].mean() if strategy == "mean" else hasil[col].median()
      else:
          modus = hasil[col].mode(dropna=True)
          if modus.empty:
              return hasil
          nilai = modus.iloc[0]

      hasil[col] = hasil[col].fillna(nilai)
      return hasil

  def drop_duplicates(
      df: pd.DataFrame, subset: list[str] | None = None
  ) -> pd.DataFrame:
      """Menghapus baris duplikat dan mempertahankan kemunculan pertama.

      Args:
          df: DataFrame sumber. Tidak diubah.
          subset: Daftar nama kolom acuan duplikat. ``None`` berarti
              seluruh kolom dibandingkan.

      Returns:
          DataFrame baru tanpa baris duplikat, dengan indeks di-reset.

      Raises:
          KeyError: Ada kolom di ``subset`` yang tidak ditemukan di data.
      """
      if isinstance(subset, str):
          subset = [subset]
      if subset is not None:
          hilang = [c for c in subset if c not in df.columns]
          if hilang:
              raise KeyError(
                  "Kolom tidak ditemukan di data: "
                  + ", ".join(f"'{c}'" for c in hilang)
              )

      hasil = df.copy()
      return hasil.drop_duplicates(subset=subset, keep="first").reset_index(drop=True)
  ```
- **Ringkasan respons:** LLM menjawab rencana lebih dulu:
  1. NaN tidak dianggap outlier. Pada `remove` baris NaN tidak dihapus, pada `cap` `clip()` membiarkan NaN. Batas bersifat inklusif.
  2. `lower > upper`, kolom non-numerik, dan aksi tidak dikenal memicu `ValueError`; kolom tidak ada memicu `KeyError`. Semua validasi dilakukan sebelum `df.copy()`.
  3. Daftar tes: remove, cap, NaN dibiarkan, batas inklusif, kolom `Int64` dengan NA, empat kasus error, dan input tidak berubah.

  Setelah itu LLM menulis `AKSI_OUTLIER` + `handle_outliers` (remove memakai mask lalu `reset_index(drop=True)`, cap memakai `clip(lower, upper)`) dan 12 tes baru. LLM juga mencatat bahwa `cap` pada kolom integer dengan batas desimal mengubah kolom menjadi float. Hasil `python -m pytest tests/test_cleaner.py`: 30 passed.
- **Hasil:** Berhasil
- **Analisis error (jika ada):** saat LLM menguji draf pertamanya, `remove` pada kolom nullable `Int64` ikut membuang baris `<NA>`. Penyebabnya, perbandingan dengan `pd.NA` menghasilkan NA, bukan False, dan pandas memperlakukan NA di mask sebagai baris yang tidak dipilih. LLM memperbaikinya dengan `.fillna(False)` pada mask dan menambahkan tes `test_handle_outliers_remove_nullable_int`. Langkah "sebutkan rencana dulu" (chain of thought) membuat kasus NaN dipikirkan sejak awal, sehingga bug ini tertangkap sebelum kode ditempel ke repo.
- **Modifikasi manual:** tidak ada; kode dan tes ditempel apa adanya
- **Tindak lanjut:** PR `feat/berwyn-handle-outliers` → `main` dengan `Closes #7`; lanjut `standardize_text` (#8)
- **Commit terkait:** `be4bddd` feat: add outlier capping and removal

### Entri 8
- **Tanggal:** 27 Nov 2026
- **Anggota:** Berwyn Izzut Taghyir
- **Alat LLM:** Claude (chat baru tanpa konteks proyek)
- **Teknik:** — (baseline tanpa teknik, sebagai pembanding Entri 9)
- **Tujuan prompt:** melihat hasil LLM bila hanya diberi permintaan singkat tanpa contoh, batasan, maupun konteks proyek
- **Prompt lengkap:**
  ```
  Buat fungsi standardize_text(df, col, lower=True, strip=True) di pandas
  untuk merapikan teks.
  ```
- **Ringkasan respons:** Merapikan teks pada satu atau beberapa kolom DataFrame.

  Diuji di Google Colab pada `pd.DataFrame({"kota": ["  JAKARTA ", "jakarta", "Jakarta   Selatan", None, 123]})`:
  ```
  Hasil:
  ['jakarta', 'jakarta', 'jakarta selatan', <NA>, '123']
  baris 0: OK   dapat='jakarta'  harapan='jakarta'
  baris 1: OK   dapat='jakarta'  harapan='jakarta'
  baris 2: OK   dapat='jakarta selatan'  harapan='jakarta selatan'
  baris 3: OK   dapat=<NA>  harapan=None
  baris 4: OK   dapat='123'  harapan='123'
  Input tidak berubah: True
  Hasil objek baru  : True
  ```
- **Hasil:** Berhasil (5/5 contoh sesuai harapan, input tidak berubah)
- **Analisis error (jika ada):** tidak ada error pada data uji. Namun prompt tidak menyebut perilaku `strip=False`, angka di kolom float (`123.0`), kolom yang tidak ada, maupun gaya `src/cleaner.py`, dan respons tidak menyertakan tes. Jadi hasil yang benar ini belum terkunci: perilaku di luar 5 contoh tadi belum diketahui. Nilai kosong muncul sebagai `<NA>` (tipe string pandas), bukan `NaN` seperti fungsi cleaner lain.
- **Modifikasi manual:** tidak ada; kode hanya diuji di Colab, tidak dimasukkan ke repo
- **Tindak lanjut:** tulis ulang prompt dengan contoh input → output wajib, aturan `lower=False`/`strip=False`, dan permintaan tes (Entri 9)
- **Commit terkait:** — (tidak di-commit; hanya pembanding)

### Entri 9
- **Tanggal:** 27 Nov 2026
- **Anggota:** Berwyn Izzut Taghyir
- **Alat LLM:** Claude (Claude Code, model Opus 5.5)
- **Teknik:** Few-shot, Constraint prompting, Context setting
- **Tujuan prompt:** memperbaiki prompt Entri 8 agar perilaku `standardize_text` dikunci dengan contoh wajib dan tes pytest, sesuai gaya `src/cleaner.py`
- **Prompt lengkap:**
  ```
  Tulis standardize_text(df, col, lower=True, strip=True) -> pd.DataFrame
  untuk src/cleaner.py (fungsi murni, gaya sama dengan kode di bawah).

  Contoh yang HARUS dipenuhi (lower=True, strip=True):
    "  JAKARTA "          -> "jakarta"
    "Jakarta   Selatan"   -> "jakarta selatan"   (spasi ganda jadi satu)
    None / NaN            -> tetap NaN (bukan string "nan")
    123 (angka)           -> "123"
  Jika lower=False: "  JAKARTA " -> "JAKARTA".
  Jika strip=False: spasi awal/akhir dibiarkan, tetapi spasi ganda di tengah tetap dirapikan.

  Sertakan tes pytest untuk setiap contoh di atas.
  ```
- **Ringkasan respons:** LLM menulis `standardize_text` (validasi kolom dengan `KeyError`, `df.copy()`, nilai kosong tetap NaN, regex `(?<=\S)\s+(?=\S)` untuk merapikan spasi di tengah teks tanpa menyentuh spasi awal/akhir saat `strip=False`) dan helper `_ke_teks` agar angka di kolom float (`123.0`) menjadi `"123"`. LLM juga menulis 10 tes pytest: satu untuk tiap contoh wajib, kolom float bulat, `lower=False`, `strip=False`, kolom tidak ada, dan input tidak berubah. Hasil `python -m pytest tests/test_cleaner.py`: 40 passed; 50.000 baris diproses dalam ±0,04 detik.
- **Hasil:** Berhasil
- **Analisis error (jika ada):** prompt menyebut "kode di bawah", tetapi kodenya tidak ikut terkirim; LLM mengambil gaya dari `src/cleaner.py` yang sudah ada di repo. **Perbandingan dengan Entri 8:** pada 5 contoh data `kota`, kedua versi sama-sama benar. Bedanya, prompt 8 hanya menghasilkan fungsi tanpa jaminan. Prompt 9 (few-shot + constraint) membuat perilaku tepi dinyatakan eksplisit dan diuji: `strip=False`, angka float, kolom tidak ada, input tidak berubah. Prompt 9 juga membuat NaN konsisten dengan fungsi cleaner lain.
- **Modifikasi manual:** tidak ada; kode dan tes ditempel apa adanya (hanya beda baris kosong)
- **Tindak lanjut:** commit di `feat/berwyn-standardize-text`, PR ke `main` dengan `Closes #8`; lanjut `convert_type` (#9)
- **Commit terkait:** `f4c5318` feat: add standardize_text to cleaner

### Entri 10
- **Tanggal:** 27 Nov 2026, 18.53 WIB
- **Anggota:** Marshaniswah
- **Alat LLM:** Gemini 4 Neon
- **Teknik:** Role prompting, Context setting, Few-shot prompting, Constraint prompting, Output formatting
- **Tujuan prompt:** mengimplementasikan `Step` dan `History` (`apply`, `undo`, `to_log`, `to_pandas_script`) di `src/history.py` beserta unit test `tests/test_history.py` sesuai kontrak `SPEC.md` dan Issue #11
- **Prompt lengkap:**
  ```
  Kamu adalah senior Python developer yang ahli pandas dan clean architecture.

  KONTEKS
  Proyek Streamlit "Asisten Pembersihan Data". Modul src/history.py harus mengikuti
  kontrak SPEC.md:
  - Step(action, column, params, rows_before, rows_after, timestamp)
  - History: apply(df, step) -> pd.DataFrame, undo() -> pd.DataFrame,
    to_log() -> list[dict], to_pandas_script() -> str
  Kontrak src/cleaner.py yang dipakai oleh History.apply:
  - impute(df, col, strategy)
  - drop_duplicates(df, subset=None)
  - handle_outliers(df, col, lower, upper, action)
  - standardize_text(df, col, lower=True, strip=True)
  - convert_type(df, col, target) -> (df_baru, n_gagal)

  CONTOH KELUARAN to_pandas_script()
  Input langkah:
  1) Step(action="impute", column="umur", params={"strategy": "median"})
  2) Step(action="drop_duplicates", column=None, params={"subset": ["id"]})
  Output skrip harus valid dijalankan ulang pada df awal dan menghasilkan
  DataFrame yang sama persis.

  BATASAN
  - Python 3.12, pandas 3.1.1, tanpa library di luar stdlib & pandas.
  - DILARANG mengimpor streamlit.
  - Jangan mengubah df input (simpan salinan untuk undo).
  - Jika aksi di apply() gagal (raise error), state History tidak boleh berubah.
  - Jika undo() dipanggil saat riwayat kosong, raise IndexError berbahasa Indonesia.
  - Sertakan type hints dan docstring bahasa Indonesia.

  FORMAT JAWABAN
  Berikan hanya isi src/history.py dan tests/test_history.py (minimal uji apply,
  undo, undo saat kosong, aksi gagal tidak merusak state, to_log, dan eksekusi
  skrip hasil to_pandas_script menghasilkan DataFrame identik).
  ```
- **Ringkasan respons:** LLM menulis `src/history.py` (`Step` dataclass + `History` dengan `apply`, `undo`, `to_log`, `to_pandas_script`, dispatch dinamis ke `src.cleaner` serta opsi injeksi `cleaner_funcs`, atomik saat aksi gagal, tanpa impor `streamlit`) dan `tests/test_history.py` (9 unit test mencakup seluruh kontrak, undo kosong, aksi gagal tidak merusak state, eksekusi skrip reproduksi `pd.testing.assert_frame_equal`, serta simulasi 3 aksi cleaner lain). Hasil `python -m pytest -v`: 47 passed dalam 3,42 detik pada percobaan pertama.
- **Hasil:** Berhasil
- **Analisis error (jika ada):** tidak ada error saat pengujian awal dengan `fake_*`, tetapi review PR #37 menemukan bahwa penulisan ulang logika `standardize_text` dan `convert_type` di `to_pandas_script()` menghasilkan perbedaan dtype/angka dibanding `src.cleaner` asli (ditindaklanjuti pada Entri 13).
- **Modifikasi manual:** tidak ada; seluruh kode dan 9 tes langsung lulus.
- **Tindak lanjut:** commit `PROMPT_LOG.md`, push branch `feat/marsha-history`, buka PR #37 (`Closes #11`), lalu perbaiki temuan review pada Entri 13.
- **Commit terkait:** `8745f7d` feat: add step history with undo and pandas script export

### Entri 11
- **Tanggal:** 27 Nov 2026, 19.07 WIB
- **Anggota:** Marshaniswah
- **Alat LLM:** Gemini 4 Neon
- **Teknik:** Role prompting, Context setting, Self-review, Constraint prompting, Output formatting
- **Tujuan prompt:** pasangan "Sesudah" dari Entri 4 — melakukan self-review menyeluruh dan perbaikan minimal pada `app.py` (kesesuaian `SPEC.md` pasca PR #35, manajemen `st.session_state`, dan kompatibilitas Streamlit 1.67.0)
- **Prompt lengkap:**
  ```
  Kamu adalah senior Python & Streamlit developer yang teliti pada arsitektur UI, manajemen state, dan kompatibilitas versi library.

  KONTEKS
  File app.py saat ini adalah kerangka M2 aplikasi "Asisten Pembersihan Data" (Python 3.12, Streamlit 1.67.0, pandas 3.1.1) yang sebelumnya dibuat dengan prompt singkat ("03 dulu" pada Entri 4).
  Setelah PR #35 di-merge, SPEC.md dan src/loader.py memperbarui urutan encoding otomatis menjadi BOM utf-8-sig / utf-8 -> cp1252 -> latin-1.

  TUGAS (SELF-REVIEW & PERBAIKAN)
  Lakukan self-review menyeluruh terhadap app.py saat ini untuk memeriksa:
  1. Kesesuaian opsi UI dan kontrak stub dengan SPEC.md terbaru (termasuk opsi encoding cp1252 di sidebar serta parameter lower/upper pada aksi handle_outliers).
  2. Risiko bug manajemen st.session_state (pastikan df_original tidak pernah termutasi, state bersih saat ganti file atau gagal muat file, dan aman saat undo berulang).
  3. Kompatibilitas API Streamlit 1.67.0 (tidak ada parameter deprecated seperti use_container_width) dan pembatasan pratinjau head(100) untuk 50.000 baris.

  BATASAN
  - Python 3.12, Streamlit 1.67.0, pandas 3.1.1; tanpa menambah library baru di requirements.txt.
  - Tetap gunakan stub untuk modul yang belum masuk tahap integrasi M4 (jangan mengimpor modul yang belum lengkap).
  - Pertahankan seluruh 7 bagian alur UI (F1–F6 + AC2) tetap utuh.
  - Verifikasi ulang hasil perbaikan dengan Streamlit AppTest (state kosong, data dimuat, aksi, undo) dan pytest.

  FORMAT JAWABAN
  1) Daftar temuan self-review bernomor (masalah + lokasi + dampaknya).
  2) Perbaikan minimal pada app.py tanpa menulis ulang bagian yang sudah benar.
  3) Ringkasan hasil uji AppTest dan pytest setelah perbaikan.
  ```
- **Ringkasan respons:** LLM mengidentifikasi 5 temuan nyata pada `app.py` hasil Entri 4 dan menerapkan perbaikan minimal: (1) menambahkan `cp1252` sebelum `latin-1` pada opsi encoding sidebar sesuai `SPEC.md` pasca PR #35; (2) menambahkan `_reset_dataset_state()` agar state dataset lama bersih saat file dihapus (`uploaded is None`) atau gagal dimuat (`StubLoadError`), serta menyimpan `df_loaded.copy()` pada `df_original`; (3) membatasi aksi `handle_outliers` hanya ke kolom numerik dengan metode/threshold dan batas `lower`/`upper` dari `_stub_detect_outliers` (bukan hardcoded `0.0`); (4) menambahkan `key` unik pada widget Bagian 2 (`out_det_*`) dan Bagian 3 (`aksi_*`) agar tidak memicu `StreamlitDuplicateElementId`; (5) mengembalikan `.copy()` di `_StubHistory.undo()`, membungkus klik tombol Undo dengan `try ... except IndexError`, dan menyelaraskan `to_log()` mengembalikan `dict` dengan tampilan string aman di `st.dataframe`. Hasil `pytest` dan Streamlit `AppTest` (state kosong, data dimuat, `handle_outliers`, undo, dan dataset khusus teks) seluruhnya lulus tanpa error maupun deprecation warning.
- **Hasil:** Berhasil
- **Analisis error (jika ada):** tidak ada error pada iterasi perbaikan ini. **Perbandingan dengan Entri 4 (Sebelum vs Sesudah):** prompt singkat `"03 dulu"` pada Entri 4 memang menghasilkan kerangka awal cepat, tetapi menyisakan 5 celah kualitas UI/state (`cp1252` tertinggal, state lama tidak di-reset saat hapus/gagal unggah, `handle_outliers` mengizinkan kolom teks + batas `0.0`, potensi `StreamlitDuplicateElementId`, dan `undo()` tanpa `.copy()`). Prompt self-review terstruktur pada Entri 11 menemukan dan menutup seluruh celah tersebut dalam satu iterasi terverifikasi `AppTest`.
- **Modifikasi manual:** tidak ada perubahan tambahan setelah `AppTest` dan `pytest` lulus.
- **Tindak lanjut:** sinkronkan `fix/marsha-app-self-review` dengan `origin/main` (setelah PR #37 di-merge), commit Entri 11 di `PROMPT_LOG.md`, push, dan siapkan PR #38 untuk review.
- **Commit terkait:** `43ab4eb` fix: refine app.py state management, cp1252 option, and outlier controls

### Entri 12
- **Tanggal:** 28 Nov 2026
- **Anggota:** Berwyn Izzut Taghyir
- **Alat LLM:** Claude (Claude Code, model Opus 5.5)
- **Teknik:** Few-shot, Constraint prompting, Context setting
- **Tujuan prompt:** membuat `convert_type(df, col, target) -> (df_baru, n_gagal)` di `src/cleaner.py` yang memahami format angka Indonesia (titik ribuan, koma desimal) dan membedakan nilai gagal dari nilai kosong
- **Prompt lengkap:**
  ```
  Tulis convert_type(df, col, target) -> tuple[pd.DataFrame, int] untuk
  src/cleaner.py. target: "int" | "float" | "datetime" | "str".
  Kembalikan (DataFrame baru, jumlah nilai yang gagal dikonversi).

  Data kami berasal dari Indonesia: titik = pemisah ribuan, koma = desimal.
  Contoh untuk target="float":
    "1.234,5"  -> 1234.5
    "12"       -> 12.0
    "3,75"     -> 3.75
    "abc"      -> NaN   (dihitung gagal)
    "" / None  -> NaN   (TIDAK dihitung gagal, karena memang kosong)
    12.5 (float asli) -> 12.5
  Untuk "int": seperti float, lalu gunakan dtype "Int64" (nullable) agar NaN tetap boleh.
  Untuk "datetime": pd.to_datetime(errors="coerce", dayfirst=True).

  Batasan: hanya pandas/numpy, fungsi murni, pesan error Indonesia,
  target tidak dikenal -> ValueError. Sertakan tes pytest untuk semua contoh.
  <tempel cleaner.py>
  ```
- **Ringkasan respons:** LLM menulis `TARGET_KONVERSI`, helper `_kosong` (NaN/None/teks berisi spasi saja), `_ke_float` (format Indonesia lebih dulu, lalu angka biasa), dan `convert_type`. Isinya:
  - `float`/`int`: nilai gagal dihitung hanya bila nilai aslinya tidak kosong; `int` memakai dtype `Int64`.
  - `datetime`: memakai `dayfirst=True` ditambah `format="mixed"`.
  - `str`: memakai ulang `_ke_teks` (float bulat tanpa `.0`).
  - Error: `KeyError` jika kolom tidak ada, `ValueError` jika target tidak dikenal.

  LLM juga menulis 14 tes pytest untuk semua contoh di prompt ditambah titik desimal biasa, pecahan pada `int`, tanggal format campur, `str`, dua kasus error, dan input tidak berubah untuk keempat target. Hasil `python -m pytest`: 74 passed tanpa warning; 50.000 baris diproses ±0,08 detik.
- **Hasil:** Berhasil
- **Analisis error (jika ada):**
  1. Placeholder `<tempel cleaner.py>` terkirim tanpa diisi; LLM mengambil gaya dan helper (`_ke_teks`, `re`) dari `src/cleaner.py` di repo.
  2. Sebelum menulis kode, LLM menguji instruksi datetime di pandas 3.1. `pd.to_datetime(..., errors="coerce", dayfirst=True)` menebak format dari nilai pertama, sehingga `["27/11/2026", "2026-11-28", "28-11-2026"]` hanya terbaca yang pertama dan sisanya NaT (dihitung gagal). Dataset kotor kelompok memang berisi tanggal format campur, maka LLM menambahkan `format="mixed"` dan memberi tahu bahwa ini menyimpang dari prompt.
  3. Keputusan yang tidak diatur prompt dan dipilih LLM: `"12.5"` dibaca 12.5 tetapi `"1.234"` dibaca 1234 (titik dianggap ribuan hanya jika diikuti tepat 3 digit, sama dengan loader); `"3,75"` pada target `int` menjadi NaN dan dihitung gagal (tidak dibulatkan); teks berisi spasi saja pada target `str` menjadi NaN.
- **Modifikasi manual:** tidak ada; kode dan tes ditempel apa adanya, `format="mixed"` dipertahankan
- **Tindak lanjut:** PR `feat/berwyn-convert-type` → `main` dengan `Closes #9`; sampaikan ke Marshaniswah bahwa skrip ekspor `history.py` (PR #37) sebaiknya memanggil `convert_type` ini, bukan menulis ulang logikanya
- **Commit terkait:** b6be756 (HEAD -> feat/berwyn-convert-type) feat: add convert_type with Indonesian number format

### Entri 13
- **Tanggal:** 28 Nov 2026, 14.27 WIB
- **Anggota:** Marshaniswah
- **Alat LLM:** Gemini 4 Neon
- **Teknik:** Role prompting, Context setting, Iterative refinement, Few-shot prompting, Constraint prompting, Output formatting
- **Tujuan prompt:** memperbaiki seluruh temuan review PR #37 pada `src/history.py`, `tests/test_history.py`, dan menyelesaikan konflik `PROMPT_LOG.md` dengan `origin/main` setelah seluruh 5 fungsi `src/cleaner.py` tersedia
- **Prompt lengkap:**
  ```
  Kamu adalah senior Python developer yang ahli pandas dan clean architecture.

  KONTEKS
  Branch feat/marsha-history (PR #37) mengimplementasikan src/history.py dan tests/test_history.py.
  Saat ini di origin/main seluruh 5 fungsi src/cleaner.py sudah lengkap (impute, drop_duplicates,
  handle_outliers, standardize_text, dan convert_type terbaru dari PR #39), serta PROMPT_LOG.md
  di main sudah berisi Entri 7–9 dan Entri 12.

  TEMUAN REVIEW PR #37 (ITERATIVE REFINEMENT)
  1. Skrip hasil History.to_pandas_script() untuk standardize_text tidak identik dengan
     src.cleaner.standardize_text:
     - Input [123.0, NaN, 7.0]: cleaner -> ['123', nan, '7'], skrip lama -> ['123.0', nan, '7.0']
     - Input '  Jakarta   Selatan  ' dengan strip=False: berbeda hasil spasi & dtype (object vs str)
     Akibatnya pd.testing.assert_frame_equal(clean_data(df), hasil) gagal.
  2. Cabang skrip convert_type sebelumnya menulis logika sendiri yang berisiko beda dengan
     src.cleaner.convert_type asli yang kini sudah tersedia di main.
  3. Jika parameter lower/upper pada handle_outliers bertipe numpy scalar (mis. np.float64(0.5)),
     repr() di skrip menghasilkan NameError: name 'np' is not defined.
  4. Ada konflik PROMPT_LOG.md dengan main.

  CONTOH KELUARAN SKRIP YANG DIHARAPKAN (FEW-SHOT)
  Jika riwayat berisi:
  1) Step("standardize_text", "kota", {"lower": True, "strip": False})
  2) Step("convert_type", "harga", {"target": "float"})
  3) Step("handle_outliers", "harga", {"lower": np.float64(0.5), "upper": np.float64(100.0), "action": "cap"})
  Maka to_pandas_script() mengimpor fungsi yang dipakai dari src.cleaner dan memanggilnya langsung:
  - df = standardize_text(df, 'kota', lower=True, strip=False)
  - df, _ = convert_type(df, 'harga', target='float')
  - df = handle_outliers(df, 'harga', lower=0.5, upper=100.0, action='cap')
  Sehingga saat dieksekusi ulang pada df awal, hasilnya 100% identik (pd.testing.assert_frame_equal).

  BATASAN
  - Merge origin/main ke feat/marsha-history dulu.
  - Di PROMPT_LOG.md: pertahankan Entri 7–9 dan 12 dari main apa adanya, ubah entri history awal
    menjadi Entri 10 (| 10 |, [lihat #10](#entri-10), ### Entri 10).
  - Normalisasi nilai scalar numpy (np.floating/np.integer/np.bool_) di params menjadi tipe Python
    bawaan (float/int/bool) agar aman di skrip.
  - Ganti semua fake_* di tests/test_history.py dengan fungsi asli dari src/cleaner.py untuk kelima
    aksi, dan tambahkan tes regresi untuk: standardize_text ([123.0, NaN, 7.0] dan strip=False),
    convert_type (int, float, datetime, str), serta handle_outliers dengan lower/upper np.float64.
  - Python 3.12, pandas 3.1.1; tanpa library baru; src/history.py tetap tanpa impor streamlit.
  - Jalankan python -m pytest -v dan pastikan seluruh tes lulus.

  FORMAT JAWABAN
  1) Ringkasan perubahan minimal per file (src/history.py, tests/test_history.py, PROMPT_LOG.md).
  2) Hasil pengujian pytest lengkap.
  ```
- **Ringkasan respons:** LLM me-merge `origin/main` ke `feat/marsha-history` dan menyelesaikan konflik `PROMPT_LOG.md` (mempertahankan Entri 7–9 & 12 dari `main` serta menomori entri history awal sebagai Entri 10); merefaktor `_kode_langkah_pandas` dan `History.to_pandas_script()` di `src/history.py` agar mengimpor dan memanggil langsung fungsi asli `src.cleaner` serta menambahkan `_normalisasi_nilai()` untuk scalar numpy; mengganti seluruh `fake_*` di `tests/test_history.py` dengan fungsi `src/cleaner.py` asli dan menambah tes regresi untuk `standardize_text` (`[123.0, NaN, 7.0]` & `strip=False`), `convert_type` (`int`/`float`/`datetime`/`str`), `handle_outliers` dengan `np.float64`, serta pipeline 5 aksi end-to-end. Hasil `python -m pytest -v`: 89 passed dalam 5,51 detik.
- **Hasil:** Berhasil
- **Analisis error (jika ada):** tidak ada error pada iterasi perbaikan ini. Mengganti duplikasi logika pandas di skrip ekspor dengan pemanggilan langsung fungsi `src.cleaner` menghilangkan seluruh perbedaan dtype/edge case sekaligus memendekkan kode generator secara signifikan.
- **Modifikasi manual:** tidak ada perubahan tambahan setelah seluruh 89 tes lulus.
- **Tindak lanjut:** push branch `feat/marsha-history` agar PR #37 siap direview ulang dan di-merge.
- **Commit terkait:** `6b7d1fe` fix: call src.cleaner functions in exported script and normalize numpy params (merge `origin/main`: `f2d3122`)

### Entri 14
- **Tanggal:** 28 Nov 2026, 15.06 WIB
- **Anggota:** Marshaniswah
- **Alat LLM:** Gemini 4 Neon
- **Teknik:** Role prompting, Context setting, Iterative refinement, Constraint prompting, Output formatting
- **Tujuan prompt:** memperbaiki regresi key statis pada `st.number_input` ambang outlier di `app.py` hasil review PR #38 serta melengkapi deskripsi PR #38
- **Prompt lengkap:**
  ```
  Kamu adalah senior Python & Streamlit developer yang teliti pada perilaku widget state di Streamlit 1.67.

  KONTEKS
  Branch fix/marsha-app-self-review (PR #38) sudah tersinkron dengan origin/main dan sudah memuat
  Entri 11 di PROMPT_LOG.md. Namun review PR #38 menemukan 1 regresi pada app.py serta deskripsi
  PR #38 yang masih berupa template kosong.

  TEMUAN REVIEW PR #38 (ITERATIVE REFINEMENT)
  1. Regresi widget threshold outlier di app.py:
     Penambahan key statis key="out_det_threshold" (Bagian 2) dan key="aksi_out_threshold"
     (Bagian 3) pada st.number_input membuat Streamlit mempertahankan nilai lama 1.5 ketika
     metode diganti dari "iqr" ke "zscore" (seharusnya default berubah menjadi 3.0).
     Dampaknya, z-score berisiko memakai ambang |z| > 1.5 dan menghapus data normal.
  2. Deskripsi PR #38 di GitHub masih berupa template kosong, perlu diisi ringkasan perubahan,
     kaitan issue (terkait #3 dan persiapan menuju #17, bukan Closes #17), dan checklist nyata.

  BATASAN
  - Perbaiki hanya kedua st.number_input ambang outlier di app.py dengan menyertakan nama metode
    pada key: key=f"out_det_threshold_{metode_out}" dan key=f"aksi_out_threshold_{metode_aksi}".
  - Jangan ubah bagian lain di app.py.
  - Verifikasi dengan Streamlit AppTest bahwa mengganti metode "iqr" -> "zscore" -> "iqr" pada
    Bagian 2 dan Bagian 3 benar-benar mengubah nilai ambang 1.5 -> 3.0 -> 1.5, dan tetap tanpa
    StreamlitDuplicateElementId.
  - Jalankan python -m pytest -q dan pastikan seluruh 89 tes lulus.
  - Commit perbaikan app.py, tambahkan Entri 14 di PROMPT_LOG.md (Gemini 4 Neon), perbarui
    deskripsi PR #38 via gh pr edit 38, lalu push ke fix/marsha-app-self-review.

  FORMAT JAWABAN
  1) Ringkasan perubahan minimal pada app.py dan deskripsi PR #38.
  2) Hasil verifikasi AppTest (pergantian metode iqr <-> zscore) dan pytest.
  ```
- **Ringkasan respons:** LLM memperbarui 2 baris `key` pada `st.number_input` di `app.py` menjadi `key=f"out_det_threshold_{metode_out}"` (Bagian 2) dan `key=f"aksi_out_threshold_{metode_aksi}"` (Bagian 3) tanpa menyentuh bagian lain, memverifikasi transisi `iqr` → `zscore` → `iqr` menghasilkan ambang `1.5` → `3.0` → `1.5` pada kedua bagian lewat Streamlit `AppTest` tanpa error, memastikan `python -m pytest -q` lulus 89/89 (2,34 detik), serta memperbarui deskripsi PR #38.
- **Hasil:** Berhasil
- **Analisis error (jika ada):** regresi sebelumnya muncul pada Entri 11 karena penambahan `key` statis pada `st.number_input` yang nilai default-nya bergantung pada pilihan metode; Streamlit mengunci state widget per `key` sehingga `value=3.0` terabaikan saat metode diganti ke `zscore`. Menyertakan nama metode ke dalam `key` memisahkan state IQR dan z-score secara bersih.
- **Modifikasi manual:** tidak ada perubahan tambahan setelah `AppTest` dan `pytest` lulus.
- **Tindak lanjut:** push commit perbaikan + Entri 14 ke `fix/marsha-app-self-review` dan minta review ulang Berwyn di PR #38.
- **Commit terkait:** `e73c1dd` fix: include outlier method in threshold widget keys so default updates

### Entri 15
- **Tanggal:** 28 Nov 2026, 15.25 WIB
- **Anggota:** Marshaniswah
- **Alat LLM:** Gemini 4 Neon
- **Teknik:** Role prompting, Context setting, Few-shot prompting, Constraint prompting, Output formatting
- **Tujuan prompt:** Integrasi Tahap 1 Issue #17 — mengganti stub `loader`, `cleaner`, dan `history` di `app.py` dengan modul asli (`src/loader.py`, `src/cleaner.py`, `src/history.py`) sambil mempertahankan stub sementara hanya untuk `profiler` dan `compare`
- **Prompt lengkap:**
  ```
  Kamu adalah senior Python & Streamlit developer yang teliti pada integrasi modul, penanganan error UI, dan manajemen st.session_state.

  KONTEKS
  Di origin/main, modul src/loader.py, src/cleaner.py (lengkap 5 fungsi: impute, drop_duplicates,
  handle_outliers, standardize_text, convert_type), dan src/history.py (Step, History) sudah selesai
  dan lulus 89 tes pytest. Modul src/profiler.py dan src/compare.py (milik Naufal, #12–#14) belum
  tersedia di main.

  TUGAS (INTEGRASI TAHAP 1 ISSUE #17)
  Pada branch baru feat/marsha-ui dari main, integrasikan modul asli ke app.py secara bertahap:
  1. Ganti StubLoadError & _stub_load_file dengan impor asli:
     from src.loader import LoadError, load_file
  2. Ganti _StubStep, _StubHistory, serta seluruh _stub_impute.._stub_convert_type dengan impor asli:
     from src.history import History, Step
     (History.apply sudah memanggil fungsi asli di src/cleaner.py dan menyimpan last_failed_count
     untuk convert_type).
  3. Pertahankan stub sementara HANYA untuk _stub_profile_columns, _stub_count_duplicates,
     _stub_detect_outliers, dan _stub_compare_reports (beri label "(Stub)" hanya pada bagian itu).

  CONTOH PERILAKU UI YANG DIHARAPKAN (FEW-SHOT)
  - Kasus normal (impute median): klik "Terapkan Aksi" -> df_current berubah (NaN terisi),
    df_original tetap utuh, pratinjau sebelum & sesudah menampilkan perbedaan, log bertambah 1.
  - Kasus normal (convert_type): klik "Terapkan Aksi" -> tampilkan jumlah nilai gagal konversi
    dari history.last_failed_count (peringatan bila > 0).
  - Kasus error (mis. impute mean pada kolom teks, atau lower > upper pada handle_outliers):
    tampilkan pesan error Indonesia dengan st.error(...) tanpa crash; df_current, df_prev,
    df_original, dan history tidak berubah.
  - Kasus undo: klik "Undo Langkah Terakhir" -> df_current benar-benar kembali ke DataFrame sebelum
    aksi terakhir.

  BATASAN
  - Python 3.12, Streamlit 1.67.0, pandas 3.1.1; tanpa library baru.
  - Jangan ubah file di src/ atau tests/ yang sudah ada.
  - df_original di st.session_state tidak pernah berubah; pratinjau tetap head(100) dan
    st.dataframe memakai width="stretch" (bukan use_container_width).
  - Karena _stub_detect_outliers masih mengembalikan (0.0, 0.0), pada Bagian 3 aksi handle_outliers
    tampilkan input batas bawah & batas atas yang nilainya terisi awal dari _stub_detect_outliers
    agar pengguna tetap bisa menguji handle_outliers asli dengan batas nyata (tanpa merusak key
    ambang metode _{metode}).
  - Hapus kode stub loader/cleaner/history yang tidak lagi terpakai di app.py.
  - Verifikasi dengan python -m pytest -q dan Streamlit AppTest end-to-end (muat data, impute
    sukses & error, convert_type dengan nilai gagal, undo, cek df_original utuh).

  FORMAT JAWABAN
  1) Ringkasan perubahan pada app.py (bagian yang diganti ke modul asli vs yang masih stub).
  2) Hasil verifikasi AppTest end-to-end dan pytest.
  ```
- **Ringkasan respons:** LLM menghapus seluruh stub loader/cleaner/history di `app.py` (+79/−179 baris) dan mengimpor `load_file`/`LoadError` dari `src.loader` serta `History`/`Step` dari `src.history`, membungkus `History.apply()` dengan `try ... except` agar error tampil via `st.error()` tanpa mengubah state, menampilkan peringatan `last_failed_count` untuk `convert_type`, menambahkan input batas `lower`/`upper` pada `handle_outliers` ber-key dinamis tanpa merusak key ambang `_{metode}`, dan mempertahankan stub hanya untuk `profiler` & `compare`. Hasil `python -m pytest -q`: 89 passed (2,61 detik); Streamlit `AppTest` 8 skenario end-to-end (termasuk eksekusi ulang skrip ekspor hasil `to_pandas_script()`) seluruhnya lulus tanpa error maupun deprecation warning.
- **Hasil:** Berhasil
- **Analisis error (jika ada):** tidak ada error; seluruh 8 skenario `AppTest` end-to-end dan 89 tes `pytest` langsung lulus pada percobaan pertama, serta aplikasi sudah diuji langsung di browser (`http://localhost:8501`).
- **Modifikasi manual:** tidak ada perubahan tambahan setelah uji `AppTest`, `pytest`, dan uji langsung di browser.
- **Tindak lanjut:** commit `PROMPT_LOG.md`, push `feat/marsha-ui`, buka PR Tahap 1 ke `main` (tanpa `Closes #17`; reviewer: Berwyn), lalu lanjut Integrasi Tahap 2 setelah `src/profiler.py` & `src/compare.py` ter-merge.
- **Commit terkait:** `adeb29c` feat: integrate loader, cleaner, and history into streamlit ui

### Entri 16
- **Tanggal:** 29 Nov 2026, 09.12 WIB
- **Anggota:** Naufal
- **Alat LLM:** Claude Sonnet 5.5
- **Teknik:** Role prompting, Context setting
- **Tujuan prompt:** Menyusun spesifikasi teknis dan rencana implementasi lengkap untuk 6 issue aktif Naufal (#4, #12, #13, #14, #15, #16) berdasarkan `SPEC.md`, rencana proyek, dan kondisi kode repo aktual
- **Prompt lengkap:**
  ```
  kamu adalah expert software engineer/architect. aku Naufal.
  berikut spesifikasi programnya (kelompok kami dapat task 3): @[Spesifikasi Tugas Praktikum Prompt Engineering.pdf]
  berikut file rencana proyek dan pembagian tugasnya: @[Rencana Proyek Praktikum Vibe Coding – Asisten Pembersihan Data (Topik 3) (1).pdf]
  berikut keseluruhan issues yang di-assign ke aku: (#4, #12, #13, #14, #15, #16, #18, #19, #23, #24)
  berikut issues yang perlu aku kerjakan sekarang: (#4, #12, #13, #14, #15, #16)

  aku perlu complete technical documents specifications berupa plan untuk issues yang perlu aku kerjakan sekarang. pelajari repo ini untuk menghasilkan technical document specification yang sesuai

  konfirmasi jika ada yang belum jelas atau perlu ditanyakan. GO!
  ```
- **Ringkasan respons:** LLM mengaudit repo aktual (`SPEC.md`, `app.py`, `src/loader.py`, `src/cleaner.py`, `tests/test_cleaner.py`, dan versi `pandas 3.1.1`) lalu menyusun spesifikasi teknis lengkap mencakup kontrak fungsi, algoritma & edge case (`bool` diperlakukan non-numerik, batas matematis z-score `|z|>3` pada `n<=10`, tipe `str` di pandas 3), desain 7 fixture, desain dataset kotor 300 & 50.000 baris, urutan branch, serta 8 pertanyaan konfirmasi.
- **Hasil:** Berhasil
- **Analisis error (jika ada):** tidak ada error; terdeteksi lebih awal sebelum menulis kode bahwa pada `n <= 10` nilai `|z|` maksimum adalah `(n-1)/sqrt(n) <= 2.84`, sehingga fixture z-score harus berukuran `n >= 12` (dipilih `n=20`).
- **Modifikasi manual:** konfirmasi penggunaan `compare_summary` sebagai fungsi pendamping `compare_reports`, pemilihan dataset `titanic.csv`, `ddof=1` untuk z-score, dan penamaan branch per task (`feat/naufal-profile-columns`, `feat/naufal-detect-outliers`).
- **Tindak lanjut:** mulai implementasi bertahap dari Issue #16 (`tests/conftest.py`).
- **Commit terkait:** *(dokumen perencanaan internal; implementasi di Entri 17–18)*

### Entri 17
- **Tanggal:** 29 Nov 2026, 10.08 WIB
- **Anggota:** Naufal
- **Alat LLM:** Gemini 4 Neon
- **Teknik:** Role prompting, Context setting
- **Tujuan prompt:** Mengimplementasikan `tests/conftest.py` (Issue #16) berisi fixture DataFrame kotor kecil untuk pengujian `profiler.py` dan `compare.py`
- **Prompt lengkap:**
  ```
  sudah di branch test/naufal-conftest.

  anda adalah expert software engineer.
  mulai implementasinya
  ```
- **Ringkasan respons:** LLM membuat `tests/conftest.py` dengan 7 fixture (`df_kotor_kecil`, `df_duplikat_kecil`, `df_outlier_kecil`, `df_outlier_zscore`, `df_konstan`, `df_semua_nan`, `df_campuran`) lengkap dengan acuan hitungan manual di docstring, memverifikasi kecocokan angka manual lewat Python, dan memastikan `python -m pytest -q` lulus 89/89.
- **Hasil:** Berhasil
- **Analisis error (jika ada):** tidak ada error.
- **Modifikasi manual:** belum ada; dilanjutkan ke pembuatan unit test khusus `conftest.py` pada Entri 18 sebelum commit.
- **Tindak lanjut:** review objectives serta buat unit test normal, edge, dan negative case untuk `tests/conftest.py`.
- **Commit terkait:** `fe8460a` test: add shared dirty dataframe fixtures and verification tests

### Entri 18
- **Tanggal:** 29 Nov 2026, 10.12 WIB
- **Anggota:** Naufal
- **Alat LLM:** Gemini 4 Neon
- **Teknik:** Chain of thought, Constraint prompting, Self-review
- **Tujuan prompt:** Mereview ulang objectives, input/output, dan membuat unit test lengkap (`tests/test_conftest.py`) mencakup normal cases, edge cases, failed/guard cases, serta isolasi mutasi sebelum commit
- **Prompt lengkap:**
  ```
  i need to test this feature dulu.
  review lagi:
  - apa objectivesnya (list semua)
  - bagaimana input dan expected outputnya
  - buat test case pada normal cases, edge cases, failed cases, dan kasus lain yang belum aku tulis di sini
  - update atau buat script untuk melakukan unit test kode ini sebelum commit
  ```
- **Ringkasan respons:** LLM menyusun `tests/test_conftest.py` berisi 12 tes (verifikasi hitungan manual, duplikat NaN, IQR vs z-score `n=10` & `n=20`, kolom konstan `std=0`, semua `NaN`, tipe campuran `str`/`datetime64`/`Int64`, guard `KeyError`/`TypeError`, isolasi mutasi antar tes, dan AST check bebas `streamlit` serta bebas bentrok nama fixture `test_cleaner.py`). Seluruh 12 tes baru dan 101/101 total tes `pytest` lulus.
- **Hasil:** Berhasil
- **Analisis error (jika ada):** tidak ada error.
- **Modifikasi manual:** peninjauan cakupan test case (normal, edge, failed/guard, isolasi) sebelum commit.
- **Tindak lanjut:** commit `tests/conftest.py`, `tests/test_conftest.py`, dan `PROMPT_LOG.md`, push ke `test/naufal-conftest`, lalu buka PR `Closes #16`.
- **Commit terkait:** `fe8460a` test: add shared dirty dataframe fixtures and verification tests

### Entri 19
- **Tanggal:** 29 Nov 2026, 10.45 WIB
- **Anggota:** Naufal
- **Alat LLM:** Gemini 4 Carbon
- **Teknik:** Role prompting, Chain of thought, Context setting
- **Tujuan prompt:** Melakukan review arsitektur dan audit potensi bug terhadap rencana Issue #12 (`profile_columns` & `count_duplicates`) sebelum menulis kode
- **Prompt lengkap:**
  ```
  sudah di branch task #12.

  khusus task/prompt ini, kamu adalah senior software architect/reviewer.
  review dan assess plan dulu sebelum implementasi.
  cek apakah ditemukan potensial problem.
  report back your findings.

  if all good, tell it is good to proceed to implementation.
  if issues found, report back to me.
  ```
- **Ringkasan respons:** LLM menguji perilaku `pandas 3.1.1` + `PyArrow` dan menemukan 5 potensi masalah: (1) `float(pd.NA)` crash `TypeError` pada kolom `Int64` all-`<NA>` atau 1-nilai, (2) header campuran Excel (`int`+`str`) memicu `ArrowInvalid` di `st.dataframe`, (3) nama kolom kembar menyebabkan `df[col]` mengembalikan `DataFrame` alih-alih `Series`, (4) `bool`/`boolean`/`complex` dan `±inf` merusak statistik + memicu `RuntimeWarning`, (5) konsistensi dtype saat 0 baris.
- **Hasil:** Berhasil
- **Analisis error (jika ada):** tidak ada error; seluruh potensi bug terdeteksi sebelum implementasi melalui uji perilaku `pandas 3.1.1` dan `pyarrow.Table.from_pandas`.
- **Modifikasi manual:** keputusan desain untuk tetap menjaga skema 10 kolom `SPEC.md` pada `profile_columns` (mengabaikan `±inf` di statistik dasar, selaras dengan `src/cleaner.py` PR #43) dan memisahkan pelaporan `±inf` ke helper `count_inf(df)`.
- **Tindak lanjut:** lanjut implementasi `src/profiler.py` dan `tests/test_profiler.py` dengan seluruh mitigasi di atas.
- **Commit terkait:** *(perencanaan pra-implementasi; kode di Entri 20)*

### Entri 20
- **Tanggal:** 29 Nov 2026, 12.06 WIB
- **Anggota:** Naufal
- **Alat LLM:** Gemini 4 Neon
- **Teknik:** Iterative refinement, Self-review, Constraint prompting
- **Tujuan prompt:** Mengimplementasikan `src/profiler.py` (#12: `profile_columns`, `count_duplicates`, `count_inf`), menyusun unit test `tests/test_profiler.py`, lalu melakukan adversarial audit dan perbaikan
- **Prompt lengkap:**
  ```
  ok. all checked. sekarang implemen
  (dilanjutkan dengan audit: "audit. apakah ada potential issues?" -> "oke. aplikasikan")
  ```
- **Ringkasan respons:** LLM mengimplementasikan `src/profiler.py` (bebas `streamlit`, tidak memodifikasi `df`, `str(col)`, `iloc`, filter numerik riil, `±inf` diabaikan di statistik) dan 19 tes awal di `tests/test_profiler.py`. Pada tahap adversarial audit ditemukan 2 celah tambahan: (1) overflow `±1e308` saat menghitung `std` menghasilkan `inf` + `RuntimeWarning`, dan (2) fallback `.astype(str)` pada sel `dict`/`set` menyamakan `1` dan `"1"`. Keduanya diperbaiki via `_ke_float_aman` (`math.isfinite`), `np.errstate`, dan `_kunci_kanonik`, serta ditambah 2 tes regresi (21/21 tes profiler lulus; total 127/127 `pytest` lulus).
- **Hasil:** Berhasil
- **Analisis error (jika ada):** pada angka finite ekstrem `±1e308`, filter `±inf` lolos sehingga `std(ddof=1)` mengalami overflow kuadrat menjadi `inf`. Ditangani dengan membungkus kalkulasi statistik dalam `np.errstate` dan mengubah hasil non-finite menjadi `NaN`.
- **Modifikasi manual:** peninjauan hasil ekspor CSV *before/after* (termasuk dataset 50.000 baris seed `42`) dan penyelarasan penanganan `±inf` dengan update `src/cleaner.py` dari `main`.
- **Tindak lanjut:** commit `src/profiler.py` & `tests/test_profiler.py`, tautkan hash commit, push ke `feat/naufal-profile-columns`, lalu buka PR `Closes #12` (reviewer: Berwyn).
- **Commit terkait:** `d4bad98` feat: add per-column data quality report and duplicate counter

### Entri 21
- **Tanggal:** 29 Nov 2026, 12.59 WIB
- **Anggota:** Naufal
- **Alat LLM:** Gemini 4 Carbon
- **Teknik:** Chain of thought, Self-review, Context setting
- **Tujuan prompt:** Mengaudit spesifikasi Issue #13 (`detect_outliers` IQR & z-score) beserta tradeoff-nya terhadap `SPEC.md`, `app.py`, dan `src/cleaner.py` sebelum menulis kode
- **Prompt lengkap:**
  ```
  ayo lanjut task #13. audit spesifikasinya dulu. tell me apakah sudah aman atau ada concern. GO
  (dilanjutkan: "apa tradeoffsnya? dari masing2 solusi yang kamu propose.")
  ```
- **Ringkasan respons:** LLM menguji interaksi dengan `app.py` (`st.number_input`) dan `src/cleaner.py` (`handle_outliers`) lalu mengidentifikasi 5 penajaman desain beserta tradeoff-nya: (1) batas dihitung dari nilai *finite* tetapi `±inf` tetap ditandai `True` pada `mask` (selaras catatan PR #12), (2) tolak `bool`/`NaN`/`inf` pada `threshold`, (3) `n_finite == 1` pada z-score mengembalikan `(mean, mean)` agar selaras dengan IQR & aman untuk `st.number_input`, (4) tolak nama kolom kembar dan tipe non-numerik/`bool`/`complex`, (5) bebas `RuntimeWarning` pada overflow `±1e308`.
- **Hasil:** Berhasil
- **Analisis error (jika ada):** tidak ada error pada audit; ditemukan 1 bug silang pada `src/cleaner.py`: `handle_outliers(..., "cap")` pada kolom `Int64` nullable dengan batas pecahan melempar `TypeError` (dicatat untuk Issue #19).
- **Modifikasi manual:** peninjauan dan persetujuan tradeoff tiap solusi sebelum masuk tahap implementasi.
- **Tindak lanjut:** implementasikan `detect_outliers` dan unit test-nya di Entri 22.
- **Commit terkait:** *(audit pra-implementasi; kode di Entri 22)*

### Entri 22
- **Tanggal:** 29 Nov 2026, 13.19 WIB
- **Anggota:** Naufal
- **Alat LLM:** Gemini 4 Neon
- **Teknik:** Constraint prompting, Context setting, Iterative refinement
- **Tujuan prompt:** Mengimplementasikan `detect_outliers` (#13) di `src/profiler.py` dan 11 unit test di `tests/test_profiler.py` sesuai hasil audit Entri 21
- **Prompt lengkap:**
  ```
  LGTM. implement. jangan lupa juga jelaskan nanti di PR Message/comment/summary
  ```
- **Ringkasan respons:** LLM menambahkan `METODE_OUTLIER` dan `detect_outliers` ke `src/profiler.py` serta 11 unit test baru di `tests/test_profiler.py` (IQR, z-score `n=10` & `n=20`, batas inklusif, konstan/`NaN`/0-baris, indeks non-default + `Int64`, `±inf`, overflow `±1e308`, validasi error, kemurnian input, dan kompatibilitas `cleaner.handle_outliers`). Setelah perbaikan 1 tes konstruksi `Int64`, 32/32 tes profiler dan 138/138 total `pytest` lulus.
- **Hasil:** Berhasil
- **Analisis error (jika ada):** pada percobaan pertama, `test_detect_outliers_indeks_non_default_nan_dan_nullable_int` gagal karena `pd.Series([...], dtype="Int64")` di dalam `pd.DataFrame(..., index=[10..100])` menghasilkan `<NA>` akibat ketidakcocokan indeks konstruksi; diperbaiki menggunakan `pd.array(..., dtype="Int64")`.
- **Modifikasi manual:** verifikasi manual 5 contoh input–output sintetis (IQR `n=10`, z-score `n=10` vs `n=20`, `±inf`+`NaN`, dan konstan `std=0`).
- **Tindak lanjut:** commit `PROMPT_LOG.md`, push `feat/naufal-detect-outliers`, buka PR `Closes #13` (reviewer: Berwyn), lalu lanjut Issue #14 (`src/compare.py`).
- **Commit terkait:** `e16325e` feat: add iqr and z-score outlier detection

### Entri 23
- **Tanggal:** 29 Nov 2026
- **Anggota:** Berwyn Izzut Taghyir
- **Alat LLM:** Claude (Claude Code, model Opus 5.5)
- **Teknik:** Context setting, Self-review (uji silang dengan modul lain sebelum menyetujui PR)
- **Tujuan prompt:** mereview PR #45 (`detect_outliers`, Issue #13) dan memperbaiki bug `handle_outliers` mode `cap` pada kolom `Int64` yang ditemukan Naufal lewat uji silang
- **Prompt lengkap:** dua prompt berurutan dalam satu sesi. Prompt kedua menjawab pertanyaan LLM di akhir review.
  ```
  [1] review #13

  [2] Ya, keduanya
      (menjawab pertanyaan LLM: "Approve PR #45, lalu saya perbaiki bug cap Int64 di cleaner.py?")
  ```
- **Ringkasan respons:**
  - **Review:** LLM mengenali #13 sebagai issue, lalu mereview PR #45 yang mengerjakannya. Pengujian dilakukan pada hasil merge PR dengan `main`: 138 passed. Aturan ±inf sesuai kesepakatan (batas dari nilai finite, inf tetap ditandai outlier), dan batasnya dipakai langsung oleh `cleaner.handle_outliers`. LLM mereproduksi temuan Naufal: `cap` pada kolom `Int64` dengan batas `(-0.5, 7.5)` melempar `TypeError: Invalid value '7.5' for dtype 'Int64'`. LLM juga mencatat bahwa z-score dengan ambang 3 tidak pernah mendeteksi outlier untuk n ≤ 10, dan bahwa PR #41 ter-merge tanpa perbaikan bug batas 0/0.
  - **Perbaikan:** LLM mengirim Approve ke PR #45, lalu membuat branch `fix/berwyn-cleaner-int64-cap` dari `main`. Pada `cap`, kolom integer nullable diubah ke `Float64` sebelum `clip` bila salah satu batas pecahan; bila batas bulat, dtype `Int64` dipertahankan. LLM menambahkan 3 tes (batas pecahan, batas bulat, alur `convert_type(int)` → `cap`). Hasil `python -m pytest`: 141 passed tanpa warning.
- **Hasil:** Berhasil
- **Analisis error (jika ada):**
  1. Penyebab bug: `Series.clip` pada dtype `Int64` tidak bisa menyimpan nilai pecahan, sedangkan batas IQR/z-score hampir selalu pecahan. Kolom `Int64` justru keluaran `convert_type(target="int")`, sehingga alur konversi lalu cap selalu gagal. Tes lama tidak menangkapnya karena hanya memakai kolom `float64`.
  2. Saat menjalankan tes, LLM tidak sengaja ikut menjalankan `git stash`, sehingga perubahan sempat tersimpan ke stash. LLM menyadarinya dari notifikasi perubahan file, lalu mengembalikannya dengan `git stash pop` dan menjalankan ulang tes. Pelajaran: jangan menggabungkan perintah yang mengubah state git ke dalam perintah pengujian.
- **Modifikasi manual:** tidak ada
- **Tindak lanjut:** PR `fix/berwyn-cleaner-int64-cap` ke `main` (terkait #19, reviewer Naufal); ingatkan Marshaniswah memakai `detect_outliers` asli di integrasi tahap 2 (#17) agar bug batas 0/0 dari PR #41 hilang
- **Commit terkait:** 5c28f43 (HEAD -> fix/berwyn-cleaner-int64-cap) fix: cast Int64 to Float64 before capping with fractional bounds

### Entri 24
- **Tanggal:** 29 Nov 2026, 14.25 WIB
- **Anggota:** Naufal
- **Alat LLM:** Gemini 4 Carbon
- **Teknik:** Role prompting, Chain of thought, Context setting
- **Tujuan prompt:** Menjelaskan dan mengaudit rencana desain Issue #14 (`src/compare.py`: `compare_reports` & `compare_summary`) sebelum menulis kode
- **Prompt lengkap:**
  ```
  mari kita mulai task #14. seperti biasa, jelaskan dulu task #14, kemudian audit current plan. cari potential issuesnya. kalau ternyata sudah aman, beri tahu saya.
  let's plan
  ```
- **Ringkasan respons:** LLM mengaudit draf rencana terhadap perilaku modul `cleaner.py`, `profiler.py`, dan `PyArrow` (`st.dataframe`), menemukan 4 celah desain: (1) label `"membaik"`/`"memburuk"` menyesatkan untuk `convert_type` dan tidak menangkap `standardize_text`/`handle_outliers`, sehingga diganti `status` netral (`"berubah"`, `"tidak berubah"`, `"kolom baru"`, `"kolom dihapus"`) + kolom `mean_*`, (2) `pd.merge` biasa memicu produk Kartesius pada kolom kembar, (3) `outer` join mengubah `int` ke `float` sehingga perlu `"Int64"` nullable + `round(2)`, (4) validasi skema laporan `KOLOM_LAPORAN`.
- **Hasil:** Berhasil
- **Analisis error (jika ada):** tidak ada error pada tahap audit; seluruh celah teridentifikasi sebelum implementasi.
- **Modifikasi manual:** memastikan desain tidak mengubah kontrak `SPEC.md` §6 (`compare_reports` tetap menerima dua laporan `profile_columns`, `compare_summary` menjadi fungsi pendamping).
- **Tindak lanjut:** implementasikan `src/compare.py` dan `tests/test_compare.py` pada Entri 25.
- **Commit terkait:** *(perencanaan pra-implementasi; kode di Entri 25)*

### Entri 25
- **Tanggal:** 29 Nov 2026, 14.31 WIB
- **Anggota:** Naufal
- **Alat LLM:** Gemini 4 Neon
- **Teknik:** Constraint prompting, Context setting, Iterative refinement
- **Tujuan prompt:** Mengimplementasikan `src/compare.py` (#14: `compare_reports` & `compare_summary`) dan unit test `tests/test_compare.py` berdasarkan hasil audit Entri 24
- **Prompt lengkap:**
  ```
  LGTM. implementasikan
  (dilanjutkan peninjauan cakupan kasus: "apakah test case sudah mengcover semua kemungkinan? coba perhatikan dan pikirkan lagi.")
  ```
- **Ringkasan respons:** LLM mengimplementasikan `compare_reports` dan `compare_summary` di `src/compare.py` serta 15 unit test di `tests/test_compare.py` (termasuk tes tambahan untuk perubahan `std`-only, urutan kolom ditukar, dan indeks laporan non-default). Pada uji pertama ditemukan `pd.merge(how="outer", sort=False)` tetap menyortir kunci secara alfabetis; diperbaiki memakai indeks posisi `_pos_b`/`_pos_a` sehingga 15/15 tes compare dan 156/156 total `pytest` lulus.
- **Hasil:** Berhasil
- **Analisis error (jika ada):** `pd.merge(..., how="outer", sort=False)` di pandas 3 tetap mengurutkan hasil *outer join* sehingga urutan kolom `["a", "hapus", "baru"]` berubah menjadi `["a", "baru", "hapus"]`; diatasi dengan pengurutan eksplisit menggunakan posisi `_pos_b` dan `_pos_a`.
- **Modifikasi manual:** ekspor dan inspeksi manual 11 file CSV *before/after/compare* untuk memverifikasi perilaku `compare_reports` dan `compare_summary`.
- **Tindak lanjut:** lakukan audit ulang menyeluruh terhadap celah validasi dan skenario uji di Entri 26.
- **Commit terkait:** `8cc85ff` feat: add before/after report comparison and dataset summary; `5e3085f` test: cover std-only changes, reordered columns, and non-default index in compare

### Entri 26
- **Tanggal:** 29 Nov 2026, 16.11 WIB
- **Anggota:** Naufal
- **Alat LLM:** Gemini 4 Carbon (audit), Gemini 4 Neon (penerapan hardening)
- **Teknik:** Self-review, Chain of thought, Iterative refinement
- **Tujuan prompt:** Mengaudit ulang `src/compare.py` dan `tests/test_compare.py` untuk mencari celah validasi/edge case tersisa, menerapkan perbaikannya, dan memverifikasi kesiapan commit
- **Prompt lengkap:**
  ```
  sudah semua?
  periksa lagi. pikirkan kembali kasus2nya
  (dilanjutkan: "got it. terapkan" -> "audit lagi. is everything good now?")
  ```
- **Ringkasan respons:** Audit menemukan 3 celah kode (`n_missing=np.inf` melempar `OverflowError` alih-alih `ValueError`, kolom skema kembar/`None` belum ditolak, serta overflow `selisih_mean` pada `±1e308`) dan 2 skenario uji yang belum tercakup (efek berantai `impute(..., "drop")` pada `pct_missing` kolom lain serta `compare_summary` pada 0 baris). Perbaikan diterapkan beserta 3 tes tambahan, lalu audit stres akhir mengonfirmasi 18/18 tes compare (159/159 total `pytest`) lulus dan eksekusi 50.000 baris selesai dalam 0,05 detik.
- **Hasil:** Berhasil
- **Analisis error (jika ada):** `vals.round().astype("Int64")` melempar `OverflowError` saat laporan rusak memuat `np.inf`; diperketat di `_validasi_laporan` agar hanya menerima bilangan bulat non-negatif yang *finite* dan melempar `ValueError` berbahasa Indonesia.
- **Modifikasi manual:** peninjauan temuan audit dan konfirmasi akhir sebelum push PR.
- **Tindak lanjut:** commit `PROMPT_LOG.md`, push `feat/naufal-compare-reports`, buka PR `Closes #14` (reviewer: Berwyn), lalu lanjut Issue #4 (`data/sample/dirty_sales_id.csv`).
- **Commit terkait:** `1fee391` fix: harden compare report validation and handle mean diff overflow

### Entri 27
- **Tanggal:** 29 Nov 2026
- **Anggota:** Berwyn Izzut Taghyir
- **Alat LLM:** Claude (Claude Code, model Opus 5.5)
- **Teknik:** Role prompting, Self-review, Constraint prompting ("JANGAN menulis ulang kodenya"), Output formatting (tabel)
- **Tujuan prompt:** meminta LLM meninjau `src/cleaner.py` di `main` tanpa menulis ulang kode, untuk menemukan mutasi input, masalah NaN/kolom kosong/tipe campuran, ketidaksesuaian kontrak, dan kasus yang belum dites
- **Prompt lengkap:**
  ```
  Kamu adalah code reviewer yang teliti. Tinjau src/cleaner.py berikut.
  JANGAN menulis ulang kodenya. Cari:
  1. Fungsi yang (tanpa sengaja) mengubah DataFrame input.
  2. Penanganan NaN, kolom kosong, kolom bertipe campuran.
  3. Ketidaksesuaian dengan kontrak SPEC.md
  4. Kasus yang belum dites.
  Format jawaban: tabel | No | Fungsi | Masalah | Tingkat (tinggi/sedang/rendah) | Saran perbaikan |
  ```
- **Ringkasan respons:** LLM membaca `cleaner.py` dan tabel kontrak `SPEC.md` §6 di `main`, lalu menjalankan 21 kasus uji tepi sebelum menyusun tabel 13 temuan.
  - **Mutasi input:** tidak ditemukan; kelima fungsi memakai `df.copy()` dan sudah punya tes "input tidak berubah".
  - **Tinggi (1):** `impute` mean pada kolom `Int64` melempar `TypeError` (alur `convert_type(int)` → `impute(mean)` pasti gagal).
  - **Sedang (4):** `convert_type` int crash untuk angka di luar int64 dan membulatkan diam-diam angka ≥ 17 digit; `convert_type` datetime membaca `20261127` sebagai 1970; `impute` mean/median pada kolom `boolean` melempar `TypeError`; kasus-kasus tersebut belum dites.
  - **Rendah (8):** bool dianggap numerik di `handle_outliers` (`True` → 0.5), batas `NaN` diterima tanpa error, `drop_duplicates(subset=[])` memberi error internal pandas, nama kolom kembar memberi pesan menyesatkan, kolom bool di `convert_type(float)` jadi NaN semua, `standardize_text` mengubah dtype `str` → `object`, teks kontrak SPEC soal spasi ganda tidak sesuai kode, `impute` pada kolom semua NaN diam-diam tidak berubah.
- **Hasil:** Berhasil
- **Analisis error (jika ada):** placeholder `<tempel kontrak dari SPEC.md>` terkirim tanpa diisi; LLM mengambil kontrak dari `SPEC.md` di repo. Setiap temuan dibuktikan dengan menjalankan kode (bukan dugaan), misalnya `TypeError: Invalid value '2.3333333333333335' for dtype 'Int64'` dan `12345678901234567` → `12345678901234568`. Batasan "JANGAN menulis ulang kodenya" membuat jawaban fokus pada temuan, sehingga perbaikan bisa dipilih berdasarkan tingkat risiko.
- **Modifikasi manual:** tidak ada
- **Tindak lanjut:** perbaiki temuan tingkat tinggi–sedang (Entri 28); temuan rendah dicatat saja
- **Commit terkait:** — (review, tanpa perubahan kode)

### Entri 28
- **Tanggal:** 29 Nov 2026
- **Anggota:** Berwyn Izzut Taghyir
- **Alat LLM:** Claude (Claude Code, model Opus 5.5)
- **Teknik:** Context setting (melanjutkan tabel temuan Entri 27), Constraint prompting (hanya tingkat tinggi–sedang)
- **Tujuan prompt:** memperbaiki temuan self-review Entri 27 yang berisiko tinggi dan sedang
- **Prompt lengkap:**
  ```
  Perbaiki masalah dengan tingkat risiko tinggi - sedang
  ```
- **Ringkasan respons:** LLM membuat branch `fix/berwyn-cleaner-self-review` dari `main`, lalu menulis 12 tes lebih dulu (9 gagal sebelum perbaikan) sebelum mengubah kode:
  - `impute`: kolom `Int64` diubah ke `Float64` bila nilai pengisi pecahan (bulat tetap `Int64`); kolom bool ditolak untuk mean/median dengan `ValueError` "gunakan modus". Logika `Int64` → `Float64` digabung dengan `handle_outliers` lewat helper `_perlu_float_nullable`.
  - `convert_type` int: helper `_ke_int` membaca bilangan bulat langsung tanpa lewat float, sehingga angka besar tetap presisi; nilai di luar int64 menjadi NA dan dihitung gagal.
  - `convert_type` datetime: angka diubah ke teks lebih dulu (`20261127` → 27 Nov 2026); serial Excel `45000` dihitung gagal.

  Docstring `impute` dan `convert_type` diperbarui. Hasil `python -m pytest tests`: 171 passed tanpa warning; 50.000 baris `convert_type` int 0,14 detik, datetime 0,07 detik.
- **Hasil:** Berhasil
- **Analisis error (jika ada):** satu tes buatan LLM sendiri salah: `"1.234.567.890.123.456.789"` dikira di luar rentang int64, padahal nilainya ±1,2 × 10¹⁸ (batas int64 ±9,2 × 10¹⁸). LLM memeriksa ulang, lalu mengganti contohnya dengan angka yang benar-benar di luar rentang, tanpa mengubah kode perbaikan.
- **Modifikasi manual:** tidak ada
- **Tindak lanjut:** PR `fix/berwyn-cleaner-self-review` ke `main` (terkait #19); temuan rendah Entri 27 dicatat untuk dikerjakan bila waktu cukup
- **Commit terkait:** `fede921` fix: handle Int64/boolean impute, large ints, and numeric dates in cleaner

### Entri 29
- **Tanggal:** 29 Nov 2026
- **Anggota:** Berwyn Izzut Taghyir
- **Alat LLM:** Claude (Claude Code, model Opus 5.5)
- **Teknik:** Constraint prompting ("hanya pandas dan openpyxl"), Output formatting (daftar 4 file bernomor dengan isi yang ditentukan)
- **Tujuan prompt:** membuat file uji nyata (bukan objek di memori) untuk uji silang `src/loader.py` milik Marshaniswah, sesuai bagian Berwyn di Issue #19
- **Prompt lengkap:**
  ```
  Tulis skrip Python singkat yang membuat 4 file uji di folder tmp_uji/:
  1) latin1.csv  - encoding latin-1, berisi kata "Café" dan "José"
  2) titikkoma.csv - pemisah ";" dan angka "1.234,5"
  3) kosong.csv  - 0 byte
  4) multi.xlsx  - 2 sheet berbeda
  Hanya pandas dan openpyxl.
  ```
- **Ringkasan respons:** LLM menulis skrip yang membuat keempat file, lalu menjalankannya dan memeriksa `latin1.csv` per byte (`é` tersimpan sebagai `0xE9`, jadi benar latin-1, bukan UTF-8). Tanpa diminta, LLM juga memuat keempat file dengan `load_file` dari `main`:
  - `latin1.csv`: `José`, `Café Nusantara` terbaca benar.
  - `titikkoma.csv` (`decimal=","`): pemisah `;` terdeteksi, `1.234,5` → 1234.5.
  - `kosong.csv`: `LoadError: File 'kosong.csv' kosong (0 byte).`
  - `multi.xlsx`: hanya sheet pertama yang dibaca, sheet kedua diabaikan tanpa pemberitahuan.

  LLM mengingatkan bahwa `tmp_uji/` belum ada di `.gitignore`. Skrip lalu disimpan sebagai `scripts/buat_file_uji.py` (ditambah petunjuk cara menjalankan), `tmp_uji/` ditambahkan ke `.gitignore`, dan tabel hasil uji dikirim sebagai komentar di Issue #19.
- **Hasil:** Berhasil
- **Analisis error (jika ada):** tidak ada error. Satu temuan perilaku: Excel multi-sheet hanya dibaca sheet pertamanya tanpa pemberitahuan. Ini sesuai tes loader yang ada, jadi bukan bug, tetapi dicatat sebagai saran UI untuk integrasi #17.
- **Modifikasi manual:** tidak ada
- **Tindak lanjut:** PR `test/berwyn-loader-crosstest` (terkait #19); Naufal memindahkan tabel hasil ke TESTING.md (#18)
- **Commit terkait:** `f1b3ffe` test: add loader cross-test file generator

### Entri 30
- **Tanggal:** 29 Nov 2026, 17.30 WIB
- **Anggota:** Marshaniswah
- **Alat LLM:** Gemini 4 Neon
- **Teknik:** Role prompting, Context setting, Few-shot prompting, Constraint prompting, Output formatting
- **Tujuan prompt:** Integrasi Tahap 2 / Final Issue #17 — menghapus seluruh stub tersisa di `app.py` dan menghubungkan `src/profiler.py` (`profile_columns`, `count_duplicates`, `count_inf`, `detect_outliers`) serta `src/compare.py` (`compare_summary`, `compare_reports`) secara end-to-end
- **Prompt lengkap:**
  ```
  Kamu adalah senior Python & Streamlit developer yang teliti pada integrasi end-to-end, penanganan edge case, dan performa UI hingga 50.000 baris.

  KONTEKS
  Seluruh 5 modul inti di src/ kini sudah lengkap dan lulus 171 tes pytest di main:
  - src/loader.py: load_file, LoadError (sudah terintegrasi di app.py)
  - src/history.py & src/cleaner.py: History, Step + 5 aksi cleaner (sudah terintegrasi di app.py)
  - src/profiler.py (baru masuk main):
    * profile_columns(df) -> pd.DataFrame (10 kolom tetap; ±inf diabaikan di statistik; bool/complex non-numerik)
    * count_duplicates(df) -> int
    * count_inf(df) -> dict[str, int] ({kolom: jumlah_inf}, {} jika bersih)
    * detect_outliers(df, col, method="iqr", threshold=1.5) -> tuple[pd.Series, float, float]
      (mengembalikan (mask, nan, nan) jika tidak ada nilai finite, atau raise ValueError untuk kolom non-numerik/duplikat)
  - src/compare.py (baru masuk main):
    * compare_reports(before, after) -> pd.DataFrame (16 kolom perbandingan per kolom + status)
    * compare_summary(df_before, df_after) -> pd.DataFrame (4 metrik tingkat dataset: baris, kolom, duplikat, total kosong)

  TUGAS (INTEGRASI TAHAP 2 / FINAL ISSUE #17)
  Pada branch baru feat/marsha-ui-full dari main, selesaikan integrasi penuh app.py dengan menghapus
  seluruh stub yang tersisa:
  1. Ganti _stub_profile_columns, _stub_count_duplicates, _stub_detect_outliers, dan _stub_compare_reports
     dengan impor asli dari src.profiler dan src.compare.
  2. Di Bagian 1 (metrik atas) & Bagian 2 (Laporan Kualitas + Deteksi Outlier):
     - Tampilkan jumlah duplikat asli dari count_duplicates(df_current) (dengan caching).
     - Tampilkan laporan kualitas asli dari profile_columns(df_current) (tetap pakai @st.cache_data).
     - Panggil count_inf(df_current); jika tidak kosong, tampilkan peringatan st.warning(...) tentang
       nilai ±inf yang diabaikan di statistik dasar.
     - Tampilkan hasil deteksi outlier asli dari detect_outliers(df_current, ...) beserta preview baris
       outlier (dibatasi head(20) bila ada outlier).
  3. Di Bagian 3 (aksi handle_outliers):
     - Filter kolom numerik riil (bukan bool/complex, selaras dengan src/profiler.py).
     - Hitung batas bawah/atas otomatis dari detect_outliers asli (tetap pertahankan key ambang _{metode}
       dan key batas dinamis agar berubah saat kolom/metode/ambang berubah).
     - Jika batas yang dikembalikan non-finite (NaN, mis. kolom semua NaN/±inf), tampilkan st.warning
       dan nonaktifkan tombol "Terapkan Aksi" (jangan kirim NaN ke st.number_input).
  4. Di Bagian 6 (Perbandingan Kualitas Sebelum vs Sesudah — AC2):
     - Tampilkan ringkasan tingkat dataset dari compare_summary(df_original, df_current) dan tabel
       perbandingan per kolom dari compare_reports(laporan_awal, laporan_sekarang).
  5. Hapus seluruh kode _stub_* dan semua label "(Stub)" di app.py serta perbarui caption/docstring
     menjadi aplikasi terintegrasi penuh (F1–F6 + AC2).

  CONTOH PERILAKU UI YANG DIHARAPKAN (FEW-SHOT)
  - Kolom konstan (semua nilai 10) dengan z-score: tampilkan 0 outlier dan batas bawah=10.0, atas=10.0
    tanpa error pembagian nol.
  - Kolom numerik berisi np.inf: Bagian 2 menampilkan st.warning jumlah ±inf per kolom, dan statistik
    mean/median tetap finite.
  - Kolom numerik semua NaN pada aksi handle_outliers: tampilkan st.warning batas tidak terdefinisi
    dan tombol "Terapkan Aksi" nonaktif tanpa crash.
  - Setelah menerapkan impute + drop_duplicates: Bagian 6 menampilkan penurunan duplikat & nilai kosong
    pada compare_summary serta status "berubah" pada kolom terkait di compare_reports.

  BATASAN
  - Python 3.12, Streamlit 1.67.0, pandas 3.1.1; tanpa library baru.
  - Jangan ubah file di src/ atau tests/ yang sudah ada.
  - df_original di st.session_state tidak pernah berubah; pratinjau tetap head(100) dan semua
    st.dataframe memakai width="stretch" (tanpa use_container_width).
  - Verifikasi dengan python -m pytest -q (171 passed), Streamlit AppTest end-to-end mencakup seluruh
    skenario di atas, dan uji benchmark 50.000 baris pada alur profil + outlier + aksi + compare.

  FORMAT JAWABAN
  1) Ringkasan perubahan pada app.py (seluruh stub yang dihapus & fitur asli yang aktif).
  2) Hasil verifikasi pytest, AppTest end-to-end (termasuk edge case ±inf, kolom konstan, semua NaN),
     dan waktu proses 50.000 baris.
  ```
- **Ringkasan respons:** LLM menghapus seluruh stub dan label `"(Stub)"` di `app.py`, mengintegrasikan `profile_columns`, `count_duplicates`, `count_inf`, `detect_outliers` (`src/profiler.py`), serta `compare_summary` dan `compare_reports` (`src/compare.py`), menambahkan helper `_kolom_numerik_riil(df)` (mengecualikan `bool`/`complex`/kolom kembar), caching `@st.cache_data` untuk profiling/duplikat/inf, pratinjau 20 baris outlier, serta guard batas non-finite (`NaN`) pada `handle_outliers`. Hasil `python -m pytest -q`: 171 passed (1,24 detik); `AppTest` end-to-end (termasuk `±inf`, kolom konstan z-score, kolom semua `NaN`, `bool`, perbandingan, undo) seluruhnya lulus; benchmark 50.000 baris selesai dalam 0,54 detik.
- **Hasil:** Berhasil
- **Analisis error (jika ada):** tidak ada error pada integrasi maupun seluruh skenario edge case.
- **Modifikasi manual:** menindaklanjuti saran uji silang Berwyn pada PR #49 / Issue #19, ditambahkan helper `_deteksi_info_multisheet()` di `app.py` agar unggahan `.xlsx` multi-sheet menampilkan `st.info` daftar sheet & sheet pertama yang dibaca (terverifikasi langsung pada `tmp_uji/multi.xlsx` dari `scripts/buat_file_uji.py`).
- **Tindak lanjut:** commit `PROMPT_LOG.md`, push branch `feat/marsha-ui-full`, dan buka PR ke `main` dengan `Closes #17` (reviewer: Berwyn).
- **Commit terkait:** `4f891d1` feat: integrate profiler, compare, and multi-sheet notice into streamlit ui

### Entri 31
- **Tanggal:** 29 Nov 2026
- **Anggota:** Marshaniswah
- **Alat LLM:** Gemini 4 Neon
- **Teknik:** Iterative refinement, Context setting, Few-shot prompting
- **Tujuan prompt:** Menindaklanjuti hasil review Berwyn pada PR #50 — memperbaiki kegagalan deteksi & penanganan outlier untuk kolom bernama angka (mis. header tahun Excel bertipe `int`), merapikan tampilan pesan `KeyError`, menghapus banner sukses lama saat aksi berikutnya gagal, serta menambahkan catatan saran IQR saat z-score tidak dapat mendeteksi outlier pada data kecil.
- **Prompt lengkap:**
  ```
  [Wynnzzz](https://github.com/Wynnzzz)left a comment
  Integrasi penuhnya sudah rapi, terima kasih! Saya uji dengan Streamlit AppTest pada hasil merge PR ini dengan main:
  Bug batas 0/0 dari PR [#41](https://github.com/Wynnzzz/praktikum-vibecoding-kelompok-04/pull/41) sudah hilang. Pada harga = [10, 20, 30, 25, 1000], batas otomatis 5–45, dan cap hanya memotong 1000 menjadi 45.
  Semua stub sudah diganti modul asli (profiler, count_inf, detect_outliers, compare_summary, compare_reports), dan tidak ada exception.
  Info multi-sheet Excel dari saran [#19](https://github.com/Wynnzzz/praktikum-vibecoding-kelompok-04/issues/19) sudah masuk.
  python -m pytest: 171 passed, dan tidak ada konflik dengan main.
  Masih ada satu hal yang perlu diperbaiki sebelum merge.
  Perlu diperbaiki
  Deteksi outlier gagal untuk kolom yang namanya angka
  _kolom_numerik_riil mengubah nama kolom non-string menjadi str(col):
  hasil.append(str(col) if not isinstance(col, str) else col)
  Padahal detect_outliers(df_current, "2024", ...) mencari kolom bertipe int 2024, jadi muncul KeyError.
  Diuji dengan df = pd.DataFrame({2024: [1, 2, 3, 100], 2025: [5, 6, 7, 8]}):
  Bagian 2 menampilkan error "Kolom '2024' tidak ditemukan di data."
  Aksi handle_outliers untuk kolom itu ikut nonaktif.
  Ini bukan kasus langka: header berupa tahun atau angka pada file Excel dibaca pd.read_excel sebagai int.
  Usulan:
  Simpan nama kolom aslinya: hasil.append(col).
  Saat menampilkan KeyError, pakai st.error(err.args[0]), karena str(KeyError(...)) menambahkan tanda kutip ganda di pesan.
  Catatan kecil (tidak memblokir)
  Pesan sukses lama masih tampil saat aksi gagal (catatan dari review PR [#41](https://github.com/Wynnzzz/praktikum-vibecoding-kelompok-04/pull/41)). Contohnya impute mean pada harga (sukses), lalu impute mean pada kota (gagal): pesan hijau "berhasil diterapkan" dan pesan error tampil bersamaan. Kosongkan last_info dan last_warning di cabang except.
  Peringatan z-score untuk data kecil (opsional). Dengan ambang 3, z-score tidak bisa mendeteksi outlier bila nilai finite ≤ 10 (|z| maksimum = (n-1)/√n). Contohnya [1, 2, 3, 4, 100] menampilkan 0 outlier. Bisa ditambah st.caption yang menyarankan IQR.
  Setelah poin kolom bernama angka diperbaiki, saya review ulang.
  ```
- **Ringkasan respons:** LLM memperbaiki seluruh poin review pada `app.py` dan menemukan masalah lanjutan di `src/history.py` (`History._eksekusi_langkah` sebelumnya menolak nama kolom non-`str` sehingga `handle_outliers` pada kolom `int` `2024` akan gagal saat diterapkan). Perbaikan meliputi: (1) `_kolom_numerik_riil(df)` menyimpan nama kolom asli (`hasil.append(col)`) dan `History._eksekusi_langkah` menerima nama kolom hashable non-kosong termasuk `int`, (2) helper `_format_error(err)` menggunakan `err.args[0]` untuk `KeyError`, (3) `last_info` dan `last_warning` dikosongkan pada cabang `except` di Bagian 3, (4) helper `_catatan_zscore_data_kecil()` menampilkan `st.caption` saran IQR di Bagian 2 & 3 saat `(n - 1) / sqrt(n) <= threshold`, serta (5) menambah tes regresi `test_apply_dan_ekspor_kolom_bernama_angka` di `tests/test_history.py`. Verifikasi: `python -m pytest -q` (172 passed, 1,44 detik), `AppTest` seluruh skenario regresi PR #50 (`FULL_INTEGRATION_APPTEST_PASSED`), dan benchmark 50.000 baris selesai dalam 0,48 detik.
- **Hasil:** Berhasil
- **Analisis error (jika ada):** saat menguji end-to-end kolom bertipe `int` (`2024`), terdeteksi pula validasi `isinstance(step.column, str)` di `src/history.py` yang menolak kolom angka saat `History.apply` dipanggil; langsung diperbaiki dan dikunci dengan tes regresi `test_apply_dan_ekspor_kolom_bernama_angka`.
- **Modifikasi manual:** tidak ada
- **Tindak lanjut:** commit `PROMPT_LOG.md`, push ke branch `feat/marsha-ui-full` (memperbarui PR #50), dan beri kabar ke Berwyn untuk review ulang.
- **Commit terkait:** `c8e78e6` fix: preserve numeric column names, clear stale feedback, and add small-n zscore hint

### Entri 32
- **Tanggal:** 29 Nov 2026
- **Anggota:** Marshaniswah
- **Alat LLM:** Gemini 4 Neon
- **Teknik:** Role prompting, Context setting, Few-shot prompting, Constraint prompting, Output formatting
- **Tujuan prompt:** Melaksanakan uji silang antarmodul (Issue #19) terhadap `src/profiler.py` dan `src/compare.py` (milik Naufal) bersama `src/loader.py`, `src/cleaner.py`, dan `src/history.py`, mencakup edge case, immutability, dan uji skala 50.000 baris (AC1).
- **Prompt lengkap:**
  ```
  Kamu adalah QA engineer & senior Python developer yang teliti pada pengujian silang antarmodul (integration & adversarial testing) untuk pipeline pandas.

  KONTEKS
  Pada repositori praktikum-vibecoding-kelompok-04 (main terbaru: ad65c1e), seluruh modul inti sudah terintegrasi:
  - src/loader.py (Marshaniswah): load_file, LoadError
  - src/cleaner.py (Berwyn): impute, drop_duplicates, handle_outliers, standardize_text, convert_type
  - src/history.py (Marshaniswah): History, Step
  - src/profiler.py (Naufal): profile_columns, count_duplicates, count_inf, detect_outliers
  - src/compare.py (Naufal): compare_reports, compare_summary

  TUGAS (ISSUE #19 — UJI SILANG PROFILER & COMPARE)
  Pada branch baru test/marsha-profiler-compare-crosstest dari main, susun pengujian silang terhadap src/profiler.py dan src/compare.py (milik Naufal) di file baru tests/test_crosstest_profiler_compare.py, lalu jalankan dan laporkan hasilnya secara objektif:

  1. Alur silang loader -> profiler:
     - Muat file nyata di tmp_path (CSV pemisah ';' dengan decimal=',', CSV encoding latin-1, dan Excel .xlsx dengan header angka 2024/2025) lewat load_file, lalu uji profile_columns, count_duplicates, dan detect_outliers.
  2. Konsistensi silang profiler <-> cleaner:
     - Pastikan count_duplicates(df) selalu sama dengan len(df) - len(drop_duplicates(df)) termasuk saat ada NaN/pd.NA dan sesudah standardize_text memunculkan duplikat baru.
     - Uji detect_outliers (IQR & z-score) bersama handle_outliers (remove & cap): cek batas tepat di tepi (x == lower / x == upper), kolom Int64 nullable dengan batas pecahan, kolom mengandung ±inf, kolom konstan, dan kolom semua NaN.
  3. Alur silang History (multi-aksi + undo) -> compare:
     - Jalankan rangkaian 5 aksi cleaner lewat History.apply, lalu cek akurasi angka compare_reports dan compare_summary terhadap hitungan manual.
     - Setelah seluruh langkah di-undo kembali ke awal, pastikan compare_reports menandai seluruh kolom "tidak berubah" dan compare_summary berselisih 0.
  4. Edge case, immutability, & validasi compare_reports / compare_summary:
     - Kolom baru & kolom dihapus (cek pula nilai dtype_sebelum/dtype_sesudah pada sisi yang kosong), nama kolom kembar, tipe category/datetime64/boolean nullable, DataFrame 0 baris, input tidak berubah (immutability), dan penolakan skema tidak valid (ValueError).
  5. Uji skala AC1 (50.000 baris):
     - Verifikasi profile_columns, count_duplicates, count_inf, detect_outliers, compare_reports, dan compare_summary berjalan tanpa error pada 50.000 baris dan catat waktu eksekusinya.

  CONTOH KASUS & HASIL YANG DIHARAPKAN (FEW-SHOT)
  - CSV ';' + decimal=',' berisi "1.234,5" dan "25,75": load_file menghasilkan float64, lalu profile_columns menghitung mean=630.125 tanpa NaN.
  - Data dengan nilai np.inf: count_inf melaporkan jumlah ±inf, detect_outliers menandai ±inf sebagai outlier (True), dan periksa konsistensinya saat diteruskan ke handle_outliers(action="remove"/"cap").
  - Setelah standardize_text menyamakan " Bandung " dan "bandung": count_duplicates naik dan selisih_unique di compare_reports bernilai negatif dengan status "berubah".

  BATASAN
  - Python 3.12, pandas 3.1.1, numpy 2.5.5, pytest 9.2.0; tanpa library baru.
  - JANGAN mengubah src/profiler.py, src/compare.py, atau modul src/ lain. Jika ditemukan bug atau ketidakkonsistenan antarmodul, JANGAN disembunyikan — buktikan dengan hasil eksekusi aktual dan catat jelas sebagai temuan bug/catatan untuk Issue #19.
  - Jangan sentuh .github/ISSUE_TEMPLATE/fitur.md.
  - Jalankan python -m pytest -q untuk memastikan seluruh tes existing + tes uji silang terverifikasi.

  FORMAT OUTPUT
  1) File tests/test_crosstest_profiler_compare.py yang bersih dan mudah dibaca.
  2) Ringkasan eksekusi pytest dan daftar temuan bug/catatan silang (jika ada).
  3) Tabel hasil uji silang (kolom: No | Modul / Skenario | Input | Hasil yang diharapkan | Hasil sebenarnya | Status) yang siap ditempel ke komentar Issue #19 dan TESTING.md (#18).
  ```
- **Ringkasan respons:** LLM menjalankan probe eksploratif terhadap perilaku silang antarmodul, lalu menulis 12 skenario uji silang dalam 5 kelompok di `tests/test_crosstest_profiler_compare.py` tanpa mengubah modul di `src/`. Seluruh 12 tes uji silang lulus dalam 1,39 detik (uji skala 50.000 baris selesai dalam 0,19 detik) dan total suite repo `python -m pytest -q`: **184 passed** (1,73 detik). Tidak ditemukan bug pemblokir di `src/profiler.py` maupun `src/compare.py`; dicatat 2 catatan kecil non-memblokir (perbedaan pengecekan `bool` antara `profiler.detect_outliers` dan `cleaner.handle_outliers`, serta belum divalidasinya rentang `pct_missing` `[0, 100]` untuk input buatan manual di `compare_reports`).
- **Hasil:** Berhasil
- **Analisis error (jika ada):** pada eksekusi `pytest` pertama, 2 tes yang memakai `History` gagal dengan `NotImplementedError` karena kesalahan penulisan konstruktor `History(df)` di file tes (padahal parameter opsional pertama `History.__init__` adalah `cleaner_funcs`, bukan `df`); setelah diperbaiki menjadi `History()`, seluruh 184 tes langsung lulus.
- **Modifikasi manual:** menghapus 1 baris kosong di tabel Ringkasan `PROMPT_LOG.md` (antara entri 26 dan 27).
- **Tindak lanjut:** commit `PROMPT_LOG.md`, push branch `test/marsha-profiler-compare-crosstest`, buka PR ke `main` (reviewer: Naufal), dan tempel tabel hasil uji ke komentar Issue #19.
- **Commit terkait:** `75856f8` test: add cross-module tests for profiler and compare (#19)

### Entri 33
- **Tanggal:** 29 Nov 2026
- **Anggota:** Marshaniswah
- **Alat LLM:** Gemini 4 Neon
- **Teknik:** Iterative refinement, Context setting, Constraint prompting, Multimodal feedback (screenshot)
- **Tujuan prompt:** Memoles antarmuka Streamlit (`app.py`, `.streamlit/config.toml`, `assets/`) dengan tema laut pastel hangat, maskot ikan kecil orisinal **Kora** (5 ekspresi lokal), dan visualisasi data SVG yang bereaksi langsung terhadap kejernihan data (Issue #52, opsional), lalu menyempurnakan tata letak melalui pratinjau langsung dan tangkapan layar.
- **Prompt lengkap:**
  ```
  [Iterasi 1 — Draf konsep di .github/ISSUE_TEMPLATE/fitur.md + diskusi pilihan]
  Ide tampilan per tahap:
  Belum unggah / Tahap 1 (F1): maskot ikan kecil ceria di ombak menyapa untuk mengunggah CSV/Excel.
  Tahap 2 (F2–F3 Laporan & Outlier): maskot memakai kaca pembesar memeriksa kualitas data, duplikat, outlier, dan ±inf.
  Tahap 3–5 (F4–F5 Aksi & Log/Undo): maskot sibuk membersihkan data dengan gelembung/percikan air (dan ekspresi kaget lucu saat validasi error).
  Tahap 6–7 (AC2 Perbandingan & F6 Unduh): maskot merayakan data yang sudah bersih di air jernih siap diunduh.
  Tema warna & tipografi: palet laut pastel hangat (biru laut lembut, merah koral, krem) melalui .streamlit/config.toml + CSS ringan di app.py.
  Batasan aman: hanya aset lokal (tidak bergantung URL eksternal), tidak memperlambat uji 50.000 baris, tidak mengubah src/ maupun kontrak SPEC.md, dan dipotong bila mengganggu stabilitas fitur wajib menjelang code freeze.
  -> Pilihan: "opsi A dan B. Opsi 1 paling dibuatkan nama maskot. dan boleh kita buatkan github issue"

  [Iterasi 2 — Umpan balik visual setelah preview pertama di localhost:8501]
  aku tuh mikirnya lebih maen ke visualisasinya ya, ini mah kayak ngasi2 logo aja setiap stepnya. jadinya si kora ga terllau keliatan dan mungkin karna pakai streamlit jadinya ga terlalu fleksibel ya untuk kreatifitiasnya
  -> Konfirmasi konsep rombak visual: "boleh gas"

  [Iterasi 3 — Umpan balik multimodal (melampirkan screenshot halaman awal)]
  sisa yg penejlasan dibawah Asisten Pembersihan Data dijadiin tengah. terus coba baru kita PR
  ```
- **Ringkasan respons:** LLM mengembalikan template `.github/ISSUE_TEMPLATE/fitur.md` ke kondisi bersih, membuat GitHub Issue #52, membuat 5 ilustrasi maskot ikan kecil **Kora** bergaya cat air konsisten dan dikompres ringan ke `assets/maskot_{sapa,periksa,bersih,kaget,rayakan}.jpg` (360×360, total ~90 KB tanpa URL eksternal), serta menambahkan `.streamlit/config.toml`. Pada iterasi pertama, antarmuka masih memakai strip logo kecil di tiap header; setelah umpan balik visual di iterasi kedua, `app.py` dirombak menjadi **Panggung Sambutan Storybook** (Kora 192px + ombak SVG + 3 kartu alur), **Panggung Kejernihan Laut Dinamis** (warna air keruh → sedang → jernih mengikuti skor 0–100% + gauge lingkaran SVG + gelembung masalah + Kora 172px), **Peta Kelengkapan Kolom** (bar biru vs koral), **Diagram Zona Aman & Outlier SVG** (`[lower, upper]`, median, titik outlier koral), **Kartu Reaksi Aksi** (muncul hanya saat sukses/error), dan **Kartu Transformasi Before → After** di Bagian 6. Pada iterasi ketiga (dari screenshot), pergeseran teks subjudul akibat override CSS bawaan `<p>` Streamlit diperbaiki memakai `<div>` dan selektor spesifik `margin: 0 auto !important; text-align: center !important;`. Verifikasi akhir: `python -m pytest -q` (**184 passed**), `AppTest` 5 transisi Kora (`KORA_UI_ALL_5_STATES_PASSED`), regresi integrasi (`FULL_INTEGRATION_APPTEST_PASSED`), dan benchmark 50.000 baris (**0,74 detik**).
- **Hasil:** Berhasil
- **Analisis error (jika ada):** (1) Saat preview pertama, pendekatan stiker 48px per judul terasa repetitif sehingga dirombak ke visualisasi data & panggung laut dinamis. (2) Pada screenshot iterasi kedua, teks subjudul di bawah *"Asisten Pembersihan Data"* bergeser ke kiri karena aturan `[data-testid="stMarkdownContainer"] p { margin: 0 0 1rem; }` bawaan Streamlit menimpa `margin: 0 auto`; teratasi dengan mengganti `<p>` ke `<div>` dan menaikkan spesifisitas CSS.
- **Modifikasi manual:** tidak ada
- **Tindak lanjut:** commit `PROMPT_LOG.md`, push branch `feat/marsha-ui-ponyo`, dan buka PR ke `main` dengan `Closes #52` (reviewer: Berwyn).
- **Commit terkait:** `9165b22` feat: add ocean theme, Kora mascot clarity stage, and SVG data visualizations (#52)

### Entri 34
- **Tanggal:** 30 Nov 2026
- **Anggota:** Marshaniswah
- **Alat LLM:** Gemini 4 Neon
- **Teknik:** Iterative refinement, Few-shot prompting
- **Tujuan prompt:** Merapikan label antarmuka di `app.py` agar nama fungsi/parameter bertipe snake_case (seperti `handle_outliers`, `drop_duplicates`, `n_missing`, `zscore`) tampil dalam bahasa yang ramah pengguna sebelum Berwyn melanjutkan integrasi fitur rekomendasi AI (`#25`).
- **Prompt lengkap:**
  ```
  jadi2. sama step2nya itu masih kayak gini contoh handle_outliers jadi Handle Outliers gitu2. jadi kita perbaikin UI-nya dulu baru dia lanjut llm_suggest
  ```
- **Ringkasan respons:** LLM menambahkan pemetaan label ramah pengguna (`_LABEL_AKSI`, `_LABEL_STRATEGI_IMPUTE`, `_LABEL_METODE_OUTLIER`, `_LABEL_AKSI_OUTLIER`, `_LABEL_TIPE_KONVERSI`, `_LABEL_SEP`, `_LABEL_DESIMAL`, `_LABEL_ENCODING`) menggunakan `format_func` pada seluruh `st.selectbox` (sehingga nilai internal `Step` & `src/cleaner.py` tetap utuh 100%), menambahkan helper `_format_parameter_log()` agar kolom aksi & parameter pada tabel Log Langkah (Bagian 5) terbaca natural, merapikan pesan sukses/peringatan, serta menerapkan `column_config` dan `hide_index=True` pada tabel laporan kualitas, log langkah, ringkasan, dan perbandingan. Verifikasi: `python -m pytest -q` (**184 passed** dalam 2,50 detik), `AppTest` integrasi penuh + 5 state Kora lulus seluruhnya, dan benchmark 50.000 baris selesai dalam 0,62 detik.
- **Hasil:** Berhasil
- **Analisis error (jika ada):** tidak ada; seluruh tes existing dan `AppTest` langsung lulus karena `format_func` dan `column_config` hanya mengubah tampilan label tanpa mengubah nilai internal.
- **Modifikasi manual:** tidak ada
- **Tindak lanjut:** commit `PROMPT_LOG.md`, push branch `fix/marsha-ui-labels`, dan buka PR ke `main` (reviewer: Berwyn) agar UI rapi terlebih dahulu sebelum `#25` (`src/llm_suggest.py`).
- **Commit terkait:** `b12cca1` style: use human-friendly labels for actions, options, logs, and table headers

### Entri 35
- **Tanggal:** 30 Nov 2026
- **Anggota:** Marshaniswah
- **Alat LLM:** Gemini 4 Neon
- **Teknik:** Role prompting, Context setting, Constraint prompting, Self-review / Adversarial auditing, Output formatting
- **Tujuan prompt:** Memasang dan melakukan self-review menyeluruh pada slot tombol & kartu **Rekomendasi Pembersihan AI (Kora AI)** di `app.py` (privasi tanpa data mentah, sanitasi XSS/HTML, seluruh jalur fallback & redaksi rahasia) agar siap *plug-and-play* dengan `src/llm_suggest.py` (Issue #25).
- **Prompt lengkap:**
  ```
  Kamu adalah senior Python & Streamlit developer yang teliti pada keamanan privasi data, fallback error handling, dan kompatibilitas integrasi antarmodul.

  KONTEKS
  Pada branch feat/marsha-ui-ai-slot (dari main acf19ce), telah dipasang tombol "Minta Rekomendasi Pembersihan AI" dan kartu Kora AI di app.py sebagai slot plug-and-play untuk Issue #25 (src/llm_suggest.py milik Berwyn).

  TUGAS
  Lakukan self-review menyeluruh terhadap implementasi slot Rekomendasi AI di app.py:
  1. Periksa keamanan privasi: pastikan tidak ada data mentah (nilai baris DataFrame) yang dikirim ke src.llm_suggest.suggest_cleaning — hanya ringkasan profile_columns, n_rows, n_duplicates, dan inf_counts.
  2. Periksa sanitasi HTML & XSS: pastikan seluruh field dari respons LLM (summary, kolom, aksi, rekomendasi, alasan, notice) aman bila mengandung karakter khusus HTML (<, >, &).
  3. Periksa seluruh jalur fallback: modul belum ada (ModuleNotFoundError), API key kosong/error runtime, return berupa dict parsial, return berupa string Markdown, dan reset state ai_suggestion saat unggah ulang / aksi diterapkan / Undo.
  4. Periksa konsistensi visual dengan tema laut pastel Kora dan tidak ada regresi pada pytest (184 tes), AppTest, maupun uji 50.000 baris.

  BATASAN
  - Jangan ubah modul di src/ atau menambah library baru.
  - Jika ditemukan celah pada app.py, langsung perbaiki lalu verifikasi ulang dengan pytest & AppTest.

  FORMAT OUTPUT
  1) Daftar temuan self-review (beserta perbaikan bila ada).
  2) Ringkasan verifikasi akhir, lalu siap untuk commit, Entri 35 PROMPT_LOG.md, PR ke main, dan komentar kontrak ke Issue #25.
  ```
- **Ringkasan respons:** LLM mengaudit implementasi slot Rekomendasi AI di `app.py` dan menemukan 4 celah nyata lalu langsung memperbaikinya: (1) membedakan `ModuleNotFoundError` karena `src.llm_suggest` belum ada vs dependensi internal yang hilang (`err.name`), (2) menambahkan `_normalisasi_daftar_saran()` agar field `suggestions` bertipe `str`/`int` tidak terpecah per huruf atau memicu `TypeError`, (3) mengarahkan respons kosong (`""` atau `dict` kosong) ke fallback lokal, dan (4) menambahkan `_ringkas_error_aman()` untuk meredaksi pola `?key=...`/`api_key`/`Bearer ...` menjadi `[REDACTED]` pada pesan `notice`. Verifikasi: `python -m pytest -q` (**184 passed**, 2,22 detik), `AppTest` regresi + 5 state Kora + uji adversarial XSS/redaksi/fallback (`AI_SLOT_SELF_REVIEW_ALL_PASSED`), benchmark 50.000 baris (**0,53 detik**), serta pratinjau langsung di `localhost:8501`.
- **Hasil:** Berhasil
- **Analisis error (jika ada):** 4 celah penanganan error/normalisasi ditemukan dan ditutup pada tahap self-review sebelum commit; tidak ada regresi pada 184 tes maupun alur integrasi.
- **Modifikasi manual:** tidak ada
- **Tindak lanjut:** commit `PROMPT_LOG.md`, push branch `feat/marsha-ui-ai-slot`, buka PR ke `main` (reviewer: Berwyn), dan kirim komentar kontrak `suggest_cleaning` ke Issue #25.
- **Commit terkait:** `ecc48ab` feat: add Kora AI cleaning recommendation slot with plug-and-play fallback (#25)

### Entri 36
- **Tanggal:** 30 Nov 2026
- **Anggota:** Berwyn Izzut Taghyir
- **Alat LLM:** Claude (Claude Code, model Opus 5.5)
- **Teknik:** Role prompting, Context setting, Constraint prompting (tanpa streamlit, parameter persis, tanpa memanggil API sungguhan di tes), Output formatting ("isi lengkap kedua file saja")
- **Tujuan prompt:** membuat modul saran pembersihan berbasis LLM (`src/llm_suggest.py`) beserta tesnya untuk Issue #25, lalu menyesuaikannya dengan slot UI yang sudah disiapkan Marshaniswah di PR #55
- **Prompt lengkap:**
  ```
  Kamu adalah senior Python developer. Saya butuh KODE, bukan saran pembersihan.

  Konteks: aplikasi Streamlit "Asisten Pembersihan Data". Buat file src/llm_suggest.py
  (TIDAK boleh mengimpor streamlit) dan tests/test_llm_suggest.py.

  Fungsi yang dibutuhkan:

  1. build_summary(df, profile_df, n_duplicates) -> dict
     - profile_df berkolom: column, dtype, pct_missing, n_unique, n_outliers.
     - Tambahkan 2 metrik yang dihitung dari df (hanya angka, bukan isi data):
       * n_unique_normalized: jumlah unik setelah str.lower().str.strip() dan spasi ganda
         dirapikan (hanya kolom teks, selain itu None)
       * pct_numeric_like: persen nilai non-kosong yang bisa diubah jadi angka,
         termasuk format Indonesia "1.234,5" (hanya kolom teks, selain itu None)
     - Hasil: {"n_baris":..., "n_duplikat":..., "kolom":[{...}, ...]}

  2. get_suggestions(summary: dict) -> list[dict]
     - Kirim json.dumps(summary) sebagai pesan user ke API Google AI Studio memakai SDK resminya,
       dengan konstanta SYSTEM_PROMPT di atas file (isi persis seperti di bawah).
     - API key dari environment LLM_API_KEY (python-dotenv). Tidak ada -> raise
       LLMUnavailable("Fitur saran nonaktif: LLM_API_KEY belum diatur").
     - Timeout 20 detik; error jaringan -> LLMUnavailable dengan pesan Indonesia.
     - Pisahkan pemanggilan API ke fungsi _call_llm(system, user) -> str agar mudah di-mock.

  3. validate_suggestions(raw: str, valid_columns: set[str]) -> list[dict]
     - Parse JSON; tidak valid -> LLMUnavailable.
     - Buang saran jika: aksi tidak ada di ALLOWED, kolom tidak ada di valid_columns
       (kecuali "(semua)" untuk drop_duplicates), atau parameter tidak cocok:
         impute: strategy in {mean, median, mode, drop}
         handle_outliers: action in {remove, cap}   (batas lower/upper TIDAK dari LLM;
                           dihitung aplikasi dengan detect_outliers)
         convert_type: target in {int, float, datetime, str}
         drop_duplicates, standardize_text: parameter kosong
     - Saran yang lolos dikembalikan apa adanya, tidak diterapkan otomatis.

  SYSTEM_PROMPT:
  """
  Kamu asisten pembersihan data untuk pengguna non-programmer.
  Input: JSON ringkasan kualitas per kolom. Kamu TIDAK melihat data mentah.
  Arti metrik: n_unique_normalized < n_unique berarti ada penulisan tidak seragam;
  pct_numeric_like tinggi pada kolom teks berarti kolom sebenarnya angka.
  Aksi yang boleh: impute(strategy: mean|median|mode|drop), drop_duplicates,
  handle_outliers(action: remove|cap), standardize_text, convert_type(target: int|float|datetime|str).
  Jangan sarankan aksi lain. Jangan sarankan convert_type ke angka jika pct_numeric_like < 90,
  sebutkan di alasan bahwa sebagian nilai akan menjadi kosong jika tetap dikonversi.
  Urutkan saran: drop_duplicates -> standardize_text -> convert_type -> handle_outliers -> impute.
  Maksimal 6 saran. Jika data bersih, kembalikan [].
  Jawab HANYA JSON list: [{"kolom": "...", "aksi": "...", "parameter": {...}, "alasan": "<1 kalimat>"}]
  """

  Tes (tanpa memanggil API sungguhan, pakai monkeypatch pada _call_llm):
  - build_summary: "JAKARTA"/"jakarta " dihitung 1 nilai normal; "1.234,5" terhitung numeric-like.
  - validate_suggestions: aksi asing dibuang, kolom asing dibuang, parameter salah dibuang,
    JSON rusak -> LLMUnavailable.
  - get_suggestions tanpa LLM_API_KEY -> LLMUnavailable.

  Format jawaban: isi lengkap kedua file saja, tanpa penjelasan.
  ```
- **Ringkasan respons:** (1) LLM membuat `src/llm_suggest.py` dengan `SYSTEM_PROMPT`, `ALLOWED`, `build_summary` (metrik `n_unique_normalized` dan `pct_numeric_like` memakai regex format Indonesia), `_call_llm` (SDK `google-genai`, timeout 20 detik, import di dalam fungsi), `get_suggestions`, dan `validate_suggestions` (menerima pagar ```` ```json ````, membuang aksi/kolom/parameter yang tidak valid), plus 25 tes dengan `monkeypatch`. (2) Untuk kontrak PR #55, LLM menyarankan modul yang menyesuaikan: menambah `suggest_cleaning(profile_df, *, n_rows, n_duplicates, inf_counts=None, df=None)` yang mengembalikan `dict` (`source`, `summary`, `suggestions`, `notice`) dan mengisi teks `rekomendasi` dari `parameter`, `build_summary` menerima `df=None` dan menghitung `n_outliers` IQR sendiri bila profil tidak menyediakannya, serta satu perubahan di `app.py` untuk meneruskan `df=df_current`.
- **Hasil:** Berhasil; `python -m pytest` 214 passed; kunci API palsu menghasilkan `LLMUnavailable` ("API key not valid") dan app jatuh ke fallback lokal
- **Analisis error (jika ada):** kontrak yang dibuat di prompt 1 (`build_summary`/`get_suggestions`) tidak cocok dengan pemanggilan `suggest_cleaning(profile_df, ...)` di PR #55, dan `profile_columns` memakai kolom `kolom` (bukan `column`) tanpa `n_outliers`; diselesaikan di sisi modul tanpa mengubah tampilan kartu
- **Modifikasi manual:** tidak ada
- **Tindak lanjut:** tambahkan `google-genai==3.6.1` ke `requirements.txt`, isi `LLM_API_KEY` di `.env` lokal untuk uji langsung, buka PR setelah PR #55 di-merge (`Closes #25`)
- **Commit terkait:** `8b8de0f` feat: add LLM cleaning suggestions module with Google AI Studio and OpenRouter support (#25); `bc1ba7d` feat: add apply button for each Kora AI suggestion (bagian `df=df_current`)

### Entri 37
- **Tanggal:** 30 Nov 2026
- **Anggota:** Berwyn Izzut Taghyir
- **Alat LLM:** Claude (Claude Code, model Opus 5.5)
- **Teknik:** Iterative refinement (bertanya kelayakan terlebih dahulu, meminta implementasi versi yang disarankan LLM, lalu memperluas modul dengan penyedia LLM kedua)
- **Tujuan prompt:** menyempurnakan fitur saran Kora AI (#25) dalam dua tahap: (1) saran dari LLM dapat langsung diterapkan ke data tanpa mengisi ulang aksi di Bagian 3, dan (2) modul dapat memakai API key OpenRouter selain Google AI Studio, tanpa mengubah prompt sistem, validasi, maupun kontrak `suggest_cleaning`
- **Prompt lengkap:**
  ```
  Kamu adalah senior Python & Streamlit developer. Pada aplikasi "Asisten Pembersihan Data",
  kartu Kora AI di app.py sudah menampilkan saran dari src/llm_suggest.py, tetapi pengguna
  masih harus mengisi ulang aksinya di Bagian 3.

  Tugas:
  1. Nilai dulu apakah saran LLM sebaiknya diterapkan otomatis penuh atau lewat konfirmasi
     pengguna, dengan mempertimbangkan bahwa LLM tidak melihat data mentah dan SPEC.
  2. Tambahkan tombol "Terapkan" pada setiap saran LLM yang diterapkan lewat History.apply
     (masuk log, bisa Undo, ikut ekspor skrip). Batas handle_outliers wajib dihitung ulang
     dengan detect_outliers, bukan diambil dari LLM. Saran fallback lokal tanpa tombol.
  3. Tambahkan dukungan OpenRouter selain Google AI Studio melalui env LLM_PROVIDER, tanpa
     dependensi baru dan tanpa mengubah SYSTEM_PROMPT, validasi, maupun kontrak suggest_cleaning.

  Batasan: src/ tidak boleh mengimpor streamlit; tes tanpa memanggil API sungguhan.
  Output: kode yang diubah, tes pytest baru, dan hasil verifikasi.
  ```
- **Ringkasan respons:**
  - **Tahap 1–2 (tombol Terapkan):** LLM menjelaskan bahwa pembersihan otomatis penuh berisiko: LLM tidak melihat data mentah, hasilnya bisa berbeda tiap permintaan, dan SPEC menyebut "saran otomatis", bukan "diterapkan otomatis". Usulannya tombol "Terapkan" per saran lewat `History.apply`. Di `app.py` ditambahkan:
    - `_langkah_dari_saran`: mengubah saran menjadi `Step`. Nama kolom dicocokkan lewat `str()` agar kolom bernama angka tetap jalan. Batas `handle_outliers` dihitung ulang dengan `detect_outliers` IQR 1,5, bukan dari LLM.
    - `_terapkan_saran_ai`: menerapkan saran, menghapus saran yang sudah dipakai dari kartu, dan memberi catatan bahwa data sudah berubah.
    - `_pesan_hasil_langkah`: dipakai bersama tombol "Terapkan Aksi" di Bagian 3.

    Tombol hanya muncul untuk saran LLM yang punya `parameter`; saran fallback lokal tetap hanya ditampilkan.
  - **Tahap 3 (route OpenRouter):** LLM memecah `_call_llm` menjadi router berdasarkan env `LLM_PROVIDER`:
    - `google` (default): `_call_google` memakai SDK `google-genai`.
    - `openrouter`: `_call_openrouter` memakai endpoint chat completions lewat `urllib` bawaan Python, tanpa dependensi baru.

    Model diambil dari `LLM_MODEL`; nilai kosong jatuh ke default tiap penyedia. Ditambahkan 7 tes route dengan `urlopen` di-mock, serta penjelasan `LLM_PROVIDER` di `.env.example` dan `README.md`.
- **Hasil:** Berhasil.
  - `AppTest` menerapkan kelima jenis saran berurutan: duplikat 7 → 6 baris, `jumlah` ke int dengan peringatan 1 nilai gagal, `harga` 1000 dipotong ke 45, dan nilai kosong diisi median.
  - Undo mengembalikan langkah terakhir. Saran dengan kolom yang tidak ada menampilkan pesan error tanpa crash.
  - Alur "Terapkan Aksi" manual tetap sama.
  - Kunci palsu ke OpenRouter ditolak (401) dan menjadi `LLMUnavailable`, sehingga app memakai fallback.
  - `python -m pytest`: 221 passed.
- **Analisis error (jika ada):** saat menambah route ditemukan bug: `LLM_MODEL=` kosong (hasil menyalin `.env.example`) terkirim sebagai nama model kosong. Diperbaiki dengan `os.getenv("LLM_MODEL", "").strip() or MODEL_DEFAULT[provider]`.
- **Modifikasi manual:** tidak ada
- **Tindak lanjut:** uji dengan API key asli lewat `.env`, lalu sertakan di PR `src/llm_suggest.py` (`Closes #25`). Beri tahu Marshaniswah bahwa `_render_hasil_rekomendasi_ai` dan blok sukses "Terapkan Aksi" ikut diubah.
- **Commit terkait:** `bc1ba7d` feat: add apply button for each Kora AI suggestion; `8b8de0f` feat: add LLM cleaning suggestions module with Google AI Studio and OpenRouter support (#25) (bagian route OpenRouter)

### Entri 38
- **Tanggal:** 30 Nov 2026
- **Anggota:** Berwyn Izzut Taghyir
- **Alat LLM:** Claude (Claude Code, model Opus 5.5)
- **Teknik:** Iterative refinement berbasis review (LLM membaca review PR, memverifikasi tiap temuan, lalu memperbaikinya)
- **Tujuan prompt:** menindaklanjuti review *Request changes* Marshaniswah pada PR #56 (2 poin wajib dan 3 catatan kecil)
- **Prompt lengkap:**
  1. Membaca review:
  ```
  cek review dari marsha
  ```
  2. Setelah LLM memverifikasi bahwa semua temuan benar:
  ```
  Ya, perbaiki semua
  ```
- **Ringkasan respons:** LLM membaca review PR #56 dan memverifikasi setiap temuan (`detect_outliers` pada kolom semua `NaN` mengembalikan `(nan, nan)`; `kolom: null` membuat saran `drop_duplicates` terbuang; `parameter: null` lolos tetapi tetap `None`; `profile_columns` mengubah nama kolom angka menjadi teks). Perbaikannya:
  - `src/llm_suggest.py`:
    - `validate_suggestions` mengubah `kolom` `null`/kosong pada `drop_duplicates` menjadi `"(semua)"` dan `parameter: null` menjadi `{}`.
    - `SYSTEM_PROMPT` kini menyebut `"(semua)"` dan `"parameter": {}`.
    - `build_summary` mencocokkan nama kolom lewat `str()` (helper `_cari_kolom`) agar kolom bernama angka tetap mendapat metrik.
    - Teks ringkasan menyebut tombol Terapkan.
  - `app.py`:
    - `_langkah_dari_saran` menolak batas outlier yang tidak terhingga.
    - `_terapkan_saran_ai` mengosongkan `last_info`/`last_warning` saat gagal, sehingga banner sukses lama tidak tampil bersama error.
  - 5 tes regresi di `tests/test_llm_suggest.py` dan file baru `tests/test_app_saran_ai.py` (6 tes helper tombol Terapkan).
- **Hasil:** Berhasil.
  - `python -m pytest`: 232 passed.
  - `AppTest`: saran dengan `kolom: null` dan `parameter: null` kini punya tombol Terapkan.
  - Saran `cap` pada kolom semua `NaN` menampilkan error "Batas outlier ... tidak dapat dihitung", dan banner sukses sebelumnya hilang.
- **Analisis error (jika ada):** kelima temuan reviewer valid. Akar masalah poin 2: `SYSTEM_PROMPT` tidak pernah memberi tahu LLM format kolom untuk `drop_duplicates`, sementara validator hanya menerima `"(semua)"`.
- **Modifikasi manual:** tidak ada
- **Tindak lanjut:** push ke `feat/berwyn-llm-suggest` lalu minta review ulang Marshaniswah di PR #56
- **Commit terkait:** `30b5cea` fix: address PR #56 review (NaN outlier bounds, null kolom/parameter, numeric column names)

### Entri 39
- **Tanggal:** 30 Nov 2026
- **Anggota:** Berwyn Izzut Taghyir
- **Alat LLM:** Claude (Claude Code, model Opus 5.5)
- **Teknik:** Constraint prompting ("TANPA menambah fakta yang tidak ada di log", "BELUM ADA (jangan dikarang)"), Output formatting (kolom tabel ditentukan)
- **Tujuan prompt:** menyusun ringkasan teknik dan pasangan sebelum/sesudah di bagian atas `PROMPT_LOG.md` (Issue #20, rencana bagian 9.3) hanya dari isi log
- **Prompt lengkap:**
  ```
  Berikut PROMPT_LOG.md kelompok kami:

  Buat dua bagian ringkasan TANPA menambah fakta yang tidak ada di log:
  1. Tabel "Teknik yang Diterapkan": | Teknik | Nomor entri | Contoh singkat penggunaannya |
  2. Daftar pasangan "Sebelum vs Sesudah" yang memang ada di log, dengan kolom
     | Pasangan | Entri sebelum | Entri sesudah | Apa yang berubah | Pelajaran |
  Jika suatu teknik belum punya contoh, tulis "BELUM ADA" (jangan dikarang).
  ```
- **Ringkasan respons:** LLM membaca kolom **Teknik** Entri 1–38 dengan skrip untuk memetakan teknik ke nomor entri, lalu membaca isi entri pasangan (4, 5, 6, 8, 9, 11, 19–22, 24, 25, 27, 28) dan mengutip contoh dari prompt asli. Hasilnya dua bagian di atas tabel Ringkasan:
  - **Teknik yang Diterapkan:** 10 baris, termasuk umpan balik multimodal (Entri 33) dan prompt singkat tanpa teknik (Entri 4, 5, 8).
  - **Perbandingan Sebelum vs Sesudah:** 5 pasangan yang tercatat (8 → 9, 27 → 28, 4 → 11, 5 → 6, dan 19/21/24 → 20/22/25), plus 1 baris BELUM ADA untuk pasangan constraint loader versi rencana 9.3.
  - Pasangan chain of thought diberi catatan bahwa log tidak memuat pembanding "langsung minta kode tanpa rencana", sehingga perbandingannya rencana → implementasi.
- **Hasil:** Berhasil; setiap angka dan kutipan dicocokkan ulang dengan isi entri
- **Analisis error (jika ada):** pasangan constraint loader yang direncanakan di bagian 9.3 (tanpa vs dengan batasan, kasus `chardet`) tidak pernah dijalankan; pasangan loader yang ada (Entri 5 → 6) memakai teknik lain
- **Modifikasi manual:** tidak ada
- **Tindak lanjut:** buka PR `Closes #20` (reviewer: Marshaniswah, Naufal)
- **Commit terkait:** `e535377` docs: add technique summary and before/after pairs to PROMPT_LOG (#20)

### Entri 40
- **Tanggal:** 1 Des 2026, 00.59 WIB
- **Anggota:** Naufal
- **Alat LLM:** Gemini 4 Neon
- **Teknik:** Context setting, Chain of thought (langkah demi langkah)
- **Tujuan prompt:** Merancang dan membangkitkan dataset kotor kecil buatan kelompok `data/sample/dirty_sales_id.csv` (#4), mendokumentasikan kekotoran tertanam di `data/README.md`, dan menguncinya dengan unit test `tests/test_dataset_sample.py`
- **Prompt lengkap:**
  ```
  dipisah aja kalau gitu. mulai dari task #4. buat steps dan plannya
  (dilanjutkan: "sudah di branch yang benar. Generate!")
  ```
- **Ringkasan respons:** LLM membangkitkan `data/sample/dirty_sales_id.csv` (300 baris × 11 kolom, pemisah `;`, desimal `,`, ribuan `.`, UTF-8 dengan `"Café Latte"`, seed `4`), menyusun `data/README.md` berisi tabel acuan hitungan manual kekotoran tertanam, dan menambahkan 2 tes di `tests/test_dataset_sample.py` yang memverifikasi kecocokan pembacaan `load_file`, `count_duplicates == 5`, tepat `3` outlier IQR pada `jumlah`, `convert_type` `total_bayar -> float` (`13` gagal) & `tanggal -> datetime` (`0` gagal), serta `standardize_text` (`234/234` total `pytest` lulus).
- **Hasil:** Berhasil
- **Analisis error (jika ada):** tidak ada error; seluruh properti dataset langsung cocok dengan kontrak `loader.py`, `profiler.py`, dan `cleaner.py`.
- **Modifikasi manual:** peninjauan skema 11 kolom dan verifikasi manual angka kekotoran tertanam agar selaras dengan skenario `T02` & `T06–T17`.
- **Tindak lanjut:** commit `PROMPT_LOG.md`, push `data/naufal-dirty-sales-id`, buka PR `Closes #4` (reviewer: Marshaniswah), lalu lanjut Issue #15 (`scripts/generate_dirty_data.py` + dataset publik kedua).
- **Commit terkait:** `648e374` data: add small dirty_sales_id.csv sample and documentation

### Entri 41
- **Tanggal:** 1 Des 2026, 08.35 WIB
- **Anggota:** Naufal
- **Alat LLM:** Gemini 4 Neon
- **Teknik:** Context setting
- **Tujuan prompt:** Memastikan kesesuaian pilihan dataset & generator 50.000 baris terhadap spesifikasi tugas Topik 3, lalu membuat `scripts/generate_dirty_data.py`, mengunduh `data/sample/titanic.csv`, memperbarui `data/README.md`, serta menambahkan pengujian di `tests/test_generate_dirty_data.py` (#15)
- **Prompt lengkap:**
  ```
  perlu aku supply beberapa data dulu gk?
  btw data titanic gk kurang banyak kah?
  coba crosscheck di spesifikasi tubesnya @[Spesifikasi Tugas Praktikum Prompt Engineering.pdf]
  timku kebagian task 3 ya

  (dilanjutkan:)
  alright, GO.
  then after that, tell me what you've done and how does that relate to the specification @[Spesifikasi Tugas Praktikum Prompt Engineering.pdf]
  ```
- **Ringkasan respons:** LLM membangkitkan `scripts/generate_dirty_data.py` (CLI deterministik berbasis `numpy.random.default_rng`, tanpa dependensi tambahan, default 50.000 baris × 11 kolom format `;` dan desimal `,` dalam `0,43` detik), mengunduh `data/sample/titanic.csv` (`891 × 15` dari `mwaskom/seaborn-data`), mengabaikan `data/sample/dirty_sales_50k.csv` di `.gitignore`, melengkapi `data/README.md` dengan hasil benchmark nyata (`~1,08` detik total `load_file` + `profile_columns` + `count_duplicates` + `detect_outliers`), dan menambahkan 5 unit/integration test di `tests/test_generate_dirty_data.py` (`239 passed` pada `pytest -q`).
- **Hasil:** Berhasil
- **Analisis error (jika ada):** tidak ada error pada skrip generator maupun test suite.
- **Modifikasi manual:** pengecekan kesesuaian terhadap kriteria penerimaan AC1 (50.000 baris) & AC3 (minimal 2 dataset berbeda) pada spesifikasi tugas.
- **Tindak lanjut:** commit `PROMPT_LOG.md`, push `feat/naufal-generator-50k`, buka PR `Closes #15` setelah PR #4 di-merge ke `main`.
- **Commit terkait:** `f4aa74d` feat(data): add 50k dirty dataset generator and titanic public dataset (#15)

### Entri 42
- **Tanggal:** 1 Des 2026, 09.48 WIB
- **Anggota:** Naufal
- **Alat LLM:** Gemini 4 Carbon (perencanaan), Gemini 4 Neon (implementasi)
- **Teknik:** Role prompting, Chain of thought (langkah demi langkah)
- **Tujuan prompt:** Menyusun rencana uji silang antarmodul untuk `src/cleaner.py` (Issue #19) terlebih dahulu lalu mengimplementasikannya di `tests/test_crosstest_cleaner.py`
- **Prompt lengkap:**
  ```
  now you're a planner. planning dulu mau dan perlu ngapain aja

  (dilanjutkan:)
  GO
  ```
- **Ringkasan respons:** LLM terlebih dahulu membaca `src/cleaner.py`, `SPEC.md`, dan `tests/test_cleaner.py` untuk menyusun rencana 6 kelompok uji silang (`loader` → `cleaner`, `profiler` ↔ `cleaner`, `History` + `to_pandas_script`, `compare` + PyArrow, edge case kontrak + immutability, dan skala 50.000 baris). Setelah disetujui, LLM melakukan probe edge case lalu menulis 13 tes di `tests/test_crosstest_cleaner.py` (`13/13` lulus dalam `0,75` dtk; `245/245` total `pytest` lulus) serta mendokumentasikan temuan `handle_outliers` pada kolom `boolean` (`TypeError` alih-alih `ValueError`) dan batas `NaN`.
- **Hasil:** Berhasil
- **Analisis error (jika ada):** tidak ada error pada skrip uji; ditemukan 1 inkonsistensi kontrak pada `src/cleaner.py:154` (`handle_outliers` belum menolak `bool`/`boolean` dengan `ValueError`) yang dicatat untuk pemilik modul.
- **Modifikasi manual:** meninjau temuan kontrak dan menyertakan tabel hasil uji silang pada komentar Issue #19.
- **Tindak lanjut:** commit `PROMPT_LOG.md`, push ke `test/naufal-cleaner-crosstest` (PR #62), lalu lanjut Issue #18 (`TESTING.md` T01–T24 & `README.md`).
- **Commit terkait:** `a30e0e5` test: add cross-module tests for cleaner.py (#19)

### Entri 43
- **Tanggal:** 1 Des 2026
- **Anggota:** Berwyn Izzut Taghyir
- **Alat LLM:** Claude (Claude Code, model Opus 5.5)
- **Teknik:** Role prompting, Context setting, Constraint prompting, Output formatting, Iterative refinement (iterasi 2 menambah aturan setelah LLM menunjukkan celah)
- **Tujuan prompt:** memperbaiki `src/llm_suggest.py` agar saran Kora AI pada `dirty_sales_id.csv` tepat: `standardize_text` muncul untuk teks kotor, `impute(mode)` tidak dipakai pada kolom tanggal/identitas, dan `handle_outliers` tidak disarankan bila outlier > 10% baris
- **Prompt lengkap:**
  1. Iterasi 1:
  ```
  Kamu adalah senior Python developer yang teliti. Saya butuh perbaikan KODE untuk
  src/llm_suggest.py, bukan saran pembersihan data.

  KONTEKS
  Aplikasi Streamlit "Asisten Pembersihan Data". src/llm_suggest.py membuat ringkasan
  kualitas (build_summary), mengirimnya ke Gemini dengan SYSTEM_PROMPT, lalu memvalidasi
  jawaban. File saat ini gunakan repo dari PR paling akhir.

  MASALAH (dari laporan penguji, data: dirty_sales_id.csv setelah dibersihkan sebagian)
  LLM mengembalikan 6 saran: impute(mode) pada tanggal, nama_pelanggan, kota, kategori;
  handle_outliers(cap) pada jumlah dan harga_satuan (34 dari 295 baris = 11,5% outlier,
  kemungkinan harga sah). standardize_text tidak disarankan untuk nama_pelanggan dan
  produk, padahal nilainya seperti " lukman hakim " dan " Teh Tarik ".

  ANALISIS SAYA (koreksi jika salah)
  1. build_summary hanya menandai teks kotor jika n_unique_normalized < n_unique. Bila
     setiap nilai unik hanya punya satu versi kotor, kedua angka sama sehingga masalahnya
     tidak terlihat.
  2. SYSTEM_PROMPT tidak punya aturan domain dan mengizinkan sampai 6 saran, sehingga LLM
     cenderung "mengisi kuota".
  3. Aturan hanya di prompt tidak cukup kuat; perlu penjagaan di kode.

  YANG HARUS DIUBAH
  A. build_summary: tambahkan metrik untuk kolom teks (kolom lain bernilai None), semua
     berupa angka/boolean, TANPA isi baris mentah:
     - pct_dirty_whitespace: persen nilai terisi yang berubah setelah
       re.sub(r"\s+", " ", v.strip())
     - case_inconsistent: True jika di antara nilai terisi ada lebih dari satu gaya
       huruf (semua kecil / SEMUA BESAR / Huruf Awal Besar)
     - pct_date_like: persen nilai terisi yang bisa di-parse pd.to_datetime(errors="coerce",
       dayfirst=True)
     - unique_ratio: n_unique / jumlah nilai terisi (dibulatkan 2 desimal)

  B. SYSTEM_PROMPT: perbarui dengan aturan berikut, tetap ringkas:
     - Sarankan standardize_text bila n_unique_normalized < n_unique ATAU
       pct_dirty_whitespace > 0 ATAU case_inconsistent bernilai true.
     - Jangan sarankan impute(mode) untuk kolom tanggal (pct_date_like >= 80) atau kolom
       identitas/nama (unique_ratio >= 0.8). Untuk kolom seperti itu dengan
       pct_missing <= 5, sarankan impute(drop) atau tidak usah disarankan.
     - Jangan sarankan handle_outliers bila n_outliers > 10% dari n_baris; anggap itu
       variasi yang sah.
     - Jangan memaksakan jumlah saran: berikan hanya saran yang benar-benar diperlukan
       (boleh 1-3 atau []), maksimal 6.
     - Pertahankan urutan: drop_duplicates -> standardize_text -> convert_type ->
       handle_outliers -> impute, dan format jawaban JSON yang sudah ada.

  C. Penjagaan di kode: setelah validasi format yang sudah ada, buang saran yang melanggar
     dua aturan domain di B (impute(mode) pada kolom tanggal/identitas; handle_outliers
     saat outlier > 10% baris), memakai nilai dari summary. Catat alasan pembuangan ke
     logging (logger modul, level INFO).

  BATASAN
  - JANGAN mengubah signature fungsi publik yang sudah dipanggil app.py. Jika aturan C
    butuh summary, terapkan di dalam get_suggestions atau lewat fungsi privat baru.
  - Hanya pandas, numpy, re, json, logging, dan SDK yang sudah dipakai. Tanpa library baru.
  - Semua tes lama harus tetap lulus.

  TES BARU (tests/test_llm_suggest.py, tanpa memanggil API; mock _call_llm)
  1. Kolom [" lukman hakim ", "citra lestari"]: n_unique == n_unique_normalized, tetapi
     pct_dirty_whitespace > 0.
  2. Kolom ["Kopi Susu", "teh tarik", "ES JERUK"]: case_inconsistent bernilai True.
  3. Payload json.dumps(build_summary(...)) tidak memuat satu pun nilai sel dari df.
  4. LLM (mock) mengembalikan impute(mode) untuk kolom tanggal -> saran itu dibuang.
  5. LLM (mock) mengembalikan handle_outliers untuk kolom dengan outlier 34 dari 295 baris
     -> saran itu dibuang; untuk kolom dengan outlier 3 dari 295 -> dipertahankan.

  FORMAT JAWABAN
  1. Tiga poin singkat: apakah analisis saya benar, dan apa yang kamu ubah.
  2. Diff (unified diff) untuk src/llm_suggest.py dan tests/test_llm_suggest.py saja.
  ```
  2. Iterasi 2, setelah LLM melaporkan bahwa aturan `unique_ratio >= 0.8` tidak mengenai `nama_pelanggan` (rasio 0,04) dan bertanya apakah perlu aturan tambahan:
  ```
  Ya, tambah aturan
  ```
- **Ringkasan respons:**
  - Iterasi 1: LLM memeriksa analisis dengan data asli (295 baris setelah duplikat dibuang). Poin 1–3 benar, dengan dua koreksi: aturan `unique_ratio` tidak mengenai `nama_pelanggan`, dan dari 34 outlier hanya `harga_satuan` yang 11,5% (`jumlah` hanya 3). LLM juga menemukan bahwa `pd.to_datetime(errors="coerce", dayfirst=True)` di pandas 3 hanya membaca 1 dari 4 format tanggal, sehingga memakai `format="mixed"`. Perubahan:
    - `build_summary` menambah `pct_dirty_whitespace`, `case_inconsistent`, `pct_date_like`, dan `unique_ratio` (None untuk kolom non-teks, tanpa isi sel).
    - `SYSTEM_PROMPT` memuat aturan `standardize_text`, larangan `impute(mode)` untuk kolom tanggal/identitas, batas outlier 10%, dan "boleh 1-3 atau []".
    - Fungsi privat `_terapkan_aturan_domain` dipanggil di dalam `get_suggestions` dan mencatat saran yang dibuang dengan `logger.info`; signature publik tidak berubah.
  - Iterasi 2: metrik `kolom_identitas` dari nama kolom (kata utuh seperti `nama`, `id`, `pelanggan`, `email`), dipakai di `SYSTEM_PROMPT` dan penjagaan kode.
- **Hasil:** Berhasil.
  - `python -m pytest`: 255 passed (21 tes baru).
  - 6 saran dari laporan penguji diuji ulang lewat penjagaan kode: `impute(mode)` pada `tanggal` dan `nama_pelanggan` serta `cap` pada `harga_satuan` dibuang; `impute(mode)` pada `kota`/`kategori` dan `cap` pada `jumlah` dipertahankan.
  - Pada `dirty_sales_id.csv`, `nama_pelanggan` (12/12) dan `produk` (10/10) kini terdeteksi kotor lewat `pct_dirty_whitespace` (58,6 dan 47,5) dan `case_inconsistent`.
- **Analisis error (jika ada):**
  - Tes lama `test_suggest_cleaning_format_kontrak` gagal karena saran `cap` di dalamnya memakai 1 outlier dari 5 baris (20%), yang sekarang dibuang aturan 10%. Tes itu menguji format label, sehingga `n_rows` diubah dari 5 menjadi 20 (1/20 = 5%).
  - Batasan "tanpa isi baris mentah" tetap terjaga: tes payload memeriksa 15 nilai sel tidak muncul di JSON.
- **Modifikasi manual:** tidak ada
- **Tindak lanjut:** commit ke `fix/berwyn-llm-domain-rules`, buka PR ke `main`, uji ulang tombol "Minta Rekomendasi Pembersihan AI" dengan API key. Catatan: `case_inconsistent` juga true pada `total_bayar` (berisi teks seperti `abc` dan `Rp 50.000`), dan kata `nama` ikut menandai kolom seperti `nama_produk`.
- **Commit terkait:** `dca6d59` fix: domain rules for AI cleaning suggestions (text metrics, prompt rules, code guard)

### Entri 44
- **Tanggal:** 1 Des 2026
- **Anggota:** Berwyn Izzut Taghyir
- **Alat LLM:** Claude (Claude Code, model Opus 5.5)
- **Teknik:** Iterative refinement berbasis review (LLM membaca komentar PR, memverifikasi temuan, lalu memperbaikinya)
- **Tujuan prompt:** menindaklanjuti komentar Naufal di PR #63 (2 caption UX dan penyesuaian nomor entri PROMPT_LOG) sekaligus memperbaiki 2 temuan kontrak `handle_outliers` dari uji silang Naufal di PR #62
- **Prompt lengkap:**
  ```
  biarin aja deh, sekarang perbaiki yang diminta di PR #63 dan perbaiki juga masalah tadi yg belum dibenerin
  ```
- **Ringkasan respons:**
  - Menggabungkan `main` ke branch PR #63 dan menyelesaikan konflik `PROMPT_LOG.md`: entri saya diubah dari 42 menjadi **43**, karena 41 sudah di-merge (PR #61) dan 42 dipakai Naufal (PR #62).
  - `app.py`: caption "Rekomendasi AI disusun bertahap ..." di samping tombol, dan caption "Model yang digunakan saat ini: `provider / model`" di bawah hasil saran LLM (tidak tampil pada fallback lokal). Kunci `model` juga diteruskan oleh `_minta_rekomendasi_ai`.
  - `src/llm_suggest.py`: fungsi publik baru `model_aktif()` (tanpa API key), dan `suggest_cleaning` menambah kunci `model` pada hasilnya.
  - `src/cleaner.py`: `handle_outliers` kini menolak kolom `bool`/`boolean` dengan `ValueError` (sebelumnya `TypeError` dari pandas), serta menolak batas `NaN`/`None` (sebelumnya `cap`/`remove` diam-diam tidak mengubah apa pun). Batas `±inf` tetap boleh.
  - 17 tes baru di `tests/test_cleaner.py`, `tests/test_llm_suggest.py`, dan `tests/test_app_saran_ai.py`.
- **Hasil:** Berhasil.
  - `python -m pytest`: 277 passed.
  - `AppTest` (LLM di-mock): caption bertahap tampil, caption model menampilkan `google / gemini-2.5-flash` setelah tombol ditekan, dan tidak tampil pada mode fallback.
- **Analisis error (jika ada):** percobaan `AppTest` pertama tidak menampilkan label model karena `_minta_rekomendasi_ai` di `app.py` menyusun ulang hasil hanya dengan kunci yang sudah dikenal, sehingga kunci `model` terbuang. Diperbaiki dengan meneruskan kunci tersebut.
- **Modifikasi manual:** tidak ada
- **Tindak lanjut:** commit merge `main`, lalu commit perbaikan ini dan push ke PR #63. Setelah PR #62 di-merge (tes boolean & batas `NaN` ditandai `xfail(strict=True)`), konflik `PROMPT_LOG.md` diselesaikan lagi (urutan 42 → 43 → 44) dan kedua penanda `xfail` di `tests/test_crosstest_cleaner.py` dihapus karena temuannya sudah diperbaiki (tanpa itu keduanya gagal sebagai XPASS); `291` pytest lulus.
- **Commit terkait:** `213610f` fix: address PR #63 review (AI step caption, model label) and handle_outliers bool/NaN bounds

### Entri 45
- **Tanggal:** 1 Des 2026
- **Anggota:** Marshaniswah
- **Alat LLM:** Gemini 4 Neon
- **Teknik:** Role prompting, Context setting, Few-shot prompting, Constraint prompting, Output formatting
- **Tujuan prompt:** Memperbaiki Issue #58 (`[bug] Klik Undo menghapus seluruh sisa saran Kora AI`) di `app.py` menggunakan stack snapshot `ai_suggestion_stack` + helper murni `_pulihkan_saran_setelah_undo` dan menambahkan tes regresi di `tests/test_app_saran_ai.py`.
- **Prompt lengkap:**
  ```
  Kamu adalah senior Python & Streamlit developer yang teliti pada manajemen state (st.session_state), konsistensi Undo, dan pengujian AppTest.

  KONTEKS
  Pada repositori praktikum-vibecoding-kelompok-04 (main terbaru: a9060d7), Naufal membuka Issue #58:
  saat pengguna menekan tombol "Undo Langkah Terakhir" di Bagian 5 (app.py baris 2396–2405),
  st.session_state["ai_suggestion"] di-reset menjadi None. Akibatnya seluruh sisa saran Kora AI ikut hilang
  dan pengguna terpaksa memanggil API LLM ulang (boros kuota).

  TUGAS (FIX ISSUE #58)
  Pada branch baru fix/marsha-undo-keep-ai dari main, perbaiki perilaku Undo terhadap saran Kora AI di app.py:
  1. Tambahkan st.session_state["ai_suggestion_stack"] (list) di _init_session_state(), lalu reset ke [] di _reset_dataset_state() dan saat file baru berhasil dimuat.
  2. Sebelum memperbarui state pada langkah yang berhasil diterapkan — baik di _terapkan_saran_ai maupun pada tombol "Terapkan Aksi" manual di Bagian 3 — simpan salinan mendalam (copy.deepcopy) dari st.session_state["ai_suggestion"] ke ai_suggestion_stack.
  3. Buat helper murni (mudah diuji unit test), mis. _pulihkan_saran_setelah_undo(saran_kini, stack), yang dipakai handler tombol "Undo Langkah Terakhir":
     - Pop snapshot teratas dari stack bila ada; jika snapshot yang di-pop memiliki konten saran (suggestions atau markdown), gunakan snapshot tersebut (memulihkan saran yang baru dibatalkan, termasuk saat itu satu-satunya saran yang sempat membuat ai_suggestion menjadi None).
     - Jika snapshot yang di-pop kosong/None tetapi saran_kini masih memiliki konten saran (mis. pengguna menerapkan aksi manual dulu lalu baru meminta saran AI sebelum Undo), pertahankan saran_kini agar tidak hilang.
     - Setiap kali saran dipulihkan/dipertahankan, pertahankan seluruh field penting (termasuk source, summary, model, suggestions) dan perbarui "notice" menjadi:
       "Langkah terakhir telah dibatalkan. Saran Kora AI dipulihkan — tinjau kembali atau minta rekomendasi ulang agar sesuai data terbaru."
     - Jika tidak ada saran baik di snapshot maupun saran_kini, kembalikan None.
  4. Pastikan tombol Undo tidak pernah memanggil API LLM ulang, dan pastikan seluruh field (termasuk "model" dari PR #63) tetap terjaga.
  5. Tambahkan tes regresi di tests/test_app_saran_ai.py (mencakup unit test helper _pulihkan_saran_setelah_undo dan AppTest end-to-end):
     - Mock 2 saran AI -> klik "Terapkan" saran ke-1 -> klik "Undo Langkah Terakhir" -> pastikan ai_suggestion tidak None, kedua saran pulih kembali, field model terjaga, dan notice pembatalan tampil.
     - Mock 1 saran AI -> klik "Terapkan" (ai_suggestion menjadi None) -> klik "Undo Langkah Terakhir" -> pastikan saran kembali muncul dengan notice.
     - Aksi manual dulu tanpa saran AI -> minta saran AI -> klik Undo -> pastikan saran AI tetap dipertahankan dengan notice.

  CONTOH PERILAKU YANG DIHARAPKAN (FEW-SHOT)
  - 2 saran [drop_duplicates, impute] -> Terapkan saran 1 (sisa 1 saran) -> Undo -> daftar saran kembali [drop_duplicates, impute] disertai notice pembatalan, tanpa panggilan LLM ulang.
  - 1 saran [drop_duplicates] -> Terapkan saran 1 (kartu AI hilang karena sisa kosong) -> Undo -> kartu AI muncul kembali dengan [drop_duplicates] dan notice pembatalan.

  BATASAN
  - Python 3.12, Streamlit 1.67.0, pandas 3.1.1, pytest 9.2.0; tanpa library baru.
  - JANGAN mengubah file di src/ (termasuk src/llm_suggest.py).
  - Jalankan python -m pytest -q dan pastikan seluruh tes (existing + tes baru di tests/test_app_saran_ai.py) lulus tanpa error.

  FORMAT OUTPUT
  1) Ringkasan perubahan pada app.py dan tests/test_app_saran_ai.py.
  2) Hasil verifikasi pytest lengkap (jumlah tes lulus & durasi), siap untuk commit, Entri PROMPT_LOG.md, dan buka PR Closes #58 (reviewer: Naufal & Berwyn).
  ```
- **Ringkasan respons:** LLM menambahkan `ai_suggestion_stack` di `st.session_state` (`_init_session_state`, `_reset_dataset_state`, dan unggah file baru), menyimpan `copy.deepcopy(ai_suggestion)` ke stack pada setiap aksi yang berhasil (`_terapkan_saran_ai` dan tombol `"Terapkan Aksi"` manual), serta menambahkan helper murni `_punya_konten_saran()` dan `_pulihkan_saran_setelah_undo(saran_kini, stack)` pada handler `"Undo Langkah Terakhir"` agar saran Kora AI dipulihkan/dipertahankan lengkap dengan field `"model"` dan `_NOTICE_SARAN_UNDO` tanpa memanggil API LLM ulang. Ditambahkan pula 4 tes baru (1 unit test helper + 3 `AppTest` end-to-end) di `tests/test_app_saran_ai.py`. Verifikasi: `pytest -v tests/test_app_saran_ai.py` (**11 passed**, 9,90 detik) dan `python -m pytest -q` (**295 passed**, 23,04 detik).
- **Hasil:** Berhasil
- **Analisis error (jika ada):** tidak ada; seluruh 295 tes lulus pada percobaan pertama tanpa mengubah modul di `src/`.
- **Modifikasi manual:** tidak ada
- **Tindak lanjut:** commit `PROMPT_LOG.md`, push branch `fix/marsha-undo-keep-ai`, dan buka PR ke `main` dengan `Closes #58` (reviewer: Naufal & Berwyn).
- **Commit terkait:** `0be2121` fix: preserve and restore Kora AI suggestions on Undo (#58)

### Entri 46
- **Tanggal:** 1 Des 2026, 14.17 WIB
- **Anggota:** Naufal
- **Alat LLM:** Gemini 4 Carbon (perencanaan), Gemini 4 Neon (implementasi)
- **Teknik:** Chain of thought (langkah demi langkah), Iterative refinement
- **Tujuan prompt:** Merencanakan pengujian menyeluruh Issue #18, membuat skrip verifikasi otomatis `T01–T24` (`scripts/run_qa_t01_t24.py`), menyusun `TESTING.md` (termasuk log bug `B01–B06`), dan melengkapi seksi *Pengujian* & *Dataset* di `README.md`
- **Prompt lengkap:**
  ```
  Mulai planning what to do

  (dilanjutkan:)
  buat kode untuk testing otomatisnya.
  kemudian beri arahan untuk menjalankan testing otomatis dan manual.
  akan aku jalankan sendiri script testing otomatisnya kemudian aku cek sendiri testing manualnya

  (dilanjutkan setelah perbaikan KeyError & uji berhasil:)
  terus taruh kodenya di repo ini ya.
  ```
- **Ringkasan respons:** LLM menyusun rencana verifikasi `T01–T24`, lalu membuat skrip verifikasi otomatis (`AppTest` pada `app.py`, benchmark `50.000` baris `T18`, alur `titanic.csv` `T20`, eksekusi ulang skrip pandas `T22`, serta scan rahasia `git log -p --all` `T23`) dan memindahkannya ke `scripts/run_qa_t01_t24.py` menggunakan `tempfile`. Setelah Naufal menjalankan skrip otomatis (`24/24` lulus; `295 passed` di `pytest`) dan tes manual browser (`T04`, `T05`, `T17`, `T18`, `T20`, `T22`), LLM menyusun `TESTING.md` lengkap (ringkasan 12 file tes, tabel `T01–T24`, benchmark AC1/AC3, dan Log Bug `B01–B06`) serta memperbarui seksi `## Pengujian` & `## Dataset` di `README.md`.
- **Hasil:** Berhasil sebagian pada eksekusi pertama skrip otomatis, lalu **Berhasil** penuh setelah perbaikan 1 baris key session state (`24/24` skenario `T01–T24` & `295/295` `pytest` lulus).
- **Analisis error (jika ada):** Eksekusi pertama skrip uji gagal di `T16` dengan `KeyError: 'st.session_state has no key "last_before_df"'` karena nama key aktual di `app.py:2381` adalah `"df_prev"`. Setelah disesuaikan menjadi `"df_prev"`, seluruh 24 skenario langsung lulus.
- **Modifikasi manual:** Naufal menjalankan sendiri skrip uji otomatis, `pytest -q`, dan seluruh 5 skenario uji manual fisik di browser (`http://localhost:8501`).
- **Tindak lanjut:** commit `PROMPT_LOG.md` & catatan hasil uji manual di `TESTING.md`, push `docs/naufal-testing`, buka PR `Closes #18` (reviewer: Berwyn & Marshaniswah), lalu lanjut Issue `#23` (`docs/screenshots/`).
- **Commit terkait:** `0af55d2` docs(testing): add TESTING.md (T01-T24, bug log), QA script, and update README (#18)

### Entri 47
- **Tanggal:** 1 Des 2026, 15.52 WIB
- **Anggota:** Marshaniswah
- **Alat LLM:** Gemini 4 Neon
- **Teknik:** Role prompting, Context setting, Chain of thought (langkah demi langkah), Constraint prompting, Output formatting
- **Tujuan prompt:** Mengaudit kesiapan deployment Streamlit Community Cloud pada Linux (`#26`), memastikan konfigurasi `st.secrets` terbaca aman oleh `src/llm_suggest.py` tanpa mengimpor `streamlit` di `src/`, dan menyusun panduan deploy + checklist smoke test
- **Prompt lengkap:**
  ```
  Kamu adalah DevOps & Streamlit deployment engineer yang teliti pada keamanan secret, kompatibilitas lintas OS (Windows → Linux), dan verifikasi aplikasi produksi.

  KONTEKS
  Repositori praktikum-vibecoding-kelompok-04 (Topik 3: Asisten Pembersihan Data — Kelompok 04) menggunakan Python 3.12, Streamlit 1.67.0, pandas 3.1.1, numpy 2.5.5, openpyxl 3.1.5, python-dotenv 1.2.4, dan google-genai 3.6.1 dengan entry point `app.py` dan tema di `.streamlit/config.toml`.
  Saya akan mengerjakan Issue #26: `[opsional] Deployment ke Streamlit Community Cloud — Marshaniswah`.
  Aturan penting: secret (API key) wajib disimpan di dashboard Streamlit Community Cloud (BUKAN di repositori), dan fitur Kora AI harus tetap aman (fallback lokal bila secret tidak dipasang).

  TUGAS (ISSUE #26 — AUDIT KESIAPAN & DEPLOYMENT STREAMLIT COMMUNITY CLOUD)
  Kerjakan langkah demi langkah:
  1. Audit kesiapan deployment Linux (Streamlit Community Cloud) pada branch terbaru dari `main`:
     - Periksa `app.py`, `.streamlit/config.toml`, `assets/`, dan `requirements.txt` untuk memastikan tidak ada path khusus Windows (`\`), tidak ada dependensi OS khusus, dan seluruh aset (`assets/maskot_*.jpg`) dimuat lewat path relatif (`Path(__file__).resolve().parent`).
     - Periksa mekanisme pembacaan konfigurasi LLM (`LLM_PROVIDER`, `LLM_API_KEY`, `LLM_MODEL`) di `app.py` dan `src/llm_suggest.py`: pastikan secret yang dimasukkan lewat dashboard Streamlit Community Cloud (`st.secrets`) terbaca aman oleh `os.getenv` tanpa mengubah kontrak `src/` (jangan impor `streamlit` di `src/`). Jika diperlukan jembatan ringan `st.secrets` → `os.environ` di `app.py`, buat secara aman (tidak menimpa variabel yang sudah ada, tidak gagal bila `secrets.toml` lokal tidak ada, dan tidak pernah mencetak nilai secret).
     - Pastikan tidak ada file sensitif (`.env`, `.streamlit/secrets.toml`) yang ter-track di git dan keduanya tercantum di `.gitignore`.
  2. Jika ada perbaikan kesiapan deploy yang memang diperlukan (mis. `.gitignore` untuk `.streamlit/secrets.toml` atau sinkronisasi aman `st.secrets` di `app.py`), buat pada branch baru `feat/marsha-deploy-cloud` dari `main`, tambahkan unit test secukupnya, dan jalankan `python -m pytest -q` hingga 100% lulus. Jika tidak ada kode yang perlu diubah, jelaskan buktinya secara ringkas.
  3. Berikan panduan konfigurasi Streamlit Community Cloud yang siap langsung saya klik:
     - Repository, branch (`main`), main file (`app.py`), versi Python (`3.12`).
     - Template TOML untuk menu *Settings → Secrets* (dengan placeholder aman, bukan key asli, dan `LLM_MODEL = "gemini-3.5-flash-lite"`).
     - Checklist uji asap (*smoke test*) di URL live setelah build selesai (unggah `dirty_sales_id.csv`, cek laporan & visualisasi Kora, terapkan 1 aksi + Undo, uji tombol Kora AI, unduh CSV).
  4. Setelah saya memberikan URL live hasil deploy, bantu dokumentasikan hasilnya (komentar verifikasi & penutupan Issue #26, serta entri `PROMPT_LOG.md`).

  BATASAN
  - JANGAN pernah mencetak, membaca isi, atau meng-commit `.env` maupun API key asli ke chat, kode, log, atau repositori.
  - JANGAN mengubah file di `src/` (`src/` wajib bebas dari impor `streamlit`).
  - JANGAN menambah library baru ke `requirements.txt` tanpa alasan kuat.
  - Pastikan `python -m pytest -q` tetap lulus 100%.

  FORMAT OUTPUT
  1) Tabel hasil audit kesiapan deploy (Path/Aset, Dependensi, Secrets & `.gitignore`, Kompatibilitas `st.secrets`).
  2) Ringkasan perubahan kode/konfigurasi + hasil `pytest` (jika ada perubahan), atau konfirmasi siap deploy langsung.
  3) Panduan klik-demi-klik Streamlit Community Cloud + template TOML Secrets + checklist smoke test URL live.
  ```
- **Ringkasan respons:** LLM mengaudit `origin/main` (`e1a90e8`): path aset relatif lintas OS, 0 impor `streamlit` di `src/`, `.env` & `.streamlit/secrets.toml` sudah di `.gitignore`. Ditemukan celah bahwa `Secrets._parse()` di Streamlit 1.67.0 bersifat *lazy* dan tidak mengekspor blok `[llm]` ke `os.environ`. LLM menambahkan helper `_sinkronkan_secrets_llm()` di `app.py` (whitelist 3 kunci LLM, mendukung top-level & blok `[llm]`, tidak menimpa `os.environ`, aman tanpa `secrets.toml`) beserta 3 unit test di `tests/test_app_saran_ai.py` (`298 passed` dalam `15,05s`) serta panduan klik-demi-klik Streamlit Community Cloud + template TOML Secrets + checklist smoke test.
- **Hasil:** Berhasil
- **Analisis error (jika ada):** tidak ada; seluruh 298 tes lulus tanpa menyentuh `src/` maupun `requirements.txt`.
- **Modifikasi manual:** tidak ada
- **Tindak lanjut:** commit `PROMPT_LOG.md`, push branch `feat/marsha-deploy-cloud`, buka PR ke `main` (`Part of #26`), lalu lakukan deployment dan smoke test URL live di Streamlit Community Cloud.
- **Commit terkait:** `ec2d33e` feat(deploy): sync Streamlit Cloud st.secrets to env for LLM config (#26)

### Entri 48
- **Tanggal:** 1 Des 2026, 17.06 – 18.50 WIB
- **Anggota:** Marshaniswah
- **Alat LLM:** Gemini 4 Neon
- **Teknik:** Context setting, Constraint prompting, Multimodal (referensi PDF 25 halaman & inspeksi render slide PNG), Iterative refinement
- **Tujuan prompt:** Mengerjakan Issue #22 — mendesain ulang 12 slide presentasi (`docs/presentasi.pptx` & `docs/presentasi.pdf`) dengan gaya tipografi condensed & tata letak editorial dari PDF referensi sambil mempertahankan palet warna dan maskot Kora, lalu meringkas teks menjadi poin inti presentasi ±10 menit + Slide 6 khusus `LIVE DEMO` beserta `docs/naskah_presentasi.md`
- **Prompt lengkap:**
  ```
  Redesign the uploaded PowerPoint presentation (`presentasi.pptx`) using the uploaded PDF reference (`Blue and White Modern Professional Corporate Presentation.pdf`) as the primary visual and layout inspiration.
  - Keep the existing color palette (warm cream, soft coral, light aqua, ocean-blue, navy) and Kora mascot illustrations; do NOT copy the reference's blue-and-white palette.
  - Typography: condensed display sans-serif for headlines/labels, clean sans-serif for body, generous whitespace, editorial asymmetric layouts, vertical image panels, data/statistics highlights, clean numbered timelines, and multi-column grids without excessive rounded cards.
  - Preserve all technical information, metrics, and evidence across all 12 slides.

  (iterasi penyederhanaan setelah peninjauan slide:)
  slide 6 itu tulisannya demo aja (karna kita akan langsung demo) dannn ini slidenya masi banyak banget tulisan2nya. untuk durasi presentasi -+ 10 menit dan kayak coba jangan terllau banyakk penjelasan. power point jadi ya tujuannya menunjukkan point2 ajaa dan yg inti2nya
  ```
- **Ringkasan respons:** LLM membaca seluruh 25 halaman PDF referensi untuk mengekstrak ritme tipografi condensed dan komposisi editorial, memeriksa font condensed native yang terpasang di Windows (`Bahnschrift SemiBold Condensed` + `Segoe UI`), lalu membangkitkan ulang 12 slide editable dengan `python-pptx` + `Pillow` (mempertahankan palet krem/koral/aqua/navy Kora dan menempatkan Kora selektif di 4 slide utama termasuk triptych 3 panel vertikal pada cover). Setiap slide dirender ke PNG lewat PowerPoint COM untuk inspeksi visual sehingga beberapa benturan jarak judul (Slide 3, 7, 9) diperbaiki sebelum iterasi kedua meringkas ~60% teks menjadi poin inti ±10 menit, mengubah Slide 6 menjadi slide transisi ikonik `LIVE DEMO`, memperbarui Slide 11 dengan data final `TESTING.md` (`298` pytest, `24/24` `T01–T24`, `17,54s`, `6/6` bug), mengekspor `docs/presentasi.pdf`, dan menyelaraskan `docs/naskah_presentasi.md`.
- **Hasil:** Berhasil
- **Analisis error (jika ada):** Inspeksi visual render v1 menemukan teks judul 3 baris di Slide 7 menumpuk subjudul, garis timeline Slide 3 memotong angka `01–05`, dan footer Slide 9 melintasi batas panel kiri — seluruhnya diperbaiki dan diverifikasi ulang lewat render PNG v2–v4. Penulisan ulang sempat terkena `PermissionError` saat berkas terbuka di PowerPoint lalu berhasil disimpan setelah berkas ditutup.
- **Modifikasi manual:** Marshaniswah meninjau langsung hasil slide di PowerPoint, memberikan arahan penyederhanaan teks ±10 menit, dan meminta Slide 6 dijadikan slide transisi khusus demo.
- **Tindak lanjut:** commit `PROMPT_LOG.md`, push branch `docs/marsha-presentasi`, dan buka PR ke `main` dengan `Closes #22` (reviewer: Berwyn & Naufal).
- **Commit terkait:** `51cf83b` docs(slides): add 12-slide editorial presentation (pptx/pdf) and speaker script (#22)

### Entri 49
- **Tanggal:** 1 Des 2026, 20.00 WIB
- **Anggota:** Marshaniswah
- **Alat LLM:** Gemini 4 Neon
- **Teknik:** Role prompting, Context setting, Chain of thought (langkah demi langkah), Constraint prompting, Output formatting
- **Tujuan prompt:** Menyelesaikan Issue #21 — memfinalisasi `README.md` (status rilis, tautan live Streamlit Cloud, fitur F1–F6 & opsional, galeri tangkapan layar `#23`, alat LLM faktual sesuai `PROMPT_LOG.md`, dan tautan dokumen proyek) serta menjalankan uji `git clone` bersih dari nol
- **Prompt lengkap:**
  ```
  Kamu adalah technical writer dan Python QA engineer yang teliti pada akurasi dokumentasi, keamanan rahasia, dan reproduksibilitas instalasi dari nol.

  KONTEKS
  Repositori praktikum-vibecoding-kelompok-04 (Topik 3: Asisten Pembersihan Data — Kelompok 04) sudah menyelesaikan seluruh pengembangan dan dokumentasi pendukung:
  - Seluruh fitur wajib F1–F6 + fitur opsional (Undo + pelestarian saran AI #58, Ekspor Skrip Pandas, Saran Kora AI #25, visualisasi Kora SVG, & dukungan st.secrets #26).
  - Laporan pengujian `TESTING.md` (#18, PR #65): `298` pytest lulus, `24/24` skenario `T01–T24`, benchmark 50.000 baris (`17,54s` AppTest), `6/6` bug diperbaiki, `0` secret di `git log`.
  - 13 tangkapan layar asli di `docs/screenshots/` beserta indeksnya `docs/screenshots/README.md` (#23, PR #67).
  - Aplikasi live di Streamlit Community Cloud: `https://kora-data-cleaner.streamlit.app` (#26).
  - Slide presentasi (`docs/presentasi.pdf`, `docs/presentasi.pptx`) & naskah (`docs/naskah_presentasi.md`) pada PR #68 (#22).

  Saat ini `README.md` di `main` masih memiliki banner usang `Status: Milestone M2`, placeholder `## Fitur`, dan placeholder `## Alat LLM yang Digunakan`, serta belum mencantumkan tautan live app maupun galeri screenshot.

  TUGAS (ISSUE #21 — README FINAL & UJI CLONE BERSIH)
  Pada branch baru `docs/marsha-readme-final` dari `main` terbaru:
  1. Perbarui `README.md` secara menyeluruh tanpa merusak atau menghapus rincian valid di `## Pengujian` dan `## Dataset` (hanya perbarui angka pytest dari `295` → `298` agar akurat dengan `main`):
     - Ganti banner usang M2 menjadi ringkasan status rilis final lengkap dengan tautan langsung **Live App (`https://kora-data-cleaner.streamlit.app`)**.
     - Perbarui tabel `## Anggota dan Peran` agar sesuai kontribusi final (`src/llm_suggest.py`, `PROMPT_LOG.md`, `TESTING.md`, `docs/screenshots/`, `docs/presentasi.pdf`, deployment).
     - Lengkapi `## Fitur` mencakup seluruh fitur wajib **F1–F6** serta fitur opsional yang benar-benar ada (Undo + pulihkan saran AI, Ekspor Skrip Pandas, Saran Kora AI dengan fallback lokal, tema visual Kora SVG).
     - Periksa `## Instalasi (Setup Guide)` & `## Cara Menjalankan`: pastikan akurat terhadap `requirements.txt` & `.env.example`, tambahkan catatan `LLM_MODEL=gemini-3.5-flash-lite` bila model bawaan tidak tersedia untuk akun baru Google AI Studio, dan tekankan `.env` tidak boleh di-commit.
     - Tambahkan seksi `## Tangkapan Layar` yang menampilkan 3–4 screenshot utama pilihan dari `docs/screenshots/` (`01_unggah_pratinjau.jpeg`, `02_laporan_kualitas_outlier_2.jpeg`, `03_saran_kora_ai.jpeg`, `05_bandingkan_summary.jpeg`) beserta tautan ke indeks lengkap `docs/screenshots/README.md`.
     - Lengkapi `## Alat LLM yang Digunakan` secara faktual berdasarkan catatan nyata di `PROMPT_LOG.md` dan `src/llm_suggest.py` (sebutkan alat/model dan perannya masing-masing).
     - Lengkapi `## Dokumen Proyek` dengan tautan markdown klik ke `SPEC.md`, `PROMPT_LOG.md`, `TESTING.md`, `data/README.md`, `docs/screenshots/README.md`, dan `docs/presentasi.pdf` (jika sudah di-merge; cek keberadaan file di repo sebelum menautkan).
  2. Lakukan **uji clone bersih (clean setup verification)** di direktori temporer di luar repositori (`%TEMP%`):
     - `git clone` dari repositori ke folder bersih baru.
     - Buat virtual environment baru (`python -m venv .venv`) dan pasang dependensi dengan `pip install -r requirements.txt` mengikuti langkah di `README.md`.
     - Jalankan `python -m pytest -q` di lingkungan bersih tersebut dan catat hasil serta durasinya.
     - Verifikasi `app.py` dapat start bersih (`streamlit run app.py --server.headless true` atau `AppTest` di venv bersih) tanpa error import atau aset hilang.
     - Hapus folder temporer setelah uji selesai agar tidak meninggalkan sampah.
  3. JANGAN mengubah kode aplikasi di `src/` maupun `app.py`.

  BATASAN
  - JANGAN pernah membaca, mencetak, atau meng-commit `.env` maupun API key asli.
  - JANGAN menuliskan fitur, tautan, atau alat LLM yang tidak benar-benar ada di repositori.
  - Pastikan seluruh path gambar & tautan internal di `README.md` valid dan ada di repo.

  FORMAT OUTPUT
  1) Ringkasan perubahan per seksi di `README.md`.
  2) Bukti hasil uji clone bersih langkah demi langkah (`clone` → `venv` → `pip install` → `pytest -q` → verifikasi `app.py`), siap untuk entri `PROMPT_LOG.md` dan buka PR `Closes #21` (reviewer: Naufal & Berwyn).
  ```
- **Ringkasan respons:** LLM memverifikasi seluruh file pada `origin/main` (`d587e98`, termasuk `docs/presentasi.pdf` dan 13 screenshot `docs/screenshots/`) serta menghitung sebaran aktual alat LLM di `PROMPT_LOG.md`, lalu memfinalisasi `README.md` (menghapus banner M2, mencantumkan live URL `https://kora-data-cleaner.streamlit.app`, melengkapi `## Fitur`, `## Tangkapan Layar`, `## Alat LLM yang Digunakan`, dan `## Dokumen Proyek` dengan `18/18` tautan internal valid). Selanjutnya dijalankan uji clone bersih penuh di `%TEMP%`: `git clone` (`4,18s`) → `python -m venv .venv` (`14,29s`) → `pip install -r requirements.txt` (`114,96s`) → `python -m pytest -q` (`298 passed` dalam `10,52s`) → verifikasi start `app.py` via `AppTest` (`0` exception), lalu folder temporer dihapus bersih.
- **Hasil:** Berhasil
- **Analisis error (jika ada):** tidak ada; seluruh 18 tautan internal valid dan uji clone bersih lulus 100% pada percobaan pertama tanpa mengubah `src/` maupun `app.py`.
- **Modifikasi manual:** tidak ada
- **Tindak lanjut:** commit `PROMPT_LOG.md`, push branch `docs/marsha-readme-final`, dan buka PR final `Closes #21` (reviewer: Naufal & Berwyn).
- **Commit terkait:** `0180c59` docs(readme): finalize README with features, screenshots, LLM tools, and live URL (#21)
