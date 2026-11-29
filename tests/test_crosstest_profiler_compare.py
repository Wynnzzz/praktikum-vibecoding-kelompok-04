"""Uji silang antarmodul untuk ``src/profiler.py`` dan ``src/compare.py`` (Issue #19).

Pengujian disusun oleh Marshaniswah (pemilik ``src/loader.py``, ``src/history.py``,
dan ``app.py``) untuk memverifikasi perilaku ``src/profiler.py`` dan
``src/compare.py`` (milik Naufal) saat diintegrasikan dengan ``load_file``,
``src/cleaner.py``, dan ``History``, beserta edge case dan uji skala 50.000 baris.
"""

from __future__ import annotations

import math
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
from src.compare import (
    KOLOM_PERBANDINGAN,
    KOLOM_RINGKASAN,
    compare_reports,
    compare_summary,
)
from src.history import History, Step
from src.loader import load_file
from src.profiler import (
    KOLOM_LAPORAN,
    count_duplicates,
    count_inf,
    detect_outliers,
    profile_columns,
)


# =============================================================================
# 1. ALUR SILANG: loader -> profiler
# =============================================================================


def test_crosstest_loader_csv_titikkoma_desimal_koma_ke_profiler(tmp_path: Path) -> None:
    """CSV pemisah ';' + decimal=',' dimuat load_file lalu diprofil & dicek outlier."""
    file_csv = tmp_path / "titikkoma.csv"
    file_csv.write_text(
        "produk;harga;jumlah\nKopi;1.234,5;3\nTeh;25,75;10\n",
        encoding="utf-8",
    )

    with file_csv.open("rb") as f:
        df = load_file(f, file_csv.name, decimal=",")

    laporan = profile_columns(df).set_index("kolom")
    assert list(profile_columns(df).columns) == KOLOM_LAPORAN
    assert laporan.loc["harga", "dtype"] == "float64"
    assert int(laporan.loc["harga", "n_missing"]) == 0
    assert float(laporan.loc["harga", "mean"]) == pytest.approx(630.125)
    assert float(laporan.loc["harga", "min"]) == pytest.approx(25.75)
    assert float(laporan.loc["harga", "max"]) == pytest.approx(1234.5)
    assert count_duplicates(df) == 0
    assert count_inf(df) == {}

    mask, lower, upper = detect_outliers(df, "harga", method="iqr", threshold=1.5)
    assert mask.tolist() == [False, False]
    assert math.isfinite(lower) and math.isfinite(upper)


def test_crosstest_loader_csv_latin1_ke_profiler_dan_duplikat(tmp_path: Path) -> None:
    """CSV ber-encoding latin-1 dengan baris duplikat dimuat lalu diprofil."""
    file_csv = tmp_path / "latin1.csv"
    file_csv.write_bytes(
        "nama,toko,nilai\n"
        "José,Café Nusantara,10\n"
        "José,Café Nusantara,10\n"
        "Ani,Warung Kopi,20\n".encode("latin-1")
    )

    with file_csv.open("rb") as f:
        df = load_file(f, file_csv.name)

    assert df.loc[0, "nama"] == "José"
    assert df.loc[0, "toko"] == "Café Nusantara"
    assert count_duplicates(df) == 1

    laporan = profile_columns(df).set_index("kolom")
    assert int(laporan.loc["nama", "n_unique"]) == 2
    assert pd.isna(laporan.loc["nama", "mean"])
    assert float(laporan.loc["nilai", "mean"]) == pytest.approx(40.0 / 3.0)


def test_crosstest_loader_excel_header_angka_ke_profiler_dan_history(
    tmp_path: Path,
) -> None:
    """Excel .xlsx dengan header angka (int 2024/2025) diprofil, dideteksi outlier, lalu di-cap."""
    file_xlsx = tmp_path / "tahunan.xlsx"
    df_sumber = pd.DataFrame({2024: [10, 20, 30, 25, 1000], 2025: [5, 6, 7, 8, 9]})
    df_sumber.to_excel(file_xlsx, index=False)

    with file_xlsx.open("rb") as f:
        df = load_file(f, file_xlsx.name)

    assert list(df.columns) == [2024, 2025]

    laporan_awal = profile_columns(df)
    # profile_columns menormalisasi nama kolom ke str untuk keamanan PyArrow/Streamlit
    assert list(laporan_awal["kolom"]) == ["2024", "2025"]
    assert pa.Table.from_pandas(laporan_awal) is not None

    # detect_outliers menerima nama kolom asli bertipe int (2024)
    mask, lower, upper = detect_outliers(df, 2024, method="iqr", threshold=1.5)
    assert lower == pytest.approx(5.0)
    assert upper == pytest.approx(45.0)
    assert mask.tolist() == [False, False, False, False, True]

    # Terapkan cap lewat History lalu bandingkan laporan awal vs sesudah
    hist = History()
    df_sesudah = hist.apply(
        df,
        Step(
            action="handle_outliers",
            column=2024,
            params={"lower": lower, "upper": upper, "action": "cap"},
        ),
    )
    cmp_df = compare_reports(laporan_awal, profile_columns(df_sesudah)).set_index("kolom")
    assert cmp_df.loc["2024", "status"] == "berubah"
    assert float(cmp_df.loc["2024", "mean_sesudah"]) == pytest.approx(26.0)
    assert cmp_df.loc["2025", "status"] == "tidak berubah"


# =============================================================================
# 2. KONSISTENSI SILANG: profiler <-> cleaner
# =============================================================================


def test_crosstest_count_duplicates_konsisten_dengan_drop_duplicates() -> None:
    """count_duplicates selalu sama dengan jumlah baris terhapus oleh drop_duplicates."""
    df = pd.DataFrame(
        {
            "kota": [" Bandung ", "bandung", "JAKARTA", None, None],
            "skor": pd.Series([10, 10, 20, pd.NA, pd.NA], dtype="Int64"),
        }
    )

    # Awalnya hanya pasangan baris (None, <NA>) yang duplikat penuh -> 1 duplikat
    assert count_duplicates(df) == 1
    assert len(df) - len(drop_duplicates(df)) == count_duplicates(df)

    # Setelah standardize_text menyamakan " Bandung " dan "bandung", duplikat naik jadi 2
    df_std = standardize_text(df, "kota", lower=True, strip=True)
    assert count_duplicates(df_std) == 2
    assert len(df_std) - len(drop_duplicates(df_std)) == count_duplicates(df_std)

    cmp_df = compare_reports(profile_columns(df), profile_columns(df_std)).set_index("kolom")
    assert int(cmp_df.loc["kota", "selisih_unique"]) == -1
    assert cmp_df.loc["kota", "status"] == "berubah"


def test_crosstest_detect_outliers_tepi_dan_handle_outliers_remove_cap() -> None:
    """Nilai tepat pada batas lower/upper bukan outlier dan tidak terhapus oleh remove."""
    # Q1=20, Q3=30, IQR=10 -> lower=5.0, upper=45.0
    df = pd.DataFrame({"harga": [5.0, 20.0, 25.0, 30.0, 45.0, 100.0]})
    mask, lower, upper = detect_outliers(df, "harga", method="iqr", threshold=1.5)

    # Verifikasi batas tepi: hitung manual data dengan titik tepat di batas
    df_tepi = pd.DataFrame({"harga": [lower, 20.0, 25.0, 30.0, upper, upper + 10.0]})
    df_rm = handle_outliers(df_tepi, "harga", lower=lower, upper=upper, action="remove")
    assert len(df_rm) == 5
    assert lower in df_rm["harga"].tolist()
    assert upper in df_rm["harga"].tolist()

    # Pada df asli, jumlah outlier mask.sum() harus sama dengan baris terhapus oleh remove
    df_asli_rm = handle_outliers(df, "harga", lower=lower, upper=upper, action="remove")
    assert len(df) - len(df_asli_rm) == int(mask.sum())

    # Pada action="cap", seluruh nilai berada dalam [lower, upper]
    df_asli_cap = handle_outliers(df, "harga", lower=lower, upper=upper, action="cap")
    assert (df_asli_cap["harga"] >= lower).all()
    assert (df_asli_cap["harga"] <= upper).all()


def test_crosstest_detect_outliers_int64_nullable_batas_pecahan() -> None:
    """Kolom Int64 nullable dengan batas IQR pecahan aman di-cap & berubah dtype ke Float64."""
    # [10, 20, 25, 31, 1000]: Q1=20, Q3=31, IQR=11 -> lower=3.5, upper=47.5
    df = pd.DataFrame({"nilai": pd.Series([10, 20, 25, 31, 1000, pd.NA], dtype="Int64")})
    mask, lower, upper = detect_outliers(df, "nilai", method="iqr", threshold=1.5)

    assert lower == pytest.approx(3.5)
    assert upper == pytest.approx(47.5)
    assert mask.tolist() == [False, False, False, False, True, False]

    df_cap = handle_outliers(df, "nilai", lower=lower, upper=upper, action="cap")
    assert str(df_cap["nilai"].dtype) == "Float64"
    assert float(df_cap.loc[4, "nilai"]) == pytest.approx(47.5)
    assert pd.isna(df_cap.loc[5, "nilai"])

    cmp_df = compare_reports(profile_columns(df), profile_columns(df_cap)).set_index("kolom")
    assert cmp_df.loc["nilai", "dtype_sebelum"] == "Int64"
    assert cmp_df.loc["nilai", "dtype_sesudah"] == "Float64"
    assert cmp_df.loc["nilai", "status"] == "berubah"


def test_crosstest_inf_di_profiler_dan_handle_outliers() -> None:
    """±inf terdeteksi oleh count_inf & detect_outliers, lalu bersih sesudah remove/cap."""
    df = pd.DataFrame({"x": [10.0, 20.0, 30.0, 40.0, np.inf, -np.inf, np.nan]})

    assert count_inf(df) == {"x": 2}
    laporan = profile_columns(df).set_index("kolom")
    # Statistik dasar tetap finite dan mengabaikan ±inf
    assert int(laporan.loc["x", "n_missing"]) == 1
    assert float(laporan.loc["x", "mean"]) == pytest.approx(25.0)

    mask, lower, upper = detect_outliers(df, "x", method="iqr", threshold=1.5)
    assert mask.tolist() == [False, False, False, False, True, True, False]
    assert lower == pytest.approx(-5.0)
    assert upper == pytest.approx(55.0)

    # remove: menghapus tepat 2 baris ±inf dan mempertahankan NaN
    df_rm = handle_outliers(df, "x", lower=lower, upper=upper, action="remove")
    assert len(df) - len(df_rm) == int(mask.sum()) == 2
    assert count_inf(df_rm) == {}
    assert int(df_rm["x"].isna().sum()) == 1

    # cap: memotong +inf ke upper dan -inf ke lower sehingga tidak ada lagi ±inf
    df_cap = handle_outliers(df, "x", lower=lower, upper=upper, action="cap")
    assert count_inf(df_cap) == {}
    assert float(df_cap.loc[4, "x"]) == pytest.approx(upper)
    assert float(df_cap.loc[5, "x"]) == pytest.approx(lower)


def test_crosstest_kolom_konstan_dan_semua_nan_zscore_iqr() -> None:
    """Kolom konstan tidak error bagi nol; kolom semua NaN/±inf mengembalikan batas NaN."""
    df = pd.DataFrame(
        {
            "konstan": [10.0, 10.0, 10.0, 10.0],
            "kosong": [np.nan, np.nan, np.nan, np.nan],
            "semua_inf": [np.inf, -np.inf, np.inf, np.nan],
        }
    )

    for metode in ("iqr", "zscore"):
        mask_k, lo_k, hi_k = detect_outliers(df, "konstan", method=metode, threshold=3.0)
        assert not mask_k.any()
        assert lo_k == pytest.approx(10.0)
        assert hi_k == pytest.approx(10.0)

        mask_n, lo_n, hi_n = detect_outliers(df, "kosong", method=metode, threshold=1.5)
        assert not mask_n.any()
        assert math.isnan(lo_n) and math.isnan(hi_n)

        mask_i, lo_i, hi_i = detect_outliers(df, "semua_inf", method=metode, threshold=1.5)
        assert mask_i.tolist() == [True, True, True, False]
        assert math.isnan(lo_i) and math.isnan(hi_i)

    # Indeks non-default dipertahankan pada mask detect_outliers
    df_idx = pd.DataFrame({"v": [1.0, 2.0, 3.0, 4.0, 100.0]}, index=["a", "b", "c", "d", "e"])
    mask_idx, _, _ = detect_outliers(df_idx, "v", method="iqr", threshold=1.5)
    assert list(mask_idx.index) == ["a", "b", "c", "d", "e"]
    assert bool(mask_idx.loc["e"]) is True


# =============================================================================
# 3. ALUR SILANG: History (5 aksi + undo) -> compare_reports & compare_summary
# =============================================================================


def test_crosstest_history_5_aksi_dan_undo_penuh_ke_compare() -> None:
    """Rangkaian 5 aksi lewat History cocok dengan hitungan manual compare; undo mengembalikan selisih 0."""
    df_awal = pd.DataFrame(
        {
            "kota": [" Jakarta ", "jakarta", "Bandung", "  bandung  ", " Jakarta ", "Surabaya"],
            "umur": [20.0, np.nan, 30.0, 40.0, 20.0, 50.0],
            "gaji": [10.0, 20.0, 25.0, 30.0, 10.0, 1000.0],
            "skor_teks": ["10", "20,5", "30", "abc", "10", "40"],
        }
    )
    laporan_awal = profile_columns(df_awal)
    hist = History()

    # 1. standardize_text pada kota
    df1 = hist.apply(df_awal, Step("standardize_text", "kota", {"lower": True, "strip": True}))
    # 2. drop_duplicates penuh (baris 0 dan baris 4 kini identik setelah kota dibersihkan)
    df2 = hist.apply(df1, Step("drop_duplicates", None, {"subset": None}))
    # 3. impute median pada umur (median dari [20, 30, 40, 50] = 35.0)
    df3 = hist.apply(df2, Step("impute", "umur", {"strategy": "median"}))
    # 4. detect_outliers + handle_outliers cap pada gaji
    _, lo_gaji, hi_gaji = detect_outliers(df3, "gaji", method="iqr", threshold=1.5)
    df4 = hist.apply(
        df3,
        Step("handle_outliers", "gaji", {"lower": lo_gaji, "upper": hi_gaji, "action": "cap"}),
    )
    # 5. convert_type float pada skor_teks ("abc" menjadi NaN -> n_missing naik +1)
    df5 = hist.apply(df4, Step("convert_type", "skor_teks", {"target": "float"}))

    # Verifikasi compare_summary terhadap hitungan manual
    ringkasan = compare_summary(df_awal, df5).set_index("metrik")
    assert list(compare_summary(df_awal, df5).columns) == KOLOM_RINGKASAN
    assert int(ringkasan.loc["Jumlah baris", "sebelum"]) == 6
    assert int(ringkasan.loc["Jumlah baris", "sesudah"]) == 5
    assert int(ringkasan.loc["Jumlah baris", "selisih"]) == -1
    assert int(ringkasan.loc["Jumlah kolom", "selisih"]) == 0
    assert int(ringkasan.loc["Baris duplikat", "sebelum"]) == 1
    assert int(ringkasan.loc["Baris duplikat", "sesudah"]) == 0
    assert int(ringkasan.loc["Baris duplikat", "selisih"]) == -1
    # Awal: 1 NaN (umur); Sesudah: 1 NaN (skor_teks "abc") -> selisih total kosong = 0
    assert int(ringkasan.loc["Total nilai kosong", "sebelum"]) == 1
    assert int(ringkasan.loc["Total nilai kosong", "sesudah"]) == 1
    assert int(ringkasan.loc["Total nilai kosong", "selisih"]) == 0

    # Verifikasi compare_reports per kolom
    laporan_akhir = profile_columns(df5)
    cmp_df = compare_reports(laporan_awal, laporan_akhir).set_index("kolom")
    assert list(compare_reports(laporan_awal, laporan_akhir).columns) == KOLOM_PERBANDINGAN
    assert (cmp_df["status"] == "berubah").all()
    assert int(cmp_df.loc["kota", "selisih_unique"]) == -2  # 5 -> 3
    assert int(cmp_df.loc["umur", "selisih_missing"]) == -1  # 1 -> 0
    assert float(cmp_df.loc["gaji", "mean_sesudah"]) < float(cmp_df.loc["gaji", "mean_sebelum"])
    assert cmp_df.loc["skor_teks", "dtype_sesudah"] == "float64"
    assert int(cmp_df.loc["skor_teks", "selisih_missing"]) == 1

    # Undo seluruh 5 langkah kembali ke kondisi awal
    df_kembali = df5
    for _ in range(5):
        df_kembali = hist.undo()

    cmp_undo = compare_reports(laporan_awal, profile_columns(df_kembali))
    ringkasan_undo = compare_summary(df_awal, df_kembali)
    assert (cmp_undo["status"] == "tidak berubah").all()
    assert (cmp_undo["selisih_missing"] == 0).all()
    assert (cmp_undo["selisih_unique"] == 0).all()
    assert (ringkasan_undo["selisih"] == 0).all()


# =============================================================================
# 4. EDGE CASE, IMMUTABILITY, & VALIDASI compare_reports / compare_summary
# =============================================================================


def test_crosstest_compare_kolom_baru_dihapus_kembar_dan_tipe_khusus() -> None:
    """Kolom baru/dihapus, nama kolom kembar, category/datetime64/boolean, dan PyArrow aman."""
    df_b = pd.DataFrame(
        {
            "flag": pd.Series([True, False, pd.NA], dtype="boolean"),
            "kat": pd.Series(["a", "b", "a"], dtype="category"),
            "tgl": pd.to_datetime(["2026-01-01", "2026-01-02", None]),
            "hapus": [1, 2, 3],
        }
    )
    df_a = pd.DataFrame(
        {
            "flag": pd.Series([True, False, True], dtype="boolean"),
            "kat": pd.Series(["a", "b", "a"], dtype="category"),
            "tgl": pd.to_datetime(["2026-01-01", "2026-01-02", None]),
            "baru": [10.0, 20.0, 30.0],
        }
    )

    rep_b = profile_columns(df_b)
    rep_a = profile_columns(df_a)
    cmp_df = compare_reports(rep_b, rep_a)
    assert pa.Table.from_pandas(cmp_df) is not None

    by_col = cmp_df.set_index("kolom")
    assert by_col.loc["flag", "status"] == "berubah"
    assert by_col.loc["kat", "status"] == "tidak berubah"
    assert by_col.loc["tgl", "status"] == "tidak berubah"
    assert by_col.loc["hapus", "status"] == "kolom dihapus"
    assert pd.isna(by_col.loc["hapus", "dtype_sesudah"])
    assert by_col.loc["baru", "status"] == "kolom baru"
    assert pd.isna(by_col.loc["baru", "dtype_sebelum"])

    # Kolom non-numerik khusus wajib ditolak detect_outliers dengan ValueError
    for col_non_num in ("flag", "kat", "tgl"):
        with pytest.raises(ValueError):
            detect_outliers(df_b, col_non_num)

    # Nama kolom kembar tidak menghasilkan produk kartesius saat compare_reports
    df_kembar_b = pd.DataFrame([[1.0, "a"], [2.0, "b"]], columns=["x", "x"])
    df_kembar_a = pd.DataFrame([[1.0, "a"], [20.0, "b"]], columns=["x", "x"])
    cmp_kembar = compare_reports(profile_columns(df_kembar_b), profile_columns(df_kembar_a))
    assert len(cmp_kembar) == 2
    assert list(cmp_kembar["status"]) == ["berubah", "tidak berubah"]


def test_crosstest_dataframe_0_baris_immutability_dan_validasi_skema() -> None:
    """DataFrame 0 baris aman, input tidak dimodifikasi, dan skema rusak ditolak ValueError."""
    df_0 = pd.DataFrame({"a": pd.Series([], dtype="float64"), "b": pd.Series([], dtype="str")})
    rep_0 = profile_columns(df_0)
    cmp_0 = compare_reports(rep_0, rep_0)
    sum_0 = compare_summary(df_0, df_0)
    assert (cmp_0["status"] == "tidak berubah").all()
    assert (sum_0["selisih"] == 0).all()

    # Immutability untuk seluruh fungsi profiler & compare
    df_asli = pd.DataFrame({"a": [1.0, np.nan, 100.0, np.inf], "b": ["x", "x", "y", "z"]})
    snapshot_df = df_asli.copy(deep=True)
    rep_asli = profile_columns(df_asli)
    snapshot_rep = rep_asli.copy(deep=True)

    _ = count_duplicates(df_asli)
    _ = count_inf(df_asli)
    _ = detect_outliers(df_asli, "a", method="iqr", threshold=1.5)
    _ = compare_reports(rep_asli, rep_asli)
    _ = compare_summary(df_asli, df_asli)

    pd.testing.assert_frame_equal(df_asli, snapshot_df)
    pd.testing.assert_frame_equal(rep_asli, snapshot_rep)

    # Validasi skema rusak ditolak dengan ValueError
    with pytest.raises(ValueError):
        compare_reports(rep_asli.drop(columns=["max"]), rep_asli)
    with pytest.raises(ValueError):
        compare_reports("bukan_dataframe", rep_asli)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        compare_summary(df_asli, None)  # type: ignore[arg-type]

    rep_neg = rep_asli.copy()
    rep_neg.loc[0, "n_missing"] = -1
    with pytest.raises(ValueError):
        compare_reports(rep_neg, rep_asli)


# =============================================================================
# 5. UJI SKALA AC1 (50.000 BARIS)
# =============================================================================


def test_crosstest_skala_50000_baris_ac1() -> None:
    """Seluruh fungsi profiler + cleaner + compare berjalan cepat (< 5 dtk) pada 50.000 baris."""
    rng = np.random.default_rng(42)
    n = 50_000
    harga = rng.normal(loc=100.0, scale=15.0, size=n)
    harga[:100] = 5000.0  # outlier ekstrem
    harga[100:250] = np.nan  # nilai kosong
    kota = rng.choice(["Jakarta", "Bandung", "Surabaya", " Bandung "], size=n)

    df_besar = pd.DataFrame({"kota": kota, "harga": harga})
    # Tambahkan 25 baris duplikat di akhir (tetap 50.000 baris dengan menimpa ekor)
    df_besar.iloc[-25:] = df_besar.iloc[:25].to_numpy()

    t0 = time.perf_counter()
    rep_awal = profile_columns(df_besar)
    n_dup_awal = count_duplicates(df_besar)
    inf_awal = count_inf(df_besar)
    mask, lower, upper = detect_outliers(df_besar, "harga", method="iqr", threshold=1.5)

    df_bersih = impute(df_besar, "harga", "median")
    df_bersih = handle_outliers(df_bersih, "harga", lower=lower, upper=upper, action="cap")
    df_bersih = drop_duplicates(df_bersih)

    rep_akhir = profile_columns(df_bersih)
    cmp_df = compare_reports(rep_awal, rep_akhir)
    ringkasan = compare_summary(df_besar, df_bersih)
    durasi = time.perf_counter() - t0

    assert n_dup_awal >= 25
    assert inf_awal == {}
    assert int(mask.sum()) >= 100
    assert int(cmp_df.set_index("kolom").loc["harga", "n_missing_sesudah"]) == 0
    assert int(ringkasan.set_index("metrik").loc["Baris duplikat", "sesudah"]) == 0
    assert durasi < 5.0
