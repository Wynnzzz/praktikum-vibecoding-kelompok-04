"""Pengelolaan riwayat langkah pembersihan, undo, dan ekspor skrip pandas (F5)."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

import numpy as np
import pandas as pd

from src import cleaner

AKSI_DIDUKUNG = (
    "impute",
    "drop_duplicates",
    "handle_outliers",
    "standardize_text",
    "convert_type",
)

AKSI_WAJIB_KOLOM = (
    "impute",
    "handle_outliers",
    "standardize_text",
    "convert_type",
)


@dataclass
class Step:
    """Representasi satu langkah pembersihan data yang diterapkan.

    Attributes:
        action: Nama aksi pembersihan (salah satu dari ``AKSI_DIDUKUNG``).
        column: Nama kolom target, daftar kolom (untuk subset), atau ``None``
            jika berlaku untuk seluruh kolom.
        params: Kamus parameter tambahan sesuai kontrak fungsi di ``src/cleaner.py``.
        rows_before: Jumlah baris DataFrame sebelum aksi diterapkan.
        rows_after: Jumlah baris DataFrame sesudah aksi diterapkan.
        timestamp: Waktu penerapan langkah dalam format ``YYYY-MM-DD HH:MM:SS``.
    """

    action: str
    column: str | list[str] | None = None
    params: dict[str, Any] = field(default_factory=dict)
    rows_before: int = 0
    rows_after: int = 0
    timestamp: str = field(
        default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    )


def _normalisasi_nilai(nilai: Any) -> Any:
    """Mengubah scalar numpy menjadi tipe Python bawaan agar ``repr()`` aman."""
    if isinstance(nilai, (np.floating, np.integer, np.bool_)):
        return nilai.item()
    if isinstance(nilai, list):
        return [_normalisasi_nilai(item) for item in nilai]
    if isinstance(nilai, tuple):
        return tuple(_normalisasi_nilai(item) for item in nilai)
    if isinstance(nilai, dict):
        return {k: _normalisasi_nilai(v) for k, v in nilai.items()}
    return nilai


def _kode_langkah_pandas(step: Step) -> list[str]:
    """Menghasilkan panggilan fungsi ``src.cleaner`` yang mereproduksi satu ``Step``."""
    aksi = step.action
    col = step.column
    params = _normalisasi_nilai(step.params)

    if aksi == "impute":
        strategi = params["strategy"]
        return [f"df = impute(df, {col!r}, strategy={strategi!r})"]

    if aksi == "drop_duplicates":
        subset = params.get("subset", col)
        if isinstance(subset, str):
            subset = [subset]
        if subset is None:
            return ["df = drop_duplicates(df)"]
        return [f"df = drop_duplicates(df, subset={subset!r})"]

    if aksi == "handle_outliers":
        lower = params["lower"]
        upper = params["upper"]
        tindakan = params["action"]
        return [
            f"df = handle_outliers(df, {col!r}, lower={lower!r}, "
            f"upper={upper!r}, action={tindakan!r})"
        ]

    if aksi == "standardize_text":
        pakai_lower = params.get("lower", True)
        pakai_strip = params.get("strip", True)
        return [
            f"df = standardize_text(df, {col!r}, lower={pakai_lower!r}, "
            f"strip={pakai_strip!r})"
        ]

    if aksi == "convert_type":
        target = params["target"]
        return [f"df, _ = convert_type(df, {col!r}, target={target!r})"]

    raise ValueError(f"Aksi '{aksi}' tidak dikenal.")


class History:
    """Mengelola urutan langkah pembersihan, undo, log, dan ekspor skrip pandas."""

    def __init__(
        self,
        cleaner_funcs: Mapping[str, Callable[..., Any]] | None = None,
    ) -> None:
        """Membuat instance riwayat kosong.

        Args:
            cleaner_funcs: Pemetaan opsional nama aksi ke fungsi pembersihan
                (berguna untuk pengujian/injeksi dependensi). Jika ``None``,
                fungsi diambil langsung dari modul ``src.cleaner``.
        """
        self._cleaner_funcs = dict(cleaner_funcs) if cleaner_funcs is not None else None
        self._steps: list[Step] = []
        self._snapshots: list[pd.DataFrame] = []
        self._last_failed_count: int | None = None

    @property
    def steps(self) -> list[Step]:
        """Mengembalikan salinan daftar ``Step`` yang sudah diterapkan."""
        return list(self._steps)

    @property
    def last_failed_count(self) -> int | None:
        """Jumlah nilai gagal konversi dari langkah ``convert_type`` terakhir."""
        return self._last_failed_count

    def _ambil_fungsi(self, action: str) -> Callable[..., Any]:
        """Mencari fungsi cleaner yang sesuai dengan nama aksi."""
        if action not in AKSI_DIDUKUNG:
            raise ValueError(
                f"Aksi '{action}' tidak dikenal, pilih salah satu: "
                + ", ".join(AKSI_DIDUKUNG)
            )

        if self._cleaner_funcs is not None:
            fn = self._cleaner_funcs.get(action)
        else:
            fn = getattr(cleaner, action, None)

        if fn is None or not callable(fn):
            raise NotImplementedError(
                f"Fungsi pembersihan '{action}' belum tersedia di src/cleaner.py."
            )
        return fn

    def _eksekusi_langkah(
        self, df: pd.DataFrame, step: Step, params: dict[str, Any]
    ) -> tuple[pd.DataFrame, int | None]:
        """Menjalankan fungsi cleaner sesuai kontrak tanpa mengubah ``df``."""
        fn = self._ambil_fungsi(step.action)
        salinan_df = df.copy()
        argumen = dict(params)

        if step.action in AKSI_WAJIB_KOLOM:
            if (
                step.column is None
                or isinstance(step.column, list)
                or (isinstance(step.column, str) and not step.column)
            ):
                raise ValueError(
                    f"Aksi '{step.action}' memerlukan satu nama kolom target."
                )
            hasil = fn(salinan_df, step.column, **argumen)
        else:
            # drop_duplicates mendukung subset lewat params["subset"] atau step.column
            subset = argumen.pop("subset", step.column)
            if isinstance(subset, str):
                subset = [subset]
            hasil = fn(salinan_df, subset=subset, **argumen)

        if step.action == "convert_type":
            if not (isinstance(hasil, tuple) and len(hasil) == 2):
                raise TypeError(
                    "Fungsi 'convert_type' harus mengembalikan tuple (df_baru, n_gagal)."
                )
            df_baru, n_gagal = hasil
            return df_baru.copy(), int(n_gagal)

        if not isinstance(hasil, pd.DataFrame):
            raise TypeError(
                f"Fungsi '{step.action}' harus mengembalikan pd.DataFrame."
            )
        return hasil.copy(), None

    def apply(self, df: pd.DataFrame, step: Step) -> pd.DataFrame:
        """Menerapkan satu langkah pembersihan dan mencatatnya ke riwayat.

        Input ``df`` tidak pernah diubah. Nilai scalar numpy pada ``step.params``
        dinormalisasi ke tipe Python bawaan. Jika eksekusi gagal dan melempar
        exception, state ``History`` tetap utuh.

        Args:
            df: DataFrame sumber saat ini. Tidak diubah.
            step: Objek ``Step`` yang mendeskripsikan aksi dan parameternya.

        Returns:
            DataFrame baru hasil penerapan langkah pembersihan.

        Raises:
            ValueError: Jika input bukan ``pd.DataFrame`` atau aksi/parameter
                tidak valid.
            KeyError: Jika kolom target tidak ditemukan di DataFrame.
            NotImplementedError: Jika fungsi aksi belum tersedia di ``src/cleaner.py``.
        """
        if not isinstance(df, pd.DataFrame):
            raise ValueError("Input 'df' harus berupa pandas DataFrame.")
        if not isinstance(step, Step):
            raise ValueError("Input 'step' harus berupa objek Step.")

        params_normal = _normalisasi_nilai(dict(step.params))
        snapshot_sebelum = df.copy()
        df_baru, n_gagal = self._eksekusi_langkah(snapshot_sebelum, step, params_normal)

        langkah_tercatat = Step(
            action=step.action,
            column=list(step.column) if isinstance(step.column, list) else step.column,
            params=params_normal,
            rows_before=len(snapshot_sebelum),
            rows_after=len(df_baru),
            timestamp=step.timestamp,
        )
        step.rows_before = langkah_tercatat.rows_before
        step.rows_after = langkah_tercatat.rows_after

        self._snapshots.append(snapshot_sebelum)
        self._steps.append(langkah_tercatat)
        self._last_failed_count = n_gagal

        return df_baru

    def undo(self) -> pd.DataFrame:
        """Membatalkan langkah pembersihan terakhir dan mengembalikan DataFrame sebelumnya.

        Returns:
            Salinan DataFrame pada kondisi sebelum langkah terakhir diterapkan.

        Raises:
            IndexError: Jika riwayat masih kosong (belum ada langkah untuk dibatalkan).
        """
        if not self._snapshots:
            raise IndexError(
                "Riwayat kosong: belum ada langkah pembersihan yang dapat dibatalkan."
            )
        self._steps.pop()
        self._last_failed_count = None
        return self._snapshots.pop().copy()

    def to_log(self) -> list[dict[str, Any]]:
        """Menghasilkan daftar catatan langkah berurutan untuk ditampilkan di UI.

        Returns:
            List kamus berisi nomor urut, waktu, aksi, kolom, parameter,
            jumlah baris sebelum, dan jumlah baris sesudah. Mengembalikan ``[]``
            jika belum ada langkah.
        """
        return [
            {
                "no": idx,
                "waktu": step.timestamp,
                "aksi": step.action,
                "kolom": step.column if step.column is not None else "(semua)",
                "parameter": dict(step.params),
                "baris_sebelum": step.rows_before,
                "baris_sesudah": step.rows_after,
            }
            for idx, step in enumerate(self._steps, start=1)
        ]

    def to_pandas_script(
        self,
        input_path: str = "data.csv",
        output_path: str = "data_bersih.csv",
    ) -> str:
        """Menghasilkan skrip Python yang memanggil ``src.cleaner`` secara identik.

        Args:
            input_path: Nama file input bawaan pada blok ``__main__``.
            output_path: Nama file output CSV bawaan pada blok ``__main__``.

        Returns:
            String berisi skrip Python valid dengan fungsi ``clean_data(df)``
            yang mereproduksi seluruh langkah aktif secara identik.
        """
        aksi_dipakai = list(dict.fromkeys(step.action for step in self._steps))

        baris_fungsi: list[str] = [
            '"""Skrip pembersihan data otomatis — Asisten Pembersihan Data (Kelompok 04)."""',
            "",
            "import pandas as pd",
        ]
        if aksi_dipakai:
            baris_fungsi.append(
                f"from src.cleaner import {', '.join(aksi_dipakai)}"
            )

        baris_fungsi.extend(
            [
                "",
                "",
                "def clean_data(df: pd.DataFrame) -> pd.DataFrame:",
                '    """Menerapkan seluruh langkah pembersihan pada salinan DataFrame."""',
                "    df = df.copy()",
            ]
        )

        if not self._steps:
            baris_fungsi.append("    # Belum ada langkah pembersihan yang diterapkan.")
        else:
            for idx, step in enumerate(self._steps, start=1):
                kolom_label = step.column if step.column is not None else "semua kolom"
                baris_fungsi.append(
                    f"    # Langkah {idx}: {step.action} ({kolom_label}) | params={step.params}"
                )
                for kode in _kode_langkah_pandas(step):
                    baris_fungsi.append(f"    {kode}")

        baris_fungsi.extend(
            [
                "    return df",
                "",
                "",
                'if __name__ == "__main__":',
                f"    df_awal = pd.read_csv({input_path!r})",
                "    df_bersih = clean_data(df_awal)",
                f"    df_bersih.to_csv({output_path!r}, index=False)",
                "",
            ]
        )
        return "\n".join(baris_fungsi)
