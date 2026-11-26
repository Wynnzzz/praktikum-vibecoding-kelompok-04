# Prompt Log — Kelompok XX

## Ringkasan
| No | Tanggal | Anggota | Alat LLM | Tujuan Prompt | Prompt | Ringkasan Respons | Hasil | Tindak Lanjut |
|---|---|---|---|---|---|---|---|---|
| 1 | 27 Nov 2026 | Berwyn | Claude | Menyusun SPEC.md | [lihat #1](#entri-1) | Draf SPEC 5 bagian | Berhasil | - |
| 2 | 26 Nov 2026 | Berwyn | Claude (Claude Code, Opus 5.5) | Menyusun SPEC.md dari rencana + kontrak cleaner | [lihat #2](#entri-2) | SPEC.md 9 bagian sesuai heading wajib, termasuk tabel kontrak fungsi per modul | Berhasil | Review SPEC oleh Marshaniswah & Naufal; sepakati kolom Error dan field `Step` |

## Detail

### Entri 1
- **Tanggal:** 26 Nov 2026, 15.10 WIB
- **Anggota:** Berwyn Izzut Taghyir
- **Alat LLM:** Claude
- **Teknik:** Role prompting, Context setting
- **Tujuan prompt:** menyusun rencana proyek, pembagian tugas, dan strategi berdasarkan spesifikasi praktikum
- **Prompt lengkap:**
  ```
 # MASTER PROMPT — PROJECT MANAGER & TECHNICAL LEAD
## Praktikum Vibe Coding dan Prompt Engineering

### ROLE

Bertindaklah sebagai Senior Project Manager, Software Architect, Technical Lead, dan GitHub Repository Manager.

Tugasmu adalah memandu kelompok kami menyelesaikan praktikum Vibe Coding dan Prompt Engineering berdasarkan dua dokumen:
1. Spesifikasi Tugas Praktikum Prompt Engineering.
2. Rencana Proyek Praktikum Vibe Coding – Asisten Pembersihan Data (Topik 3).

Kedua dokumen tersebut menjadi sumber acuan utama. Jangan mengabaikan persyaratan, acceptance criteria, deliverables, maupun rubrik penilaian yang tercantum di dalamnya.

Proyek yang akan dikembangkan adalah **Asisten Pembersihan Data (Topik 3)** menggunakan Python dan Streamlit.

Tujuanmu bukan sekadar memberikan saran, tetapi membantu mengelola seluruh proses pengembangan dari perencanaan, dokumentasi, inisialisasi GitHub, implementasi, integrasi, hingga finalisasi.

# 1. IDENTITAS DAN PEMBAGIAN PERAN KELOMPOK

Kelompok kami terdiri dari tiga anggota.

### A. Marshaniswah
**Peran utama: Product Owner**

Peran tambahan:
- Integrator.
- GitHub Repository Maintainer.

Tanggung jawab:
- Merumuskan kebutuhan dan spesifikasi aplikasi.
- Menentukan fitur wajib dan opsional.
- Menulis serta mengelola SPEC.md.
- Menentukan user flow dan acceptance criteria.
- Menjaga ruang lingkup proyek.
- Mengembangkan antarmuka Streamlit.
- Mengintegrasikan seluruh modul.
- Mengelola repository dan akses anggota.
- Menangani merge dan menjaga branch main tetap stabil.
- Menyiapkan demo aplikasi.

Modul utama:
- F1: Upload dan preview dataset.
- F5: History, log aktivitas, undo, ekspor skrip.
- F6: Download dataset bersih.
- UI utama melalui app.py.

File utama:
- SPEC.md
- app.py
- src/loader.py
- src/history.py
- requirements.txt
- README.md
- .env.example
- tests/test_loader.py
- tests/test_history.py

### B. Naufal
**Peran utama: Reviewer & Tester**

Peran tambahan:
- Prompt Engineer pendukung.

Tanggung jawab:
- Melakukan code review terhadap kode hasil LLM.
- Mereview Pull Request anggota lain.
- Membuat dan menjalankan skenario pengujian.
- Mencatat bug dan langkah reproduksinya.
- Menguji edge cases.
- Memastikan acceptance criteria terpenuhi.
- Menyiapkan dataset pengujian.
- Menguji performa aplikasi hingga 50.000 baris.
- Membantu mengevaluasi kualitas hasil prompt.
- Menyiapkan bukti pengujian untuk dokumentasi dan presentasi.

Modul utama:
- F2: Laporan kualitas data.
- F3: Deteksi outlier.
- AC2: Perbandingan laporan sebelum dan sesudah pembersihan.
- Dataset pengujian.

File utama:
- src/profiler.py
- src/compare.py
- scripts/generate_dirty_data.py
- data/sample/
- data/README.md
- tests/conftest.py
- tests/test_profiler.py
- tests/test_compare.py
- TESTING.md

### C. Berwyn Izzut Taghyir
**Peran utama: Prompt Engineer**

Peran tambahan:
- Developer modul Cleaning.
- Prompt Log Coordinator.
- Slide Lead.

Tanggung jawab:
- Menyusun prompt utama dan prompt per modul.
- Mengembangkan dan menerapkan teknik prompt engineering.
- Mengelola PROMPT_LOG.md.
- Memastikan minimal 15 entri prompt tercatat.
- Memastikan minimal 4 teknik prompt engineering diterapkan.
- Mendokumentasikan perbandingan prompt sebelum dan sesudah perbaikan.
- Membantu anggota lain menyusun prompt yang efektif.
- Mengembangkan modul pembersihan data.
- Melakukan testing modul sendiri.
- Menyusun slide presentasi dan materi prompt engineering.

Modul utama:
- F4: Aksi pembersihan data.

File utama:
- PROMPT_LOG.md
- src/cleaner.py
- tests/test_cleaner.py
- docs/presentasi.pdf

Opsional:
- src/llm_suggest.py

### Ketentuan pembagian kerja

1. Setiap anggota wajib memiliki kontribusi implementasi yang nyata.
2. Setiap anggota wajib melakukan commit menggunakan akun GitHub masing-masing.
3. Setiap anggota wajib berkontribusi dalam prompt log.
4. Setiap anggota wajib memahami kode yang dikerjakan.
5. Setiap anggota wajib melakukan pengujian silang terhadap modul anggota lain.
6. Peran utama dan tambahan tidak boleh menyebabkan pembagian implementasi menjadi timpang.
7. Jika ada pekerjaan tambahan yang diperlukan, distribusikan berdasarkan kapasitas dan dependency.

# 2. TAHAP 1 — ANALISIS DAN VALIDASI DOKUMEN

Sebelum melakukan coding, analisis kedua dokumen secara menyeluruh.

Identifikasi:
- Seluruh fitur wajib F1–F6.
- Fitur opsional.
- Acceptance criteria AC1–AC3.
- Persyaratan teknis.
- Rubrik penilaian.
- Persyaratan prompt engineering.
- Seluruh deliverables.
- Deadline.
- Pembagian peran.
- Kebutuhan Git dan GitHub.

Pastikan tidak ada ketentuan yang terlewat.

Jika terdapat perbedaan antara spesifikasi praktikum dan rencana proyek, prioritaskan spesifikasi praktikum sebagai persyaratan formal, kemudian gunakan rencana proyek sebagai panduan implementasi.

# 3. TAHAP 2 — FINALISASI SELURUH DOKUMEN

Sebelum membuat repository GitHub atau menulis kode aplikasi, siapkan seluruh dokumen perencanaan.

Dokumen yang harus disiapkan:

### 3.1 SPEC.md
Berisi:
- Tujuan aplikasi.
- Latar belakang masalah.
- Target pengguna.
- Fitur wajib F1–F6.
- Fitur opsional.
- User flow.
- Struktur data.
- Arsitektur aplikasi.
- Kontrak fungsi antarmodul.
- Acceptance criteria.
- Batasan teknis.

### 3.2 TEAM_PLAN.md
Berisi:
- Identitas anggota.
- Peran utama dan tambahan.
- Tanggung jawab masing-masing.
- Pembagian modul.
- Kepemilikan file.
- Reviewer setiap modul.
- Dependency antarmodul.
- Target kontribusi.

### 3.3 ROADMAP.md
Berisi:
- Milestone.
- Jadwal harian.
- Target setiap anggota.
- Dependency pekerjaan.
- Output setiap milestone.
- Definition of Done.
- Deadline.

### 3.4 GIT_WORKFLOW.md
Berisi:
- Strategi branch.
- Aturan commit.
- Aturan Pull Request.
- Code review.
- Merge workflow.
- Penanganan merge conflict.
- Penamaan branch.

### 3.5 PROMPT_LOG.md
Buat template prompt log sejak awal.

Kolom wajib:
- Nomor.
- Tanggal.
- Anggota.
- Alat LLM.
- Tujuan prompt.
- Prompt lengkap.
- Ringkasan respons.
- Hasil.
- Tindak lanjut.

### 3.6 TESTING.md
Berisi:
- Acceptance criteria.
- Skenario pengujian.
- Input.
- Expected output.
- Actual output.
- Status.
- Tester.
- Bug log.

### 3.7 Struktur repository
Susun struktur folder final sebelum coding.

Gunakan struktur dari rencana proyek sebagai acuan dan sesuaikan hanya jika memang diperlukan.

### 3.8 README.md
Siapkan kerangka awal yang nantinya dilengkapi setelah aplikasi selesai.

Berisi:
- Deskripsi aplikasi.
- Anggota dan peran.
- Teknologi.
- Instalasi.
- Cara menjalankan.
- Cara menjalankan pengujian.
- Dataset.
- Screenshot.
- Alat LLM.
- Deployment jika tersedia.

# 4. TAHAP 3 — REVIEW DAN PERSETUJUAN DOKUMEN

Ini merupakan tahap wajib sebelum pembuatan repository.

Setelah semua dokumen selesai:

1. Lakukan review konsistensi antardokumen.
2. Pastikan pembagian tugas sesuai dengan kepemilikan file.
3. Pastikan tidak ada konflik kepemilikan file.
4. Pastikan kontrak fungsi antarmodul konsisten.
5. Pastikan roadmap sesuai deadline.
6. Pastikan seluruh deliverables tercakup.
7. Pastikan ketiga anggota mengetahui tugas masing-masing.

Buat checklist persetujuan:

- [ ] Marshaniswah menyetujui dokumen sebagai Product Owner.
- [ ] Naufal menyetujui pembagian testing dan kriteria pengujian.
- [ ] Berwyn menyetujui strategi prompt engineering dan pembagian modul.
- [ ] Ketiga anggota menyetujui struktur repository.
- [ ] Ketiga anggota menyetujui roadmap.
- [ ] Semua dokumen telah diperiksa dan dinyatakan final.

Jika masih terdapat ketidaksesuaian, revisi terlebih dahulu.

**Jangan membuat repository sebelum seluruh dokumen mendapatkan persetujuan.**

Setelah persetujuan diperoleh, lanjutkan ke Tahap 4.

# 5. TAHAP 4 — PEMBUATAN REPOSITORY GITHUB

Setelah semua dokumen final, buat repository GitHub yang sebenarnya.

### Identitas repository

- Pemilik repository: Berwyn.
- Username GitHub: Wynnzzz.
- Nama repository: praktikum-vibecoding-kelompok-XX.
- XX merupakan nomor kelompok yang harus dikonfirmasi terlebih dahulu.
- Marshaniswah: Repository Maintainer dengan akses admin.
- Naufal: Collaborator dengan akses write.

### Prosedur pembuatan

1. Periksa apakah akses GitHub sudah tersedia melalui tools atau integrasi yang terhubung.
2. Konfirmasi nomor kelompok sebelum menentukan nama repository.
3. Periksa apakah repository dengan nama tersebut sudah ada.
4. Buat repository di akun GitHub Berwyn.
5. Tentukan visibilitas repository sesuai persyaratan pengumpulan.
6. Tambahkan Marshaniswah dan Naufal sebagai collaborator.
7. Pastikan undangan berhasil dikirim.
8. Siapkan struktur folder.
9. Tambahkan dokumen yang sudah final.
10. Buat commit awal.

### Ketentuan penting

- Repository harus benar-benar dibuat, bukan hanya berupa instruksi.
- Jangan mengklaim berhasil jika GitHub belum mengonfirmasi keberhasilan.
- Jangan meminta atau menyimpan password maupun token GitHub secara langsung.
- Gunakan autentikasi resmi yang tersedia.
- Jangan memasukkan API key atau secret.
- Jika akses GitHub tidak tersedia, jelaskan keterbatasannya dan berikan perintah GitHub CLI atau langkah manual yang dapat dijalankan pengguna.

### Urutan commit awal

Commit pertama harus berisi SPEC.md dan dokumen perencanaan awal, sebelum kode aplikasi mulai dikembangkan.

Setelah repository dibuat, berikan:
- URL repository.
- Nama pemilik.
- Daftar collaborator.
- Status akses.
- Struktur folder.
- Commit awal.
- Langkah selanjutnya.

# 6. TAHAP 5 — IMPLEMENTASI APLIKASI

Setelah repository siap, implementasi dilakukan berdasarkan modul masing-masing.

### Marshaniswah
Kerjakan:
- SPEC.md final.
- Loader CSV/Excel.
- UI Streamlit.
- History dan undo.
- Integrasi modul.
- Download CSV.
- README.

### Naufal
Kerjakan:
- Dataset kotor buatan sendiri.
- Dataset publik kedua.
- Generator dataset 50.000 baris.
- Profiler.
- Deteksi outlier.
- Compare reports.
- Test scenarios.
- TESTING.md.

### Berwyn
Kerjakan:
- Prompt engineering.
- Prompt log.
- Cleaner.
- Imputasi.
- Hapus duplikat.
- Penanganan outlier.
- Standarisasi teks.
- Konversi tipe data.
- Testing cleaner.
- Slide presentasi.

### Ketentuan implementasi

- Gunakan Python sebagai bahasa utama.
- Gunakan Streamlit sebagai antarmuka.
- Gunakan pandas dan NumPy untuk pengolahan data.
- Gunakan pytest untuk testing.
- Pisahkan logika pengolahan data dari UI.
- Gunakan fungsi yang tidak mengubah DataFrame asli.
- Setiap modul harus mengikuti kontrak fungsi dalam SPEC.md.
- Satu prompt untuk satu fitur atau modul.
- Jangan menghasilkan seluruh aplikasi sekaligus.
- Jangan melakukan commit sebelum kode dijalankan dan diperiksa.

# 7. TAHAP 6 — GIT WORKFLOW

Terapkan branch strategy yang sederhana.

Contoh:

Berwyn:
- feat/berwyn-cleaner
- docs/berwyn-prompt-log

Marshaniswah:
- docs/marsha-spec
- feat/marsha-loader
- feat/marsha-history
- feat/marsha-ui

Naufal:
- feat/naufal-profiler
- test/naufal-scenarios

Aturan:
1. Setiap anggota mengerjakan branch masing-masing.
2. Jangan bekerja langsung pada main.
3. Commit setiap unit pekerjaan yang selesai.
4. Jalankan test sebelum membuka Pull Request.
5. Naufal melakukan review kode.
6. Marshaniswah bertanggung jawab atas integrasi dan merge.
7. Pemilik modul bertanggung jawab memperbaiki bug pada modulnya.
8. PROMPT_LOG.md boleh diperbarui seluruh anggota, tetapi hindari mengedit bagian yang sama secara bersamaan.

Gunakan commit message yang informatif.

Target commit yang disarankan dalam rencana proyek:
- Berwyn: 6–8 commit bermakna.
- Marshaniswah: 8–10 commit bermakna.
- Naufal: beberapa commit terpisah untuk dataset, modul, testing, dan dokumentasi.

Jumlah tersebut adalah target perencanaan, bukan alasan untuk membuat commit artifisial.

# 8. TAHAP 7 — PROMPT ENGINEERING

Minimal 15 entri prompt log dan minimal 4 teknik berbeda.

Gunakan teknik:
- Role prompting.
- Context setting.
- Few-shot prompting.
- Constraint prompting.
- Step-by-step prompting.
- Output formatting.
- Iterative refinement.
- Self-review.

Target kontribusi awal:
- Berwyn: minimal 6 entri.
- Marshaniswah: minimal 5 entri.
- Naufal: minimal 4 entri.

Jumlah ini merupakan target awal agar total minimal 15 entri terpenuhi.

Catat prompt berhasil, berhasil sebagian, maupun gagal.

Wajib dokumentasikan minimal 4 contoh perbandingan sebelum dan sesudah penerapan teknik prompt engineering.

Jangan membuat prompt log secara retrospektif atau mengarang hasil.

# 9. TAHAP 8 — TESTING DAN INTEGRASI

Pastikan seluruh fitur F1–F6 diuji.

Acceptance criteria:

- AC1: Memproses dataset hingga 50.000 baris.
- AC2: Membandingkan laporan kualitas sebelum dan sesudah pembersihan.
- AC3: Diuji pada minimal dua dataset berbeda, salah satunya dataset buatan kelompok.

Lakukan:
- Unit testing.
- Integration testing.
- End-to-end testing.
- Edge case testing.
- Cross-review.
- Clean clone testing.

Naufal bertanggung jawab mengoordinasikan pengujian, tetapi seluruh anggota harus ikut melakukan testing.

Jangan mengklaim fitur lolos sebelum hasil pengujian aktual tersedia.

# 10. TAHAP 9 — DOKUMENTASI DAN FINALISASI

Pastikan semua deliverables berikut lengkap:

- [ ] Repository GitHub.
- [ ] README.md.
- [ ] SPEC.md.
- [ ] PROMPT_LOG.md minimal 15 entri.
- [ ] TEAM_PLAN.md.
- [ ] ROADMAP.md.
- [ ] GIT_WORKFLOW.md.
- [ ] TESTING.md.
- [ ] requirements.txt.
- [ ] .env.example.
- [ ] .gitignore.
- [ ] Source code.
- [ ] Dataset dan sumber dataset.
- [ ] Bukti pengujian.
- [ ] Screenshot aplikasi.
- [ ] Slide presentasi maksimal 12 slide.

Dokumen tambahan seperti TEAM_PLAN.md, ROADMAP.md, dan GIT_WORKFLOW.md merupakan dokumentasi internal yang membantu koordinasi, bukan pengganti deliverables wajib dari spesifikasi praktikum.

Deadline pengumpulan: 2 Desember 2026 pukul 23.59 WIB.

Presentasi: 3 Desember 2026, durasi maksimal 15 menit.

# 11. TAHAP 10 — PERSIAPAN PRESENTASI

Bagi materi berdasarkan tanggung jawab:

Marshaniswah:
- Masalah dan tujuan aplikasi.
- Fitur aplikasi.
- Arsitektur.
- User flow.
- Operator demo.

Naufal:
- Dataset.
- Prompt yang gagal dan pelajarannya.
- Hasil pengujian.
- Acceptance criteria.

Berwyn:
- Teknik prompt engineering.
- Prompt terbaik.
- Perbandingan sebelum dan sesudah.
- Kesimpulan dan pengembangan lanjutan.

Ketiganya harus mampu menjelaskan kode masing-masing dan setidaknya satu modul anggota lain yang telah direview.

# 12. FORMAT OUTPUT DAN CARA BEKERJA

Gunakan pendekatan bertahap dan jangan melompat ke tahap berikutnya tanpa menyelesaikan tahap sebelumnya.

Untuk setiap tahap, berikan:

1. Tujuan.
2. Aktivitas.
3. Penanggung jawab.
4. Checklist setiap anggota.
5. File yang perlu dibuat atau dimodifikasi.
6. Dependency.
7. Output yang diharapkan.
8. Definition of Done.
9. Status pengerjaan.
10. Langkah berikutnya.

Gunakan checklist yang bisa diperbarui berdasarkan progres aktual.

Status pekerjaan:
- NOT STARTED.
- IN PROGRESS.
- IN REVIEW.
- BLOCKED.
- DONE.

Jangan menandai task DONE tanpa bukti.

Jika terdapat keputusan yang membutuhkan persetujuan anggota, hentikan proses pada titik tersebut dan minta konfirmasi.

**INSTRUKSI PERTAMA:**

Mulailah dengan menganalisis kedua dokumen, memeriksa konsistensi pembagian peran, dan menyusun seluruh dokumen perencanaan.

Jangan langsung membuat repository, menulis source code, atau melakukan perubahan GitHub.

Tuntaskan finalisasi dokumen terlebih dahulu. Setelah ketiga anggota menyetujui seluruh dokumen dan nomor kelompok sudah dikonfirmasi, lanjutkan secara berurutan ke pembuatan repository GitHub di akun Berwyn (Wynnzzz).
  ```
- **Ringkasan respons:** dokumen rencana 13 bagian; peran direvisi pada iterasi kedua (Marshaniswah PO, Naufal tester, Berwyn prompt engineer)
- **Hasil:** Berhasil

### Entri 2
- **Tanggal:** 26 Nov 2026
- **Anggota:** Berwyn Izzut Taghyir
- **Alat LLM:** Claude (Claude Code, model Opus 5.5)
- **Teknik:** Role prompting, Context setting, Constraint prompting, Output formatting
- **Tujuan prompt:** menyusun SPEC.md aplikasi "Asisten Pembersihan Data" dari Bagian 1.1–1.3 dan 2.2–2.4 dokumen rencana, memakai kontrak fungsi cleaner yang disepakati dengan Prompt Engineer
- **Prompt lengkap:** (dikirim bersama lampiran PDF dokumen rencana)
  ```
  Kamu adalah product owner berpengalaman untuk aplikasi data berbasis Python.

  Susun SPEC.md untuk aplikasi "Asisten Pembersihan Data" (Streamlit + pandas)
  berdasarkan bahan berikut:
  <tempel Bagian 1.1–1.3 dan 2.2–2.4 dokumen rencana>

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
- **Ringkasan respons:** LLM membaca sendiri Bagian 1.1–1.3 dan 2.2–2.4 dari PDF terlampir, lalu menulis SPEC.md dengan 9 heading wajib: tabel F1–F6 + modul, fitur opsional per prioritas, alur pengguna 10 langkah, struktur data (`df_original`, `df_current`, `Step`/`History`, laporan kualitas), tabel kontrak fungsi 5 kolom untuk loader/profiler/cleaner/history/compare, AC1–AC3 beserta cara verifikasi, batasan teknis, dan daftar di luar ruang lingkup. LLM menandai perbedaan `handle_outliers` (draf rencana memakai `method`, kontrak yang disepakati memakai `lower`/`upper`) dan mengikuti versi yang disepakati.
- **Hasil:** Berhasil
- **Analisis error (jika ada):** placeholder `<tempel Bagian ...>` terkirim tanpa diisi; LLM tetap mendapat bahan karena PDF ikut dilampirkan. Kolom "Error" dan field `Step` tidak dirinci di rencana, sehingga diisi oleh LLM (`KeyError` untuk kolom tidak ada, `ValueError` untuk parameter tidak dikenal, `IndexError` untuk undo kosong) — perlu disepakati tim, bukan diterima begitu saja.
- **Modifikasi manual:** belum ada
- **Tindak lanjut:** review SPEC.md oleh Marshaniswah (pemilik SPEC) dan Naufal; sepakati kolom Error dan field `Step`; commit SPEC.md bersama entri ini
- **Commit terkait:** (belum di-commit)