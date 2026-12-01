"""Tes helper tombol "Terapkan" saran Kora AI di app.py (tanpa menjalankan UI)."""

import math

import numpy as np
import pandas as pd
import pytest

import app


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
