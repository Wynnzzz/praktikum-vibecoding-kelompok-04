"""Tes helper dan perilaku Undo tombol "Terapkan" saran Kora AI di app.py."""

import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

import app

APP_FILE = str(Path(__file__).resolve().parent.parent / "app.py")


def test_langkah_handle_outliers_menghitung_batas_iqr():
    df = pd.DataFrame({"harga": [10.0, 20.0, 30.0, 25.0, 1000.0]})
    step = app._langkah_dari_saran(
        {"kolom": "harga", "aksi": "handle_outliers", "parameter": {"action": "cap"}}, df
    )
    assert step.column == "harga"
    assert step.params["action"] == "cap"
    assert math.isfinite(step.params["lower"]) and math.isfinite(step.params["upper"])
    assert step.params["upper"] < 1000.0


@pytest.mark.parametrize(
    "nilai", [[np.nan, np.nan, np.nan], [np.inf, -np.inf, np.nan]]
)
def test_langkah_handle_outliers_batas_tak_terhingga_ditolak(nilai):
    df = pd.DataFrame({"x": nilai})
    with pytest.raises(ValueError, match="tidak dapat dihitung"):
        app._langkah_dari_saran(
            {"kolom": "x", "aksi": "handle_outliers", "parameter": {"action": "cap"}}, df
        )


def test_langkah_kolom_bernama_angka_dicocokkan():
    df = pd.DataFrame({2024: ["A", "a"]})
    step = app._langkah_dari_saran(
        {"kolom": "2024", "aksi": "standardize_text", "parameter": {}}, df
    )
    assert step.column == 2024


def test_langkah_drop_duplicates_seluruh_kolom():
    step = app._langkah_dari_saran(
        {"kolom": "(semua)", "aksi": "drop_duplicates", "parameter": {}},
        pd.DataFrame({"a": [1, 1]}),
    )
    assert step.column is None and step.params == {"subset": None}


def test_langkah_kolom_tidak_ada_ditolak():
    with pytest.raises(ValueError, match="tidak ditemukan"):
        app._langkah_dari_saran(
            {"kolom": "hilang", "aksi": "impute", "parameter": {"strategy": "mode"}},
            pd.DataFrame({"a": [1]}),
        )


def test_minta_rekomendasi_ai_meneruskan_label_model(monkeypatch):
    from src import llm_suggest

    def _palsu(laporan, **kwargs):
        return {
            "source": "llm",
            "summary": "ok",
            "suggestions": [],
            "notice": None,
            "model": "google / model-uji",
        }

    monkeypatch.setattr(llm_suggest, "suggest_cleaning", _palsu)
    laporan = pd.DataFrame({"kolom": ["x"], "dtype": ["float64"]})
    hasil = app._minta_rekomendasi_ai(laporan, n_rows=1, n_duplicates=0, inf_counts={})
    assert hasil["source"] == "llm"
    assert hasil["model"] == "google / model-uji"


def test_pulihkan_saran_setelah_undo_dari_stack_dan_fallback():
    saran_awal = {
        "source": "llm",
        "summary": "2 saran",
        "model": "google / gemini-3.5-flash-lite",
        "suggestions": [
            {"kolom": "(semua)", "aksi": "drop_duplicates", "parameter": {}},
            {"kolom": "umur", "aksi": "impute", "parameter": {"strategy": "median"}},
        ],
        "notice": None,
    }
    stack = [saran_awal]

    # Stack berisi snapshot -> pulihkan penuh beserta model & notice pembatalan
    dipulihkan = app._pulihkan_saran_setelah_undo(None, stack)
    assert dipulihkan is not None
    assert len(dipulihkan["suggestions"]) == 2
    assert dipulihkan["model"] == "google / gemini-3.5-flash-lite"
    assert dipulihkan["notice"] == app._NOTICE_SARAN_UNDO
    assert stack == []

    # Stack kosong tetapi saran_kini masih ada -> pertahankan saran_kini
    dipertahankan = app._pulihkan_saran_setelah_undo(saran_awal, [])
    assert dipertahankan is not None
    assert len(dipertahankan["suggestions"]) == 2
    assert dipertahankan["notice"] == app._NOTICE_SARAN_UNDO

    # Keduanya kosong -> None
    assert app._pulihkan_saran_setelah_undo(None, [None]) is None


def test_apptest_undo_memulihkan_sisa_saran_ai_tanpa_panggil_llm_ulang(monkeypatch):
    """Regresi Issue #58: 2 saran -> Terapkan saran 1 -> Undo memulihkan kedua saran."""
    from src import llm_suggest

    panggilan = {"count": 0}

    def _mock_suggest(laporan, **kwargs):
        panggilan["count"] += 1
        return {
            "source": "llm",
            "summary": "2 saran",
            "model": "google / model-uji",
            "suggestions": [
                {
                    "kolom": "(semua)",
                    "aksi": "drop_duplicates",
                    "parameter": {},
                    "rekomendasi": "Seluruh kolom",
                    "alasan": "Ada duplikat.",
                },
                {
                    "kolom": "umur",
                    "aksi": "impute",
                    "parameter": {"strategy": "median"},
                    "rekomendasi": "Strategi: Nilai Tengah (Median)",
                    "alasan": "Ada nilai kosong.",
                },
            ],
            "notice": None,
        }

    monkeypatch.setattr(llm_suggest, "suggest_cleaning", _mock_suggest)

    df = pd.DataFrame(
        {"kota": ["Jakarta", "Jakarta", "Bandung"], "umur": [20.0, 20.0, np.nan]}
    )
    at = AppTest.from_file(APP_FILE, default_timeout=30).run()
    at.session_state["df_original"] = df.copy()
    at.session_state["df_current"] = df.copy()
    at.run()

    [b for b in at.button if b.label == "Minta Rekomendasi Pembersihan AI"][0].click().run()
    assert not at.exception
    assert panggilan["count"] == 1
    assert len(at.session_state["ai_suggestion"]["suggestions"]) == 2

    # Terapkan saran 1 (drop_duplicates) -> sisa 1 saran, baris 3 -> 2
    at.button(key="btn_ai_apply_1").click().run()
    assert not at.exception
    assert len(at.session_state["df_current"]) == 2
    assert len(at.session_state["ai_suggestion"]["suggestions"]) == 1

    # Undo -> baris kembali 3, kedua saran pulih, model terjaga, LLM tidak dipanggil ulang
    [b for b in at.button if b.label == "Undo Langkah Terakhir"][0].click().run()
    assert not at.exception
    assert len(at.session_state["df_current"]) == 3
    assert panggilan["count"] == 1
    saran_pulih = at.session_state["ai_suggestion"]
    assert saran_pulih is not None
    assert [s["aksi"] for s in saran_pulih["suggestions"]] == [
        "drop_duplicates",
        "impute",
    ]
    assert saran_pulih["model"] == "google / model-uji"
    assert saran_pulih["notice"] == app._NOTICE_SARAN_UNDO
    assert any(app._NOTICE_SARAN_UNDO in i.value for i in at.info)


def test_apptest_undo_memulihkan_saran_tunggal_yang_sempat_kosong(monkeypatch):
    """Regresi Issue #58: 1 saran -> Terapkan (ai_suggestion jadi None) -> Undo pulihkan."""
    from src import llm_suggest

    def _mock_satu(laporan, **kwargs):
        return {
            "source": "llm",
            "summary": "1 saran",
            "model": "google / model-uji",
            "suggestions": [
                {
                    "kolom": "(semua)",
                    "aksi": "drop_duplicates",
                    "parameter": {},
                    "rekomendasi": "Seluruh kolom",
                    "alasan": "Ada duplikat.",
                }
            ],
            "notice": None,
        }

    monkeypatch.setattr(llm_suggest, "suggest_cleaning", _mock_satu)

    df = pd.DataFrame({"a": [1, 1, 2]})
    at = AppTest.from_file(APP_FILE, default_timeout=30).run()
    at.session_state["df_original"] = df.copy()
    at.session_state["df_current"] = df.copy()
    at.run()

    [b for b in at.button if b.label == "Minta Rekomendasi Pembersihan AI"][0].click().run()
    at.button(key="btn_ai_apply_1").click().run()
    assert not at.exception
    assert at.session_state["ai_suggestion"] is None

    [b for b in at.button if b.label == "Undo Langkah Terakhir"][0].click().run()
    assert not at.exception
    assert len(at.session_state["df_current"]) == 3
    saran_pulih = at.session_state["ai_suggestion"]
    assert saran_pulih is not None
    assert len(saran_pulih["suggestions"]) == 1
    assert saran_pulih["suggestions"][0]["aksi"] == "drop_duplicates"
    assert saran_pulih["notice"] == app._NOTICE_SARAN_UNDO


def test_apptest_undo_aksi_manual_mempertahankan_saran_ai_terbaru(monkeypatch):
    """Regresi Issue #58: aksi manual dulu -> minta saran AI -> Undo pertahankan saran AI."""
    from src import llm_suggest

    def _mock_saran(laporan, **kwargs):
        return {
            "source": "llm",
            "summary": "1 saran",
            "model": "google / model-uji",
            "suggestions": [
                {
                    "kolom": "umur",
                    "aksi": "impute",
                    "parameter": {"strategy": "median"},
                    "rekomendasi": "Strategi: Nilai Tengah (Median)",
                    "alasan": "Ada nilai kosong.",
                }
            ],
            "notice": None,
        }

    monkeypatch.setattr(llm_suggest, "suggest_cleaning", _mock_saran)

    df = pd.DataFrame(
        {"kota": ["Jakarta", "Jakarta", "Bandung"], "umur": [20.0, 20.0, np.nan]}
    )
    at = AppTest.from_file(APP_FILE, default_timeout=30).run()
    at.session_state["df_original"] = df.copy()
    at.session_state["df_current"] = df.copy()
    at.run()

    # Terapkan aksi manual (drop_duplicates) saat ai_suggestion masih None
    at.selectbox(key="aksi_pilihan").select("drop_duplicates").run()
    [b for b in at.button if b.label == "Terapkan Aksi"][0].click().run()
    assert not at.exception
    assert len(at.session_state["df_current"]) == 2

    # Baru minta saran AI -> lalu Undo aksi manual
    [b for b in at.button if b.label == "Minta Rekomendasi Pembersihan AI"][0].click().run()
    assert at.session_state["ai_suggestion"] is not None
    [b for b in at.button if b.label == "Undo Langkah Terakhir"][0].click().run()
    assert not at.exception
    assert len(at.session_state["df_current"]) == 3
    saran_kini = at.session_state["ai_suggestion"]
    assert saran_kini is not None
    assert len(saran_kini["suggestions"]) == 1
    assert saran_kini["notice"] == app._NOTICE_SARAN_UNDO


def test_sinkronkan_secrets_llm_top_level_dan_whitelist(monkeypatch):
    """Kunci top-level di st.secrets disalin ke os.environ; kunci non-whitelist diabaikan."""
    import os

    for k in ("LLM_PROVIDER", "LLM_API_KEY", "LLM_MODEL", "SECRET_LAIN"):
        monkeypatch.delenv(k, raising=False)

    app._sinkronkan_secrets_llm(
        {
            "LLM_PROVIDER": " google ",
            "LLM_API_KEY": " kunci-uji-lokal ",
            "LLM_MODEL": "gemini-3.5-flash-lite",
            "SECRET_LAIN": "jangan-disalin",
        }
    )

    assert os.environ["LLM_PROVIDER"] == "google"
    assert os.environ["LLM_API_KEY"] == "kunci-uji-lokal"
    assert os.environ["LLM_MODEL"] == "gemini-3.5-flash-lite"
    assert "SECRET_LAIN" not in os.environ


def test_sinkronkan_secrets_llm_blok_nested_dan_tidak_timpa_env(monkeypatch):
    """Mendukung blok [llm] dan tidak menimpa variabel lingkungan yang sudah terisi."""
    import os

    monkeypatch.setenv("LLM_MODEL", "model-dari-env")
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    monkeypatch.delenv("LLM_API_KEY", raising=False)

    app._sinkronkan_secrets_llm(
        {
            "llm": {
                "LLM_PROVIDER": "google",
                "LLM_API_KEY": "kunci-uji-nested",
                "LLM_MODEL": "model-dari-secrets",
            }
        }
    )

    assert os.environ["LLM_PROVIDER"] == "google"
    assert os.environ["LLM_API_KEY"] == "kunci-uji-nested"
    assert os.environ["LLM_MODEL"] == "model-dari-env"


def test_sinkronkan_secrets_llm_aman_tanpa_file_secrets(monkeypatch):
    """Tidak melempar error jika secrets.toml lokal tidak ada."""
    import os

    for k in ("LLM_PROVIDER", "LLM_API_KEY", "LLM_MODEL"):
        monkeypatch.delenv(k, raising=False)

    class _SecretsKosong:
        def get(self, _kunci, _default=None):
            raise FileNotFoundError("No secrets found")

    app._sinkronkan_secrets_llm(_SecretsKosong())

    assert "LLM_API_KEY" not in os.environ
    assert "LLM_MODEL" not in os.environ
