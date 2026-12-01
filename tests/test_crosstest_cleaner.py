"""Uji silang antarmodul untuk ``src/cleaner.py`` (Issue #19).

Pengujian disusun oleh Naufal (Reviewer & Tester; pemilik ``src/profiler.py``
dan ``src/compare.py``) untuk memverifikasi perilaku lima fungsi murni di
``src/cleaner.py`` (milik Berwyn) saat diintegrasikan dengan ``src/loader.py``,
``src/profiler.py``, ``src/history.py``, ``src/compare.py``, serialisasi
PyArrow/``st.dataframe``, serta uji skala 50.000 baris (AC1).
"""

from __future__ import annotations

import time
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pytest

from src.cleaner import (
    convert_type,
    drop_duplicates,
    handle_outliers,
    impute,
    standardize_text,
)
from src.compare import compare_reports, compare_summary
from src.history import History, Step
from src.loader import load_file
from src.profiler import (
    count_duplicates,
    count_inf,
    detect_outliers,
    profile_columns,
)


# =============================================================================
# 1. ALUR SILANG: loader -> cleaner (CSV Indonesia, latin-1, Excel .xlsx)
# =============================================================================


def test_crosstest_loader_csv_indonesia_ke_cleaner(tmp_path: Path) -> None:
    """CSV pemisah ';' + desimal ',' + ribuan '.' dimuat lalu dibersihkan."""
    file_csv = tmp_path / "penjualan_id.csv"
    file_csv.write_text(
        "id;tanggal;kota;jumlah;harga;total_bayar\n"
        "TRX-1;27/11/2026; JAKARTA ;2;15.000,50;30.001,00\n"
        "TRX-1;27/11/2026; JAKARTA ;2;15.000,50;30.001,00\n"
        "TRX-2;2026-11-28;jakarta  selatan;;25.000,00;abc\n"
        "TRX-3;29.11.2026; Bandung ;500;10.000,00;5.000.000,00\n",
        encoding="utf-8",
    )

    df = load_file(file_csv, file_csv.name, sep=None, decimal=",")
    assert len(df) == 4
    assert count_duplicates(df) == 1

    df_step1 = drop_duplicates(df)
    assert len(df_step1) == 3
    assert count_duplicates(df_step1) == 0

    df_step2 = standardize_text(df_step1, "kota")
    assert df_step2["kota"].tolist() == ["jakarta", "jakarta selatan", "bandung"]

    df_step3 = impute(df_step2, "jumlah", "median")
    assert int(df_step3["jumlah"].isna().sum()) == 0

    df_step4, n_gagal_float = convert_type(df_step3, "total_bayar", "float")
    assert n_gagal_float == 1
    assert df_step4.loc[0, "total_bayar"] == pytest.approx(30001.0)
    assert pd.isna(df_step4.loc[1, "total_bayar"])
    assert df_step4.loc[2, "total_bayar"] == pytest.approx(5_000_000.0)

    df_step5, n_gagal_dt = convert_type(df_step4, "tanggal", "datetime")
    assert n_gagal_dt == 0
    assert pd.api.types.is_datetime64_any_dtype(df_step5["tanggal"])


def test_crosstest_loader_latin1_dan_excel_ke_cleaner(tmp_path: Path) -> None:
    """File CSV latin-1 dan Excel .xlsx (termasuk nama kolom int) dibersihkan aman."""
    # 1) CSV latin-1 dengan karakter aksen
    file_latin1 = tmp_path / "latin1.csv"
    file_latin1.write_bytes(
        "pelanggan,menu,nilai\n"
        "  José  , Café  Latte ,10\n"
        "JOSÉ,café latte,\n"
        "Ana,Teh,20\n".encode("latin-1")
    )
    df_lat = load_file(file_latin1, file_latin1.name)
    df_lat = standardize_text(df_lat, "pelanggan")
    df_lat = standardize_text(df_lat, "menu")
    df_lat = impute(df_lat, "nilai", "mean")
    assert df_lat["pelanggan"].tolist() == ["josé", "josé", "ana"]
    assert df_lat["menu"].tolist()[:2] == ["café latte", "café latte"]
    assert df_lat.loc[1, "nilai"] == pytest.approx(15.0)

    # 2) Excel .xlsx dengan nama kolom bilangan bulat (int)
    file_xlsx = tmp_path / "kolom_angka.xlsx"
    pd.DataFrame({2025: [" 1.250,50 ", " 2.500,00 ", "tidak valid"], 2026: [10.0, 200.0, 12.0]}).to_excel(
        file_xlsx, index=False
    )
    df_xl = load_file(file_xlsx, file_xlsx.name)
    assert 2025 in df_xl.columns and 2026 in df_xl.columns

    df_xl_num, n_gagal = convert_type(df_xl, 2025, "float")
    assert n_gagal == 1
    assert df_xl_num.loc[0, 2025] == pytest.approx(1250.5)
    df_xl_cap = handle_outliers(df_xl_num, 2026, lower=0.0, upper=50.0, action="cap")
    assert df_xl_cap.loc[1, 2026] == pytest.approx(50.0)


# =============================================================================
# 2. KONSISTENSI MATEMATIS: profiler <-> cleaner
# =============================================================================


def test_crosstest_impute_selaras_dengan_profiler_pada_inf() -> None:
    """Nilai mean/median impute pada kolom ber-inf sama persis dengan profile_columns."""
    df = pd.DataFrame({"x": [10.0, 20.0, 30.0, np.inf, -np.inf, np.nan]})
    profil = profile_columns(df).set_index("kolom")
    inf_awal = count_inf(df)
    assert inf_awal == {"x": 2}

    df_mean = impute(df, "x", "mean")
    df_med = impute(df, "x", "median")

    assert df_mean.loc[5, "x"] == pytest.approx(float(profil.loc["x", "mean"]))
    assert df_med.loc[5, "x"] == pytest.approx(float(profil.loc["x", "median"]))
    # Nilai ±inf asli tidak hilang atau berubah
    assert count_inf(df_mean) == {"x": 2}
    assert count_inf(df_med) == {"x": 2}


@pytest.mark.parametrize("method,threshold", [("iqr", 1.5), ("zscore", 2.0)])
def test_crosstest_detect_outliers_ke_handle_outliers_remove_dan_cap(
    method: str, threshold: float
) -> None:
    """Batas (mask, lower, upper) dari detect_outliers cocok dengan handle_outliers."""
    df = pd.DataFrame({"nilai": [10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 12.0, 13.0, 500.0, np.nan]})
    mask, lower, upper = detect_outliers(df, "nilai", method=method, threshold=threshold)
    n_out = int(mask.sum())
    assert n_out == 1

    # Remove memangkas tepat n_out baris dan tetap mempertahankan baris NaN
    df_rem = handle_outliers(df, "nilai", lower=lower, upper=upper, action="remove")
    assert len(df_rem) == len(df) - n_out
    assert int(df_rem["nilai"].isna().sum()) == 1
    assert df_rem["nilai"].max() <= upper

    # Cap menjaga jumlah baris dan memotong seluruh nilai ke dalam [lower, upper]
    df_cap = handle_outliers(df, "nilai", lower=lower, upper=upper, action="cap")
    assert len(df_cap) == len(df)
    assert int(df_cap["nilai"].isna().sum()) == 1
    terisi = df_cap["nilai"].dropna()
    assert (terisi >= lower).all() and (terisi <= upper).all()


# =============================================================================
# 3. INTEGRASI HISTORY: apply, undo, error-safety, & eksekusi to_pandas_script
# =============================================================================


def test_crosstest_history_rantai_5_aksi_dan_reproduksi_skrip_identik() -> None:
    """Rantai 5 aksi cleaner lewat History direproduksi identik oleh to_pandas_script()."""
    df_awal = pd.DataFrame(
        {
            "kota": [" JAKARTA ", "jakarta  selatan", " JAKARTA ", "Bandung", None],
            "jumlah": [10.0, 12.0, 10.0, 500.0, np.nan],
            "total": ["1.200,50", "500,00", "1.200,50", "abc", "250,00"],
        }
    )
    cadangan = df_awal.copy(deep=True)
    hist = History()

    df_cur = hist.apply(df_awal, Step("drop_duplicates", None, {}))
    df_cur = hist.apply(df_cur, Step("standardize_text", "kota", {"lower": True, "strip": True}))
    df_cur = hist.apply(df_cur, Step("impute", "kota", {"strategy": "mode"}))
    df_cur = hist.apply(df_cur, Step("impute", "jumlah", {"strategy": "median"}))
    _, lower, upper = detect_outliers(df_cur, "jumlah", method="iqr", threshold=1.5)
    df_cur = hist.apply(
        df_cur,
        Step("handle_outliers", "jumlah", {"lower": lower, "upper": upper, "action": "cap"}),
    )
    df_cur = hist.apply(df_cur, Step("convert_type", "total", {"target": "float"}))

    assert hist.last_failed_count == 1
    assert len(hist.to_log()) == 6
    pd.testing.assert_frame_equal(df_awal, cadangan)

    # Eksekusi skrip pandas hasil ekspor pada df_awal harus identik 100%
    skrip = hist.to_pandas_script()
    ns: dict[str, object] = {}
    exec(skrip, ns)
    df_repro = ns["clean_data"](df_awal)  # type: ignore[operator]
    pd.testing.assert_frame_equal(df_repro, df_cur)


def test_crosstest_history_undo_dan_kegagalan_cleaner_tidak_merusak_state() -> None:
    """Undo mengembalikan state persis sebelumnya; error cleaner tidak mengubah History."""
    df_awal = pd.DataFrame({"kota": [" Jakarta ", None], "angka": [1.0, 2.0]})
    hist = History()

    df_1 = hist.apply(df_awal, Step("standardize_text", "kota", {}))
    df_2 = hist.apply(df_1, Step("impute", "kota", {"strategy": "mode"}))
    assert len(hist.to_log()) == 2

    # Aksi cleaner gagal (mean pada kolom teks) tidak boleh masuk riwayat
    with pytest.raises(ValueError, match="bukan numerik"):
        hist.apply(df_2, Step("impute", "kota", {"strategy": "mean"}))
    assert len(hist.to_log()) == 2

    # Undo 1 kali mengembalikan kondisi tepat setelah langkah 1
    df_undo = hist.undo()
    pd.testing.assert_frame_equal(df_undo, df_1)
    assert len(hist.to_log()) == 1


# =============================================================================
# 4. REKONSILIASI cleaner -> profiler -> compare & KOMPATIBILITAS PYARROW
# =============================================================================


def test_crosstest_compare_merekonsiliasi_perubahan_missing_dan_duplikat() -> None:
    """compare_reports & compare_summary akurat setelah imputasi + convert_type gagal."""
    df_awal = pd.DataFrame(
        {
            "id": [1, 1, 2, 3],
            "jumlah": [10.0, 10.0, np.nan, 30.0],
            "total": ["100,0", "100,0", "abc", "xyz"],
        }
    )
    rep_awal = profile_columns(df_awal)

    df_bersih = drop_duplicates(df_awal)
    df_bersih = impute(df_bersih, "jumlah", "median")
    df_bersih, n_gagal = convert_type(df_bersih, "total", "float")
    assert n_gagal == 2

    rep_akhir = profile_columns(df_bersih)
    cmp_df = compare_reports(rep_awal, rep_akhir).set_index("kolom")
    ringkasan = compare_summary(df_awal, df_bersih).set_index("metrik")

    assert int(ringkasan.loc["Jumlah baris", "selisih"]) == -1
    assert int(ringkasan.loc["Baris duplikat", "sesudah"]) == 0
    # jumlah: 1 -> 0 (-1); total: 0 -> 2 (+2) => total missing berubah +1
    assert int(cmp_df.loc["jumlah", "selisih_missing"]) == -1
    assert int(cmp_df.loc["total", "selisih_missing"]) == 2
    assert int(ringkasan.loc["Total nilai kosong", "selisih"]) == 1


def test_crosstest_keluaran_cleaner_kompatibel_pyarrow_st_dataframe() -> None:
    """Seluruh keluaran cleaner (termasuk kolom object di pandas 3) aman untuk PyArrow."""
    df = pd.DataFrame(
        {
            "campuran": pd.Series([1, 2.5, "  Halo   Dunia ", None, np.nan], dtype=object),
            "int_null": pd.array([1, 2, 50, None, 4], dtype="Int64"),
            "tgl": ["27/11/2026", "2026-11-28", "01.12.2026", "bukan", None],
        }
    )

    df1 = standardize_text(df, "campuran")
    df2, _ = convert_type(df1, "campuran", "str")
    df3 = impute(df2, "int_null", "mean")
    df4 = handle_outliers(df3, "int_null", lower=0.0, upper=10.5, action="cap")
    df5, n_gagal_tgl = convert_type(df4, "tgl", "datetime")
    assert n_gagal_tgl == 1

    # Seluruh tahap harus lolos konversi pyarrow.Table (yang dipakai st.dataframe)
    for tahap in (df1, df2, df3, df4, df5):
        tabel = pa.Table.from_pandas(tahap)
        assert tabel.num_rows == len(tahap)


# =============================================================================
# 5. EDGE CASE KONTRAK SPEC & IMMUTABILITY KETAT
# =============================================================================


def test_crosstest_dataframe_0_baris_pada_semua_fungsi_cleaner() -> None:
    """DataFrame 0 baris ditangani aman tanpa crash pada seluruh 5 fungsi cleaner."""
    df_0 = pd.DataFrame(
        {
            "num": pd.Series([], dtype="float64"),
            "txt": pd.Series([], dtype="str"),
        }
    )

    assert len(impute(df_0, "num", "mean")) == 0
    assert len(impute(df_0, "num", "median")) == 0
    assert len(impute(df_0, "txt", "mode")) == 0
    assert len(impute(df_0, "num", "drop")) == 0
    assert len(drop_duplicates(df_0)) == 0
    assert len(handle_outliers(df_0, "num", 0.0, 10.0, "remove")) == 0
    assert len(handle_outliers(df_0, "num", 0.0, 10.0, "cap")) == 0
    assert len(standardize_text(df_0, "txt")) == 0

    for target in ("int", "float", "datetime", "str"):
        df_k, n_gagal = convert_type(df_0, "txt", target)
        assert len(df_k) == 0
        assert n_gagal == 0


def test_crosstest_immutability_pada_ekstensi_dtype_dan_saat_error() -> None:
    """df asli tidak berubah baik saat sukses maupun saat fungsi cleaner melempar error."""
    df_asli = pd.DataFrame(
        {
            "int_null": pd.array([1, 2, None, 100], dtype="Int64"),
            "flag": pd.array([True, False, None, True], dtype="boolean"),
            "teks": ["  A  ", "b", None, "  A  "],
            "kat": pd.Series(["x", "y", None, "x"], dtype="category"),
        }
    )
    snapshot = df_asli.copy(deep=True)

    _ = impute(df_asli, "int_null", "mean")
    _ = impute(df_asli, "flag", "mode")
    _ = drop_duplicates(df_asli)
    _ = handle_outliers(df_asli, "int_null", 0.0, 10.5, "cap")
    _ = standardize_text(df_asli, "teks")
    _ = convert_type(df_asli, "teks", "float")

    with pytest.raises(ValueError):
        impute(df_asli, "flag", "mean")
    with pytest.raises(ValueError):
        handle_outliers(df_asli, "teks", 0.0, 10.0, "cap")
    with pytest.raises(KeyError):
        convert_type(df_asli, "tidak_ada", "int")

    pd.testing.assert_frame_equal(df_asli, snapshot)


@pytest.mark.xfail(
    strict=True,
    reason="Temuan #19: handle_outliers belum menolak kolom boolean dengan ValueError (melempar TypeError).",
)
def test_crosstest_inkonsistensi_kontrak_handle_outliers_pada_boolean_tercatat() -> None:
    """Mengunci temuan #19: handle_outliers harus menolak dtype boolean dengan ValueError."""
    df_bool = pd.DataFrame({"flag": pd.array([True, False, None], dtype="boolean")})

    # Kontrak konsisten pada impute & detect_outliers -> ValueError
    with pytest.raises(ValueError):
        impute(df_bool, "flag", "mean")
    with pytest.raises(ValueError):
        detect_outliers(df_bool, "flag")

    # Harapan sesuai SPEC.md -> ValueError (saat ini melempar TypeError dari pandas)
    with pytest.raises(ValueError):
        handle_outliers(df_bool, "flag", lower=0.2, upper=0.8, action="cap")


@pytest.mark.xfail(
    strict=True,
    reason="Temuan #19: handle_outliers belum menolak batas lower/upper bernilai NaN dengan ValueError.",
)
def test_crosstest_handle_outliers_batas_nan_harus_ditolak() -> None:
    """Mengunci temuan #19: handle_outliers dengan batas NaN harus melempar ValueError."""
    df = pd.DataFrame({"x": [1.0, 2.0, 3.0]})
    with pytest.raises(ValueError):
        handle_outliers(df, "x", lower=float("nan"), upper=float("nan"), action="cap")


# =============================================================================
# 6. UJI SKALA AC1: RANTAI 5 AKSI CLEANER PADA 50.000 BARIS
# =============================================================================


def test_crosstest_skala_50000_baris_semua_aksi_cleaner() -> None:
    """Rantai seluruh 5 aksi cleaner pada 50.000 baris selesai tanpa error."""
    rng = np.random.default_rng(42)
    n = 50_000
    jumlah = rng.integers(1, 21, size=n).astype(float)
    jumlah[:50] = 500.0
    jumlah[50:250] = np.nan
    kota = rng.choice([" JAKARTA ", "jakarta", " Bandung ", "Surabaya"], size=n)
    total = np.where(np.arange(n) % 50 == 0, "abc", "12.500,50")

    df_besar = pd.DataFrame({"kota": kota, "jumlah": jumlah, "total": total})
    df_besar.iloc[-250:] = df_besar.iloc[:250].to_numpy()
    snapshot = df_besar.copy(deep=True)

    t0 = time.perf_counter()
    df_cur = drop_duplicates(df_besar)
    df_cur = impute(df_cur, "jumlah", "median")
    _, lower, upper = detect_outliers(df_cur, "jumlah", method="iqr", threshold=1.5)
    df_cur = handle_outliers(df_cur, "jumlah", lower=lower, upper=upper, action="cap")
    df_cur = standardize_text(df_cur, "kota")
    df_cur, n_gagal = convert_type(df_cur, "total", "float")
    durasi = time.perf_counter() - t0
    print(f"Durasi 5 aksi cleaner pada 50.000 baris: {durasi:.3f} detik")

    assert len(df_cur) < n
    assert int(df_cur["jumlah"].isna().sum()) == 0
    assert df_cur["jumlah"].max() <= upper
    assert set(df_cur["kota"].unique()) == {"jakarta", "bandung", "surabaya"}
    assert n_gagal > 0
    pd.testing.assert_frame_equal(df_besar, snapshot)
