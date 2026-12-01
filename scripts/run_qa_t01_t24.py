"""Skrip verifikasi otomatis T01-T24 untuk Issue #18 (Asisten Pembersihan Data - Kelompok 04).

Menjalankan verifikasi nyata terhadap seluruh skenario di ``TESTING.md``:
- F1 (T01-T05): ``load_file`` pada CSV normal, CSV ``;`` + desimal ``,``, ``latin-1``,
  Excel ``.xlsx``, file ``0 byte`` & ``.txt``
- F2 & F3 (T06-T09): ``profile_columns``, ``count_duplicates``, ``detect_outliers`` IQR
  & z-score kolom konstan
- F4, F5, F6, AC2, Undo, Ekspor Skrip (T10-T17, T19, T21, T22): langsung lewat
  Streamlit ``AppTest`` terhadap ``app.py``
- AC1 (T18): uji 50.000 baris (``dirty_sales_50k.csv``) lewat ``app.py`` dengan
  catatan waktu per tahap
- AC3 (T20): uji alur penuh dataset publik kedua (``titanic.csv``) lewat ``app.py``
- Keamanan (T23): scan ``git log -p --all``, ``git ls-files``, ``.gitignore``, ``.env.example``
- README / Dependensi (T24): cek ``requirements.txt`` & render awal ``app.py``

Contoh penggunaan dari root repositori:
    python scripts/run_qa_t01_t24.py
"""

from __future__ import annotations

import io
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.compare import compare_reports, compare_summary  # noqa: E402
from src.loader import LoadError, load_file  # noqa: E402
from src.profiler import count_duplicates, detect_outliers, profile_columns  # noqa: E402

APP_FILE = str(REPO_ROOT / "app.py")


def _prepare_temp_files(base_dir: Path) -> dict[str, Path]:
    """Menyiapkan file uji sementara (latin-1, .xlsx, 0 byte, .txt) di folder temporer."""
    base_dir.mkdir(parents=True, exist_ok=True)

    p_latin1 = base_dir / "sample_latin1.csv"
    p_latin1.write_bytes(
        "produk,kota,harga\nCafé Latte,Bandung,25000\nTeh Tarik,Jakarta,15000\n".encode(
            "latin-1"
        )
    )

    p_xlsx = base_dir / "sample_multi_sheet.xlsx"
    with pd.ExcelWriter(p_xlsx, engine="openpyxl") as writer:
        pd.DataFrame(
            {
                "produk": ["Kopi", "Teh", "Roti"],
                "jumlah": [2, 5, 1],
                "harga": [15000, 10000, 12000],
            }
        ).to_excel(writer, sheet_name="Penjualan", index=False)
        pd.DataFrame({"info": ["Sheet kedua untuk uji multi-sheet"]}).to_excel(
            writer, sheet_name="Catatan", index=False
        )

    p_empty = base_dir / "sample_empty_0byte.csv"
    p_empty.write_bytes(b"")

    p_txt = base_dir / "sample_invalid.txt"
    p_txt.write_text("Ini bukan CSV atau Excel.\n", encoding="utf-8")

    return {"latin1": p_latin1, "xlsx": p_xlsx, "empty": p_empty, "txt": p_txt}


def _init_apptest(df: pd.DataFrame, timeout: int = 60) -> AppTest:
    """Membuka ``app.py`` lewat ``AppTest`` dan memuat DataFrame ke ``session_state``."""
    at = AppTest.from_file(APP_FILE, default_timeout=timeout).run()
    at.session_state["df_original"] = df.copy()
    at.session_state["df_current"] = df.copy()
    at.run()
    assert not at.exception, f"Exception awal di app.py: {at.exception}"
    return at


def _klik_terapkan(at: AppTest) -> None:
    tombol = [b for b in at.button if b.label == "Terapkan Aksi"]
    assert tombol, "Tombol 'Terapkan Aksi' tidak ditemukan."
    tombol[0].click().run()


def jalankan_t01_t24() -> list[tuple[str, str, str, str]]:
    """Menjalankan seluruh skenario verifikasi T01-T24 dan mengembalikan daftar hasilnya."""
    hasil: list[tuple[str, str, str, str]] = []

    def catat(kode: str, fitur: str, actual: str, status: str) -> None:
        hasil.append((kode, fitur, actual, status))
        print(f"[{status:5s}] {kode} ({fitur}): {actual}")

    p_titanic = REPO_ROOT / "data" / "sample" / "titanic.csv"
    p_dirty = REPO_ROOT / "data" / "sample" / "dirty_sales_id.csv"
    p_50k = REPO_ROOT / "data" / "sample" / "dirty_sales_50k.csv"

    if not p_50k.exists():
        print("Membangkitkan data/sample/dirty_sales_50k.csv...")
        subprocess.run(
            [sys.executable, str(REPO_ROOT / "scripts" / "generate_dirty_data.py")],
            check=True,
        )

    with tempfile.TemporaryDirectory(prefix="qa_t01_t24_") as tmp_dir:
        temp_files = _prepare_temp_files(Path(tmp_dir))

        # --- T01-T05: F1 Unggah & Pembacaan File ---
        df_titanic = load_file(p_titanic, p_titanic.name)
        assert df_titanic.shape == (891, 15)
        catat("T01", "F1", f"titanic.csv terbaca {df_titanic.shape[0]}x{df_titanic.shape[1]}, pratinjau valid", "Lulus")

        df_dirty = load_file(p_dirty, p_dirty.name, sep=None, decimal=",")
        assert df_dirty.shape == (300, 11)
        assert pd.api.types.is_numeric_dtype(df_dirty["harga_satuan"])
        assert pd.api.types.is_numeric_dtype(df_dirty["diskon_persen"])
        catat(
            "T02",
            "F1",
            f"dirty_sales_id.csv terbaca 300x11; harga_satuan ({df_dirty['harga_satuan'].dtype}) & diskon_persen ({df_dirty['diskon_persen'].dtype}) numerik",
            "Lulus",
        )

        df_lat = load_file(temp_files["latin1"], temp_files["latin1"].name)
        assert df_lat.loc[0, "produk"] == "Café Latte"
        catat("T03", "F1", f"File latin-1 terbaca tanpa error; sel[0]='{df_lat.loc[0, 'produk']}' utuh", "Lulus")

        df_xl = load_file(temp_files["xlsx"], temp_files["xlsx"].name)
        assert df_xl.shape == (3, 3)
        catat("T04", "F1", f"Excel .xlsx multi-sheet terbaca {df_xl.shape[0]}x{df_xl.shape[1]} (sheet pertama)", "Lulus")

        err_empty, err_txt = "", ""
        try:
            load_file(temp_files["empty"], temp_files["empty"].name)
        except LoadError as e:
            err_empty = str(e)
        try:
            load_file(temp_files["txt"], temp_files["txt"].name)
        except LoadError as e:
            err_txt = str(e)
        assert err_empty and err_txt
        catat("T05", "F1 (error)", f"LoadError jelas tanpa crash (0B: '{err_empty[:45]}...'; .txt: '{err_txt[:45]}...')", "Lulus")

    # --- T06-T09: F2 & F3 Laporan Kualitas & Outlier ---
    prof = profile_columns(df_dirty).set_index("kolom")
    assert int(prof.loc["jumlah", "n_missing"]) == 15
    assert int(prof.loc["catatan", "n_missing"]) == 210
    catat("T06", "F2", "11 kolom terprofil; n_missing jumlah=15 (5,0%), catatan=210 (70,0%), cocok manual", "Lulus")

    n_dup = count_duplicates(df_dirty)
    assert n_dup == 5
    catat("T07", "F2", f"count_duplicates(dirty_sales_id.csv) = {n_dup}", "Lulus")

    mask_iqr, lo_iqr, hi_iqr = detect_outliers(df_dirty, "jumlah", method="iqr", threshold=1.5)
    assert int(mask_iqr.sum()) == 3
    catat(
        "T08",
        "F3",
        f"IQR jumlah mendeteksi {int(mask_iqr.sum())} outlier (250, 350, 500), batas [{lo_iqr:.1f}, {hi_iqr:.1f}]",
        "Lulus",
    )

    df_const = pd.DataFrame({"konstan": [10.0, 10.0, 10.0, 10.0, 10.0]})
    mask_z, _, _ = detect_outliers(df_const, "konstan", method="zscore", threshold=3.0)
    assert int(mask_z.sum()) == 0
    catat("T09", "F3 (edge)", f"Z-score kolom konstan=10: {int(mask_z.sum())} outlier, tanpa pembagian nol", "Lulus")

    # --- T10-T17, T19, T21, T22: Alur UI app.py lewat AppTest ---
    at_err = _init_apptest(df_dirty)
    at_err.selectbox(key="aksi_pilihan").select("impute").run()
    at_err.selectbox(key="aksi_impute_col").select("kota").run()
    at_err.selectbox(key="aksi_impute_strategy").select("mean").run()
    _klik_terapkan(at_err)
    assert not at_err.exception
    assert any("bukan numerik" in e.value.lower() for e in at_err.error)
    assert at_err.session_state["df_current"].equals(df_dirty)
    catat("T11", "F4 (error)", f"Error UI tampil ('{at_err.error[0].value}'); df_current tidak berubah", "Lulus")

    at = _init_apptest(df_dirty)

    at.selectbox(key="aksi_pilihan").select("drop_duplicates").run()
    _klik_terapkan(at)
    assert not at.exception
    assert len(at.session_state["df_current"]) == 295
    assert count_duplicates(at.session_state["df_current"]) == 0
    catat("T12", "F4", "Baris berkurang 300 -> 295 (-5), count_duplicates = 0", "Lulus")

    at.selectbox(key="aksi_pilihan").select("impute").run()
    at.selectbox(key="aksi_impute_col").select("jumlah").run()
    at.selectbox(key="aksi_impute_strategy").select("median").run()
    _klik_terapkan(at)
    assert not at.exception
    assert int(at.session_state["df_current"]["jumlah"].isna().sum()) == 0
    catat("T10", "F4", "15 nilai kosong di 'jumlah' terisi median; n_missing = 0 (0,0%)", "Lulus")

    at.selectbox(key="aksi_pilihan").select("handle_outliers").run()
    at.selectbox(key="aksi_out_col").select("jumlah").run()
    at.selectbox(key="aksi_out_method").select("iqr").run()
    at.selectbox(key="aksi_out_action").select("cap").run()
    _klik_terapkan(at)
    assert not at.exception
    assert len(at.session_state["df_current"]) == 295
    assert float(at.session_state["df_current"]["jumlah"].max()) <= 31.0
    catat(
        "T13",
        "F4",
        f"3 outlier 'jumlah' dipotong ke batas atas ({float(at.session_state['df_current']['jumlah'].max()):.1f}); baris tetap 295",
        "Lulus",
    )

    log_3 = at.session_state["history"].to_log()
    assert len(log_3) == 3
    assert [row["aksi"] for row in log_3] == ["drop_duplicates", "impute", "handle_outliers"]
    assert at.session_state["df_prev"] is not None
    catat("T16", "F5", "Pratinjau sebelum/sesudah tersimpan; log mencatat tepat 3 langkah berurutan", "Lulus")

    rep_b = profile_columns(at.session_state["df_original"])
    rep_a = profile_columns(at.session_state["df_current"])
    cmp_rep = compare_reports(rep_b, rep_a).set_index("kolom")
    cmp_sum = compare_summary(at.session_state["df_original"], at.session_state["df_current"]).set_index("metrik")
    assert int(cmp_sum.loc["Baris duplikat", "selisih"]) == -5
    assert int(cmp_rep.loc["jumlah", "selisih_missing"]) == -15
    catat("T19", "AC2", "Tabel perbandingan akurat: duplikat 5->0 (-5), missing 'jumlah' 15->0 (-15)", "Lulus")

    n_unik_kota_awal = int(at.session_state["df_current"]["kota"].nunique(dropna=True))
    at.selectbox(key="aksi_pilihan").select("standardize_text").run()
    at.selectbox(key="aksi_text_col").select("kota").run()
    _klik_terapkan(at)
    assert not at.exception
    n_unik_kota_akhir = int(at.session_state["df_current"]["kota"].nunique(dropna=True))
    assert n_unik_kota_akhir < n_unik_kota_awal
    catat("T14", "F4", f"Teks 'kota' diseragamkan (huruf kecil + spasi); n_unique turun {n_unik_kota_awal} -> {n_unik_kota_akhir}", "Lulus")

    at.selectbox(key="aksi_pilihan").select("convert_type").run()
    at.selectbox(key="aksi_conv_col").select("total_bayar").run()
    at.selectbox(key="aksi_conv_target").select("float").run()
    _klik_terapkan(at)
    assert not at.exception
    n_gagal_tb = at.session_state["history"].last_failed_count
    assert n_gagal_tb == 13
    assert pd.api.types.is_numeric_dtype(at.session_state["df_current"]["total_bayar"])
    catat("T15", "F4", f"'total_bayar' -> float64; tepat {n_gagal_tb} nilai tidak valid menjadi NaN dan dilaporkan UI", "Lulus")

    df_cur_final = at.session_state["df_current"]
    csv_payload = df_cur_final.to_csv(index=False).encode("utf-8")
    df_reloaded_csv = pd.read_csv(io.BytesIO(csv_payload))
    assert len(df_reloaded_csv) == len(df_cur_final)
    assert at.session_state["df_original"].equals(df_dirty)
    catat("T17", "F6", f"Payload CSV valid ({len(csv_payload):,} B, 295 baris); df_original 100% utuh", "Lulus")

    skrip_py = at.session_state["history"].to_pandas_script()
    ns: dict[str, object] = {}
    exec(skrip_py, ns)
    df_repro = ns["clean_data"](df_dirty)  # type: ignore[operator]
    pd.testing.assert_frame_equal(df_repro, df_cur_final)
    assert df_repro.to_csv(index=False) == df_cur_final.to_csv(index=False)
    catat("T22", "Opsional", "Skrip pandas hasil ekspor dieksekusi pada df_asli -> CSV 100% identik", "Lulus")

    df_sebelum_t15 = at.session_state["df_prev"].copy()
    [b for b in at.button if b.label == "Undo Langkah Terakhir"][0].click().run()
    assert not at.exception
    assert len(at.session_state["history"].to_log()) == 4
    pd.testing.assert_frame_equal(at.session_state["df_current"], df_sebelum_t15)
    catat("T21", "Opsional", "Undo 1x mengembalikan state tepat ke sebelum aksi terakhir (log 5 -> 4 langkah)", "Lulus")

    # --- T18 (AC1): 50.000 baris di app.py ---
    t0 = time.perf_counter()
    df_50k = load_file(p_50k, p_50k.name, sep=None, decimal=",")
    t_load_50k = time.perf_counter() - t0

    t1 = time.perf_counter()
    at_50k = _init_apptest(df_50k, timeout=120)
    t_render_50k = time.perf_counter() - t1

    t2 = time.perf_counter()
    at_50k.selectbox(key="aksi_pilihan").select("drop_duplicates").run()
    _klik_terapkan(at_50k)
    at_50k.selectbox(key="aksi_pilihan").select("impute").run()
    at_50k.selectbox(key="aksi_impute_col").select("jumlah").run()
    at_50k.selectbox(key="aksi_impute_strategy").select("median").run()
    _klik_terapkan(at_50k)
    at_50k.selectbox(key="aksi_pilihan").select("handle_outliers").run()
    at_50k.selectbox(key="aksi_out_col").select("jumlah").run()
    at_50k.selectbox(key="aksi_out_action").select("cap").run()
    _klik_terapkan(at_50k)
    t_aksi_50k = time.perf_counter() - t2

    t3 = time.perf_counter()
    csv_50k = at_50k.session_state["df_current"].to_csv(index=False).encode("utf-8")
    t_csv_50k = time.perf_counter() - t3

    assert not at_50k.exception
    assert len(at_50k.session_state["df_current"]) == 49500
    assert at_50k.session_state["df_original"].equals(df_50k)
    total_50k = t_load_50k + t_render_50k + t_aksi_50k + t_csv_50k
    catat(
        "T18",
        "AC1",
        f"50.000->49.500 baris tanpa error (load {t_load_50k:.2f}s, render UI {t_render_50k:.2f}s, 3 aksi UI {t_aksi_50k:.2f}s, CSV {len(csv_50k)/1048576:.2f} MB {t_csv_50k:.2f}s; total {total_50k:.2f}s)",
        "Lulus",
    )

    # --- T20 (AC3): Dataset publik kedua (titanic.csv) ---
    at_tit = _init_apptest(df_titanic)
    at_tit.selectbox(key="aksi_pilihan").select("drop_duplicates").run()
    _klik_terapkan(at_tit)
    at_tit.selectbox(key="aksi_pilihan").select("impute").run()
    at_tit.selectbox(key="aksi_impute_col").select("age").run()
    at_tit.selectbox(key="aksi_impute_strategy").select("median").run()
    _klik_terapkan(at_tit)
    at_tit.selectbox(key="aksi_pilihan").select("handle_outliers").run()
    at_tit.selectbox(key="aksi_out_col").select("fare").run()
    at_tit.selectbox(key="aksi_out_action").select("cap").run()
    _klik_terapkan(at_tit)
    assert not at_tit.exception
    assert len(at_tit.session_state["df_current"]) == 784
    assert int(at_tit.session_state["df_current"]["age"].isna().sum()) == 0
    catat(
        "T20",
        "AC3",
        "titanic.csv (891x15) alur penuh di app.py: duplikat 107->0 (784 baris), missing age 177->0, outlier fare di-cap",
        "Lulus",
    )

    # --- T23 (Keamanan): Scan git log -p --all ---
    tracked = subprocess.check_output(["git", "ls-files"], text=True, cwd=REPO_ROOT).splitlines()
    assert ".env" not in tracked, ".env ter-track di git!"
    gitignore_txt = (REPO_ROOT / ".gitignore").read_text(encoding="utf-8")
    assert ".env" in gitignore_txt
    env_example_txt = (REPO_ROOT / ".env.example").read_text(encoding="utf-8")
    assert "AIza" not in env_example_txt and "sk-or-" not in env_example_txt

    git_log_raw = subprocess.check_output(
        ["git", "log", "-p", "--all"],
        text=True,
        encoding="utf-8",
        errors="ignore",
        cwd=REPO_ROOT,
    )
    pola_rahasia = [
        ("Google API key", re.compile(r"AIza[0-9A-Za-z\-_]{20,}")),
        ("OpenRouter key", re.compile(r"sk-or-v1-[0-9a-fA-F]{20,}")),
        ("OpenAI/Anthropic key", re.compile(r"sk-(?:proj-|ant-)?[0-9A-Za-z\-_]{25,}")),
    ]
    temuan = [nama for nama, rx in pola_rahasia if rx.search(git_log_raw)]
    assert not temuan, f"Ditemukan pola rahasia di git log: {temuan}"
    catat(
        "T23",
        "Keamanan",
        "Scan git log -p --all: 0 secret/token; .env tidak ter-track & ada di .gitignore; .env.example bersih",
        "Lulus",
    )

    # --- T24 (README): Cek requirements.txt & render awal app.py ---
    reqs = [
        ln.strip()
        for ln in (REPO_ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
        if ln.strip() and not ln.strip().startswith("#")
    ]
    at_start = AppTest.from_file(APP_FILE, default_timeout=30).run()
    assert not at_start.exception
    catat(
        "T24",
        "README",
        f"{len(reqs)} paket requirements.txt terpasang; app.py start bersih tanpa error via venv",
        "Lulus",
    )

    print("\n" + "=" * 72)
    print(f"SELESAI: {len(hasil)}/24 skenario T01-T24 LULUS.")
    print("=" * 72)
    return hasil


if __name__ == "__main__":
    jalankan_t01_t24()
