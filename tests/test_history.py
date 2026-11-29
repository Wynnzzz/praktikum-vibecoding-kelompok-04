"""Unit test untuk modul src/history.py (F5 + opsional undo & ekspor skrip)."""

from __future__ import annotations

import sys

import numpy as np
import pandas as pd
import pytest

from src.history import History, Step


def _df_contoh() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "id": [1, 2, 2, 3, 4],
            "umur": [20.0, None, None, 30.0, 40.0],
            "kota": ["Bandung", "Jakarta", "Jakarta", "Surabaya", "Bandung"],
        }
    )


def _jalankan_skrip(skrip: str, df_awal: pd.DataFrame) -> pd.DataFrame:
    namespace: dict[str, object] = {}
    exec(skrip, namespace)  # noqa: S102 - verifikasi skrip hasil generator di unit test
    clean_data = namespace["clean_data"]
    assert callable(clean_data)
    return clean_data(df_awal.copy())


def test_apply_impute_dan_drop_duplicates_tidak_ubah_input() -> None:
    df_awal = _df_contoh()
    df_backup = df_awal.copy(deep=True)
    history = History()

    step1 = Step(action="impute", column="umur", params={"strategy": "median"})
    df_1 = history.apply(df_awal, step1)

    assert df_awal.equals(df_backup)
    assert df_1["umur"].isna().sum() == 0
    assert df_1["umur"].iloc[1] == pytest.approx(30.0)
    assert step1.rows_before == 5
    assert step1.rows_after == 5

    step2 = Step(action="drop_duplicates", column=None, params={"subset": ["id"]})
    df_2 = history.apply(df_1, step2)

    assert len(df_1) == 5  # input langkah ke-2 juga tidak berubah
    assert len(df_2) == 4
    assert step2.rows_before == 5
    assert step2.rows_after == 4


def test_undo_mengembalikan_dataframe_sebelumnya() -> None:
    df_awal = _df_contoh()
    history = History()

    df_1 = history.apply(
        df_awal, Step(action="impute", column="umur", params={"strategy": "median"})
    )
    df_2 = history.apply(
        df_1, Step(action="drop_duplicates", column=None, params={"subset": ["id"]})
    )
    assert len(df_2) == 4
    assert len(history.to_log()) == 2

    kembali_1 = history.undo()
    pd.testing.assert_frame_equal(kembali_1, df_1)
    assert len(history.to_log()) == 1

    kembali_awal = history.undo()
    pd.testing.assert_frame_equal(kembali_awal, df_awal)
    assert history.to_log() == []


def test_undo_saat_riwayat_kosong_raises_index_error() -> None:
    history = History()
    with pytest.raises(IndexError, match="kosong|dibatalkan"):
        history.undo()


def test_apply_gagal_tidak_merusak_state_history() -> None:
    df_awal = _df_contoh()
    history = History()

    df_1 = history.apply(
        df_awal, Step(action="impute", column="umur", params={"strategy": "median"})
    )
    log_sebelum = history.to_log()

    # Gagal karena mean pada kolom teks
    with pytest.raises(ValueError, match="bukan numerik"):
        history.apply(
            df_1, Step(action="impute", column="kota", params={"strategy": "mean"})
        )

    # Gagal karena kolom tidak ditemukan
    with pytest.raises(KeyError):
        history.apply(
            df_1, Step(action="impute", column="tidak_ada", params={"strategy": "mode"})
        )

    # Gagal karena aksi tidak dikenal
    with pytest.raises(ValueError, match="tidak dikenal"):
        history.apply(df_1, Step(action="aksi_asing", column="umur"))

    assert history.to_log() == log_sebelum
    assert len(history.steps) == 1
    pd.testing.assert_frame_equal(history.undo(), df_awal)


def test_to_log_kosong_dan_terisi() -> None:
    history = History()
    assert history.to_log() == []

    df_awal = _df_contoh()
    df_1 = history.apply(
        df_awal, Step(action="impute", column="umur", params={"strategy": "mean"})
    )
    history.apply(
        df_1, Step(action="drop_duplicates", column=None, params={"subset": ["id"]})
    )

    log = history.to_log()
    assert len(log) == 2
    assert log[0]["no"] == 1
    assert log[0]["aksi"] == "impute"
    assert log[0]["kolom"] == "umur"
    assert log[0]["parameter"] == {"strategy": "mean"}
    assert log[0]["baris_sebelum"] == 5
    assert log[0]["baris_sesudah"] == 5
    assert log[1]["no"] == 2
    assert log[1]["aksi"] == "drop_duplicates"
    assert log[1]["kolom"] == "(semua)"
    assert log[1]["baris_sesudah"] == 4


def test_to_pandas_script_menghasilkan_dataframe_identik() -> None:
    df_awal = _df_contoh()
    history = History()

    df_1 = history.apply(
        df_awal, Step(action="impute", column="umur", params={"strategy": "median"})
    )
    df_hasil = history.apply(
        df_1, Step(action="drop_duplicates", column=None, params={"subset": ["id"]})
    )

    skrip = history.to_pandas_script()
    assert "from src.cleaner import impute, drop_duplicates" in skrip
    df_reproduksi = _jalankan_skrip(skrip, df_awal)
    pd.testing.assert_frame_equal(df_reproduksi, df_hasil)


def test_to_pandas_script_kosong_dan_setelah_undo() -> None:
    df_awal = _df_contoh()
    history = History()

    # Riwayat kosong tetap menghasilkan skrip valid yang mengembalikan salinan data awal
    pd.testing.assert_frame_equal(
        _jalankan_skrip(history.to_pandas_script(), df_awal), df_awal
    )

    df_1 = history.apply(
        df_awal, Step(action="impute", column="umur", params={"strategy": "median"})
    )
    history.apply(
        df_1, Step(action="drop_duplicates", column=None, params={"subset": ["id"]})
    )
    history.undo()

    pd.testing.assert_frame_equal(
        _jalankan_skrip(history.to_pandas_script(), df_awal), df_1
    )


def test_standardize_text_asli_identik_untuk_float_dan_strip_false() -> None:
    df_awal = pd.DataFrame(
        {
            "kode": [123.0, float("nan"), 7.0],
            "kota": ["  Jakarta   Selatan  ", None, "BANDUNG  BARAT"],
        }
    )
    history = History()

    df_1 = history.apply(
        df_awal,
        Step(
            action="standardize_text",
            column="kode",
            params={"lower": True, "strip": True},
        ),
    )
    df_hasil = history.apply(
        df_1,
        Step(
            action="standardize_text",
            column="kota",
            params={"lower": True, "strip": False},
        ),
    )

    assert df_hasil["kode"].iloc[0] == "123"
    assert pd.isna(df_hasil["kode"].iloc[1])
    assert df_hasil["kode"].iloc[2] == "7"
    assert df_hasil["kota"].iloc[0] == "  jakarta selatan  "

    df_reproduksi = _jalankan_skrip(history.to_pandas_script(), df_awal)
    pd.testing.assert_frame_equal(df_reproduksi, df_hasil)


@pytest.mark.parametrize(
    ("kolom", "data", "target", "ekspektasi_gagal"),
    [
        ("qty", ["1.234", "3,75", None, "abc"], "int", 2),
        ("harga", ["1.234,5", "abc", "", "50,0"], "float", 1),
        ("tgl", ["27/11/2026", "2026-11-28", "bukan_tgl", None], "datetime", 1),
        ("kode", [123.0, None, "abc", 7.0], "str", 0),
    ],
)
def test_convert_type_asli_semua_target_dan_skrip_identik(
    kolom: str,
    data: list[object],
    target: str,
    ekspektasi_gagal: int,
) -> None:
    df_awal = pd.DataFrame({kolom: data})
    history = History()

    df_hasil = history.apply(
        df_awal,
        Step(action="convert_type", column=kolom, params={"target": target}),
    )

    assert history.last_failed_count == ekspektasi_gagal
    skrip = history.to_pandas_script()
    assert f"df, _ = convert_type(df, {kolom!r}, target={target!r})" in skrip

    df_reproduksi = _jalankan_skrip(skrip, df_awal)
    pd.testing.assert_frame_equal(df_reproduksi, df_hasil)


def test_handle_outliers_asli_dengan_numpy_scalar_dan_skrip_identik() -> None:
    df_awal = pd.DataFrame({"nilai": [10.0, 500.0, -5.0, float("nan"), 20.0]})
    history = History()

    df_hasil = history.apply(
        df_awal,
        Step(
            action="handle_outliers",
            column="nilai",
            params={
                "lower": np.float64(0.5),
                "upper": np.float64(100.0),
                "action": "cap",
            },
        ),
    )

    # Parameter tersimpan sudah dinormalisasi menjadi float Python bawaan
    tersimpan = history.steps[0].params
    assert type(tersimpan["lower"]) is float
    assert type(tersimpan["upper"]) is float

    skrip = history.to_pandas_script()
    assert "np." not in skrip
    assert "lower=0.5, upper=100.0, action='cap'" in skrip

    df_reproduksi = _jalankan_skrip(skrip, df_awal)
    pd.testing.assert_frame_equal(df_reproduksi, df_hasil)


def test_pipeline_lima_aksi_cleaner_asli_end_to_end() -> None:
    df_awal = pd.DataFrame(
        {
            "id": [1, 2, 2, 3, 4],
            "umur": [20.0, None, None, 30.0, 40.0],
            "kota": ["  JAKARTA  Selatan ", "bandung", "bandung", None, "Surabaya"],
            "harga": ["1.234,5", "50,0", "50,0", "abc", "9.999,0"],
        }
    )
    history = History()

    df = history.apply(
        df_awal, Step(action="impute", column="umur", params={"strategy": "median"})
    )
    df = history.apply(
        df, Step(action="drop_duplicates", column=None, params={"subset": ["id"]})
    )
    df = history.apply(
        df,
        Step(
            action="standardize_text",
            column="kota",
            params={"lower": True, "strip": True},
        ),
    )
    df = history.apply(
        df, Step(action="convert_type", column="harga", params={"target": "float"})
    )
    df_akhir = history.apply(
        df,
        Step(
            action="handle_outliers",
            column="harga",
            params={
                "lower": np.float64(0.0),
                "upper": np.float64(5000.0),
                "action": "cap",
            },
        ),
    )

    skrip = history.to_pandas_script()
    df_reproduksi = _jalankan_skrip(skrip, df_awal)
    pd.testing.assert_frame_equal(df_reproduksi, df_akhir)


def test_apply_dan_ekspor_kolom_bernama_angka() -> None:
    df_awal = pd.DataFrame({2024: [1.0, 2.0, 3.0, 100.0], 2025: [5.0, 6.0, 7.0, 8.0]})
    history = History()

    df_hasil = history.apply(
        df_awal,
        Step(
            action="handle_outliers",
            column=2024,
            params={"lower": -1.0, "upper": 10.0, "action": "cap"},
        ),
    )

    assert df_hasil[2024].tolist() == [1.0, 2.0, 3.0, 10.0]
    df_reproduksi = _jalankan_skrip(history.to_pandas_script(), df_awal)
    pd.testing.assert_frame_equal(df_reproduksi, df_hasil)


def test_history_tidak_mengimpor_streamlit() -> None:
    assert "streamlit" not in sys.modules or "streamlit" not in History.__init__.__globals__
