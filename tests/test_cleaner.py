import numpy as np
import pandas as pd
import pytest

from src.cleaner import drop_duplicates, handle_outliers, impute, standardize_text, convert_type


@pytest.fixture
def df_kotor() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "umur": [20.0, np.nan, 30.0, 40.0, np.nan],
            "kota": ["Bandung", "Jakarta", None, "Jakarta", "Bogor"],
        }
    )


def test_impute_mean(df_kotor):
    hasil = impute(df_kotor, "umur", "mean")
    assert hasil["umur"].isna().sum() == 0
    assert hasil.loc[1, "umur"] == pytest.approx(30.0)


def test_impute_median(df_kotor):
    df = df_kotor.copy()
    df.loc[0, "umur"] = 100.0  # median (40) berbeda dari mean (56.67)
    hasil = impute(df, "umur", "median")
    assert hasil.loc[1, "umur"] == pytest.approx(40.0)
    assert hasil.loc[4, "umur"] == pytest.approx(40.0)


def test_impute_mode_teks(df_kotor):
    hasil = impute(df_kotor, "kota", "mode")
    assert hasil.loc[2, "kota"] == "Jakarta"
    assert hasil["kota"].isna().sum() == 0


def test_impute_mode_kolom_semua_nan():
    df = pd.DataFrame({"x": [np.nan, np.nan]})
    hasil = impute(df, "x", "mode")
    pd.testing.assert_frame_equal(hasil, df)
    assert hasil is not df


def test_impute_drop(df_kotor):
    hasil = impute(df_kotor, "umur", "drop")
    assert len(hasil) == 3
    assert hasil["umur"].isna().sum() == 0
    assert list(hasil.index) == [0, 1, 2]


def test_mean_pada_kolom_teks_error(df_kotor):
    with pytest.raises(ValueError, match="bukan numerik"):
        impute(df_kotor, "kota", "mean")


def test_kolom_tidak_ada(df_kotor):
    with pytest.raises(KeyError, match="tidak ditemukan"):
        impute(df_kotor, "gaji", "mean")


def test_strategi_tidak_dikenal(df_kotor):
    with pytest.raises(ValueError, match="tidak dikenal"):
        impute(df_kotor, "umur", "rata2")


@pytest.mark.parametrize(
    "col, strategy",
    [("umur", "mean"), ("umur", "median"), ("kota", "mode"), ("umur", "drop")],
)
def test_input_tidak_berubah(df_kotor, col, strategy):
    cadangan = df_kotor.copy()
    impute(df_kotor, col, strategy)
    pd.testing.assert_frame_equal(df_kotor, cadangan)

@pytest.fixture
def df_duplikat() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "id": [1, 2, 2, 3, 3],
            "nama": ["Ani", "Budi", "Budi", "Cici", "Caca"],
        }
    )


def test_drop_duplicates_semua_kolom(df_duplikat):
    hasil = drop_duplicates(df_duplikat)
    assert len(hasil) == 4
    assert list(hasil.index) == [0, 1, 2, 3]


def test_drop_duplicates_subset_pertahankan_baris_pertama(df_duplikat):
    hasil = drop_duplicates(df_duplikat, subset=["id"])
    assert hasil["id"].tolist() == [1, 2, 3]
    assert hasil.loc[2, "nama"] == "Cici"
    assert list(hasil.index) == [0, 1, 2]


def test_drop_duplicates_tanpa_duplikat():
    df = pd.DataFrame({"a": [1, 2, 3]})
    hasil = drop_duplicates(df)
    pd.testing.assert_frame_equal(hasil, df)
    assert hasil is not df


def test_drop_duplicates_subset_kolom_tidak_ada(df_duplikat):
    with pytest.raises(KeyError, match="'gaji'"):
        drop_duplicates(df_duplikat, subset=["id", "gaji"])


@pytest.mark.parametrize("subset", [None, ["id"]])
def test_drop_duplicates_input_tidak_berubah(df_duplikat, subset):
    cadangan = df_duplikat.copy()
    drop_duplicates(df_duplikat, subset=subset)
    pd.testing.assert_frame_equal(df_duplikat, cadangan)
    
@pytest.fixture
def df_outlier() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "harga": [-50.0, 10.0, np.nan, 20.0, 30.0, 500.0],
            "kota": ["A", "B", "C", "D", "E", "F"],
        }
    )


def test_handle_outliers_remove(df_outlier):
    hasil = handle_outliers(df_outlier, "harga", 0, 100, "remove")
    assert hasil["kota"].tolist() == ["B", "C", "D", "E"]
    assert list(hasil.index) == [0, 1, 2, 3]


def test_handle_outliers_cap(df_outlier):
    hasil = handle_outliers(df_outlier, "harga", 0, 100, "cap")
    assert len(hasil) == len(df_outlier)
    assert hasil.loc[0, "harga"] == 0
    assert hasil.loc[5, "harga"] == 100
    assert hasil.loc[1, "harga"] == 10


@pytest.mark.parametrize("action", ["remove", "cap"])
def test_handle_outliers_nan_dibiarkan(df_outlier, action):
    hasil = handle_outliers(df_outlier, "harga", 0, 100, action)
    assert hasil["harga"].isna().sum() == 1


def test_handle_outliers_batas_inklusif():
    df = pd.DataFrame({"x": [0.0, 50.0, 100.0]})
    hasil = handle_outliers(df, "x", 0, 100, "remove")
    assert len(hasil) == 3


def test_handle_outliers_remove_nullable_int():
    df = pd.DataFrame({"x": pd.array([1, None, 100], dtype="Int64")})
    hasil = handle_outliers(df, "x", 0, 50, "remove")
    assert len(hasil) == 2
    assert hasil["x"].isna().sum() == 1


def test_handle_outliers_lower_lebih_besar(df_outlier):
    with pytest.raises(ValueError, match="lebih besar"):
        handle_outliers(df_outlier, "harga", 100, 0, "cap")


def test_handle_outliers_kolom_bukan_numerik(df_outlier):
    with pytest.raises(ValueError, match="bukan numerik"):
        handle_outliers(df_outlier, "kota", 0, 100, "remove")


def test_handle_outliers_aksi_tidak_dikenal(df_outlier):
    with pytest.raises(ValueError, match="tidak dikenal"):
        handle_outliers(df_outlier, "harga", 0, 100, "hapus")


def test_handle_outliers_kolom_tidak_ada(df_outlier):
    with pytest.raises(KeyError, match="tidak ditemukan"):
        handle_outliers(df_outlier, "gaji", 0, 100, "cap")


@pytest.mark.parametrize("action", ["remove", "cap"])
def test_handle_outliers_input_tidak_berubah(df_outlier, action):
    cadangan = df_outlier.copy()
    handle_outliers(df_outlier, "harga", 0, 100, action)
    pd.testing.assert_frame_equal(df_outlier, cadangan)
    
@pytest.fixture
def df_teks() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "kota": ["  JAKARTA ", "Jakarta   Selatan", None, np.nan, 123],
            "id": [1, 2, 3, 4, 5],
        }
    )


def test_standardize_text_huruf_kecil_dan_strip(df_teks):
    hasil = standardize_text(df_teks, "kota")
    assert hasil.loc[0, "kota"] == "jakarta"


def test_standardize_text_spasi_ganda_jadi_satu(df_teks):
    hasil = standardize_text(df_teks, "kota")
    assert hasil.loc[1, "kota"] == "jakarta selatan"


def test_standardize_text_nan_tetap_nan(df_teks):
    hasil = standardize_text(df_teks, "kota")
    assert pd.isna(hasil.loc[2, "kota"])
    assert pd.isna(hasil.loc[3, "kota"])
    assert "nan" not in hasil["kota"].dropna().tolist()


def test_standardize_text_angka_jadi_teks(df_teks):
    hasil = standardize_text(df_teks, "kota")
    assert hasil.loc[4, "kota"] == "123"


def test_standardize_text_kolom_float_bulat_tanpa_titik_nol():
    df = pd.DataFrame({"kode": [123.0, np.nan]})
    hasil = standardize_text(df, "kode")
    assert hasil.loc[0, "kode"] == "123"
    assert pd.isna(hasil.loc[1, "kode"])


def test_standardize_text_lower_false(df_teks):
    hasil = standardize_text(df_teks, "kota", lower=False)
    assert hasil.loc[0, "kota"] == "JAKARTA"


def test_standardize_text_strip_false():
    df = pd.DataFrame({"kota": ["  Jakarta   Selatan "]})
    hasil = standardize_text(df, "kota", strip=False)
    assert hasil.loc[0, "kota"] == "  jakarta selatan "


def test_standardize_text_kolom_tidak_ada(df_teks):
    with pytest.raises(KeyError, match="tidak ditemukan"):
        standardize_text(df_teks, "provinsi")


@pytest.mark.parametrize("lower, strip", [(True, True), (False, False)])
def test_standardize_text_input_tidak_berubah(df_teks, lower, strip):
    cadangan = df_teks.copy()
    standardize_text(df_teks, "kota", lower=lower, strip=strip)
    pd.testing.assert_frame_equal(df_teks, cadangan)
    
@pytest.fixture
def df_angka() -> pd.DataFrame:
    return pd.DataFrame(
        {"harga": ["1.234,5", "12", "3,75", "abc", "", None, 12.5]}
    )


def test_convert_type_float_format_indonesia(df_angka):
    hasil, n_gagal = convert_type(df_angka, "harga", "float")
    nilai = hasil["harga"].tolist()
    assert nilai[0] == pytest.approx(1234.5)
    assert nilai[1] == pytest.approx(12.0)
    assert nilai[2] == pytest.approx(3.75)
    assert nilai[6] == pytest.approx(12.5)
    assert hasil["harga"].dtype == "float64"
    assert n_gagal == 1


def test_convert_type_float_teks_gagal_jadi_nan(df_angka):
    hasil, _ = convert_type(df_angka, "harga", "float")
    assert np.isnan(hasil.loc[3, "harga"])


def test_convert_type_float_kosong_tidak_dihitung_gagal():
    df = pd.DataFrame({"x": ["", "   ", None, np.nan]})
    hasil, n_gagal = convert_type(df, "x", "float")
    assert hasil["x"].isna().all()
    assert n_gagal == 0


def test_convert_type_float_titik_desimal_biasa():
    df = pd.DataFrame({"x": ["12.5", "1.234"]})
    hasil, n_gagal = convert_type(df, "x", "float")
    assert hasil["x"].tolist() == pytest.approx([12.5, 1234.0])
    assert n_gagal == 0


def test_convert_type_int_nullable():
    df = pd.DataFrame({"x": ["1.234", "12", None, "abc"]})
    hasil, n_gagal = convert_type(df, "x", "int")
    assert str(hasil["x"].dtype) == "Int64"
    assert hasil.loc[0, "x"] == 1234
    assert hasil.loc[1, "x"] == 12
    assert pd.isna(hasil.loc[2, "x"])
    assert pd.isna(hasil.loc[3, "x"])
    assert n_gagal == 1


def test_convert_type_int_pecahan_dihitung_gagal():
    df = pd.DataFrame({"x": ["3,75", "4,0"]})
    hasil, n_gagal = convert_type(df, "x", "int")
    assert pd.isna(hasil.loc[0, "x"])
    assert hasil.loc[1, "x"] == 4
    assert n_gagal == 1


def test_convert_type_datetime_dayfirst_dan_format_campur():
    df = pd.DataFrame({"tgl": ["27/11/2026", "2026-11-28", "01-12-2026", "bukan", None]})
    hasil, n_gagal = convert_type(df, "tgl", "datetime")
    assert hasil.loc[0, "tgl"] == pd.Timestamp("2026-11-27")
    assert hasil.loc[1, "tgl"] == pd.Timestamp("2026-11-28")
    assert hasil.loc[2, "tgl"] == pd.Timestamp("2026-12-01")
    assert pd.isna(hasil.loc[3, "tgl"])
    assert pd.isna(hasil.loc[4, "tgl"])
    assert n_gagal == 1


def test_convert_type_str():
    df = pd.DataFrame({"kode": [123.0, np.nan, 7.5]})
    hasil, n_gagal = convert_type(df, "kode", "str")
    assert hasil.loc[0, "kode"] == "123"
    assert pd.isna(hasil.loc[1, "kode"])
    assert hasil.loc[2, "kode"] == "7.5"
    assert n_gagal == 0


def test_convert_type_target_tidak_dikenal(df_angka):
    with pytest.raises(ValueError, match="tidak dikenal"):
        convert_type(df_angka, "harga", "bool")


def test_convert_type_kolom_tidak_ada(df_angka):
    with pytest.raises(KeyError, match="tidak ditemukan"):
        convert_type(df_angka, "gaji", "float")


@pytest.mark.parametrize("target", ["int", "float", "datetime", "str"])
def test_convert_type_input_tidak_berubah(df_angka, target):
    cadangan = df_angka.copy()
    convert_type(df_angka, "harga", target)
    pd.testing.assert_frame_equal(df_angka, cadangan)

@pytest.mark.parametrize("strategy", ["mean", "median"])
def test_impute_mengabaikan_inf(strategy):
    df = pd.DataFrame({"x": [1.0, 2.0, np.inf, -np.inf, np.nan]})
    hasil = impute(df, "x", strategy)
    assert hasil.loc[4, "x"] == pytest.approx(1.5)
    assert hasil.loc[2, "x"] == np.inf
    assert hasil.loc[3, "x"] == -np.inf


def test_impute_median_mayoritas_inf_tetap_terhingga():
    df = pd.DataFrame({"x": [1.0, 2.0, np.inf, np.inf, np.nan]})
    hasil = impute(df, "x", "median")
    assert hasil.loc[4, "x"] == pytest.approx(1.5)


def test_convert_type_teks_inf_dihitung_gagal():
    df = pd.DataFrame({"x": ["inf", "-Infinity", "nan", "1,5"]})
    hasil, n_gagal = convert_type(df, "x", "float")
    assert hasil["x"].isna().tolist() == [True, True, True, False]
    assert hasil.loc[3, "x"] == pytest.approx(1.5)
    assert n_gagal == 3


def test_convert_type_float_inf_numerik_dibiarkan():
    df = pd.DataFrame({"x": [np.inf, 2.0]})
    hasil, n_gagal = convert_type(df, "x", "float")
    assert hasil.loc[0, "x"] == np.inf
    assert n_gagal == 0


def test_handle_outliers_cap_int64_batas_pecahan():
    df = pd.DataFrame({"x": pd.array([1, 2, 50, None], dtype="Int64")})
    hasil = handle_outliers(df, "x", -0.5, 7.5, "cap")
    assert str(hasil["x"].dtype) == "Float64"
    assert hasil["x"].tolist()[:3] == [1.0, 2.0, 7.5]
    assert pd.isna(hasil.loc[3, "x"])


def test_handle_outliers_cap_int64_batas_bulat_tetap_int64():
    df = pd.DataFrame({"x": pd.array([1, 2, 50, None], dtype="Int64")})
    hasil = handle_outliers(df, "x", 0, 10, "cap")
    assert str(hasil["x"].dtype) == "Int64"
    assert hasil["x"].tolist()[:3] == [1, 2, 10]
    assert pd.isna(hasil.loc[3, "x"])


def test_handle_outliers_cap_int64_dari_convert_type():
    df = pd.DataFrame({"x": ["1", "2", "3", "4", "100"]})
    angka, _ = convert_type(df, "x", "int")
    hasil = handle_outliers(angka, "x", 0.5, 4.5, "cap")
    assert hasil["x"].tolist() == [1.0, 2.0, 3.0, 4.0, 4.5]


# --- Perbaikan hasil self-review cleaner (risiko tinggi-sedang) ---


def test_impute_mean_int64_nilai_pecahan_jadi_float64():
    df = pd.DataFrame({"x": pd.array([1, 2, None, 4], dtype="Int64")})
    hasil = impute(df, "x", "mean")
    assert str(hasil["x"].dtype) == "Float64"
    assert hasil.loc[2, "x"] == pytest.approx(7 / 3)
    assert hasil["x"].isna().sum() == 0


def test_impute_median_int64_nilai_bulat_tetap_int64():
    df = pd.DataFrame({"x": pd.array([1, 2, None, 4], dtype="Int64")})
    hasil = impute(df, "x", "median")
    assert str(hasil["x"].dtype) == "Int64"
    assert hasil["x"].tolist() == [1, 2, 2, 4]


def test_impute_int64_dari_convert_type_lalu_mean():
    df = pd.DataFrame({"x": ["1", "2", "", "4"]})
    angka, _ = convert_type(df, "x", "int")
    hasil = impute(angka, "x", "mean")
    assert hasil.loc[2, "x"] == pytest.approx(7 / 3)


@pytest.mark.parametrize("strategy", ["mean", "median"])
def test_impute_mean_median_kolom_boolean_ditolak(strategy):
    df = pd.DataFrame({"b": pd.array([True, False, None, True], dtype="boolean")})
    with pytest.raises(ValueError, match="bukan numerik"):
        impute(df, "b", strategy)


def test_impute_mode_kolom_boolean_tetap_bisa():
    df = pd.DataFrame({"b": pd.array([True, False, None, True], dtype="boolean")})
    hasil = impute(df, "b", "mode")
    assert hasil["b"].tolist() == [True, False, True, True]


def test_convert_type_int_angka_besar_presisi_tetap():
    df = pd.DataFrame(
        {"x": ["12345678901234567", "1.234.567.890.123.456.789", "12.345.678.901.234.567.890"]}
    )
    hasil, n_gagal = convert_type(df, "x", "int")
    assert hasil.loc[0, "x"] == 12345678901234567
    assert hasil.loc[1, "x"] == 1234567890123456789
    assert pd.isna(hasil.loc[2, "x"])  # > batas int64
    assert n_gagal == 1


def test_convert_type_int_di_luar_rentang_dihitung_gagal_bukan_error():
    df = pd.DataFrame({"x": ["100000000000000000000", "-100000000000000000000", "7"]})
    hasil, n_gagal = convert_type(df, "x", "int")
    assert pd.isna(hasil.loc[0, "x"])
    assert pd.isna(hasil.loc[1, "x"])
    assert hasil.loc[2, "x"] == 7
    assert n_gagal == 2


def test_convert_type_int_kolom_int64_besar_tidak_lewat_float():
    df = pd.DataFrame({"x": pd.Series([12345678901234567, 3], dtype="int64")})
    hasil, n_gagal = convert_type(df, "x", "int")
    assert hasil.loc[0, "x"] == 12345678901234567
    assert n_gagal == 0


def test_convert_type_int_teks_desimal_titik():
    df = pd.DataFrame({"x": ["12.0", "1.5", "1e3"]})
    hasil, n_gagal = convert_type(df, "x", "int")
    assert hasil.loc[0, "x"] == 12
    assert pd.isna(hasil.loc[1, "x"])
    assert hasil.loc[2, "x"] == 1000
    assert n_gagal == 1


def test_convert_type_datetime_dari_angka_dibaca_sebagai_teks():
    df = pd.DataFrame({"t": [20261127, 45000, "27/11/2026", None]}, dtype=object)
    hasil, n_gagal = convert_type(df, "t", "datetime")
    assert hasil.loc[0, "t"] == pd.Timestamp("2026-11-27")
    assert pd.isna(hasil.loc[1, "t"])
    assert hasil.loc[2, "t"] == pd.Timestamp("2026-11-27")
    assert pd.isna(hasil.loc[3, "t"])
    assert n_gagal == 1


def test_convert_type_datetime_kolom_numerik_tidak_jadi_1970():
    df = pd.DataFrame({"t": pd.Series([20261127, 20261128], dtype="int64")})
    hasil, n_gagal = convert_type(df, "t", "datetime")
    assert hasil["t"].tolist() == [pd.Timestamp("2026-11-27"), pd.Timestamp("2026-11-28")]
    assert n_gagal == 0


# --- handle_outliers: kolom boolean & batas kosong (temuan uji silang #19, PR #62) ---


@pytest.mark.parametrize("dtype", ["bool", "boolean"])
@pytest.mark.parametrize("action", ["cap", "remove"])
def test_handle_outliers_kolom_boolean_ditolak(dtype, action):
    nilai = [True, False, True] if dtype == "bool" else [True, False, None]
    df = pd.DataFrame({"flag": pd.Series(nilai, dtype=dtype)})
    with pytest.raises(ValueError, match="bukan numerik"):
        handle_outliers(df, "flag", 0.2, 0.8, action)


@pytest.mark.parametrize("action", ["cap", "remove"])
@pytest.mark.parametrize(
    "lower, upper", [(np.nan, np.nan), (np.nan, 10.0), (0.0, np.nan), (None, 10.0)]
)
def test_handle_outliers_batas_kosong_ditolak(action, lower, upper):
    df = pd.DataFrame({"x": [1.0, 2.0, 500.0, np.nan]})
    with pytest.raises(ValueError, match="kosong"):
        handle_outliers(df, "x", lower, upper, action)


@pytest.mark.parametrize("action", ["cap", "remove"])
def test_handle_outliers_batas_tak_terhingga_tetap_boleh(action):
    """-inf/+inf berarti 'tanpa batas' di satu sisi, berbeda dengan NaN."""
    df = pd.DataFrame({"x": [1.0, 2.0, 500.0]})
    hasil = handle_outliers(df, "x", -np.inf, 100.0, action)
    assert hasil["x"].max() <= 100.0
