"""Unit test untuk modul ``src/compare.py`` (Issue #14: compare_reports & compare_summary)."""

from __future__ import annotations

import ast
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
from src.profiler import profile_columns


# =============================================================================
# 1. NORMAL CASES — compare_reports dengan seluruh aksi pembersihan nyata
# =============================================================================


def test_compare_reports_tanpa_perubahan(df_kotor_kecil: pd.DataFrame) -> None:
    laporan = profile_columns(df_kotor_kecil)
    hasil = compare_reports(laporan, laporan.copy())

    assert list(hasil.columns) == KOLOM_PERBANDINGAN
    assert len(hasil) == len(df_kotor_kecil.columns)
    assert (hasil["selisih_missing"] == 0).all()
    assert (hasil["selisih_pct_missing"] == 0.0).all()
    assert (hasil["selisih_unique"] == 0).all()
    assert (hasil["status"] == "tidak berubah").all()


def test_compare_reports_setelah_impute(df_kotor_kecil: pd.DataFrame) -> None:
    sebelum = profile_columns(df_kotor_kecil)
    df_bersih = impute(df_kotor_kecil, "umur", "median")
    sesudah = profile_columns(df_bersih)

    hasil = compare_reports(sebelum, sesudah).set_index("kolom")
    umur = hasil.loc["umur"]
    assert int(umur["n_missing_sebelum"]) == 2
    assert int(umur["n_missing_sesudah"]) == 0
    assert int(umur["selisih_missing"]) == -2
    assert float(umur["selisih_pct_missing"]) == pytest.approx(-20.0)
    assert umur["status"] == "berubah"

    # Kolom lain yang tidak disentuh harus tetap "tidak berubah"
    assert hasil.loc["kota", "status"] == "tidak berubah"
    assert hasil.loc["gaji", "status"] == "tidak berubah"


def test_compare_reports_setelah_standardize_text_dan_convert_type() -> None:
    df = pd.DataFrame(
        {
            "kota": [" JAKARTA ", "jakarta", "Bandung", "  bandung  "],
            "angka": ["12", "1.234,5", "abc", "50"],
        }
    )
    sebelum = profile_columns(df)
    df_step1 = standardize_text(df, "kota")
    df_step2, n_gagal = convert_type(df_step1, "angka", "float")
    assert n_gagal == 1
    sesudah = profile_columns(df_step2)

    hasil = compare_reports(sebelum, sesudah).set_index("kolom")

    # standardize_text: missing tetap 0, tapi n_unique turun dari 4 -> 2 -> status "berubah"
    assert int(hasil.loc["kota", "selisih_missing"]) == 0
    assert int(hasil.loc["kota", "selisih_unique"]) == -2
    assert hasil.loc["kota", "status"] == "berubah"

    # convert_type: dtype berubah str -> float64, missing naik +1 (karena "abc" gagal), status objektif "berubah"
    assert hasil.loc["angka", "dtype_sebelum"] != hasil.loc["angka", "dtype_sesudah"]
    assert int(hasil.loc["angka", "selisih_missing"]) == 1
    assert hasil.loc["angka", "status"] == "berubah"


def test_compare_reports_setelah_handle_outliers_cap(
    df_kotor_kecil: pd.DataFrame,
) -> None:
    sebelum = profile_columns(df_kotor_kecil)
    df_cap = handle_outliers(df_kotor_kecil, "gaji", lower=4.0, upper=8.0, action="cap")
    sesudah = profile_columns(df_cap)

    hasil = compare_reports(sebelum, sesudah).set_index("kolom")
    gaji = hasil.loc["gaji"]
    assert int(gaji["selisih_missing"]) == 0
    assert float(gaji["mean_sebelum"]) == pytest.approx(10.4)
    assert float(gaji["mean_sesudah"]) < float(gaji["mean_sebelum"])
    assert float(gaji["selisih_mean"]) < 0
    assert gaji["status"] == "berubah"


# =============================================================================
# 2. EDGE CASES — kolom baru/dihapus, nama kolom kembar, 0 baris, PyArrow
# =============================================================================


def test_compare_reports_kolom_baru_dan_dihapus_serta_pyarrow() -> None:
    df_b = pd.DataFrame({"a": [1.0, np.nan], "hapus": ["x", "y"]})
    df_a = pd.DataFrame({"a": [1.0, 2.0], "baru": [10, 20]})

    hasil = compare_reports(profile_columns(df_b), profile_columns(df_a))
    assert list(hasil["kolom"]) == ["a", "hapus", "baru"]

    by_col = hasil.set_index("kolom")
    assert by_col.loc["a", "status"] == "berubah"
    assert by_col.loc["hapus", "status"] == "kolom dihapus"
    assert pd.isna(by_col.loc["hapus", "n_missing_sesudah"])
    assert by_col.loc["baru", "status"] == "kolom baru"
    assert pd.isna(by_col.loc["baru", "n_missing_sebelum"])

    # Pastikan hasil outer-join (termasuk Int64 & str dengan <NA>) lolos PyArrow / st.dataframe
    tbl = pa.Table.from_pandas(hasil)
    assert tbl.num_rows == 3


def test_compare_reports_nama_kolom_kembar_tidak_cartesian() -> None:
    df_b = pd.DataFrame([[1.0, np.nan], [2.0, 4.0]], columns=["x", "x"])
    df_a = pd.DataFrame([[1.0, 3.0], [2.0, 4.0]], columns=["x", "x"])

    hasil = compare_reports(profile_columns(df_b), profile_columns(df_a))
    # Harus 2 baris (1-ke-1), bukan 4 baris produk Kartesius
    assert len(hasil) == 2
    assert list(hasil["status"]) == ["tidak berubah", "berubah"]
    assert int(hasil.loc[1, "selisih_missing"]) == -1


def test_compare_reports_laporan_kosong_nol_baris() -> None:
    kosong = pd.DataFrame(columns=profile_columns(pd.DataFrame({"a": [1]})).columns)
    hasil = compare_reports(kosong, kosong)
    assert list(hasil.columns) == KOLOM_PERBANDINGAN
    assert len(hasil) == 0


def test_compare_reports_hanya_std_berubah_dan_urutan_kolom_ditukar() -> None:
    # mean, n_missing, n_unique sama, hanya sebaran (std/min/max) berubah
    rep_b = profile_columns(pd.DataFrame({"x": [1.0, 5.0, 9.0], "y": [10, 20, 30]}))
    rep_a = profile_columns(pd.DataFrame({"y": [10, 20, 30], "x": [3.0, 5.0, 7.0]}))
    rep_b.index = [10, 20]
    rep_a.index = [99, 88]

    hasil = compare_reports(rep_b, rep_a)
    assert list(hasil["kolom"]) == ["x", "y"]
    assert list(hasil.index) == [0, 1]
    assert hasil.loc[0, "status"] == "berubah"
    assert float(hasil.loc[0, "selisih_mean"]) == pytest.approx(0.0)
    assert hasil.loc[1, "status"] == "tidak berubah"


def test_compare_reports_efek_drop_baris_pada_pct_missing_kolom_lain(
    df_kotor_kecil: pd.DataFrame,
) -> None:
    # Menghapus 2 baris kosong di 'umur' mengubah total baris 10 -> 8,
    # sehingga 'kota' (2 kosong) naik dari 20.0% menjadi 25.0% meski selisih_missing == 0.
    sebelum = profile_columns(df_kotor_kecil)
    df_drop = impute(df_kotor_kecil, "umur", "drop")
    sesudah = profile_columns(df_drop)

    hasil = compare_reports(sebelum, sesudah).set_index("kolom")
    kota = hasil.loc["kota"]
    assert int(kota["selisih_missing"]) == 0
    assert float(kota["pct_missing_sebelum"]) == pytest.approx(20.0)
    assert float(kota["pct_missing_sesudah"]) == pytest.approx(25.0)
    assert float(kota["selisih_pct_missing"]) == pytest.approx(5.0)
    assert kota["status"] == "berubah"


def test_compare_reports_overflow_selisih_mean_jadi_nan() -> None:
    rep_lo = profile_columns(pd.DataFrame({"a": [-1e308]}))
    rep_hi = profile_columns(pd.DataFrame({"a": [1e308]}))
    hasil = compare_reports(rep_lo, rep_hi)
    assert pd.isna(hasil.loc[0, "selisih_mean"])
    assert hasil.loc[0, "status"] == "berubah"


# =============================================================================
# 3. NORMAL & EDGE CASES — compare_summary
# =============================================================================


def test_compare_summary_setelah_drop_duplicates_dan_impute(
    df_duplikat_kecil: pd.DataFrame,
) -> None:
    df_dedup = drop_duplicates(df_duplikat_kecil)
    df_clean = impute(df_dedup, "skor", "median")

    ringkasan = compare_summary(df_duplikat_kecil, df_clean)
    assert list(ringkasan.columns) == KOLOM_RINGKASAN

    by_m = ringkasan.set_index("metrik")
    assert int(by_m.loc["Jumlah baris", "sebelum"]) == 8
    assert int(by_m.loc["Jumlah baris", "sesudah"]) == 5
    assert int(by_m.loc["Jumlah baris", "selisih"]) == -3

    assert int(by_m.loc["Baris duplikat", "sebelum"]) == 3
    assert int(by_m.loc["Baris duplikat", "sesudah"]) == 0
    assert int(by_m.loc["Baris duplikat", "selisih"]) == -3

    assert int(by_m.loc["Total nilai kosong", "selisih"]) < 0
    assert pa.Table.from_pandas(ringkasan).num_rows == 4


def test_compare_summary_semua_baris_terhapus_nol_baris(
    df_semua_nan: pd.DataFrame,
) -> None:
    df_kosong = impute(df_semua_nan, "kosong", "drop")
    ringkasan = compare_summary(df_semua_nan, df_kosong).set_index("metrik")
    assert int(ringkasan.loc["Jumlah baris", "sebelum"]) == 4
    assert int(ringkasan.loc["Jumlah baris", "sesudah"]) == 0
    assert int(ringkasan.loc["Jumlah baris", "selisih"]) == -4
    assert int(ringkasan.loc["Total nilai kosong", "sesudah"]) == 0

    ringkasan_0 = compare_summary(df_kosong, df_kosong).set_index("metrik")
    assert (ringkasan_0["selisih"] == 0).all()


# =============================================================================
# 4. FAILED / ERROR CASES
# =============================================================================


@pytest.mark.parametrize("bukan_df", [None, [1, 2], {"kolom": ["a"]}])
def test_compare_error_bukan_dataframe(
    bukan_df: object, df_kotor_kecil: pd.DataFrame
) -> None:
    laporan = profile_columns(df_kotor_kecil)
    with pytest.raises(ValueError):
        compare_reports(bukan_df, laporan)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        compare_reports(laporan, bukan_df)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        compare_summary(bukan_df, df_kotor_kecil)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        compare_summary(df_kotor_kecil, bukan_df)  # type: ignore[arg-type]


def test_compare_reports_skema_tidak_sesuai_memicu_valueerror(
    df_kotor_kecil: pd.DataFrame,
) -> None:
    laporan = profile_columns(df_kotor_kecil)

    # Mengirim DataFrame mentah (bukan keluaran profile_columns) harus gagal
    with pytest.raises(ValueError, match="profile_columns"):
        compare_reports(df_kotor_kecil, laporan)

    # Kolom wajib hilang
    kurang_kolom = laporan.drop(columns=["pct_missing"])
    with pytest.raises(ValueError, match="pct_missing"):
        compare_reports(laporan, kurang_kolom)

    # Kolom metrik bertipe bukan numerik
    rusak = laporan.copy()
    rusak["n_missing"] = ["dua"] * len(rusak)
    with pytest.raises(ValueError, match="numerik"):
        compare_reports(rusak, laporan)

    # Nama kolom skema laporan duplikat
    dup_skema = pd.concat([laporan, pd.DataFrame({"kolom": ["z"] * len(laporan)})], axis=1)
    with pytest.raises(ValueError, match="duplikat"):
        compare_reports(dup_skema, laporan)

    # Nilai None pada kolom 'kolom'
    kolom_kosong = laporan.copy()
    kolom_kosong.loc[0, "kolom"] = None
    with pytest.raises(ValueError, match="kosong"):
        compare_reports(kolom_kosong, laporan)

    # n_missing berisi inf, negatif, pecahan, atau NaN -> wajib ValueError (bukan OverflowError)
    for bad_val in (np.inf, -1.0, 1.5, np.nan):
        bad_rep = laporan.copy()
        bad_rep["n_missing"] = bad_rep["n_missing"].astype("float64")
        bad_rep.loc[0, "n_missing"] = bad_val
        with pytest.raises(ValueError, match="bilangan bulat"):
            compare_reports(bad_rep, laporan)


# =============================================================================
# 5. KEMURNIAN INPUT & BATASAN ARSITEKTUR
# =============================================================================


def test_compare_input_tidak_berubah(df_kotor_kecil: pd.DataFrame) -> None:
    rep_b = profile_columns(df_kotor_kecil)
    rep_a = profile_columns(impute(df_kotor_kecil, "umur", "mean"))
    salin_b, salin_a = rep_b.copy(deep=True), rep_a.copy(deep=True)
    salin_df = df_kotor_kecil.copy(deep=True)

    _ = compare_reports(rep_b, rep_a)
    _ = compare_summary(df_kotor_kecil, df_kotor_kecil)

    pd.testing.assert_frame_equal(rep_b, salin_b)
    pd.testing.assert_frame_equal(rep_a, salin_a)
    pd.testing.assert_frame_equal(df_kotor_kecil, salin_df)


def test_compare_tidak_mengimpor_streamlit() -> None:
    compare_path = Path(__file__).resolve().parent.parent / "src" / "compare.py"
    tree = ast.parse(compare_path.read_text(encoding="utf-8"))
    imports: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.add(node.module.split(".")[0])
    assert "streamlit" not in imports
