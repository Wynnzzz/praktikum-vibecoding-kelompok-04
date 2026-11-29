"""Unit test untuk modul ``src/profiler.py`` (Issue #12: profile_columns, count_duplicates, count_inf)."""

from __future__ import annotations

import ast
import math
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pytest

from src.cleaner import handle_outliers
from src.profiler import (
    KOLOM_LAPORAN,
    count_duplicates,
    count_inf,
    detect_outliers,
    profile_columns,
)


# =============================================================================
# 1. NORMAL CASES — profile_columns
# =============================================================================


def test_profile_columns_skema_dan_hitungan_manual(df_kotor_kecil: pd.DataFrame) -> None:
    laporan = profile_columns(df_kotor_kecil)

    assert list(laporan.columns) == KOLOM_LAPORAN
    assert len(laporan) == len(df_kotor_kecil.columns)
    assert list(laporan.index) == list(range(len(df_kotor_kecil.columns)))

    by_col = laporan.set_index("kolom")

    # umur: 2 NaN dari 10 -> 20%, mean=37.5, median=37.5, std=sqrt(150), min=20, max=55
    umur = by_col.loc["umur"]
    assert int(umur["n_missing"]) == 2
    assert float(umur["pct_missing"]) == pytest.approx(20.0)
    assert int(umur["n_unique"]) == 8
    assert float(umur["mean"]) == pytest.approx(37.5)
    assert float(umur["median"]) == pytest.approx(37.5)
    assert float(umur["std"]) == pytest.approx(math.sqrt(150))
    assert float(umur["min"]) == pytest.approx(20.0)
    assert float(umur["max"]) == pytest.approx(55.0)

    # kota: teks non-numerik -> 5 statistik NaN
    kota = by_col.loc["kota"]
    assert int(kota["n_missing"]) == 2
    assert float(kota["pct_missing"]) == pytest.approx(20.0)
    assert int(kota["n_unique"]) == 6
    for stat in ("mean", "median", "std", "min", "max"):
        assert pd.isna(kota[stat])

    # gaji: mean=10.4, median=6.0, min=5.0, max=50.0
    gaji = by_col.loc["gaji"]
    assert int(gaji["n_missing"]) == 0
    assert float(gaji["mean"]) == pytest.approx(10.4)
    assert float(gaji["median"]) == pytest.approx(6.0)
    assert float(gaji["min"]) == pytest.approx(5.0)
    assert float(gaji["max"]) == pytest.approx(50.0)

    # aktif (bool): diperlakukan non-numerik -> 5 statistik NaN
    aktif = by_col.loc["aktif"]
    assert int(aktif["n_unique"]) == 2
    for stat in ("mean", "median", "std", "min", "max"):
        assert pd.isna(aktif[stat])


# =============================================================================
# 2. EDGE CASES — profile_columns
# =============================================================================


def test_profile_columns_semua_nan(df_semua_nan: pd.DataFrame) -> None:
    laporan = profile_columns(df_semua_nan)
    baris = laporan.iloc[0]
    assert int(baris["n_missing"]) == 4
    assert float(baris["pct_missing"]) == pytest.approx(100.0)
    assert int(baris["n_unique"]) == 0
    for stat in ("mean", "median", "std", "min", "max"):
        assert pd.isna(baris[stat])


def test_profile_columns_konstan(df_konstan: pd.DataFrame) -> None:
    laporan = profile_columns(df_konstan)
    baris = laporan.iloc[0]
    assert float(baris["mean"]) == pytest.approx(10.0)
    assert float(baris["median"]) == pytest.approx(10.0)
    assert float(baris["std"]) == pytest.approx(0.0)
    assert float(baris["min"]) == pytest.approx(10.0)
    assert float(baris["max"]) == pytest.approx(10.0)


def test_profile_columns_campuran_dan_nullable_int(df_campuran: pd.DataFrame) -> None:
    laporan = profile_columns(df_campuran).set_index("kolom")

    # teks & datetime -> statistik NaN
    for col in ("teks_campur", "tanggal"):
        for stat in ("mean", "median", "std", "min", "max"):
            assert pd.isna(laporan.loc[col, stat])

    # Int64 nullable dengan <NA> tetap dihitung sebagai numerik
    angka = laporan.loc["angka_nullable"]
    assert int(angka["n_missing"]) == 1
    assert float(angka["pct_missing"]) == pytest.approx(25.0)
    assert float(angka["mean"]) == pytest.approx(20.0)
    assert float(angka["median"]) == pytest.approx(20.0)
    assert float(angka["std"]) == pytest.approx(10.0)
    assert float(angka["min"]) == pytest.approx(10.0)
    assert float(angka["max"]) == pytest.approx(30.0)


def test_profile_columns_nullable_int_semua_na_dan_satu_nilai() -> None:
    # Mengunci bug pandas 3: Int64 all-<NA> dan 1-nilai menghasilkan pd.NA pada mean/std
    df = pd.DataFrame(
        {
            "semua_na": pd.Series([pd.NA, pd.NA], dtype="Int64"),
            "satu_nilai": pd.Series([42, pd.NA], dtype="Int64"),
            "bool_nullable": pd.Series([True, pd.NA, False], dtype="boolean"),
            "kompleks": pd.Series([1 + 2j, 3 + 4j]),
        }
    )
    laporan = profile_columns(df).set_index("kolom")

    for stat in ("mean", "median", "std", "min", "max"):
        assert pd.isna(laporan.loc["semua_na", stat])
        assert pd.isna(laporan.loc["bool_nullable", stat])
        assert pd.isna(laporan.loc["kompleks", stat])

    assert float(laporan.loc["satu_nilai", "mean"]) == pytest.approx(42.0)
    assert pd.isna(laporan.loc["satu_nilai", "std"])


def test_profile_columns_nol_baris() -> None:
    df = pd.DataFrame({"a": pd.Series(dtype="float64"), "b": pd.Series(dtype="str")})
    laporan = profile_columns(df)
    assert len(laporan) == 2
    assert (laporan["n_missing"] == 0).all()
    assert (laporan["pct_missing"] == 0.0).all()
    assert (laporan["n_unique"] == 0).all()
    assert laporan["mean"].dtype == np.float64
    assert laporan["mean"].isna().all()


def test_profile_columns_inf_diabaikan_di_statistik_tanpa_warning() -> None:
    df = pd.DataFrame(
        {
            "campur_inf": [1.0, 2.0, 3.0, np.inf, -np.inf],
            "semua_inf": [np.inf, -np.inf, np.inf, -np.inf, np.inf],
        }
    )
    with warnings.catch_warnings(record=True) as rekaman:
        warnings.simplefilter("always")
        laporan = profile_columns(df).set_index("kolom")

    runtime_warnings = [w for w in rekaman if issubclass(w.category, RuntimeWarning)]
    assert runtime_warnings == []

    # inf bukan missing
    assert int(laporan.loc["campur_inf", "n_missing"]) == 0
    assert float(laporan.loc["campur_inf", "mean"]) == pytest.approx(2.0)
    assert float(laporan.loc["campur_inf", "median"]) == pytest.approx(2.0)
    assert float(laporan.loc["campur_inf", "std"]) == pytest.approx(1.0)
    assert float(laporan.loc["campur_inf", "min"]) == pytest.approx(1.0)
    assert float(laporan.loc["campur_inf", "max"]) == pytest.approx(3.0)

    # semua inf -> statistik NaN, n_missing tetap 0
    assert int(laporan.loc["semua_inf", "n_missing"]) == 0
    for stat in ("mean", "median", "std", "min", "max"):
        assert pd.isna(laporan.loc["semua_inf", stat])


def test_profile_columns_nama_kolom_duplikat_dan_header_campuran_pyarrow() -> None:
    df_dup_col = pd.DataFrame([[1, 10.0], [2, 20.0]], columns=["x", "x"])
    laporan_dup = profile_columns(df_dup_col)
    assert len(laporan_dup) == 2
    assert list(laporan_dup["mean"]) == pytest.approx([1.5, 15.0])

    # Header campuran int + str (umum pada Excel) harus aman untuk PyArrow / st.dataframe
    df_excel = pd.DataFrame({2025: [10, 20], "nama": ["Ani", "Budi"]})
    laporan_excel = profile_columns(df_excel)
    assert list(laporan_excel["kolom"]) == ["2025", "nama"]
    pa_table = pa.Table.from_pandas(laporan_excel)
    assert pa_table.num_rows == 2


def test_profile_columns_sel_unhashable_dan_semua_teks_dtype_konsisten() -> None:
    df = pd.DataFrame(
        {
            "teks": ["a", "b", "a"],
            "objek": [{"k": 1}, {"k": 1}, {"k": 2}],
        }
    )
    laporan = profile_columns(df)
    assert int(laporan.loc[1, "n_unique"]) == 2
    for stat in ("mean", "median", "std", "min", "max"):
        assert laporan[stat].dtype == np.float64


def test_profile_columns_overflow_finite_ekstrem_tanpa_warning() -> None:
    df = pd.DataFrame({"ekstrem": [1e308, -1e308]})
    with warnings.catch_warnings(record=True) as rekaman:
        warnings.simplefilter("always")
        laporan = profile_columns(df)

    runtime_warnings = [w for w in rekaman if issubclass(w.category, RuntimeWarning)]
    assert runtime_warnings == []
    assert float(laporan.loc[0, "mean"]) == pytest.approx(0.0)
    assert pd.isna(laporan.loc[0, "std"])


def test_unhashable_kanonik_bedakan_tipe_dan_abaikan_urutan_key() -> None:
    df_dict = pd.DataFrame({"x": [{"a": 1, "b": 2}, {"b": 2, "a": 1}]})
    assert int(profile_columns(df_dict).loc[0, "n_unique"]) == 1
    assert count_duplicates(df_dict) == 1

    # 1 (int) dan "1" (str) tidak boleh dianggap sama pada fallback unhashable
    df_set = pd.DataFrame({"x": [{1, 2}, {2, 1}], "y": [1, "1"]})
    assert count_duplicates(df_set) == 0


# =============================================================================
# 3. NORMAL & EDGE CASES — count_duplicates & count_inf
# =============================================================================


def test_count_duplicates_normal_dan_edge(df_duplikat_kecil: pd.DataFrame) -> None:
    assert count_duplicates(df_duplikat_kecil) == 3

    df_unik = pd.DataFrame({"a": [1, 2, 3], "b": ["x", "y", "z"]})
    assert count_duplicates(df_unik) == 0

    df_kosong = pd.DataFrame({"a": pd.Series(dtype="int64")})
    assert count_duplicates(df_kosong) == 0

    df_tanpa_kolom = pd.DataFrame()
    assert count_duplicates(df_tanpa_kolom) == 0

    df_dict = pd.DataFrame({"x": [{"a": 1}, {"a": 1}, {"a": 2}]})
    assert count_duplicates(df_dict) == 1


def test_count_inf_normal_dan_edge(df_kotor_kecil: pd.DataFrame) -> None:
    assert count_inf(df_kotor_kecil) == {}

    df = pd.DataFrame(
        {
            "bersih": [1.0, 2.0, np.nan],
            "ada_inf": [1.0, np.inf, -np.inf],
            "teks": ["inf", "a", "b"],
            "aktif": [True, False, True],
        }
    )
    assert count_inf(df) == {"ada_inf": 2}


# =============================================================================
# 4. FAILED / ERROR CASES
# =============================================================================


@pytest.mark.parametrize("bukan_df", [None, [1, 2, 3], {"a": [1]}, pd.Series([1, 2])])
def test_error_bukan_dataframe(bukan_df: object) -> None:
    with pytest.raises(ValueError):
        profile_columns(bukan_df)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        count_duplicates(bukan_df)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        count_inf(bukan_df)  # type: ignore[arg-type]


def test_profile_columns_tanpa_kolom_memicu_valueerror() -> None:
    with pytest.raises(ValueError, match="kolom"):
        profile_columns(pd.DataFrame())


# =============================================================================
# 5. KEMURNIAN INPUT, BATASAN ARSITEKTUR, & PERFORMA 50.000 BARIS
# =============================================================================


def test_input_tidak_berubah(df_kotor_kecil: pd.DataFrame) -> None:
    salinan = df_kotor_kecil.copy(deep=True)
    _ = profile_columns(df_kotor_kecil)
    _ = count_duplicates(df_kotor_kecil)
    _ = count_inf(df_kotor_kecil)
    pd.testing.assert_frame_equal(df_kotor_kecil, salinan)


def test_profiler_tidak_mengimpor_streamlit() -> None:
    profiler_path = Path(__file__).resolve().parent.parent / "src" / "profiler.py"
    tree = ast.parse(profiler_path.read_text(encoding="utf-8"))
    imports: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.add(node.module.split(".")[0])
    assert "streamlit" not in imports


def test_performa_smoke_50000_baris() -> None:
    rng = np.random.default_rng(42)
    n = 50_000
    df_besar = pd.DataFrame(
        {
            "angka1": rng.normal(100, 15, size=n),
            "angka2": rng.integers(0, 1000, size=n),
            "kota": rng.choice(["Jakarta", "Bandung", "Surabaya", None], size=n),
        }
    )
    mulai = time.perf_counter()
    laporan = profile_columns(df_besar)
    dup = count_duplicates(df_besar)
    durasi = time.perf_counter() - mulai

    assert len(laporan) == 3
    assert isinstance(dup, int)
    assert durasi < 5.0


# =============================================================================
# 6. ISSUE #13 — detect_outliers (NORMAL, EDGE, ERROR, & INTEGRASI CLEANER)
# =============================================================================


def test_detect_outliers_iqr_normal(
    df_outlier_kecil: pd.DataFrame, df_outlier_zscore: pd.DataFrame
) -> None:
    mask1, lo1, hi1 = detect_outliers(df_outlier_kecil, "nilai", method="iqr", threshold=1.5)
    assert isinstance(mask1, pd.Series)
    assert mask1.dtype == bool
    assert lo1 == pytest.approx(-3.5)
    assert hi1 == pytest.approx(14.5)
    assert int(mask1.sum()) == 1
    assert bool(mask1.iloc[9]) is True

    mask2, lo2, hi2 = detect_outliers(df_outlier_zscore, "nilai", method="iqr", threshold=1.5)
    assert lo2 == pytest.approx(-8.5)
    assert hi2 == pytest.approx(29.5)
    assert int(mask2.sum()) == 1
    assert bool(mask2.iloc[19]) is True


def test_detect_outliers_zscore_normal_dan_batas_n10(
    df_outlier_kecil: pd.DataFrame, df_outlier_zscore: pd.DataFrame
) -> None:
    # Batas matematis: n=10 tidak mungkin punya |z| > 3.0
    mask10, _, _ = detect_outliers(df_outlier_kecil, "nilai", method="zscore", threshold=3.0)
    assert int(mask10.sum()) == 0

    # n=20 mendeteksi tepat 1 outlier (nilai 100.0 pada indeks 19)
    mask20, lo20, hi20 = detect_outliers(df_outlier_zscore, "nilai", method="zscore", threshold=3.0)
    assert lo20 == pytest.approx(-48.07, abs=0.01)
    assert hi20 == pytest.approx(77.07, abs=0.01)
    assert int(mask20.sum()) == 1
    assert bool(mask20.iloc[19]) is True


def test_detect_outliers_threshold_dan_batas_inklusif() -> None:
    # Threshold lebih longgar mengubah deteksi
    df = pd.DataFrame({"x": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 20.0]})
    mask_ketat, _, _ = detect_outliers(df, "x", method="iqr", threshold=1.5)
    mask_longgar, _, _ = detect_outliers(df, "x", method="iqr", threshold=3.0)
    assert int(mask_ketat.sum()) == 1
    assert int(mask_longgar.sum()) == 0

    # Nilai tepat di batas tidak dianggap outlier (inklusif)
    # Q1=2, Q3=4 -> IQR=2, threshold=1.0 -> lower=0, upper=6
    df_batas = pd.DataFrame({"x": [0.0, 2.0, 3.0, 4.0, 6.0]})
    mask_b, lo_b, hi_b = detect_outliers(df_batas, "x", method="iqr", threshold=1.0)
    assert lo_b == pytest.approx(0.0)
    assert hi_b == pytest.approx(6.0)
    assert int(mask_b.sum()) == 0


@pytest.mark.parametrize("method", ["iqr", "zscore"])
def test_detect_outliers_konstan_semua_nan_dan_nol_baris(
    df_konstan: pd.DataFrame, df_semua_nan: pd.DataFrame, method: str
) -> None:
    mask_k, lo_k, hi_k = detect_outliers(df_konstan, "nilai", method=method)
    assert int(mask_k.sum()) == 0
    assert lo_k == pytest.approx(10.0)
    assert hi_k == pytest.approx(10.0)

    mask_nan, lo_nan, hi_nan = detect_outliers(df_semua_nan, "kosong", method=method)
    assert int(mask_nan.sum()) == 0
    assert math.isnan(lo_nan) and math.isnan(hi_nan)

    df_kosong = pd.DataFrame({"x": pd.Series(dtype="float64")})
    mask_0, lo_0, hi_0 = detect_outliers(df_kosong, "x", method=method)
    assert len(mask_0) == 0
    assert math.isnan(lo_0) and math.isnan(hi_0)


def test_detect_outliers_indeks_non_default_nan_dan_nullable_int() -> None:
    df = pd.DataFrame(
        {"x": pd.array([1, 2, pd.NA, 4, 5, 6, 7, 8, 9, 100], dtype="Int64")},
        index=[10, 20, 30, 40, 50, 60, 70, 80, 90, 100],
    )
    mask, _, _ = detect_outliers(df, "x", method="iqr", threshold=1.5)
    assert list(mask.index) == list(df.index)
    assert bool(mask.loc[30]) is False  # posisi <NA> bukan outlier
    assert bool(mask.loc[100]) is True  # nilai 100 adalah outlier


@pytest.mark.parametrize("method", ["iqr", "zscore"])
def test_detect_outliers_inf_ditandai_outlier_batas_tanpa_inf(method: str) -> None:
    # Batas dihitung tanpa inf, tetapi +inf dan -inf tetap ditandai True
    df_base = pd.DataFrame({"x": [float(i) for i in range(1, 20)]})
    df_with_inf = pd.DataFrame(
        {"x": [float(i) for i in range(1, 20)] + [np.inf, -np.inf, np.nan]}
    )
    _, lo_base, hi_base = detect_outliers(df_base, "x", method=method, threshold=3.0)
    mask_inf, lo_inf, hi_inf = detect_outliers(df_with_inf, "x", method=method, threshold=3.0)

    assert lo_inf == pytest.approx(lo_base)
    assert hi_inf == pytest.approx(hi_base)
    assert bool(mask_inf.iloc[19]) is True   # +inf -> outlier
    assert bool(mask_inf.iloc[20]) is True   # -inf -> outlier
    assert bool(mask_inf.iloc[21]) is False  # NaN -> bukan outlier

    # 1 nilai finite + inf -> batas (10.0, 10.0), inf tetap True
    df_satu = pd.DataFrame({"x": [10.0, np.inf]})
    mask_s, lo_s, hi_s = detect_outliers(df_satu, "x", method=method)
    assert lo_s == pytest.approx(10.0) and hi_s == pytest.approx(10.0)
    assert list(mask_s) == [False, True]

    # Semua nilai inf -> batas (nan, nan), semua inf tetap True
    df_all_inf = pd.DataFrame({"x": [np.inf, -np.inf]})
    mask_a, lo_a, hi_a = detect_outliers(df_all_inf, "x", method=method)
    assert math.isnan(lo_a) and math.isnan(hi_a)
    assert list(mask_a) == [True, True]


def test_detect_outliers_overflow_ekstrem_tanpa_warning() -> None:
    df = pd.DataFrame({"x": [1e308, -1e308, 0.0]})
    with warnings.catch_warnings(record=True) as rekaman:
        warnings.simplefilter("always")
        mask, lo, hi = detect_outliers(df, "x", method="zscore", threshold=3.0)

    runtime_warnings = [w for w in rekaman if issubclass(w.category, RuntimeWarning)]
    assert runtime_warnings == []
    assert int(mask.sum()) == 0
    assert math.isnan(lo) and math.isnan(hi)


def test_detect_outliers_error_validasi(df_kotor_kecil: pd.DataFrame) -> None:
    with pytest.raises(ValueError):
        detect_outliers("bukan_df", "x")  # type: ignore[arg-type]

    with pytest.raises(KeyError):
        detect_outliers(df_kotor_kecil, "kolom_tidak_ada")

    with pytest.raises(ValueError):
        detect_outliers(df_kotor_kecil, "umur", method="mad")

    for bad_thr in (0, -1.5, True, False, float("nan"), float("inf"), "1.5"):
        with pytest.raises(ValueError):
            detect_outliers(df_kotor_kecil, "umur", method="iqr", threshold=bad_thr)  # type: ignore[arg-type]

    # Kolom non-numerik: teks & bool
    with pytest.raises(ValueError):
        detect_outliers(df_kotor_kecil, "kota")
    with pytest.raises(ValueError):
        detect_outliers(df_kotor_kecil, "aktif")

    # Kolom datetime, boolean nullable, complex
    df_extra = pd.DataFrame(
        {
            "tgl": pd.to_datetime(["2026-01-01", "2026-01-02"]),
            "b_null": pd.Series([True, pd.NA], dtype="boolean"),
            "kompleks": [1 + 2j, 3 + 4j],
        }
    )
    for col in ("tgl", "b_null", "kompleks"):
        with pytest.raises(ValueError):
            detect_outliers(df_extra, col)

    # Nama kolom kembar
    df_dup_col = pd.DataFrame([[1.0, 2.0], [3.0, 4.0]], columns=["x", "x"])
    with pytest.raises(ValueError, match="duplikat"):
        detect_outliers(df_dup_col, "x")


def test_detect_outliers_input_tidak_berubah_dan_kompatibel_cleaner(
    df_outlier_zscore: pd.DataFrame,
) -> None:
    salinan = df_outlier_zscore.copy(deep=True)
    mask, lower, upper = detect_outliers(df_outlier_zscore, "nilai", method="iqr", threshold=1.5)
    pd.testing.assert_frame_equal(df_outlier_zscore, salinan)

    # Kompatibel dengan cleaner.handle_outliers (cap & remove)
    capped = handle_outliers(df_outlier_zscore, "nilai", lower, upper, action="cap")
    assert float(capped["nilai"].max()) <= upper
    assert float(capped["nilai"].min()) >= lower

    removed = handle_outliers(df_outlier_zscore, "nilai", lower, upper, action="remove")
    assert len(removed) == len(df_outlier_zscore) - int(mask.sum())
