"""Entry point Streamlit untuk aplikasi Asisten Pembersihan Data (Kelompok 04).

Tahap 1 Integrasi (Issue #17):
- Modul asli terintegrasi: ``src/loader.py``, ``src/cleaner.py`` (via ``src/history.py``),
  dan ``src/history.py``.
- Modul masih menggunakan stub sementara (menunggu Issue #12–#14):
  ``src/profiler.py`` dan ``src/compare.py``.
"""

from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st

from src.history import History, Step
from src.loader import LoadError, load_file

PREVIEW_MAX_ROWS = 100
PREVIEW_DIFF_ROWS = 20

KOLOM_LAPORAN = [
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


# =============================================================================
# STUB SEMENTARA (hanya untuk profiler & compare — menunggu Issue #12–#14)
# =============================================================================


def _stub_profile_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Stub untuk ``src.profiler.profile_columns`` dengan skema kolom tetap."""
    baris = [
        {
            "kolom": col,
            "dtype": str(df[col].dtype),
            "n_missing": int(df[col].isna().sum()),
            "pct_missing": round(float(df[col].isna().mean() * 100), 2) if len(df) else 0.0,
            "n_unique": int(df[col].nunique(dropna=True)),
            "mean": None,
            "median": None,
            "std": None,
            "min": None,
            "max": None,
        }
        for col in df.columns
    ]
    return pd.DataFrame(baris, columns=KOLOM_LAPORAN)


def _stub_count_duplicates(df: pd.DataFrame) -> int:
    """Stub untuk ``src.profiler.count_duplicates``."""
    return 0


def _stub_detect_outliers(
    df: pd.DataFrame,
    col: str,
    method: str = "iqr",
    threshold: float = 1.5,
) -> tuple[pd.Series, float, float]:
    """Stub untuk ``src.profiler.detect_outliers``."""
    mask = pd.Series(False, index=df.index, dtype=bool)
    return mask, 0.0, 0.0


def _stub_compare_reports(
    before: pd.DataFrame, after: pd.DataFrame
) -> pd.DataFrame:
    """Stub untuk ``src.compare.compare_reports``."""
    return pd.DataFrame(
        {
            "kolom": before["kolom"],
            "missing_sebelum": before["n_missing"],
            "missing_sesudah": after["n_missing"],
            "selisih_missing": after["n_missing"] - before["n_missing"],
        }
    )


# =============================================================================
# HELPER CACHE & STATE
# =============================================================================


@st.cache_data(show_spinner=False)
def _cached_profile(df: pd.DataFrame) -> pd.DataFrame:
    """Membungkus profiling dengan cache agar dataset hingga 50.000 baris lancar."""
    return _stub_profile_columns(df)


def _init_session_state() -> None:
    """Menyiapkan kunci ``st.session_state`` bila belum ada."""
    defaults: dict[str, Any] = {
        "file_id": None,
        "df_original": None,
        "df_current": None,
        "df_prev": None,
        "history": History(),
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
        "Integrasi Tahap 1: loader, cleaner (5 aksi), dan history sudah aktif; "
        "profiler & compare masih menggunakan stub sementara."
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
            st.session_state["last_info"] = None
            st.session_state["last_warning"] = None

    if st.session_state["df_current"] is None:
        st.info("Unggah file CSV atau Excel (.xlsx) untuk memulai pemeriksaan dan pembersihan data.")
        return

    df_original: pd.DataFrame = st.session_state["df_original"]
    df_current: pd.DataFrame = st.session_state["df_current"]

    col_m1, col_m2, col_m3 = st.columns(3)
    col_m1.metric("Jumlah Baris (Saat Ini)", f"{len(df_current):,}")
    col_m2.metric("Jumlah Kolom", f"{len(df_current.columns):,}")
    col_m3.metric("Baris Duplikat (Stub)", f"{_stub_count_duplicates(df_current):,}")

    st.caption(f"Menampilkan maksimal {PREVIEW_MAX_ROWS} baris pertama.")
    st.dataframe(df_current.head(PREVIEW_MAX_ROWS), width="stretch")

    # -------------------------------------------------------------------------
    # Bagian 2: Laporan Kualitas & Deteksi Outlier (F2, F3 — Stub)
    # -------------------------------------------------------------------------
    st.header("2. Laporan Kualitas Data & Deteksi Outlier (Stub)")
    laporan_sekarang = _cached_profile(df_current)
    st.dataframe(laporan_sekarang, width="stretch")

    with st.expander("Deteksi Outlier Kolom Numerik (F3 — Stub)"):
        kolom_numerik = df_current.select_dtypes(include="number").columns.tolist()
        if not kolom_numerik:
            st.info("Tidak ada kolom numerik yang terdeteksi.")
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
            mask, lower, upper = _stub_detect_outliers(
                df_current, kolom_out, method=metode_out, threshold=float(ambang_out)
            )
            st.write(
                f"Terdeteksi **{int(mask.sum())}** outlier (stub) | "
                f"Batas bawah: `{lower}` | Batas atas: `{upper}`"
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
        kolom_numerik_aksi = df_current.select_dtypes(include="number").columns.tolist()
        if not kolom_numerik_aksi:
            st.warning("Tidak ada kolom numerik untuk penanganan outlier.")
            aksi_siap = False
        else:
            kolom_pilihan = st.selectbox(
                "Kolom numerik", options=kolom_numerik_aksi, key="aksi_out_col"
            )
            c_ao1, c_ao2, c_ao3 = st.columns(3)
            metode_aksi = c_ao1.selectbox(
                "Metode deteksi (Stub)", options=["iqr", "zscore"], key="aksi_out_method"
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
            _, lower_aksi, upper_aksi = _stub_detect_outliers(
                df_current,
                kolom_pilihan,
                method=metode_aksi,
                threshold=float(ambang_aksi),
            )
            c_b1, c_b2 = st.columns(2)
            kunci_batas = f"{kolom_pilihan}_{metode_aksi}_{ambang_aksi}"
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
                "Nilai awal batas berasal dari deteksi outlier (stub) dan dapat "
                "disesuaikan manual untuk pengujian aksi outlier asli."
            )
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
            st.error(str(err))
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
    # Bagian 6: Perbandingan Laporan Kualitas Sebelum vs Sesudah (AC2 — Stub)
    # -------------------------------------------------------------------------
    st.header("6. Perbandingan Kualitas Sebelum vs Sesudah (Stub)")
    laporan_awal = _cached_profile(df_original)
    st.dataframe(
        _stub_compare_reports(laporan_awal, laporan_sekarang),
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
