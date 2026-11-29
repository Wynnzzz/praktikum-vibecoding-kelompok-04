"""Modul profiling kualitas data per kolom dan penghitung duplikat (F2).

Seluruh fungsi di modul ini bersifat murni terhadap input (tidak memodifikasi
DataFrame sumber) dan tidak bergantung pada Streamlit agar dapat diuji langsung
dengan ``pytest``.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
from pandas.api.types import is_bool_dtype, is_complex_dtype, is_numeric_dtype

KOLOM_LAPORAN: list[str] = [
    "kolom",
    "dtype",
    "n_missing",
    "pct_missing",
    "n_unique",
    "mean",
    "median",
    "std",
    "min",
    "max",
]

_KOLOM_STATISTIK: tuple[str, ...] = ("mean", "median", "std", "min", "max")
METODE_OUTLIER: tuple[str, ...] = ("iqr", "zscore")


def _validasi_dataframe(df: object) -> None:
    """Memastikan input adalah instance ``pd.DataFrame``."""
    if not isinstance(df, pd.DataFrame):
        raise ValueError("Input harus berupa pandas DataFrame.")


def _adalah_numerik_riil(seri: pd.Series) -> bool:
    """Mengembalikan True jika seri bertipe numerik riil (bukan bool/complex)."""
    return bool(
        is_numeric_dtype(seri)
        and not is_bool_dtype(seri)
        and not is_complex_dtype(seri)
    )


def _ke_float_aman(nilai: object) -> float:
    """Mengonversi skalar hasil agregasi pandas (termasuk ``pd.NA``) ke ``float``.

    Mengembalikan ``NaN`` apabila nilai kosong atau tidak terhingga (mis. akibat
    overflow ``float64`` saat menghitung ``std`` pada angka ekstrem ``±1e308``).
    """
    if pd.isna(nilai):
        return float("nan")
    hasil = float(nilai)
    return hasil if math.isfinite(hasil) else float("nan")


def _kunci_kanonik(nilai: object) -> object:
    """Mengubah nilai (termasuk kontainer tak-hashable) menjadi kunci hashable bertipe."""
    if isinstance(nilai, dict):
        items = sorted(
            ((_kunci_kanonik(k), _kunci_kanonik(v)) for k, v in nilai.items()),
            key=repr,
        )
        return ("dict", tuple(items))
    if isinstance(nilai, (set, frozenset)):
        items = sorted((_kunci_kanonik(v) for v in nilai), key=repr)
        return (type(nilai).__name__, tuple(items))
    if isinstance(nilai, (list, tuple)):
        return (type(nilai).__name__, tuple(_kunci_kanonik(v) for v in nilai))
    try:
        if pd.isna(nilai):
            return ("NA",)
    except (TypeError, ValueError):
        pass
    try:
        hash(nilai)
        return (type(nilai).__qualname__, nilai)
    except TypeError:
        return (type(nilai).__qualname__, repr(nilai))


def _hitung_n_unique(seri: pd.Series) -> int:
    """Menghitung jumlah nilai unik non-kosong, aman untuk sel tak-hashable."""
    try:
        return int(seri.nunique(dropna=True))
    except TypeError:
        return int(seri.dropna().map(_kunci_kanonik).nunique())


def _ke_float_terhingga(seri: pd.Series) -> pd.Series:
    """Mengubah seri numerik riil ke ``float64`` dengan nilai ``±inf`` menjadi ``NaN``."""
    sebagai_float = seri.astype("float64")
    return sebagai_float.replace([np.inf, -np.inf], np.nan)


def profile_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Menyusun laporan kualitas data per kolom dengan skema 10 kolom tetap.

    Skema kolom keluaran mengikuti kontrak ``SPEC.md``:
    ``kolom``, ``dtype``, ``n_missing``, ``pct_missing``, ``n_unique``,
    ``mean``, ``median``, ``std``, ``min``, ``max``.

    Aturan khusus:
    - Nama kolom dinormalisasi ke ``str`` agar selalu kompatibel dengan
      ``st.dataframe`` (PyArrow), termasuk header campuran dari Excel.
    - Untuk kolom non-numerik (teks, tanggal, ``bool``/``boolean``, ``complex``),
      lima kolom statistik diisi ``NaN`` tanpa error.
    - Nilai ``±inf`` pada kolom numerik diabaikan saat menghitung 5 statistik
      dasar (selaras dengan ``src/cleaner.py``), tetapi tidak dihitung sebagai
      ``n_missing``. Gunakan :func:`count_inf` bila ingin melaporkan jumlah
      ``±inf`` secara terpisah.

    Args:
        df: DataFrame sumber. Tidak dimodifikasi.

    Returns:
        DataFrame laporan kualitas berindeks ``RangeIndex`` dengan 1 baris per
        kolom input dan tipe kolom yang konsisten.

    Raises:
        ValueError: Jika input bukan ``pd.DataFrame`` atau tidak memiliki kolom.
    """
    _validasi_dataframe(df)
    if df.shape[1] == 0:
        raise ValueError("DataFrame tidak memiliki kolom.")

    n_baris = len(df)
    baris_laporan: list[dict[str, object]] = []

    for idx, col in enumerate(df.columns):
        seri = df.iloc[:, idx]
        n_missing = int(seri.isna().sum())
        pct_missing = round(float(n_missing / n_baris * 100), 2) if n_baris > 0 else 0.0
        n_unique = _hitung_n_unique(seri)

        mean_val = float("nan")
        median_val = float("nan")
        std_val = float("nan")
        min_val = float("nan")
        max_val = float("nan")

        if _adalah_numerik_riil(seri) and n_baris > 0:
            terhingga = _ke_float_terhingga(seri)
            if terhingga.notna().any():
                with np.errstate(over="ignore", invalid="ignore"):
                    mean_val = _ke_float_aman(terhingga.mean())
                    median_val = _ke_float_aman(terhingga.median())
                    std_val = _ke_float_aman(terhingga.std(ddof=1))
                    min_val = _ke_float_aman(terhingga.min())
                    max_val = _ke_float_aman(terhingga.max())

        baris_laporan.append(
            {
                "kolom": str(col),
                "dtype": str(seri.dtype),
                "n_missing": n_missing,
                "pct_missing": pct_missing,
                "n_unique": n_unique,
                "mean": mean_val,
                "median": median_val,
                "std": std_val,
                "min": min_val,
                "max": max_val,
            }
        )

    hasil = pd.DataFrame(baris_laporan, columns=KOLOM_LAPORAN)
    hasil["kolom"] = hasil["kolom"].astype(str)
    hasil["dtype"] = hasil["dtype"].astype(str)
    hasil["n_missing"] = hasil["n_missing"].astype("int64")
    hasil["pct_missing"] = hasil["pct_missing"].astype("float64")
    hasil["n_unique"] = hasil["n_unique"].astype("int64")
    for stat_col in _KOLOM_STATISTIK:
        hasil[stat_col] = hasil[stat_col].astype("float64")

    return hasil


def count_duplicates(df: pd.DataFrame) -> int:
    """Menghitung jumlah baris duplikat penuh pada DataFrame (``keep="first"``).

    Jumlah yang dikembalikan selaras dengan banyaknya baris yang akan dihapus
    oleh ``src.cleaner.drop_duplicates(df)``.

    Args:
        df: DataFrame sumber. Tidak dimodifikasi.

    Returns:
        Bilangan bulat non-negatif jumlah baris duplikat.

    Raises:
        ValueError: Jika input bukan ``pd.DataFrame``.
    """
    _validasi_dataframe(df)
    if df.empty or df.shape[1] == 0:
        return 0

    try:
        return int(df.duplicated(keep="first").sum())
    except TypeError:
        return int(df.map(_kunci_kanonik).duplicated(keep="first").sum())


def count_inf(df: pd.DataFrame) -> dict[str, int]:
    """Menghitung jumlah nilai ``+inf`` dan ``-inf`` per kolom numerik riil.

    Fungsi helper terpisah (tanpa mengubah skema 10 kolom ``profile_columns``)
    yang dapat dipakai UI untuk menampilkan peringatan apabila dataset memuat
    nilai tak hingga.

    Args:
        df: DataFrame sumber. Tidak dimodifikasi.

    Returns:
        Dictionary ``{nama_kolom: jumlah_inf}`` hanya untuk kolom yang memiliki
        minimal 1 nilai ``±inf``; dictionary kosong ``{}`` jika tidak ada.

    Raises:
        ValueError: Jika input bukan ``pd.DataFrame``.
    """
    _validasi_dataframe(df)
    hasil: dict[str, int] = {}

    for idx, col in enumerate(df.columns):
        seri = df.iloc[:, idx]
        if not _adalah_numerik_riil(seri) or len(seri) == 0:
            continue
        jumlah = int(np.isinf(seri.astype("float64")).sum())
        if jumlah > 0:
            nama = str(col)
            hasil[nama] = hasil.get(nama, 0) + jumlah

    return hasil


def detect_outliers(
    df: pd.DataFrame,
    col: str,
    method: str = "iqr",
    threshold: float = 1.5,
) -> tuple[pd.Series, float, float]:
    """Mendeteksi outlier pada satu kolom numerik dengan metode IQR atau z-score (F3).

    Aturan deteksi & edge case:
    - Batas ``lower`` dan ``upper`` dihitung hanya dari nilai *finite* (tanpa
      ``±inf``), selaras dengan ``profile_columns`` dan ``src/cleaner.py``.
    - Nilai di luar batas secara ketat (``x < lower`` atau ``x > upper``) serta
      seluruh nilai ``+inf`` / ``-inf`` ditandai ``True`` pada ``mask``. Nilai
      pada batas dan nilai kosong (``NaN``/``<NA>``) ditandai ``False``.
    - Untuk kolom konstan (``std == 0``) atau hanya memiliki 1 nilai *finite*
      pada metode ``"zscore"``, dikembalikan ``lower = upper = mean`` tanpa
      error pembagian nol. Jika tidak ada nilai *finite* sama sekali (0 baris,
      semua ``NaN``, atau semua ``±inf``), batas dikembalikan ``(nan, nan)``.

    Args:
        df: DataFrame sumber. Tidak dimodifikasi.
        col: Nama kolom numerik yang diperiksa.
        method: Metode deteksi, ``"iqr"`` atau ``"zscore"``.
        threshold: Faktor ambang positif terhingga (umumnya ``1.5`` untuk IQR
            dan ``3.0`` untuk z-score).

    Returns:
        Tuple ``(mask_bool, lower, upper)`` dengan ``mask_bool`` berupa
        ``pd.Series[bool]`` berindeks sama dengan ``df.index``.

    Raises:
        KeyError: Jika ``col`` tidak ditemukan di ``df``.
        ValueError: Jika ``df`` bukan DataFrame, ``col`` duplikat/non-numerik,
            ``method`` bukan ``"iqr"``/``"zscore"``, atau ``threshold`` bukan
            angka positif yang terhingga.
    """
    _validasi_dataframe(df)
    if col not in df.columns:
        raise KeyError(f"Kolom '{col}' tidak ditemukan di data.")
    if method not in METODE_OUTLIER:
        raise ValueError(
            f"Metode '{method}' tidak dikenal, pilih salah satu: "
            + ", ".join(METODE_OUTLIER)
            + "."
        )
    if (
        isinstance(threshold, bool)
        or not isinstance(threshold, (int, float, np.number))
        or not math.isfinite(float(threshold))
        or float(threshold) <= 0
    ):
        raise ValueError(
            "Ambang (threshold) harus berupa angka positif yang terhingga."
        )

    seri = df[col]
    if isinstance(seri, pd.DataFrame):
        raise ValueError(f"Nama kolom '{col}' duplikat di DataFrame.")
    if not _adalah_numerik_riil(seri):
        raise ValueError(
            f"Kolom '{col}' bukan numerik, deteksi outlier tidak dapat dilakukan."
        )

    ambang = float(threshold)
    sebagai_float = seri.astype("float64")
    is_inf = pd.Series(
        np.isinf(sebagai_float.to_numpy(dtype="float64")),
        index=df.index,
        dtype=bool,
    )
    terhingga = sebagai_float.mask(is_inf, np.nan)
    nilai_valid = terhingga.dropna()

    if nilai_valid.empty:
        mask = is_inf.copy()
        mask.name = col
        return mask, float("nan"), float("nan")

    with np.errstate(over="ignore", invalid="ignore"):
        if method == "iqr":
            q1 = float(nilai_valid.quantile(0.25))
            q3 = float(nilai_valid.quantile(0.75))
            iqr = q3 - q1
            lower = q1 - ambang * iqr
            upper = q3 + ambang * iqr
        else:
            rata = float(nilai_valid.mean())
            std = 0.0 if len(nilai_valid) == 1 else float(nilai_valid.std(ddof=1))
            if not (math.isfinite(rata) and math.isfinite(std)):
                mask = is_inf.copy()
                mask.name = col
                return mask, float("nan"), float("nan")
            if std == 0.0:
                lower = rata
                upper = rata
            else:
                lower = rata - ambang * std
                upper = rata + ambang * std

    if not (math.isfinite(lower) and math.isfinite(upper)):
        mask = is_inf.copy()
        mask.name = col
        return mask, float("nan"), float("nan")

    di_luar = ((terhingga < lower) | (terhingga > upper)).fillna(False).astype(bool)
    mask = (di_luar | is_inf).astype(bool)
    mask.name = col
    return mask, float(lower), float(upper)
