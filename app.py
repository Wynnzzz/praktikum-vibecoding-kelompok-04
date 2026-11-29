"""Entry point Streamlit untuk aplikasi Asisten Pembersihan Data (Kelompok 04).

Integrasi penuh seluruh modul inti (F1–F6 + AC2):
- ``src/loader.py`` (unggah CSV/Excel, encoding, delimiter, desimal koma)
- ``src/profiler.py`` (laporan kualitas per kolom, duplikat, deteksi ±inf & outlier)
- ``src/cleaner.py`` (5 aksi pembersihan murni, dijalankan melalui ``src/history.py``)
- ``src/history.py`` (log langkah, undo, ekspor skrip pandas)
- ``src/compare.py`` (ringkasan & perbandingan kualitas sebelum vs sesudah)
"""

from __future__ import annotations

import math
from typing import Any

import pandas as pd
from pandas.api.types import is_bool_dtype, is_complex_dtype, is_numeric_dtype
import streamlit as st

from src.compare import compare_reports, compare_summary
from src.history import History, Step
from src.loader import LoadError, load_file
from src.profiler import count_duplicates, count_inf, detect_outliers, profile_columns

PREVIEW_MAX_ROWS = 100
PREVIEW_DIFF_ROWS = 20


# =============================================================================
# HELPER CACHE, FILTER KOLOM, & STATE
# =============================================================================


def _kolom_numerik_riil(df: pd.DataFrame) -> list[Any]:
    """Mengembalikan nama kolom numerik riil (bukan bool/complex/duplikat) sesuai tipe aslinya."""
    duplikat_nama = set(df.columns[df.columns.duplicated()].tolist())
    hasil: list[Any] = []
    for idx, col in enumerate(df.columns):
        if col in duplikat_nama:
            continue
        seri = df.iloc[:, idx]
        if (
            is_numeric_dtype(seri)
            and not is_bool_dtype(seri)
            and not is_complex_dtype(seri)
        ):
            hasil.append(col)
    return hasil


def _format_error(err: Exception) -> str:
    """Memformat pesan exception agar KeyError tidak berapit tanda kutip ganda."""
    if isinstance(err, KeyError) and err.args:
        return str(err.args[0])
    return str(err)


def _catatan_zscore_data_kecil(
    df: pd.DataFrame, col: Any, method: str, threshold: float
) -> str | None:
    """Mengembalikan saran memakai IQR bila z-score mustahil melampaui ambang pada data kecil."""
    if method != "zscore" or col not in df.columns:
        return None
    seri = df[col]
    if isinstance(seri, pd.DataFrame):
        return None
    n_finite = int(seri.astype("float64").map(math.isfinite).sum())
    if n_finite >= 2:
        z_maks = (n_finite - 1) / math.sqrt(n_finite)
        if z_maks <= threshold:
            return (
                f"Catatan: dengan {n_finite} nilai terhingga, |z| maksimum secara "
                f"matematis adalah {z_maks:.2f} (≤ ambang {threshold:g}), sehingga "
                "z-score tidak dapat mendeteksi outlier. Pertimbangkan metode IQR."
            )
    return None


@st.cache_data(show_spinner=False)
def _cached_profile(df: pd.DataFrame) -> pd.DataFrame:
    """Membungkus profiling kolom dengan cache agar dataset hingga 50.000 baris lancar."""
    return profile_columns(df)


@st.cache_data(show_spinner=False)
def _cached_duplicates(df: pd.DataFrame) -> int:
    """Membungkus penghitungan baris duplikat dengan cache."""
    return count_duplicates(df)


@st.cache_data(show_spinner=False)
def _cached_inf(df: pd.DataFrame) -> dict[str, int]:
    """Membungkus penghitungan nilai ±inf per kolom dengan cache."""
    return count_inf(df)


def _deteksi_info_multisheet(file_obj: Any, filename: str) -> str | None:
    """Mengembalikan pesan info bila file Excel memiliki lebih dari satu sheet."""
    if not filename.lower().endswith(".xlsx"):
        return None
    try:
        if hasattr(file_obj, "seek"):
            file_obj.seek(0)
        with pd.ExcelFile(file_obj, engine="openpyxl") as excel_file:
            sheets = list(excel_file.sheet_names)
    except Exception:
        return None
    finally:
        if hasattr(file_obj, "seek"):
            try:
                file_obj.seek(0)
            except OSError:
                pass

    if len(sheets) > 1:
        daftar = ", ".join(sheets)
        return (
            f"File Excel memiliki {len(sheets)} sheet ({daftar}); "
            f"yang dibaca: '{sheets[0]}'."
        )
    return None


def _init_session_state() -> None:
    """Menyiapkan kunci ``st.session_state`` bila belum ada."""
    defaults: dict[str, Any] = {
        "file_id": None,
        "df_original": None,
        "df_current": None,
        "df_prev": None,
        "history": History(),
        "upload_info": None,
        "last_info": None,
        "last_warning": None,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def _reset_dataset_state() -> None:
    """Mengosongkan state dataset saat file dihapus atau gagal dimuat."""
    st.session_state["file_id"] = None
    st.session_state["df_original"] = None
    st.session_state["df_current"] = None
    st.session_state["df_prev"] = None
    st.session_state["history"] = History()
    st.session_state["upload_info"] = None
    st.session_state["last_info"] = None
    st.session_state["last_warning"] = None


# =============================================================================
# BAGIAN UI STREAMLIT
# =============================================================================


def main() -> None:
    """Menjalankan antarmuka utama Asisten Pembersihan Data."""
    st.set_page_config(
        page_title="Asisten Pembersihan Data — Kelompok 04",
        layout="wide",
    )
    _init_session_state()

    st.title("Asisten Pembersihan Data")
    st.caption(
        "Kelompok 04 — Praktikum Vibe Coding & Prompt Engineering (Topik 3). "
        "Unggah CSV/Excel, tinjau laporan kualitas & outlier, terapkan aksi "
        "pembersihan per kolom, bandingkan hasil, lalu unduh data bersih tanpa kode."
    )

    # -------------------------------------------------------------------------
    # Sidebar: Opsi Pembacaan File (F1)
    # -------------------------------------------------------------------------
    with st.sidebar:
        st.header("Pengaturan Unggah (CSV)")
        sep_opsi = st.selectbox(
            "Pemisah kolom (delimiter)",
            options=["Otomatis", ",", ";", "\\t"],
            index=0,
        )
        desimal_opsi = st.selectbox(
            "Pemisah desimal",
            options=[".", ","],
            index=0,
            help="Pilih koma (,) untuk data angka format Indonesia.",
        )
        encoding_opsi = st.selectbox(
            "Encoding file",
            options=["Otomatis", "utf-8", "utf-8-sig", "cp1252", "latin-1"],
            index=0,
            help="Urutan otomatis: BOM utf-8-sig / utf-8 → cp1252 → latin-1.",
        )

    # -------------------------------------------------------------------------
    # Bagian 1: Unggah File & Pratinjau Data (F1 — src/loader.py)
    # -------------------------------------------------------------------------
    st.header("1. Unggah Dataset & Pratinjau")
    uploaded = st.file_uploader(
        "Unggah file CSV atau Excel (.xlsx)",
        type=["csv", "xlsx"],
    )

    if uploaded is None:
        if st.session_state["file_id"] is not None:
            _reset_dataset_state()
    else:
        file_id = (
            uploaded.name,
            uploaded.size,
            sep_opsi,
            desimal_opsi,
            encoding_opsi,
        )
        if st.session_state["file_id"] != file_id:
            sep_val = None if sep_opsi == "Otomatis" else ("\t" if sep_opsi == "\\t" else sep_opsi)
            enc_val = None if encoding_opsi == "Otomatis" else encoding_opsi
            info_sheet = _deteksi_info_multisheet(uploaded, uploaded.name)
            try:
                df_loaded = load_file(
                    uploaded,
                    uploaded.name,
                    sep=sep_val,
                    decimal=desimal_opsi,
                    encoding=enc_val,
                )
            except LoadError as err:
                _reset_dataset_state()
                st.error(str(err))
                return

            # df_original disimpan sebagai salinan terpisah dan tidak pernah diubah
            st.session_state["file_id"] = file_id
            st.session_state["df_original"] = df_loaded.copy()
            st.session_state["df_current"] = df_loaded.copy()
            st.session_state["df_prev"] = None
            st.session_state["history"] = History()
            st.session_state["upload_info"] = info_sheet
            st.session_state["last_info"] = None
            st.session_state["last_warning"] = None

    if st.session_state["df_current"] is None:
        st.info("Unggah file CSV atau Excel (.xlsx) untuk memulai pemeriksaan dan pembersihan data.")
        return

    if st.session_state["upload_info"]:
        st.info(st.session_state["upload_info"])

    df_original: pd.DataFrame = st.session_state["df_original"]
    df_current: pd.DataFrame = st.session_state["df_current"]

    col_m1, col_m2, col_m3 = st.columns(3)
    col_m1.metric("Jumlah Baris (Saat Ini)", f"{len(df_current):,}")
    col_m2.metric("Jumlah Kolom", f"{len(df_current.columns):,}")
    col_m3.metric("Baris Duplikat", f"{_cached_duplicates(df_current):,}")

    st.caption(f"Menampilkan maksimal {PREVIEW_MAX_ROWS} baris pertama.")
    st.dataframe(df_current.head(PREVIEW_MAX_ROWS), width="stretch")

    # -------------------------------------------------------------------------
    # Bagian 2: Laporan Kualitas & Deteksi Outlier (F2, F3 — src/profiler.py)
    # -------------------------------------------------------------------------
    st.header("2. Laporan Kualitas Data & Deteksi Outlier")
    laporan_sekarang = _cached_profile(df_current)
    st.dataframe(laporan_sekarang, width="stretch")

    inf_counts = _cached_inf(df_current)
    if inf_counts:
        st.warning(
            f"Nilai ±inf terdeteksi (diabaikan di statistik dasar): {inf_counts}"
        )

    with st.expander("Deteksi Outlier Kolom Numerik (F3)"):
        kolom_numerik = _kolom_numerik_riil(df_current)
        if not kolom_numerik:
            st.info("Tidak ada kolom numerik riil yang dapat diperiksa.")
        else:
            c_out1, c_out2, c_out3 = st.columns(3)
            kolom_out = c_out1.selectbox(
                "Kolom numerik", options=kolom_numerik, key="out_det_col"
            )
            metode_out = c_out2.selectbox(
                "Metode", options=["iqr", "zscore"], key="out_det_method"
            )
            default_thr = 1.5 if metode_out == "iqr" else 3.0
            ambang_out = c_out3.number_input(
                "Ambang (threshold)",
                value=default_thr,
                min_value=0.1,
                key=f"out_det_threshold_{metode_out}",
            )
            try:
                mask, lower, upper = detect_outliers(
                    df_current, kolom_out, method=metode_out, threshold=float(ambang_out)
                )
            except (ValueError, KeyError) as err:
                st.error(_format_error(err))
            else:
                n_out = int(mask.sum())
                if math.isfinite(lower) and math.isfinite(upper):
                    st.write(
                        f"Terdeteksi **{n_out:,}** outlier | "
                        f"Batas bawah: `{round(lower, 4)}` | Batas atas: `{round(upper, 4)}`"
                    )
                else:
                    st.write(
                        f"Terdeteksi **{n_out:,}** outlier | "
                        "Batas tidak terdefinisi (tidak ada nilai terhingga pada kolom ini)."
                    )
                catatan_z = _catatan_zscore_data_kecil(
                    df_current, kolom_out, metode_out, float(ambang_out)
                )
                if catatan_z:
                    st.caption(catatan_z)
                if n_out > 0:
                    st.caption(
                        f"Pratinjau maksimal {PREVIEW_DIFF_ROWS} baris outlier yang terdeteksi:"
                    )
                    st.dataframe(
                        df_current.loc[mask].head(PREVIEW_DIFF_ROWS), width="stretch"
                    )

    # -------------------------------------------------------------------------
    # Bagian 3: Pilih Kolom & Aksi Pembersihan (F4 — src/cleaner.py via History)
    # -------------------------------------------------------------------------
    st.header("3. Aksi Pembersihan Data")
    aksi = st.selectbox(
        "Pilih aksi pembersihan",
        options=[
            "impute",
            "drop_duplicates",
            "handle_outliers",
            "standardize_text",
            "convert_type",
        ],
        key="aksi_pilihan",
    )

    kolom_pilihan: str | list[str] | None = None
    params: dict[str, Any] = {}
    aksi_siap = True

    if aksi == "impute":
        kolom_pilihan = st.selectbox(
            "Kolom target", options=df_current.columns.tolist(), key="aksi_impute_col"
        )
        params["strategy"] = st.selectbox(
            "Strategi imputasi",
            options=["mean", "median", "mode", "drop"],
            key="aksi_impute_strategy",
        )
    elif aksi == "drop_duplicates":
        subset = st.multiselect(
            "Subset kolom (kosongkan untuk seluruh kolom)",
            options=df_current.columns.tolist(),
            key="aksi_dup_subset",
        )
        kolom_pilihan = subset if subset else None
        params["subset"] = kolom_pilihan
    elif aksi == "handle_outliers":
        kolom_numerik_aksi = _kolom_numerik_riil(df_current)
        if not kolom_numerik_aksi:
            st.warning("Tidak ada kolom numerik riil untuk penanganan outlier.")
            aksi_siap = False
        else:
            kolom_pilihan = st.selectbox(
                "Kolom numerik", options=kolom_numerik_aksi, key="aksi_out_col"
            )
            c_ao1, c_ao2, c_ao3 = st.columns(3)
            metode_aksi = c_ao1.selectbox(
                "Metode deteksi", options=["iqr", "zscore"], key="aksi_out_method"
            )
            default_thr_aksi = 1.5 if metode_aksi == "iqr" else 3.0
            ambang_aksi = c_ao2.number_input(
                "Ambang (threshold)",
                value=default_thr_aksi,
                min_value=0.1,
                key=f"aksi_out_threshold_{metode_aksi}",
            )
            params["action"] = c_ao3.selectbox(
                "Aksi outlier", options=["cap", "remove"], key="aksi_out_action"
            )
            try:
                mask_aksi, lower_aksi, upper_aksi = detect_outliers(
                    df_current,
                    kolom_pilihan,
                    method=metode_aksi,
                    threshold=float(ambang_aksi),
                )
            except (ValueError, KeyError) as err:
                st.error(_format_error(err))
                aksi_siap = False
            else:
                if not (math.isfinite(lower_aksi) and math.isfinite(upper_aksi)):
                    st.warning(
                        "Batas outlier tidak terdefinisi (kolom tidak memiliki nilai "
                        "terhingga / semua NaN atau ±inf)."
                    )
                    aksi_siap = False
                else:
                    c_b1, c_b2 = st.columns(2)
                    n_langkah = len(st.session_state["history"].steps)
                    kunci_batas = (
                        f"{kolom_pilihan}_{metode_aksi}_{ambang_aksi}_"
                        f"{len(df_current)}_{n_langkah}"
                    )
                    params["lower"] = float(
                        c_b1.number_input(
                            "Batas bawah (lower)",
                            value=float(lower_aksi),
                            key=f"aksi_out_lower_{kunci_batas}",
                        )
                    )
                    params["upper"] = float(
                        c_b2.number_input(
                            "Batas atas (upper)",
                            value=float(upper_aksi),
                            key=f"aksi_out_upper_{kunci_batas}",
                        )
                    )
                    st.caption(
                        f"Terdeteksi {int(mask_aksi.sum()):,} outlier ({metode_aksi}). "
                        "Nilai batas dihitung otomatis dan dapat disesuaikan bila diperlukan."
                    )
                    catatan_z_aksi = _catatan_zscore_data_kecil(
                        df_current, kolom_pilihan, metode_aksi, float(ambang_aksi)
                    )
                    if catatan_z_aksi:
                        st.caption(catatan_z_aksi)
    elif aksi == "standardize_text":
        kolom_pilihan = st.selectbox(
            "Kolom teks", options=df_current.columns.tolist(), key="aksi_text_col"
        )
        params["lower"] = st.checkbox(
            "Ubah ke huruf kecil", value=True, key="aksi_text_lower"
        )
        params["strip"] = st.checkbox(
            "Hapus spasi awal/akhir & spasi ganda", value=True, key="aksi_text_strip"
        )
    elif aksi == "convert_type":
        kolom_pilihan = st.selectbox(
            "Kolom target", options=df_current.columns.tolist(), key="aksi_conv_col"
        )
        params["target"] = st.selectbox(
            "Tipe tujuan",
            options=["int", "float", "datetime", "str"],
            key="aksi_conv_target",
        )

    if st.button("Terapkan Aksi", type="primary", disabled=not aksi_siap):
        df_sebelum = df_current.copy()
        step = Step(action=aksi, column=kolom_pilihan, params=params)
        try:
            df_sesudah = st.session_state["history"].apply(df_current, step)
        except (ValueError, KeyError, TypeError, NotImplementedError) as err:
            st.session_state["last_info"] = None
            st.session_state["last_warning"] = None
            st.error(_format_error(err))
        else:
            pesan = (
                f"Aksi '{aksi}' berhasil diterapkan "
                f"(baris: {len(df_sebelum):,} → {len(df_sesudah):,})."
            )
            peringatan: str | None = None
            if aksi == "convert_type":
                n_gagal = st.session_state["history"].last_failed_count or 0
                if n_gagal > 0:
                    peringatan = (
                        f"Konversi tipe '{params['target']}' pada kolom '{kolom_pilihan}': "
                        f"{n_gagal:,} nilai gagal dikonversi dan diubah menjadi kosong."
                    )
                else:
                    pesan += " Seluruh nilai terisi berhasil dikonversi (0 gagal)."

            st.session_state["df_prev"] = df_sebelum
            st.session_state["df_current"] = df_sesudah
            st.session_state["last_info"] = pesan
            st.session_state["last_warning"] = peringatan
            st.rerun()

    if st.session_state["last_info"]:
        st.success(st.session_state["last_info"])
    if st.session_state["last_warning"]:
        st.warning(st.session_state["last_warning"])

    # -------------------------------------------------------------------------
    # Bagian 4: Pratinjau Sebelum & Sesudah Aksi Terakhir (F5)
    # -------------------------------------------------------------------------
    st.header("4. Pratinjau Sebelum & Sesudah")
    if st.session_state["df_prev"] is None:
        st.caption("Terapkan minimal satu aksi untuk melihat pratinjau sebelum dan sesudah.")
    else:
        c_prev, c_curr = st.columns(2)
        with c_prev:
            st.subheader("Sebelum Aksi Terakhir")
            st.dataframe(st.session_state["df_prev"].head(PREVIEW_DIFF_ROWS), width="stretch")
        with c_curr:
            st.subheader("Sesudah Aksi Terakhir")
            st.dataframe(df_current.head(PREVIEW_DIFF_ROWS), width="stretch")

    # -------------------------------------------------------------------------
    # Bagian 5: Log Langkah & Undo (F5 + Opsional Prioritas 1 — src/history.py)
    # -------------------------------------------------------------------------
    st.header("5. Log Langkah Pembersihan")
    log_items = st.session_state["history"].to_log()
    if not log_items:
        st.caption("Belum ada langkah pembersihan yang diterapkan.")
    else:
        log_tampil = [
            {**item, "parameter": str(item["parameter"])} for item in log_items
        ]
        st.dataframe(pd.DataFrame(log_tampil), width="stretch")
        if st.button("Undo Langkah Terakhir"):
            try:
                st.session_state["df_current"] = st.session_state["history"].undo()
                st.session_state["df_prev"] = None
                st.session_state["last_info"] = "Langkah terakhir berhasil dibatalkan."
                st.session_state["last_warning"] = None
                st.rerun()
            except IndexError as err:
                st.warning(str(err))

    # -------------------------------------------------------------------------
    # Bagian 6: Perbandingan Laporan Kualitas Sebelum vs Sesudah (AC2 — src/compare.py)
    # -------------------------------------------------------------------------
    st.header("6. Perbandingan Kualitas Sebelum vs Sesudah")
    st.subheader("Ringkasan Tingkat Dataset")
    st.dataframe(compare_summary(df_original, df_current), width="stretch")

    st.subheader("Perbandingan Per Kolom")
    laporan_awal = _cached_profile(df_original)
    st.dataframe(
        compare_reports(laporan_awal, laporan_sekarang),
        width="stretch",
    )

    # -------------------------------------------------------------------------
    # Bagian 7: Unduh Data Bersih CSV & Skrip Pandas (F6 + Opsional Prioritas 1)
    # -------------------------------------------------------------------------
    st.header("7. Unduh Hasil")
    c_dl1, c_dl2 = st.columns(2)
    with c_dl1:
        csv_bytes = df_current.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="Unduh Data Bersih (CSV)",
            data=csv_bytes,
            file_name="data_bersih.csv",
            mime="text/csv",
        )
    with c_dl2:
        script_text = st.session_state["history"].to_pandas_script()
        st.download_button(
            label="Unduh Skrip Pandas (.py)",
            data=script_text.encode("utf-8"),
            file_name="cleaning_pipeline.py",
            mime="text/x-python",
        )


if __name__ == "__main__":
    main()
