from __future__ import annotations

import json
import io
import itertools
import os
import re
import unicodedata
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

import pandas as pd
import requests
import streamlit as st
import streamlit.components.v1 as components
from groq import Groq
from prediction_engine import market_recommendation, shortlist_matches
from odds_helpers import odds_api_double_chance_candidates, build_double_chance_accumulator, odds_api_match_outcome_candidates, calculate_manual_accumulator, odds_api_ai_candidates, generate_targeted_accumulator
from bigballsdata_helpers import fetch_team_player_stats
from api_ninjas_helpers import fetch_matches as fetch_api_ninjas_matches, fetch_standings as fetch_api_ninjas_standings
from openfootball_helpers import COMPETITIONS as OPENFOOTBALL_COMPETITIONS, fetch_competition as fetch_openfootball_competition
from free_football_sources import SOURCE_CATALOG as FREE_FOOTBALL_SOURCE_CATALOG, COMPETITIONS as FREE_DATA_COMPETITIONS, fetch_competition_bundle as fetch_free_data_bundle, fetch_build_summary as fetch_free_data_summary, competition_freshness as free_data_freshness
from elevenfooty_helpers import COMPETITION_ASSETS as ELEVENFOOTY_COMPETITIONS, latest_release as elevenfooty_latest_release, get_player_market_rows as elevenfooty_player_rows, get_team_market_rows as elevenfooty_team_rows, get_player_season_rows as elevenfooty_player_season_rows
import elevenfooty_helpers
# Import opzionale: alcune release del modulo dati potrebbero non esporre lo storico giocatori.
elevenfooty_player_history = getattr(elevenfooty_helpers, "get_player_match_history", None)
from advanced_prediction_engine import estimate_match_intelligence, compare_bookmaker_prices
from winpulse_archive import save_player_match_rows, save_team_match_rows, counts as winpulse_archive_counts, player_history as winpulse_player_history

# ==============================================================================
# 1. CONFIGURAZIONE PAGINA & STILE QUOTARADAR
# ==============================================================================
st.set_page_config(
    page_title="WINPULSE — Intelligenza calcistica",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="collapsed",
)

ROME_TZ = ZoneInfo("Europe/Rome")

st.markdown(
    """
    <style>
        .stApp {
            background: linear-gradient(180deg, #0b1728 0%, #111f33 230px, #eef3f8 230px, #eef3f8 100%);
            color: #142238;
        }
        .block-container {
            padding-top: 1rem;
            padding-bottom: 3.5rem;
            max-width: 1480px;
        }
        .qr-banner {
            background: linear-gradient(125deg, #071629 0%, #123a58 52%, #087e72 100%);
            color: #ffffff;
            border-radius: 18px;
            padding: 20px 24px;
            margin-bottom: 16px;
            box-shadow: 0 12px 26px rgba(15, 23, 42, 0.16);
            border: 1px solid rgba(167, 243, 208, 0.25);
        }
        .qr-badge {
            display: inline-block;
            background: rgba(190, 242, 100, 0.18);
            border: 1px solid rgba(190, 242, 100, 0.48);
            color: #d9f99d;
            font-size: 0.72rem;
            font-weight: 800;
            letter-spacing: 0.06em;
            padding: 3px 10px;
            border-radius: 999px;
            margin-bottom: 8px;
        }
        .qr-title {
            font-size: 1.88rem;
            font-weight: 800;
            margin: 0;
            color: #ffffff;
        }
        .qr-sub {
            margin: 6px 0 0 0;
            color: #e2e8f0;
            font-size: 0.93rem;
        }
        .qr-box {
            background: #ffffff;
            border: 1px solid #cbd5e1;
            border-radius: 14px;
            padding: 16px 18px;
            margin-bottom: 14px;
            box-shadow: 0 4px 12px rgba(15, 23, 42, 0.05);
        }
        .qr-box-title {
            font-size: 1.08rem;
            font-weight: 800;
            color: #0f172a;
            margin-bottom: 10px;
        }
        .qr-pick-card {
            background: #f8fafc;
            border-left: 5px solid #0d9488;
            border-top: 1px solid #e2e8f0;
            border-right: 1px solid #e2e8f0;
            border-bottom: 1px solid #e2e8f0;
            border-radius: 12px;
            padding: 14px 16px;
            margin-top: 10px;
        }
        .qr-status-pill {
            display: inline-block;
            background: #ecfdf5;
            color: #065f46;
            border: 1px solid #a7f3d0;
            border-radius: 999px;
            padding: 4px 12px;
            font-size: 0.82rem;
            font-weight: 700;
            margin-bottom: 10px;
        }
        div[data-testid="stSelectbox"] label {
            font-size: 0.88rem !important;
            font-weight: 800 !important;
            color: #0f172a !important;
        }
        div[data-testid="stSelectbox"] > div > div {
            min-height: 42px !important;
            height: 42px !important;
            padding: 2px 10px !important;
            font-size: 0.92rem !important;
            font-weight: 700 !important;
            border-radius: 10px !important;
            border: 1.5px solid #94a3b8 !important;
            background-color: #ffffff !important;
            cursor: pointer !important;
        }
        div[data-testid="stSelectbox"] > div > div > div {
            color: #0f172a !important;
            overflow: visible !important;
            text-overflow: clip !important;
            white-space: nowrap !important;
        }
        div[data-testid="stSelectbox"] input {
            caret-color: transparent !important;
            color: #0f172a !important;
            pointer-events: auto !important;
            cursor: text !important;
            user-select: auto !important;
            -webkit-user-select: auto !important;
        }
        div[data-testid="stMetric"] {
            background: #ffffff !important;
            border: 1px solid #cbd5e1 !important;
            border-radius: 12px !important;
            padding: 10px 14px !important;
        }
        div[data-testid="stMetric"] label,
        div[data-testid="stMetric"] [data-testid="stMetricValue"],
        div[data-testid="stMetric"] [data-testid="stMetricDelta"] {
            color: #0f172a !important;
        }
        .stButton > button {
            background-color: #087e72 !important;
            color: #ffffff !important;
            border: none !important;
            border-radius: 8px !important;
            font-weight: 700 !important;
            min-height: 42px !important;
        }
        .stButton > button:hover {
            background-color: #06665f !important;
        }

        /* WINPULSE: interfaccia football intelligence responsive */
        :root { color-scheme: light; }
        .stApp { background: #f3f6fb !important; color: #172338 !important; }
        [data-testid="stHeader"] { background: rgba(243,246,251,.92) !important; }
        .block-container { max-width: 1540px !important; padding-top: 1.15rem !important; }
        .qr-banner {
            background: radial-gradient(circle at 88% 12%, rgba(32,201,151,.22), transparent 28%),
                        linear-gradient(105deg,rgba(5,12,25,.97) 0%,rgba(5,24,39,.88) 48%,rgba(5,35,42,.58) 100%), url("https://images.unsplash.com/photo-1772707763637-b33140951647?auto=format&fit=crop&fm=jpg&q=80&w=2200") center 48% / cover no-repeat !important;
            border: 1px solid rgba(115,230,202,.28) !important;
            border-radius: 22px !important; padding: 24px 26px !important;
            box-shadow: 0 18px 42px rgba(9,26,48,.18) !important;
        }
        .qr-title { color:#f8fafc !important; text-shadow:0 2px 18px rgba(0,0,0,.28); letter-spacing: -.045em !important; font-size: clamp(1.8rem,4vw,2.55rem) !important; }
        .qr-sub { max-width: 760px; line-height: 1.55 !important; color: #d7e5f2 !important; }
        .qr-box, div[data-testid="stVerticalBlockBorderWrapper"] {
            border-radius: 18px !important; border: 1px solid #dce5ef !important;
            box-shadow: 0 8px 24px rgba(24,43,69,.055) !important;
        }
        .qr-box { background: #fff !important; padding: 18px 20px !important; }
        .qr-box-title { color: #10243d !important; letter-spacing: -.02em; }
        div[data-testid="stMetric"] {
            background: linear-gradient(180deg,#fff 0%,#f8fbff 100%) !important;
            border: 1px solid #dce5ef !important; border-radius: 15px !important;
            padding: 13px 15px !important; box-shadow: 0 5px 16px rgba(24,43,69,.045);
        }
        div[data-testid="stMetric"] label { color: #60738b !important; font-weight: 700 !important; }
        div[data-testid="stMetric"] [data-testid="stMetricValue"] { color: #10243d !important; font-weight: 800 !important; }
        div[data-testid="stSelectbox"] label, div[data-testid="stTextInput"] label,
        div[data-testid="stNumberInput"] label { color: #334963 !important; font-weight: 750 !important; }
        div[data-testid="stSelectbox"] > div > div, div[data-testid="stTextInput"] input,
        div[data-testid="stNumberInput"] input {
            border: 1px solid #cbd7e5 !important; border-radius: 11px !important;
            background: #fff !important; min-height: 42px !important;
        }
        div[data-testid="stRadio"] > div { gap: .45rem !important; }
        div[data-testid="stRadio"] label {
            background: #e8eef6; border: 1px solid #d7e1ed; border-radius: 11px;
            padding: .48rem .78rem; font-weight: 750; color: #334963 !important;
        }
        div[data-testid="stRadio"] label:has(input:checked) {
            background: #84cc16 !important; border-color: #84cc16 !important; color: #102014 !important;
        }
        div[data-testid="stRadio"] label:has(input:checked) p { color: white !important; }
        .stButton > button {
            background: linear-gradient(115deg,#84cc16,#bef264) !important; color:#102014 !important;
            border: 0 !important; border-radius: 11px !important; min-height: 43px !important;
            font-weight: 800 !important; box-shadow: 0 5px 13px rgba(8,126,114,.16);
        }
        .stButton > button:hover { background: #65a30d !important; color:#fff !important; transform: translateY(-1px); }
        [data-testid="stDataFrame"], [data-testid="stTable"] {
            border: 1px solid #e0e8f1; border-radius: 13px; overflow: hidden;
        }
        [data-testid="stExpander"] { background: #fff; border: 1px solid #dce5ef; border-radius: 14px !important; }
        [data-testid="stCaptionContainer"] { color: #657891 !important; }
        @media (max-width: 700px) {
            .block-container { padding-left: .8rem !important; padding-right: .8rem !important; }
            .qr-banner { padding: 18px !important; border-radius: 16px !important; }
            .qr-box { padding: 13px !important; }
            .wp-visuals { display:none !important; }
            div[data-testid="stRadio"] > div { flex-wrap: wrap !important; }
            div[data-testid="stRadio"] label { padding: .38rem .55rem; font-size: .82rem; }
        }

        /* WINPULSE sportsbook interface refresh */
        :root { color-scheme: dark; }
        .stApp { background:radial-gradient(ellipse at 50% -20%,#16304b 0%,#071321 48%,#050b14 100%) !important;color:#e7f0fa !important; }
        [data-testid="stHeader"] { background:rgba(5,13,24,.94)!important; }
        [data-testid="stSidebar"] { background:#091625!important;border-right:1px solid #20354b!important; }
        [data-testid="stSidebar"] * { color:#dce8f5!important; }
        .block-container { max-width:1600px!important;padding-top:.7rem!important;padding-bottom:3rem!important; }
        .qr-banner { background:linear-gradient(110deg,rgba(3,12,24,.97),rgba(7,40,58,.92)),url("https://images.unsplash.com/photo-1522778119026-d647f0596c20?auto=format&fit=crop&w=1800&q=80") center/cover!important;border:1px solid #1d5260!important;border-radius:17px!important;box-shadow:0 16px 44px #0008!important;padding:24px!important; }
        .qr-box,div[data-testid="stVerticalBlockBorderWrapper"] { background:linear-gradient(145deg,#101f31,#0b1726)!important;border:1px solid #263d54!important;border-radius:15px!important;box-shadow:0 10px 28px #0004!important;color:#e5edf7!important; }
        .qr-box-title { color:#f3f8ff!important;font-size:1.04rem!important;letter-spacing:.02em!important;text-transform:uppercase; }
        h1,h2,h3,h4 { color:#f5f9ff!important;letter-spacing:-.025em!important; }
        div[data-testid="stSelectbox"] label,div[data-testid="stTextInput"] label,div[data-testid="stNumberInput"] label { color:#9fb5cb!important;font-size:.78rem!important;font-weight:800!important;text-transform:uppercase;letter-spacing:.055em; }
        div[data-testid="stSelectbox"] > div > div,div[data-testid="stTextInput"] input,div[data-testid="stNumberInput"] input { background:#071321!important;color:#f1f7ff!important;border:1px solid #35516c!important;border-radius:10px!important;min-height:46px!important; }
        div[data-testid="stRadio"] > div { gap:.45rem!important;flex-wrap:wrap!important; }
        div[data-testid="stRadio"] label { background:#14283d!important;border:1px solid #304a63!important;border-radius:9px!important;padding:.55rem .85rem!important;color:#c7d7e7!important;font-weight:800!important; }
        div[data-testid="stRadio"] label:has(input:checked) { background:linear-gradient(120deg,#00a887,#35d6a5)!important;border-color:#35d6a5!important;color:#031b18!important; }
        .stButton>button { background:linear-gradient(110deg,#00a887,#24c99a)!important;color:#031b18!important;border:1px solid #35d6a5!important;border-radius:10px!important;min-height:45px!important;font-weight:900!important;box-shadow:0 5px 16px #00a88733!important; }
        .stButton>button:hover { background:#49e0b1!important;transform:translateY(-1px); }
        div[data-testid="stMetric"] { background:linear-gradient(145deg,#14283d,#0b1929)!important;border:1px solid #2a4961!important;border-radius:12px!important;padding:13px!important; }
        div[data-testid="stMetric"] label { color:#8fa9c1!important;font-weight:800!important; }
        div[data-testid="stMetric"] [data-testid="stMetricValue"] { color:#5ee6b8!important;font-weight:900!important; }
        [data-testid="stDataFrame"],[data-testid="stTable"] { border:1px solid #2a435a!important;border-radius:12px!important;overflow:hidden; }
        [data-testid="stExpander"] { background:#0d1b2b!important;border:1px solid #294158!important;border-radius:12px!important; }
        .qr-status-pill { background:#092e2c!important;border:1px solid #167b69!important;color:#6ee7bd!important; }
        @media(max-width:700px){.block-container{padding-left:.65rem!important;padding-right:.65rem!important}.qr-banner{padding:16px!important}.wp-visuals{display:none!important}div[data-testid="stRadio"] label{padding:.42rem .55rem!important;font-size:.78rem!important}}


        /* Leggibilità menu a tendina: testo chiaro su superfici scure */
        div[data-testid="stSelectbox"] [data-baseweb="select"] > div {
            background-color: #071321 !important;
            border: 1px solid #52718f !important;
        }
        div[data-testid="stSelectbox"] [data-baseweb="select"] *,
        div[data-testid="stSelectbox"] [data-baseweb="select"] input {
            color: #f7fbff !important;
            -webkit-text-fill-color: #f7fbff !important;
            opacity: 1 !important;
        }
        div[data-testid="stSelectbox"] [data-baseweb="select"] input::placeholder {
            color: #b7c8da !important;
            -webkit-text-fill-color: #b7c8da !important;
            opacity: 1 !important;
        }
        /* Il menu delle opzioni viene renderizzato fuori dal contenitore dello selectbox */
        [data-baseweb="popover"],
        [data-baseweb="popover"] > div,
        [data-baseweb="menu"],
        [role="listbox"] {
            background: #102238 !important;
            color: #f7fbff !important;
            border: 1px solid #42617e !important;
        }
        [role="option"],
        [data-baseweb="menu"] li {
            background: #102238 !important;
            color: #f7fbff !important;
            -webkit-text-fill-color: #f7fbff !important;
            opacity: 1 !important;
            font-weight: 600 !important;
        }
        [role="option"]:hover,
        [role="option"][aria-selected="true"],
        [data-baseweb="menu"] li:hover {
            background: #174b55 !important;
            color: #ffffff !important;
            -webkit-text-fill-color: #ffffff !important;
        }
        [data-baseweb="popover"] [data-baseweb="menu"] *,
        [role="listbox"] * {
            color: #f7fbff !important;
            -webkit-text-fill-color: #f7fbff !important;
        }


        /* WINPULSE mobile sportsbook home: layout sportivo e leggibile */
        .qr-banner {
            min-height:150px!important;display:flex!important;align-items:center!important;
            padding:18px 20px!important;
            background:radial-gradient(circle at 85% 15%,rgba(0,214,164,.22),transparent 30%),
                       linear-gradient(112deg,#061321 0%,#0b2940 62%,#075449 100%)!important;
            border:1px solid #1c5961!important;border-radius:18px!important;
        }
        .qr-badge {background:#063b39!important;color:#79f2ce!important;border-color:#167b69!important;}
        .qr-sub {color:#c6d8e8!important;}
        .wp-match-hero {
            margin:12px 0 18px;padding:17px 18px 14px;border-radius:17px;
            border:1px solid #29465f;background:linear-gradient(135deg,#10263b,#0a1929 72%);
            box-shadow:0 12px 28px rgba(0,0,0,.24);color:#f5f9ff;
        }
        .wp-match-kicker {color:#67e8bd;font-size:.72rem;font-weight:900;letter-spacing:.09em;text-transform:uppercase;margin-bottom:14px;}
        .wp-match-teams {display:grid;grid-template-columns:1fr 44px 1fr;align-items:center;gap:8px;}
        .wp-match-team {min-width:0;display:flex;flex-direction:column;gap:5px;}
        .wp-match-team strong {color:#fff;font-size:clamp(1rem,3vw,1.35rem);font-weight:900;overflow-wrap:anywhere;}
        .wp-match-away {text-align:right;align-items:flex-end;}
        .wp-team-side {color:#8da8c0;font-size:.66rem;font-weight:800;letter-spacing:.1em;}
        .wp-match-versus {color:#62e8bd;font-weight:950;text-align:center;font-size:.85rem;}
        .wp-match-meta {border-top:1px solid #294158;margin-top:14px;padding-top:11px;color:#b8cadd;font-size:.8rem;font-weight:700;}
        .wp-match-meta span {color:#4e718c;padding:0 5px;}
        .qr-box {padding:16px!important;}
        div[data-testid="stRadio"] > div {display:flex!important;flex-wrap:wrap!important;gap:8px!important;}
        div[data-testid="stRadio"] label {
            flex:1 1 auto!important;justify-content:center!important;min-height:42px!important;
            text-align:center!important;background:#11283d!important;border:1px solid #34516b!important;
            border-radius:11px!important;padding:9px 12px!important;
        }
        div[data-testid="stRadio"] label p {color:#dce9f5!important;font-weight:800!important;}
        div[data-testid="stRadio"] label:has(input:checked) {background:linear-gradient(120deg,#00a887,#35d6a5)!important;border-color:#35d6a5!important;}
        div[data-testid="stRadio"] label:has(input:checked) p {color:#041b18!important;}
        @media(max-width:700px) {
            .block-container {padding-top:.35rem!important;padding-left:.55rem!important;padding-right:.55rem!important;}
            .qr-banner {min-height:125px!important;padding:15px!important;border-radius:14px!important;}
            .qr-title {font-size:1.75rem!important;}
            .qr-sub {font-size:.8rem!important;line-height:1.4!important;}
            .qr-box {padding:12px!important;border-radius:14px!important;}
            .qr-box-title {font-size:.92rem!important;}
            div[data-testid="stRadio"] > div {gap:6px!important;}
            div[data-testid="stRadio"] label {flex:1 1 calc(50% - 6px)!important;min-height:44px!important;padding:8px 6px!important;}
            .wp-match-hero {padding:14px!important;margin:9px 0 14px!important;}
            .wp-match-meta {font-size:.73rem!important;}
            div[data-testid="stSelectbox"] label {font-size:.72rem!important;}
            .stButton>button {min-height:46px!important;}

        }
        
        /* Contrasto definitivo: regole dopo i vecchi temi in conflitto */
        .stApp,[data-testid="stAppViewContainer"] {background:#071321!important;color:#eaf2fb!important;}
        [data-testid="stAppViewContainer"] .stMarkdown,
        [data-testid="stAppViewContainer"] .stMarkdown p,
        [data-testid="stAppViewContainer"] .stMarkdown li,
        [data-testid="stAppViewContainer"] .stMarkdown strong,
        [data-testid="stAppViewContainer"] .stText,
        [data-testid="stAppViewContainer"] [data-testid="stCaptionContainer"] {color:#e4edf7!important;}
        [data-testid="stAppViewContainer"] label,
        [data-testid="stAppViewContainer"] [data-testid="stWidgetLabel"] p {color:#d5e2ef!important;}
        [data-testid="stSelectbox"] [data-baseweb="select"] > div {background:#102238!important;border:1px solid #58738e!important;}
        [data-testid="stSelectbox"] [data-baseweb="select"] *,
        [data-testid="stSelectbox"] [data-baseweb="select"] input {color:#ffffff!important;-webkit-text-fill-color:#ffffff!important;opacity:1!important;}
        [data-baseweb="popover"],[data-baseweb="popover"] > div,[data-baseweb="menu"],[role="listbox"] {background:#102238!important;color:#ffffff!important;border:1px solid #52718d!important;}
        [role="option"],[data-baseweb="menu"] li,[role="option"] *,[data-baseweb="menu"] li * {background:#102238!important;color:#ffffff!important;-webkit-text-fill-color:#ffffff!important;opacity:1!important;font-weight:650!important;}
        [role="option"]:hover,[role="option"][aria-selected="true"],[data-baseweb="menu"] li:hover {background:#075b50!important;color:#ffffff!important;-webkit-text-fill-color:#ffffff!important;}
        [data-testid="stTextInput"] input,[data-testid="stNumberInput"] input,[data-testid="stDateInput"] input,[data-testid="stTimeInput"] input,[data-testid="stTextArea"] textarea {background:#102238!important;color:#ffffff!important;-webkit-text-fill-color:#ffffff!important;border:1px solid #58738e!important;}
        [data-testid="stExpander"] summary p {color:#f4f8ff!important;}
        .qr-box,.qr-box p,.qr-box div {color:#e4edf7;}
        .qr-box-title,.qr-banner .qr-title {color:#ffffff!important;}
        .qr-banner .qr-sub {color:#e1edf7!important;}
        @media(max-width:700px) {
            .qr-banner {background:linear-gradient(120deg,#061321,#0b3545 70%,#075449)!important;}
            [data-testid="stSelectbox"] [data-baseweb="select"] {min-height:48px!important;}
            [role="option"] {min-height:44px!important;padding-top:10px!important;padding-bottom:10px!important;}
        }

        /* WINPULSE sportsbook skin: chiaro, alto contrasto, con header navy */
        .stApp,[data-testid="stAppViewContainer"] {background:#f1f4f8!important;color:#142238!important;}
        [data-testid="stHeader"] {background:#102b50!important;}
        [data-testid="stAppViewContainer"] .stMarkdown,
        [data-testid="stAppViewContainer"] .stMarkdown p,
        [data-testid="stAppViewContainer"] .stMarkdown li,
        [data-testid="stAppViewContainer"] .stMarkdown strong,
        [data-testid="stAppViewContainer"] .stText,
        [data-testid="stAppViewContainer"] [data-testid="stCaptionContainer"],
        [data-testid="stAppViewContainer"] label,
        [data-testid="stAppViewContainer"] [data-testid="stWidgetLabel"] p {color:#142238!important;}
        .qr-banner {background:linear-gradient(115deg,#102b50,#174a78 65%,#087e69)!important;border:0!important;border-radius:0 0 20px 20px!important;}
        .qr-banner .qr-title,.qr-banner .qr-sub,.qr-banner .qr-badge,.qr-banner #qr-live-clock {color:#fff!important;}
        .qr-box {background:#fff!important;border:1px solid #d8e0e9!important;border-radius:16px!important;box-shadow:0 5px 18px rgba(13,36,62,.07)!important;color:#142238!important;}
        .qr-box-title {color:#102b50!important;font-weight:900!important;}
        [data-testid="stSelectbox"] label,[data-testid="stTextInput"] label,[data-testid="stNumberInput"] label {color:#18314d!important;font-weight:800!important;}
        [data-testid="stSelectbox"] [data-baseweb="select"] > div {background:#fff!important;border:1.5px solid #aebed0!important;min-height:48px!important;}
        [data-testid="stSelectbox"] [data-baseweb="select"] *,
        [data-testid="stSelectbox"] [data-baseweb="select"] input {color:#12243a!important;-webkit-text-fill-color:#12243a!important;opacity:1!important;}
        [data-baseweb="popover"],[data-baseweb="popover"] > div,[data-baseweb="menu"],[role="listbox"] {background:#fff!important;color:#12243a!important;border:1px solid #aebed0!important;box-shadow:0 12px 30px #102b5026!important;}
        [role="option"],[data-baseweb="menu"] li,[role="option"] *,[data-baseweb="menu"] li * {background:#fff!important;color:#12243a!important;-webkit-text-fill-color:#12243a!important;opacity:1!important;font-weight:650!important;}
        [role="option"]:hover,[role="option"][aria-selected="true"],[data-baseweb="menu"] li:hover {background:#e2f5ef!important;color:#075b50!important;-webkit-text-fill-color:#075b50!important;}
        [data-testid="stTextInput"] input,[data-testid="stNumberInput"] input,[data-testid="stDateInput"] input,[data-testid="stTextArea"] textarea {background:#fff!important;color:#12243a!important;-webkit-text-fill-color:#12243a!important;border:1px solid #aebed0!important;}
        [data-testid="stRadio"] label {background:#fff!important;border:1px solid #cbd6e2!important;border-radius:12px!important;padding:9px 12px!important;}
        [data-testid="stRadio"] label p {color:#18314d!important;font-weight:800!important;}
        [data-testid="stRadio"] label:has(input:checked) {background:#0b8d72!important;border-color:#0b8d72!important;}
        [data-testid="stRadio"] label:has(input:checked) p {color:#fff!important;}
        .wp-home-nav [data-testid="stButton"] button {background:#102b50!important;color:#fff!important;border:1px solid #244e78!important;border-radius:12px!important;min-height:48px!important;font-weight:850!important;}
        .wp-home-nav [data-testid="stButton"] button:hover {background:#087e69!important;border-color:#087e69!important;}
        .wp-event-card {background:#fff;border:1px solid #d9e2ec;border-radius:14px;padding:13px 14px;margin:6px 0;box-shadow:0 4px 12px rgba(16,43,80,.06);color:#142238;}
        .wp-event-league {font-size:.68rem;color:#087e69;font-weight:900;letter-spacing:.07em;text-transform:uppercase;margin-bottom:8px;}
        .wp-event-teams {font-size:.96rem;font-weight:850;color:#102b50;line-height:1.5;}
        .wp-event-date {font-size:.75rem;color:#60758c;margin-top:6px;font-weight:650;}
        .wp-match-hero {background:linear-gradient(125deg,#102b50,#174a78)!important;border:0!important;}
        .wp-match-hero * {color:#fff!important;}
        .stButton>button {border-radius:11px!important;font-weight:800!important;}
        @media(max-width:700px) {
            .block-container {padding-left:.55rem!important;padding-right:.55rem!important;padding-top:.45rem!important;}
            .qr-banner {padding:15px!important;}
            .wp-home-nav [data-testid="stButton"] button {font-size:.78rem!important;padding:7px 3px!important;}
            .wp-event-card {padding:11px!important;}

        /* Fix definitivo menu BaseWeb/Streamlit: contrasto su testo, placeholder e opzioni */
        [data-testid="stSelectbox"] [data-baseweb="select"],
        [data-testid="stSelectbox"] [data-baseweb="select"] > div,
        [data-testid="stSelectbox"] [data-baseweb="select"] [class*="control"] {
            background:#ffffff!important;border-color:#7890a8!important;
        }
        [data-testid="stSelectbox"] [data-baseweb="select"] span,
        [data-testid="stSelectbox"] [data-baseweb="select"] input,
        [data-testid="stSelectbox"] [data-baseweb="select"] div,
        [data-testid="stSelectbox"] [data-baseweb="select"] svg {
            color:#10243a!important;-webkit-text-fill-color:#10243a!important;opacity:1!important;
        }
        [data-testid="stSelectbox"] input::placeholder {
            color:#52677d!important;-webkit-text-fill-color:#52677d!important;opacity:1!important;
        }
        body [data-baseweb="popover"],
        body [data-baseweb="popover"] > div,
        body [data-baseweb="popover"] [data-baseweb="menu"],
        body [data-baseweb="popover"] ul,
        body [role="listbox"] {
            background:#ffffff!important;color:#10243a!important;opacity:1!important;
        }
        body [data-baseweb="popover"] [role="option"],
        body [data-baseweb="popover"] [role="option"] *,
        body [role="listbox"] [role="option"],
        body [role="listbox"] [role="option"] *,
        body [data-baseweb="menu"] li,
        body [data-baseweb="menu"] li * {
            background-color:#ffffff!important;color:#10243a!important;
            -webkit-text-fill-color:#10243a!important;opacity:1!important;
            text-shadow:none!important;
        }
        body [data-baseweb="popover"] [role="option"]:hover,
        body [data-baseweb="popover"] [role="option"][aria-selected="true"],
        body [role="listbox"] [role="option"]:hover,
        body [role="listbox"] [role="option"][aria-selected="true"] {
            background-color:#dff5ee!important;color:#075b50!important;
            -webkit-text-fill-color:#075b50!important;
        }
        .wp-home-nav [data-testid="stButton"] button {
            display:flex!important;align-items:center!important;justify-content:center!important;
            min-height:50px!important;background:#102b50!important;color:#ffffff!important;
            border:1px solid #244e78!important;border-radius:12px!important;font-weight:900!important;
        }
        .wp-home-nav [data-testid="stButton"] button p {color:#ffffff!important;}
        .wp-home-nav [data-testid="stButton"] button:hover {background:#087e69!important;}
        }

        /* Ultimo override mirato ai menu: il tema sportsbook resta invariato,
           ma il testo del valore e del placeholder deve essere leggibile su mobile. */
        html body [data-testid="stSelectbox"] [data-baseweb="select"],
        html body [data-testid="stSelectbox"] [data-baseweb="select"] > div,
        html body [data-testid="stSelectbox"] [role="combobox"] {
            background-color:#ffffff!important;
            color:#102b50!important;
            border-color:#8da2b8!important;
            opacity:1!important;
        }
        html body [data-testid="stSelectbox"] [data-baseweb="select"] *,
        html body [data-testid="stSelectbox"] [role="combobox"] * {
            color:#102b50!important;
            -webkit-text-fill-color:#102b50!important;
            opacity:1!important;
            text-shadow:none!important;
        }
        html body [data-testid="stSelectbox"] input,
        html body [data-testid="stSelectbox"] input::placeholder {
            color:#102b50!important;
            -webkit-text-fill-color:#102b50!important;
            opacity:1!important;
        }
        html body [data-baseweb="popover"],
        html body [data-baseweb="popover"] [data-baseweb="menu"],
        html body [data-baseweb="popover"] [role="listbox"] {
            background:#ffffff!important;
            color:#102b50!important;
            opacity:1!important;
        }
        html body [data-baseweb="popover"] [role="option"],
        html body [data-baseweb="popover"] [role="option"] *,
        html body [data-baseweb="menu"] li,
        html body [data-baseweb="menu"] li * {
            background:#ffffff!important;
            color:#102b50!important;
            -webkit-text-fill-color:#102b50!important;
            opacity:1!important;
            text-shadow:none!important;
        }
        html body [data-baseweb="popover"] [role="option"]:hover,
        html body [data-baseweb="popover"] [role="option"][aria-selected="true"] {
            background:#e2f5ef!important;
            color:#075b50!important;
            -webkit-text-fill-color:#075b50!important;
        }
        
        /* WINPULSE: contrasto coerente e navigazione persistente su mobile */
        .stApp,[data-testid="stAppViewContainer"] {background:#f1f5fa!important;color:#172b45!important;}
        [data-testid="stAppViewContainer"] .stMarkdown,
        [data-testid="stAppViewContainer"] .stMarkdown p,
        [data-testid="stAppViewContainer"] .stMarkdown li,
        [data-testid="stAppViewContainer"] .stCaptionContainer {color:#334963!important;}
        h1,h2,h3,h4 {color:#102b50!important;}
        .qr-box,div[data-testid="stVerticalBlockBorderWrapper"] {
            background:#ffffff!important;color:#172b45!important;
            border:1px solid #d5dfeb!important;box-shadow:0 7px 20px rgba(16,43,80,.08)!important;
        }
        .qr-box-title {color:#102b50!important;}
        .wp-match-hero {background:linear-gradient(130deg,#12365d,#0b2747)!important;color:#ffffff!important;}
        .wp-match-kicker,.wp-match-versus {color:#65e6bd!important;}
        .wp-match-team strong {color:#ffffff!important;}
        .wp-team-side {color:#d5e4f2!important;}
        .wp-match-meta {color:#e0eaf4!important;border-color:#41617f!important;}
        .wp-home-nav [data-testid="stButton"] button,
        .stButton>button {
            background:linear-gradient(115deg,#12365d,#1c527c)!important;
            color:#ffffff!important;border:1px solid #52789b!important;
            border-radius:12px!important;font-weight:850!important;
            min-height:48px!important;box-shadow:0 4px 12px rgba(16,43,80,.14)!important;
        }
        .wp-home-nav [data-testid="stButton"] button p,
        .stButton>button p {color:#ffffff!important;}
        .wp-home-nav [data-testid="stButton"] button:hover,
        .stButton>button:hover {background:#087e69!important;color:#ffffff!important;}
        div[data-testid="stRadio"] label {background:#e8eef5!important;border:1px solid #c6d3e1!important;color:#183653!important;}
        div[data-testid="stRadio"] label p {color:#183653!important;}
        div[data-testid="stRadio"] label:has(input:checked) {background:#087e69!important;border-color:#087e69!important;}
        div[data-testid="stRadio"] label:has(input:checked) p {color:#ffffff!important;}
        [data-testid="stDataFrame"],[data-testid="stTable"] {background:#ffffff!important;border:1px solid #cbd7e4!important;}
        [data-testid="stDataFrame"] * {color:#172b45!important;}
        [data-testid="stCaptionContainer"] {color:#52677f!important;}
        .qr-status-pill {background:#e1f7ef!important;color:#075b50!important;border-color:#8ed8c2!important;}
        @media(max-width:700px){
            .wp-home-nav [data-testid="stButton"] button {min-height:48px!important;font-size:.82rem!important;}
            div[data-testid="stRadio"] label {background:#e8eef5!important;}
        }
    
/* WINPULSE definitive light sportsbook palette */
.stApp,[data-testid="stAppViewContainer"]{background:#edf2f8!important;color:#172b45!important}
[data-testid="stHeader"]{background:rgba(237,242,248,.96)!important}
.block-container{max-width:1480px!important;width:100%!important;padding-left:clamp(.65rem,2vw,1.5rem)!important;padding-right:clamp(.65rem,2vw,1.5rem)!important;overflow-x:hidden!important}
h1,h2,h3,h4{color:#102b50!important}
[data-testid="stAppViewContainer"] .stMarkdown,[data-testid="stAppViewContainer"] .stMarkdown p,[data-testid="stAppViewContainer"] .stMarkdown li,[data-testid="stAppViewContainer"] label,[data-testid="stCaptionContainer"],[data-testid="stWidgetLabel"] p{color:#334963!important}
.qr-banner{background:linear-gradient(115deg,#102b50 0%,#174a78 65%,#087e69 100%)!important;border:1px solid #2e6684!important;border-radius:18px!important}
.qr-banner .qr-title,.qr-banner .qr-sub,.qr-banner .qr-badge,.qr-banner #qr-live-clock{color:#fff!important}
.qr-box,div[data-testid="stVerticalBlockBorderWrapper"]{background:#fff!important;color:#172b45!important;border:1px solid #d5dfeb!important;border-radius:16px!important;box-shadow:0 6px 18px rgba(16,43,80,.07)!important}
.qr-box-title{color:#102b50!important}
[data-testid="stSelectbox"] label,[data-testid="stTextInput"] label,[data-testid="stNumberInput"] label,[data-testid="stSlider"] label{color:#183653!important;font-weight:800!important}
[data-testid="stSelectbox"] [data-baseweb="select"],[data-testid="stSelectbox"] [data-baseweb="select"]>div,[data-testid="stSelectbox"] [role="combobox"]{background:#fff!important;border:1.5px solid #9aacc0!important;border-radius:11px!important;min-height:48px!important}
[data-testid="stSelectbox"] [data-baseweb="select"] *,[data-testid="stSelectbox"] input,[data-testid="stSelectbox"] svg{color:#102b50!important;-webkit-text-fill-color:#102b50!important;opacity:1!important}
[data-baseweb="popover"],[data-baseweb="popover"]>div,[data-baseweb="popover"] [data-baseweb="menu"],[data-baseweb="popover"] [role="listbox"],[role="listbox"]{background:#fff!important;color:#102b50!important;border:1px solid #aebed0!important;box-shadow:0 12px 30px rgba(16,43,80,.18)!important}
[data-baseweb="popover"] [role="option"],[data-baseweb="popover"] [role="option"] *,[data-baseweb="menu"] li,[data-baseweb="menu"] li *{background:#fff!important;color:#102b50!important;-webkit-text-fill-color:#102b50!important;opacity:1!important;font-weight:650!important}
[data-baseweb="popover"] [role="option"]:hover,[data-baseweb="popover"] [role="option"][aria-selected="true"],[data-baseweb="menu"] li:hover{background:#dff5ee!important;color:#075b50!important;-webkit-text-fill-color:#075b50!important}
[data-testid="stTextInput"] input,[data-testid="stNumberInput"] input,[data-testid="stDateInput"] input,[data-testid="stTextArea"] textarea{background:#fff!important;color:#102b50!important;-webkit-text-fill-color:#102b50!important;border:1.5px solid #9aacc0!important;border-radius:10px!important}
.stButton>button,.wp-home-nav [data-testid="stButton"] button{background:linear-gradient(115deg,#12365d,#1c527c)!important;color:#fff!important;border:1px solid #52789b!important;border-radius:12px!important;font-weight:850!important;min-height:48px!important;box-shadow:0 4px 12px rgba(16,43,80,.13)!important}
.stButton>button p,.wp-home-nav [data-testid="stButton"] button p{color:#fff!important}
.stButton>button:hover,.wp-home-nav [data-testid="stButton"] button:hover{background:#087e69!important;border-color:#087e69!important;color:#fff!important}
.wp-home-nav [data-testid="stButton"] button{min-height:54px!important;font-size:.88rem!important}
[data-testid="stRadio"] label{background:#e8eef5!important;border:1px solid #c6d3e1!important;border-radius:11px!important}
[data-testid="stRadio"] label p{color:#183653!important}
[data-testid="stRadio"] label:has(input:checked){background:#087e69!important;border-color:#087e69!important}
[data-testid="stRadio"] label:has(input:checked) p{color:#fff!important}
[data-testid="stMetric"]{background:#fff!important;border:1px solid #d5dfeb!important;border-radius:14px!important}
[data-testid="stMetric"] label{color:#60758c!important}
[data-testid="stMetric"] [data-testid="stMetricValue"]{color:#102b50!important}
[data-testid="stDataFrame"],[data-testid="stTable"]{background:#fff!important;border:1px solid #cbd7e4!important;border-radius:12px!important;max-width:100%!important}
.wp-match-hero{background:linear-gradient(130deg,#12365d,#0b2747)!important}
.wp-match-hero *{color:#fff!important}
.wp-match-kicker,.wp-match-versus{color:#65e6bd!important}
.wp-team-side{color:#d5e4f2!important}
.wp-match-meta{color:#e0eaf4!important;border-color:#41617f!important}
.qr-status-pill{background:#e1f7ef!important;color:#075b50!important;border-color:#8ed8c2!important}
@media(max-width:700px){.block-container{padding-left:.55rem!important;padding-right:.55rem!important;padding-top:.45rem!important}.qr-banner{padding:15px!important;min-height:120px!important}.qr-box{padding:12px!important}.wp-home-nav [data-testid="stButton"] button{min-height:48px!important;font-size:.78rem!important;padding:6px 3px!important}[data-testid="stMetric"]{padding:9px!important}[data-testid="stDataFrame"]{overflow-x:auto!important}}



        /* Streamlit/BaseWeb: non disabilitare mai il target di input del select.
           La selezione deve essere cliccabile anche su Android/touch. */
        div[data-testid="stSelectbox"] [data-baseweb="select"],
        div[data-testid="stSelectbox"] [data-baseweb="select"] input,
        div[data-testid="stSelectbox"] [role="combobox"] {
            pointer-events: auto !important;
            touch-action: manipulation !important;
            cursor: pointer !important;
        }
        div[data-testid="stSelectbox"] [data-baseweb="select"] input {
            user-select: auto !important;
            -webkit-user-select: auto !important;
            caret-color: transparent !important;
        }
        /* FIX DEFINITIVO: tutti i livelli del controllo selectbox devono essere chiari.
           Streamlit/BaseWeb applica il colore scuro anche al wrapper e alla freccia su mobile. */
        html body div[data-testid="stSelectbox"] > div,
        html body div[data-testid="stSelectbox"] > div > div,
        html body div[data-testid="stSelectbox"] [data-baseweb="select"],
        html body div[data-testid="stSelectbox"] [data-baseweb="select"] > div,
        html body div[data-testid="stSelectbox"] [role="combobox"] {
            background-color: #ffffff !important;
            background: #ffffff !important;
            color: #102b50 !important;
            border-color: #9aacc0 !important;
            -webkit-text-fill-color: #102b50 !important;
            opacity: 1 !important;
        }
        html body div[data-testid="stSelectbox"] [data-baseweb="select"] [class*="singleValue"],
        html body div[data-testid="stSelectbox"] [data-baseweb="select"] [class*="placeholder"],
        html body div[data-testid="stSelectbox"] [data-baseweb="select"] [class*="input"],
        html body div[data-testid="stSelectbox"] [data-baseweb="select"] [class*="indicator"],
        html body div[data-testid="stSelectbox"] [data-baseweb="select"] svg {
            background-color: #ffffff !important;
            color: #102b50 !important;
            fill: #102b50 !important;
            -webkit-text-fill-color: #102b50 !important;
            opacity: 1 !important;
        }
        html body div[data-testid="stSelectbox"] [data-baseweb="select"] input {
            background: transparent !important;
            color: #102b50 !important;
            -webkit-text-fill-color: #102b50 !important;
        }
        html body [data-baseweb="popover"],
        html body [data-baseweb="popover"] > div,
        html body [data-baseweb="popover"] [data-baseweb="menu"],
        html body [data-baseweb="popover"] [role="listbox"],
        html body [role="listbox"] {
            background: #ffffff !important;
            color: #102b50 !important;
            border-color: #c5d2df !important;
        }
        html body [data-baseweb="popover"] [role="option"],
        html body [data-baseweb="popover"] [role="option"] *,
        html body [role="listbox"] [role="option"],
        html body [role="listbox"] [role="option"] * {
            background: #ffffff !important;
            color: #102b50 !important;
            -webkit-text-fill-color: #102b50 !important;
            opacity: 1 !important;
        }
        html body [data-baseweb="popover"] [role="option"]:hover,
        html body [data-baseweb="popover"] [role="option"][aria-selected="true"],
        html body [role="listbox"] [role="option"]:hover,
        html body [role="listbox"] [role="option"][aria-selected="true"] {
            background: #dff5ee !important;
            color: #075b50 !important;
            -webkit-text-fill-color: #075b50 !important;
        }


        /* WINPULSE mobile-first polish: compact navigation, readable cards and touch targets */
        .block-container { max-width: 1320px !important; padding-left: clamp(.65rem,2vw,1.5rem) !important; padding-right: clamp(.65rem,2vw,1.5rem) !important; }
        .qr-banner { margin-bottom: 1rem !important; }
        .qr-title { line-height: 1.12 !important; }
        .qr-status-pill { display:inline-flex !important; flex-wrap:wrap !important; align-items:center !important; gap:.3rem !important; max-width:100% !important; line-height:1.45 !important; }
        [data-testid="stVerticalBlockBorderWrapper"], .qr-box { border-radius:16px !important; }
        [data-testid="stDataFrame"] { max-width:100% !important; }
        [data-testid="stDataFrame"] iframe { max-width:100% !important; }
        div[data-testid="stSelectbox"] [data-baseweb="select"],
        div[data-testid="stSelectbox"] [data-baseweb="select"] input,
        div[data-testid="stSelectbox"] [role="combobox"] {
            pointer-events:auto !important; touch-action:manipulation !important; cursor:pointer !important;
        }
        .stButton > button, .stDownloadButton > button {
            min-height:46px !important; white-space:normal !important; line-height:1.2 !important;
            padding:.55rem .7rem !important; font-size:.9rem !important;
        }
        div[data-testid="stNumberInput"] input, div[data-testid="stTextInput"] input { min-height:44px !important; }
        @media (max-width: 760px) {
            .block-container { padding-top:.45rem !important; padding-bottom:1.4rem !important; }
            .qr-banner { padding:16px !important; border-radius:14px !important; }
            .qr-title { font-size:1.65rem !important; }
            .qr-sub { font-size:.84rem !important; }
            [data-testid="stHorizontalBlock"] { flex-wrap:wrap !important; gap:.5rem !important; }
            [data-testid="stHorizontalBlock"] > [data-testid="column"] {
                flex:1 1 calc(50% - .5rem) !important; min-width:calc(50% - .5rem) !important; width:calc(50% - .5rem) !important;
            }
            [data-testid="stMetric"] { padding:9px 10px !important; }
            [data-testid="stMetricValue"] { font-size:1.25rem !important; }
            h1 { font-size:1.55rem !important; }
            h2 { font-size:1.28rem !important; }
            h3 { font-size:1.08rem !important; }
            .stButton > button { font-size:.82rem !important; min-height:48px !important; }
            [data-testid="stDataFrame"] { font-size:.78rem !important; }
            [data-testid="stExpander"] summary { padding:.65rem !important; }
        }

        /* WINPULSE ACCESSIBILITY PATCH · contrasto e leggibilità */
        .stApp { background: #edf3f9 !important; color: #172b43 !important; }
        [data-testid="stHeader"] { background: rgba(237,243,249,.97) !important; }
        [data-testid="stSidebar"] {
            background: #07182a !important;
            border-right: 1px solid #29445f !important;
        }
        [data-testid="stSidebar"] * { color: #f1f6fc !important; }
        [data-testid="stSidebar"] [data-testid="stCaptionContainer"],
        [data-testid="stSidebar"] small { color: #bdcddd !important; }
        [data-testid="stSidebar"] [data-testid="stExpander"] {
            background: #10263b !important;
            border: 1px solid #54718c !important;
        }
        [data-testid="stSidebar"] [data-testid="stExpander"] summary,
        [data-testid="stSidebar"] [data-testid="stExpander"] summary p {
            color: #ffffff !important; font-weight: 800 !important;
        }
        .block-container { color: #172b43 !important; }
        .block-container h1, .block-container h2, .block-container h3,
        .block-container h4, .block-container p, .block-container label,
        .block-container [data-testid="stMarkdownContainer"] {
            color: #172b43;
        }
        .qr-box, div[data-testid="stVerticalBlockBorderWrapper"] {
            background: #ffffff !important;
            border: 1px solid #b8c8d8 !important;
            color: #172b43 !important;
            box-shadow: 0 7px 22px rgba(13,35,59,.10) !important;
        }
        .qr-box-title, .qr-box strong { color: #10243b !important; }
        [data-testid="stCaptionContainer"], .stCaption {
            color: #536a82 !important;
        }
        div[data-testid="stSelectbox"] label,
        div[data-testid="stRadio"] label p {
            color: #243b55 !important;
            font-weight: 800 !important;
        }
        div[data-testid="stSelectbox"] [data-baseweb="select"] > div {
            background: #ffffff !important;
            border: 2px solid #55718c !important;
            color: #10243b !important;
            min-height: 46px !important;
        }
        div[data-testid="stSelectbox"] [data-baseweb="select"] *,
        div[data-testid="stSelectbox"] [data-baseweb="select"] input {
            color: #10243b !important;
            -webkit-text-fill-color: #10243b !important;
            font-size: 16px !important;
            opacity: 1 !important;
        }
        [data-baseweb="popover"], [data-baseweb="menu"], [role="listbox"] {
            background: #ffffff !important;
            border: 1px solid #8da3b8 !important;
        }
        [role="option"], [data-baseweb="menu"] li {
            background: #ffffff !important;
            color: #10243b !important;
            -webkit-text-fill-color: #10243b !important;
            font-weight: 650 !important;
        }
        [role="option"]:hover, [role="option"][aria-selected="true"],
        [data-baseweb="menu"] li:hover {
            background: #d9f4ed !important;
            color: #073b35 !important;
            -webkit-text-fill-color: #073b35 !important;
        }
        div[data-testid="stRadio"] label {
            background: #e4edf5 !important;
            border: 1px solid #9aafc3 !important;
            color: #172b43 !important;
        }
        div[data-testid="stRadio"] label:has(input:checked) {
            background: #007f70 !important;
            border-color: #00a88f !important;
        }
        div[data-testid="stRadio"] label:has(input:checked) p {
            color: #ffffff !important;
        }
        .stButton > button {
            background: linear-gradient(110deg,#007f70,#00a88f) !important;
            color: #ffffff !important;
            border: 1px solid #00695d !important;
            font-weight: 850 !important;
        }
        .stButton > button:hover { background: #00695d !important; color: #ffffff !important; }
        div[data-testid="stMetric"] label { color: #526a82 !important; }
        div[data-testid="stMetric"] [data-testid="stMetricValue"] { color: #006b60 !important; }
        @media (max-width: 700px) {
            .block-container { color: #172b43 !important; }
            [data-testid="stSidebar"] { border-right: 0 !important; }
            div[data-testid="stSelectbox"] [data-baseweb="select"] { min-height: 48px !important; }
        }

        /* FIX REALE: superfici chiare + testo scuro, incluse metriche e tabelle.
           Le schede evento mantengono il proprio tema blu con testo bianco. */
        [data-testid="stAppViewContainer"] { background:#edf2f8 !important; color:#172b45 !important; }
        .block-container, .block-container p, .block-container li,
        .block-container [data-testid="stMarkdownContainer"],
        .block-container [data-testid="stMarkdownContainer"] p,
        .block-container [data-testid="stCaptionContainer"],
        .block-container label { color:#243b55 !important; }
        .block-container h1,.block-container h2,.block-container h3,
        .block-container h4 { color:#102b50 !important; }
        [data-testid="stVerticalBlockBorderWrapper"],
        [data-testid="stMetric"],
        [data-testid="stDataFrame"],
        [data-testid="stTable"] {
            background:#ffffff !important;
            color:#172b45 !important;
            border-color:#cbd7e4 !important;
        }
        [data-testid="stMetric"] {
            border:1px solid #cbd7e4 !important;
            box-shadow:0 4px 12px rgba(16,43,80,.08) !important;
        }
        [data-testid="stMetric"] label,
        [data-testid="stMetric"] [data-testid="stMetricLabel"],
        [data-testid="stMetric"] [data-testid="stMetricValue"],
        [data-testid="stMetric"] [data-testid="stMetricDelta"] {
            color:#102b50 !important;
            -webkit-text-fill-color:#102b50 !important;
            opacity:1 !important;
        }
        [data-testid="stDataFrame"] *,
        [data-testid="stTable"] * {
            color:#172b45 !important;
            -webkit-text-fill-color:#172b45 !important;
        }
        .wp-match-hero, .wp-match-hero * { color:#ffffff !important; }
        .wp-match-kicker,.wp-match-versus { color:#65e6bd !important; }
        .wp-team-side { color:#d5e4f2 !important; }
        [data-testid="stSidebar"] { background:#07182a !important; }
        [data-testid="stSidebar"] * { color:#f1f6fc !important; }

        /* Ultima regola: nessun testo scuro su schede scure.
           Superfici dati e metriche sempre chiare per leggibilità mobile. */
        :root { color-scheme: light !important; }
        div[data-testid="stMetric"] {
            background:#ffffff !important;
            background-image:none !important;
            border:1px solid #b9c9d9 !important;
            border-radius:14px !important;
            box-shadow:0 5px 16px rgba(16,43,80,.09) !important;
        }
        div[data-testid="stMetric"] *,
        div[data-testid="stMetric"] label,
        div[data-testid="stMetric"] [data-testid="stMetricLabel"],
        div[data-testid="stMetric"] [data-testid="stMetricValue"],
        div[data-testid="stMetric"] [data-testid="stMetricDelta"] {
            color:#102b50 !important;
            -webkit-text-fill-color:#102b50 !important;
            opacity:1 !important;
            text-shadow:none !important;
        }
        .qr-box,.qr-box p,.qr-box div,.qr-box strong,
        .qr-pick-card,.qr-pick-card * {
            color:#172b45 !important;
            -webkit-text-fill-color:#172b45 !important;
            text-shadow:none !important;
        }
        .qr-box,.qr-pick-card {
            background:#ffffff !important;
            background-image:none !important;
            border:1px solid #c5d3e0 !important;
            border-radius:15px !important;
        }
        [data-testid="stVerticalBlockBorderWrapper"] {
            background:#ffffff !important;
            color:#172b45 !important;
            border-color:#c5d3e0 !important;
        }
        [data-testid="stDataFrame"],[data-testid="stTable"] {
            background:#ffffff !important;
            color:#172b45 !important;
            border:1px solid #c5d3e0 !important;
        }
        [data-testid="stDataFrame"] *,[data-testid="stTable"] * {
            color:#172b45 !important;
            -webkit-text-fill-color:#172b45 !important;
        }
        .wp-match-hero,.wp-match-hero * {
            color:#ffffff !important;
            -webkit-text-fill-color:#ffffff !important;
        }
        .wp-match-hero .wp-match-kicker,.wp-match-hero .wp-match-versus {
            color:#65e6bd !important;
            -webkit-text-fill-color:#65e6bd !important;
        }
        .wp-match-hero .wp-team-side { color:#d5e4f2 !important; }
</style>
    """,
    unsafe_allow_html=True,
)


# ==============================================================================
# 2. SECRETS & VARIABILI D'AMBIENTE (MAI MOSTRATE A SCHERMO)
# ==============================================================================
def get_secret(name: str, default: str = "") -> str:
    try:
        if name in st.secrets:
            v = st.secrets[name]
            if v is not None and str(v).strip():
                return str(v).strip()
    except Exception:
        pass
    env_v = os.environ.get(name, default)
    return str(env_v).strip() if env_v is not None else default


GROQ_API_KEY = get_secret("GROQ_API_KEY")
ODDS_API_KEY = get_secret("ODDS_API_KEY")
SPORTAPI_KEY = get_secret("SPORTAPI_KEY")
HIGHLIGHTLY_API_KEY = get_secret("HIGHLIGHTLY_API_KEY")
RAPIDAPI_KEY = get_secret("RAPIDAPI_KEY")
API_FOOTBALL_KEY = get_secret("API_FOOTBALL_KEY")
FOOTBALL_CHARTS_API_KEY = get_secret("FOOTBALL_CHARTS_API_KEY")
BIGBALLSDATA_API_KEY = get_secret("BIGBALLSDATA_API_KEY")
API_NINJAS_KEY = get_secret("API_NINJAS_KEY")


@st.cache_data(ttl=21600, show_spinner=False)
def cached_bigballsdata_team_players(team_name: str, api_key: str, season: int):
    """Cache BigBallsData roster + player stats for six hours."""
    try:
        return fetch_team_player_stats(team_name, api_key, season)
    except Exception as exc:
        # L'eccezione del provider è già sanitizzata dal client: conserva
        # HTTP status e messaggio utile, senza esporre la chiave API.
        return [], f"BigBallsData: {str(exc) or type(exc).__name__}."



def get_current_season_bounds(now_dt: Optional[datetime] = None) -> Tuple[int, str, str]:
    dt = now_dt or datetime.now(ROME_TZ)
    start_year = dt.year if dt.month >= 7 else (dt.year - 1)
    label = f"{start_year}/{str(start_year + 1)[-2:]}"
    start_iso = f"{start_year}-07-01"
    return start_year, label, start_iso


def is_in_current_season(date_str: str, season_start_iso: str) -> bool:
    d = str(date_str or "")[:10]
    if not d or len(d) < 10:
        return True
    return d >= season_start_iso


# ==============================================================================
# 3. BANNER + OROLOGIO CON MINUTI E SECONDI IN MOVIMENTO
# ==============================================================================
def render_banner(season_label: str = "") -> None:
    now_str = datetime.now(ROME_TZ).strftime("%d/%m/%Y · %H:%M:%S")
    _, active_lbl, _ = get_current_season_bounds(datetime.now(ROME_TZ))
    s_lbl = season_label or active_lbl
    st.markdown(
        f"""
        <div class="qr-banner">
            <div style="display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:12px;">
                <div>
                    <div class="qr-badge">⚡ WINPULSE · INTELLIGENZA CALCISTICA · STAGIONE {s_lbl}</div>
                    <h1 class="qr-title">⚽ WINPULSE</h1>
                    <p class="qr-sub">Analisi calcistica: forma, dati delle squadre e dei giocatori, tiri in porta e statistiche verificabili dei principali campionati europei.</p>
                </div>
                <div class="wp-visuals" style="display:flex;gap:10px;align-items:center;">
                    <img src="https://images.unsplash.com/photo-1772707763637-b33140951647?auto=format&fit=crop&w=520&q=75" alt="Calciatori in campo sotto le luci dello stadio" style="width:118px;height:82px;object-fit:cover;border-radius:12px;border:1px solid rgba(217,249,157,.45);box-shadow:0 8px 20px rgba(0,0,0,.24);"/>
                    <img src="https://images.unsplash.com/photo-1745997632578-d973c2cec775?auto=format&fit=crop&w=520&q=75" alt="Partita di calcio in uno stadio illuminato" style="width:118px;height:82px;object-fit:cover;border-radius:12px;border:1px solid rgba(217,249,157,.45);box-shadow:0 8px 20px rgba(0,0,0,.24);"/>
                </div>
                <div id="qr-live-clock" style="background:rgba(2,6,23,0.72); border:1px solid rgba(110,231,183,0.45); color:#ecfdf5; padding:8px 16px; border-radius:999px; font-family:monospace; font-weight:800; font-size:0.94rem;">
                    🕒 Ora: {now_str}
                </div>
            </div>
        </div>
        <script>
            (function() {{
                function tickClock() {{
                    const el = document.getElementById("qr-live-clock");
                    if (!el) return;
                    const now = new Date();
                    const s = new Intl.DateTimeFormat("it-IT", {{
                        timeZone: "Europe/Rome",
                        day: "2-digit", month: "2-digit", year: "numeric",
                        hour: "2-digit", minute: "2-digit", second: "2-digit"
                    }}).format(now).replace(", ", " · ");
                    el.textContent = "🕒 Ora: " + s;
                }}
                tickClock();
                if (window.__qrClockTimer) clearInterval(window.__qrClockTimer);
                window.__qrClockTimer = setInterval(tickClock, 1000);
            }})();
        </script>
        """,
        unsafe_allow_html=True,
    )


# ==============================================================================
# 4. ELENCO COMPLETO VOCE PER VOCE DI TUTTI GLI EVENTI / MERCATI
# ==============================================================================
ALL_MENU_ITEMS: List[str] = [
    "Esito Finale 1X2",
    "Esito 1° Tempo 1X2",
    "Esito 2° Tempo 1X2",
    "Doppia Chance (1X, 12, X2)",
    "Doppia Chance 1° Tempo",
    "Doppia Chance 2° Tempo",
    "Under/Over",
    "Under/Over 1° Tempo",
    "Under/Over 2° Tempo",
    "Goal/No Goal",
    "Goal/No Goal 1° Tempo",
    "Goal/No Goal 2° Tempo",
    "Multigoal",
    "Multigoal Casa",
    "Multigoal Ospite",
    "Multigoal 1° Tempo",
    "Multigoal 2° Tempo",
    "Somma Goal",
    "Risultato Esatto",
    "Risultato Esatto 1° Tempo",
    "Risultato Esatto 2° Tempo",
    "Parziale / Finale (1/1, 1/X, 1/2, X/1, X/X, X/2, 2/1, 2/X, 2/2)",
    "Handicap",
    "Handicap 1° Tempo",
    "Handicap 2° Tempo",
    "Draw No Bet",
    "Combo (Esito + Under/Over, Esito + Goal/No Goal, Esito + Multigoal, Doppia Chance + Under/Over)",
    "Combo Primo Tempo + Finale",
    "Marcatore (Primo Marcatore, Ultimo Marcatore, Marcatore in qualsiasi momento, Doppietta/Tripletta)",
    "Pari / Dispari",
    "Casa segna / Ospite segna",
    "Segna gol 1 / Segna gol 2",
    "Squadra in vantaggio / Squadra vincente",
    "Qualificazione / Vincente trofeo",
    "Vincente manifestazione / Antepost",
    "1X2 Tiri Totali Squadre",
    "1X2 Tiri in Porta Squadre",
    "Under/Over Tiri Totali Squadra",
    "Under/Over Tiri in Porta Squadra",
    "Under/Over Tiri Totali Match",
    "Under/Over Tiri in Porta Match",
    "Giocatore Tiri Totali Under/Over",
    "Giocatore Tiri Totali Sì/No (1+, 2+, 3+, 4+, 5+)",
    "Giocatore Tiri Totali Tandem / Sostituto Incluso Under/Over",
    "Giocatore Tiri in Porta Under/Over",
    "Giocatore Tiri in Porta Sì/No (1+, 2+, 3+, 4+, 5+)",
    "Giocatore Tiri in Porta Tandem / Sostituto Incluso Under/Over",
    "Giocatore Tiri in Porta in Entrambi i Tempi Sì/No",
    "Multi Giocatori Tiri Totali Sì/No",
    "Multi Giocatori Tiri in Porta Sì/No",
    "Giocatore Assist Sì/No",
    "Giocatore Assist Under/Over",
    "Giocatore Gol o Assist Sì/No",
    "Giocatore Cartellino Giallo Sì/No (Ammonito Sì/No)",
    "Giocatore Cartellino Rosso Sì/No (Espulso Sì/No)",
    "Giocatore Ammonito o Espulso Sì/No",
    "Giocatore Falli Commessi Under/Over",
    "Giocatore Falli Commessi Sì/No (1+, 2+, 3+)",
    "Giocatore Falli Subiti Under/Over",
    "Giocatore Falli Subiti Sì/No (1+, 2+, 3+)",
    "Giocatore Passaggi Tentati Under/Over",
    "Giocatore Passaggi Completati Under/Over",
    "Giocatore Contrasti / Tackle Under/Over",
    "Giocatore Parate Portiere Under/Over",
    "Giocatore Parate Portiere Sì/No (2+, 3+, 4+)",
    "Giocatore Gol di Testa Sì/No",
    "Giocatore Gol su Punizione Diretta Sì/No",
    "Giocatore Gol da Fuori Area Sì/No",
    "Giocatore Gol + Assist Sì/No",
    "Giocatore Gol + Tiro in Porta Sì/No",
    "Giocatore Gol + Cartellino Sì/No",
    "Giocatore Tiro in Porta + Cartellino Sì/No",
    "Giocatore Tiro in Porta + Assist Sì/No",
    "Giocatore Fuorigioco Sì/No / Under/Over",
    "Giocatore Palo o Traversa Sì/No",
    "Giocatore Sostituito Sì/No",
    "Giocatore Minuti Giocati Under/Over",
    "Vincente Classifica Marcatori Antepost",
    "Vincente Classifica Assist Antepost",
    "Giocatore Migliore in Campo / MVP",
]

def market_menu_label(value: str) -> str:
    """Mostra in italiano i mercati mantenendo invariati i valori interni del motore."""
    replacements = [
        ("Both Teams Score", "Entrambe le squadre segnano"),
        ("Draw No Bet", "Pareggio senza scommessa (DNB)"),
        ("Player Shots on Target", "Tiri in porta del giocatore"),
        ("Player Total Shots", "Tiri totali del giocatore"),
        ("Under/Over", "Più/Meno"),
        ("Goal/No Goal", "Entrambe segnano: sì/no"),
        ("Multigoal", "Fascia gol"),
        ("Combo", "Combinata"),
        ("Winner", "Vincente"),
        ("Handicap", "Handicap"),
        ("Player", "Giocatore"),
        ("Shots", "Tiri"),
        ("Cards", "Cartellini"),
        ("Total", "Totali"),
        ("1st Half", "1° tempo"),
        ("2nd Half", "2° tempo"),
        ("Draw", "Pareggio"),
    ]
    label = str(value)
    for source, target in replacements:
        label = label.replace(source, target)
    return label


STAT_SECTIONS: List[str] = [
    "Prossime Partite",
    "Generatore Pronostici IA",
    "Generatore Scommessa",
    "Giocatori: Tiri, Cartellini, PG, Minuti, Gol, Assist & Gol Subiti Portieri",
    "Analisi Giocatori della Partita: Tiri & Cartellini",
    "Statistiche Squadre Casa/Trasferta",
    "Classifica Aggiornata",
    "WINPULSE · Archivio Giocatori & Mercati",
    "WINPULSE · Fonti dati gratuite",
]

# Le competizioni senza chiave quote dedicata restano comunque consultabili tramite
# API-Football (se il piano dell'utente copre la competizione).
COMPETITIONS = [
    # Perimetro WINPULSE: cinque grandi campionati, coppe nazionali principali
    # e tre competizioni UEFA. Le chiavi quote restano vuote dove non sono
    # state verificate: non si simulano mercati bookmaker inesistenti.
    ("Serie A", "Italy", "Serie A", "serie-a", "soccer_italy_serie_a"),
    ("Premier League", "England", "Premier League", "premier-league", "soccer_epl"),
    ("La Liga", "Spain", "La Liga", "la-liga", "soccer_spain_la_liga"),
    ("Bundesliga", "Germany", "Bundesliga", "bundesliga", "soccer_germany_bundesliga"),
    ("Ligue 1", "France", "Ligue 1", "ligue-1", "soccer_france_ligue_one"),
    ("Champions League", "Europe", "UEFA Champions League", "champions-league", "soccer_uefa_champs_league"),
    ("Europa League", "Europe", "UEFA Europa League", "europa-league", ""),
    ("Conference League", "Europe", "UEFA Conference League", "conference-league", ""),
]

API_NINJAS_LEAGUES = {
    "Serie A": "seriea", "Premier League": "epl", "La Liga": "laliga",
    "Bundesliga": "bundesliga", "Ligue 1": "ligue1",
    "Champions League": "ucl", "Europa League": "uel",
    "Conference League": "uecl", "Coppa Italia": "coppaitalia",
    "FA Cup": "facup", "Copa del Rey": "copadelrey",
    "DFB-Pokal": "dfbpokal", "Coupe de France": "coupedefrance",
}


# ==============================================================================
# 5. UTILITY NUMERICHE & TESTUALI
# ==============================================================================
def to_num(val: Any) -> float:
    if val is None:
        return 0.0
    if isinstance(val, (int, float)):
        return float(val)
    m = re.search(r"-?\d+(\.\d+)?", str(val).replace(",", "."))
    return float(m.group(0)) if m else 0.0


def prob_to_odd(prob_pct: float) -> float:
    p = max(1.5, min(97.5, float(prob_pct)))
    return round(100.0 / p, 2)


def norm_text(s: str) -> str:
    txt = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", " ", txt.lower()).strip()


def team_matches_filter(candidate_name: str, candidate_id: str, target_name: str, target_id: str) -> bool:
    if target_id and str(target_id).isdigit() and candidate_id and str(candidate_id) == str(target_id):
        return True
    cn = norm_text(candidate_name)
    tn = norm_text(target_name)
    if not cn or not tn:
        return False
    if cn == tn or tn in cn or cn in tn:
        return True
    t_toks = [w for w in tn.split() if len(w) >= 4 and w not in {"calcio", "club", "city", "united"}]
    return any(w in cn for w in t_toks)


# ==============================================================================
# 6. CLIENT SPORTAPI + HIGHLIGHTLY + THE ODDS API (CON DISABILITAZIONE RAPIDA SU 401)
# ==============================================================================
SPORTAPI_BASE = "https://sportapi.pro/api/v1"
HL_BASE = "https://soccer.highlightly.net"


def _record_diag(msg: str) -> None:
    try:
        logs = st.session_state.get("qr_diag_logs")
        if not isinstance(logs, list):
            logs = []
        clean_msg = re.sub(r"\s+", " ", str(msg or "")).strip()[:220]
        if clean_msg and clean_msg not in logs and len(logs) < 80:
            logs.append(clean_msg)
            st.session_state["qr_diag_logs"] = logs
    except Exception:
        pass


def _is_sportapi_unauthorized_blocked() -> bool:
    return bool(st.session_state.get("qr_sportapi_401_blocked", False))


def _mark_sportapi_unauthorized_blocked(reason: str) -> None:
    st.session_state["qr_sportapi_401_blocked"] = True
    _record_diag(f"SportAPI bloccato (401 Authorization Required): uso automatico Highlightly / The Odds API / dati locali. ({reason})")


class APIError(Exception):
    pass


@st.cache_data(ttl=600, show_spinner=False)
def sportapi_get(path: str, params_json: str = "{}", api_key: str = "", sync_tick: int = 0) -> dict:
    if not api_key:
        raise APIError("Chiave SPORTAPI_KEY non configurata nei Secrets.")
    params = json.loads(params_json) if params_json else {}
    clean_path = "/" + path.lstrip("/")
    url = f"{SPORTAPI_BASE}{clean_path}"

    auth_variants = [
        {"X-API-Key": api_key},
        {"Authorization": f"Bearer {api_key}"},
    ]
    last_err = ""
    saw_auth_401 = False

    for idx_v, auth_hdr in enumerate(auth_variants):
        headers = {
            "Accept": "application/json",
            "User-Agent": "WINPULSE/1.0",
            **auth_hdr,
        }
        try:
            resp = requests.get(url, params=params, headers=headers, timeout=12)
            if resp.status_code == 200:
                payload = resp.json()
                if isinstance(payload, dict):
                    return payload
                if isinstance(payload, list):
                    return {"data": payload}
            if resp.status_code in (401, 403):
                saw_auth_401 = True
                last_err = f"SportAPI HTTP {resp.status_code} su {clean_path}"
                if idx_v == 0:
                    continue
                break
            snippet = re.sub(r"\s+", " ", (resp.text or "")[:100]).strip()
            last_err = f"SportAPI HTTP {resp.status_code} su {clean_path}: {snippet}"
            _record_diag(last_err)
            raise APIError(last_err)
        except APIError:
            raise
        except requests.RequestException as exc:
            last_err = f"Errore rete SportAPI su {clean_path}: {exc}"
            _record_diag(last_err)
            raise APIError(last_err) from exc

    if saw_auth_401:
        _mark_sportapi_unauthorized_blocked(last_err)
    raise APIError(last_err)


@st.cache_data(ttl=1800, show_spinner=False)
def hl_get(path: str, params_json: str = "{}", api_key: str = "", rapid_key: str = "", sync_tick: int = 0) -> dict:
    today_key = datetime.now(ROME_TZ).date().isoformat()
    if st.session_state.get("qr_hl_429_date") == today_key:
        raise APIError("Highlightly ha raggiunto il limite giornaliero: chiamate sospese fino al reset della quota.")
    if not api_key and not rapid_key:
        raise APIError("Chiave Highlightly non configurata nei Secrets.")
    params = json.loads(params_json) if params_json else {}
    clean_path = "/" + path.lstrip("/")
    url = f"{HL_BASE}{clean_path}"
    headers: Dict[str, str] = {"Accept": "application/json"}
    if api_key:
        headers["x-api-key"] = api_key
        headers["x-rapidapi-key"] = api_key
    if rapid_key:
        headers["x-rapidapi-key"] = rapid_key
    try:
        resp = requests.get(url, params=params, headers=headers, timeout=14)
        if resp.status_code == 200:
            payload = resp.json()
            if isinstance(payload, dict):
                return payload
            if isinstance(payload, list):
                return {"data": payload}
        snippet = re.sub(r"\s+", " ", (resp.text or "")[:100]).strip()
        if resp.status_code == 429:
            st.session_state["qr_hl_429_date"] = today_key
        err_msg = f"Highlightly HTTP {resp.status_code} su {clean_path}: {snippet}"
        _record_diag(err_msg)
        raise APIError(err_msg)
    except requests.RequestException as exc:
        err_msg = f"Errore rete Highlightly su {clean_path}: {exc}"
        _record_diag(err_msg)
        raise APIError(err_msg) from exc




# Football Charts: provider alternativo per classifiche, risultati e calendario.
FOOTBALL_CHARTS_BASE = "https://api.football-charts.com/api/v1"

def football_charts_league_code(country: str, league_name: str) -> str:
    c, l = norm_text(country), norm_text(league_name)
    mapping = {
        ("italy", "serie a"): "italy1", ("italy", "serie b"): "italy2",
        ("england", "premier league"): "premier", ("england", "championship"): "cha",
        ("spain", "la liga"): "spain1", ("spain", "primera division"): "spain1",
        ("germany", "bundesliga"): "germany1", ("germany", "2 bundesliga"): "germany2",
        ("france", "ligue 1"): "france1", ("netherlands", "eredivisie"): "netherlands1",
        ("portugal", "primeira liga"): "portugal1",
    }
    return mapping.get((c, l), "")


@st.cache_data(ttl=1800, show_spinner=False)
def football_charts_csv(league_code: str, resource: str, season_label: str = "", api_key: str = "", sync_tick: int = 0) -> List[Dict[str, Any]]:
    """Read Football Charts JSON (preferred) or CSV, normalizing both to row dictionaries."""
    if not league_code or resource not in ("table", "fixtures", "results"):
        return []

    params: Dict[str, Any] = {}
    if resource in ("table", "results") and season_label:
        season_match = re.match(r"^(20\d{2})\s*[/\-]\s*(\d{2,4})$", str(season_label).strip())
        if season_match:
            start_year = int(season_match.group(1))
            end_raw = season_match.group(2)
            end_year = int(end_raw) if len(end_raw) == 4 else (start_year // 100) * 100 + int(end_raw)
            if end_year < start_year:
                end_year += 100
            params["season"] = f"{start_year}-{end_year}"
        else:
            params["season"] = season_label

    headers = {"Accept": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    url = f"{FOOTBALL_CHARTS_BASE}/leagues/{league_code}/{resource}/"

    def _rows_from_json(payload: Any) -> List[Dict[str, Any]]:
        if isinstance(payload, list):
            return [x for x in payload if isinstance(x, dict)]
        if not isinstance(payload, dict):
            return []
        for key in (resource, "data", "rows", "items"):
            value = payload.get(key)
            if isinstance(value, list):
                return [x for x in value if isinstance(x, dict)]
            if isinstance(value, dict):
                for nested_key in (resource, "data", "rows", "items"):
                    nested = value.get(nested_key)
                    if isinstance(nested, list):
                        return [x for x in nested if isinstance(x, dict)]
        return []

    try:
        # Official REST endpoints return JSON by default; CSV is an optional representation.
        response = requests.get(url, params=params, headers=headers, timeout=18)
        if response.status_code == 200:
            try:
                rows = _rows_from_json(response.json())
                if rows:
                    return rows
            except (ValueError, TypeError):
                pass
        elif response.status_code not in (406, 415):
            _record_diag(f"Football Charts HTTP {response.status_code} su {resource}: {(response.text or '')[:120]}")

        csv_params = dict(params)
        csv_params["format"] = "csv"
        csv_headers = dict(headers)
        csv_headers["Accept"] = "text/csv"
        csv_response = requests.get(url, params=csv_params, headers=csv_headers, timeout=18)
        if csv_response.status_code != 200:
            _record_diag(f"Football Charts HTTP {csv_response.status_code} su {resource} (JSON/CSV): {(csv_response.text or '')[:120]}")
            return []
        frame = pd.read_csv(io.StringIO(csv_response.text))
        if frame.empty:
            _record_diag(f"Football Charts {resource}: risposta vuota (CSV, stagione {params.get('season', 'corrente')}).")
            return []
        frame = frame.where(pd.notna(frame), None)
        return frame.to_dict(orient="records")
    except Exception as exc:
        _record_diag(f"Football Charts {resource}: {exc}")
        return []

API_FOOTBALL_BASE = "https://v3.football.api-sports.io"


@st.cache_data(ttl=86400, show_spinner=False)
def api_football_get(path: str, params_json: str = "{}", api_key: str = "", cache_buster: int = 0) -> dict:
    """Client API-Football v3. La chiave viene inviata solo nell'header."""
    if not api_key:
        raise APIError("API_FOOTBALL_KEY non configurata nei Secrets.")
    params = json.loads(params_json) if params_json else {}
    try:
        resp = requests.get(
            f"{API_FOOTBALL_BASE}/{path.lstrip('/')}",
            params=params,
            headers={"x-apisports-key": api_key, "Accept": "application/json"},
            timeout=15,
        )
        if resp.status_code != 200:
            snippet = re.sub(r"\s+", " ", (resp.text or "")[:180]).strip()
            msg = f"API-Football HTTP {resp.status_code} su /{path}: {snippet}"
            _record_diag(msg)
            raise APIError(msg)
        payload = resp.json()
        if not isinstance(payload, dict):
            raise APIError(f"Risposta API-Football non valida su /{path}.")
        errors = payload.get("errors")
        if errors:
            _record_diag(f"API-Football /{path}: {str(errors)[:180]}")
            raise APIError(f"API-Football /{path}: {str(errors)[:180]}")
        return payload
    except requests.RequestException as exc:
        msg = f"Errore rete API-Football su /{path}: {exc}"
        _record_diag(msg)
        raise APIError(msg) from exc


@st.cache_data(ttl=86400, show_spinner=False)
def api_football_resolve_league(country: str, league_name: str, season: int, api_key: str = "") -> int:
    if not api_key or not league_name:
        return 0
    try:
        payload = api_football_get("leagues", json.dumps({"search": league_name, "season": int(season)}), api_key)
        rows = payload.get("response") or []
        want_name, want_country = norm_text(league_name), norm_text(country)
        candidates = []
        for item in rows:
            lg = item.get("league") or {}
            co = item.get("country") or {}
            name = norm_text(lg.get("name", ""))
            ctry = norm_text(co.get("name", ""))
            score = (100 if name == want_name else 50 if want_name in name or name in want_name else 0)
            if want_country and ctry == want_country:
                score += 30
            if score:
                candidates.append((score, int(lg.get("id") or 0)))
        return max(candidates)[1] if candidates else 0
    except Exception:
        return 0


@st.cache_data(ttl=86400, show_spinner=False)
def api_football_resolve_team(team_name: str, api_key: str = "", league_id: int = 0, season: int = 0) -> int:
    """Resolve the team inside the requested competition/season to avoid same-name collisions."""
    if not api_key or not team_name:
        return 0
    try:
        params: Dict[str, Any] = {"search": team_name}
        if league_id:
            params["league"] = int(league_id)
        if season:
            params["season"] = int(season)
        payload = api_football_get("teams", json.dumps(params), api_key)
        rows = payload.get("response") or []
        want = norm_text(team_name)
        candidates = []
        for item in rows:
            team = item.get("team") or {}
            name = norm_text(team.get("name", ""))
            score = 100 if name == want else 60 if want in name or name in want else 0
            if score:
                candidates.append((score, int(team.get("id") or 0)))
        return max(candidates)[1] if candidates else 0
    except Exception as exc:
        _record_diag(f"API-Football risoluzione squadra {team_name}: {exc}")
        return 0


def _api_football_standings_rows(country: str, league_name: str, season: int, api_key: str) -> List[Dict[str, Any]]:
    league_id = api_football_resolve_league(country, league_name, season, api_key)
    if not league_id:
        return []
    payload = api_football_get("standings", json.dumps({"league": league_id, "season": int(season)}), api_key)
    out: List[Dict[str, Any]] = []
    for block in payload.get("response") or []:
        groups = (block.get("league") or {}).get("standings") or []
        for group in groups:
            for row in group:
                team = row.get("team") or {}
                all_stats = row.get("all") or {}
                goals = all_stats.get("goals") or {}
                out.append({
                    "Pos": int(to_num(row.get("rank"))),
                    "team_id": str(team.get("id") or ""),
                    "Squadra": str(team.get("name") or "-"),
                    "PG": int(to_num(all_stats.get("played"))),
                    "V": int(to_num(all_stats.get("win"))),
                    "P": int(to_num(all_stats.get("draw"))),
                    "S": int(to_num(all_stats.get("lose"))),
                    "GF": int(to_num(goals.get("for"))),
                    "GS": int(to_num(goals.get("against"))),
                    "DR": int(to_num(row.get("goalsDiff"))),
                    "Pt": int(to_num(row.get("points"))),
                    "Forma": str(row.get("form") or "-"),
                })
    out.sort(key=lambda x: (x["Pos"] or 999, -x["Pt"], -x["DR"]))
    return out


def _api_football_player_rows(team_name: str, league_name: str, country: str, season: int, api_key: str, team_id_override: int = 0) -> List[Dict[str, Any]]:
    # Preferisci l'ID ufficiale già presente nella classifica API-Football: evita
    # ricerche testuali ambigue e una chiamata API aggiuntiva per ogni squadra.
    team_id = int(team_id_override or 0)
    league_id = 0
    if not team_id:
        league_id = api_football_resolve_league(country, league_name, season, api_key)
        team_id = api_football_resolve_team(team_name, api_key, league_id, season)
    if not team_id:
        _record_diag(f"API-Football giocatori {team_name}: ID squadra non risolto.")
        return []
    out: List[Dict[str, Any]] = []
    # /players accetta team + season; la lega è facoltativa se abbiamo l'ID squadra.
    player_params = {"team": team_id, "season": int(season), "page": 1}
    if league_id:
        player_params["league"] = league_id
    first_payload = api_football_get("players", json.dumps(player_params), api_key)
    total_pages = min(10, max(1, int(to_num((first_payload.get("paging") or {}).get("total")))))
    player_items = list(first_payload.get("response") or [])
    for page_no in range(2, total_pages + 1):
        page_params = dict(player_params)
        page_params["page"] = page_no
        page_payload = api_football_get("players", json.dumps(page_params), api_key)
        page_items = page_payload.get("response") or []
        if not page_items:
            break
        player_items.extend(page_items)
    seen_players = set()
    for item in player_items:
        player = item.get("player") or {}
        player_id = str(player.get("id") or player.get("name") or "")
        if player_id in seen_players:
            continue
        seen_players.add(player_id)
        stats_list = item.get("statistics") or []
        stats = stats_list[0] if stats_list else {}
        games = stats.get("games") or {}
        goals = stats.get("goals") or {}
        shots = stats.get("shots") or {}
        cards = stats.get("cards") or {}
        fouls = stats.get("fouls") or {}
        tackles = stats.get("tackles") or {}
        duels = stats.get("duels") or {}
        penalty = stats.get("penalty") or {}
        out.append({
            "Giocatore": player.get("name") or "-",
            "Ruolo": games.get("position") or "-",
            "PG": int(to_num(games.get("appearences"))),
            "Minuti": int(to_num(games.get("minutes"))),
            "Gol": int(to_num(goals.get("total"))),
            "Assist": int(to_num(goals.get("assists"))),
            "Tiri Tot.": int(to_num(shots.get("total"))),
            "Tiri Porta": int(to_num(shots.get("on"))),
            "Gialli": int(to_num(cards.get("yellow"))),
            "Rossi": int(to_num(cards.get("red"))),
            "Falli Fatti": int(to_num(fouls.get("committed"))),
            "Falli Subiti": int(to_num(fouls.get("drawn"))),
            "Contrasti": int(to_num(tackles.get("total"))),
            "Parate": int(to_num(goals.get("saves"))),
            "Gol Subiti GK": int(to_num(goals.get("conceded"))),
        })
    out.sort(key=lambda x: (x["Minuti"], x["PG"], x["Gol"], x["Assist"]), reverse=True)
    return out

@st.cache_data(ttl=1800, show_spinner=False)
def api_football_fixture_stats(fixture_id: int, api_key: str = "", cache_buster: int = 0) -> List[Dict[str, Any]]:
    """Statistiche ufficiali della singola partita, inclusi tiri in porta."""
    if not fixture_id or not api_key:
        return []
    payload = api_football_get("fixtures/statistics", json.dumps({"fixture": int(fixture_id)}), api_key, cache_buster)
    out: List[Dict[str, Any]] = []
    aliases = {
        "Shots on Goal": "Tiri in porta",
        "Total Shots": "Tiri totali",
        "Shots off Goal": "Tiri fuori",
        "Blocked Shots": "Tiri bloccati",
        "Ball Possession": "Possesso %",
        "Corner Kicks": "Calci d'angolo",
        "Fouls": "Falli",
        "Yellow Cards": "Ammonizioni",
        "Red Cards": "Espulsioni",
        "Offsides": "Fuorigioco",
        "Goalkeeper Saves": "Parate",
    }
    for team_block in payload.get("response") or []:
        team = (team_block.get("team") or {}).get("name") or "Squadra"
        row: Dict[str, Any] = {"Squadra": team}
        for stat in team_block.get("statistics") or []:
            label = str(stat.get("type") or "")
            if label in aliases:
                value = stat.get("value")
                row[aliases[label]] = value if value is not None else "N/D"
        out.append(row)
    return out


@st.cache_data(ttl=1800, show_spinner=False)
def api_football_fixture_players(fixture_id: int, api_key: str = "", cache_buster: int = 0) -> List[Dict[str, Any]]:
    """Statistiche individuali ufficiali del singolo incontro, se pubblicate dal provider."""
    if not fixture_id or not api_key:
        return []
    payload = api_football_get("fixtures/players", json.dumps({"fixture": int(fixture_id)}), api_key, cache_buster)
    out: List[Dict[str, Any]] = []
    for team_block in payload.get("response") or []:
        team_name = (team_block.get("team") or {}).get("name") or "Squadra"
        for player_block in team_block.get("players") or []:
            player = player_block.get("player") or {}
            stats_list = player_block.get("statistics") or []
            stats = stats_list[0] if stats_list else {}
            games = stats.get("games") or {}
            shots = stats.get("shots") or {}
            cards = stats.get("cards") or {}
            fouls = stats.get("fouls") or {}
            tackles = stats.get("tackles") or {}
            out.append({
                "Squadra": team_name,
                "Giocatore": player.get("name") or "-",
                "Minuti": int(to_num(games.get("minutes"))),
                "Voto": games.get("rating") or "N/D",
                "Tiri": int(to_num(shots.get("total"))),
                "Tiri in porta": int(to_num(shots.get("on"))),
                "Falli commessi": int(to_num(fouls.get("committed"))),
                "Gialli": int(to_num(cards.get("yellow"))),
                "Rossi": int(to_num(cards.get("red"))),
                "Contrasti": int(to_num(tackles.get("total"))),
            })
    return out


def build_player_match_analysis(home_players: List[Dict[str, Any]], away_players: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    """Ordina i giocatori per frequenza stagionale per 90 minuti; non è una previsione di titolarità."""
    result: Dict[str, List[Dict[str, Any]]] = {}
    metrics = [
        ("Più tiri", "Tiri Tot.", "Tiri/90"),
        ("Più tiri in porta", "Tiri Porta", "Tiri in porta/90"),
        ("Più ammonizioni", "Gialli", "Gialli/90"),
        ("Più falli commessi", "Falli Fatti", "Falli/90"),
    ]
    for title, source_key, rate_key in metrics:
        rows: List[Dict[str, Any]] = []
        for team_name, players in (("Casa", home_players), ("Ospite", away_players)):
            for player in players:
                minutes = int(to_num(player.get("Minuti")))
                appearances = int(to_num(player.get("PG")))
                if minutes < 180 or appearances < 2:
                    continue
                total = int(to_num(player.get(source_key)))
                rate = total * 90.0 / minutes
                rows.append({
                    "Squadra": team_name,
                    "Giocatore": player.get("Giocatore") or "-",
                    "Partite": appearances,
                    "Minuti": minutes,
                    "Totale stagione": total,
                    rate_key: round(rate, 2),
                })
        rows.sort(key=lambda row: row[rate_key], reverse=True)
        result[title] = rows[:8]
    return result


def extract_rows(payload: Any) -> list:
    if isinstance(payload, list):
        return payload
    if not isinstance(payload, dict):
        return []
    for k in ("data", "matches", "fixtures", "items", "results", "players", "teams", "leagues", "standings", "table", "rows", "lineups", "events"):
        v = payload.get(k)
        if isinstance(v, list):
            return v
        if isinstance(v, dict):
            for sk in ("data", "items", "list", "matches", "standings", "table", "rows", "players"):
                if isinstance(v.get(sk), list):
                    return v[sk]
    if isinstance(payload.get("groups"), list):
        merged_g = []
        for grp in payload["groups"]:
            if isinstance(grp, dict):
                for gk in ("standings", "table", "rows", "items"):
                    if isinstance(grp.get(gk), list):
                        merged_g.extend(grp[gk])
        if merged_g:
            return merged_g
    return []


def _season_candidates(season_year: int, season_label: str) -> List[Any]:
    dash_lbl = season_label.replace("/", "-") if season_label else f"{season_year}-{str(season_year + 1)[-2:]}"
    full_dash = f"{season_year}-{season_year + 1}"
    return [season_year, season_label, dash_lbl, full_dash, season_year - 1]


@st.cache_data(ttl=3600, show_spinner=False)
def resolve_league(
    country: str,
    league_name: str,
    default_slug: str,
    sportapi_key: str = "",
    hl_api_key: str = "",
    rapid_key: str = "",
    sync_tick: int = 0,
    skip_sportapi: bool = False,
) -> dict:
    active_yr, season_lbl, season_start_iso = get_current_season_bounds(datetime.now(ROME_TZ))

    fallback = {
        "id": None,
        "slug": default_slug,
        "name": league_name or "Serie A",
        "country": country or "Italy",
        "season": active_yr,
        "season_label": season_lbl,
        "season_start_iso": season_start_iso,
    }

    if sportapi_key and not skip_sportapi:
        try:
            res = sportapi_get("/leagues", "{}", sportapi_key, sync_tick)
            rows = extract_rows(res)
            ln_norm = norm_text(league_name)
            cn_norm = norm_text(country)
            best = None
            for r in rows:
                if not isinstance(r, dict):
                    continue
                r_name = norm_text(str(r.get("name") or r.get("league_name") or ""))
                r_country = norm_text(str(r.get("country") or ""))
                if ln_norm and (r_name == ln_norm or ln_norm in r_name):
                    if not cn_norm or cn_norm in r_country or r_country in {"europe", "international", "world", ""}:
                        best = r
                        break
            if best:
                return {
                    "id": best.get("id") or best.get("league_id"),
                    "slug": str(best.get("slug") or default_slug),
                    "name": str(best.get("name") or best.get("league_name") or league_name),
                    "country": str(best.get("country") or country),
                    "season": active_yr,
                    "season_label": season_lbl,
                    "season_start_iso": season_start_iso,
                }
        except Exception:
            pass

    if hl_api_key or rapid_key:
        try:
            params: Dict[str, Any] = {"limit": 100}
            if league_name:
                params["leagueName"] = league_name
            if country:
                params["countryName"] = country
            res = hl_get("/leagues", json.dumps(params), hl_api_key, rapid_key, sync_tick)
            rows = extract_rows(res)
            ln_norm, cn_norm = norm_text(league_name), norm_text(country)
            ranked = []
            for item in rows:
                if not isinstance(item, dict) or not item.get("id"):
                    continue
                nm = norm_text(str(item.get("name") or item.get("leagueName") or ""))
                cn = norm_text(str(item.get("country") or item.get("countryName") or ""))
                score = 100 if nm == ln_norm else 50 if ln_norm and (ln_norm in nm or nm in ln_norm) else 0
                if cn_norm and cn == cn_norm:
                    score += 30
                if score:
                    ranked.append((score, item))
            if ranked:
                item = max(ranked, key=lambda x: x[0])[1]
                return {
                    "id": item.get("id"),
                    "slug": default_slug,
                    "name": str(item.get("name") or league_name),
                    "country": str(item.get("country") or country),
                    "season": active_yr,
                    "season_label": season_lbl,
                    "season_start_iso": season_start_iso,
                }
        except Exception as exc:
            _record_diag(f"Highlightly risoluzione lega {league_name}: {exc}")

    # API-Football fallback: unlike odds-provider slugs, this resolves the real
    # competition ID required by /standings and /players.
    if API_FOOTBALL_KEY:
        try:
            resolved_id = api_football_resolve_league(country, league_name, active_yr, API_FOOTBALL_KEY)
            if resolved_id:
                return {
                    "id": resolved_id,
                    "slug": default_slug,
                    "name": league_name,
                    "country": country,
                    "season": active_yr,
                    "season_label": season_lbl,
                    "season_start_iso": season_start_iso,
                }
            _record_diag(f"API-Football: nessun ID lega trovato per {league_name}, {country}, stagione {active_yr}.")
        except Exception as exc:
            _record_diag(f"API-Football risoluzione lega {league_name}: {exc}")

    return fallback


def get_side_info(match: dict, side: str) -> tuple[str, str]:
    if not isinstance(match, dict):
        return "", ""
    for k in (f"{side}_team", f"{side}Team", side):
        sub = match.get(k)
        if isinstance(sub, dict):
            tid = str(sub.get("id") or sub.get("team_id") or sub.get("teamId") or "")
            tname = str(sub.get("name") or sub.get("team_name") or "")
            if tname or tid:
                return tname, tid
        elif isinstance(sub, str) and sub:
            return sub, ""
    return (
        str(match.get(f"{side}_team_name") or match.get(f"{side}TeamName") or ""),
        str(match.get(f"{side}_team_id") or match.get(f"{side}TeamId") or ""),
    )


def _ts_to_dt(val: Any) -> Optional[datetime]:
    if val is None or isinstance(val, bool):
        return None
    try:
        if isinstance(val, (int, float)):
            num = float(val)
        else:
            s = str(val).strip()
            if not s or not re.fullmatch(r"\d{10,13}(?:\.\d+)?", s):
                return None
            num = float(s)
        if num > 1e11:
            num = num / 1000.0
        if num <= 0:
            return None
        return datetime.fromtimestamp(num, tz=ROME_TZ)
    except Exception:
        return None


def get_m_date(match: dict) -> str:
    if not isinstance(match, dict):
        return ""
    for k in ("start_time", "date", "startDate", "timestamp", "utcDate", "matchDate", "commence_time"):
        raw = match.get(k)
        if raw is None or str(raw).strip() == "":
            continue
        dt_obj = _ts_to_dt(raw)
        if dt_obj is not None:
            return dt_obj.date().isoformat()
        s = str(raw).strip()
        if len(s) >= 10 and s[4] == "-" and s[7] == "-":
            return s[:10]
    return ""


def get_m_time(match: dict) -> str:
    if not isinstance(match, dict):
        return "-"
    for k in ("start_time", "date", "startDate", "timestamp", "utcDate", "matchDate", "commence_time"):
        raw = match.get(k)
        if raw is None or str(raw).strip() == "":
            continue
        dt_obj = _ts_to_dt(raw)
        if dt_obj is not None:
            return dt_obj.strftime("%H:%M")
        s = str(raw).strip()
        if "T" in s:
            return s.split("T")[1][:5]
        if " " in s and len(s.split(" ")[1]) >= 5:
            return s.split(" ")[1][:5]
    return "-"


def get_m_score(match: dict) -> str:
    if not isinstance(match, dict):
        return "-"
    for k in ("score", "result", "ftScore", "fullTimeScore"):
        v = match.get(k)
        if isinstance(v, dict):
            if v.get("current"):
                return str(v["current"])
            if v.get("home") is not None and v.get("away") is not None:
                return f"{v['home']} - {v['away']}"
            if isinstance(v.get("fullTime"), dict):
                ft = v["fullTime"]
                if ft.get("home") is not None and ft.get("away") is not None:
                    return f"{ft['home']} - {ft['away']}"
        if isinstance(v, str) and v.strip() and v.strip() != "-":
            return v.strip()
    hg = match.get("home_score") if match.get("home_score") is not None else match.get("homeGoals")
    ag = match.get("away_score") if match.get("away_score") is not None else match.get("awayGoals")
    if hg is not None and ag is not None and str(hg).strip() != "" and str(ag).strip() != "":
        return f"{hg} - {ag}"
    return "-"


def parse_score_tuple(score_str: str) -> Optional[Tuple[int, int]]:
    parts = re.findall(r"\d+", str(score_str or ""))
    if len(parts) >= 2:
        return int(parts[0]), int(parts[1])
    return None


def get_m_status(match: dict) -> str:
    if not isinstance(match, dict):
        return "Programmata"
    st_val = match.get("status")
    if isinstance(st_val, dict):
        st_val = st_val.get("type") or st_val.get("name") or st_val.get("short") or ""
    if not st_val and isinstance(match.get("state"), dict):
        st_val = match["state"].get("description") or match["state"].get("type") or ""
    s_low = str(st_val or "").strip().lower()
    if s_low in {"finished", "ft", "ended", "completed", "aet", "ap"}:
        return "Conclusa"
    if s_low in {"live", "inplay", "1h", "2h", "ht"}:
        return "Live"
    if parse_score_tuple(get_m_score(match)) is not None:
        return "Conclusa"
    return "Programmata"


@st.cache_data(ttl=300, show_spinner=False)
def api_football_fixture_odds(fixture_id: int, api_key: str = "", cache_buster: int = 0) -> List[Dict[str, Any]]:
    """Quote pre-match/live restituite dal piano API-Football disponibile."""
    if not fixture_id or not api_key:
        return []
    try:
        response = requests.get(
            f"{API_FOOTBALL_BASE}/odds",
            params={"fixture": int(fixture_id)},
            headers={"x-apisports-key": api_key, "Accept": "application/json"},
            timeout=15,
        )
        if response.status_code != 200:
            _record_diag(f"API-Football quote HTTP {response.status_code}: {(response.text or '')[:120]}")
            return []
        payload = response.json()
        rows: List[Dict[str, Any]] = []
        for event in payload.get("response") or []:
            for bookmaker in event.get("bookmakers") or []:
                bookmaker_name = str(bookmaker.get("name") or "Bookmaker")
                for bet in bookmaker.get("bets") or []:
                    market_name = str(bet.get("name") or "Mercato")
                    for value in bet.get("values") or []:
                        if not isinstance(value, dict):
                            continue
                        odd = value.get("odd")
                        if odd in (None, ""):
                            continue
                        rows.append({
                            "Bookmaker": bookmaker_name,
                            "Mercato": market_name,
                            "Esito": value.get("value") or "",
                            "Quota": odd,
                        })
        return rows
    except Exception as exc:
        _record_diag(f"API-Football quote fixture {fixture_id}: {exc}")
        return []



def build_bet_builder_candidates(match_meta: Dict[str, Any], odds_rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """One conservative, market-implied candidate per match and bookmaker."""
    allowed_market_terms = (
        "match winner", "1x2", "goals over/under", "over/under",
        "both teams score", "double chance",
        "player shots", "player shots on target", "shots on target",
        "total shots player", "player total shots", "player to have",
        "player props", "player cards", "player to be booked",
    )
    grouped: Dict[Tuple[str, str], List[Dict[str, Any]]] = {}
    for row in odds_rows:
        bookmaker = str(row.get("Bookmaker") or "").strip()
        market = str(row.get("Mercato") or "").strip()
        outcome = str(row.get("Esito") or "").strip()
        odd = to_num(row.get("Quota"))
        market_norm = norm_text(market)
        combined_norm = norm_text(f"{market} {outcome}")
        if not bookmaker or not market or not outcome or odd <= 1.01:
            continue
        is_player_market = any(term in combined_norm for term in (
            "player shots", "player shots on target", "shots on target",
            "total shots player", "player total shots", "player props",
            "player cards", "player to be booked",
        ))
        is_team_market = any(term in market_norm for term in (
            "match winner", "1x2", "goals over/under", "over/under",
            "both teams score", "double chance",
        ))
        if not (is_team_market or is_player_market):
            continue
        grouped.setdefault((bookmaker, market), []).append({
            "outcome": outcome, "odd": odd, "is_player_market": is_player_market,
        })
    candidates: List[Dict[str, Any]] = []
    for (bookmaker, market), outcomes in grouped.items():
        if len(outcomes) < 2:
            continue
        implied = [1.0 / item["odd"] for item in outcomes]
        total = sum(implied)
        if total <= 0:
            continue
        for item, raw_prob in zip(outcomes, implied):
            candidates.append({
                **match_meta,
                "Bookmaker": bookmaker,
                "Mercato": market,
                "Categoria": "Giocatore" if item["is_player_market"] else "Squadra",
                "Selezione": item["outcome"],
                "Quota": item["odd"],
                "Probabilità implicita stimata %": round(raw_prob / total * 100.0, 1),
            })
    best: Dict[Tuple[str, str], Dict[str, Any]] = {}
    for row in candidates:
        key = (str(row.get("Partita")), str(row.get("Bookmaker")))
        if key not in best or row["Probabilità implicita stimata %"] > best[key]["Probabilità implicita stimata %"]:
            best[key] = row
    return list(best.values())


def generate_bet_combination(candidates: List[Dict[str, Any]], stake: float, desired_profit: float, max_legs: int = 4) -> Optional[Dict[str, Any]]:
    """Choose a same-bookmaker accumulator nearest to the requested gross target."""
    if stake <= 0 or desired_profit <= 0 or not candidates:
        return None
    target_odds = (stake + desired_profit) / stake
    by_bookmaker: Dict[str, List[Dict[str, Any]]] = {}
    for row in candidates:
        by_bookmaker.setdefault(str(row.get("Bookmaker") or ""), []).append(row)
    options = []
    for bookmaker, rows in by_bookmaker.items():
        by_match: Dict[str, Dict[str, Any]] = {}
        for row in rows:
            key = str(row.get("Partita") or "")
            if key and (key not in by_match or row["Probabilità implicita stimata %"] > by_match[key]["Probabilità implicita stimata %"]):
                by_match[key] = row
        legs = list(by_match.values())[:12]
        for count in range(1, min(max_legs, len(legs)) + 1):
            for combo in itertools.combinations(legs, count):
                combined_odds = 1.0
                probability = 1.0
                for leg in combo:
                    combined_odds *= float(leg["Quota"])
                    probability *= float(leg["Probabilità implicita stimata %"]) / 100.0
                if combined_odds < target_odds:
                    continue
                options.append({
                    "Bookmaker": bookmaker,
                    "Selezioni": list(combo),
                    "Quota complessiva": round(combined_odds, 2),
                    "Probabilità indicativa %": round(probability * 100.0, 2),
                    "Vincita lorda": round(stake * combined_odds, 2),
                    "Profitto netto": round(stake * (combined_odds - 1.0), 2),
                    "_eccesso": combined_odds - target_odds,
                })
    if not options:
        return None
    options.sort(key=lambda item: (-item["Probabilità indicativa %"], item["_eccesso"], len(item["Selezioni"])))
    best = options[0]
    best.pop("_eccesso", None)
    return best


@st.cache_data(ttl=120, show_spinner=False)
def load_odds_api(sport_key: str, odds_key: str, sync_tick: int = 0) -> list[dict]:
    if not odds_key or not sport_key:
        return []
    try:
        r = requests.get(
            f"https://api.the-odds-api.com/v4/sports/{sport_key}/odds",
            params={"apiKey": odds_key, "regions": "eu", "markets": "h2h,totals,spreads", "oddsFormat": "decimal"},
            timeout=14,
        )
        if r.status_code == 200 and isinstance(r.json(), list):
            return r.json()
        _record_diag(f"The Odds API HTTP {r.status_code} su {sport_key}")
    except Exception as exc:
        _record_diag(f"Errore The Odds API su {sport_key}: {exc}")
    return []



@st.cache_data(ttl=300, show_spinner=False)
def load_odds_api_event_markets(sport_key: str, event_id: str, odds_key: str, sync_tick: int = 0) -> dict:
    """Carica mercati aggiuntivi solo per la partita scelta, limitando consumo quota."""
    if not odds_key or not sport_key or not event_id:
        return {}
    try:
        r = requests.get(
            f"https://api.the-odds-api.com/v4/sports/{sport_key}/events/{event_id}/odds",
            params={
                "apiKey": odds_key, "regions": "eu",
                "markets": "btts,draw_no_bet,double_chance,alternate_totals,team_totals,alternate_team_totals",
                "oddsFormat": "decimal",
            },
            timeout=14,
        )
        if r.status_code == 200 and isinstance(r.json(), dict):
            return r.json()
        _record_diag(f"The Odds API mercati aggiuntivi HTTP {r.status_code} su evento {event_id}")
    except Exception as exc:
        _record_diag(f"Errore mercati aggiuntivi The Odds API su evento {event_id}: {exc}")
    return {}


def _seed_fallback_matches(league_name: str, today_dt: Any, season_start_iso: str) -> list[dict]:
    presets = {
        "Serie A": [
            ("Inter", "Atalanta", -21, "2 - 0"),
            ("Napoli", "Milan", -18, "2 - 1"),
            ("Juventus", "Lazio", -14, "1 - 0"),
            ("Fiorentina", "Bologna", -10, "2 - 1"),
            ("AS Roma", "Torino", -6, "1 - 1"),
            ("Atalanta", "Napoli", -2, "1 - 2"),
            ("Inter", "Juventus", 3, "-"),
            ("Milan", "Fiorentina", 4, "-"),
        ],
        "Premier League": [
            ("Arsenal", "Chelsea", -18, "2 - 1"),
            ("Liverpool", "Manchester City", -12, "2 - 2"),
            ("Tottenham", "Newcastle", -7, "3 - 1"),
            ("Aston Villa", "Brighton", -3, "1 - 0"),
            ("Arsenal", "Liverpool", 3, "-"),
            ("Manchester City", "Tottenham", 4, "-"),
        ],
        "La Liga": [
            ("Real Madrid", "Barcelona", -18, "2 - 1"),
            ("Atletico Madrid", "Sevilla", -11, "2 - 0"),
            ("Real Sociedad", "Valencia", -5, "1 - 1"),
            ("Real Madrid", "Atletico Madrid", 3, "-"),
            ("Barcelona", "Real Sociedad", 4, "-"),
        ],
        "Bundesliga": [
            ("Bayern Munich", "Borussia Dortmund", -16, "3 - 1"),
            ("Bayer Leverkusen", "RB Leipzig", -9, "2 - 1"),
            ("Stuttgart", "Eintracht Frankfurt", -4, "1 - 1"),
            ("Bayern Munich", "Bayer Leverkusen", 3, "-"),
        ],
        "Ligue 1": [
            ("PSG", "Monaco", -16, "2 - 1"),
            ("Marseille", "Lyon", -9, "2 - 0"),
            ("Lille", "Nice", -4, "1 - 0"),
            ("PSG", "Marseille", 3, "-"),
        ],
        "Champions League": [
            ("Inter", "Bayern Munich", -16, "2 - 1"),
            ("Real Madrid", "Manchester City", -9, "3 - 2"),
            ("PSG", "Arsenal", -4, "1 - 1"),
            ("Inter", "Real Madrid", 3, "-"),
        ],
    }
    rows = presets.get(league_name, presets["Serie A"])
    out = []
    for idx, (hn, an, offset, sc) in enumerate(rows):
        cand_date = today_dt + timedelta(days=offset)
        d_str = max(cand_date.isoformat(), season_start_iso) if offset < 0 else cand_date.isoformat()
        out.append(
            {
                "id": f"seed_{norm_text(league_name)}_{idx}",
                "start_time": f"{d_str}T20:45:00",
                "home_team": {"name": hn, "id": ""},
                "away_team": {"name": an, "id": ""},
                "score": sc,
                "status": "Conclusa" if sc != "-" else "Programmata",
                "_is_seed": True,
            }
        )
    return out


@st.cache_data(ttl=180, show_spinner=False)
def load_matches_merged(
    league_id: Any,
    league_name: str,
    league_slug: str,
    season: int,
    season_label: str,
    season_start_iso: str,
    odds_events: list[dict],
    sportapi_key: str = "",
    hl_api_key: str = "",
    rapid_key: str = "",
    sync_tick: int = 0,
    skip_sportapi: bool = False,
    football_charts_key: str = "",
    football_charts_code: str = "",
    api_football_key: str = "",
    api_country: str = "",
    api_ninjas_key: str = "",
    api_ninjas_league: str = "",
) -> list[dict]:
    collected: dict[str, dict] = {}
    today_dt = datetime.now(ROME_TZ).date()
    season_opts = _season_candidates(season, season_label)

    def _add_if_current_season(m: dict) -> None:
        if not isinstance(m, dict):
            return
        m_dt = get_m_date(m)
        if not is_in_current_season(m_dt, season_start_iso):
            return
        hn_m, _ = get_side_info(m, "home")
        an_m, _ = get_side_info(m, "away")
        if not hn_m and not an_m:
            return
        # Deduplica tra provider usando la chiave sportiva stabile:
        # data + squadra casa + squadra ospite. Gli ID dei provider diversi
        # non identificano la stessa partita con lo stesso valore.
        mid = f"{m_dt}_{norm_text(hn_m)}_{norm_text(an_m)}"
        existing = collected.get(mid)
        if existing is None:
            collected[mid] = dict(m)
        else:
            merged = dict(existing)
            for field, value in m.items():
                if value not in (None, "", "-", [], {}):
                    merged[field] = value
            # Non perdere l'ID fixture ufficiale già acquisito da API-Football.
            for field in ("_api_football_fixture_id", "fixture_id"):
                if existing.get(field) and not merged.get(field):
                    merged[field] = existing[field]
            # Preferisci il risultato verificato a un segnaposto senza punteggio.
            if get_m_score(existing) not in ("", "-", "N/D") and get_m_score(m) in ("", "-", "N/D"):
                for field in ("score", "result", "goals"):
                    if existing.get(field) not in (None, "", "-"):
                        merged[field] = existing[field]
            collected[mid] = merged

    if sportapi_key and not skip_sportapi:
        sportapi_failed = False
        for target_ref in dict.fromkeys([str(int(league_id)) if (league_id is not None and str(league_id).isdigit()) else "", league_slug]):
            if not target_ref or sportapi_failed:
                break
            for ep in (f"/leagues/{target_ref}/fixtures", f"/leagues/{target_ref}/matches"):
                got_any = False
                for s_cand in season_opts[:2]:
                    try:
                        res = sportapi_get(ep, json.dumps({"season": s_cand}), sportapi_key, sync_tick)
                        rows = extract_rows(res)
                        if rows:
                            for m in rows:
                                _add_if_current_season(m)
                            got_any = True
                            break
                    except APIError as exc:
                        if "401" in str(exc) or "403" in str(exc):
                            sportapi_failed = True
                            break
                        continue
                    except Exception:
                        continue
                if got_any or sportapi_failed:
                    break

        if not sportapi_failed:
            for d_off in list(range(-21, 12, 3)) + [-1, 0, 1]:
                d_iso = (today_dt + timedelta(days=d_off)).isoformat()
                if not is_in_current_season(d_iso, season_start_iso):
                    continue
                try:
                    res = sportapi_get("/fixtures", json.dumps({"date": d_iso, "season": season}), sportapi_key, sync_tick)
                    for m in extract_rows(res):
                        if not isinstance(m, dict):
                            continue
                        lg_raw = m.get("league_name") or ((m.get("league") or {}).get("name") if isinstance(m.get("league"), dict) else "")
                        lg_m = norm_text(str(lg_raw or ""))
                        if league_name and lg_m and norm_text(league_name) not in lg_m and lg_m not in norm_text(league_name):
                            continue
                        _add_if_current_season(m)
                except APIError as exc:
                    if "401" in str(exc) or "403" in str(exc):
                        break
                except Exception:
                    pass

    if (hl_api_key or rapid_key) and league_id and str(league_id).isdigit():
        for delta in list(range(-45, 14, 3)) + [-2, -1, 0, 1]:
            d_iso = (today_dt + timedelta(days=delta)).isoformat()
            if not is_in_current_season(d_iso, season_start_iso):
                continue
            try:
                res = hl_get(
                    "/matches",
                    json.dumps({"leagueId": int(league_id), "season": season, "date": d_iso, "limit": 50}),
                    hl_api_key,
                    rapid_key,
                    sync_tick,
                )
                for m in extract_rows(res):
                    _add_if_current_season(m)
            except Exception:
                pass

    # API Ninjas: fonte aggiuntiva con copertura dichiarata dei campionati
    # principali e delle coppe. Il piano gratuito non espone il punteggio live:
    # le partite in corso vengono mostrate senza inventare il risultato.
    _record_diag(
        f"API Ninjas partite: chiave {'presente' if bool(api_ninjas_key) else 'ASSENTE'} · "
        f"competizione {api_ninjas_league or 'NON MAPPATA'}."
    )
    if api_ninjas_key and api_ninjas_league:
        try:
            ninja_rows = fetch_api_ninjas_matches(
                api_ninjas_league, api_ninjas_key, season=int(season),
                season_start_iso=season_start_iso,
            )
            accepted_ninja = 0
            for row in ninja_rows:
                home_obj = row.get("home_team") if isinstance(row.get("home_team"), dict) else {}
                away_obj = row.get("away_team") if isinstance(row.get("away_team"), dict) else {}
                home = str(home_obj.get("name") or "").strip()
                away = str(away_obj.get("name") or "").strip()
                kickoff = str(row.get("start_time") or row.get("date") or "")
                status_raw = str(row.get("status") or "").lower()
                hg, ag = row.get("home_score"), row.get("away_score")
                has_score = hg is not None and ag is not None and status_raw == "final"
                status_map = {
                    "scheduled": "Programmata", "in_progress": "In corso",
                    "final": "Conclusa", "postponed": "Rinviata",
                    "canceled": "Annullata", "suspended": "Sospesa",
                    "delayed": "Ritardata",
                }
                normalized = {
                    "id": str(row.get("game_id") or ""),
                    "start_time": kickoff,
                    "home_team": {"name": home, "id": str(home_obj.get("team_id") or "")},
                    "away_team": {"name": away, "id": str(away_obj.get("team_id") or "")},
                    "score": f"{int(hg)}-{int(ag)}" if has_score else "-",
                    "status": status_map.get(status_raw, status_raw.title() or "Programmata"),
                    "_source": "API Ninjas",
                }
                before_count = len(collected)
                _add_if_current_season(normalized)
                if len(collected) > before_count:
                    accepted_ninja += 1
            _record_diag(
                f"API Ninjas partite {api_ninjas_league}: ricevute {len(ninja_rows)} · "
                f"nuove valide stagione {accepted_ninja}."
            )
        except Exception as exc:
            _record_diag(f"API Ninjas partite {api_ninjas_league}: {str(exc)[:160]}.")

    # Current-season fixtures/results fallback from Football Charts.
    if football_charts_code:
        for resource in ("fixtures", "results"):
            rows = football_charts_csv(football_charts_code, resource, season_label, football_charts_key, sync_tick)
            for row in rows:
                # I nomi dei campi cambiano tra endpoint/versioni del provider:
                # normalizziamo alias documentati senza trasformare dati mancanti in zeri.
                home_raw = next((row.get(k) for k in ("home_team", "home", "team_home", "home_name", "localteam") if row.get(k) is not None), "")
                away_raw = next((row.get(k) for k in ("away_team", "away", "team_away", "away_name", "visitorteam") if row.get(k) is not None), "")
                home = str((home_raw.get("name") if isinstance(home_raw, dict) else home_raw) or "").strip()
                away = str((away_raw.get("name") if isinstance(away_raw, dict) else away_raw) or "").strip()
                date_raw = next((row.get(k) for k in ("match_date", "date", "kickoff_utc", "datetime", "start_time", "fixture_date") if row.get(k) is not None), "")
                match_date = str(date_raw or "")[:10]
                if not home or not away or not match_date or not is_in_current_season(match_date, season_start_iso):
                    continue
                hg = next((row.get(k) for k in ("home_goals", "home_score", "goals_home", "score_home", "localteam_score") if row.get(k) is not None), None)
                ag = next((row.get(k) for k in ("away_goals", "away_score", "goals_away", "score_away", "visitorteam_score") if row.get(k) is not None), None)
                played = hg is not None and ag is not None and str(hg).strip() != "" and str(ag).strip() != ""
                status_raw = str(row.get("status") or row.get("state") or "").strip()
                if not status_raw and played:
                    status_raw = "Conclusa"
                fixture = {
                    "id": str(row.get("id") or row.get("match_id") or f"fc_{resource}_{match_date}_{norm_text(home)}_{norm_text(away)}"),
                    "start_time": str(date_raw or match_date),
                    "home_team": {"name": home, "id": str((home_raw.get("id") if isinstance(home_raw, dict) else "") or "")},
                    "away_team": {"name": away, "id": str((away_raw.get("id") if isinstance(away_raw, dict) else "") or "")},
                    "score": f"{int(float(hg))}-{int(float(ag))}" if played else "-",
                    "status": status_raw or "Programmata",
                    "_source": "Football Charts",
                }
                _add_if_current_season(fixture)

    # API-Football fornisce fixture con ID ufficiale e risultati FT; è anche
    # la base per interrogare le statistiche dettagliate della singola partita.
    if api_football_key:
        try:
            api_league_id = api_football_resolve_league(api_country, league_name, season, api_football_key)
            if api_league_id:
                date_to = today_dt.isoformat()
                first = api_football_get(
                    "fixtures",
                    json.dumps({"league": api_league_id, "season": int(season), "from": season_start_iso, "to": date_to, "page": 1}),
                    api_football_key,
                )
                fixture_rows = list(first.get("response") or [])
                pages = min(10, max(1, int(to_num((first.get("paging") or {}).get("total")))))
                for page_no in range(2, pages + 1):
                    page_payload = api_football_get(
                        "fixtures",
                        json.dumps({"league": api_league_id, "season": int(season), "from": season_start_iso, "to": date_to, "page": page_no}),
                        api_football_key,
                    )
                    fixture_rows.extend(page_payload.get("response") or [])
                for item in fixture_rows:
                    fx = item.get("fixture") or {}
                    teams = item.get("teams") or {}
                    goals = item.get("goals") or {}
                    home_obj, away_obj = teams.get("home") or {}, teams.get("away") or {}
                    home, away = str(home_obj.get("name") or ""), str(away_obj.get("name") or "")
                    date_raw = str(fx.get("date") or "")
                    if not home or not away or not date_raw:
                        continue
                    status_obj = fx.get("status") or {}
                    status_short = str(status_obj.get("short") or "")
                    is_finished = status_short in {"FT", "AET", "PEN"}
                    hg, ag = goals.get("home"), goals.get("away")
                    has_score = is_finished and hg is not None and ag is not None
                    normalized = {
                        "id": str(fx.get("id") or ""),
                        "start_time": date_raw,
                        "home_team": {"name": home, "id": str(home_obj.get("id") or "")},
                        "away_team": {"name": away, "id": str(away_obj.get("id") or "")},
                        "score": f"{int(hg)}-{int(ag)}" if has_score else "-",
                        "status": "Conclusa" if is_finished else str(status_obj.get("long") or "Programmata"),
                        "_source": "API-Football",
                        "_api_football_fixture_id": fx.get("id"),
                    }
                    _add_if_current_season(normalized)
            else:
                _record_diag(f"API-Football: competizione non risolta per {league_name} ({api_country}), stagione {season}.")
        except Exception as exc:
            _record_diag(f"API-Football calendario/risultati {league_name}: {exc}")

    existing_keys = {
        (get_m_date(m), norm_text(get_side_info(m, "home")[0])[:8], norm_text(get_side_info(m, "away")[0])[:8])
        for m in collected.values()
    }
    for idx, ev in enumerate(odds_events or []):
        hn = str(ev.get("home_team") or "")
        an = str(ev.get("away_team") or "")
        ct = str(ev.get("commence_time") or "")
        d_iso = ct[:10]
        if not is_in_current_season(d_iso, season_start_iso):
            continue
        k = (d_iso, norm_text(hn)[:8], norm_text(an)[:8])
        if hn and an and k not in existing_keys:
            sid = f"odds_{idx}_{d_iso}"
            collected[sid] = {
                "id": sid,
                "start_time": ct,
                "home_team": {"name": hn, "id": ""},
                "away_team": {"name": an, "id": ""},
                "score": "-",
                "status": "Programmata",
            }

    real_matches = [m for m in collected.values() if not m.get("_is_seed")]
    if not real_matches:
        _record_diag(f"Nessuna partita reale restituita dalle fonti abilitate per {league_name} ({season_label}). Nessun calendario dimostrativo viene mostrato.")
    return real_matches


def _empty_team_standing_row(tname: str, tid: str = "") -> Dict[str, Any]:
    return {
        "Pos": 0,
        "team_id": tid,
        "Squadra": tname,
        "PG": 0,
        "V": 0,
        "P": 0,
        "S": 0,
        "GF": 0,
        "GS": 0,
        "DR": 0,
        "Pt": 0,
        "PPG": 0.0,
        "Media GF": 0.0,
        "Media GS": 0.0,
        "Casa (V-P-S)": "0-0-0",
        "GF/GS Casa": "0/0",
        "Pt Casa": 0,
        "Trasf (V-P-S)": "0-0-0",
        "GF/GS Trasf": "0/0",
        "Pt Trasf": 0,
        # Contatori usati da compute_match_derived_team_stats.
        # Manteniamo anche le etichette italiane già mostrate nell'interfaccia.
        "Clean Sheet": 0,
        "Over 2.5": 0,
        "Partite senza subire gol": 0,
        "Oltre 2,5 gol": 0,
        "Goal (GG)": 0,
        "Forma": "-",
        "_h_v": 0,
        "_h_p": 0,
        "_h_s": 0,
        "_h_gf": 0,
        "_h_gs": 0,
        "_a_v": 0,
        "_a_p": 0,
        "_a_s": 0,
        "_a_gf": 0,
        "_a_gs": 0,
        "_forma_list": [],
    }


def compute_match_derived_team_stats(matches: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    acc: Dict[str, Dict[str, Any]] = {}
    sorted_m = sorted(matches or [], key=lambda x: get_m_date(x) or "0000-00-00")

    for m in sorted_m:
        tup = parse_score_tuple(get_m_score(m))
        if not tup:
            continue
        hg, ag = tup
        hn, hid = get_side_info(m, "home")
        an, aid = get_side_info(m, "away")
        if not hn or not an:
            continue

        for is_home, tname, tid, gf, gs in ((True, hn, hid, hg, ag), (False, an, aid, ag, hg)):
            key = norm_text(tname)
            if not key:
                continue
            if key not in acc:
                acc[key] = _empty_team_standing_row(tname, tid)
            row = acc[key]
            row["PG"] += 1
            row["GF"] += gf
            row["GS"] += gs
            row["DR"] = row["GF"] - row["GS"]

            if gs == 0:
                row["Clean Sheet"] += 1
            if (hg + ag) >= 3:
                row["Over 2.5"] += 1
            if hg > 0 and ag > 0:
                row["Goal (GG)"] += 1

            if gf > gs:
                row["V"] += 1
                row["Pt"] += 3
                res_char = "V"
                if is_home:
                    row["_h_v"] += 1
                else:
                    row["_a_v"] += 1
            elif gf == gs:
                row["P"] += 1
                row["Pt"] += 1
                res_char = "P"
                if is_home:
                    row["_h_p"] += 1
                else:
                    row["_a_p"] += 1
            else:
                row["S"] += 1
                res_char = "S"
                if is_home:
                    row["_h_s"] += 1
                else:
                    row["_a_s"] += 1

            if is_home:
                row["_h_gf"] += gf
                row["_h_gs"] += gs
            else:
                row["_a_gf"] += gf
                row["_a_gs"] += gs

            row["_forma_list"].append(res_char)

    for row in acc.values():
        pg = max(1, row["PG"])
        row["PPG"] = round(row["Pt"] / pg, 2) if row["PG"] > 0 else 0.0
        row["Media GF"] = round(row["GF"] / pg, 2) if row["PG"] > 0 else 0.0
        row["Media GS"] = round(row["GS"] / pg, 2) if row["PG"] > 0 else 0.0
        row["Casa (V-P-S)"] = f"{row['_h_v']}-{row['_h_p']}-{row['_h_s']}"
        row["GF/GS Casa"] = f"{row['_h_gf']}/{row['_h_gs']}"
        row["Pt Casa"] = row["_h_v"] * 3 + row["_h_p"]
        row["Trasf (V-P-S)"] = f"{row['_a_v']}-{row['_a_p']}-{row['_a_s']}"
        row["GF/GS Trasf"] = f"{row['_a_gf']}/{row['_a_gs']}"
        row["Pt Trasf"] = row["_a_v"] * 3 + row["_a_p"]
        row["Forma"] = "-".join(row["_forma_list"][-5:]) if row["_forma_list"] else "-"

    return acc


def build_standings_from_matches(matches: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    derived = compute_match_derived_team_stats(matches)
    out = list(derived.values())
    out.sort(key=lambda x: (-x["Pt"], -x["DR"], -x["GF"], x["Squadra"]))
    for i, r in enumerate(out, start=1):
        r["Pos"] = i
        for k in list(r.keys()):
            if k.startswith("_"):
                r.pop(k, None)
    return out


def build_standings_from_teams_and_matches(teams_in_matches: List[Tuple[str, str]], matches: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    base = build_standings_from_matches(matches)
    seen = {norm_text(r["Squadra"]) for r in base}
    for tname, tid in teams_in_matches:
        nn = norm_text(tname)
        if nn and nn not in seen:
            seen.add(nn)
            new_r = _empty_team_standing_row(tname, tid)
            new_r["Pos"] = len(base) + 1
            for k in list(new_r.keys()):
                if k.startswith("_"):
                    new_r.pop(k, None)
            base.append(new_r)
    return base


def _enrich_standings_row_metrics(r: Dict[str, Any], derived_map: Optional[Dict[str, Dict[str, Any]]] = None) -> Dict[str, Any]:
    sq = str(r.get("Squadra") or "-").strip()
    pg = max(0, int(to_num(r.get("PG"))))
    v = max(0, int(to_num(r.get("V"))))
    p = max(0, int(to_num(r.get("P"))))
    s = max(0, int(to_num(r.get("S"))))
    gf = max(0, int(to_num(r.get("GF"))))
    gs = max(0, int(to_num(r.get("GS"))))
    dr = gf - gs
    pt_raw = r.get("Pt")
    pt = int(to_num(pt_raw)) if (pt_raw is not None and str(pt_raw).strip() != "") else (v * 3 + p)

    d_match = None
    if derived_map:
        d_match = derived_map.get(norm_text(sq))
        if not d_match:
            for k_d, v_d in derived_map.items():
                if team_matches_filter(sq, str(r.get("team_id") or ""), v_d.get("Squadra") or k_d, str(v_d.get("team_id") or "")):
                    d_match = v_d
                    break

    casa_vps = str(r.get("Casa (V-P-S)") or (d_match.get("Casa (V-P-S)") if d_match else "-"))
    gf_gs_casa = str(r.get("GF/GS Casa") or (d_match.get("GF/GS Casa") if d_match else "-"))
    pt_casa = int(to_num(r.get("Pt Casa"))) if r.get("Pt Casa") not in (None, "", "-") else (int(to_num(d_match.get("Pt Casa"))) if d_match else 0)

    trasf_vps = str(r.get("Trasf (V-P-S)") or (d_match.get("Trasf (V-P-S)") if d_match else "-"))
    gf_gs_trasf = str(r.get("GF/GS Trasf") or (d_match.get("GF/GS Trasf") if d_match else "-"))
    pt_trasf = int(to_num(r.get("Pt Trasf"))) if r.get("Pt Trasf") not in (None, "", "-") else (int(to_num(d_match.get("Pt Trasf"))) if d_match else 0)

    cs = int(to_num(r.get("Clean Sheet"))) if r.get("Clean Sheet") not in (None, "") else (int(to_num(d_match.get("Clean Sheet"))) if d_match else 0)
    o25 = int(to_num(r.get("Over 2.5"))) if r.get("Over 2.5") not in (None, "") else (int(to_num(d_match.get("Over 2.5"))) if d_match else 0)
    gg = int(to_num(r.get("Goal (GG)"))) if r.get("Goal (GG)") not in (None, "") else (int(to_num(d_match.get("Goal (GG)"))) if d_match else 0)
    forma = str(r.get("Forma") or (d_match.get("Forma") if d_match else "-") or "-")

    return {
        "Pos": int(to_num(r.get("Pos"))) or 0,
        "team_id": str(r.get("team_id") or (d_match.get("team_id") if d_match else "")),
        "Squadra": sq,
        "PG": pg,
        "V": v,
        "P": p,
        "S": s,
        "GF": gf,
        "GS": gs,
        "DR": dr,
        "Pt": pt,
        "PPG": round(pt / pg, 2) if pg > 0 else 0.0,
        "Media GF": round(gf / pg, 2) if pg > 0 else 0.0,
        "Media GS": round(gs / pg, 2) if pg > 0 else 0.0,
        "Casa (V-P-S)": casa_vps,
        "GF/GS Casa": gf_gs_casa,
        "Pt Casa": pt_casa,
        "Trasf (V-P-S)": trasf_vps,
        "GF/GS Trasf": gf_gs_trasf,
        "Pt Trasf": pt_trasf,
        "Clean Sheet": cs,
        "Over 2.5": o25,
        "Goal (GG)": gg,
        "Forma": forma,
    }


def normalize_standings_df_rows(df: pd.DataFrame) -> List[Dict[str, Any]]:
    if not isinstance(df, pd.DataFrame) or df.empty:
        return []
    rows: List[Dict[str, Any]] = []
    for _, r in df.iterrows():
        sq = str(r.get("Squadra") or "").strip()
        if not sq:
            continue
        rows.append(_enrich_standings_row_metrics(r.to_dict()))
    rows.sort(key=lambda x: (-x["Pt"], -x["DR"], -x["GF"], x["Squadra"]))
    for idx, item in enumerate(rows, start=1):
        item["Pos"] = idx
    return rows


def apply_match_result_to_standings(
    rows: List[Dict[str, Any]],
    home_team: str,
    away_team: str,
    home_goals: int,
    away_goals: int,
) -> List[Dict[str, Any]]:
    working = [dict(r) for r in (rows or [])]

    def _ensure_team(t_name: str) -> Dict[str, Any]:
        for r in working:
            if team_matches_filter(r.get("Squadra") or "", "", t_name, ""):
                return r
        new_r = _enrich_standings_row_metrics({"Squadra": t_name.strip()})
        working.append(new_r)
        return new_r

    def _parse_vps(s: str) -> List[int]:
        nums = [int(x) for x in re.findall(r"\d+", str(s or ""))]
        return nums[:3] if len(nums) >= 3 else [0, 0, 0]

    def _parse_gf_gs(s: str) -> List[int]:
        nums = [int(x) for x in re.findall(r"\d+", str(s or ""))]
        return nums[:2] if len(nums) >= 2 else [0, 0]

    hr = _ensure_team(home_team)
    ar = _ensure_team(away_team)

    hr["PG"] = int(to_num(hr.get("PG"))) + 1
    ar["PG"] = int(to_num(ar.get("PG"))) + 1

    hr["GF"] = int(to_num(hr.get("GF"))) + int(home_goals)
    hr["GS"] = int(to_num(hr.get("GS"))) + int(away_goals)
    ar["GF"] = int(to_num(ar.get("GF"))) + int(away_goals)
    ar["GS"] = int(to_num(ar.get("GS"))) + int(home_goals)

    if away_goals == 0:
        hr["Clean Sheet"] = int(to_num(hr.get("Clean Sheet"))) + 1
    if home_goals == 0:
        ar["Clean Sheet"] = int(to_num(ar.get("Clean Sheet"))) + 1
    if (home_goals + away_goals) >= 3:
        hr["Over 2.5"] = int(to_num(hr.get("Over 2.5"))) + 1
        ar["Over 2.5"] = int(to_num(ar.get("Over 2.5"))) + 1
    if home_goals > 0 and away_goals > 0:
        hr["Goal (GG)"] = int(to_num(hr.get("Goal (GG)"))) + 1
        ar["Goal (GG)"] = int(to_num(ar.get("Goal (GG)"))) + 1

    hv, hp, hs = _parse_vps(hr.get("Casa (V-P-S)"))
    hgf_c, hgs_c = _parse_gf_gs(hr.get("GF/GS Casa"))
    hgf_c += int(home_goals)
    hgs_c += int(away_goals)

    av, ap, a_s = _parse_vps(ar.get("Trasf (V-P-S)"))
    agf_t, ags_t = _parse_gf_gs(ar.get("GF/GS Trasf"))
    agf_t += int(away_goals)
    ags_t += int(home_goals)

    f_h = [x for x in str(hr.get("Forma") or "").split("-") if x in {"V", "P", "S"}]
    f_a = [x for x in str(ar.get("Forma") or "").split("-") if x in {"V", "P", "S"}]

    if home_goals > away_goals:
        hr["V"] = int(to_num(hr.get("V"))) + 1
        hr["Pt"] = int(to_num(hr.get("Pt"))) + 3
        ar["S"] = int(to_num(ar.get("S"))) + 1
        hv += 1
        a_s += 1
        f_h.append("V")
        f_a.append("S")
    elif home_goals < away_goals:
        ar["V"] = int(to_num(ar.get("V"))) + 1
        ar["Pt"] = int(to_num(ar.get("Pt"))) + 3
        hr["S"] = int(to_num(hr.get("S"))) + 1
        hs += 1
        av += 1
        f_h.append("S")
        f_a.append("V")
    else:
        hr["P"] = int(to_num(hr.get("P"))) + 1
        ar["P"] = int(to_num(ar.get("P"))) + 1
        hr["Pt"] = int(to_num(hr.get("Pt"))) + 1
        ar["Pt"] = int(to_num(ar.get("Pt"))) + 1
        hp += 1
        ap += 1
        f_h.append("P")
        f_a.append("P")

    hr["Casa (V-P-S)"] = f"{hv}-{hp}-{hs}"
    hr["GF/GS Casa"] = f"{hgf_c}/{hgs_c}"
    hr["Pt Casa"] = hv * 3 + hp
    hr["Forma"] = "-".join(f_h[-5:]) if f_h else "-"

    ar["Trasf (V-P-S)"] = f"{av}-{ap}-{a_s}"
    ar["GF/GS Trasf"] = f"{agf_t}/{ags_t}"
    ar["Pt Trasf"] = av * 3 + ap
    ar["Forma"] = "-".join(f_a[-5:]) if f_a else "-"

    for idx_w, r in enumerate(working):
        working[idx_w] = _enrich_standings_row_metrics(r)

    working.sort(key=lambda x: (-int(to_num(x.get("Pt"))), -int(to_num(x.get("DR"))), -int(to_num(x.get("GF"))), str(x.get("Squadra") or "")))
    for idx, item in enumerate(working, start=1):
        item["Pos"] = idx
    return working


def format_standings_display_df(rows: List[Dict[str, Any]], home_team: str = "", away_team: str = "") -> pd.DataFrame:
    display_rows: List[Dict[str, Any]] = []
    for r in rows or []:
        sq = str(r.get("Squadra") or "-")
        pg = max(0, int(to_num(r.get("PG"))))
        gf = max(0, int(to_num(r.get("GF"))))
        gs = max(0, int(to_num(r.get("GS"))))
        pt = int(to_num(r.get("Pt")))
        tag = ""
        if home_team and team_matches_filter(sq, "", home_team, ""):
            tag = " 🏠"
        elif away_team and team_matches_filter(sq, "", away_team, ""):
            tag = " ✈️"
        display_rows.append(
            {
                "Pos": int(to_num(r.get("Pos"))) or (len(display_rows) + 1),
                "Squadra": f"{sq}{tag}",
                "PG": pg,
                "V": max(0, int(to_num(r.get("V")))),
                "P": max(0, int(to_num(r.get("P")))),
                "S": max(0, int(to_num(r.get("S")))),
                "GF": gf,
                "GS": gs,
                "DR": int(to_num(r.get("DR"))),
                "Pt": pt,
                "PPG": round(pt / pg, 2) if pg > 0 else 0.0,
                "Media GF": round(gf / pg, 2) if pg > 0 else 0.0,
                "Media GS": round(gs / pg, 2) if pg > 0 else 0.0,
                "Casa (V-P-S)": str(r.get("Casa (V-P-S)") or "-"),
                "GF/GS Casa": str(r.get("GF/GS Casa") or "-"),
                "Pt Casa": int(to_num(r.get("Pt Casa"))),
                "Trasf (V-P-S)": str(r.get("Trasf (V-P-S)") or "-"),
                "GF/GS Trasf": str(r.get("GF/GS Trasf") or "-"),
                "Pt Trasf": int(to_num(r.get("Pt Trasf"))),
                "Clean Sheet": int(to_num(r.get("Clean Sheet"))),
                "Over 2.5": int(to_num(r.get("Over 2.5"))),
                "Goal (GG)": int(to_num(r.get("Goal (GG)"))),
                "Forma": str(r.get("Forma") or "-"),
            }
        )
    return pd.DataFrame(display_rows)


def _format_sportapi_form(form_val: Any) -> str:
    if isinstance(form_val, list):
        chars: List[str] = []
        for entry in form_val:
            if isinstance(entry, dict):
                r_c = str(entry.get("result") or "").upper()
                if r_c == "W":
                    chars.append("V")
                elif r_c == "D":
                    chars.append("P")
                elif r_c == "L":
                    chars.append("S")
                elif r_c in {"V", "P", "S"}:
                    chars.append(r_c)
            elif isinstance(entry, str):
                u = entry.upper()
                if u in {"W", "V"}:
                    chars.append("V")
                elif u in {"D", "P"}:
                    chars.append("P")
                elif u in {"L", "S"}:
                    chars.append("S")
        return "-".join(chars[-6:]) if chars else "-"
    if isinstance(form_val, str) and form_val.strip():
        raw_f = form_val.upper().replace("W", "V").replace("D", "P").replace("L", "S")
        chars = [c for c in raw_f if c in {"V", "P", "S"}]
        return "-".join(chars[-6:]) if chars else "-"
    return "-"


def _season_matches_expected(api_season_val: Any, expected_year: int, expected_label: str) -> bool:
    if api_season_val is None or str(api_season_val).strip() == "":
        return True
    s = str(api_season_val).strip()
    return expected_label in s or str(expected_year) in s or str(expected_year - 1) in s


@st.cache_data(ttl=600, show_spinner=False)
def load_standings_sportapi(
    league_id: Any,
    league_slug: str,
    season: int,
    season_label: str = "",
    sportapi_key: str = "",
    hl_api_key: str = "",
    rapid_key: str = "",
    fallback_matches_json: str = "[]",
    fallback_teams_json: str = "[]",
    sync_tick: int = 0,
    skip_sportapi: bool = False,
    api_football_key: str = "",
    api_country: str = "",
    api_league_name: str = "",
    football_charts_key: str = "",
    football_charts_code: str = "",
    api_ninjas_key: str = "",
    api_ninjas_league: str = "",
) -> Tuple[List[Dict[str, Any]], str, str]:
    cur_yr, active_lbl, _ = get_current_season_bounds(datetime.now(ROME_TZ))
    target_yr = int(season or cur_yr)
    target_lbl = season_label or active_lbl
    season_opts = _season_candidates(target_yr, target_lbl)

    try:
        fb_matches = json.loads(fallback_matches_json) if fallback_matches_json else []
    except Exception:
        fb_matches = []
    derived_from_matches = compute_match_derived_team_stats(fb_matches)

    _record_diag(
        f"API Ninjas classifica: chiave {'presente' if bool(api_ninjas_key) else 'ASSENTE'} · "
        f"competizione {api_ninjas_league or 'NON MAPPATA'} · stagione {target_yr}."
    )
    if api_ninjas_key and api_ninjas_league:
        try:
            ninja_rows = fetch_api_ninjas_standings(api_ninjas_league, api_ninjas_key, season=target_yr)
            parsed_ninja: List[Dict[str, Any]] = []
            for item in ninja_rows:
                team_obj = item.get("team") if isinstance(item.get("team"), dict) else {}
                team_name = str(team_obj.get("name") or "").strip()
                if not team_name:
                    continue
                pg = item.get("games_played")
                wins, draws, losses = item.get("wins"), item.get("draws"), item.get("losses")
                gf, ga = item.get("goals_for"), item.get("goals_against")
                points, gd = item.get("points"), item.get("goal_difference")
                if any(v is None for v in (pg, wins, draws, losses, gf, ga, points)):
                    continue
                parsed_ninja.append({
                    "Pos": int(item.get("league_rank") or item.get("group_rank") or 0),
                    "team_id": str(team_obj.get("team_id") or ""),
                    "Squadra": team_name, "PG": int(pg), "V": int(wins),
                    "P": int(draws), "S": int(losses), "GF": int(gf),
                    "GS": int(ga), "DR": int(gd if gd is not None else int(gf) - int(ga)),
                    "Pt": int(points),
                })
            _record_diag(
                f"API Ninjas classifica {api_ninjas_league}: ricevute {len(ninja_rows)} righe · "
                f"righe utilizzabili {len(parsed_ninja)}."
            )
            if parsed_ninja:
                parsed_ninja.sort(key=lambda x: (x["Pos"] or 999, -x["Pt"], -x["DR"], x["Squadra"]))
                for idx, row in enumerate(parsed_ninja, 1):
                    if not row["Pos"]:
                        row["Pos"] = idx
                    _enrich_standings_row_metrics(row, derived_from_matches)
                return parsed_ninja, target_lbl, f"API Ninjas classifiche ({target_lbl})"
        except Exception as exc:
            _record_diag(f"API Ninjas classifica {api_ninjas_league}: {str(exc)[:160]}.")

    if football_charts_code:
        fc_rows = football_charts_csv(football_charts_code, "table", target_lbl, football_charts_key, sync_tick)
        parsed_fc: List[Dict[str, Any]] = []
        for r in fc_rows:
            team_raw = next((r.get(k) for k in ("team", "team_name", "name", "club") if r.get(k) is not None), "")
            team = str((team_raw.get("name") if isinstance(team_raw, dict) else team_raw) or "").strip()
            if not team:
                continue
            pg = int(to_num(next((r.get(k) for k in ("played", "matches_played", "games_played", "mp") if r.get(k) is not None), 0)))
            v = int(to_num(next((r.get(k) for k in ("won", "wins", "w") if r.get(k) is not None), 0)))
            p = int(to_num(next((r.get(k) for k in ("drawn", "draws", "d") if r.get(k) is not None), 0)))
            lost = int(to_num(next((r.get(k) for k in ("lost", "losses", "l") if r.get(k) is not None), 0)))
            gf = int(to_num(next((r.get(k) for k in ("goals_for", "goals_scored", "gf", "goalsFor") if r.get(k) is not None), 0)))
            gs = int(to_num(next((r.get(k) for k in ("goals_against", "goals_conceded", "ga", "goalsAgainst") if r.get(k) is not None), 0)))
            pts = int(to_num(next((r.get(k) for k in ("points", "pts", "pt") if r.get(k) is not None), v * 3 + p)))
            gd = int(to_num(next((r.get(k) for k in ("goal_difference", "goals_diff", "gd", "goalDifference") if r.get(k) is not None), gf - gs)))
            pos = int(to_num(next((r.get(k) for k in ("position", "rank", "place") if r.get(k) is not None), 0)))
            seed = {"Pos": pos, "team_id": str((team_raw.get("id") if isinstance(team_raw, dict) else r.get("team_id")) or ""),
                    "Squadra": team, "PG": pg, "V": v, "P": p, "S": lost,
                    "GF": gf, "GS": gs, "DR": gd, "Pt": pts}
            form = str(r.get("last_5_form") or r.get("form") or "").strip()
            if form:
                seed["Forma"] = form
            parsed_fc.append(_enrich_standings_row_metrics(seed, derived_from_matches))
        if parsed_fc:
            parsed_fc.sort(key=lambda x: (-x["Pt"], -x["DR"], -x["GF"], x["Squadra"]))
            for idx, item in enumerate(parsed_fc, 1):
                item["Pos"] = idx
            return parsed_fc, target_lbl, f"Football Charts /table ({target_lbl})"

    if api_football_key:
        try:
            api_rows = _api_football_standings_rows(api_country, api_league_name or league_slug, target_yr, api_football_key)
            if api_rows:
                return api_rows, target_lbl, f"API-Football /standings ({target_lbl})"
        except Exception as exc:
            _record_diag(f"API-Football classifiche: {exc}")

    if sportapi_key and not skip_sportapi and (league_id is not None or league_slug):
        target_ref = str(int(league_id)) if (league_id is not None and str(league_id).isdigit()) else str(league_slug)
        for s_cand in season_opts[:2]:
            try:
                st_res = sportapi_get(f"/standings/{target_ref}", json.dumps({"season": s_cand}), sportapi_key, sync_tick)
                api_season = st_res.get("season") if isinstance(st_res, dict) else None
                season_str = str(api_season or target_lbl) if _season_matches_expected(api_season, target_yr, target_lbl) else target_lbl
                raw_list = extract_rows(st_res)

                parsed_rows: List[Dict[str, Any]] = []
                for r in raw_list:
                    if not isinstance(r, dict):
                        continue
                    t_obj = r.get("team") if isinstance(r.get("team"), dict) else {}
                    tot = r.get("total") if isinstance(r.get("total"), dict) else r
                    pg = int(to_num(tot.get("played") if tot.get("played") is not None else (tot.get("games") if tot.get("games") is not None else r.get("played"))))
                    v = int(to_num(tot.get("won") if tot.get("won") is not None else (tot.get("wins") if tot.get("wins") is not None else r.get("won"))))
                    p = int(to_num(tot.get("draw") if tot.get("draw") is not None else (tot.get("draws") if tot.get("draws") is not None else r.get("draw"))))
                    s = int(to_num(tot.get("lost") if tot.get("lost") is not None else (tot.get("loses") if tot.get("loses") is not None else (tot.get("losses") if tot.get("losses") is not None else r.get("lost")))))
                    gf = int(to_num(tot.get("goals_for") if tot.get("goals_for") is not None else (tot.get("gf") if tot.get("gf") is not None else (tot.get("scoredGoals") if tot.get("scoredGoals") is not None else r.get("goals_for")))))
                    gs = int(to_num(tot.get("goals_against") if tot.get("goals_against") is not None else (tot.get("gs") if tot.get("gs") is not None else (tot.get("receivedGoals") if tot.get("receivedGoals") is not None else r.get("goals_against")))))
                    dr = int(to_num(r.get("goal_difference"))) if r.get("goal_difference") is not None else (gf - gs)
                    pts = int(to_num(r.get("points"))) if r.get("points") is not None else (v * 3 + p)

                    row_seed: Dict[str, Any] = {
                        "Pos": int(to_num(r.get("position") or r.get("rank"))) or 0,
                        "team_id": str(t_obj.get("id") or r.get("team_id") or ""),
                        "Squadra": str(t_obj.get("name") or r.get("team_name") or r.get("name") or "-"),
                        "PG": pg,
                        "V": v,
                        "P": p,
                        "S": s,
                        "GF": gf,
                        "GS": gs,
                        "DR": dr,
                        "Pt": pts,
                    }
                    if r.get("form") is not None:
                        fmt_f = _format_sportapi_form(r.get("form"))
                        if fmt_f != "-":
                            row_seed["Forma"] = fmt_f

                    parsed_rows.append(_enrich_standings_row_metrics(row_seed, derived_from_matches))

                if parsed_rows:
                    parsed_rows.sort(key=lambda x: (-x["Pt"], -x["DR"], -x["GF"], x["Pos"] or 999))
                    for idx_r, item_r in enumerate(parsed_rows, start=1):
                        item_r["Pos"] = idx_r
                    return parsed_rows, season_str, f"SportAPI /standings ({season_str})"
            except APIError as exc:
                if "401" in str(exc) or "403" in str(exc):
                    break
                continue
            except Exception:
                continue

    if (hl_api_key or rapid_key) and league_id is not None and str(league_id).isdigit():
        for s_cand in season_opts:
            try:
                st_res = hl_get("/standings", json.dumps({"leagueId": int(league_id), "season": s_cand}), hl_api_key, rapid_key, sync_tick)
                rows_flat = extract_rows(st_res)
                parsed_hl: List[Dict[str, Any]] = []
                for r in rows_flat:
                    if not isinstance(r, dict):
                        continue
                    t_obj = r.get("team") if isinstance(r.get("team"), dict) else {}
                    tot = r.get("total") if isinstance(r.get("total"), dict) else r
                    pg = int(to_num(tot.get("games") or tot.get("played")))
                    v = int(to_num(tot.get("wins")))
                    p = int(to_num(tot.get("draws")))
                    s = int(to_num(tot.get("loses") or tot.get("losses")))
                    gf = int(to_num(tot.get("scoredGoals") or tot.get("goalsFor")))
                    gs = int(to_num(tot.get("receivedGoals") or tot.get("goalsAgainst")))
                    pts = int(to_num(r.get("points") if r.get("points") is not None else (v * 3 + p)))
                    parsed_hl.append(
                        _enrich_standings_row_metrics(
                            {
                                "Pos": int(to_num(r.get("position"))) or 0,
                                "team_id": str(t_obj.get("id") or ""),
                                "Squadra": str(t_obj.get("name") or "-"),
                                "PG": pg,
                                "V": v,
                                "P": p,
                                "S": s,
                                "GF": gf,
                                "GS": gs,
                                "Pt": pts,
                            },
                            derived_from_matches,
                        )
                    )
                if parsed_hl:
                    parsed_hl.sort(key=lambda x: (-x["Pt"], -x["DR"], -x["GF"], x["Squadra"]))
                    for idx_r, item_r in enumerate(parsed_hl, start=1):
                        item_r["Pos"] = idx_r
                    return parsed_hl, target_lbl, f"Highlightly /standings ({target_lbl})"
            except Exception:
                continue

    played_fb_only = [
        m for m in fb_matches
        if isinstance(m, dict) and parse_score_tuple(get_m_score(m)) is not None
    ]
    computed = build_standings_from_matches(played_fb_only)
    if computed:
        return computed, target_lbl, f"Calcolata da match conclusi ({target_lbl})"

    # Upcoming fixtures identify participants, not a league table. Never turn
    # an unplayed schedule into a fake all-zero standings table.
    if not played_fb_only:
        return [], target_lbl, "Classifica non disponibile: nessuna fonte ha restituito dati"

    try:
        fb_teams = json.loads(fallback_teams_json) if fallback_teams_json else []
    except Exception:
        fb_teams = []
    teams_pairs = [(str(x[0]), str(x[1])) for x in fb_teams if isinstance(x, (list, tuple)) and len(x) >= 2]
    if teams_pairs:
        computed_from_results = build_standings_from_teams_and_matches(teams_pairs, played_fb_only)
        if computed_from_results:
            return computed_from_results, target_lbl, f"Classifica parziale calcolata da risultati ({target_lbl})"

    return [], target_lbl, "Non disponibile"


@st.cache_data(ttl=900, show_spinner=False)
def resolve_team_id(
    team_name: str,
    sportapi_key: str = "",
    hl_api_key: str = "",
    rapid_key: str = "",
    sync_tick: int = 0,
    skip_sportapi: bool = False,
) -> str:
    if not team_name:
        return ""
    clean = re.sub(r" (AC|AS|FC|US|SS|ACF|SSC|Hellas|Calcio) ", "", team_name, flags=re.I).strip()
    if sportapi_key and not skip_sportapi:
        for q in dict.fromkeys([team_name.strip(), clean]):
            slug = re.sub(r"[^a-z0-9]+", "-", norm_text(q)).strip("-")
            if not slug:
                continue
            try:
                res = sportapi_get(f"/teams/slug/{slug}", "{}", sportapi_key, sync_tick)
                t_obj = res.get("team") if isinstance(res, dict) and isinstance(res.get("team"), dict) else {}
                if t_obj.get("id"):
                    return str(t_obj["id"])
            except APIError as exc:
                if "401" in str(exc) or "403" in str(exc):
                    break
            except Exception:
                pass
    if hl_api_key or rapid_key:
        for q in dict.fromkeys([team_name.strip(), clean]):
            if not q:
                continue
            try:
                res = hl_get("/teams", json.dumps({"name": q, "limit": 10}), hl_api_key, rapid_key, sync_tick)
                rows = extract_rows(res)
                if rows:
                    return str(rows[0].get("id") or "")
            except Exception:
                pass
    return ""


# ==============================================================================
# 7. ESTRAZIONE DA MATCH PRECEDENTI + API: SQUADRE CASA/TRASFERTA & GIOCATORI
# ==============================================================================
def _ensure_player_entry(
    squad_acc: Dict[str, Dict[str, Any]],
    pid: str,
    pname: str,
    role: str = "-",
    shirt: str = "-",
) -> Dict[str, Any]:
    key = pid if (pid and pid != "0") else norm_text(pname)
    if key not in squad_acc:
        squad_acc[key] = {
            "id": pid,
            "Giocatore": pname or "Giocatore",
            "Ruolo": role or "-",
            "N.": shirt or "-",
            "PG": 0,
            "Minuti": 0,
            "Gol": 0,
            "Assist": 0,
            "Tiri Tot.": 0,
            "Tiri Porta": 0,
            "Gialli": 0,
            "Rossi": 0,
            "Falli Fatti": 0,
            "Falli Subiti": 0,
            "Passaggi": 0,
            "Contrasti": 0,
            "Parate": 0,
            "Gol Subiti GK": 0,
            "_fonte": "API",
        }
    acc = squad_acc[key]
    if role and role != "-" and acc.get("Ruolo") in ("", "-", None):
        acc["Ruolo"] = role
    if shirt and shirt != "-" and acc.get("N.") in ("", "-", None):
        acc["N."] = shirt
    return acc


@st.cache_data(ttl=600, show_spinner=False)
def get_team_full_sportapi_data(
    team_id: str,
    team_name_lbl: str,
    league_id: Any,
    league_name: str,
    season: int,
    season_start_iso: str,
    sportapi_key: str = "",
    hl_api_key: str = "",
    rapid_key: str = "",
    fallback_matches_json: str = "[]",
    max_matches: int = 10,
    sync_tick: int = 0,
    skip_sportapi: bool = False,
    api_football_key: str = "",
    api_country: str = "",
    api_football_team_id: int = 0,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], List[Dict[str, Any]], Dict[str, Any]]:
    tid = team_id or resolve_team_id(team_name_lbl, sportapi_key, hl_api_key, rapid_key, sync_tick, skip_sportapi)
    tid_int = int(tid) if (tid and str(tid).isdigit()) else -1

    raw_matches: Dict[str, Dict[str, Any]] = {}
    squad_acc: Dict[str, Dict[str, Any]] = {}
    match_player_logs: List[Dict[str, Any]] = []

    def _keep_current_match(m: dict) -> None:
        if not isinstance(m, dict):
            return
        if not is_in_current_season(get_m_date(m), season_start_iso):
            return
        mid_k = str(m.get("id") or f"{get_m_date(m)}_{norm_text(get_side_info(m, 'home')[0])}_{norm_text(get_side_info(m, 'away')[0])}")
        raw_matches[mid_k] = m

    if sportapi_key and not skip_sportapi and tid_int > 0:
        try:
            t_det = sportapi_get(f"/teams/{tid_int}", json.dumps({"season": season}), sportapi_key, sync_tick)
            for m in (t_det.get("matches") if isinstance(t_det, dict) else []) or []:
                _keep_current_match(m)
        except Exception:
            pass

    try:
        fb_list = json.loads(fallback_matches_json) if fallback_matches_json else []
    except Exception:
        fb_list = []
    for m in fb_list:
        if not isinstance(m, dict):
            continue
        hn_m, hid_m = get_side_info(m, "home")
        an_m, aid_m = get_side_info(m, "away")
        if team_matches_filter(hn_m, hid_m, team_name_lbl, tid) or team_matches_filter(an_m, aid_m, team_name_lbl, tid):
            _keep_current_match(m)

    all_played_team = [
        m for m in raw_matches.values()
        if parse_score_tuple(get_m_score(m)) is not None and is_in_current_season(get_m_date(m), season_start_iso)
    ]
    all_played_team.sort(key=lambda x: get_m_date(x), reverse=True)

    h_pg = h_v = h_p = h_s = h_gf = h_gs = h_cs = h_o25 = h_gg = 0
    a_pg = a_v = a_p = a_s = a_gf = a_gs = a_cs = a_o25 = a_gg = 0

    for m in all_played_team:
        tup = parse_score_tuple(get_m_score(m))
        if not tup:
            continue
        hg, ag = tup
        hn_m, hid_m = get_side_info(m, "home")
        an_m, aid_m = get_side_info(m, "away")
        is_home = team_matches_filter(hn_m, hid_m, team_name_lbl, tid)
        is_away = team_matches_filter(an_m, aid_m, team_name_lbl, tid)
        if not is_home and not is_away:
            continue

        if is_home:
            h_pg += 1
            h_gf += hg
            h_gs += ag
            if ag == 0:
                h_cs += 1
            if (hg + ag) >= 3:
                h_o25 += 1
            if hg > 0 and ag > 0:
                h_gg += 1
            if hg > ag:
                h_v += 1
            elif hg == ag:
                h_p += 1
            else:
                h_s += 1
        else:
            a_pg += 1
            a_gf += ag
            a_gs += hg
            if hg == 0:
                a_cs += 1
            if (hg + ag) >= 3:
                a_o25 += 1
            if hg > 0 and ag > 0:
                a_gg += 1
            if ag > hg:
                a_v += 1
            elif ag == hg:
                a_p += 1
            else:
                a_s += 1

    venue_summary = {
        "Squadra": team_name_lbl,
        "Casa_PG": h_pg,
        "Casa_V": h_v,
        "Casa_P": h_p,
        "Casa_S": h_s,
        "Casa_Pt": h_v * 3 + h_p,
        "Casa_GF": h_gf,
        "Casa_GS": h_gs,
        "Casa_MediaGF": round(h_gf / max(1, h_pg), 2) if h_pg > 0 else 0.0,
        "Casa_MediaGS": round(h_gs / max(1, h_pg), 2) if h_pg > 0 else 0.0,
        "Casa_CS": h_cs,
        "Casa_O25": h_o25,
        "Casa_GG": h_gg,
        "Trasf_PG": a_pg,
        "Trasf_V": a_v,
        "Trasf_P": a_p,
        "Trasf_S": a_s,
        "Trasf_Pt": a_v * 3 + a_p,
        "Trasf_GF": a_gf,
        "Trasf_GS": a_gs,
        "Trasf_MediaGF": round(a_gf / max(1, a_pg), 2) if a_pg > 0 else 0.0,
        "Trasf_MediaGS": round(a_gs / max(1, a_pg), 2) if a_pg > 0 else 0.0,
        "Trasf_CS": a_cs,
        "Trasf_O25": a_o25,
        "Trasf_GG": a_gg,
    }

    recent_played = all_played_team[:max_matches]
    previous_matches: List[Dict[str, Any]] = []

    for m in recent_played:
        m_date = get_m_date(m)
        hn, hid_m = get_side_info(m, "home")
        an, aid_m = get_side_info(m, "away")
        match_lbl = f"{hn} vs {an}"
        sc_str = get_m_score(m)
        sc_tup = parse_score_tuple(sc_str)
        is_home = team_matches_filter(hn, hid_m, team_name_lbl, tid)

        esito_str = "-"
        if sc_tup:
            hg, ag = sc_tup
            my_g, opp_g = (hg, ag) if is_home else (ag, hg)
            esito_str = "V" if my_g > opp_g else ("P" if my_g == opp_g else "S")

        previous_matches.append(
            {
                "Data": m_date,
                "Partita": match_lbl,
                "Dove": "Casa" if is_home else "Trasferta",
                "Risultato": sc_str,
                "Esito": esito_str,
                "Tiri Tot.": None,
                "Tiri Porta": None,
                "Gialli": None,
                "Rossi": None,
                "Falli": None,
                "Contrasti": None,
                "Parate": None,
            }
        )

    # Statistiche individuali reali: non ricaviamo più giocatori o numeri sintetici dai risultati.
    squad_list: List[Dict[str, Any]] = []
    if api_football_key:
        try:
            squad_list = _api_football_player_rows(team_name_lbl, league_name, api_country, season, api_football_key, api_football_team_id)
        except Exception as exc:
            _record_diag(f"API-Football giocatori {team_name_lbl}: {exc}")
    if not squad_list:
        _record_diag(f"Statistiche individuali non disponibili per {team_name_lbl}: nessun dato API-Football restituito.")
    return previous_matches, match_player_logs, squad_list, venue_summary


# ==============================================================================
# 8. MOTORE PRONOSTICI SU CLASSIFICA AGGIORNATA & RENDIMENTO CAMPIONATO
# ==============================================================================
def compute_season_market_pick(
    market_name: str,
    hn: str,
    an: str,
    h_prev: List[Dict[str, Any]],
    a_prev: List[Dict[str, Any]],
    h_logs: List[Dict[str, Any]],
    a_logs: List[Dict[str, Any]],
    h_squad: List[Dict[str, Any]],
    a_squad: List[Dict[str, Any]],
    h_stand: Dict[str, Any],
    a_stand: Dict[str, Any],
) -> Dict[str, Any]:
    """Use only model-supported markets; never invent probabilities for missing stats."""
    result = market_recommendation(market_name, hn, an, h_stand or {}, a_stand or {})
    model = result.get("model") or {}
    if result.get("supported"):
        probability = float(result["probability"])
        odds = float(result["fair_odds"])
        pick = str(result["pick"])
    else:
        probability = None
        odds = None
        pick = "N/D — dati insufficienti o mercato non supportato"

    ref_stagione = (
        f"Modello Poisson: xG {model.get('lambda_home', 'N/D')} - {model.get('lambda_away', 'N/D')}; "
        f"campione minimo {model.get('sample_matches', 'N/D')} partite; affidabilità {model.get('reliability', 'N/D')}."
        if model.get("available") else str(result.get("reason") or "Dati stagionali insufficienti.")
    )
    return {
        "Evento": market_name,
        "Pronostico IA": pick,
        "Probabilità IA %": probability,
        "Quota Indicativa": odds,
        "Riferimento Stagionale": ref_stagione,
        "Log Giocatori": f"{len(h_logs)} / {len(a_logs)} record match",
        "Supportato": bool(result.get("supported")),
        "Motivazione": str(result.get("reason") or ""),
        "Modello": model,
    }


def choose_groq_model(client: Groq) -> str:
    candidates = [
        "openai/gpt-oss-120b",
        "openai/gpt-oss-20b",
        "qwen/qwen3.8-27b",
        "llama-3.3-70b-versatile",
        "llama-3.1-8b-instant",
    ]
    try:
        res = client.models.list()
        ids = [m.id for m in (getattr(res, "data", None) or []) if getattr(m, "id", None)]
        for c in candidates:
            if c in ids:
                return c
        for mid in ids:
            if "whisper" not in mid.lower() and "guard" not in mid.lower():
                return mid
    except Exception:
        pass
    return "openai/gpt-oss-20b"


def ask_groq_on_selected_event(prompt: str, groq_key: str) -> str:
    if not groq_key:
        return "⚠️ Chiave `GROQ_API_KEY` non configurata nei Secrets."
    try:
        client = Groq(api_key=groq_key)
        model_name = choose_groq_model(client)
        out = client.chat.completions.create(
            model=model_name,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Sei un analista sportivo di precisione. Rispondi in italiano in modo chiaro, diretto e numerico. "
                        "Valuta la voce/evento selezionato prendendo come riferimento la classifica aggiornata della stagione in corso "
                        "e tutto ciò che le squadre e i giocatori hanno fatto nel campionato corrente. Indica sempre la scelta IA, "
                        "la % di probabilità stimata, la quota indicativa e una sintesi statistica concreta."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
            max_tokens=750,
        )
        return out.choices[0].message.content or "Nessuna risposta generata."
    except Exception as exc:
        return f"⚠️ Errore Groq IA: {exc}"


# ==============================================================================
# 9. INTERFACCIA PRINCIPALE (SEZIONI SEPARATE A TENDINA + PRONOSTICO EVENTO)
# ==============================================================================
if "qr_sync_tick" not in st.session_state:
    st.session_state["qr_sync_tick"] = 0
if "qr_last_update_ts" not in st.session_state:
    st.session_state["qr_last_update_ts"] = datetime.now(ROME_TZ).strftime("%d/%m/%Y · %H:%M:%S")
if "qr_update_step_count" not in st.session_state:
    st.session_state["qr_update_step_count"] = 0
if "qr_sportapi_401_blocked" not in st.session_state:
    st.session_state["qr_sportapi_401_blocked"] = False

skip_sa = _is_sportapi_unauthorized_blocked()

cur_yr_init, cur_lbl_init, cur_start_init = get_current_season_bounds(datetime.now(ROME_TZ))
standings_rows: List[Dict[str, Any]] = []
standings_season: str = cur_lbl_init
standings_source: str = "Non disponibile"

def _wp_set_section(section_name: str) -> None:
    st.session_state["sb_stat_section"] = section_name

def _wp_nav_change(widget_key: str) -> None:
    chosen = st.session_state.get(widget_key)
    if chosen:
        st.session_state["sb_stat_section"] = chosen
        # Mantiene una sola voce attiva e impedisce che una vecchia selezione
        # di un'altra categoria prevalga al successivo rerun di Streamlit.
        for other_key in ("wp_nav_classifica", "wp_nav_campionati", "wp_nav_pronostici", "wp_nav_extra"):
            if other_key != widget_key:
                st.session_state[other_key] = None

def _wp_comp_change() -> None:
    # La scelta del campionato viene letta subito nel rerun successivo
    # e aggiorna tutte le viste dipendenti dalla competizione.
    selected = st.session_state.get("sb_comp")
    if selected:
        st.session_state["wp_selected_comp_label"] = selected

if "sb_stat_section" not in st.session_state:
    st.session_state["sb_stat_section"] = "Classifica Aggiornata"

with st.sidebar:
    st.title("⚽ WINPULSE")
    st.caption("Navigazione")
    current_section = st.session_state.get("sb_stat_section", "Classifica Aggiornata")
    section_groups = [
        # Gli identificativi devono coincidere ESATTAMENTE con i rami
        # selected_section che renderizzano i moduli più sotto.
        ("🏆 Classifiche", "wp_nav_classifica", [
            ("Classifica Aggiornata", "Classifica Aggiornata"),
        ]),
        ("⚽ Campionati", "wp_nav_campionati", [
            ("Partite in programma", "Prossime Partite"),
            ("Statistiche squadre", "Statistiche Squadre Casa/Trasferta"),
            ("Statistiche giocatori", "Giocatori: Tiri, Cartellini, PG, Minuti, Gol, Assist & Gol Subiti Portieri"),
            ("Analisi giocatori", "Analisi Giocatori della Partita: Tiri & Cartellini"),
        ]),
        ("🤖 Pronostici IA", "wp_nav_pronostici", [
            ("Generatore IA", "Generatore Pronostici IA"),
            ("Schedina manuale", "Generatore Scommessa"),
        ]),
        ("📚 Altre sezioni", "wp_nav_extra", [
            ("Archivio giocatori", "WINPULSE · Archivio Giocatori & Mercati"),
            ("Fonti dati", "WINPULSE · Fonti dati gratuite"),
        ]),
    ]
    for group_title, widget_key, group_items in section_groups:
        # item[0] = etichetta visibile; item[1] = identificativo interno
        # usato dai blocchi che renderizzano davvero la sezione.
        values = [item[1] for item in group_items]
        labels = {item[1]: item[0] for item in group_items}
        with st.expander(group_title + "  ＋", expanded=current_section in values):
            st.radio(
                "Apri sezione", options=values,
                index=values.index(current_section) if current_section in values else None,
                format_func=lambda value, mapping=labels: mapping[value],
                key=widget_key, label_visibility="collapsed",
                on_change=_wp_nav_change, args=(widget_key,),
            )
            if widget_key == "wp_nav_campionati":
                st.selectbox(
                    "Seleziona campionato / coppa",
                    options=[x[0] for x in COMPETITIONS],
                    index=None, placeholder="Scegli una competizione…", key="sb_comp",
                    on_change=_wp_comp_change,
                )
    sel_comp = st.session_state.get("sb_comp")
    st.divider()
    st.title("⚙️ Stato Servizi")
    st.caption(f"Stagione attiva: **{cur_lbl_init}** (dal {cur_start_init})")
    st.caption("Le chiavi API sono lette solo dai Secrets.")
    if skip_sa:
        st.write("SportAPI:", "⛔ 401 Bloccata (fallback attivo)")
    else:
        st.write("SportAPI:", "✅ Attiva" if SPORTAPI_KEY else "⚠️ Mancante")
    hl_limited_today = st.session_state.get("qr_hl_429_date") == datetime.now(ROME_TZ).date().isoformat()
    if hl_limited_today:
        st.write("Highlightly:", "⛔ Limite giornaliero raggiunto (richieste sospese)")
    else:
        st.write("Highlightly:", "✅ Chiave configurata" if (HIGHLIGHTLY_API_KEY or RAPIDAPI_KEY) else "⚠️ Mancante")
    st.write("API-Football:", "✅ Chiave configurata" if API_FOOTBALL_KEY else "⚠️ Mancante")
    st.write("Football Charts:", "✅ Chiave configurata" if FOOTBALL_CHARTS_API_KEY else "⚠️ Senza chiave (limite ridotto)")
    st.write("The Odds API:", "✅ Attiva" if ODDS_API_KEY else "⚠️ Mancante")
    st.write("Quote (API-Football):", "✅ Disponibili se incluse nella copertura della partita" if API_FOOTBALL_KEY else "⚠️ Chiave API-Football mancante")
    st.write("Groq IA:", "✅ Attiva" if GROQ_API_KEY else "⚠️ Mancante")
    st.divider()
    st.subheader("🔁 Aggiornamento Volta per Volta")
    auto_step_enabled = st.toggle("Auto-aggiornamento continuo", value=False, key="tgl_auto_step")
    step_interval_sec = st.slider("Intervallo (secondi)", min_value=15, max_value=120, value=30, step=5, key="sld_step_sec")

# Su Android il campo di ricerca interno del menu Streamlit può richiamare
# la tastiera virtuale. inputmode=none + readonly mantengono il menu apribile
# tramite tocco, senza mostrare la tastiera.
components.html(
    """
    <script>
    (() => {
      try {
        const parentWindow = window.parent;
        const parentDocument = parentWindow.document;
        const applyNoKeyboard = () => {
          parentDocument.querySelectorAll('[data-testid="stSelectbox"] input').forEach((input) => {
            input.setAttribute('inputmode', 'none');
            input.setAttribute('readonly', 'readonly');
            input.setAttribute('autocomplete', 'off');
          });
        };
        applyNoKeyboard();
        if (!parentWindow.__winpulseSelectKeyboardObserver) {
          parentWindow.__winpulseSelectKeyboardObserver =
            new MutationObserver(applyNoKeyboard);
          parentWindow.__winpulseSelectKeyboardObserver.observe(parentDocument.body, {
            childList: true, subtree: true
          });
        }
      } catch (error) {
        // Se il browser isola l'iframe, i menu restano comunque utilizzabili.
      }
    })();
    </script>
    """,
    height=0,
)

render_banner(cur_lbl_init)

# ==============================================================================
# LETTORE WEB DIRETTO: OPENFOOTBALL (DATI PUBBLICI CC0, SENZA API KEY)
# ==============================================================================
@st.cache_data(ttl=3600, show_spinner=False)
def _wp_fetch_openfootball_cached(competition_code: str, season: str) -> dict:
    return fetch_openfootball_competition(competition_code, season)


with st.expander("🌐 Prova lettore web diretto · Calendari e risultati da fonte aperta", expanded=True):
    st.caption(
        "Questa prova legge un file JSON pubblico dal web (OpenFootball), senza chiavi API. "
        "Non mostra punteggi live. La classifica è calcolata solo dai risultati finali presenti nel file; "
        "la fonte è collaborativa e può avere dati mancanti o non aggiornati."
    )
    wp_open_comp = st.selectbox(
        "Scegli il campionato da leggere direttamente",
        options=list(OPENFOOTBALL_COMPETITIONS.keys()),
        index=None,
        placeholder="Seleziona un campionato…",
        key="wp_openfootball_competition",
    )
    wp_load_col, wp_refresh_col = st.columns([1.2, 1.0])
    with wp_load_col:
        wp_load_clicked = st.button(
            "🌐 Leggi il sito e carica i dati",
            key="wp_openfootball_load",
            disabled=not bool(wp_open_comp),
            use_container_width=True,
        )
    with wp_refresh_col:
        wp_refresh_clicked = st.button(
            "↻ Forza aggiornamento",
            key="wp_openfootball_refresh",
            disabled=not bool(wp_open_comp),
            use_container_width=True,
        )
    if wp_load_clicked or wp_refresh_clicked:
        if wp_refresh_clicked:
            _wp_fetch_openfootball_cached.clear()
        try:
            with st.spinner("Lettura della fonte web pubblica in corso…"):
                wp_loaded = _wp_fetch_openfootball_cached(OPENFOOTBALL_COMPETITIONS[wp_open_comp], "2026-27")
            st.session_state["wp_openfootball_loaded"] = {"selected": wp_open_comp, "data": wp_loaded}
        except Exception as wp_exc:
            st.session_state["wp_openfootball_loaded"] = {"selected": wp_open_comp, "error": str(wp_exc)}
    wp_saved = st.session_state.get("wp_openfootball_loaded") or {}
    if wp_saved.get("selected") == wp_open_comp and wp_saved.get("data"):
        wp_data = wp_saved["data"]
        wp_matches = wp_data.get("matches") or []
        wp_standings = wp_data.get("standings") or []
        wm1, wm2, wm3 = st.columns(3)
        wm1.metric("Partite lette", len(wp_matches))
        wm2.metric("Risultati finali", int(wp_data.get("finished_matches") or 0))
        wm3.metric("Squadre in classifica", len(wp_standings))
        st.caption(
            f"Fonte: {wp_data.get('competition')} · Stagione: {wp_data.get('season')} · "
            f"Letto il: {wp_data.get('retrieved_at_utc')} (UTC)"
        )
        st.markdown(f"[Apri il file sorgente pubblico]({wp_data.get('source_url')})")
        if wp_matches:
            st.markdown("**Calendario e risultati finali**")
            wp_visible_matches = [
                {key: row.get(key) for key in ("Data", "Ora", "Turno", "Casa", "Trasferta", "Risultato finale")}
                for row in wp_matches
            ]
            st.dataframe(pd.DataFrame(wp_visible_matches), width="stretch", hide_index=True)
        if wp_standings:
            st.markdown("**Classifica calcolata dai risultati finali presenti nella fonte**")
            st.dataframe(pd.DataFrame(wp_standings), width="stretch", hide_index=True)
        else:
            st.info("La fonte non contiene ancora risultati finali sufficienti per calcolare una classifica.")
    elif wp_saved.get("selected") == wp_open_comp and wp_saved.get("error"):
        st.warning(f"Fonte web non disponibile: {wp_saved['error']}")


st.markdown(
    """
    <div style="display:flex;flex-wrap:wrap;gap:12px;align-items:center;justify-content:space-between;"
         class="qr-box">
        <div>
            <div style="font-weight:850;color:#10243d;font-size:1rem;">🟢 Accesso gratuito a WINPULSE</div>
            <div style="color:#52657d;font-size:.9rem;margin-top:4px;">
                Puoi consultare le funzionalità disponibili senza registrarti a siti esterni.
                WINPULSE è pensata per restare gratuita per tutti: nessun abbonamento,
                nessuna funzione a pagamento e nessuna registrazione esterna obbligatoria.
            </div>
        </div>
        <div style="font-size:.76rem;font-weight:800;color:#365314;background:#ecfccb;
                    border:1px solid #bef264;padding:6px 11px;border-radius:999px;">
            NESSUN OBBLIGO DI REGISTRAZIONE
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div style="background:linear-gradient(120deg,#fff7e6,#fffdf7);
                border:1px solid #f3d49a;border-left:5px solid #d99a22;
                border-radius:15px;padding:15px 18px;margin:12px 0 16px 0;">
        <div style="font-size:1.02rem;font-weight:850;color:#754b08;margin-bottom:6px;">
            ⚠️ Gioca con consapevolezza
        </div>
        <div style="color:#604d2c;font-size:.9rem;line-height:1.55;">
            I pronostici e le indicazioni di WINPULSE sono elaborati sulla base di dati,
            statistiche e tendenze disponibili. Sono valutazioni probabilistiche e non
            previsioni certe: una partita può avere sviluppi imprevedibili e i dati
            potrebbero essere incompleti o non aggiornati. Nessun pronostico garantisce
            un risultato o una vincita. Le scommesse comportano sempre il rischio di
            perdere il denaro giocato. Gioca solo se maggiorenne, con moderazione e
            senza puntare somme che non puoi permetterti di perdere.
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# La navigazione principale è nel menu laterale sinistro.
st.markdown("### 🏟️ WINPULSE · Centro sportivo")
st.caption("Apri una categoria dal menu a sinistra e seleziona il campionato da analizzare.")

st.markdown('<div class="qr-box"><div class="qr-box-title">🎛️ Partita & Mercato</div>', unsafe_allow_html=True)
c1, c2 = st.columns([2.0, 2.4])

if not sel_comp:
    st.info("Apri «Classifiche» o «Campionati» nel menu a sinistra e seleziona una competizione.")
    st.stop()

sync_tick_val = int(st.session_state.get("qr_sync_tick", 0))
_, t_country, t_league, default_slug, odds_key = next(x for x in COMPETITIONS if x[0] == sel_comp)
lg_info = resolve_league(
    t_country, t_league, default_slug, SPORTAPI_KEY, HIGHLIGHTLY_API_KEY, RAPIDAPI_KEY, 0, skip_sportapi=skip_sa
)
skip_sa = _is_sportapi_unauthorized_blocked()
lg_id = lg_info.get("id")
lg_slug = str(lg_info.get("slug") or default_slug)
lg_season = int(lg_info.get("season") or cur_yr_init)
lg_season_label = str(lg_info.get("season_label") or cur_lbl_init)
lg_season_start_iso = str(lg_info.get("season_start_iso") or cur_start_init)

odds_events = load_odds_api(odds_key, ODDS_API_KEY, 0)
all_matches = load_matches_merged(
    lg_id,
    lg_info.get("name") or t_league,
    lg_slug,
    lg_season,
    lg_season_label,
    lg_season_start_iso,
    odds_events,
    SPORTAPI_KEY,
    HIGHLIGHTLY_API_KEY,
    RAPIDAPI_KEY,
    0,
    skip_sportapi=skip_sa,
    football_charts_key=FOOTBALL_CHARTS_API_KEY,
    football_charts_code=football_charts_league_code(t_country, t_league),
    api_football_key=API_FOOTBALL_KEY,
    api_country=t_country,
    api_ninjas_key=API_NINJAS_KEY,
    api_ninjas_league=API_NINJAS_LEAGUES.get(sel_comp, ""),
)
skip_sa = _is_sportapi_unauthorized_blocked()

played_matches_all = [
    m for m in all_matches
    if parse_score_tuple(get_m_score(m)) is not None and is_in_current_season(get_m_date(m), lg_season_start_iso)
]
played_matches_all.sort(key=lambda x: get_m_date(x) or "0000-00-00", reverse=True)
played_fb_json = json.dumps(played_matches_all[:250], default=str)

teams_pairs_all: List[List[str]] = []
for m in all_matches:
    hn_m, hid_m = get_side_info(m, "home")
    an_m, aid_m = get_side_info(m, "away")
    if hn_m:
        teams_pairs_all.append([hn_m, hid_m])
    if an_m:
        teams_pairs_all.append([an_m, aid_m])

try:
    loaded_rows, loaded_season_lbl, loaded_source = load_standings_sportapi(
        lg_id,
        lg_slug,
        lg_season,
        season_label=lg_season_label,
        sportapi_key=SPORTAPI_KEY,
        hl_api_key=HIGHLIGHTLY_API_KEY,
        rapid_key=RAPIDAPI_KEY,
        fallback_matches_json=played_fb_json,
        fallback_teams_json=json.dumps(teams_pairs_all[:100], default=str),
        sync_tick=0,
        skip_sportapi=skip_sa,
        api_football_key=API_FOOTBALL_KEY,
        api_country=t_country,
        api_league_name=t_league,
        football_charts_key=FOOTBALL_CHARTS_API_KEY,
        football_charts_code=football_charts_league_code(t_country, t_league),
        api_ninjas_key=API_NINJAS_KEY,
        api_ninjas_league=API_NINJAS_LEAGUES.get(sel_comp, ""),
    )
    if isinstance(loaded_rows, list):
        standings_rows = loaded_rows
    standings_season = str(loaded_season_lbl or lg_season_label)
    standings_source = str(loaded_source or "Non disponibile")
except Exception:
    standings_rows = []
    standings_source = "Non disponibile"

skip_sa = _is_sportapi_unauthorized_blocked()

custom_stand_key = f"qr_custom_standings_{sel_comp}_{lg_season}"
try:
    saved_custom = st.session_state.get(custom_stand_key)
    if isinstance(saved_custom, list) and saved_custom:
        standings_rows = saved_custom
        standings_source = f"Classifica Aggiornata Volta per Volta ({standings_season})"
except Exception:
    pass

if not isinstance(standings_rows, list):
    standings_rows = []

today_iso = datetime.now(ROME_TZ).date().isoformat()
upcoming = sorted(
    [m for m in all_matches if (get_m_date(m) or "9999-12-31") >= today_iso],
    key=lambda x: get_m_date(x) or "9999-12-31",
)
pool = upcoming if upcoming else sorted(all_matches, key=lambda x: get_m_date(x) or "9999-12-31")

if not pool:
    st.warning("Nessuna partita disponibile per questo campionato.")
    st.stop()

m_map = {
    f"{get_m_date(m) or 'N/D'} · {get_side_info(m, 'home')[0]} vs {get_side_info(m, 'away')[0]}": (
        get_side_info(m, "home")[0],
        get_side_info(m, "home")[1],
        get_side_info(m, "away")[0],
        get_side_info(m, "away")[1],
        get_m_date(m),
    )
    for m in pool[:35]
    if get_side_info(m, "home")[0] and get_side_info(m, "away")[0]
}

with c1:
    chosen_key = st.selectbox("Partita in programma", options=list(m_map.keys()), index=None, placeholder="Seleziona una partita…", key="sb_match")

with c2:
    selected_menu_item = st.selectbox("Mercato da analizzare", options=ALL_MENU_ITEMS, index=None, placeholder="Seleziona un mercato…", format_func=market_menu_label, key="sb_menu_item")

st.markdown("</div>", unsafe_allow_html=True)




if not chosen_key:
    st.info("Non hai ancora scelto una partita. I moduli sono comunque disponibili: per le analisi legate a un evento viene usata temporaneamente la prima partita disponibile. Il menu resta vuoto finché non fai la tua scelta.")
    chosen_key = next(iter(m_map), None)
if not selected_menu_item:
    st.info("Non hai ancora scelto un mercato. Per mostrare il modulo pronostico viene usato temporaneamente «Esito Finale 1X2»; il menu resta vuoto finché non fai la tua scelta.")
    selected_menu_item = "Esito Finale 1X2"

if not chosen_key:
    st.warning("Non ci sono partite disponibili per questo campionato. Puoi comunque consultare le sezioni che non richiedono una partita.")
    st.stop()

hn, hid, an, aid, m_date = m_map[chosen_key]
selected_match_data = next(
    (m for m in pool if f"{get_m_date(m) or 'N/D'} · {get_side_info(m, 'home')[0]} vs {get_side_info(m, 'away')[0]}" == chosen_key and m.get("_api_football_fixture_id")),
    next((m for m in pool if f"{get_m_date(m) or 'N/D'} · {get_side_info(m, 'home')[0]} vs {get_side_info(m, 'away')[0]}" == chosen_key), {}),
)
selected_fixture_id = int(to_num(selected_match_data.get("_api_football_fixture_id"))) if selected_match_data else 0

# Scheda evento in evidenza: riepilogo visuale, senza simulare stati live non verificati.
st.markdown(
    f"""
    <div class="wp-match-hero">
        <div class="wp-match-kicker">⚽ {"EVENTO SELEZIONATO" if st.session_state.get("sb_match") else "ANTEPRIMA · SELEZIONA UNA PARTITA"} · {lg_info.get("name") or t_league}</div>
        <div class="wp-match-teams">
            <div class="wp-match-team"><span class="wp-team-side" style="color:#d5e4f2!important;-webkit-text-fill-color:#d5e4f2!important">CASA</span><strong style="color:#ffffff!important;-webkit-text-fill-color:#ffffff!important;text-shadow:0 1px 2px #06182c">{hn}</strong></div>
            <div class="wp-match-versus">VS</div>
            <div class="wp-match-team wp-match-away"><span class="wp-team-side" style="color:#d5e4f2!important;-webkit-text-fill-color:#d5e4f2!important">TRASFERTA</span><strong style="color:#ffffff!important;-webkit-text-fill-color:#ffffff!important;text-shadow:0 1px 2px #06182c">{an}</strong></div>
        </div>
        <div class="wp-match-meta">📅 {m_date or "Data non disponibile"} <span>·</span> 🎯 {market_menu_label(selected_menu_item)}</div>
    </div>
    """,
    unsafe_allow_html=True,
)

h_prev, h_logs, h_squad, h_venue = get_team_full_sportapi_data(
    hid, hn, lg_id, lg_info.get("name") or t_league, lg_season, lg_season_start_iso,
    SPORTAPI_KEY, HIGHLIGHTLY_API_KEY, RAPIDAPI_KEY, fallback_matches_json=played_fb_json, sync_tick=0, skip_sportapi=skip_sa,
    api_football_key=API_FOOTBALL_KEY, api_country=t_country,
    api_football_team_id=int(to_num(next((r.get("team_id") for r in standings_rows if isinstance(r, dict) and team_matches_filter(r.get("Squadra") or "", str(r.get("team_id") or ""), hn, hid) and str(r.get("team_id") or "").isdigit()), 0))),
)
a_prev, a_logs, a_squad, a_venue = get_team_full_sportapi_data(
    aid, an, lg_id, lg_info.get("name") or t_league, lg_season, lg_season_start_iso,
    SPORTAPI_KEY, HIGHLIGHTLY_API_KEY, RAPIDAPI_KEY, fallback_matches_json=played_fb_json, sync_tick=0, skip_sportapi=skip_sa,
    api_football_key=API_FOOTBALL_KEY, api_country=t_country,
    api_football_team_id=int(to_num(next((r.get("team_id") for r in standings_rows if isinstance(r, dict) and team_matches_filter(r.get("Squadra") or "", str(r.get("team_id") or ""), an, aid) and str(r.get("team_id") or "").isdigit()), 0))),
)

# BigBallsData: fonte aggiuntiva per statistiche individuali. Accettiamo solo
# righe della stagione corrente; dati di annate precedenti non vengono riciclati.
bbs_home_status = "Non configurato"
bbs_away_status = "Non configurato"
if BIGBALLSDATA_API_KEY:
    # Carica i dati giocatore per tutte le sezioni che li usano (IA, analisi, archivio),
    # non soltanto quando il modulo Giocatori è già selezionato.

    bbs_home_rows, bbs_home_status = cached_bigballsdata_team_players(hn, BIGBALLSDATA_API_KEY, int(lg_season))
    bbs_away_rows, bbs_away_status = cached_bigballsdata_team_players(an, BIGBALLSDATA_API_KEY, int(lg_season))
    if bbs_home_rows:
        h_squad = bbs_home_rows
    if bbs_away_rows:
        a_squad = bbs_away_rows

# Quote: usiamo l'endpoint gratuito API-Football già configurato.
if selected_fixture_id and API_FOOTBALL_KEY:
    api_odds_rows = api_football_fixture_odds(selected_fixture_id, API_FOOTBALL_KEY, 0)
    if api_odds_rows:
        sisal_rows = [row for row in api_odds_rows if "sisal" in norm_text(row.get("Bookmaker", ""))]
        if sisal_rows:
            st.markdown("**💶 Quote Sisal — fonte API-Football**")
            st.dataframe(pd.DataFrame(sisal_rows), width="stretch", hide_index=True)
        else:
            st.markdown("**💶 Quote disponibili dai bookmaker restituiti da API-Football**")
            st.dataframe(pd.DataFrame(api_odds_rows), width="stretch", hide_index=True)
            st.caption("Sisal non compare tra i bookmaker restituiti per questa partita. Nessuna quota Sisal viene simulata.")
    else:
        st.caption("Quote non restituite da API-Football per questa partita: copertura e disponibilità dipendono dal campionato e dall'evento.")
else:
    st.caption("Quote non disponibili: serve l'ID ufficiale della partita e la chiave API-Football già configurata.")

# Statistiche match reali: vengono richieste solo quando il fixture ID ufficiale è disponibile.
if selected_fixture_id and API_FOOTBALL_KEY:
    try:
        selected_fixture_stats = api_football_fixture_stats(selected_fixture_id, API_FOOTBALL_KEY, 0)
    except Exception as exc:
        selected_fixture_stats = []
        _record_diag(f"API-Football statistiche partita {selected_fixture_id}: {exc}")
    if selected_fixture_stats:
        st.markdown("**📊 Statistiche ufficiali della partita selezionata**")
        st.dataframe(pd.DataFrame(selected_fixture_stats), width="stretch", hide_index=True)
    else:
        st.caption("Statistiche della partita non disponibili per questo evento o non incluse nella copertura API.")
else:
    st.caption("Tiri in porta e statistiche della singola partita: disponibili quando la fonte fornisce un ID fixture ufficiale e la copertura API li include.")

safe_standings: List[Dict[str, Any]] = standings_rows if isinstance(standings_rows, list) else []
h_stand = next((r for r in safe_standings if isinstance(r, dict) and team_matches_filter(r.get("Squadra") or "", str(r.get("team_id") or ""), hn, hid)), {})
a_stand = next((r for r in safe_standings if isinstance(r, dict) and team_matches_filter(r.get("Squadra") or "", str(r.get("team_id") or ""), an, aid)), {})

# Shortlist automatica: massimo quattro selezioni, solo se i dati stagionali sono sufficienti.
shortlist_inputs: List[Dict[str, Any]] = []
for fixture in upcoming[:60]:
    fhn, fhid = get_side_info(fixture, "home")
    fan, faid = get_side_info(fixture, "away")
    fhs = next((r for r in safe_standings if isinstance(r, dict) and team_matches_filter(r.get("Squadra") or "", str(r.get("team_id") or ""), fhn, fhid)), {})
    fas = next((r for r in safe_standings if isinstance(r, dict) and team_matches_filter(r.get("Squadra") or "", str(r.get("team_id") or ""), fan, faid)), {})
    if fhs and fas:
        shortlist_inputs.append({"home_name": fhn, "away_name": fan, "home_stats": fhs, "away_stats": fas})
top_recommendations = shortlist_matches(shortlist_inputs, min_probability=65.0, limit=4)

# Motore WINPULSE: forma recente + rendimento casa/trasferta + confronto quote reali.
model_matches = []
for _match in played_matches_all:
    _score = parse_score_tuple(get_m_score(_match))
    if not _score:
        continue
    _home_name, _ = get_side_info(_match, "home")
    _away_name, _ = get_side_info(_match, "away")
    if _home_name and _away_name:
        model_matches.append({
            "date": get_m_date(_match) or "",
            "home": _home_name, "away": _away_name,
            "home_goals": _score[0], "away_goals": _score[1],
        })
advanced_model = estimate_match_intelligence(hn, an, h_stand, a_stand, model_matches)

# Gli indisponibili vengono letti solo se il provider restituisce ID fixture e dati.
verified_injuries = []
injury_source_status = "Non verificabili: ID partita o copertura provider mancanti."
if selected_fixture_id and API_FOOTBALL_KEY:
    try:
        _injury_payload = api_football_get("injuries", json.dumps({"fixture": selected_fixture_id}), API_FOOTBALL_KEY)
        for _injury in _injury_payload.get("response") or []:
            _inj_player = _injury.get("player") or {}
            _inj_team = _injury.get("team") or {}
            verified_injuries.append({
                "Squadra": _inj_team.get("name") or "N/D",
                "Giocatore": _inj_player.get("name") or "N/D",
                "Tipo": _inj_player.get("type") or "N/D",
                "Motivo": _inj_player.get("reason") or "N/D",
            })
        injury_source_status = f"API-Football: {len(verified_injuries)} indisponibilità restituite."
    except Exception as _injury_error:
        injury_source_status = f"Indisponibili non disponibili dal provider: {str(_injury_error)[:140]}."

matched_odds_event = next((
    _event for _event in (odds_events or [])
    if norm_text(_event.get("home_team")) == norm_text(hn)
    and norm_text(_event.get("away_team")) == norm_text(an)
), None)
value_candidates = compare_bookmaker_prices(advanced_model, matched_odds_event)
most_likely_market = None
best_value_market = next((row for row in value_candidates if int(row.get("Campione") or 0) >= 5 and float(row.get("Valore atteso teorico %") or -999) > 0), None)
if advanced_model.get("available"):
    _market_probs = advanced_model.get("markets") or {}
    most_likely_market = max(_market_probs.items(), key=lambda item: item[1]) if _market_probs else None

with st.container(border=True):
    st.markdown("### 🧠 WINPULSE · Motore del miglior pronostico")
    st.caption("Il modello combina forma recente, rendimento casa/trasferta e medie stagionali. Le quote vengono confrontate soltanto se il bookmaker le restituisce davvero.")
    if not advanced_model.get("available"):
        st.warning(advanced_model.get("reason") or "Dati insufficienti: nessun pronostico prodotto.")
    else:
        _mc1, _mc2, _mc3 = st.columns(3)
        _mc1.metric("Gol attesi casa", f"{advanced_model['lambda_home']:.2f}")
        _mc2.metric("Gol attesi ospite", f"{advanced_model['lambda_away']:.2f}")
        _mc3.metric("Affidabilità campione", advanced_model["reliability"])
        _mp1, _mp2 = st.columns(2)
        if most_likely_market:
            _mp1.metric("Esito più probabile del modello", f"{most_likely_market[0]} · {most_likely_market[1]:.1f}%")
            _mp2.metric("Quota equa teorica", f"{100 / most_likely_market[1]:.2f}" if most_likely_market[1] > 0 else "N/D")
        _hp, _ap = advanced_model["home_profile"], advanced_model["away_profile"]
        st.caption(
            f"{hn}: forma { _hp.get('form') } · ultime { _hp.get('all_count') } partite · "
            f"gol medi recenti {(_hp.get('recent_gf') if _hp.get('recent_gf') is not None else 'N/D')} fatti / "
            f"{(_hp.get('recent_ga') if _hp.get('recent_ga') is not None else 'N/D')} subiti. "
            f"{an}: forma { _ap.get('form') } · ultime { _ap.get('all_count') } partite · "
            f"gol medi recenti {(_ap.get('recent_gf') if _ap.get('recent_gf') is not None else 'N/D')} fatti / "
            f"{(_ap.get('recent_ga') if _ap.get('recent_ga') is not None else 'N/D')} subiti."
        )
        if best_value_market:
            st.success(
                f"MIGLIOR VALORE RILEVATO: {best_value_market['Selezione']} · "
                f"{best_value_market['Quota bookmaker']:.2f} ({best_value_market['Bookmaker']}) · "
                f"valore atteso teorico {best_value_market['Valore atteso teorico %']:+.1f}%."
            )
        elif value_candidates:
            st.info("Le quote sono state confrontate, ma nessuna selezione mostra valore atteso positivo secondo il modello.")
        else:
            st.info("Quote bookmaker non disponibili o non abbinate alla partita: il modello mostra la probabilità e la quota equa, ma non inventa un valore di mercato.")
        if value_candidates:
            st.markdown("**Confronto mercati disponibili**")
            st.dataframe(pd.DataFrame(value_candidates), width="stretch", hide_index=True)
        st.markdown("**Probabilità stimate per i mercati supportati**")
        st.dataframe(pd.DataFrame([
            {"Mercato": key, "Probabilità modello %": value, "Quota equa": round(100 / value, 2) if value > 0 else None}
            for key, value in sorted(advanced_model["markets"].items(), key=lambda item: item[1], reverse=True)
        ]), width="stretch", hide_index=True)
        st.markdown("**🏥 Indisponibili verificati**")
        st.caption(injury_source_status)
        if verified_injuries:
            st.dataframe(pd.DataFrame(verified_injuries), width="stretch", hide_index=True)
        st.caption("Gli indisponibili sono mostrati solo quando restituiti dal provider; il modello non applica penalità automatiche non validate. Tiri, corner, cartellini e props giocatore richiedono dati specifici.")
        with st.expander("Come viene calcolato il pronostico"):
            st.write(advanced_model["method"])
            st.write(f"Campione recente minimo tra le squadre: {advanced_model['sample_matches']} · {advanced_model['reliability']}.")
            for _limitation in advanced_model["limitations"]:
                st.write(f"• {_limitation}")


# ==============================================================================
# RISULTATO PRONOSTICO IA PER L'EVENTO SELEZIONATO NEL MENÙ A TENDINA
# ==============================================================================
pick_info = compute_season_market_pick(
    selected_menu_item, hn, an, h_prev, a_prev, h_logs, a_logs, h_squad, a_squad, h_stand, a_stand
)

st.markdown('<div class="qr-box"><div class="qr-box-title">🏅 Le migliori selezioni statistiche disponibili</div>', unsafe_allow_html=True)
st.caption("Massimo 4 partite distinte. Soglia minima 65% stimata dal modello Poisson; se i dati non bastano, la lista resta vuota. Non è una garanzia di esito.")
if top_recommendations:
    st.dataframe(pd.DataFrame(top_recommendations), width="stretch", hide_index=True)
else:
    st.info("Nessuna selezione supera la soglia con dati sufficienti. Meglio non forzare pronostici.")
st.markdown("</div>", unsafe_allow_html=True)

st.markdown('<div class="qr-box"><div class="qr-box-title">🎯 Pronostico IA per Evento Selezionato (Riferimento Classifica & Campionato)</div>', unsafe_allow_html=True)
pm1, pm2, pm3 = st.columns([2.2, 1.0, 1.0])
prob_display = f"{pick_info['Probabilità IA %']:.1f}%" if pick_info.get("Supportato") else "N/D"
odds_display = f"{pick_info['Quota Indicativa']:.2f}" if pick_info.get("Supportato") else "N/D"
pm1.metric("Scelta modello — " + selected_menu_item, pick_info["Pronostico IA"])
pm2.metric("Probabilità stimata", prob_display)
pm3.metric("Quota equa teorica", odds_display)

if pick_info.get("Supportato"):
    st.success(pick_info.get("Motivazione") or "Stima disponibile.")
else:
    st.warning(pick_info.get("Motivazione") or "Pronostico non disponibile: dati insufficienti.")

st.markdown(
    f"""
    <div class="qr-pick-card">
        <strong>Pronostico:</strong> {pick_info["Pronostico IA"]} — <strong>{prob_display}</strong> (Quota equa teorica: <strong>{odds_display}</strong>)<br>
        <strong>Modello e dati ({standings_source}):</strong> {pick_info["Riferimento Stagionale"]}<br>
        <strong>Giocatori disponibili:</strong> {hn} ({len(h_squad)} in rosa / {len(h_logs)} log match) · {an} ({len(a_squad)} in rosa / {len(a_logs)} log match)
        <br><strong>BigBallsData:</strong> {"chiave configurata" if BIGBALLSDATA_API_KEY else "chiave assente nei Secrets Streamlit"}
        <br><strong>Risposta fonte giocatori:</strong> {bbs_home_status} · {bbs_away_status}
    </div>
    """,
    unsafe_allow_html=True,
)

b_col1, b_col2 = st.columns([1.4, 1.4])
with b_col1:
    deep_ai_clicked = st.button("🧠 Approfondisci con IA su Questo Evento", key="btn_deep_ai")
with b_col2:
    refresh_cache_clicked = st.button("🔄 Aggiorna Classifica & Dati (Volta per Volta)", key="btn_refresh_api")

if refresh_cache_clicked:
    st.cache_data.clear()
    st.session_state["qr_sportapi_401_blocked"] = False
    st.session_state["qr_diag_logs"] = []
    st.session_state["qr_sync_tick"] = int(st.session_state.get("qr_sync_tick", 0)) + 1
    st.session_state["qr_update_step_count"] = int(st.session_state.get("qr_update_step_count", 0)) + 1
    st.session_state["qr_last_update_ts"] = datetime.now(ROME_TZ).strftime("%d/%m/%Y · %H:%M:%S")
    st.rerun()

if deep_ai_clicked:
    prompt = (
        f"Campionato: {lg_info.get('name')} (Stagione corrente {standings_season}, filtro dal {lg_season_start_iso}). Partita: {hn} vs {an} ({m_date}).\n"
        f"Evento selezionato: {selected_menu_item}\n"
        f"Pronostico calcolato: {pick_info['Pronostico IA']} | Probabilità: {prob_display} | Quota equa teorica: {odds_display}\n"
        f"Classifica/Rendimento {hn}: {h_stand if h_stand else 'N/D'} | Ultimi match stagione: {h_prev[:5]}\n"
        f"Classifica/Rendimento {an}: {a_stand if a_stand else 'N/D'} | Ultimi match stagione: {a_prev[:5]}\n"
        f"Giocatori {hn}: {h_squad[:12]}\n"
        f"Giocatori {an}: {a_squad[:12]}\n"
        "Spiega in modo preciso perché l'IA sceglie questo pronostico e questa percentuale sulla base della classifica aggiornata e di tutto ciò che le squadre hanno fatto nella stagione corrente."
    )
    with st.spinner("Analisi IA in corso..."):
        ai_detail = ask_groq_on_selected_event(prompt, GROQ_API_KEY)
    st.markdown(ai_detail)
st.markdown("</div>", unsafe_allow_html=True)

# La sezione attiva viene impostata dal menu laterale a categorie espandibili.
selected_section = st.session_state.get("sb_stat_section", "Classifica Aggiornata")
st.markdown(
    f'<div class="qr-status-pill">● DATI · Ultimo aggiornamento: {st.session_state["qr_last_update_ts"]} · Sync #{st.session_state["qr_update_step_count"]} · Fonte classifica: {standings_source}</div>',
    unsafe_allow_html=True,
)
st.caption(
    f"Diagnostica: lega `{lg_info.get('name')}` (ID `{lg_id or 'N/D'}`) · stagione `{standings_season}` (dal `{lg_season_start_iso}`) · match stagione `{len(all_matches)}` · match conclusi stagione `{len(played_matches_all)}`."
)


if selected_section == "WINPULSE · Archivio Giocatori & Mercati":
    st.subheader("🧠 WINPULSE · Archivio giocatori e mercati")
    st.caption("Statistiche storiche individuali e di squadra. Medie e frequenze non sono quote bookmaker e non garantiscono esiti.")
    @st.cache_data(ttl=10800, show_spinner=False)
    def _wp_11footy_release():
        return elevenfooty_latest_release()
    @st.cache_data(ttl=10800, show_spinner=False)
    def _wp_11footy_players(competition_name: str, release_tag: str):
        return elevenfooty_player_rows(competition_name, _wp_11footy_release(), lookback=10)
    @st.cache_data(ttl=10800, show_spinner=False)
    def _wp_11footy_teams(competition_name: str, release_tag: str):
        return elevenfooty_team_rows(competition_name, _wp_11footy_release())
    @st.cache_data(ttl=10800, show_spinner=False)
    def _wp_11footy_history(competition_name: str, release_tag: str):
        if elevenfooty_player_history is None:
            return []
        return elevenfooty_player_history(competition_name, _wp_11footy_release())
    try:
        release_info = _wp_11footy_release()
        age_days = float(release_info.get("age_days") or 0)
        st.write(f"Fonte: 11footy · release {release_info.get('tag')} · pubblicata {str(release_info.get('published_at'))[:10]} · età {age_days:.1f} giorni.")
        st.markdown(f"[Apri fonte e licenza del dataset]({release_info.get('html_url')})")
        if not release_info.get("fresh"):
            st.warning("Dataset più vecchio di 8 giorni: consultabile come storico, ma non usato per pronostici attuali.")
        else:
            st.success("Release recente. Le proposte restano limitate ai mercati con dati sufficienti.")
        st.caption("WINPULSE ricontrolla automaticamente la fonte ogni 3 ore e ricarica i dati quando esce una nuova release. La fonte pubblica i nuovi dati dopo i turni: il controllo non può anticipare il gestore.")
        if elevenfooty_player_history is None:
            st.warning("Lo storico dettagliato dei giocatori non è disponibile in questa versione della fonte; le altre sezioni restano operative.")
        selected_data_competitions = st.multiselect("Competizioni incluse nell'archivio", options=list(ELEVENFOOTY_COMPETITIONS.keys()), default=list(ELEVENFOOTY_COMPETITIONS.keys()), key="wp_11footy_competitions")
        load_signature = (release_info.get("tag"), tuple(selected_data_competitions))
        if selected_data_competitions and st.session_state.get("wp_11footy_load_signature") != load_signature:
            player_data, team_data, errors = {}, {}, []
            with st.spinner("WINPULSE sta aggiornando automaticamente l'archivio di campionati e coppe selezionati… la prima lettura può richiedere qualche minuto."):
                progress = st.progress(0, text="Preparazione archivio…")
                for index, competition_name in enumerate(selected_data_competitions):
                    try:
                        player_data[competition_name] = _wp_11footy_players(competition_name, release_info["tag"])
                        team_data[competition_name] = _wp_11footy_teams(competition_name, release_info["tag"])
                        raw_player_history = _wp_11footy_history(competition_name, release_info["tag"])
                        archived_players = save_player_match_rows(competition_name, raw_player_history)
                        archived_teams = save_team_match_rows(competition_name, team_data[competition_name])
                        _record_diag(f"Archivio {competition_name}: {archived_players} righe giocatore e {archived_teams} righe squadra salvate.")
                    except Exception as exc:
                        errors.append(f"{competition_name}: {exc}")
                    progress.progress((index + 1) / len(selected_data_competitions), text=f"Archivio: {competition_name}")
                progress.empty()
            st.session_state["wp_11footy_player_data"] = player_data
            st.session_state["wp_11footy_team_data"] = team_data
            st.session_state["wp_11footy_data_errors"] = errors
            st.session_state["wp_11footy_load_signature"] = load_signature
        player_data = st.session_state.get("wp_11footy_player_data") or {}
        team_data = st.session_state.get("wp_11footy_team_data") or {}
        for error in st.session_state.get("wp_11footy_data_errors") or []:
            st.warning(error)
        if player_data:
            comp_filter = st.selectbox("Competizione da visualizzare", options=list(player_data.keys()), key="wp_11footy_view_comp")
            player_rows = player_data.get(comp_filter) or []
            if player_rows:
                st.markdown("Statistiche individuali · ultime 10 presenze disponibili")
                st.dataframe(pd.DataFrame(player_rows).drop(columns=["player_id"], errors="ignore"), width="stretch", hide_index=True)
                st.caption("Frequenza empirica smussata Beta(1,1); campione visibile. Non è una probabilità calibrata e non conferma la titolarità.")
                history_players = sorted({
                    (str(row.get("player_id") or ""), str(row.get("Giocatore") or ""))
                    for row in player_rows if row.get("player_id") and row.get("Giocatore")
                }, key=lambda item: item[1].casefold())
                if history_players:
                    history_choice = st.selectbox(
                        "Apri lo storico delle singole presenze",
                        options=history_players,
                        format_func=lambda item: item[1],
                        key=f"wp_archive_history_{comp_filter}",
                    )
                    saved_history = winpulse_player_history(comp_filter, history_choice[0], 20)
                    if saved_history:
                        history_frame = pd.DataFrame(saved_history).drop(
                            columns=["match_id", "player_id", "competition"], errors="ignore"
                        )
                        st.dataframe(history_frame, width="stretch", hide_index=True)
                    else:
                        st.info("Lo storico individuale verrà popolato quando la fonte renderà disponibili le singole prestazioni e l'archivio riuscirà a salvarle.")
                if release_info.get("fresh"):
                    eligible = [r for r in player_rows if int(r.get("Campione") or 0) >= 5]
                    if eligible:
                        selected_idx = st.selectbox("Selezione giocatore", options=list(range(len(eligible))), format_func=lambda i: f"{eligible[i]['Giocatore']} · {eligible[i]['Mercato']} Over {eligible[i]['Linea']} · {eligible[i]['Probabilità empirica %']:.1f}%", key="wp_11footy_prop_pick")
                        prop = eligible[int(selected_idx)]
                        pc1, pc2 = st.columns(2)
                        pc1.metric("Probabilità empirica", f"{prop['Probabilità empirica %']:.1f}%")
                        pc2.metric("Quota equa teorica", f"{100 / prop['Probabilità empirica %']:.2f}" if prop["Probabilità empirica %"] > 0 else "N/D")
                        st.caption(f"Media: {prop['Media ultime partite']} · superata {prop['Superata']}/{prop['Campione']} · minuti medi: {prop['Minuti medi']}.")
                        odds = st.number_input("Quota bookmaker (inseriscila dalla tua schermata)", min_value=1.01, max_value=1000.0, value=1.50, step=0.01, key="wp_11footy_prop_odds")
                        if st.button("➕ Aggiungi alla schedina multi-mercato", key="wp_11footy_add_prop", use_container_width=True):
                            legs = st.session_state.get("wp_multi_market_legs") or []
                            legs.append({"Evento": f"{prop['Squadra']} · {prop['Giocatore']}", "Mercato": f"{prop['Mercato']} Over {prop['Linea']}", "Quota": float(odds), "Probabilità modello %": float(prop["Probabilità empirica %"]), "Campione": int(prop["Campione"]), "Motivazione": f"Media {prop['Media ultime partite']}; superata {prop['Superata']}/{prop['Campione']} nelle ultime presenze.", "Fonte": "11footy"})
                            st.session_state["wp_multi_market_legs"] = legs
                            st.success("Selezione aggiunta.")
                else:
                    st.info("Dataset storico non aggiornato: il generatore non propone selezioni attuali.")
            else:
                st.info("Nessuna statistica individuale disponibile per questa competizione.")
            team_rows = team_data.get(comp_filter) or []
            if team_rows:
                st.markdown("Storico risultati e statistiche squadre")
                st.dataframe(pd.DataFrame(team_rows), width="stretch", hide_index=True)
            saved_counts = winpulse_archive_counts(comp_filter)
            st.caption(
                f"Archivio locale {comp_filter}: {saved_counts['player_match_rows']} prestazioni individuali · "
                f"{saved_counts['team_match_rows']} partite squadra."
            )
            st.warning(
                "L'archivio SQLite è salvato sul disco dell'istanza. Per conservarlo anche dopo riavvii o redeploy "
                "Streamlit Cloud serve collegare un volume/database persistente: senza quello resta una cache locale."
            )
        else:
            st.info("Seleziona le competizioni: WINPULSE carica automaticamente i relativi archivi.")
        legs = st.session_state.get("wp_multi_market_legs") or []
        st.markdown("### 🧾 Schedina multi-mercato")
        if legs:
            st.dataframe(pd.DataFrame(legs), width="stretch", hide_index=True)
            stake = st.number_input("Puntata simulata (€)", min_value=1.0, max_value=1000.0, value=10.0, step=1.0, key="wp_multi_market_stake")
            total_odds, total_probability = 1.0, 1.0
            for leg in legs:
                total_odds *= float(leg["Quota"])
                total_probability *= float(leg["Probabilità modello %"]) / 100
            x1, x2, x3 = st.columns(3)
            x1.metric("Quota totale", f"{total_odds:.2f}")
            x2.metric("Vincita lorda potenziale", f"€ {stake * total_odds:.2f}")
            x3.metric("Probabilità indicativa", f"{total_probability * 100:.2f}%")
            st.caption(f"Profitto netto potenziale: € {stake * total_odds - stake:.2f}. Il prodotto delle probabilità presuppone indipendenza e può essere errato per eventi correlati.")
            if st.button("🗑️ Svuota schedina multi-mercato", key="wp_multi_market_clear"):
                st.session_state["wp_multi_market_legs"] = []
                st.rerun()
        else:
            st.info("La schedina è vuota. Aggiungi una selezione quando il dataset è aggiornato.")
    except Exception as exc:
        st.error(f"Archivio statistico non disponibile: {exc}")



elif selected_section == "WINPULSE · Fonti dati gratuite":
    st.subheader("🌐 WINPULSE · Centro fonti dati gratuite")
    st.caption("Fonti pubbliche selezionate, controlli di copertura e dati pre-partita. Nessun servizio a pagamento. Nessun punteggio live.")
    st.info("La raccolta automatica usa fonti che pubblicano file o endpoint accessibili. Le pagine con accesso automatizzato non autorizzato non vengono aggirate. Ogni dato mancante resta N/D e ogni fonte conserva la propria data e licenza.")

    st.markdown("### 📡 Dati 2026/27 · Open Matchday")
    st.write("CSV pubblici aggiornati quotidianamente dal progetto sorgente. La copertura delle statistiche varia molto tra competizioni: il pannello mostra quante partite concluse hanno almeno una statistica disponibile.")
    selected_free_competitions = st.multiselect(
        "Competizioni da leggere",
        options=list(FREE_DATA_COMPETITIONS.keys()),
        default=list(FREE_DATA_COMPETITIONS.keys()),
        key="wp_free_data_competitions",
    )

    @st.cache_data(ttl=10800, show_spinner=False)
    def _wp_free_bundle_cached(competition_name: str):
        bundle = fetch_free_data_bundle(competition_name)
        # I DataFrame vengono conservati nella cache Streamlit per 3 ore.
        return bundle

    @st.cache_data(ttl=10800, show_spinner=False)
    def _wp_free_summary_cached():
        return fetch_free_data_summary()

    free_data_refresh = st.button(
        "↻ Aggiorna tutte le fonti selezionate",
        key="wp_free_data_refresh",
        use_container_width=True,
        disabled=not bool(selected_free_competitions),
    )
    if free_data_refresh:
        _wp_free_bundle_cached.clear()
        st.session_state.pop("wp_free_data_loaded", None)
        st.session_state.pop("wp_free_data_signature", None)

    free_load_signature = tuple(selected_free_competitions)
    if selected_free_competitions and st.session_state.get("wp_free_data_signature") != free_load_signature:
        free_bundles = {}
        free_errors = []
        try:
            source_summary = _wp_free_summary_cached()
        except Exception as summary_exc:
            source_summary = {}
            free_errors.append(f"Riepilogo aggiornamenti: {summary_exc}")
        progress = st.progress(0, text="Lettura dei CSV pubblici 2026/27…")
        for idx, competition_name in enumerate(selected_free_competitions):
            try:
                bundle = _wp_free_bundle_cached(competition_name)
                bundle.update(free_data_freshness(source_summary, competition_name))
                free_bundles[competition_name] = bundle
            except Exception as free_exc:
                free_errors.append(f"{competition_name}: {free_exc}")
            progress.progress((idx + 1) / len(selected_free_competitions), text=f"Fonte: {competition_name}")
        progress.empty()
        st.session_state["wp_free_data_loaded"] = free_bundles
        st.session_state["wp_free_data_errors"] = free_errors
        st.session_state["wp_free_data_signature"] = free_load_signature

    free_bundles = st.session_state.get("wp_free_data_loaded") or {}
    for free_error in st.session_state.get("wp_free_data_errors") or []:
        st.warning(free_error)

    if free_bundles:
        total_finished = sum(int(b.get("completed_matches") or 0) for b in free_bundles.values())
        total_upcoming = sum(int(b.get("fixtures", {}).get("rows") or 0) for b in free_bundles.values())
        total_stats = sum(int(b.get("stat_rows") or 0) for b in free_bundles.values())
        fm1, fm2, fm3 = st.columns(3)
        fm1.metric("Partite concluse lette", total_finished)
        fm2.metric("Prossime partite", total_upcoming)
        fm3.metric("Partite con statistiche", total_stats)

        coverage_rows = []
        all_result_frames = []
        all_fixture_frames = []
        for competition_name, bundle in free_bundles.items():
            results_info = bundle.get("results") or {}
            fixtures_info = bundle.get("fixtures") or {}
            result_frame = results_info.get("data")
            fixture_frame = fixtures_info.get("data")
            coverage_rows.append({
                "Competizione": competition_name,
                "Risultati": results_info.get("status", "errore"),
                "Partite concluse": bundle.get("completed_matches", 0),
                "Partite con statistiche": bundle.get("stat_rows", 0),
                "Copertura statistiche %": bundle.get("stats_coverage_pct", 0),
                "Prossime partite": fixtures_info.get("rows", 0),
                "Ultima partita nel dataset": bundle.get("source_latest_date") or "N/D",
                "Dataset generato UTC": bundle.get("source_generated_utc") or "N/D",
                "Ultima lettura UTC": bundle.get("retrieved_at_utc", "N/D"),
                "Avvisi fonte": " · ".join(bundle.get("source_warnings") or []) or "Nessuno",
            })
            if result_frame is not None and not result_frame.empty:
                visible = result_frame.copy()
                visible.insert(0, "Competizione", competition_name)
                all_result_frames.append(visible)
            if fixture_frame is not None and not fixture_frame.empty:
                visible_fixtures = fixture_frame.copy()
                visible_fixtures.insert(0, "Competizione", competition_name)
                all_fixture_frames.append(visible_fixtures)

        st.markdown("#### Stato e copertura per competizione")
        st.dataframe(pd.DataFrame(coverage_rows), width="stretch", hide_index=True)
        if all_fixture_frames:
            st.markdown("#### Calendario delle prossime partite")
            fixtures_view = pd.concat(all_fixture_frames, ignore_index=True)
            fixture_cols = [c for c in ["Competizione", "date", "time", "home", "away", "gw"] if c in fixtures_view.columns]
            st.dataframe(fixtures_view[fixture_cols].sort_values(["date", "time"], na_position="last"), width="stretch", hide_index=True)
        if all_result_frames:
            st.markdown("#### Risultati e statistiche di squadra")
            results_view = pd.concat(all_result_frames, ignore_index=True)
            result_cols = [
                c for c in [
                    "Competizione", "date", "home", "away", "ft_home", "ft_away",
                    "home_shots", "away_shots", "home_target", "away_target",
                    "home_corners", "away_corners", "home_yellow", "away_yellow",
                    "home_red", "away_red", "home_fouls", "away_fouls", "goal_minutes", "source",
                ] if c in results_view.columns
            ]
            st.dataframe(results_view[result_cols].sort_values(["date"], ascending=False), width="stretch", hide_index=True)
        st.caption("Fonte dati: open-matchday. CSV della stagione 2026/27; aggiornamento dichiarato giornaliero. I campi vuoti sono dati non forniti, non valori pari a zero.")
        st.markdown("[Apri repository e documentazione Open Matchday](https://github.com/oladeeayo/open-matchday)")

    st.divider()
    st.markdown("### 🗂️ Registro delle fonti gratuite")
    st.caption("Fonti individuate per coprire mercati e periodi diversi. 'Storico' non significa dato aggiornato alla giornata odierna.")
    st.dataframe(pd.DataFrame(FREE_FOOTBALL_SOURCE_CATALOG), width="stretch", hide_index=True)
    st.markdown(
        "- **OpenPlay:** archivio eventi e prestazioni individuali fino al 2025/26, con tiri, xG, formazioni e cartellini. [Repository e documentazione](https://github.com/nlbair/openplay). Attribuzione CC BY 4.0.\n"
        "- **StatsBomb Open Data:** eventi e formazioni per competizioni selezionate, con accordo di attribuzione specifico. [Archivio](https://github.com/hudl/open-data).\n"
        "- **OpenFootball:** calendari e risultati in formato JSON pubblico. [Archivio](https://github.com/openfootball/football.json).\n"
        "- **Open Matchday:** dati squadra 2026/27, non fornisce statistiche individuali, xG, formazioni o infortuni."
    )
    st.warning("Limite importante: nessuna fonte gratuita verificata fornisce da sola tutti i dati e tutte le competizioni. Open Matchday non contiene statistiche dei singoli calciatori; OpenPlay è storico e non include la stagione 2026/27. WINPULSE non userà dati vecchi come se fossero attuali.")

elif selected_section == "Classifica Aggiornata":
    st.subheader(f"🏆 Classifica Aggiornata — {lg_info.get('name')} ({standings_season})")
    if safe_standings:
        df_display = format_standings_display_df(safe_standings, hn, an)
        st.dataframe(df_display, width="stretch", hide_index=True)

        if h_stand or a_stand:
            st.markdown(f"**📊 Confronto Diretto in Classifica: {hn} (🏠) vs {an} (✈️)**")
            comp_metrics = [
                ("Posizione", f"#{h_stand.get('Pos', '-')}", f"#{a_stand.get('Pos', '-')}"),
                ("Punti (PPG)", f"{h_stand.get('Pt', 0)} ({h_stand.get('PPG', 0.0)})", f"{a_stand.get('Pt', 0)} ({a_stand.get('PPG', 0.0)})"),
                ("Partite (V-P-S)", f"{h_stand.get('PG', 0)} ({h_stand.get('V', 0)}-{h_stand.get('P', 0)}-{h_stand.get('S', 0)})", f"{a_stand.get('PG', 0)} ({a_stand.get('V', 0)}-{a_stand.get('P', 0)}-{a_stand.get('S', 0)})"),
                ("Gol Fatti / Subiti (DR)", f"{h_stand.get('GF', 0)} / {h_stand.get('GS', 0)} ({h_stand.get('DR', 0):+d})", f"{a_stand.get('GF', 0)} / {a_stand.get('GS', 0)} ({a_stand.get('DR', 0):+d})"),
                ("Media Gol Fatti / Subiti", f"{h_stand.get('Media GF', 0.0)} / {h_stand.get('Media GS', 0.0)}", f"{a_stand.get('Media GF', 0.0)} / {a_stand.get('Media GS', 0.0)}"),
                ("Forma", str(h_stand.get("Forma", "-")), str(a_stand.get("Forma", "-"))),
            ]
            st.dataframe(
                pd.DataFrame(comp_metrics, columns=["Statistica", f"🏠 {hn}", f"✈️ {an}"]),
                width="stretch",
                hide_index=True,
            )

        with st.expander("✏️ Modifica Classifica o Registra Risultato Volta per Volta", expanded=False):
            st.markdown("**1. Registra un risultato volta per volta:**")
            team_choices = sorted(list({str(r.get("Squadra") or "") for r in safe_standings if str(r.get("Squadra") or "").strip()} | {hn, an}))
            idx_h = team_choices.index(hn) if hn in team_choices else 0
            idx_a = team_choices.index(an) if an in team_choices else (1 if len(team_choices) > 1 else 0)

            rc1, rc2, rc3, rc4 = st.columns([2.0, 1.0, 1.0, 2.0])
            with rc1:
                step_home = st.selectbox("Squadra di casa", options=team_choices, index=idx_h, key=f"step_h_{sel_comp}")
            with rc2:
                step_hg = st.number_input("Gol Casa", min_value=0, max_value=20, value=1, step=1, key=f"step_hg_{sel_comp}")
            with rc3:
                step_ag = st.number_input("Gol Ospite", min_value=0, max_value=20, value=0, step=1, key=f"step_ag_{sel_comp}")
            with rc4:
                step_away = st.selectbox("Squadra ospite", options=team_choices, index=idx_a, key=f"step_a_{sel_comp}")

            if st.button("➕ Applica Risultato Volta per Volta", key=f"btn_step_res_{sel_comp}"):
                updated_rows = apply_match_result_to_standings(safe_standings, step_home, step_away, int(step_hg), int(step_ag))
                st.session_state[custom_stand_key] = updated_rows
                st.session_state["qr_update_step_count"] = int(st.session_state.get("qr_update_step_count", 0)) + 1
                st.session_state["qr_last_update_ts"] = datetime.now(ROME_TZ).strftime("%d/%m/%Y · %H:%M:%S")
                st.rerun()

            st.divider()
            st.markdown("**2. Modifica diretta delle celle della classifica:**")
            cols_to_edit = [
                c
                for c in [
                    "Pos", "Squadra", "PG", "V", "P", "S", "GF", "GS", "DR", "Pt",
                    "Casa (V-P-S)", "GF/GS Casa", "Pt Casa", "Trasf (V-P-S)", "GF/GS Trasf", "Pt Trasf",
                    "Clean Sheet", "Over 2.5", "Goal (GG)", "Forma",
                ]
                if c in pd.DataFrame(safe_standings).columns
            ]
            df_st_raw = pd.DataFrame(safe_standings)[cols_to_edit]
            edited_df = st.data_editor(
                df_st_raw,
                width="stretch",
                hide_index=True,
                num_rows="dynamic",
                key=f"editor_stand_{sel_comp}",
            )
            ed_c1, ed_c2 = st.columns([1.2, 1.2])
            with ed_c1:
                if st.button("✅ Applica Classifica Modificata", key=f"apply_stand_{sel_comp}"):
                    st.session_state[custom_stand_key] = normalize_standings_df_rows(edited_df)
                    st.session_state["qr_update_step_count"] = int(st.session_state.get("qr_update_step_count", 0)) + 1
                    st.session_state["qr_last_update_ts"] = datetime.now(ROME_TZ).strftime("%d/%m/%Y · %H:%M:%S")
                    st.rerun()
            with ed_c2:
                if custom_stand_key in st.session_state and st.button("↩️ Ripristina Classifica Automatica", key=f"reset_stand_{sel_comp}"):
                    del st.session_state[custom_stand_key]
                    st.session_state["qr_last_update_ts"] = datetime.now(ROME_TZ).strftime("%d/%m/%Y · %H:%M:%S")
                    st.rerun()
    else:
        st.info("Nessun dato classifica restituito al momento per questo campionato.")

elif selected_section == "Prossime Partite":
    st.subheader(f"📅 Prossime Partite in Programma — {lg_info.get('name')}")
    upcoming_rows: List[Dict[str, Any]] = []
    for m in pool[:50]:
        h_n, _ = get_side_info(m, "home")
        a_n, _ = get_side_info(m, "away")
        if not h_n and not a_n:
            continue
        upcoming_rows.append(
            {
                "Data": get_m_date(m) or "N/D",
                "Ora": get_m_time(m),
                "Casa": h_n or "-",
                "Trasferta": a_n or "-",
                "Stato": get_m_status(m),
                "Risultato": get_m_score(m),
            }
        )
    if upcoming_rows:
        st.dataframe(pd.DataFrame(upcoming_rows), width="stretch", hide_index=True)
        st.markdown(f"### 🔎 Scheda partita selezionata · {hn} vs {an}")
        st.caption("Seleziona la partita nel menu «Partita in programma» qui sopra: qui trovi classifica, rendimento delle squadre e dati dei giocatori.")
        tab_rank, tab_teams, tab_players = st.tabs(["🏆 Classifica", "📊 Statistiche squadre", "👥 Giocatori"])
        with tab_rank:
            if safe_standings:
                st.dataframe(format_standings_display_df(safe_standings, hn, an), width="stretch", hide_index=True)
                if h_stand or a_stand:
                    st.dataframe(pd.DataFrame([
                        {"Voce": "Posizione", hn: h_stand.get("Pos", "N/D"), an: a_stand.get("Pos", "N/D")},
                        {"Voce": "Punti", hn: h_stand.get("Pt", "N/D"), an: a_stand.get("Pt", "N/D")},
                        {"Voce": "Partite giocate", hn: h_stand.get("PG", "N/D"), an: a_stand.get("PG", "N/D")},
                        {"Voce": "Gol fatti", hn: h_stand.get("GF", "N/D"), an: a_stand.get("GF", "N/D")},
                        {"Voce": "Gol subiti", hn: h_stand.get("GS", "N/D"), an: a_stand.get("GS", "N/D")},
                        {"Voce": "Forma", hn: h_stand.get("Forma", "N/D"), an: a_stand.get("Forma", "N/D")},
                    ]), width="stretch", hide_index=True)
            else:
                st.info("Classifica non disponibile per questa competizione.")
        with tab_teams:
            team_detail_rows = []
            for team_name, venue in ((hn, h_venue), (an, a_venue)):
                team_detail_rows.append({
                    "Squadra": team_name,
                    "PG casa": venue.get("Casa_PG", "N/D"),
                    "V-P-S casa": f"{venue.get('Casa_V', 0)}-{venue.get('Casa_P', 0)}-{venue.get('Casa_S', 0)}",
                    "Media gol casa": venue.get("Casa_MediaGF", "N/D"),
                    "Media gol subiti casa": venue.get("Casa_MediaGS", "N/D"),
                    "PG trasferta": venue.get("Trasf_PG", "N/D"),
                    "V-P-S trasferta": f"{venue.get('Trasf_V', 0)}-{venue.get('Trasf_P', 0)}-{venue.get('Trasf_S', 0)}",
                    "Media gol trasferta": venue.get("Trasf_MediaGF", "N/D"),
                    "Media gol subiti trasferta": venue.get("Trasf_MediaGS", "N/D"),
                })
            st.dataframe(pd.DataFrame(team_detail_rows), width="stretch", hide_index=True)
            team_form_a, team_form_b = st.columns(2)
            with team_form_a:
                st.markdown(f"**Ultime partite · {hn}**")
                if h_prev:
                    st.dataframe(pd.DataFrame(h_prev), width="stretch", hide_index=True)
                else:
                    st.caption("Storico non disponibile.")
            with team_form_b:
                st.markdown(f"**Ultime partite · {an}**")
                if a_prev:
                    st.dataframe(pd.DataFrame(a_prev), width="stretch", hide_index=True)
                else:
                    st.caption("Storico non disponibile.")
        with tab_players:
            for team_name, players in ((hn, h_squad), (an, a_squad)):
                st.markdown(f"**{team_name}**")
                if players:
                    player_view = pd.DataFrame(players)
                    preferred = [col for col in ["Giocatore", "Ruolo", "PG", "Minuti", "Tiri Porta", "Gol", "Assist", "Gialli", "Rossi"] if col in player_view.columns]
                    st.dataframe(player_view[preferred] if preferred else player_view, width="stretch", hide_index=True)
                else:
                    st.info(f"Statistiche giocatori non restituite per {team_name}.")
    else:
        st.info("Nessuna prossima partita disponibile al momento.")

elif selected_section == "Statistiche Squadre Casa/Trasferta":
    st.subheader(f"🏠✈️ Statistiche Squadre in Casa e Fuori Casa — {hn} vs {an}")
    venue_table = [
        {
            "Squadra": f"🏠 {hn} (in Casa)",
            "PG": h_venue.get("Casa_PG", 0),
            "V-P-S": f"{h_venue.get('Casa_V', 0)}-{h_venue.get('Casa_P', 0)}-{h_venue.get('Casa_S', 0)}",
            "Pt": h_venue.get("Casa_Pt", 0),
            "GF": h_venue.get("Casa_GF", 0),
            "GS": h_venue.get("Casa_GS", 0),
            "Media GF": h_venue.get("Casa_MediaGF", 0.0),
            "Media GS": h_venue.get("Casa_MediaGS", 0.0),
            "Clean Sheet": h_venue.get("Casa_CS", 0),
            "Over 2.5": h_venue.get("Casa_O25", 0),
            "GG": h_venue.get("Casa_GG", 0),
        },
        {
            "Squadra": f"✈️ {hn} (Fuori Casa)",
            "PG": h_venue.get("Trasf_PG", 0),
            "V-P-S": f"{h_venue.get('Trasf_V', 0)}-{h_venue.get('Trasf_P', 0)}-{h_venue.get('Trasf_S', 0)}",
            "Pt": h_venue.get("Trasf_Pt", 0),
            "GF": h_venue.get("Trasf_GF", 0),
            "GS": h_venue.get("Trasf_GS", 0),
            "Media GF": h_venue.get("Trasf_MediaGF", 0.0),
            "Media GS": h_venue.get("Trasf_MediaGS", 0.0),
            "Clean Sheet": h_venue.get("Trasf_CS", 0),
            "Over 2.5": h_venue.get("Trasf_O25", 0),
            "GG": h_venue.get("Trasf_GG", 0),
        },
        {
            "Squadra": f"🏠 {an} (in Casa)",
            "PG": a_venue.get("Casa_PG", 0),
            "V-P-S": f"{a_venue.get('Casa_V', 0)}-{a_venue.get('Casa_P', 0)}-{a_venue.get('Casa_S', 0)}",
            "Pt": a_venue.get("Casa_Pt", 0),
            "GF": a_venue.get("Casa_GF", 0),
            "GS": a_venue.get("Casa_GS", 0),
            "Media GF": a_venue.get("Casa_MediaGF", 0.0),
            "Media GS": a_venue.get("Casa_MediaGS", 0.0),
            "Clean Sheet": a_venue.get("Casa_CS", 0),
            "Over 2.5": a_venue.get("Casa_O25", 0),
            "GG": a_venue.get("Casa_GG", 0),
        },
        {
            "Squadra": f"✈️ {an} (Fuori Casa)",
            "PG": a_venue.get("Trasf_PG", 0),
            "V-P-S": f"{a_venue.get('Trasf_V', 0)}-{a_venue.get('Trasf_P', 0)}-{a_venue.get('Trasf_S', 0)}",
            "Pt": a_venue.get("Trasf_Pt", 0),
            "GF": a_venue.get("Trasf_GF", 0),
            "GS": a_venue.get("Trasf_GS", 0),
            "Media GF": a_venue.get("Trasf_MediaGF", 0.0),
            "Media GS": a_venue.get("Trasf_MediaGS", 0.0),
            "Clean Sheet": a_venue.get("Trasf_CS", 0),
            "Over 2.5": a_venue.get("Trasf_O25", 0),
            "GG": a_venue.get("Trasf_GG", 0),
        },
    ]
    st.dataframe(pd.DataFrame(venue_table), width="stretch", hide_index=True)

    st.markdown("**📜 Ultimi incontri delle due squadre (statistiche raccolte)**")
    col_p1, col_p2 = st.columns(2)
    with col_p1:
        st.markdown(f"#### 🏠 {hn}")
        if h_prev:
            st.dataframe(pd.DataFrame(h_prev), width="stretch", hide_index=True)
        else:
            st.info("Nessun incontro precedente registrato nella stagione corrente per la squadra di casa.")
    with col_p2:
        st.markdown(f"#### ✈️ {an}")
        if a_prev:
            st.dataframe(pd.DataFrame(a_prev), width="stretch", hide_index=True)
        else:
            st.info("Nessun match precedente registrato nella stagione corrente per la squadra ospite.")

elif selected_section == "Giocatori: Tiri, Cartellini, PG, Minuti, Gol, Assist & Gol Subiti Portieri":
    st.subheader("👥 Statistiche giocatori · Rendimento stagionale")
    st.caption("Statistiche individuali ufficiali restituite dai provider. Le celle non disponibili restano N/D: nessun dato viene stimato o inventato.")

    with st.expander("📚 Statistiche stagionali da dataset pubblico 11footy", expanded=True):
        st.caption("Dati stagionali aggregati: presenze, titolarità, minuti, gol, assist, tiri, cartellini e altre metriche disponibili. Aggiornamento legato alle release, non live.")
        @st.cache_data(ttl=10800, show_spinner=False)
        def _wp_player_season_release():
            return elevenfooty_latest_release()
        @st.cache_data(ttl=10800, show_spinner=False)
        def _wp_player_season_rows_cached(competition_name: str, release_tag: str):
            return elevenfooty_player_season_rows(competition_name, _wp_player_season_release())
        try:
            player_release = _wp_player_season_release()
            st.write(f"Release {player_release.get('tag')} · pubblicata {str(player_release.get('published_at') or '')[:10]} · età {player_release.get('age_days')} giorni.")
            st.markdown(f"[Fonte 11footy e licenza CC BY-NC 4.0]({player_release.get('html_url')})")
            if not player_release.get("fresh"):
                st.warning("Release più vecchia di 8 giorni: dati consultabili come storico, non per pronostici correnti.")
            selected_player_comps = st.multiselect("Campionati e coppe da caricare", options=list(ELEVENFOOTY_COMPETITIONS.keys()), default=["Serie A"], key="wp_player_season_competitions")
            if st.button("⬇️ Carica statistiche giocatori selezionate", key="wp_player_season_load", disabled=not bool(selected_player_comps), use_container_width=True):
                season_rows, season_errors = {}, []
                progress = st.progress(0, text="Preparazione dati giocatori…")
                for idx, comp_name in enumerate(selected_player_comps):
                    try:
                        season_rows[comp_name] = _wp_player_season_rows_cached(comp_name, str(player_release.get("tag") or "latest"))
                    except Exception as exc:
                        season_errors.append(f"{comp_name}: {exc}")
                    progress.progress((idx + 1) / len(selected_player_comps), text=f"Caricamento {comp_name}")
                progress.empty()
                st.session_state["wp_player_season_rows"] = season_rows
                st.session_state["wp_player_season_errors"] = season_errors
            for load_error in st.session_state.get("wp_player_season_errors") or []:
                st.warning(load_error)
            season_rows_by_comp = st.session_state.get("wp_player_season_rows") or {}
            if season_rows_by_comp:
                visible_comp = st.selectbox("Competizione da visualizzare", options=list(season_rows_by_comp.keys()), key="wp_player_season_view_comp")
                rows = season_rows_by_comp.get(visible_comp) or []
                if rows:
                    frame = pd.DataFrame(rows)
                    columns = {"player_name":"Giocatore","team_name":"Squadra","position":"Ruolo","appearances":"Presenze","starts":"Titolare","minutes":"Minuti","goals":"Gol","assists":"Assist","shots":"Tiri","shots_on_target":"Tiri in porta","key_passes":"Passaggi chiave","yellow_cards":"Gialli","red_cards":"Rossi","fouls_committed":"Falli commessi","fouls_suffered":"Falli subiti","saves":"Parate","goals_conceded":"Gol subiti","attempts":"Tentativi","attempts_on_target":"Tentativi in porta","penalties_taken":"Rigori calciati","penalties_scored":"Rigori segnati"}
                    search_player = st.text_input("Cerca giocatore o squadra", key="wp_player_season_search")
                    if search_player:
                        q = search_player.casefold()
                        mask = frame["player_name"].fillna("").astype(str).str.casefold().str.contains(q, regex=False) | frame["team_name"].fillna("").astype(str).str.casefold().str.contains(q, regex=False)
                        frame = frame[mask]
                    shown = [col for col in columns if col in frame.columns]
                    st.dataframe(frame[shown].rename(columns=columns), width="stretch", hide_index=True)
                    st.caption(f"{len(frame)} giocatori mostrati · stagione {rows[0].get('source_season', 'N/D')} · fonte 11footy.")
                else:
                    st.info("Nessuna statistica individuale restituita per questa competizione.")
            st.caption("Licenza CC BY-NC 4.0: uso non commerciale con attribuzione. Per un eventuale servizio commerciale servirà un'autorizzazione o una fonte con licenza commerciale.")
        except Exception as source_exc:
            st.warning(f"Fonte stagionale 11footy temporaneamente non disponibile: {source_exc}")

    # Database stagionale multi-competizione sincronizzato da GitHub Actions.
    # Il file è opzionale: la pagina partita continua a funzionare anche senza API key.
    with st.expander("🌍 Database stagionale completo dei giocatori", expanded=True):
        player_db_path = os.path.join(os.path.dirname(__file__), "data", "player_stats_api_football.json")
        player_db = {}
        try:
            if os.path.exists(player_db_path):
                with open(player_db_path, "r", encoding="utf-8") as db_file:
                    player_db = json.load(db_file)
        except (OSError, json.JSONDecodeError) as exc:
            st.warning(f"Database giocatori non leggibile: {type(exc).__name__}")

        db_competitions = player_db.get("competitions") or {}
        if db_competitions:
            db_comp_names = list(db_competitions.keys())
            db_comp = st.selectbox("Competizione del database", ["Tutte"] + db_comp_names, key="wp_player_db_comp")
            db_query = st.text_input("Cerca in tutto il database", placeholder="Nome giocatore o squadra…", key="wp_player_db_search")
            db_rows = []
            selected_comps = db_comp_names if db_comp == "Tutte" else [db_comp]
            for comp_name in selected_comps:
                comp_payload = db_competitions.get(comp_name) or {}
                for player_row in comp_payload.get("players") or []:
                    row = dict(player_row)
                    row["competizione"] = comp_name
                    db_rows.append(row)

            if db_query:
                q = db_query.casefold()
                db_rows = [r for r in db_rows if q in str(r.get("player_name") or "").casefold()
                           or q in str(r.get("team_name") or "").casefold()]

            if db_rows:
                db_frame = pd.DataFrame(db_rows)
                display_map = {
                    "player_name": "Giocatore", "team_name": "Squadra", "competition": "Competizione",
                    "position": "Ruolo", "appearances": "PG", "lineups": "Titolare",
                    "minutes": "Minuti", "rating": "Voto", "goals": "Gol", "assists": "Assist",
                    "shots_total": "Tiri totali", "shots_on_target": "Tiri in porta",
                    "yellow_cards": "Gialli", "red_cards": "Rossi",
                    "fouls_committed": "Falli commessi", "fouls_drawn": "Falli subiti",
                    "passes_total": "Passaggi", "key_passes": "Passaggi chiave",
                    "passes_accuracy": "Precisione passaggi", "tackles_total": "Contrasti",
                    "interceptions": "Intercetti", "duels_total": "Duelli",
                    "duels_won": "Duelli vinti", "dribbles_attempts": "Dribbling tentati",
                    "dribbles_success": "Dribbling riusciti", "penalties_scored": "Rigori segnati",
                    "penalties_missed": "Rigori sbagliati", "saves": "Parate",
                }
                visible_db_cols = [c for c in display_map if c in db_frame.columns]
                st.dataframe(db_frame[visible_db_cols].rename(columns=display_map), width="stretch", hide_index=True)
                st.caption(f"{len(db_rows)} righe giocatore mostrate · stagione {player_db.get('season', 'N/D')} · aggiornamento {player_db.get('generated_at_utc', 'N/D')}")
            else:
                st.info("Nessun giocatore trovato nei filtri selezionati.")
            for comp_name in selected_comps:
                coverage = (db_competitions.get(comp_name) or {}).get("coverage") or {}
                if coverage.get("limited_to_free_plan_pages"):
                    st.caption(f"{comp_name}: copertura parziale API gratuita, {coverage.get('pages_read')}/{coverage.get('pages_total')} pagine. Non equivale alla rosa completa.")
        else:
            # Fallback: usa le rose del feed alternativo già sincronizzato, se disponibili.
            fallback_path = os.path.join(os.path.dirname(__file__), "data", "sofascore_cache.json")
            fallback_rows = []
            fallback_comps = {}
            try:
                if os.path.exists(fallback_path):
                    with open(fallback_path, "r", encoding="utf-8") as fallback_file:
                        fallback_comps = (json.load(fallback_file).get("competitions") or {})
            except (OSError, json.JSONDecodeError):
                fallback_comps = {}
            for comp_name, comp_payload in fallback_comps.items():
                for team_name, roster in (comp_payload.get("squads") or {}).items():
                    for player in roster or []:
                        row = dict(player)
                        row["Competizione"] = comp_name
                        row["Squadra"] = team_name
                        fallback_rows.append(row)
            if fallback_rows:
                fallback_comp_names = sorted({r["Competizione"] for r in fallback_rows})
                fallback_filter = st.selectbox("Competizione (fonte alternativa)", ["Tutte"] + fallback_comp_names, key="wp_player_alt_comp")
                fallback_query = st.text_input("Cerca giocatore o squadra", key="wp_player_alt_search")
                if fallback_filter != "Tutte":
                    fallback_rows = [r for r in fallback_rows if r["Competizione"] == fallback_filter]
                if fallback_query:
                    q = fallback_query.casefold()
                    fallback_rows = [r for r in fallback_rows if q in str(r.get("Giocatore", "")).casefold() or q in str(r.get("Squadra", "")).casefold()]
                fallback_frame = pd.DataFrame(fallback_rows)
                wanted = ["Giocatore", "Squadra", "Competizione", "Ruolo", "PG", "Minuti", "Gol", "Assist", "Tiri Tot.", "Tiri Porta", "Gialli", "Rossi", "Parate"]
                st.dataframe(fallback_frame[[c for c in wanted if c in fallback_frame.columns]], width="stretch", hide_index=True)
                st.caption(f"{len(fallback_rows)} righe dalla fonte alternativa · aggiornamento cache: {fallback_comps.get(fallback_comp_names[0], {}).get('updated_at', 'N/D')}")
            else:
                status = player_db.get("access_status")
                if status == "blocked_by_current_plan":
                    st.warning(f"API-Football non consente la stagione {player_db.get('season', 'corrente')} con il piano attuale. Richieste effettivamente conteggiate: {player_db.get('request_count', 0)}. La fonte alternativa non ha ancora restituito rose giocatori.")
                else:
                    st.info("Database giocatori non ancora popolato. Verifica i Secrets dei provider e la copertura della stagione selezionata.")

    if BIGBALLSDATA_API_KEY:
        st.info(f"Nuova fonte BigBallsData · Casa: {bbs_home_status} · Ospite: {bbs_away_status}")
    else:
        st.caption("BigBallsData non ancora attivato: aggiungi BIGBALLSDATA_API_KEY nei Secrets di Streamlit per provare la nuova fonte gratuita.")
    all_player_rows = []
    for side_label, players in (("Casa", h_squad), ("Ospite", a_squad)):
        for player in players:
            row = dict(player)
            row["Squadra"] = side_label
            minutes = int(to_num(row.get("Minuti")))
            appearances = int(to_num(row.get("PG")))
            # Le colonne "media/partita" usano come denominatore le presenze
            # effettive del giocatore, non le giornate disputate dalla squadra.
            def per_appearance(value):
                return round(to_num(value) / appearances, 2) if appearances > 0 and value is not None else None
            row["Minuti medi/partita"] = per_appearance(row.get("Minuti"))
            row["Media tiri in porta/partita"] = per_appearance(row.get("Tiri Porta"))
            row["Media gol/partita"] = per_appearance(row.get("Gol"))
            row["Media assist/partita"] = per_appearance(row.get("Assist"))
            row["Ammonizioni"] = row.get("Gialli")
            all_player_rows.append(row)

    total_players = len(all_player_rows)
    total_appearances = sum(int(to_num(row.get("PG"))) for row in all_player_rows)
    total_goals = sum(int(to_num(row.get("Gol"))) for row in all_player_rows)
    k1, k2, k3 = st.columns(3)
    k1.metric("Giocatori rilevati", total_players)
    k2.metric("Presenze sommate", total_appearances)
    k3.metric("Gol", total_goals)

    if not all_player_rows:
        st.warning("Nessun dato individuale restituito per le due squadre. Verifica ID squadra, stagione e copertura API nella Diagnostica.")
        st.info("Le statistiche stagionali dei giocatori sono diverse da quelle della singola partita. In questo momento il provider collegato non restituisce rose o statistiche individuali per queste squadre e questa stagione. Senza copertura aggiornata non possiamo mostrare dati affidabili: non useremo statistiche di stagioni passate facendole apparire attuali.")
    else:
        player_search = st.text_input("🔎 Cerca giocatore", placeholder="Scrivi il nome del giocatore…", key="qr_player_search")
        team_filter = st.selectbox("Squadra", options=["Tutte", "Casa", "Ospite"], key="qr_player_team_filter")
        filtered_players = [
            row for row in all_player_rows
            if (not player_search or player_search.casefold() in str(row.get("Giocatore") or "").casefold())
            and (team_filter == "Tutte" or row.get("Squadra") == team_filter)
        ]
        p_cols = ["Giocatore", "Squadra", "Ruolo", "PG", "Ammonizioni", "Minuti",
                  "Minuti medi/partita", "Media tiri in porta/partita",
                  "Gol", "Media gol/partita", "Assist", "Media assist/partita",
                  "Rossi", "Falli Fatti", "Falli Subiti", "Contrasti", "Passaggi", "Gol Subiti GK", "Parate"]
        visible_cols = [col for col in p_cols if any(col in row for row in filtered_players)]
        st.caption(f"Visualizzati {len(filtered_players)} di {total_players} giocatori · {hn} / {an}")
        if filtered_players:
            st.dataframe(pd.DataFrame(filtered_players)[visible_cols], width="stretch", hide_index=True)
            st.markdown("**📈 Leader statistici · indicatori per 90 minuti**")
            leaders = []
            for label, field in (("Gol/90", "Gol/90"), ("Tiri/90", "Tiri/90"), ("Tiri in porta/90", "Tiri porta/90"), ("Ammonizioni/90", "Gialli/90")):
                candidates = [row for row in filtered_players if row.get(field) is not None]
                candidates.sort(key=lambda row: row.get(field) or 0, reverse=True)
                for rank, row in enumerate(candidates[:3], start=1):
                    leaders.append({"Indicatore": label, "Pos.": rank, "Giocatore": row.get("Giocatore"), "Squadra": row.get("Squadra"), "Valore/90": row.get(field)})
            if leaders:
                st.dataframe(pd.DataFrame(leaders), width="stretch", hide_index=True)
        else:
            st.info("Nessun giocatore corrisponde ai filtri selezionati.")

    with st.expander("📚 Come leggere i dati giocatore", expanded=False):
        st.markdown("- **PG:** numero di partite in cui il giocatore è effettivamente sceso in campo.\n- **Ammonizioni, Minuti, Gol e Assist:** totali stagionali.\n- **Colonne Media/partita:** totale della statistica diviso per le presenze effettive del giocatore.\n- **N/D:** la fonte non fornisce quel dato per la competizione o stagione; non viene sostituito con zero.")

elif selected_section == "Generatore Pronostici IA":
    st.subheader("🤖 Generatore Pronostici IA")
    st.caption("L'IA valuta le partite future e costruisce una proposta usando esclusivamente quote realmente restituite dai provider.")
    g1, g2 = st.columns(2)
    with g1:
        ai_stake = st.number_input("Importo da simulare (€)", min_value=1.0, max_value=1000.0, value=10.0, step=1.0, key="qr_ai_stake")
        ai_target = st.number_input("Obiettivo economico (€)", min_value=1.0, max_value=100000.0, value=100.0, step=5.0, key="qr_ai_target")
    with g2:
        ai_target_type = st.selectbox("L'obiettivo indica", ["Profitto netto", "Vincita lorda"], key="qr_ai_target_type")
        ai_risk_mode = st.selectbox("Profilo di ricerca", ["Prudente", "Bilanciata", "Ambiziosa"], index=1, key="qr_ai_risk_mode")
    ai_max_legs = st.slider("Numero massimo di eventi", min_value=1, max_value=30, value=6, step=1, key="qr_ai_max_legs")
    st.caption("Prudente privilegia probabilità più alte; Bilanciata cerca un compromesso; Ambiziosa accetta quote più elevate. Nessuna modalità rende sicura una schedina.")
    st.info("La ricerca copre le competizioni per cui sono disponibili quote reali. Puoi impostare fino a 30 eventi; il generatore non inventa partite o quote.")
    if st.button("🔎 Analizza campionati e genera proposta", key="qr_ai_generate", use_container_width=True):
        all_ai_candidates = []
        checked_competitions = []
        api_competitions = [(row[0], row[4]) for row in COMPETITIONS if len(row) > 4 and row[4]]
        with st.spinner("Analisi delle competizioni e delle quote disponibili..."):
            for competition_name, sport_key in api_competitions:
                league_events = load_odds_api(sport_key, ODDS_API_KEY, 0)
                if league_events:
                    checked_competitions.append(competition_name)
                    all_ai_candidates.extend(odds_api_ai_candidates(league_events, competition_name))
            ai_result = generate_targeted_accumulator(
                all_ai_candidates, float(ai_stake), float(ai_target),
                target_type=ai_target_type, risk_mode=ai_risk_mode,
                max_legs=int(ai_max_legs),
            )
        st.session_state["qr_ai_generation"] = {
            "result": ai_result,
            "candidate_count": len(all_ai_candidates),
            "competitions": checked_competitions,
            "stake": float(ai_stake),
            "target": float(ai_target),
            "target_type": ai_target_type,
            "risk_mode": ai_risk_mode,
        }
        if ai_result and GROQ_API_KEY:
            prompt_rows = [
                {
                    "campionato": row.get("Campionato"), "data": row.get("Data"),
                    "partita": row.get("Partita"), "mercato": row.get("Mercato"),
                    "selezione": row.get("Selezione"), "quota": row.get("Quota"),
                    "probabilita_implicita_stimata_percento": row.get("Probabilità implicita stimata %"),
                }
                for row in ai_result["Selezioni"]
            ]
            ai_prompt = (
                "Analizza ESCLUSIVAMENTE i dati JSON forniti. Non aggiungere partite, quote, statistiche o probabilità. "
                "Spiega in italiano, in modo breve e concreto, i mercati scelti e i limiti dei dati. "
                "Distingui chiaramente probabilità implicita delle quote da probabilità reale. "
                "Non definire la schedina sicura e non promettere vincite. "
                f"Obiettivo richiesto: {ai_target_type} di {ai_target:.2f} euro con puntata simulata {ai_stake:.2f} euro. "
                f"Selezioni verificate: {json.dumps(prompt_rows, ensure_ascii=False)}"
            )
            with st.spinner("L'IA sta preparando la motivazione statistica..."):
                st.session_state["qr_ai_generation"]["explanation"] = ask_groq_on_selected_event(ai_prompt, GROQ_API_KEY)
    ai_saved = st.session_state.get("qr_ai_generation")
    if ai_saved:
        st.caption(
            f"Competizioni con eventi restituiti: {', '.join(ai_saved.get('competitions') or []) or 'nessuna'} · "
            f"selezioni/mercati candidati verificati: {ai_saved.get('candidate_count', 0)}"
        )
        ai_result = ai_saved.get("result")
        if not ai_result:
            st.warning("Non è stata trovata una combinazione che raggiunga l'obiettivo con le quote disponibili e i limiti impostati. Prova a ridurre l'obiettivo o ripetere la ricerca più tardi. Non verrà inventata una schedina.")
        else:
            st.markdown("**🧾 Proposta di schedina generata**")
            st.dataframe(pd.DataFrame([
                {
                    "Campionato": row.get("Campionato", "N/D"),
                    "Data": row.get("Data", "N/D"),
                    "Partita": row.get("Partita", "N/D"),
                    "Mercato": row.get("Mercato", "N/D"),
                    "Selezione": row.get("Selezione", "N/D"),
                    "Quota": f"{float(row.get('Quota', 0)):.2f}",
                    "Prob. implicita %": row.get("Probabilità implicita stimata %", "N/D"),
                }
                for row in ai_result["Selezioni"]
            ]), width="stretch", hide_index=True)
            q1, q2, q3 = st.columns(3)
            q1.metric("Quota complessiva", f"{ai_result['Quota complessiva']:.2f}")
            q2.metric("Vincita lorda potenziale", f"€ {ai_result['Vincita lorda potenziale']:.2f}")
            q3.metric("Profitto netto potenziale", f"€ {ai_result['Profitto netto potenziale']:.2f}")
            q4, q5 = st.columns(2)
            q4.metric("Probabilità indicativa", f"{ai_result['Probabilità indicativa %']:.3f}%")
            q5.metric("Eventi selezionati", ai_result["Numero eventi"])
            st.caption(
                f"Puntata simulata: € {ai_result['Puntata']:.2f} · Bookmaker di riferimento: {ai_result['Bookmaker']} · "
                f"Obiettivo richiesto: {ai_saved['target_type']} € {ai_saved['target']:.2f}."
            )
            if ai_saved.get("explanation"):
                st.markdown("**🧠 Motivazione dell'IA**")
                st.write(ai_saved["explanation"])
            elif not GROQ_API_KEY:
                st.warning("Motivazione IA non disponibile: la chiave Groq non è configurata. La combinazione è stata calcolata sui dati quote verificati.")
            st.warning("Simulazione teorica, non una giocata reale. Le probabilità sono derivate dalle quote e moltiplicate tra eventi; non sono probabilità certe e possono non considerare correlazioni, variazioni delle quote o dati incompleti.")
    else:
        st.info("Imposta puntata e obiettivo, poi avvia l'analisi. La ricerca usa solo competizioni e mercati effettivamente coperti dalle quote disponibili.")

elif selected_section == "Generatore Scommessa":
    st.subheader("🧮 Generatore schedina multipla")
    st.caption("Scegli personalmente ogni partita e il relativo esito. Le quote sono quelle restituite da The Odds API per il bookmaker selezionato.")
    bet_stake = st.number_input("Importo da simulare (€)", min_value=1.0, max_value=1000.0, value=10.0, step=1.0, key="qr_manual_stake", help="Modifica liberamente l’importo: la vincita lorda e il profitto netto potenziali si aggiornano automaticamente.")
    st.caption("Simulazione modificabile da 1 € a 1.000 €: cambia l’importo in qualsiasi momento senza perdere gli eventi già inseriti nella schedina.")
    manual_candidates = odds_api_match_outcome_candidates(
        odds_events,
        start_date=datetime.now(ROME_TZ).date().isoformat(),
        after_time=datetime.now(ROME_TZ).isoformat(),
    )
    if not manual_candidates:
        st.warning("Non sono disponibili quote dei mercati principali per le prossime partite. Non vengono create quote o selezioni inventate.")
    else:
        books = sorted({str(row["Bookmaker"]) for row in manual_candidates})
        chosen_book = st.selectbox("Scegli il bookmaker", books, key="qr_manual_book")
        book_rows = [row for row in manual_candidates if row["Bookmaker"] == chosen_book]
        match_map = {row["ID partita"]: row["Partita"] for row in book_rows}
        match_ids = list(match_map)
        chosen_match_id = st.selectbox(
            "Scegli la partita da aggiungere", match_ids,
            format_func=lambda value: f"{next((r['Data'] for r in book_rows if r['ID partita'] == value), '')} · {match_map[value]}",
            key="qr_manual_match",
        )
        base_match_rows = [row for row in book_rows if row["ID partita"] == chosen_match_id]
        event_id = str(next((row.get("ID evento") for row in base_match_rows if row.get("ID evento")), ""))
        extra_event = st.session_state.get("qr_manual_extra_event")
        if event_id and st.session_state.get("qr_manual_extra_event_id") != event_id:
            extra_event = None
        extra_col, extra_note = st.columns([1.25, 2.0])
        with extra_col:
            if event_id and st.button("➕ Carica altri mercati", key="qr_manual_load_extra", use_container_width=True):
                with st.spinner("Ricerca mercati aggiuntivi per questa partita..."):
                    fetched_extra = load_odds_api_event_markets(odds_key, event_id, ODDS_API_KEY, 0)
                if fetched_extra:
                    st.session_state["qr_manual_extra_event"] = fetched_extra
                    st.session_state["qr_manual_extra_event_id"] = event_id
                    st.rerun()
                else:
                    st.warning("Il provider non restituisce altri mercati per questa partita.")
        with extra_note:
            st.caption("Prova a caricare Gol/No Gol, Doppia Chance e Totali squadra quando il bookmaker li pubblica.")
        match_options = list(base_match_rows)
        if extra_event and st.session_state.get("qr_manual_extra_event_id") == event_id:
            extra_rows = odds_api_match_outcome_candidates([extra_event], after_time=datetime.now(ROME_TZ).isoformat())
            match_options.extend(row for row in extra_rows if row.get("Bookmaker") == chosen_book)
        unique_options = {}
        for row in match_options:
            unique_options[(row.get("Mercato"), row.get("Selezione"), row.get("Quota"))] = row
        match_options = list(unique_options.values())
        selected_labels = [
            f"{row['Mercato']} · {row['Selezione']} · quota {float(row['Quota']):.2f}"
            for row in match_options
        ]
        if not match_options:
            st.warning("Nessun mercato disponibile per il bookmaker e la partita selezionati.")
        else:
            selected_label = st.selectbox("Scegli mercato ed esito", selected_labels, key="qr_manual_outcome")
            selected_candidate = match_options[selected_labels.index(selected_label)]
            st.caption(f"Probabilità implicita indicativa: {selected_candidate['Probabilità implicita stimata %']:.2f}% · Quota: {selected_candidate['Quota']:.2f}")
            if st.button("➕ Aggiungi alla schedina", key="qr_manual_add", use_container_width=True):
                current_legs = list(st.session_state.get("qr_manual_legs", []))
                if len(current_legs) >= 30:
                    st.warning("La schedina può contenere al massimo 30 eventi.")
                elif any(row.get("ID partita") == chosen_match_id for row in current_legs):
                    st.warning("Hai già inserito una selezione per questa partita. Rimuovila prima di cambiarla.")
                elif current_legs and any(row.get("Bookmaker") != chosen_book for row in current_legs):
                    st.warning("Tutte le quote della schedina devono provenire dallo stesso bookmaker.")
                else:
                    current_legs.append(dict(selected_candidate))
                    st.session_state["qr_manual_legs"] = current_legs
                    st.rerun()

        current_legs = list(st.session_state.get("qr_manual_legs", []))
        if current_legs and any(row.get("Bookmaker") != chosen_book for row in current_legs):
            st.info("La schedina già composta usa un bookmaker diverso. Seleziona quel bookmaker oppure svuota la schedina.")
        if current_legs:
            st.markdown("**🧾 La tua schedina**")
            st.dataframe(pd.DataFrame([
                {"Data": row["Data"], "Partita": row["Partita"], "Mercato": row["Mercato"], "Esito": row["Selezione"], "Quota": f"{float(row['Quota']):.2f}"}
                for row in current_legs
            ]), width="stretch", hide_index=True)
            remove_labels = [f"{row['Partita']} — {row['Selezione']}" for row in current_legs]
            remove_choice = st.selectbox("Seleziona un evento da rimuovere", remove_labels, key="qr_manual_remove_choice")
            r1, r2 = st.columns(2)
            with r1:
                if st.button("➖ Rimuovi evento", key="qr_manual_remove", use_container_width=True):
                    current_legs.pop(remove_labels.index(remove_choice))
                    st.session_state["qr_manual_legs"] = current_legs
                    st.rerun()
            with r2:
                if st.button("🗑️ Svuota schedina", key="qr_manual_clear", use_container_width=True):
                    st.session_state["qr_manual_legs"] = []
                    st.rerun()
            result = calculate_manual_accumulator(current_legs, float(bet_stake))
            if result:
                q1, q2, q3 = st.columns(3)
                q1.metric("Eventi selezionati", result["Numero eventi"])
                q2.metric("Quota totale", f"{result['Quota complessiva']:.2f}")
                q3.metric("Vincita lorda potenziale", f"€ {result['Vincita lorda potenziale']:.2f}")
                q4, q5 = st.columns(2)
                q4.metric("Profitto netto potenziale", f"€ {result['Profitto netto potenziale']:.2f}")
                q5.metric("Probabilità indicativa", f"{result['Probabilità indicativa %']:.2f}%")
                st.caption(f"Puntata: € {result['Puntata']:.2f} · Bookmaker di riferimento: {result['Bookmaker']}. La quota totale è il prodotto delle quote delle singole selezioni.")
                copy_text = "\\n".join([f"{row['Data']} | {row['Partita']} | {row['Mercato']}: {row['Selezione']} @ {float(row['Quota']):.2f}" for row in current_legs])
                st.text_area("Riepilogo della schedina", value=copy_text, height=130, key="qr_manual_copy")
                st.warning("La vincita è soltanto potenziale. La probabilità indicativa moltiplica le probabilità implicite normalizzate dei singoli eventi e non considera tutte le dipendenze tra esiti. Nessuna combinazione garantisce una vincita.")
        else:
            st.info("La schedina è vuota: scegli una partita, seleziona l'esito e premi «Aggiungi alla schedina». Puoi aggiungere fino a 30 eventi, uno per partita.")

elif selected_section == "Analisi Giocatori della Partita: Tiri & Cartellini":
    st.subheader(f"🎯 Giocatori da osservare — {hn} vs {an}")
    st.caption("Graduatorie basate sui dati stagionali reali per 90 minuti. Sono indicatori di frequenza, non garanzie e non confermano che il giocatore sarà titolare.")
    analysis = build_player_match_analysis(h_squad, a_squad)
    metric_order = ["Più tiri", "Più tiri in porta", "Più ammonizioni", "Più falli commessi"]
    for metric_name in metric_order:
        rows = analysis.get(metric_name) or []
        st.markdown(f"**{metric_name}**")
        if rows:
            st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)
        else:
            st.info(f"Dati insufficienti per {metric_name.lower()}: servono almeno 2 presenze e 180 minuti registrati.")
    st.markdown("**🟥 Espulsioni**")
    red_rows = []
    for team_name, players in (("Casa", h_squad), ("Ospite", a_squad)):
        for player in players:
            reds = int(to_num(player.get("Rossi")))
            appearances = int(to_num(player.get("PG")))
            if reds > 0 and appearances > 0:
                red_rows.append({"Squadra": team_name, "Giocatore": player.get("Giocatore") or "-", "Rossi stagione": reds, "Presenze": appearances})
    red_rows.sort(key=lambda row: (row["Rossi stagione"], row["Presenze"]), reverse=True)
    if red_rows:
        st.dataframe(pd.DataFrame(red_rows[:8]), width="stretch", hide_index=True)
    else:
        st.caption("Nessuna espulsione registrata nei dati stagionali disponibili per i giocatori delle due squadre.")
    if selected_fixture_id and API_FOOTBALL_KEY:
        try:
            match_player_rows = api_football_fixture_players(selected_fixture_id, API_FOOTBALL_KEY, 0)
        except Exception as exc:
            match_player_rows = []
            _record_diag(f"API-Football giocatori partita {selected_fixture_id}: {exc}")
        st.markdown("**📋 Dati individuali effettivi della partita selezionata**")
        if match_player_rows:
            st.dataframe(pd.DataFrame(match_player_rows), width="stretch", hide_index=True)
        else:
            st.caption("Il provider non ha ancora restituito le statistiche individuali di questa partita. Per gli incontri futuri è normale che siano vuote fino alla pubblicazione delle formazioni e dei dati live/finali.")
    else:
        st.caption("Statistiche individuali della singola partita non disponibili: manca l'ID ufficiale API-Football o la relativa chiave.")


with st.expander("🛠️ Diagnostica API & Dati", expanded=False):
    _dlogs = st.session_state.get("qr_diag_logs") or []
    st.write(f"Lega risolta: `{lg_info.get('name')}` · ID: `{lg_id}` · Slug: `{lg_slug}` · Stagione: `{lg_season}` ({lg_season_label})")
    st.write(f"Partite totali raccolte: `{len(all_matches)}` · Partite concluse: `{len(played_matches_all)}` · Righe classifica: `{len(safe_standings)}` · Fonte classifica: `{standings_source}`")
    if _dlogs:
        st.warning("Messaggi/Avvisi rilevati durante le chiamate API:")
        for _dl in _dlogs:
            st.code(_dl, language="text")
    else:
        st.success("Nessun errore HTTP o di rete registrato nelle chiamate API.")

st.markdown("</div>", unsafe_allow_html=True)

if auto_step_enabled:
    @st.fragment(run_every=int(step_interval_sec))
    def _auto_sync_fragment() -> None:
        st.session_state["qr_sync_tick"] = int(st.session_state.get("qr_sync_tick", 0)) + 1
        st.session_state["qr_update_step_count"] = int(st.session_state.get("qr_update_step_count", 0)) + 1
        st.session_state["qr_last_update_ts"] = datetime.now(ROME_TZ).strftime("%d/%m/%Y · %H:%M:%S")
        st.rerun()

    _auto_sync_fragment()
