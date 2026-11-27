"""Unit test untuk modul src/history.py (F5 + opsional undo & ekspor skrip)."""

from __future__ import annotations

import sys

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
    namespace: dict[str, object] = {}
    exec(skrip, namespace)  # noqa: S102 - eksekusi skrip hasil generator di unit test
    clean_data = namespace["clean_data"]
    assert callable(clean_data)

    df_reproduksi = clean_data(df_awal.copy())
    pd.testing.assert_frame_equal(df_reproduksi, df_hasil)


def test_to_pandas_script_kosong_dan_setelah_undo() -> None:
    df_awal = _df_contoh()
    history = History()

    # Riwayat kosong tetap menghasilkan skrip valid yang mengembalikan salinan data awal
    ns_kosong: dict[str, object] = {}
    exec(history.to_pandas_script(), ns_kosong)  # noqa: S102
    pd.testing.assert_frame_equal(ns_kosong["clean_data"](df_awal), df_awal)

    df_1 = history.apply(
        df_awal, Step(action="impute", column="umur", params={"strategy": "median"})
    )
    history.apply(
        df_1, Step(action="drop_duplicates", column=None, params={"subset": ["id"]})
    )
    history.undo()

    ns_undo: dict[str, object] = {}
    exec(history.to_pandas_script(), ns_undo)  # noqa: S102
    pd.testing.assert_frame_equal(ns_undo["clean_data"](df_awal), df_1)


def test_apply_dan_ekspor_untuk_outlier_teks_dan_convert_type() -> None:
    """Memastikan integrasi kontrak 3 aksi cleaner lain + reproduksi skripnya."""

    def fake_handle_outliers(
        df: pd.DataFrame, col: str, lower: float, upper: float, action: str
    ) -> pd.DataFrame:
        hasil = df.copy()
        if action == "cap":
            hasil[col] = hasil[col].clip(lower=lower, upper=upper)
            return hasil
        return hasil[hasil[col].isna() | hasil[col].between(lower, upper)].reset_index(
            drop=True
        )

    def fake_standardize_text(
        df: pd.DataFrame, col: str, lower: bool = True, strip: bool = True
    ) -> pd.DataFrame:
        hasil = df.copy()
        if lower:
            hasil[col] = hasil[col].where(
                hasil[col].isna(), hasil[col].astype(str).str.lower()
            )
        if strip:
            hasil[col] = hasil[col].where(
                hasil[col].isna(),
                hasil[col].astype(str).str.strip().str.replace(r"\s+", " ", regex=True),
            )
        return hasil

    def fake_convert_type(
        df: pd.DataFrame, col: str, target: str
    ) -> tuple[pd.DataFrame, int]:
        hasil = df.copy()
        teks = (
            hasil[col]
            .astype(str)
            .str.strip()
            .str.replace(r"(?<=\d)\.(?=\d{3}(?:\D|$))", "", regex=True)
            .str.replace(",", ".", regex=False)
        )
        num = pd.to_numeric(teks.where(hasil[col].notna()), errors="coerce")
        n_gagal = int((hasil[col].notna() & num.isna()).sum())
        hasil[col] = num
        return hasil, n_gagal

    df_awal = pd.DataFrame(
        {
            "nilai": [10.0, 500.0, 20.0],
            "kota": ["  JAKARTA  Selatan ", None, "Bandung"],
            "harga": ["1.234,5", "abc", "50,0"],
        }
    )

    history = History(
        cleaner_funcs={
            "handle_outliers": fake_handle_outliers,
            "standardize_text": fake_standardize_text,
            "convert_type": fake_convert_type,
        }
    )

    df_1 = history.apply(
        df_awal,
        Step(
            action="handle_outliers",
            column="nilai",
            params={"lower": 0.0, "upper": 100.0, "action": "cap"},
        ),
    )
    df_2 = history.apply(
        df_1,
        Step(
            action="standardize_text",
            column="kota",
            params={"lower": True, "strip": True},
        ),
    )
    df_3 = history.apply(
        df_2,
        Step(action="convert_type", column="harga", params={"target": "float"}),
    )

    assert history.last_failed_count == 1
    assert df_3["nilai"].tolist() == [10.0, 100.0, 20.0]
    assert df_3["kota"].iloc[0] == "jakarta selatan"
    assert pd.isna(df_3["kota"].iloc[1])

    ns: dict[str, object] = {}
    exec(history.to_pandas_script(), ns)  # noqa: S102
    pd.testing.assert_frame_equal(ns["clean_data"](df_awal), df_3)


def test_history_tidak_mengimpor_streamlit() -> None:
    assert "streamlit" not in sys.modules or "streamlit" not in History.__init__.__globals__
