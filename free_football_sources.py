"""Fonti calcistiche gratuite e lettore CSV multi-competizione.

La fonte Open Matchday pubblica CSV 2026/27 con accesso senza chiave.
I valori mancanti restano nulli: non vengono mai convertiti in zero.
"""
from __future__ import annotations

from datetime import datetime, timezone
from io import StringIO
from typing import Any

import pandas as pd
import requests

BASE_RAW = "https://raw.githubusercontent.com/oladeeayo/open-matchday/master/data"
SEASON_CODE = "2627"
TIMEOUT = (8, 35)

COMPETITIONS = {
    "Premier League": "ENG_1_premier-league",
    "La Liga": "ESP_1_la-liga",
    "Serie A": "ITA_1_serie-a",
    "Bundesliga": "GER_1_bundesliga",
    "Ligue 1": "FRA_1_ligue-1",
    "Champions League": "UEFA_1_champions-league",
    "Europa League": "UEFA_1_europa-league",
    "Conference League": "UEFA_1_conference-league",
}

# Registro curato: le fonti non sono tutte API né coprono tutte le stagioni.
# "Uso" distingue dati pronti da integrare da archivi storici o pagine da valutare.
BUILD_SUMMARY_URL = "https://raw.githubusercontent.com/oladeeayo/open-matchday/master/build_summary.json"


SOURCE_CATALOG: list[dict[str, str]] = [
    {"Fonte": "Open Matchday", "Dati": "Calendari, risultati, tiri squadra, tiri in porta, falli, corner, cartellini, goal minutes", "Copertura": "5 grandi leghe + Champions/Europa/Conference", "Aggiornamento": "Giornaliero dichiarato", "Accesso": "CSV pubblico, senza chiave", "Licenza/nota": "Informativo non commerciale; verificare diritti dei provider originari", "Uso": "Integrata"},
    {"Fonte": "OpenPlay", "Dati": "Eventi, tiri con xG, statistiche giocatore per partita, formazioni, cartellini", "Copertura": "5 grandi leghe + UCL/UEL", "Aggiornamento": "Snapshot storico fino al 2025/26", "Accesso": "Parquet / pacchetto Python", "Licenza/nota": "Dati CC BY 4.0, attribuzione Noah Bair", "Uso": "Da integrare per storico"},
    {"Fonte": "StatsBomb Open Data", "Dati": "Eventi dettagliati, tiri, passaggi, formazioni", "Copertura": "Competizioni e stagioni selezionate", "Aggiornamento": "Release storiche", "Accesso": "JSON su GitHub", "Licenza/nota": "Accordo StatsBomb; attribuzione e logo richiesti", "Uso": "Storico selettivo"},
    {"Fonte": "OpenFootball", "Dati": "Calendari e risultati", "Copertura": "Grandi campionati europei", "Aggiornamento": "Collaborativo, variabile", "Accesso": "JSON pubblico", "Licenza/nota": "CC0 / pubblico dominio", "Uso": "Integrata in app"},
    {"Fonte": "football-data.co.uk", "Dati": "Risultati, statistiche match, quote storiche", "Copertura": "Leghe europee selezionate", "Aggiornamento": "Periodico", "Accesso": "CSV/XLS", "Licenza/nota": "Uso personale; limitazioni su riuso e prodotti automatizzati", "Uso": "Da valutare"},
    {"Fonte": "OpenLigaDB", "Dati": "Calendari e risultati", "Copertura": "Prevalentemente Germania", "Aggiornamento": "Community", "Accesso": "API pubblica", "Licenza/nota": "ODbL, attribuzione e share-alike", "Uso": "Da integrare"},
    {"Fonte": "football-data.org", "Dati": "Calendari, risultati, classifiche", "Copertura": "Competizioni selezionate", "Aggiornamento": "API", "Accesso": "Chiave gratuita con limiti", "Licenza/nota": "Termini del servizio", "Uso": "Alternativa opzionale"},
    {"Fonte": "API-Football", "Dati": "Partite, rose, statistiche, formazioni", "Copertura": "Ampia, piano gratuito limitato", "Aggiornamento": "API", "Accesso": "Chiave gratuita con limiti", "Licenza/nota": "Limiti del piano e termini del provider", "Uso": "Non prioritaria"},
    {"Fonte": "Understat", "Dati": "xG e dati tiro", "Copertura": "Sei campionati, stagioni storiche", "Aggiornamento": "Pagine web", "Accesso": "Nessuna API ufficiale", "Licenza/nota": "Nessuna licenza aperta individuata; niente scraping automatico senza permesso", "Uso": "Solo da autorizzare"},
    {"Fonte": "FBref", "Dati": "Statistiche base squadra/giocatore e risultati", "Copertura": "Molte competizioni", "Aggiornamento": "Pagine web", "Accesso": "Esportazioni e pagine", "Licenza/nota": "Accesso automatizzato restrittivo; metriche avanzate cambiate nel 2026", "Uso": "Solo se consentito"},
    {"Fonte": "ClubElo", "Dati": "Rating Elo squadre", "Copertura": "Club europei", "Aggiornamento": "Storico e serie temporali", "Accesso": "CSV/pagine pubbliche", "Licenza/nota": "Verificare termini e disponibilità endpoint", "Uso": "Da testare"},
    {"Fonte": "footballcsv", "Dati": "Risultati storici", "Copertura": "Leghe selezionate", "Aggiornamento": "Repository", "Accesso": "CSV pubblico", "Licenza/nota": "CC0", "Uso": "Storico"},
    {"Fonte": "engsoccerdata", "Dati": "Risultati e classifiche storiche", "Copertura": "Inghilterra e altri campionati", "Aggiornamento": "Dataset", "Accesso": "CSV/R", "Licenza/nota": "GPL-2.0-or-later", "Uso": "Storico"},
    {"Fonte": "Wyscout Pappalardo dataset", "Dati": "Eventi e statistiche di gara", "Copertura": "Big five 2017/18 e tornei selezionati", "Aggiornamento": "Archivio storico", "Accesso": "Dataset accademico", "Licenza/nota": "CC BY 4.0", "Uso": "Storico"},
    {"Fonte": "Impect Open Data", "Dati": "Eventi, packing, KPI giocatore", "Copertura": "Bundesliga 2023/24", "Aggiornamento": "Archivio", "Accesso": "Dataset", "Licenza/nota": "Verificare licenza del rilascio", "Uso": "Storico selettivo"},
    {"Fonte": "Metrica Sports Sample Data", "Dati": "Tracking e dati evento sincronizzati", "Copertura": "Tre partite campione", "Aggiornamento": "Statico", "Accesso": "CSV/JSON", "Licenza/nota": "Dati dimostrativi", "Uso": "Ricerca"},
    {"Fonte": "SkillCorner Open Data", "Dati": "Tracking broadcast e movimenti", "Copertura": "Campione A-League 2024/25", "Aggiornamento": "Dataset", "Accesso": "Repository", "Licenza/nota": "MIT per il progetto open", "Uso": "Ricerca"},
    {"Fonte": "Transfermarkt datasets (dcaribou)", "Dati": "Partite, giocatori, presenze, trasferimenti", "Copertura": "Storico multi-campionato", "Aggiornamento": "Aggiornamenti sospesi nel 2026", "Accesso": "Dataset", "Licenza/nota": "Verificare provenienza e riuso dei dati", "Uso": "Storico da verificare"},
    {"Fonte": "Fjelstul English Football Database", "Dati": "Partite, presenze e classifiche", "Copertura": "Calcio inglese storico", "Aggiornamento": "Fino al 2024", "Accesso": "CSV/R", "Licenza/nota": "CC BY-SA 4.0", "Uso": "Storico"},
    {"Fonte": "European Soccer Database (Kaggle)", "Dati": "Partite, eventi, formazioni, attributi FIFA, quote", "Copertura": "11 leghe, 2008-2016", "Aggiornamento": "Archivio", "Accesso": "SQLite", "Licenza/nota": "ODbL; verificare dataset specifico", "Uso": "Storico"},
]


class OpenMatchdayError(RuntimeError):
    pass


def fetch_build_summary(session: Any = requests) -> dict[str, Any]:
    """Legge data di generazione e ultima partita per campionato dal riepilogo."""
    try:
        response = session.get(BUILD_SUMMARY_URL, headers={"User-Agent": "WINPULSE-free-football-data/1.0", "Accept": "application/json"}, timeout=TIMEOUT)
        response.raise_for_status()
        payload = response.json()
    except Exception as exc:
        raise OpenMatchdayError(f"Riepilogo aggiornamento non disponibile ({type(exc).__name__}).") from None
    if not isinstance(payload, dict) or not isinstance(payload.get("leagues"), list):
        raise OpenMatchdayError("Formato del riepilogo sorgente non valido.")
    return payload


def competition_freshness(summary: dict[str, Any], competition: str) -> dict[str, Any]:
    league_names = {
        "Premier League": "Premier League", "La Liga": "La Liga", "Serie A": "Serie A",
        "Bundesliga": "Bundesliga", "Ligue 1": "Ligue 1",
        "Champions League": "UEFA Champions League", "Europa League": "UEFA Europa League",
        "Conference League": "UEFA Conference League",
    }
    wanted = league_names.get(competition)
    row = next((item for item in summary.get("leagues", []) if item.get("league") == wanted), {})
    return {
        "source_generated_utc": summary.get("generated_utc"),
        "source_latest_date": row.get("latest"),
        "source_warnings": row.get("warnings") or [],
        "source_errors": row.get("errors") or [],
    }


def source_file_url(competition: str, kind: str = "results") -> str:
    if competition not in COMPETITIONS:
        raise OpenMatchdayError("Competizione non supportata.")
    if kind not in {"results", "fixtures", "goals"}:
        raise OpenMatchdayError("Tipo di file non supportato.")
    return f"{BASE_RAW}/{COMPETITIONS[competition]}/{kind}_{SEASON_CODE}.csv"


def normalize_csv_text(csv_text: str, kind: str = "results") -> pd.DataFrame:
    if not csv_text or not csv_text.strip():
        return pd.DataFrame()
    try:
        frame = pd.read_csv(StringIO(csv_text))
    except Exception as exc:
        raise OpenMatchdayError(f"CSV non leggibile ({type(exc).__name__}).") from None
    if frame.empty:
        return frame
    required = {"date", "home", "away"}
    if not required.issubset(frame.columns):
        raise OpenMatchdayError("CSV privo delle colonne minime data/casa/trasferta.")
    frame["date"] = pd.to_datetime(frame["date"], errors="coerce", utc=True)
    for col in frame.columns:
        if col not in {"date", "home", "away", "source", "goal_minutes", "ft_result", "ht_result", "time"}:
            frame[col] = pd.to_numeric(frame[col], errors="coerce")
    if kind == "results":
        if {"ft_home", "ft_away"}.issubset(frame.columns):
            frame["played"] = frame["ft_home"].notna() & frame["ft_away"].notna()
        else:
            frame["played"] = False
    return frame


def fetch_csv(
    competition: str,
    kind: str = "results",
    session: Any = requests,
) -> dict[str, Any]:
    url = source_file_url(competition, kind)
    try:
        response = session.get(
            url,
            headers={"User-Agent": "WINPULSE-free-football-data/1.0", "Accept": "text/csv"},
            timeout=TIMEOUT,
        )
    except Exception as exc:
        raise OpenMatchdayError(f"Fonte non raggiungibile ({type(exc).__name__}).") from None
    if response.status_code == 404:
        return {
            "competition": competition, "kind": kind, "url": url,
            "status": "non pubblicato", "rows": 0, "data": pd.DataFrame(),
            "retrieved_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
    if response.status_code != 200:
        raise OpenMatchdayError(f"Risposta HTTP {response.status_code}.")
    frame = normalize_csv_text(response.text, kind)
    return {
        "competition": competition, "kind": kind, "url": url,
        "status": "ok" if not frame.empty else "vuoto", "rows": int(len(frame)),
        "data": frame,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def fetch_competition_bundle(competition: str, session: Any = requests) -> dict[str, Any]:
    results = fetch_csv(competition, "results", session=session)
    fixtures = fetch_csv(competition, "fixtures", session=session)
    result_df = results["data"]
    fixture_df = fixtures["data"]
    stat_columns = [
        c for c in result_df.columns
        if c.endswith(("_shots", "_target", "_fouls", "_corners", "_yellow", "_red"))
    ]
    completed = result_df[result_df.get("played", pd.Series(dtype=bool)).fillna(False)] if not result_df.empty else result_df
    stat_rows = int(completed[stat_columns].notna().any(axis=1).sum()) if stat_columns and not completed.empty else 0
    return {
        "competition": competition,
        "results": results,
        "fixtures": fixtures,
        "completed_matches": int(len(completed)),
        "stat_columns": stat_columns,
        "stat_rows": stat_rows,
        "stats_coverage_pct": round(stat_rows / len(completed) * 100, 1) if len(completed) else 0.0,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
