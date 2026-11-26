import numpy as np
import pandas as pd
import pytest

from src.cleaner import drop_duplicates, impute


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