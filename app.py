"""Entry point Streamlit untuk aplikasi Asisten Pembersihan Data (Kelompok 04).

Integrasi penuh seluruh modul inti (F1–F6 + AC2) dengan pengalaman visual
bertema laut pastel hangat dan maskot ikan kecil **Kora** yang bereaksi
langsung terhadap skor kejernihan data:
- ``src/loader.py`` (unggah CSV/Excel, encoding, delimiter, desimal koma)
- ``src/profiler.py`` (laporan kualitas per kolom, duplikat, deteksi ±inf & outlier)
- ``src/cleaner.py`` (5 aksi pembersihan murni, dijalankan melalui ``src/history.py``)
- ``src/history.py`` (log langkah, undo, ekspor skrip pandas)
- ``src/compare.py`` (ringkasan & perbandingan kualitas sebelum vs sesudah)
"""

from __future__ import annotations

import base64
from collections.abc import Mapping
import copy
import html
import importlib
import math
import os
import re
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from pandas.api.types import is_bool_dtype, is_complex_dtype, is_numeric_dtype
import streamlit as st

from src.compare import compare_reports, compare_summary
from src.date_formats import detect_date_formats
from src.history import History, Step
from src.loader import LoadError, load_file
from src.profiler import count_duplicates, count_inf, detect_outliers, profile_columns

PREVIEW_MAX_ROWS = 100
PREVIEW_DIFF_ROWS = 20
ASSETS_DIR = Path(__file__).resolve().parent / "assets"

_MASCOT_FILES: dict[str, str] = {
    "sapa": "maskot_sapa.jpg",
    "periksa": "maskot_periksa.jpg",
    "bersih": "maskot_bersih.jpg",
    "kaget": "maskot_kaget.jpg",
    "rayakan": "maskot_rayakan.jpg",
}

_LABEL_AKSI: dict[str, str] = {
    "impute": "Imputasi Nilai Kosong (Impute)",
    "drop_duplicates": "Hapus Baris Duplikat (Drop Duplicates)",
    "handle_outliers": "Tangani Outlier (Handle Outliers)",
    "standardize_text": "Standarisasi Teks (Standardize Text)",
    "convert_type": "Konversi Tipe Data (Convert Type)",
}

_LABEL_STRATEGI_IMPUTE: dict[str, str] = {
    "mean": "Rata-rata (Mean)",
    "median": "Nilai Tengah (Median)",
    "mode": "Nilai Terbanyak (Mode)",
    "drop": "Hapus Baris Kosong (Drop)",
}

_LABEL_METODE_OUTLIER: dict[str, str] = {
    "iqr": "IQR (Interquartile Range)",
    "zscore": "Z-Score",
}

_LABEL_AKSI_OUTLIER: dict[str, str] = {
    "cap": "Potong ke Batas (Cap)",
    "remove": "Hapus Baris Outlier (Remove)",
}

_LABEL_TIPE_KONVERSI: dict[str, str] = {
    "int": "Bilangan Bulat (Int)",
    "float": "Bilangan Desimal (Float)",
    "datetime": "Tanggal & Waktu (Datetime)",
    "str": "Teks (String)",
}

_LABEL_SEP: dict[str, str] = {
    "Otomatis": "Otomatis",
    ",": "Koma (,)",
    ";": "Titik Koma (;)",
    "\\t": "Tab (\\t)",
}

_LABEL_DESIMAL: dict[str, str] = {
    ".": "Titik (.) — Standar",
    ",": "Koma (,) — Format Indonesia",
}

_LABEL_ENCODING: dict[str, str] = {
    "Otomatis": "Otomatis (UTF-8 → CP1252 → Latin-1)",
    "utf-8": "UTF-8",
    "utf-8-sig": "UTF-8 dengan BOM",
    "cp1252": "Windows-1252 (CP1252)",
    "latin-1": "Latin-1 (ISO-8859-1)",
}

_CONFIG_KOLOM_PROFIL: dict[str, str] = {
    "kolom": "Kolom",
    "dtype": "Tipe Data",
    "n_missing": "Jumlah Kosong",
    "pct_missing": "% Kosong",
    "n_unique": "Nilai Unik",
    "mean": "Rata-rata",
    "median": "Median",
    "std": "Std Dev",
    "min": "Min",
    "max": "Maks",
}

_CONFIG_KOLOM_LOG: dict[str, str] = {
    "no": "No",
    "waktu": "Waktu",
    "aksi": "Aksi",
    "kolom": "Kolom",
    "parameter": "Parameter",
    "baris_sebelum": "Baris Awal",
    "baris_sesudah": "Baris Akhir",
}

_CONFIG_KOLOM_RINGKASAN: dict[str, str] = {
    "metrik": "Metrik",
    "sebelum": "Sebelum",
    "sesudah": "Sesudah",
    "selisih": "Selisih",
}

_CONFIG_KOLOM_PERBANDINGAN: dict[str, str] = {
    "kolom": "Kolom",
    "dtype_sebelum": "Tipe Awal",
    "dtype_sesudah": "Tipe Akhir",
    "n_missing_sebelum": "Kosong Awal",
    "n_missing_sesudah": "Kosong Akhir",
    "selisih_missing": "Δ Kosong",
    "pct_missing_sebelum": "% Kosong Awal",
    "pct_missing_sesudah": "% Kosong Akhir",
    "selisih_pct_missing": "Δ % Kosong",
    "n_unique_sebelum": "Unik Awal",
    "n_unique_sesudah": "Unik Akhir",
    "selisih_unique": "Δ Unik",
    "mean_sebelum": "Rata-rata Awal",
    "mean_sesudah": "Rata-rata Akhir",
    "selisih_mean": "Δ Rata-rata",
    "status": "Status",
}

_OCEAN_THEME_CSS = """
<style>
/* Tema visual buku cerita laut pastel hangat — 100% lokal tanpa URL eksternal */
[data-testid="stAppViewContainer"] {
    background: linear-gradient(180deg, #FFFBF4 0%, #F4FBFC 52%, #FFFBF4 100%);
}

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #E5F3F8 0%, #F2F9FB 68%, #FFF7F0 100%);
    border-right: 1px solid #C9E2ED;
}

.block-container {
    padding-top: 1.6rem;
    padding-bottom: 3rem;
}

/* --- 1. Storybook Welcome Stage (sebelum unggah) --- */
.kora-welcome {
    position: relative;
    overflow: hidden;
    text-align: center;
    padding: 2.2rem 2rem 3.4rem 2rem;
    margin-bottom: 1.4rem;
    border-radius: 26px;
    border: 1px solid #C2E0EC;
    background: radial-gradient(circle at 50% 24%, #FFFFFF 0%, #FFFBF4 44%, #E6F4F9 100%);
    box-shadow: 0 12px 32px rgba(23, 54, 79, 0.08);
}

.kora-welcome-avatar {
    position: relative;
    z-index: 2;
    width: 192px;
    height: 192px;
    margin: 0 auto 1rem auto;
    border-radius: 50%;
    padding: 6px;
    background: linear-gradient(135deg, #FFFBF4 0%, #D9F0F7 100%);
    border: 3px solid #A9D6E8;
    box-shadow: 0 10px 26px rgba(23, 54, 79, 0.12);
    animation: koraFloat 4s ease-in-out infinite;
}

.kora-welcome-avatar img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    border-radius: 50%;
    display: block;
}

.kora-welcome .kora-welcome-title {
    position: relative;
    z-index: 2;
    margin: 0.25rem auto 0.55rem auto !important;
    padding: 0 !important;
    text-align: center !important;
    font-family: Georgia, "Times New Roman", serif;
    font-size: 2.15rem;
    font-weight: 700;
    color: #17364F;
    letter-spacing: -0.01em;
}

.kora-welcome .kora-welcome-sub {
    position: relative;
    z-index: 2;
    width: 100%;
    max-width: 660px;
    margin: 0 auto 1.45rem auto !important;
    text-align: center !important;
    font-size: 1rem;
    color: #2E5470;
    line-height: 1.55;
}

.kora-journey-grid {
    position: relative;
    z-index: 2;
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 0.9rem;
    max-width: 860px;
    margin: 0 auto;
    text-align: left;
}

.kora-journey-card {
    padding: 0.9rem 1rem;
    border-radius: 16px;
    background: rgba(255, 251, 244, 0.88);
    border: 1px solid #CAE4EE;
    backdrop-filter: blur(4px);
}

.kora-journey-num {
    display: inline-block;
    font-size: 0.72rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: #C94837;
    margin-bottom: 0.25rem;
}

.kora-journey-card h4 {
    margin: 0 0 0.25rem 0;
    font-size: 0.95rem;
    color: #17364F;
}

.kora-journey-card p {
    margin: 0;
    font-size: 0.83rem;
    color: #395D78;
    line-height: 1.4;
}

/* --- 2. Live Ocean Clarity Aquarium Stage (setelah unggah) --- */
.kora-stage-ocean {
    position: relative;
    overflow: hidden;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1.5rem;
    padding: 1.45rem 1.75rem 3rem 1.75rem;
    margin-bottom: 1.25rem;
    border-radius: 24px;
    border: 1.5px solid #BBDCE9;
    box-shadow: 0 10px 28px rgba(23, 54, 79, 0.08);
    transition: background 0.4s ease;
}

.kora-tier-keruh {
    background: linear-gradient(135deg, #EAE9DF 0%, #F8F3E8 52%, #E2ECEC 100%);
    border-color: #D5CBB8;
}

.kora-tier-sedang {
    background: linear-gradient(135deg, #DDF1F8 0%, #FFFBF4 56%, #E5F6FA 100%);
    border-color: #B4DAE8;
}

.kora-tier-jernih {
    background: linear-gradient(135deg, #CBF1EE 0%, #F4FEFD 50%, #FFF4DC 100%);
    border-color: #8FD5CE;
}

.kora-tier-kaget {
    background: linear-gradient(135deg, #FDE8E2 0%, #FFFBF4 55%, #E7F3F8 100%);
    border-color: #EFA898;
}

.kora-aquarium-avatar {
    position: relative;
    z-index: 2;
    flex: 0 0 auto;
    width: 172px;
    height: 172px;
    border-radius: 50%;
    padding: 5px;
    background: #FFFBF4;
    border: 3px solid #A8D5E7;
    box-shadow: 0 8px 22px rgba(23, 54, 79, 0.13);
    animation: koraFloat 3.8s ease-in-out infinite;
}

.kora-tier-kaget .kora-aquarium-avatar {
    border-color: #E8826E;
    animation: koraWiggle 0.7s ease-in-out 1;
}

.kora-tier-jernih .kora-aquarium-avatar {
    border-color: #6CC7BC;
    box-shadow: 0 8px 24px rgba(32, 146, 134, 0.18);
}

.kora-aquarium-avatar img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    border-radius: 50%;
    display: block;
}

.kora-aquarium-center {
    position: relative;
    z-index: 2;
    flex: 1 1 auto;
    min-width: 0;
}

.kora-pill-badge {
    display: inline-block;
    padding: 0.26rem 0.8rem;
    margin-bottom: 0.45rem;
    border-radius: 999px;
    font-size: 0.78rem;
    font-weight: 700;
    letter-spacing: 0.02em;
    color: #17364F;
    background: rgba(255, 255, 255, 0.78);
    border: 1px solid #B4DAE8;
}

.kora-tier-kaget .kora-pill-badge {
    background: #FDE0D8;
    border-color: #EFA898;
    color: #8F2B1D;
}

.kora-tier-jernih .kora-pill-badge {
    background: #D4F5EE;
    border-color: #88D1C7;
    color: #115249;
}

.kora-aquarium-title {
    margin: 0 0 0.35rem 0;
    font-family: Georgia, "Times New Roman", serif;
    font-size: 1.75rem;
    font-weight: 700;
    color: #17364F;
    line-height: 1.2;
}

.kora-aquarium-msg {
    margin: 0 0 0.85rem 0;
    font-size: 0.95rem;
    color: #294E6B;
    line-height: 1.5;
}

.kora-bubbles-row {
    display: flex;
    flex-wrap: wrap;
    gap: 0.45rem;
}

.kora-chip {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    padding: 0.28rem 0.72rem;
    border-radius: 999px;
    font-size: 0.8rem;
    font-weight: 600;
    border: 1px solid transparent;
}

.kora-chip-warn {
    background: rgba(232, 93, 74, 0.12);
    border-color: rgba(232, 93, 74, 0.35);
    color: #9A2F20;
}

.kora-chip-ok {
    background: rgba(38, 152, 138, 0.13);
    border-color: rgba(38, 152, 138, 0.35);
    color: #11584E;
}

.kora-chip-info {
    background: rgba(45, 132, 173, 0.11);
    border-color: rgba(45, 132, 173, 0.28);
    color: #184A69;
}

.kora-gauge-box {
    position: relative;
    z-index: 2;
    flex: 0 0 auto;
    text-align: center;
    padding: 0.65rem 0.9rem;
    border-radius: 18px;
    background: rgba(255, 251, 244, 0.82);
    border: 1px solid rgba(173, 214, 230, 0.8);
    min-width: 146px;
}

.kora-gauge-caption {
    font-size: 0.76rem;
    font-weight: 700;
    color: #2B5370;
    margin-top: 0.15rem;
}

.kora-gauge-delta {
    display: inline-block;
    margin-top: 0.25rem;
    padding: 0.12rem 0.5rem;
    border-radius: 999px;
    font-size: 0.74rem;
    font-weight: 700;
    background: #D4F5EE;
    color: #11584E;
}

/* Ombak SVG & gelembung animasi lembut */
.kora-wave-layer {
    position: absolute;
    left: 0;
    bottom: 0;
    width: 100%;
    height: 40px;
    pointer-events: none;
    z-index: 1;
}

.kora-bubble-dec {
    position: absolute;
    border-radius: 50%;
    background: radial-gradient(circle at 30% 30%, rgba(255,255,255,0.9), rgba(137,207,240,0.22));
    border: 1px solid rgba(255,255,255,0.75);
    pointer-events: none;
    z-index: 1;
    animation: bubbleRise 6.5s ease-in-out infinite;
}

/* --- 3. Panel Reaksi Aksi & Kartu Visualisasi Data --- */
.kora-reaction-card {
    display: flex;
    align-items: center;
    gap: 1.1rem;
    padding: 0.9rem 1.2rem;
    margin: 0.85rem 0 0.75rem 0;
    border-radius: 18px;
    border: 1.5px solid #B7DCEB;
    background: linear-gradient(135deg, #EEF9FC 0%, #FFFBF4 100%);
}

.kora-reaction-card.kora-reaction-kaget {
    background: linear-gradient(135deg, #FFF0EB 0%, #FFFBF4 100%);
    border-color: #F0AC9C;
}

.kora-reaction-card.kora-reaction-rayakan {
    background: linear-gradient(135deg, #E5F8F5 0%, #FFF8E6 100%);
    border-color: #93D6CC;
}

.kora-reaction-card img {
    width: 96px;
    height: 96px;
    border-radius: 50%;
    object-fit: cover;
    border: 2.5px solid #AED8E8;
    background: #FFFBF4;
    flex: 0 0 auto;
}

.kora-reaction-kaget img {
    border-color: #E8826E;
}

.kora-reaction-title {
    font-size: 1rem;
    font-weight: 700;
    color: #17364F;
    margin-bottom: 0.2rem;
}

.kora-reaction-body {
    font-size: 0.9rem;
    color: #2E526D;
    line-height: 1.45;
}

.kora-viz-card {
    padding: 1rem 1.25rem;
    margin: 0.5rem 0 1rem 0;
    border-radius: 18px;
    background: #FFFFFF;
    border: 1px solid #D1E7F0;
    box-shadow: 0 4px 14px rgba(23, 54, 79, 0.04);
}

.kora-viz-head {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    gap: 0.5rem;
    margin-bottom: 0.75rem;
}

.kora-viz-title {
    font-size: 0.98rem;
    font-weight: 700;
    color: #17364F;
}

.kora-viz-legend {
    font-size: 0.78rem;
    color: #456982;
}

.kora-colbar-row {
    display: grid;
    grid-template-columns: minmax(110px, 180px) 1fr auto;
    align-items: center;
    gap: 0.75rem;
    margin-bottom: 0.45rem;
    font-size: 0.84rem;
}

.kora-colbar-name {
    font-weight: 600;
    color: #17364F;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}

.kora-colbar-track {
    height: 11px;
    border-radius: 999px;
    background: #FCE3DD;
    overflow: hidden;
    border: 1px solid #E5EEF3;
}

.kora-colbar-fill {
    height: 100%;
    border-radius: 999px;
    background: linear-gradient(90deg, #5BB5D5 0%, #39A9A0 100%);
}

.kora-colbar-meta {
    font-size: 0.78rem;
    color: #365B75;
    min-width: 112px;
    text-align: right;
    font-variant-numeric: tabular-nums;
}

/* --- 4. Before -> After Transformation Card (Bagian 6) --- */
.kora-compare-banner {
    display: flex;
    align-items: center;
    gap: 1.4rem;
    padding: 1.2rem 1.45rem;
    margin: 0.5rem 0 1.1rem 0;
    border-radius: 20px;
    background: linear-gradient(135deg, #E6F6F7 0%, #FFFBF4 55%, #FFF4E4 100%);
    border: 1.5px solid #B5DFE5;
    box-shadow: 0 6px 18px rgba(23, 54, 79, 0.05);
}

.kora-compare-banner img {
    width: 124px;
    height: 124px;
    border-radius: 50%;
    object-fit: cover;
    border: 3px solid #96D3CF;
    background: #FFFBF4;
    flex: 0 0 auto;
}

.kora-compare-bars {
    flex: 1 1 auto;
    min-width: 0;
}

.kora-compare-headline {
    font-family: Georgia, "Times New Roman", serif;
    font-size: 1.28rem;
    font-weight: 700;
    color: #17364F;
    margin: 0 0 0.55rem 0;
}

.kora-ba-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 0.75rem;
}

.kora-ba-stat {
    padding: 0.65rem 0.8rem;
    border-radius: 14px;
    background: rgba(255, 255, 255, 0.85);
    border: 1px solid #D3E8F0;
}

.kora-ba-label {
    font-size: 0.76rem;
    color: #466A84;
    font-weight: 600;
}

.kora-ba-val {
    font-size: 1.05rem;
    font-weight: 700;
    color: #17364F;
    margin-top: 0.15rem;
}

.kora-ba-delta-good {
    color: #146E63;
    font-size: 0.8rem;
    font-weight: 700;
}

.kora-ba-delta-neutral {
    color: #54748B;
    font-size: 0.8rem;
}

/* Kartu Rekomendasi Pembersihan AI (slot #25) */
.kora-ai-card {
    padding: 1.05rem 1.25rem;
    margin: 0.75rem 0 0.85rem 0;
    border-radius: 18px;
    background: linear-gradient(135deg, #EEF6FC 0%, #FFFBF4 62%, #F5F0FC 100%);
    border: 1.5px solid #C5DDF0;
    box-shadow: 0 4px 14px rgba(23, 54, 79, 0.05);
}

.kora-ai-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 0.5rem;
    margin-bottom: 0.55rem;
}

.kora-ai-title {
    font-size: 1rem;
    font-weight: 700;
    color: #17364F;
}

.kora-ai-badge {
    display: inline-block;
    padding: 0.18rem 0.65rem;
    border-radius: 999px;
    font-size: 0.74rem;
    font-weight: 700;
    background: #DCEEF9;
    border: 1px solid #B3D7EE;
    color: #1A4E6E;
}

.kora-ai-badge-llm {
    background: #E8E2FA;
    border-color: #C7B8F2;
    color: #462D85;
}

.kora-ai-summary {
    font-size: 0.9rem;
    color: #2B506B;
    margin-bottom: 0.65rem;
    line-height: 1.45;
}

.kora-ai-item {
    padding: 0.6rem 0.85rem;
    margin-bottom: 0.45rem;
    border-radius: 12px;
    background: rgba(255, 255, 255, 0.86);
    border: 1px solid #D6E7F2;
    font-size: 0.87rem;
    color: #1E425D;
    line-height: 1.45;
}

.kora-ai-item strong {
    color: #17364F;
}

/* Sidebar mini card & metrik */
.kora-sidebar-card {
    display: flex;
    align-items: center;
    gap: 0.75rem;
    padding: 0.7rem 0.8rem;
    margin-bottom: 0.85rem;
    border-radius: 16px;
    background: #FFFBF4;
    border: 1px solid #C6E2EE;
}

.kora-sidebar-card img {
    width: 52px;
    height: 52px;
    border-radius: 50%;
    object-fit: cover;
    border: 2px solid #AED8E8;
    flex: 0 0 auto;
}

.kora-sidebar-title {
    font-size: 0.94rem;
    font-weight: 700;
    color: #17364F;
    line-height: 1.2;
}

.kora-sidebar-sub {
    font-size: 0.77rem;
    color: #3E627C;
    line-height: 1.35;
}

[data-testid="stMetric"] {
    background: #FFFFFF;
    border: 1px solid #D2E8F1;
    border-radius: 16px;
    padding: 0.85rem 1rem;
    box-shadow: 0 3px 10px rgba(23, 54, 79, 0.04);
}

[data-testid="stMetricLabel"] { color: #3C607A; }
[data-testid="stMetricValue"] { color: #17364F; }

div[data-testid="stFileUploader"] section {
    border-radius: 16px;
    border-color: #A8D4E6;
    background: rgba(255, 251, 244, 0.92);
}

@keyframes koraFloat {
    0%, 100% { transform: translateY(0px); }
    50% { transform: translateY(-6px); }
}

@keyframes koraWiggle {
    0%, 100% { transform: rotate(0deg); }
    25% { transform: rotate(-5deg); }
    75% { transform: rotate(5deg); }
}

@keyframes bubbleRise {
    0%, 100% { transform: translateY(0px) scale(1); opacity: 0.55; }
    50% { transform: translateY(-10px) scale(1.08); opacity: 0.9; }
}

@media (prefers-reduced-motion: reduce) {
    .kora-welcome-avatar, .kora-aquarium-avatar, .kora-bubble-dec { animation: none; }
}

@media (max-width: 780px) {
    .kora-stage-ocean, .kora-compare-banner, .kora-reaction-card {
        flex-direction: column;
        text-align: center;
    }
    .kora-journey-grid, .kora-ba-grid {
        grid-template-columns: 1fr;
    }
    .kora-bubbles-row {
        justify-content: center;
    }
}
</style>
"""


# =============================================================================
# HELPER ASET MASKOT, SKOR KEJERNIHAN LAUT, & VISUALISASI SVG
# =============================================================================


@st.cache_data(show_spinner=False)
def _load_mascot_data_uri(pose: str) -> str | None:
    """Memuat gambar lokal maskot Kora sebagai data URI base64 (ter-cache)."""
    filename = _MASCOT_FILES.get(pose)
    if not filename:
        return None
    path = ASSETS_DIR / filename
    if not path.is_file():
        return None
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:image/jpeg;base64,{encoded}"


def _hitung_kejernihan_data(
    df: pd.DataFrame,
    n_duplicates: int,
    inf_counts: dict[str, int],
) -> dict[str, Any]:
    """Menghitung skor kejernihan data (0–100%) dan tingkat kejernihan air."""
    n_baris = len(df)
    n_kolom = len(df.columns)
    total_sel = n_baris * n_kolom
    n_missing = int(df.isna().sum().sum())
    n_inf = int(sum(inf_counts.values()))

    if total_sel == 0 or n_baris == 0:
        skor = 100.0
    elif n_missing == 0 and n_duplicates == 0 and n_inf == 0:
        skor = 100.0
    else:
        pct_terisi = max(0.0, min(100.0, (1.0 - (n_missing + n_inf) / total_sel) * 100.0))
        pct_unik = max(0.0, min(100.0, (1.0 - n_duplicates / n_baris) * 100.0))
        skor = round(0.7 * pct_terisi + 0.3 * pct_unik, 1)

    if skor >= 99.9 and n_missing == 0 and n_duplicates == 0 and n_inf == 0:
        tier = "jernih"
        label_air = "Air Jernih Berkilau"
    elif skor >= 75.0:
        tier = "sedang"
        label_air = "Air Mulai Tenang"
    else:
        tier = "keruh"
        label_air = "Air Masih Keruh"

    return {
        "skor": skor,
        "tier": tier,
        "label_air": label_air,
        "n_missing": n_missing,
        "n_duplicates": n_duplicates,
        "n_inf": n_inf,
    }


def _tentukan_status_kora(
    *,
    df_current: pd.DataFrame | None,
    n_steps: int,
    n_duplicates: int = 0,
    n_missing: int = 0,
    has_inf: bool = False,
    error_msg: str | None = None,
) -> tuple[str, str, str, str]:
    """Menentukan pose, badge, judul, dan pesan dinamis Kora sesuai state aplikasi."""
    if error_msg:
        return (
            "kaget",
            "Kora • Ups! Ombak Sedikit Kencang",
            "Asisten Pembersihan Data",
            "Aksi atau pembacaan file belum bisa dijalankan. Cek pesan detail di bawah — "
            "data aslimu tetap aman dan tidak berubah!",
        )
    if df_current is None:
        return (
            "sapa",
            "Kora • Siap Menjelajahi Datamu",
            "Asisten Pembersihan Data",
            "Halo! Aku Kora. Unggah file CSV atau Excel (.xlsx) di bawah — kita pantau "
            "kejernihan datamu, deteksi outlier secara visual, lalu bersihkan tanpa menulis kode.",
        )
    if n_steps == 0:
        detail = (
            f"Dataset siap dipindai ({len(df_current):,} baris × {len(df_current.columns):,} kolom). "
            f"Kora menemukan {n_missing:,} nilai kosong dan {n_duplicates:,} baris duplikat"
        )
        if has_inf:
            detail += ", ditambah nilai ±inf"
        detail += ". Lihat diagram kelengkapan dan rentang outlier di bawah!"
        return (
            "periksa",
            "Kora • Memindai Kejernihan Data (F2–F3)",
            "Asisten Pembersihan Data",
            detail,
        )
    if n_duplicates == 0 and n_missing == 0 and not has_inf:
        return (
            "rayakan",
            "Kora • Air Sudah Jernih 100%! (AC2 & F6)",
            "Asisten Pembersihan Data",
            f"Yeay! Setelah {n_steps} langkah pembersihan, datamu bebas dari nilai kosong, "
            "duplikat, dan ±inf. Bandingkan hasil sebelum–sesudah lalu unduh CSV bersihmu!",
        )
    return (
        "bersih",
        f"Kora • Sedang Menjernihkan Data ({n_steps} Langkah)",
        "Asisten Pembersihan Data",
        f"Kemajuan bagus! {n_steps} langkah diterapkan. Masih ada {n_missing:,} nilai kosong "
        f"dan {n_duplicates:,} baris duplikat — lanjutkan aksi berikutnya atau unduh kapan saja.",
    )


def _svg_waves(color_back: str, color_front: str) -> str:
    """Menghasilkan ombak SVG berlapis dua untuk dasar panggung laut."""
    return (
        '<svg class="kora-wave-layer" viewBox="0 0 1200 50" preserveAspectRatio="none" '
        'aria-hidden="true">'
        f'<path d="M0,22 C180,46 340,2 540,24 C740,46 920,6 1200,22 L1200,50 L0,50 Z" '
        f'fill="{color_back}" fill-opacity="0.58"></path>'
        f'<path d="M0,32 C220,10 420,48 660,28 C900,8 1040,42 1200,28 L1200,50 L0,50 Z" '
        f'fill="{color_front}" fill-opacity="0.45"></path>'
        "</svg>"
    )


def _svg_clarity_gauge(skor: float, tier: str) -> str:
    """Merender gauge lingkaran SVG untuk Skor Kejernihan Data (0–100%)."""
    r = 44
    keliling = 2 * math.pi * r
    offset = keliling * (1.0 - max(0.0, min(100.0, skor)) / 100.0)
    warna = {"jernih": "#26A69A", "sedang": "#3B9BC2", "keruh": "#D97757"}.get(
        tier, "#3B9BC2"
    )
    return (
        f'<svg width="112" height="112" viewBox="0 0 112 112" aria-label="Skor kejernihan {skor:.1f}%">'
        f'<circle cx="56" cy="56" r="{r}" fill="none" stroke="#DFEEF4" stroke-width="10" />'
        f'<circle cx="56" cy="56" r="{r}" fill="none" stroke="{warna}" stroke-width="10" '
        f'stroke-linecap="round" stroke-dasharray="{keliling:.2f}" '
        f'stroke-dashoffset="{offset:.2f}" transform="rotate(-90 56 56)" />'
        f'<text x="56" y="55" text-anchor="middle" font-size="20" font-weight="700" '
        f'fill="#17364F">{skor:.0f}%</text>'
        f'<text x="56" y="72" text-anchor="middle" font-size="10" font-weight="600" '
        f'fill="#466A84">kejernihan</text>'
        f"</svg>"
    )


def _render_welcome_storybook(slot: Any) -> None:
    """Merender panggung sambutan storybook lebar sebelum pengguna mengunggah file."""
    pose, badge, judul, pesan = _tentukan_status_kora(df_current=None, n_steps=0)
    uri = _load_mascot_data_uri(pose)
    avatar_html = (
        f'<div class="kora-welcome-avatar">'
        f'<img src="{uri}" alt="Maskot Kora ({html.escape(pose)})" />'
        f"</div>"
        if uri
        else ""
    )
    bubbles = (
        '<span class="kora-bubble-dec" style="width:18px;height:18px;left:12%;top:22%;"></span>'
        '<span class="kora-bubble-dec" style="width:12px;height:12px;left:20%;top:55%;animation-delay:1.2s;"></span>'
        '<span class="kora-bubble-dec" style="width:22px;height:22px;right:14%;top:26%;animation-delay:0.8s;"></span>'
        '<span class="kora-bubble-dec" style="width:14px;height:14px;right:22%;top:58%;animation-delay:2.1s;"></span>'
    )
    slot.markdown(
        f'<div class="kora-welcome">'
        f"{bubbles}"
        f'<div class="kora-pill-badge">{html.escape(badge)}</div>'
        f"{avatar_html}"
        f'<div class="kora-welcome-title">{html.escape(judul)}</div>'
        f'<div class="kora-welcome-sub">{html.escape(pesan)}</div>'
        f'<div class="kora-journey-grid">'
        f'<div class="kora-journey-card">'
        f'<div class="kora-journey-num">Tahap 1 • F1–F3</div>'
        f"<h4>Unggah & Pindai Visual</h4>"
        f"<p>Dukung CSV Indonesia (<code>;</code>, desimal <code>,</code>, <code>latin-1</code>) & Excel, lengkap dengan bar kelengkapan dan diagram outlier.</p>"
        f"</div>"
        f'<div class="kora-journey-card">'
        f'<div class="kora-journey-num">Tahap 2 • F4–F5</div>'
        f"<h4>Bersihkan Bersama Kora</h4>"
        f"<p>5 aksi pembersihan murni (imputasi, duplikat, outlier, teks, tipe) dengan pratinjau sebelum–sesudah dan tombol Undo.</p>"
        f"</div>"
        f'<div class="kora-journey-card">'
        f'<div class="kora-journey-num">Tahap 3 • AC2 & F6</div>'
        f"<h4>Jernihkan & Unduh</h4>"
        f"<p>Pantau kenaikan skor kejernihan data lalu unduh CSV bersih beserta skrip pandas yang siap direproduksi.</p>"
        f"</div>"
        f"</div>"
        f'{_svg_waves("#BCE3F0", "#89CBE2")}'
        f"</div>",
        unsafe_allow_html=True,
    )


def _render_ocean_clarity_stage(
    slot: Any,
    *,
    pose: str,
    badge: str,
    judul: str,
    pesan: str,
    kejernihan: dict[str, Any] | None = None,
    delta_skor: float | None = None,
) -> None:
    """Merender panggung akuarium laut yang warnanya mengikuti skor kejernihan data."""
    if pose == "kaget":
        tier_cls = "kora-tier-kaget"
        wave_back, wave_front = "#F4C2B5", "#EFA391"
    elif kejernihan is not None:
        tier = kejernihan["tier"]
        tier_cls = f"kora-tier-{tier}"
        wave_map = {
            "keruh": ("#D5CEBC", "#BFC7BE"),
            "sedang": ("#BCE3F0", "#89CBE2"),
            "jernih": ("#9DE2DA", "#69C9C0"),
        }
        wave_back, wave_front = wave_map.get(tier, ("#BCE3F0", "#89CBE2"))
    else:
        tier_cls = "kora-tier-sedang"
        wave_back, wave_front = "#BCE3F0", "#89CBE2"

    uri = _load_mascot_data_uri(pose)
    avatar_html = (
        f'<div class="kora-aquarium-avatar">'
        f'<img src="{uri}" alt="Maskot Kora ({html.escape(pose)})" />'
        f"</div>"
        if uri
        else ""
    )

    chips_html = ""
    gauge_html = ""
    if kejernihan is not None:
        n_miss = kejernihan["n_missing"]
        n_dup = kejernihan["n_duplicates"]
        n_inf = kejernihan["n_inf"]
        chips: list[str] = []
        chips.append(
            f'<span class="kora-chip {"kora-chip-warn" if n_miss > 0 else "kora-chip-ok"}">'
            f'{"Kosong: " + f"{n_miss:,}" if n_miss > 0 else "0 nilai kosong"}</span>'
        )
        chips.append(
            f'<span class="kora-chip {"kora-chip-warn" if n_dup > 0 else "kora-chip-ok"}">'
            f'{"Duplikat: " + f"{n_dup:,}" if n_dup > 0 else "0 duplikat"}</span>'
        )
        if n_inf > 0:
            chips.append(
                f'<span class="kora-chip kora-chip-warn">±inf: {n_inf:,}</span>'
            )
        chips.append(
            f'<span class="kora-chip kora-chip-info">{html.escape(kejernihan["label_air"])}</span>'
        )
        chips_html = f'<div class="kora-bubbles-row">{"".join(chips)}</div>'

        delta_html = ""
        if delta_skor is not None and abs(delta_skor) >= 0.05:
            tanda = "+" if delta_skor > 0 else ""
            delta_html = f'<div class="kora-gauge-delta">{tanda}{delta_skor:.1f}% dari awal</div>'
        gauge_html = (
            f'<div class="kora-gauge-box">'
            f'{_svg_clarity_gauge(kejernihan["skor"], kejernihan["tier"])}'
            f'<div class="kora-gauge-caption">Kejernihan Air</div>'
            f"{delta_html}"
            f"</div>"
        )

    bubbles = (
        '<span class="kora-bubble-dec" style="width:14px;height:14px;left:22%;top:16%;"></span>'
        '<span class="kora-bubble-dec" style="width:10px;height:10px;right:24%;top:20%;animation-delay:1.4s;"></span>'
    )

    slot.markdown(
        f'<div class="kora-stage-ocean {tier_cls}">'
        f"{bubbles}"
        f"{avatar_html}"
        f'<div class="kora-aquarium-center">'
        f'<div class="kora-pill-badge">{html.escape(badge)}</div>'
        f'<div class="kora-aquarium-title">{html.escape(judul)}</div>'
        f'<div class="kora-aquarium-msg">{html.escape(pesan)}</div>'
        f"{chips_html}"
        f"</div>"
        f"{gauge_html}"
        f"{_svg_waves(wave_back, wave_front)}"
        f"</div>",
        unsafe_allow_html=True,
    )


def _render_reaction_card(pose: str, judul: str, pesan: str) -> None:
    """Merender kartu reaksi Kora berukuran besar saat aksi baru diterapkan atau gagal."""
    uri = _load_mascot_data_uri(pose)
    img_html = f'<img src="{uri}" alt="Kora ({html.escape(pose)})" />' if uri else ""
    varian = f" kora-reaction-{pose}" if pose in ("kaget", "rayakan") else ""
    st.markdown(
        f'<div class="kora-reaction-card{varian}">'
        f"{img_html}"
        f'<div><div class="kora-reaction-title">{html.escape(judul)}</div>'
        f'<div class="kora-reaction-body">{html.escape(pesan)}</div></div>'
        f"</div>",
        unsafe_allow_html=True,
    )


def _render_visual_kelengkapan(laporan: pd.DataFrame) -> None:
    """Merender bar visual kelengkapan per kolom (biru jernih terisi vs koral kosong)."""
    if laporan.empty:
        return
    urut = laporan.sort_values(by=["pct_missing", "kolom"], ascending=[False, True])
    maks_tampil = 12
    tampil = urut.head(maks_tampil)
    baris_html: list[str] = []
    for _, row in tampil.iterrows():
        nama = str(row["kolom"])
        pct_miss = float(row["pct_missing"])
        pct_isi = max(0.0, min(100.0, 100.0 - pct_miss))
        n_miss = int(row["n_missing"])
        dtype_str = str(row["dtype"])
        label_meta = (
            f"{pct_isi:.1f}% ({n_miss:,} kosong)"
            if n_miss > 0
            else f"100% bersih • {dtype_str}"
        )
        baris_html.append(
            f'<div class="kora-colbar-row">'
            f'<div class="kora-colbar-name" title="{html.escape(nama)}">{html.escape(nama)}</div>'
            f'<div class="kora-colbar-track">'
            f'<div class="kora-colbar-fill" style="width:{pct_isi:.1f}%;"></div>'
            f"</div>"
            f'<div class="kora-colbar-meta">{html.escape(label_meta)}</div>'
            f"</div>"
        )
    catatan_ekstra = (
        f" (menampilkan {maks_tampil} kolom prioritas dari {len(laporan)})"
        if len(laporan) > maks_tampil
        else ""
    )
    st.markdown(
        f'<div class="kora-viz-card">'
        f'<div class="kora-viz-head">'
        f'<div class="kora-viz-title">Peta Kelengkapan Kolom{html.escape(catatan_ekstra)}</div>'
        f'<div class="kora-viz-legend">Biru = terisi • Koral = nilai kosong</div>'
        f"</div>"
        f'{"".join(baris_html)}'
        f"</div>",
        unsafe_allow_html=True,
    )


def _render_visual_outlier(
    df: pd.DataFrame,
    col: Any,
    mask: pd.Series,
    lower: float,
    upper: float,
) -> None:
    """Merender diagram rentang SVG (zona aman [lower, upper], median, & titik outlier)."""
    if not (math.isfinite(lower) and math.isfinite(upper)) or col not in df.columns:
        return
    seri = df[col]
    if isinstance(seri, pd.DataFrame):
        return
    arr = seri.astype("float64").to_numpy()
    finite_mask = np.isfinite(arr)
    vals = arr[finite_mask]
    if vals.size == 0:
        return

    v_min = float(np.min(vals))
    v_max = float(np.max(vals))
    v_med = float(np.median(vals))
    n_pos_inf = int(np.isposinf(arr).sum())
    n_neg_inf = int(np.isneginf(arr).sum())

    lo_axis = min(v_min, lower)
    hi_axis = max(v_max, upper)
    span = hi_axis - lo_axis

    left_x, right_x = 46.0, 674.0
    width_x = right_x - left_x

    def _to_x(v: float) -> float:
        if span <= 0.0:
            return (left_x + right_x) / 2.0
        return left_x + ((v - lo_axis) / span) * width_x

    x_lo = _to_x(lower)
    x_hi = _to_x(upper)
    x_med = _to_x(v_med)
    safe_w = max(4.0, x_hi - x_lo)

    out_mask_full = mask.to_numpy(dtype=bool)
    normal_vals = arr[finite_mask & ~out_mask_full]
    outlier_vals = arr[finite_mask & out_mask_full]

    # Sampling ringan agar tetap instan pada 50.000 baris
    def _sample(v: np.ndarray, k: int) -> np.ndarray:
        if v.size <= k:
            return v
        idx = np.linspace(0, v.size - 1, k, dtype=int)
        return np.sort(v)[idx]

    dots_norm = "".join(
        f'<circle cx="{_to_x(float(v)):.1f}" cy="58" r="3.6" fill="#4BA3C7" fill-opacity="0.45" />'
        for v in _sample(normal_vals, 55)
    )
    dots_out = "".join(
        f'<circle cx="{_to_x(float(v)):.1f}" cy="58" r="5.2" fill="#E85D4A" '
        f'stroke="#FFFBF4" stroke-width="1.4" />'
        for v in _sample(outlier_vals, 35)
    )

    inf_badges = ""
    if n_neg_inf > 0:
        inf_badges += (
            f'<rect x="6" y="46" width="34" height="22" rx="8" fill="#FDE0D8" stroke="#E85D4A" />'
            f'<text x="23" y="60" text-anchor="middle" font-size="10" font-weight="700" fill="#9A2F20">-∞</text>'
        )
    if n_pos_inf > 0:
        inf_badges += (
            f'<rect x="680" y="46" width="34" height="22" rx="8" fill="#FDE0D8" stroke="#E85D4A" />'
            f'<text x="697" y="60" text-anchor="middle" font-size="10" font-weight="700" fill="#9A2F20">+∞</text>'
        )

    svg = (
        f'<svg viewBox="0 0 720 116" width="100%" style="display:block;max-height:124px;" '
        f'aria-label="Diagram rentang outlier kolom {html.escape(str(col))}">'
        f'<rect x="{x_lo:.1f}" y="30" width="{safe_w:.1f}" height="56" rx="10" '
        f'fill="#D9F0F7" fill-opacity="0.72" stroke="#7FC1D9" stroke-dasharray="4 3" />'
        f'<line x1="{left_x:.1f}" y1="58" x2="{right_x:.1f}" y2="58" '
        f'stroke="#B6D3E0" stroke-width="2.5" stroke-linecap="round" />'
        f"{dots_norm}"
        f"{dots_out}"
        f'<polygon points="{x_med:.1f},46 {x_med+7:.1f},58 {x_med:.1f},70 {x_med-7:.1f},58" '
        f'fill="#17364F" stroke="#FFFBF4" stroke-width="1.5" />'
        f"{inf_badges}"
        f'<text x="{x_lo:.1f}" y="22" text-anchor="middle" font-size="10.5" font-weight="700" fill="#2A6E8C">'
        f'lower: {lower:.4g}</text>'
        f'<text x="{x_hi:.1f}" y="22" text-anchor="middle" font-size="10.5" font-weight="700" fill="#2A6E8C">'
        f'upper: {upper:.4g}</text>'
        f'<text x="{left_x:.1f}" y="104" text-anchor="start" font-size="10" fill="#52748C">'
        f'min: {v_min:.4g}</text>'
        f'<text x="{x_med:.1f}" y="104" text-anchor="middle" font-size="10.5" font-weight="700" fill="#17364F">'
        f'median: {v_med:.4g}</text>'
        f'<text x="{right_x:.1f}" y="104" text-anchor="end" font-size="10" fill="#52748C">'
        f'max: {v_max:.4g}</text>'
        f"</svg>"
    )
    st.markdown(
        f'<div class="kora-viz-card">'
        f'<div class="kora-viz-head">'
        f'<div class="kora-viz-title">Diagram Zona Aman & Outlier — {html.escape(str(col))}</div>'
        f'<div class="kora-viz-legend">Area biru = zona aman • Belah ketupat = median • Titik koral = outlier</div>'
        f"</div>"
        f"{svg}"
        f"</div>",
        unsafe_allow_html=True,
    )


def _render_visual_perbandingan(
    kejernihan_awal: dict[str, Any],
    kejernihan_kini: dict[str, Any],
    n_steps: int,
) -> None:
    """Merender kartu transformasi visual Sebelum -> Sesudah di Bagian 6."""
    delta_skor = round(kejernihan_kini["skor"] - kejernihan_awal["skor"], 1)
    delta_miss = kejernihan_kini["n_missing"] - kejernihan_awal["n_missing"]
    delta_dup = kejernihan_kini["n_duplicates"] - kejernihan_awal["n_duplicates"]

    if n_steps > 0 and (delta_skor > 0 or kejernihan_kini["tier"] == "jernih"):
        pose = "rayakan"
        judul = "Airnya Makin Jernih! Data Siap Diunduh"
    elif n_steps > 0:
        pose = "bersih"
        judul = f"Ringkasan Transformasi Setelah {n_steps} Langkah"
    else:
        pose = "periksa"
        judul = "Baseline Kualitas Awal — Belum Ada Aksi Diterapkan"

    uri = _load_mascot_data_uri(pose)
    img_html = f'<img src="{uri}" alt="Kora ({html.escape(pose)})" />' if uri else ""

    def _fmt_delta_skor(v: float) -> str:
        cls = "kora-ba-delta-good" if v > 0 else "kora-ba-delta-neutral"
        tanda = "+" if v > 0 else ""
        return f'<div class="{cls}">{tanda}{v:.1f}%</div>'

    def _fmt_delta_turun(v: int) -> str:
        cls = "kora-ba-delta-good" if v < 0 else "kora-ba-delta-neutral"
        tanda = "+" if v > 0 else ""
        return f'<div class="{cls}">{tanda}{v:,}</div>'

    st.markdown(
        f'<div class="kora-compare-banner">'
        f"{img_html}"
        f'<div class="kora-compare-bars">'
        f'<div class="kora-compare-headline">{html.escape(judul)}</div>'
        f'<div class="kora-ba-grid">'
        f'<div class="kora-ba-stat">'
        f'<div class="kora-ba-label">Skor Kejernihan</div>'
        f'<div class="kora-ba-val">{kejernihan_awal["skor"]:.1f}% → {kejernihan_kini["skor"]:.1f}%</div>'
        f"{_fmt_delta_skor(delta_skor)}"
        f"</div>"
        f'<div class="kora-ba-stat">'
        f'<div class="kora-ba-label">Total Nilai Kosong</div>'
        f'<div class="kora-ba-val">{kejernihan_awal["n_missing"]:,} → {kejernihan_kini["n_missing"]:,}</div>'
        f"{_fmt_delta_turun(delta_miss)}"
        f"</div>"
        f'<div class="kora-ba-stat">'
        f'<div class="kora-ba-label">Baris Duplikat</div>'
        f'<div class="kora-ba-val">{kejernihan_awal["n_duplicates"]:,} → {kejernihan_kini["n_duplicates"]:,}</div>'
        f"{_fmt_delta_turun(delta_dup)}"
        f"</div>"
        f"</div>"
        f"</div>"
        f"</div>",
        unsafe_allow_html=True,
    )


def _rekomendasi_fallback_lokal(
    laporan: pd.DataFrame,
    n_rows: int,
    n_duplicates: int,
    inf_counts: dict[str, int],
    notice: str,
) -> dict[str, Any]:
    """Menyusun saran pembersihan lokal dari ringkasan laporan kualitas (tanpa data mentah)."""
    saran: list[dict[str, Any]] = []

    if n_duplicates > 0:
        saran.append(
            {
                "kolom": None,
                "aksi": "drop_duplicates",
                "rekomendasi": "Seluruh kolom",
                "alasan": f"Terdapat {n_duplicates:,} baris duplikat dari {n_rows:,} baris.",
            }
        )

    for col_inf, jml_inf in inf_counts.items():
        saran.append(
            {
                "kolom": col_inf,
                "aksi": "handle_outliers",
                "rekomendasi": "Metode IQR — Potong ke Batas (Cap) atau Hapus (Remove)",
                "alasan": f"Terdeteksi {jml_inf:,} nilai ±inf yang memengaruhi distribusi.",
            }
        )

    if not laporan.empty:
        kolom_kosong = laporan[laporan["n_missing"] > 0].sort_values(
            by="pct_missing", ascending=False
        )
        for _, row in kolom_kosong.head(5).iterrows():
            col_name = str(row["kolom"])
            n_miss = int(row["n_missing"])
            pct_miss = float(row["pct_missing"])
            is_num = pd.notna(row["median"])
            if pct_miss >= 50.0:
                rekom = "Hapus Baris Kosong (Drop) atau tinjau sumber data"
            elif is_num:
                rekom = "Strategi: Nilai Tengah (Median)"
            else:
                rekom = "Strategi: Nilai Terbanyak (Mode)"
            saran.append(
                {
                    "kolom": col_name,
                    "aksi": "impute",
                    "rekomendasi": rekom,
                    "alasan": f"Memiliki {n_miss:,} nilai kosong ({pct_miss:.1f}%).",
                }
            )

    if not saran:
        ringkasan = (
            "Ringkasan laporan kualitas tidak menunjukkan nilai kosong, duplikat, "
            "maupun ±inf. Periksa diagram outlier atau konsistensi teks/tipe jika diperlukan."
        )
    else:
        ringkasan = (
            f"Ditemukan {len(saran)} prioritas pembersihan berdasarkan ringkasan "
            f"laporan kualitas ({n_rows:,} baris × {len(laporan):,} kolom)."
        )

    return {
        "source": "fallback",
        "summary": ringkasan,
        "suggestions": saran,
        "markdown": None,
        "notice": notice,
    }


_POLA_RAHASIA = re.compile(
    r"(?i)((?:api[_-]?key|key|token)\s*[=:]\s*|bearer\s+)([^\s&\"'`,;]+)"
)


def _ringkas_error_aman(err: Exception, maks_karakter: int = 160) -> str:
    """Meringkas pesan error secara aman tanpa membocorkan token/API key di URL/header."""
    teks = _POLA_RAHASIA.sub(r"\1[REDACTED]", str(err)).strip()
    teks = " ".join(teks.split())
    if len(teks) > maks_karakter:
        return teks[: maks_karakter - 1] + "…"
    return teks or type(err).__name__


def _normalisasi_daftar_saran(raw: Any) -> list[Any]:
    """Menormalisasi field ``suggestions`` agar aman bila LLM mengembalikan str/tuple/tipe tak terduga."""
    if raw is None:
        return []
    if isinstance(raw, list):
        return raw
    if isinstance(raw, tuple):
        return list(raw)
    if isinstance(raw, str):
        teks = raw.strip()
        return [teks] if teks else []
    return []


_LLM_SECRET_KEYS: tuple[str, ...] = ("LLM_PROVIDER", "LLM_API_KEY", "LLM_MODEL")


def _sinkronkan_secrets_llm(secrets_source: Any | None = None) -> None:
    """Menyalin konfigurasi LLM dari ``st.secrets`` ke ``os.environ`` secara aman.

    Mendukung kunci top-level maupun blok ``[llm]`` di dashboard Streamlit Community
    Cloud tanpa mengimpor ``streamlit`` di ``src/``. Variabel lingkungan yang sudah
    terisi tidak ditimpa, dan ketiadaan ``secrets.toml`` lokal diabaikan tanpa error.
    """
    sumber = st.secrets if secrets_source is None else secrets_source
    try:
        bagian_llm = sumber.get("llm") if hasattr(sumber, "get") else None
    except Exception:
        return

    wadah_list: list[Any] = [sumber]
    if isinstance(bagian_llm, Mapping):
        wadah_list.append(bagian_llm)

    for kunci in _LLM_SECRET_KEYS:
        if os.environ.get(kunci, "").strip():
            continue
        for wadah in wadah_list:
            try:
                nilai = wadah.get(kunci)
            except Exception:
                nilai = None
            if isinstance(nilai, (str, int, float)) and not isinstance(nilai, bool):
                nilai_str = str(nilai).strip()
                if nilai_str:
                    os.environ[kunci] = nilai_str
                    break


def _minta_rekomendasi_ai(
    laporan: pd.DataFrame,
    n_rows: int,
    n_duplicates: int,
    inf_counts: dict[str, int],
    df: pd.DataFrame | None = None,
) -> dict[str, Any]:
    """Memanggil ``src.llm_suggest.suggest_cleaning`` jika tersedia, atau fallback aman.

    Hanya ringkasan laporan kualitas (``profile_columns``, jumlah baris, duplikat,
    dan ``±inf``) yang dikirim ke LLM. ``df`` dipakai lokal oleh modul untuk
    menghitung metrik ringkasan tambahan, tidak pernah dikirim mentah.
    """
    try:
        modul = importlib.import_module("src.llm_suggest")
        fn = getattr(modul, "suggest_cleaning", None)
    except ModuleNotFoundError as err:
        if err.name in ("src.llm_suggest", "src"):
            pesan_notice = (
                "Modul LLM (src/llm_suggest.py — Issue #25) belum terpasang; "
                "menampilkan rekomendasi lokal berbasis ringkasan laporan kualitas."
            )
        else:
            pesan_notice = (
                f"Dependensi modul LLM belum terpasang ({err.name}); "
                "menampilkan rekomendasi lokal."
            )
        return _rekomendasi_fallback_lokal(
            laporan, n_rows, n_duplicates, inf_counts, notice=pesan_notice
        )
    except Exception as err:
        return _rekomendasi_fallback_lokal(
            laporan,
            n_rows,
            n_duplicates,
            inf_counts,
            notice=f"Gagal memuat modul LLM ({_ringkas_error_aman(err)}); menampilkan rekomendasi lokal.",
        )

    if not callable(fn):
        return _rekomendasi_fallback_lokal(
            laporan,
            n_rows,
            n_duplicates,
            inf_counts,
            notice=(
                "Fungsi suggest_cleaning belum tersedia di src/llm_suggest.py; "
                "menampilkan rekomendasi lokal."
            ),
        )

    _sinkronkan_secrets_llm()

    try:
        hasil = fn(
            laporan.copy(),
            n_rows=n_rows,
            n_duplicates=n_duplicates,
            inf_counts=dict(inf_counts),
            df=df.copy() if df is not None else None,
        )
    except Exception as err:
        return _rekomendasi_fallback_lokal(
            laporan,
            n_rows,
            n_duplicates,
            inf_counts,
            notice=(
                f"Layanan LLM tidak dapat dihubungi ({_ringkas_error_aman(err)}); "
                "menampilkan rekomendasi lokal."
            ),
        )

    if isinstance(hasil, str):
        teks_md = hasil.strip()
        if not teks_md:
            return _rekomendasi_fallback_lokal(
                laporan,
                n_rows,
                n_duplicates,
                inf_counts,
                notice="Respons LLM kosong; menampilkan rekomendasi lokal berbasis ringkasan laporan kualitas.",
            )
        return {
            "source": "llm",
            "summary": "",
            "suggestions": [],
            "markdown": teks_md,
            "notice": None,
        }
    if isinstance(hasil, dict):
        sumber_raw = str(hasil.get("source", "llm")).strip().lower()
        sumber = "llm" if sumber_raw == "llm" else "fallback"
        summary = str(hasil.get("summary") or "").strip()
        suggestions = _normalisasi_daftar_saran(hasil.get("suggestions"))
        md_val = hasil.get("markdown")
        md_clean = md_val.strip() if isinstance(md_val, str) and md_val.strip() else None
        notice_val = hasil.get("notice")
        notice_clean = str(notice_val).strip() if notice_val else None
        model_val = hasil.get("model")
        model_clean = str(model_val).strip() if model_val else None

        if not summary and not suggestions and not md_clean and not notice_clean:
            return _rekomendasi_fallback_lokal(
                laporan,
                n_rows,
                n_duplicates,
                inf_counts,
                notice="Respons LLM kosong; menampilkan rekomendasi lokal berbasis ringkasan laporan kualitas.",
            )
        return {
            "source": sumber,
            "summary": summary,
            "suggestions": suggestions,
            "markdown": md_clean,
            "notice": notice_clean,
            "model": model_clean,
        }
    return _rekomendasi_fallback_lokal(
        laporan,
        n_rows,
        n_duplicates,
        inf_counts,
        notice="Format respons modul LLM tidak dikenali; menampilkan rekomendasi lokal.",
    )


def _pesan_hasil_langkah(
    step: Step, n_sebelum: int, n_sesudah: int, n_gagal: int | None
) -> tuple[str, str | None]:
    """Menyusun pesan sukses (dan peringatan konversi) setelah satu langkah diterapkan."""
    label_aksi_tampil = _LABEL_AKSI.get(step.action, step.action)
    pesan = (
        f"Aksi '{label_aksi_tampil}' berhasil diterapkan "
        f"(baris: {n_sebelum:,} → {n_sesudah:,})."
    )
    peringatan: str | None = None
    if step.action == "convert_type":
        target = str(step.params.get("target"))
        label_tipe = _LABEL_TIPE_KONVERSI.get(target, target)
        if n_gagal:
            peringatan = (
                f"Konversi tipe '{label_tipe}' pada kolom '{step.column}': "
                f"{n_gagal:,} nilai gagal dikonversi dan diubah menjadi kosong."
            )
        else:
            pesan += " Seluruh nilai terisi berhasil dikonversi (0 gagal)."
    return pesan, peringatan


def _langkah_dari_saran(item: Any, df: pd.DataFrame) -> Step:
    """Mengubah satu saran LLM (yang sudah divalidasi modul) menjadi ``Step``.

    Batas outlier tidak pernah diambil dari LLM: dihitung ulang dengan
    ``detect_outliers`` (IQR, ambang 1,5) pada data saat tombol diklik.
    """
    if not isinstance(item, dict):
        raise ValueError("Saran ini tidak dapat diterapkan otomatis.")
    aksi = item.get("aksi")
    parameter = item.get("parameter")
    if aksi not in _LABEL_AKSI or not isinstance(parameter, dict):
        raise ValueError("Saran ini tidak memiliki parameter yang dapat diterapkan.")
    if aksi == "drop_duplicates":
        return Step(action=aksi, column=None, params={"subset": None})

    kolom_teks = str(item.get("kolom"))
    cocok = [c for c in df.columns if str(c) == kolom_teks]
    if not cocok:
        raise ValueError(f"Kolom '{kolom_teks}' tidak ditemukan di data saat ini.")
    kolom = cocok[0]
    params = dict(parameter)
    if aksi == "handle_outliers":
        _, lower, upper = detect_outliers(df, kolom, method="iqr", threshold=1.5)
        if not (math.isfinite(lower) and math.isfinite(upper)):
            raise ValueError(
                f"Batas outlier kolom '{kolom_teks}' tidak dapat dihitung "
                "(kolom tidak memiliki nilai terhingga)."
            )
        params["lower"] = float(lower)
        params["upper"] = float(upper)
    return Step(action=aksi, column=kolom, params=params)


_NOTICE_SARAN_UNDO = (
    "Langkah terakhir telah dibatalkan. Saran Kora AI dipulihkan — tinjau kembali "
    "atau minta rekomendasi ulang agar sesuai data terbaru."
)


def _punya_konten_saran(hasil: Any) -> bool:
    """Mengembalikan True bila dict saran masih memiliki item ``suggestions`` atau ``markdown``."""
    if not isinstance(hasil, dict):
        return False
    if hasil.get("suggestions"):
        return True
    md_text = hasil.get("markdown")
    return isinstance(md_text, str) and bool(md_text.strip())


def _pulihkan_saran_setelah_undo(
    saran_kini: dict[str, Any] | None,
    stack: list[dict[str, Any] | None],
) -> dict[str, Any] | None:
    """Memulihkan/mempertahankan saran Kora AI saat tombol Undo ditekan tanpa memanggil LLM.

    - Jika ``stack`` memiliki snapshot sebelum langkah yang dibatalkan dan berisi saran,
      snapshot tersebut dipulihkan (termasuk saat saran terakhir sempat mengosongkan kartu).
    - Jika snapshot kosong tetapi ``saran_kini`` masih berisi saran (mis. pengguna meminta AI
      setelah menerapkan aksi manual sebelumnya), ``saran_kini`` tetap dipertahankan.
    """
    dipulihkan = stack.pop() if stack else None
    if _punya_konten_saran(dipulihkan):
        target = copy.deepcopy(dipulihkan)
    elif _punya_konten_saran(saran_kini):
        target = copy.deepcopy(saran_kini)
    else:
        return None
    assert isinstance(target, dict)
    target["notice"] = _NOTICE_SARAN_UNDO
    return target


def _terapkan_saran_ai(idx: int, item: Any, df_current: pd.DataFrame) -> str | None:
    """Menerapkan satu saran lewat ``History`` (masuk log, bisa Undo & diekspor).

    Mengembalikan pesan error bila gagal; bila berhasil, state diperbarui lalu rerun.
    """
    try:
        step = _langkah_dari_saran(item, df_current)
        df_sesudah = st.session_state["history"].apply(df_current, step)
    except (ValueError, KeyError, TypeError, NotImplementedError) as err:
        # Jangan biarkan pesan sukses langkah sebelumnya tampil bersama error ini.
        st.session_state["last_info"] = None
        st.session_state["last_warning"] = None
        return _format_error(err)

    pesan, peringatan = _pesan_hasil_langkah(
        step,
        len(df_current),
        len(df_sesudah),
        st.session_state["history"].last_failed_count,
    )
    hasil_lama = st.session_state.get("ai_suggestion") or {}
    st.session_state.setdefault("ai_suggestion_stack", []).append(
        copy.deepcopy(st.session_state.get("ai_suggestion"))
    )
    sisa = [
        s for i, s in enumerate(hasil_lama.get("suggestions") or [], start=1) if i != idx
    ]
    st.session_state["df_prev"] = df_current.copy()
    st.session_state["df_current"] = df_sesudah
    st.session_state["last_info"] = f"Saran Kora AI diterapkan. {pesan}"
    st.session_state["last_warning"] = peringatan
    st.session_state["ai_suggestion"] = (
        {
            **hasil_lama,
            "suggestions": sisa,
            "notice": (
                "Data sudah berubah sejak saran dibuat. Saran yang tersisa tetap bisa "
                "diterapkan, atau minta rekomendasi ulang agar sesuai data terbaru."
            ),
        }
        if sisa
        else None
    )
    st.rerun()
    return None


def _render_hasil_rekomendasi_ai(
    hasil: dict[str, Any], df_current: pd.DataFrame | None = None
) -> None:
    """Merender kartu hasil rekomendasi pembersihan (LLM atau fallback lokal).

    Saran dari LLM yang memiliki ``parameter`` mendapat tombol "Terapkan".
    Saran fallback lokal hanya ditampilkan (tidak punya parameter pasti).
    """
    sumber = hasil.get("source", "fallback")
    badge_cls = "kora-ai-badge kora-ai-badge-llm" if sumber == "llm" else "kora-ai-badge"
    badge_txt = "Saran LLM Aktif" if sumber == "llm" else "Mode Fallback Lokal"

    summary = str(hasil.get("summary") or "").strip()
    summary_html = (
        f'<div class="kora-ai-summary">{html.escape(summary)}</div>' if summary else ""
    )

    st.markdown(
        f'<div class="kora-ai-card">'
        f'<div class="kora-ai-head">'
        f'<div class="kora-ai-title">Rekomendasi Pembersihan dari Kora AI</div>'
        f'<span class="{badge_cls}">{html.escape(badge_txt)}</span>'
        f"</div>"
        f"{summary_html}"
        f"</div>",
        unsafe_allow_html=True,
    )

    for idx, item in enumerate(hasil.get("suggestions") or [], start=1):
        if not isinstance(item, dict):
            st.markdown(
                f'<div class="kora-ai-item"><strong>{idx}.</strong> {html.escape(str(item))}</div>',
                unsafe_allow_html=True,
            )
            continue
        aksi_raw = str(item.get("aksi", ""))
        aksi_lbl = _LABEL_AKSI.get(aksi_raw, aksi_raw) if aksi_raw else "Rekomendasi"
        kolom_val = item.get("kolom")
        kolom_txt = (
            f" pada kolom <code>{html.escape(str(kolom_val))}</code>"
            if kolom_val not in (None, "", "(semua)")
            else ""
        )
        rekom_txt = str(item.get("rekomendasi") or "").strip()
        alasan_txt = str(item.get("alasan") or "").strip()
        baris = f"<strong>{idx}. {html.escape(aksi_lbl)}</strong>{kolom_txt}"
        if rekom_txt:
            baris += f" — {html.escape(rekom_txt)}"
        if alasan_txt:
            baris += f"<br/><span style='color:#446782;'>Alasan: {html.escape(alasan_txt)}</span>"
        item_html = f'<div class="kora-ai-item">{baris}</div>'

        bisa_diterapkan = (
            sumber == "llm"
            and df_current is not None
            and isinstance(item.get("parameter"), dict)
        )
        if not bisa_diterapkan:
            st.markdown(item_html, unsafe_allow_html=True)
            continue

        c_isi, c_btn = st.columns([5, 1], vertical_alignment="center")
        c_isi.markdown(item_html, unsafe_allow_html=True)
        if c_btn.button("Terapkan", key=f"btn_ai_apply_{idx}", width="stretch"):
            pesan_err = _terapkan_saran_ai(idx, item, df_current)
            if pesan_err:
                st.error(f"Saran {idx} belum dapat diterapkan: {pesan_err}")

    md_text = hasil.get("markdown")
    if isinstance(md_text, str) and md_text.strip():
        st.markdown(md_text.strip())

    notice = hasil.get("notice")
    if notice:
        st.info(str(notice))

    model = hasil.get("model")
    if sumber == "llm" and model:
        st.caption(
            f"Model yang digunakan saat ini: `{model}`. "
            "Pilihan model dapat memengaruhi kualitas dan jumlah saran."
        )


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


def _format_parameter_log(aksi: str, params: dict[str, Any]) -> str:
    """Memformat parameter langkah pembersihan menjadi ringkasan ramah pengguna untuk tabel log."""
    if aksi == "impute":
        strategi = str(params.get("strategy", ""))
        return f"Strategi: {_LABEL_STRATEGI_IMPUTE.get(strategi, strategi)}"
    if aksi == "drop_duplicates":
        subset = params.get("subset")
        if not subset:
            return "Seluruh kolom"
        return "Subset: " + ", ".join(str(c) for c in subset)
    if aksi == "handle_outliers":
        aksi_out = str(params.get("action", ""))
        label_out = _LABEL_AKSI_OUTLIER.get(aksi_out, aksi_out)
        lo = params.get("lower")
        hi = params.get("upper")
        if isinstance(lo, (int, float)) and isinstance(hi, (int, float)):
            return f"Aksi: {label_out} | Batas: {round(float(lo), 4):g} – {round(float(hi), 4):g}"
        return f"Aksi: {label_out}"
    if aksi == "standardize_text":
        huruf_kecil = "Ya" if params.get("lower", True) else "Tidak"
        rapikan_spasi = "Ya" if params.get("strip", True) else "Tidak"
        return f"Huruf kecil: {huruf_kecil} | Rapikan spasi: {rapikan_spasi}"
    if aksi == "convert_type":
        target = str(params.get("target", ""))
        return f"Tipe tujuan: {_LABEL_TIPE_KONVERSI.get(target, target)}"
    return str(params)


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


@st.cache_data(show_spinner=False)
def _cached_format_tanggal(df: pd.DataFrame) -> pd.DataFrame:
    """Membungkus deteksi format tanggal per kolom teks dengan cache (Issue #24)."""
    return detect_date_formats(df)


def _render_format_tanggal(df: pd.DataFrame) -> None:
    """Menampilkan kolom tanggal yang formatnya tidak seragam beserta jumlah per format."""
    hasil = _cached_format_tanggal(df)
    if hasil.empty:
        return
    n_format = hasil.groupby("kolom", sort=False)["format"].size()
    tidak_seragam = [k for k, n in n_format.items() if n > 1]
    if not tidak_seragam:
        return
    daftar = ", ".join(f"`{k}` ({n_format[k]} format)" for k in tidak_seragam)
    with st.expander("Format Tanggal Tidak Seragam", expanded=True):
        st.warning(f"Kolom tanggal dengan format campuran: {daftar}.")
        st.dataframe(
            hasil[hasil["kolom"].isin(tidak_seragam)],
            width="stretch",
            hide_index=True,
            column_config={
                "kolom": "Kolom",
                "format": "Format",
                "jumlah": st.column_config.NumberColumn("Jumlah", format="%d"),
                "persen": st.column_config.NumberColumn("Persen", format="%.2f%%"),
                "contoh": "Contoh",
            },
        )
        st.caption(
            "Seragamkan dengan aksi **Konversi Tipe Data → Tanggal & Waktu** di Bagian 3. "
            "Setiap nilai dibaca sesuai formatnya: `YYYY-MM-DD` tetap tahun-bulan-hari, "
            "`DD/MM/YYYY`, `DD-MM-YYYY`, dan `DD.MM.YYYY` hari di depan, nama bulan "
            "Indonesia/Inggris dikenali. Nilai berformat \"lainnya\" yang tidak terbaca "
            "akan menjadi kosong dan dihitung sebagai gagal."
        )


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
        "ai_suggestion": None,
        "ai_suggestion_stack": [],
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
    st.session_state["ai_suggestion"] = None
    st.session_state["ai_suggestion_stack"] = []


# =============================================================================
# BAGIAN UI STREAMLIT
# =============================================================================


def main() -> None:
    """Menjalankan antarmuka utama Asisten Pembersihan Data."""
    ikon_halaman = ASSETS_DIR / _MASCOT_FILES["sapa"]
    st.set_page_config(
        page_title="Asisten Pembersihan Data — Kelompok 04",
        page_icon=str(ikon_halaman) if ikon_halaman.is_file() else "🐠",
        layout="wide",
    )
    st.markdown(_OCEAN_THEME_CSS, unsafe_allow_html=True)
    _init_session_state()

    # Panggung utama di puncak halaman; diisi setelah state unggahan/aksi diketahui
    hero_slot = st.empty()

    # -------------------------------------------------------------------------
    # Sidebar: Opsi Pembacaan File (F1)
    # -------------------------------------------------------------------------
    with st.sidebar:
        uri_sapa = _load_mascot_data_uri("sapa")
        img_sb = f'<img src="{uri_sapa}" alt="Kora" />' if uri_sapa else ""
        st.markdown(
            f'<div class="kora-sidebar-card">{img_sb}'
            f'<div><div class="kora-sidebar-title">Teman Lautmu: Kora</div>'
            f'<div class="kora-sidebar-sub">Asisten Pembersihan Data • Kelompok 04</div>'
            f"</div></div>",
            unsafe_allow_html=True,
        )
        st.header("Pengaturan Unggah (CSV)")
        sep_opsi = st.selectbox(
            "Pemisah kolom (delimiter)",
            options=["Otomatis", ",", ";", "\\t"],
            index=0,
            format_func=lambda v: _LABEL_SEP.get(v, v),
        )
        desimal_opsi = st.selectbox(
            "Pemisah desimal",
            options=[".", ","],
            index=0,
            format_func=lambda v: _LABEL_DESIMAL.get(v, v),
            help="Pilih koma (,) untuk data angka format Indonesia.",
        )
        encoding_opsi = st.selectbox(
            "Encoding file",
            options=["Otomatis", "utf-8", "utf-8-sig", "cp1252", "latin-1"],
            index=0,
            format_func=lambda v: _LABEL_ENCODING.get(v, v),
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
                pesan_err = str(err)
                pose, badge, judul, pesan_kora = _tentukan_status_kora(
                    df_current=None, n_steps=0, error_msg=pesan_err
                )
                _render_ocean_clarity_stage(
                    hero_slot, pose=pose, badge=badge, judul=judul, pesan=pesan_kora
                )
                _render_reaction_card(
                    "kaget",
                    "Ups! Kora kaget saat membaca file",
                    "Pastikan file tidak kosong, berformat CSV/Excel (.xlsx), atau sesuaikan delimiter/encoding di sidebar.",
                )
                st.error(pesan_err)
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
            st.session_state["ai_suggestion"] = None
            st.session_state["ai_suggestion_stack"] = []

    if st.session_state["df_current"] is None:
        _render_welcome_storybook(hero_slot)
        st.info("Unggah file CSV atau Excel (.xlsx) untuk memulai pemeriksaan dan pembersihan data.")
        return

    if st.session_state["upload_info"]:
        st.info(st.session_state["upload_info"])

    df_original: pd.DataFrame = st.session_state["df_original"]
    df_current: pd.DataFrame = st.session_state["df_current"]

    n_duplikat_awal = _cached_duplicates(df_original)
    inf_awal = _cached_inf(df_original)
    kejernihan_awal = _hitung_kejernihan_data(df_original, n_duplikat_awal, inf_awal)

    n_duplikat_kini = _cached_duplicates(df_current)
    inf_counts = _cached_inf(df_current)
    kejernihan_kini = _hitung_kejernihan_data(df_current, n_duplikat_kini, inf_counts)
    n_langkah_kini = len(st.session_state["history"].steps)
    delta_kejernihan = round(kejernihan_kini["skor"] - kejernihan_awal["skor"], 1)

    pose, badge, judul, pesan_kora = _tentukan_status_kora(
        df_current=df_current,
        n_steps=n_langkah_kini,
        n_duplicates=n_duplikat_kini,
        n_missing=kejernihan_kini["n_missing"],
        has_inf=bool(inf_counts),
    )
    _render_ocean_clarity_stage(
        hero_slot,
        pose=pose,
        badge=badge,
        judul=judul,
        pesan=pesan_kora,
        kejernihan=kejernihan_kini,
        delta_skor=delta_kejernihan if n_langkah_kini > 0 else None,
    )

    col_m1, col_m2, col_m3 = st.columns(3)
    col_m1.metric("Jumlah Baris (Saat Ini)", f"{len(df_current):,}")
    col_m2.metric("Jumlah Kolom", f"{len(df_current.columns):,}")
    col_m3.metric("Baris Duplikat", f"{n_duplikat_kini:,}")

    st.caption(f"Menampilkan maksimal {PREVIEW_MAX_ROWS} baris pertama.")
    st.dataframe(df_current.head(PREVIEW_MAX_ROWS), width="stretch")

    # -------------------------------------------------------------------------
    # Bagian 2: Laporan Kualitas & Deteksi Outlier (F2, F3 — src/profiler.py)
    # -------------------------------------------------------------------------
    st.header("2. Laporan Kualitas Data & Deteksi Outlier")
    laporan_sekarang = _cached_profile(df_current)
    _render_visual_kelengkapan(laporan_sekarang)
    st.dataframe(
        laporan_sekarang,
        width="stretch",
        hide_index=True,
        column_config=_CONFIG_KOLOM_PROFIL,
    )

    if inf_counts:
        st.warning(
            f"Nilai ±inf terdeteksi (diabaikan di statistik dasar): {inf_counts}"
        )

    _render_format_tanggal(df_current)

    with st.expander("Deteksi Outlier Kolom Numerik (F3)", expanded=True):
        kolom_numerik = _kolom_numerik_riil(df_current)
        if not kolom_numerik:
            st.info("Tidak ada kolom numerik riil yang dapat diperiksa.")
        else:
            c_out1, c_out2, c_out3 = st.columns(3)
            kolom_out = c_out1.selectbox(
                "Kolom numerik", options=kolom_numerik, key="out_det_col"
            )
            metode_out = c_out2.selectbox(
                "Metode",
                options=["iqr", "zscore"],
                key="out_det_method",
                format_func=lambda v: _LABEL_METODE_OUTLIER.get(v, v),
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
                    _render_visual_outlier(df_current, kolom_out, mask, lower, upper)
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
    # Saran Pembersihan AI (Opsional #25 — plug-and-play ke src/llm_suggest.py)
    # -------------------------------------------------------------------------
    c_ai_btn, c_ai_note = st.columns([2, 3])
    with c_ai_btn:
        if st.button(
            "Minta Rekomendasi Pembersihan AI",
            key="btn_ai_suggest",
            width="stretch",
        ):
            with st.spinner("Kora sedang menyusun rekomendasi pembersihan..."):
                st.session_state["ai_suggestion"] = _minta_rekomendasi_ai(
                    laporan_sekarang,
                    n_rows=len(df_current),
                    n_duplicates=n_duplikat_kini,
                    inf_counts=inf_counts,
                    df=df_current,
                )
    with c_ai_note:
        st.caption(
            "Privasi aman: hanya mengirim ringkasan laporan kualitas "
            "(bukan data mentah). Otomatis memakai fallback bila API key belum diatur."
        )
        st.caption(
            "Rekomendasi AI disusun bertahap sesuai kondisi data saat ini. Klik "
            "**Minta Rekomendasi Pembersihan AI** lagi setelah menerapkan beberapa "
            "perubahan atau Undo untuk memperbarui saran."
        )

    if st.session_state["ai_suggestion"] is not None:
        _render_hasil_rekomendasi_ai(st.session_state["ai_suggestion"], df_current)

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
        format_func=lambda v: _LABEL_AKSI.get(v, v),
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
            format_func=lambda v: _LABEL_STRATEGI_IMPUTE.get(v, v),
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
                "Metode deteksi",
                options=["iqr", "zscore"],
                key="aksi_out_method",
                format_func=lambda v: _LABEL_METODE_OUTLIER.get(v, v),
            )
            default_thr_aksi = 1.5 if metode_aksi == "iqr" else 3.0
            ambang_aksi = c_ao2.number_input(
                "Ambang (threshold)",
                value=default_thr_aksi,
                min_value=0.1,
                key=f"aksi_out_threshold_{metode_aksi}",
            )
            params["action"] = c_ao3.selectbox(
                "Aksi outlier",
                options=["cap", "remove"],
                key="aksi_out_action",
                format_func=lambda v: _LABEL_AKSI_OUTLIER.get(v, v),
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
                    kunci_batas = (
                        f"{kolom_pilihan}_{metode_aksi}_{ambang_aksi}_"
                        f"{len(df_current)}_{n_langkah_kini}"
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
                    label_metode = _LABEL_METODE_OUTLIER.get(metode_aksi, metode_aksi)
                    st.caption(
                        f"Terdeteksi {int(mask_aksi.sum()):,} outlier ({label_metode}). "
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
            format_func=lambda v: _LABEL_TIPE_KONVERSI.get(v, v),
        )

    if st.button("Terapkan Aksi", type="primary", disabled=not aksi_siap):
        df_sebelum = df_current.copy()
        step = Step(action=aksi, column=kolom_pilihan, params=params)
        try:
            df_sesudah = st.session_state["history"].apply(df_current, step)
        except (ValueError, KeyError, TypeError, NotImplementedError) as err:
            pesan_err = _format_error(err)
            st.session_state["last_info"] = None
            st.session_state["last_warning"] = None
            pose_err, badge_err, judul_err, msg_err = _tentukan_status_kora(
                df_current=df_current,
                n_steps=n_langkah_kini,
                error_msg=pesan_err,
            )
            _render_ocean_clarity_stage(
                hero_slot,
                pose=pose_err,
                badge=badge_err,
                judul=judul_err,
                pesan=msg_err,
                kejernihan=kejernihan_kini,
            )
            _render_reaction_card(
                "kaget",
                "Ups! Kora kaget",
                "Aksi belum dapat diterapkan karena validasi berikut — datamu tetap aman dan tidak berubah.",
            )
            st.error(pesan_err)
        else:
            pesan, peringatan = _pesan_hasil_langkah(
                step,
                len(df_sebelum),
                len(df_sesudah),
                st.session_state["history"].last_failed_count,
            )

            st.session_state.setdefault("ai_suggestion_stack", []).append(
                copy.deepcopy(st.session_state.get("ai_suggestion"))
            )
            st.session_state["df_prev"] = df_sebelum
            st.session_state["df_current"] = df_sesudah
            st.session_state["last_info"] = pesan
            st.session_state["last_warning"] = peringatan
            st.session_state["ai_suggestion"] = None
            st.rerun()

    if st.session_state["last_info"]:
        reaksi_pose = "rayakan" if kejernihan_kini["tier"] == "jernih" else "bersih"
        reaksi_judul = (
            "Selesai! Air sudah jernih berkilau"
            if reaksi_pose == "rayakan"
            else "Gelembung bersih bekerja!"
        )
        _render_reaction_card(reaksi_pose, reaksi_judul, st.session_state["last_info"])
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
            {
                **item,
                "aksi": _LABEL_AKSI.get(str(item["aksi"]), str(item["aksi"])),
                "kolom": (
                    ", ".join(str(c) for c in item["kolom"])
                    if isinstance(item["kolom"], list)
                    else str(item["kolom"])
                ),
                "parameter": _format_parameter_log(
                    str(item["aksi"]),
                    item["parameter"] if isinstance(item["parameter"], dict) else {},
                ),
            }
            for item in log_items
        ]
        st.dataframe(
            pd.DataFrame(log_tampil),
            width="stretch",
            hide_index=True,
            column_config=_CONFIG_KOLOM_LOG,
        )
        if st.button("Undo Langkah Terakhir"):
            try:
                st.session_state["df_current"] = st.session_state["history"].undo()
                st.session_state["df_prev"] = None
                st.session_state["last_info"] = "Langkah terakhir berhasil dibatalkan."
                st.session_state["last_warning"] = None
                st.session_state["ai_suggestion"] = _pulihkan_saran_setelah_undo(
                    st.session_state.get("ai_suggestion"),
                    st.session_state.setdefault("ai_suggestion_stack", []),
                )
                st.rerun()
            except IndexError as err:
                st.warning(str(err))

    # -------------------------------------------------------------------------
    # Bagian 6: Perbandingan Laporan Kualitas Sebelum vs Sesudah (AC2 — src/compare.py)
    # -------------------------------------------------------------------------
    st.header("6. Perbandingan Kualitas Sebelum vs Sesudah")
    _render_visual_perbandingan(kejernihan_awal, kejernihan_kini, n_langkah_kini)
    st.subheader("Ringkasan Tingkat Dataset")
    st.dataframe(
        compare_summary(df_original, df_current),
        width="stretch",
        hide_index=True,
        column_config=_CONFIG_KOLOM_RINGKASAN,
    )

    st.subheader("Perbandingan Per Kolom")
    laporan_awal = _cached_profile(df_original)
    st.dataframe(
        compare_reports(laporan_awal, laporan_sekarang),
        width="stretch",
        hide_index=True,
        column_config=_CONFIG_KOLOM_PERBANDINGAN,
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
