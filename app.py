from __future__ import annotations

import os
from datetime import date, timedelta
from typing import Any, Dict, List, Optional, Tuple
import pandas as pd
import plotly.express as px
import requests
import streamlit as st

st.set_page_config(
    page_title="QuotaRadar — Football Analytics & High-Prob Picks",
    page_icon="⚽",
    layout="wide",
)

# ---------------- COSTANTI & SPECIFICHE HIGHLIGHTLY ----------------

PRIMARY_MATCH_FILTERS = {
    "date",
    "leagueId",
    "leagueName",
    "season",
    "homeTeamId",
    "awayTeamId",
    "homeTeamName",
    "awayTeamName",
    "countryCode",
    "countryName",
}

PRIMARY_HIGHLIGHT_FILTERS = PRIMARY_MATCH_FILTERS | {"matchId"}

PRIMARY_ODDS_FILTERS = {
    "matchId",
    "date",
    "leagueId",
    "leagueName",
    "bookmakerId",
    "bookmakerName",
}

MATCH_STATES = [
    "Not started",
    "First half",
    "Second half",
    "Half time",
    "Extra time",
    "Break time",
    "Penalties",
    "Finished",
    "Finished after penalties",
    "Finished after extra time",
    "Postponed",
    "Suspended",
    "Cancelled",
    "Awarded",
    "Interrupted",
    "Abandoned",
    "In progress",
    "Unknown",
    "To be announced",
]

FREE_PLAN_HIGHLIGHT_LEAGUES = [
    ("Romania", "Liga I"),
    ("Sweden", "Superettan"),
    ("Poland", "I Liga"),
    ("Slovenia", "1. SNL"),
    ("Kazakhstan", "Premier League"),
    ("Lithuania", "A Lyga"),
    ("Latvia", "Virsliga"),
    ("Bulgaria", "First League"),
    ("South Africa", "Premier Soccer League"),
    ("Singapore", "Premier League"),
    ("Uruguay", "Primera División - Apertura"),
    ("Chile", "Primera División"),
    ("Peru", "Primera División"),
    ("Finland", "Veikkausliiga"),
    ("Denmark", "Superliga"),
    ("England", "Championship"),
    ("USA", "USL Championship"),
    ("USA", "USL League One"),
    ("USA", "Major League Soccer"),
    ("Netherlands", "Eredivisie"),
    ("Turkey", "Süper Lig"),
    ("Turkey", "1. Lig"),
    ("Turkey", "2. Lig"),
    ("Turkey", "Super Cup"),
    ("Turkey", "Cup"),
]

SUPPORTED_MARKETS = [
    "Full Time Result",
    "Asian Handicap",
    "Odd or Even",
    "Total Goals",
    "Both Teams to Score",
    "Correct Score",
    "First Team to Score",
    "Total Cards",
    "Clean Sheet",
    "Total Corners",
]


def get_secret_or_env(name: str, default: str = "") -> str:
    try:
        if name in st.secrets:
            return str(st.secrets[name])
    except Exception:
        pass
    return os.environ.get(name, default)


# ---------------- CLIENT HIGHLIGHTLY + DEMO ----------------

class HighlightlyClient:
    BASE_URL = "https://soccer.highlightly.net"

    def __init__(self, api_key: str = "", use_rapidapi: bool = False, timeout: int = 10) -> None:
        self.api_key = (api_key or "").strip()
        self.use_rapidapi = use_rapidapi
        self.timeout = timeout

    def _headers(self) -> Dict[str, str]:
        if self.use_rapidapi:
            return {
                "x-rapidapi-key": self.api_key,
                "x-rapidapi-host": "soccer.highlightly.net",
            }
        return {"Authorization": f"Bearer {self.api_key}"}

    @staticmethod
    def _clean_params(params: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        if not params:
            return {}
        return {k: v for k, v in params.items() if v is not None and v != ""}

    @staticmethod
    def _has_primary_filter(params: Dict[str, Any], allowed_primary: set[str]) -> bool:
        return any(k in allowed_primary for k in params.keys())

    def _request(
        self,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        demo_payload: Any = None,
    ) -> Tuple[Any, Optional[str], bool]:
        clean = self._clean_params(params)
        if not self.api_key:
            return demo_payload, "Modalità Demo attiva: imposta SPORTAPI_KEY per dati live.", True

        try:
            resp = requests.get(
                f"{self.BASE_URL}{endpoint}",
                headers=self._headers(),
                params=clean,
                timeout=self.timeout,
            )
            if resp.status_code == 403:
                return demo_payload, f"Endpoint {endpoint} non disponibile sul piano corrente (403). Mostrati dati demo.", True
            if resp.status_code == 404:
                return demo_payload, f"Risorsa non trovata su {endpoint} (404). Mostrati dati demo.", True
            resp.raise_for_status()
            payload = resp.json()
            if isinstance(payload, dict) and "data" in payload and not payload.get("data"):
                return demo_payload, f"Nessun dato restituito da {endpoint}. Mostrati dati demo.", True
            return payload, None, False
        except requests.RequestException as exc:
            return demo_payload, f"Errore su {endpoint} ({exc}). Mostrati dati demo.", True

    def get_matches(
        self,
        date_str: Optional[str] = None,
        league_id: Optional[int] = None,
        league_name: Optional[str] = None,
        season: Optional[int] = None,
        home_team_id: Optional[int] = None,
        away_team_id: Optional[int] = None,
        home_team_name: Optional[str] = None,
        away_team_name: Optional[str] = None,
        country_code: Optional[str] = None,
        country_name: Optional[str] = None,
        timezone: str = "Europe/Rome",
        limit: int = 100,
        offset: int = 0,
    ) -> Tuple[List[Dict[str, Any]], Optional[str], bool]:
        params = self._clean_params(
            {
                "date": date_str,
                "leagueId": league_id,
                "leagueName": league_name,
                "season": season,
                "homeTeamId": home_team_id,
                "awayTeamId": away_team_id,
                "homeTeamName": home_team_name,
                "awayTeamName": away_team_name,
                "countryCode": country_code,
                "countryName": country_name,
                "timezone": timezone,
                "limit": limit,
                "offset": offset,
            }
        )
        demo_matches = self._demo_matches(target_date=date_str or str(date.today()))
        if not self._has_primary_filter(params, PRIMARY_MATCH_FILTERS):
            return demo_matches, "Serve almeno un parametro primario (es. date, leagueId, teamId). Mostrati match demo.", True

        raw, err, used_demo = self._request("/matches", params=params, demo_payload={"data": demo_matches})
        items = raw.get("data", []) if isinstance(raw, dict) else (raw if isinstance(raw, list) else [])
        if used_demo:
            filtered = [
                m
                for m in demo_matches
                if (not league_id or m.get("league", {}).get("id") == league_id)
                and (not league_name or league_name.strip().lower() in m.get("league", {}).get("name", "").lower())
                and (not home_team_name or home_team_name.strip().lower() in m.get("homeTeam", {}).get("name", "").lower())
                and (not away_team_name or away_team_name.strip().lower() in m.get("awayTeam", {}).get("name", "").lower())
                and (not country_code or country_code.strip().upper() == m.get("country", {}).get("code", "").upper())
            ]
            return filtered or demo_matches, err, True
        return items, err, False

    def get_match_by_id(self, match_id: int) -> Tuple[Dict[str, Any], Optional[str], bool]:
        demo_detail = self._demo_match_details().get(match_id) or self._demo_match_details()[9001]
        raw, err, used_demo = self._request(f"/matches/{match_id}", demo_payload=demo_detail)
        if isinstance(raw, list) and raw:
            raw = raw[0]
        return (raw, err, used_demo) if isinstance(raw, dict) and raw else (demo_detail, err, True)

    def get_match_statistics(self, match_id: int) -> Tuple[List[Dict[str, Any]], Optional[str], bool]:
        demo_stats = self._demo_match_statistics().get(match_id) or self._demo_match_statistics()[9001]
        raw, err, used_demo = self._request(f"/statistics/{match_id}", demo_payload=demo_stats)
        if isinstance(raw, list):
            return raw, err, used_demo
        if isinstance(raw, dict) and isinstance(raw.get("data"), list):
            return raw["data"], err, used_demo
        return demo_stats, err, True

    def get_highlights(
        self,
        match_id: Optional[int] = None,
        date_str: Optional[str] = None,
        league_id: Optional[int] = None,
        league_name: Optional[str] = None,
        timezone: str = "Europe/Rome",
        limit: int = 40,
        offset: int = 0,
    ) -> Tuple[List[Dict[str, Any]], Optional[str], bool]:
        params = self._clean_params(
            {
                "matchId": match_id,
                "date": date_str,
                "leagueId": league_id,
                "leagueName": league_name,
                "timezone": timezone,
                "limit": min(max(limit, 1), 40),
                "offset": offset,
            }
        )
        demo_hl = self._demo_highlights()
        if not self._has_primary_filter(params, PRIMARY_HIGHLIGHT_FILTERS):
            return demo_hl, "Serve almeno un parametro primario per /highlights. Mostrati clip demo.", True

        raw, err, used_demo = self._request("/highlights", params=params, demo_payload={"data": demo_hl})
        items = raw.get("data", []) if isinstance(raw, dict) else []
        if used_demo and match_id:
            by_m = [h for h in demo_hl if h.get("match", {}).get("id") == match_id]
            return by_m or demo_hl, err, True
        return items or demo_hl, err, used_demo

    def get_highlight_geo_restrictions(self, highlight_id: int) -> Tuple[Dict[str, Any], Optional[str], bool]:
        demo_geo = {"state": "No restrictions applied", "allowedCountries": [], "blockedCountries": [], "embeddable": True}
        raw, err, used_demo = self._request(f"/highlights/geo-restrictions/{highlight_id}", demo_payload=demo_geo)
        return (raw, err, used_demo) if isinstance(raw, dict) and raw else (demo_geo, err, True)

    def get_players(self, name: Optional[str] = None, limit: int = 100, offset: int = 0) -> Tuple[List[Dict[str, Any]], Optional[str], bool]:
        params = self._clean_params({"name": name, "limit": limit, "offset": offset})
        demo_players = self._demo_players()
        raw, err, used_demo = self._request("/players", params=params, demo_payload={"data": demo_players})
        items = raw.get("data", []) if isinstance(raw, dict) else []
        if used_demo and name:
            q = name.strip().lower()
            filtered = [p for p in demo_players if q in p.get("name", "").lower() or q in p.get("fullName", "").lower()]
            return filtered or demo_players, err, True
        return items or demo_players, err, used_demo

    def get_player_by_id(self, player_id: int) -> Tuple[Dict[str, Any], Optional[str], bool]:
        demo_prof = self._demo_player_profiles().get(player_id) or next(iter(self._demo_player_profiles().values()))
        raw, err, used_demo = self._request(f"/players/{player_id}", demo_payload=demo_prof)
        if isinstance(raw, list) and raw:
            return raw[0], err, used_demo
        return (raw, err, used_demo) if isinstance(raw, dict) and raw else (demo_prof, err, True)

    def get_player_statistics(self, player_id: int) -> Tuple[Dict[str, Any], Optional[str], bool]:
        demo_st = self._demo_player_statistics().get(player_id) or next(iter(self._demo_player_statistics().values()))
        raw, err, used_demo = self._request(f"/players/{player_id}/statistics", demo_payload=demo_st)
        return (raw, err, used_demo) if isinstance(raw, dict) and raw else (demo_st, err, True)

    def get_team_statistics(self, team_id: int, from_date: str, timezone: str = "Europe/Rome") -> Tuple[List[Dict[str, Any]], Optional[str], bool]:
        params = self._clean_params({"fromDate": from_date, "timezone": timezone})
        demo_st = self._demo_team_statistics().get(team_id) or next(iter(self._demo_team_statistics().values()))
        raw, err, used_demo = self._request(f"/teams/{team_id}/statistics", params=params, demo_payload=demo_st)
        if isinstance(raw, list):
            return raw, err, used_demo
        if isinstance(raw, dict) and isinstance(raw.get("data"), list):
            return raw["data"], err, used_demo
        return demo_st, err, True

    def get_leagues(self, season: Optional[int] = None, league_name: Optional[str] = None, limit: int = 100, offset: int = 0) -> Tuple[List[Dict[str, Any]], Optional[str], bool]:
        params = self._clean_params({"season": season, "leagueName": league_name, "limit": limit, "offset": offset})
        demo_leagues = self._demo_leagues()
        raw, err, used_demo = self._request("/leagues", params=params, demo_payload={"data": demo_leagues})
        items = raw.get("data", []) if isinstance(raw, dict) else []
        return items or demo_leagues, err, used_demo

    def get_standings(self, league_id: int, season: int) -> Tuple[Dict[str, Any], Optional[str], bool]:
        demo_st = self._demo_standings().get(league_id) or next(iter(self._demo_standings().values()))
        raw, err, used_demo = self._request("/standings", params={"leagueId": league_id, "season": season}, demo_payload=demo_st)
        return (raw, err, used_demo) if isinstance(raw, dict) and raw else (demo_st, err, True)

    def get_bookmakers(self, name: Optional[str] = None, limit: int = 20, offset: int = 0) -> Tuple[List[Dict[str, Any]], Optional[str], bool]:
        params = self._clean_params({"name": name, "limit": limit, "offset": offset})
        demo_bm = self._demo_bookmakers()
        raw, err, used_demo = self._request("/bookmakers", params=params, demo_payload={"data": demo_bm})
        items = raw.get("data", []) if isinstance(raw, dict) else []
        return items or demo_bm, err, used_demo

    def get_odds(
        self,
        match_id: Optional[int] = None,
        date_str: Optional[str] = None,
        league_id: Optional[int] = None,
        bookmaker_id: Optional[int] = None,
        odds_type: str = "prematch",
        timezone: str = "Europe/Rome",
        limit: int = 50,
        offset: int = 0,
    ) -> Tuple[List[Dict[str, Any]], Optional[str], bool]:
        params = self._clean_params(
            {
                "matchId": match_id,
                "date": date_str,
                "leagueId": league_id,
                "bookmakerId": bookmaker_id,
                "oddsType": odds_type,
                "timezone": timezone,
                "limit": limit,
                "offset": offset,
            }
        )
        demo_odds = self._demo_odds()
        if not self._has_primary_filter(params, PRIMARY_ODDS_FILTERS):
            return demo_odds, "Serve almeno un parametro primario per /odds (es. matchId o date). Mostrate quote demo.", True

        raw, err, used_demo = self._request("/odds", params=params, demo_payload={"data": demo_odds})
        items = raw.get("data", []) if isinstance(raw, dict) else []
        if used_demo and match_id:
            by_m = [o for o in demo_odds if o.get("matchId") == match_id]
            return by_m or demo_odds, err, True
        return items or demo_odds, err, used_demo

    @staticmethod
    def _demo_matches(target_date: str) -> List[Dict[str, Any]]:
        today_s = target_date or str(date.today())
        tomorrow_s = str(date.today() + timedelta(days=1))
        return [
            {
                "id": 9001,
                "round": "Matchday 14",
                "date": f"{today_s}T20:45:00.000Z",
                "country": {"code": "IT", "name": "Italy"},
                "league": {"id": 101, "season": 2026, "name": "Serie A"},
                "homeTeam": {"id": 11, "name": "Inter"},
                "awayTeam": {"id": 12, "name": "Atalanta"},
                "state": {"description": "Not started", "clock": None, "score": {"current": "0 - 0", "penalties": ""}},
            },
            {
                "id": 9002,
                "round": "Matchday 15",
                "date": f"{today_s}T21:00:00.000Z",
                "country": {"code": "GB", "name": "England"},
                "league": {"id": 102, "season": 2026, "name": "Premier League"},
                "homeTeam": {"id": 21, "name": "Arsenal"},
                "awayTeam": {"id": 22, "name": "Brighton"},
                "state": {"description": "Second half", "clock": 68, "score": {"current": "2 - 0", "penalties": ""}},
            },
            {
                "id": 9003,
                "round": "Matchday 14",
                "date": f"{today_s}T18:30:00.000Z",
                "country": {"code": "ES", "name": "Spain"},
                "league": {"id": 103, "season": 2026, "name": "La Liga"},
                "homeTeam": {"id": 31, "name": "Real Madrid"},
                "awayTeam": {"id": 32, "name": "Girona"},
                "state": {"description": "Finished", "clock": 90, "score": {"current": "3 - 1", "penalties": ""}},
            },
            {
                "id": 9004,
                "round": "Matchday 13",
                "date": f"{tomorrow_s}T19:45:00.000Z",
                "country": {"code": "NL", "name": "Netherlands"},
                "league": {"id": 104, "season": 2026, "name": "Eredivisie"},
                "homeTeam": {"id": 41, "name": "PSV Eindhoven"},
                "awayTeam": {"id": 42, "name": "Ajax"},
                "state": {"description": "Not started", "clock": None, "score": {"current": "0 - 0", "penalties": ""}},
            },
        ]

    @staticmethod
    def _demo_match_details() -> Dict[int, Dict[str, Any]]:
        return {
            9001: {
                "id": 9001,
                "round": "Matchday 14",
                "date": "2026-12-08T20:45:00.000Z",
                "country": {"code": "IT", "name": "Italy"},
                "league": {"id": 101, "season": 2026, "name": "Serie A"},
                "homeTeam": {"id": 11, "name": "Inter"},
                "awayTeam": {"id": 12, "name": "Atalanta"},
                "state": {"description": "Not started", "clock": None, "score": {"current": "0 - 0"}},
                "venue": {"name": "San Siro", "city": "Milan", "country": "Italy", "capacity": "75817"},
                "referee": {"name": "Daniele Orsato", "nationality": "Italy"},
                "forecast": {"status": "Clear night", "temperature": "7.5°C"},
                "predictions": {
                    "prematch": [
                        {
                            "type": "prematch",
                            "modelType": "three-way",
                            "generatedAt": "2026-12-08T08:00:00.000Z",
                            "description": "Inter favorite at home.",
                            "probabilities": {"home": "66.0%", "draw": "19.0%", "away": "15.0%"},
                        }
                    ],
                    "live": [],
                },
                "topPlayers": [
                    {"position": "Forward", "name": "Lautaro Martínez", "statistics": [{"name": "Shots On Target", "value": 3}]},
                    {"position": "Midfielder", "name": "Nicolò Barella", "statistics": [{"name": "Shots On Target", "value": 2}]},
                ],
                "events": [],
                "news": [{"title": "Inter vs Atalanta preview", "url": "https://example.com/news/inter-atalanta", "datePublished": "2026-12-08T07:30:00.000Z"}],
            },
            9002: {
                "id": 9002,
                "round": "Matchday 15",
                "date": "2026-12-08T21:00:00.000Z",
                "country": {"code": "GB", "name": "England"},
                "league": {"id": 102, "season": 2026, "name": "Premier League"},
                "homeTeam": {"id": 21, "name": "Arsenal"},
                "awayTeam": {"id": 22, "name": "Brighton"},
                "state": {"description": "Second half", "clock": 68, "score": {"current": "2 - 0"}},
                "venue": {"name": "Emirates Stadium", "city": "London", "country": "England", "capacity": "60704"},
                "referee": {"name": "Michael Oliver", "nationality": "England"},
                "forecast": {"status": "Overcast", "temperature": "9.0°C"},
                "predictions": {
                    "prematch": [{"type": "prematch", "modelType": "three-way", "probabilities": {"home": "68.0%", "draw": "18.0%", "away": "14.0%"}}],
                    "live": [{"type": "live", "modelType": "three-way", "probabilities": {"home": "89.0%", "draw": "8.0%", "away": "3.0%"}}],
                },
                "topPlayers": [{"position": "Right Winger", "name": "Bukayo Saka", "statistics": [{"name": "Shots On Target", "value": 4}]}],
                "events": [
                    {"time": "23'", "type": "Goal", "player": "Bukayo Saka", "assist": "Martin Ødegaard"},
                    {"time": "54'", "type": "Goal", "player": "Kai Havertz", "assist": "Bukayo Saka"},
                    {"time": "61'", "type": "Yellow Card", "player": "Lewis Dunk", "assist": ""},
                ],
                "news": [],
            },
        }

    @staticmethod
    def _demo_match_statistics() -> Dict[int, List[Dict[str, Any]]]:
        return {
            9001: [
                {
                    "team": {"id": 11, "name": "Inter", "type": "club"},
                    "statistics": [
                        {"displayName": "Possession", "value": 61},
                        {"displayName": "Total Shots", "value": 17},
                        {"displayName": "Shots on Target", "value": 8},
                        {"displayName": "Corners", "value": 7},
                        {"displayName": "Yellow Cards", "value": 2},
                        {"displayName": "Red Cards", "value": 0},
                    ],
                },
                {
                    "team": {"id": 12, "name": "Atalanta", "type": "club"},
                    "statistics": [
                        {"displayName": "Possession", "value": 39},
                        {"displayName": "Total Shots", "value": 11},
                        {"displayName": "Shots on Target", "value": 4},
                        {"displayName": "Corners", "value": 5},
                        {"displayName": "Yellow Cards", "value": 3},
                        {"displayName": "Red Cards", "value": 0},
                    ],
                },
            ],
            9002: [
                {
                    "team": {"id": 21, "name": "Arsenal", "type": "club"},
                    "statistics": [
                        {"displayName": "Possession", "value": 58},
                        {"displayName": "Total Shots", "value": 16},
                        {"displayName": "Shots on Target", "value": 7},
                        {"displayName": "Corners", "value": 8},
                        {"displayName": "Yellow Cards", "value": 1},
                        {"displayName": "Red Cards", "value": 0},
                    ],
                },
                {
                    "team": {"id": 22, "name": "Brighton", "type": "club"},
                    "statistics": [
                        {"displayName": "Possession", "value": 42},
                        {"displayName": "Total Shots", "value": 9},
                        {"displayName": "Shots on Target", "value": 3},
                        {"displayName": "Corners", "value": 4},
                        {"displayName": "Yellow Cards", "value": 2},
                        {"displayName": "Red Cards", "value": 0},
                    ],
                },
            ],
        }

    @staticmethod
    def _demo_highlights() -> List[Dict[str, Any]]:
        return [
            {
                "id": 501,
                "type": "VERIFIED",
                "title": "Real Madrid vs Girona (3-1) - Match Highlights",
                "category": "match-highlights",
                "source": "youtube",
                "channel": "LALIGA EA SPORTS",
                "url": "https://example.com/highlight/501",
                "match": {"id": 9003, "league": {"name": "La Liga"}},
            },
            {
                "id": 502,
                "type": "UNVERIFIED",
                "title": "Arsenal vs Brighton - Goal Clip 23'",
                "category": "goal-clip",
                "source": "twitter",
                "channel": "PremierClips",
                "url": "https://example.com/highlight/502",
                "match": {"id": 9002, "league": {"name": "Premier League"}},
            },
        ]

    @staticmethod
    def _demo_players() -> List[Dict[str, Any]]:
        return [
            {"id": 33401, "name": "Ivan Perišić", "fullName": "Ivan Perišić", "logo": ""},
            {"id": 33402, "name": "Lautaro Martínez", "fullName": "Lautaro Javier Martínez", "logo": ""},
            {"id": 33403, "name": "Bukayo Saka", "fullName": "Bukayo Saka", "logo": ""},
        ]

    @staticmethod
    def _demo_player_profiles() -> Dict[int, Dict[str, Any]]:
        return {
            33401: {
                "id": 33401,
                "name": "Ivan Perišić",
                "fullName": "Ivan Perišić",
                "profile": {
                    "birthDate": "Feb 2, 1989",
                    "birthPlace": "Split",
                    "citizenship": "Croatia",
                    "foot": "both",
                    "height": "1.86 m",
                    "position": {"main": "Right Winger", "secondary": "Left Midfield, Left Winger"},
                    "club": {"current": "PSV Eindhoven", "contractExpiry": "Jun 30, 2027"},
                },
                "injuries": [{"reason": "Knee injury", "season": "2023", "missedGames": 28, "absentDurationInDays": 238}],
                "transfers": [{"from": "Hajduk Split", "to": "PSV Eindhoven", "type": "transfer", "season": "2024/25"}],
                "marketValue": [{"recordedDate": "Dec 2024", "value": 2000000, "currency": "€"}],
            }
        }

    @staticmethod
    def _demo_player_statistics() -> Dict[int, Dict[str, Any]]:
        return {
            33401: {
                "id": 33401,
                "name": "Ivan Perišić",
                "perCompetition": [
                    {
                        "club": "PSV Eindhoven",
                        "type": "national league",
                        "league": "Eredivisie",
                        "season": 2025,
                        "gamesPlayed": 18,
                        "minutesPlayed": 1240,
                        "goals": 6,
                        "assists": 7,
                        "penaltiesScored": 1,
                        "ownGoals": 0,
                        "yellowCards": 2,
                        "secondYellowCards": 0,
                        "redCards": 0,
                        "substitutedIn": 6,
                        "substitutedOut": 8,
                        "cleanSheets": 5,
                        "goalsConceded": 14,
                    }
                ],
                "perClub": [
                    {
                        "club": "Inter Milan",
                        "gamesPlayed": 254,
                        "minutesPlayed": 16940,
                        "goals": 55,
                        "assists": 50,
                        "penaltiesScored": 4,
                        "ownGoals": 2,
                        "yellowCards": 27,
                        "secondYellowCards": 0,
                        "redCards": 1,
                        "substitutedIn": 44,
                        "substitutedOut": 79,
                        "cleanSheets": 0,
                        "goalsConceded": 0,
                    }
                ],
            }
        }

    @staticmethod
    def _demo_team_statistics() -> Dict[int, List[Dict[str, Any]]]:
        return {
            11: [
                {
                    "leagueId": 101,
                    "season": 2026,
                    "leagueName": "Serie A",
                    "total": {"games": {"played": 13, "wins": 10, "draws": 2, "loses": 1}, "goals": {"scored": 31, "received": 10}},
                    "home": {"games": {"played": 7, "wins": 6, "draws": 1, "loses": 0}, "goals": {"scored": 18, "received": 4}},
                    "away": {"games": {"played": 6, "wins": 4, "draws": 1, "loses": 1}, "goals": {"scored": 13, "received": 6}},
                }
            ]
        }

    @staticmethod
    def _demo_leagues() -> List[Dict[str, Any]]:
        return [
            {"id": 101, "name": "Serie A", "country": {"code": "IT", "name": "Italy"}, "seasons": [{"season": 2026}]},
            {"id": 102, "name": "Premier League", "country": {"code": "GB", "name": "England"}, "seasons": [{"season": 2026}]},
            {"id": 103, "name": "La Liga", "country": {"code": "ES", "name": "Spain"}, "seasons": [{"season": 2026}]},
            {"id": 104, "name": "Eredivisie", "country": {"code": "NL", "name": "Netherlands"}, "seasons": [{"season": 2026}]},
        ]

    @staticmethod
    def _demo_standings() -> Dict[int, Dict[str, Any]]:
        return {
            101: {
                "league": {"id": 101, "name": "Serie A", "season": 2026},
                "groups": [
                    {
                        "name": "Serie A - Regular Season",
                        "standings": [
                            {
                                "position": 1,
                                "team": {"id": 11, "name": "Inter"},
                                "points": 32,
                                "total": {"games": 13, "wins": 10, "draws": 2, "loses": 1, "scoredGoals": 31, "receivedGoals": 10},
                            },
                            {
                                "position": 3,
                                "team": {"id": 12, "name": "Atalanta"},
                                "points": 27,
                                "total": {"games": 13, "wins": 8, "draws": 3, "loses": 2, "scoredGoals": 29, "receivedGoals": 15},
                            },
                        ],
                    }
                ],
            }
        }

    @staticmethod
    def _demo_bookmakers() -> List[Dict[str, Any]]:
        return [{"id": 1, "name": "Stake.com"}, {"id": 2, "name": "Betclic"}, {"id": 3, "name": "bet365"}]

    @staticmethod
    def _demo_odds() -> List[Dict[str, Any]]:
        return [
            {
                "matchId": 9001,
                "odds": [
                    {
                        "bookmakerId": 1,
                        "bookmakerName": "Stake.com",
                        "type": "prematch",
                        "market": "Full Time Result",
                        "values": [{"value": "Home", "odd": 1.50}, {"value": "Draw", "odd": 4.30}, {"value": "Away", "odd": 6.20}],
                    },
                    {
                        "bookmakerId": 1,
                        "bookmakerName": "Stake.com",
                        "type": "prematch",
                        "market": "Total Goals",
                        "values": [{"value": "Over 1.5", "odd": 1.22}, {"value": "Over 2.5", "odd": 1.70}],
                    },
                    {
                        "bookmakerId": 3,
                        "bookmakerName": "bet365",
                        "type": "prematch",
                        "market": "Total Corners",
                        "values": [{"value": "Over 8.5", "odd": 1.48}],
                    },
                ],
            },
            {
                "matchId": 9002,
                "odds": [
                    {
                        "bookmakerId": 3,
                        "bookmakerName": "bet365",
                        "type": "live",
                        "market": "Full Time Result",
                        "values": [{"value": "Home", "odd": 1.12}, {"value": "Draw", "odd": 8.50}, {"value": "Away", "odd": 21.00}],
                    }
                ],
            },
        ]


# ---------------- MOTORE PRONOSTICI AD ALTA PROBABILITÀ ----------------

def _parse_pct(val: Any) -> Optional[float]:
    if val is None:
        return None
    try:
        num = float(str(val).replace("%", "").strip())
        return num / 100.0 if num > 1.0 else num
    except ValueError:
        return None


def generate_high_prob_picks(
    match_detail: Dict[str, Any],
    match_stats: List[Dict[str, Any]],
    match_odds_entries: List[Dict[str, Any]],
    min_prob: float = 0.65,
) -> List[Dict[str, Any]]:
    picks: List[Dict[str, Any]] = []
    home_name = match_detail.get("homeTeam", {}).get("name", "Home")
    away_name = match_detail.get("awayTeam", {}).get("name", "Away")
    state_desc = match_detail.get("state", {}).get("description", "")

    preds = match_detail.get("predictions", {}) or {}
    pred_list = (preds.get("live") if ("half" in state_desc.lower() or "in progress" in state_desc.lower()) else None) or preds.get("prematch") or []
    for p in pred_list:
        probs = p.get("probabilities", {}) or {}
        for side, label in [("home", f"{home_name} Vincente (1)"), ("draw", "Pareggio (X)"), ("away", f"{away_name} Vincente (2)")]:
            prob = _parse_pct(probs.get(side))
            if prob is not None and prob >= min_prob:
                picks.append(
                    {
                        "Mercato": "Full Time Result",
                        "Selezione": label,
                        "Probabilità Stimata": round(prob * 100, 1),
                        "Quota Rif.": "-",
                        "Fonte / Motivo": f"Modello {p.get('modelType', 'API')} ({p.get('type', 'prematch')})",
                    }
                )

    total_sot = 0.0
    total_corners = 0.0
    for entry in match_stats or []:
        for st in entry.get("statistics", []) or []:
            key = (st.get("displayName") or st.get("name") or "").strip().lower()
            try:
                val = float(st.get("value", 0))
            except (TypeError, ValueError):
                val = 0.0
            if key == "shots on target":
                total_sot += val
            elif key == "corners":
                total_corners += val

    if total_sot >= 10:
        est_prob = min(0.88, 0.66 + (total_sot - 10) * 0.02)
        if est_prob >= min_prob:
            picks.append(
                {
                    "Mercato": "Total Goals",
                    "Selezione": "Over 1.5 Gol",
                    "Probabilità Stimata": round(est_prob * 100, 1),
                    "Quota Rif.": "-",
                    "Fonte / Motivo": f"Tiri in porta totali: {int(total_sot)}",
                }
            )

    if total_corners >= 11:
        est_prob = min(0.85, 0.65 + (total_corners - 11) * 0.025)
        if est_prob >= min_prob:
            picks.append(
                {
                    "Mercato": "Total Corners",
                    "Selezione": "Over 8.5 Corner",
                    "Probabilità Stimata": round(est_prob * 100, 1),
                    "Quota Rif.": "-",
                    "Fonte / Motivo": f"Corner totali: {int(total_corners)}",
                }
            )

    for m_entry in match_odds_entries or []:
        for odd_block in m_entry.get("odds", []) or []:
            market = odd_block.get("market", "Mercato")
            bm = odd_block.get("bookmakerName", "Bookmaker")
            for val_item in odd_block.get("values", []) or []:
                try:
                    odd_val = float(val_item.get("odd", 0))
                except (TypeError, ValueError):
                    continue
                if odd_val > 1.01:
                    implied = 1.0 / odd_val
                    if implied >= min_prob:
                        sel = str(val_item.get("value", ""))
                        if sel == "Home":
                            sel = f"{home_name} (Home)"
                        elif sel == "Away":
                            sel = f"{away_name} (Away)"
                        picks.append(
                            {
                                "Mercato": market,
                                "Selezione": sel,
                                "Probabilità Stimata": round(implied * 100, 1),
                                "Quota Rif.": f"{odd_val:.2f}",
                                "Fonte / Motivo": f"Quota {bm} ({odd_block.get('type', 'prematch')})",
                            }
                        )

    best: Dict[tuple[str, str], Dict[str, Any]] = {}
    for item in picks:
        k = (item["Mercato"], item["Selezione"])
        if k not in best or item["Probabilità Stimata"] > best[k]["Probabilità Stimata"]:
            best[k] = item

    return sorted(best.values(), key=lambda x: x["Probabilità Stimata"], reverse=True)


def generate_groq_commentary(groq_api_key: str, match_detail: Dict[str, Any], picks: List[Dict[str, Any]]) -> Optional[str]:
    if not groq_api_key.strip():
        return None
    home = match_detail.get("homeTeam", {}).get("name", "Home")
    away = match_detail.get("awayTeam", {}).get("name", "Away")
    league = match_detail.get("league", {}).get("name", "League")
    picks_str = ", ".join([f"{p['Selezione']} ({p['Probabilità Stimata']}%)" for p in picks[:4]]) or "nessun pick sopra soglia"
    prompt = (
        f"Analizza brevemente in italiano il match {home} vs {away} ({league}). "
        f"Pronostici ad alta probabilità: {picks_str}. Sii conciso e oggettivo."
    )
    try:
        resp = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {groq_api_key.strip()}", "Content-Type": "application/json"},
            json={
                "model": "llama-3.3-70b-versatile",
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.3,
                "max_tokens": 200,
            },
            timeout=12,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"].strip()
    except Exception as exc:
        return f"Commento Groq non disponibile: {exc}"


# ---------------- INTERFACCIA STREAMLIT ----------------

with st.sidebar:
    st.title("⚽ QuotaRadar")
    st.caption("Football Analytics • Statistiche • Pronostici")

    sportapi_key = st.text_input("SPORTAPI_KEY (Highlightly)", value=get_secret_or_env("SPORTAPI_KEY"), type="password")
    use_rapidapi = st.checkbox("Usa header RapidAPI", value=get_secret_or_env("HIGHLIGHTLY_USE_RAPIDAPI", "false").lower() == "true")
    odds_api_key = st.text_input("ODDS_API_KEY (opzionale)", value=get_secret_or_env("ODDS_API_KEY"), type="password")
    groq_api_key = st.text_input("GROQ_API_KEY (opzionale)", value=get_secret_or_env("GROQ_API_KEY"), type="password")

    st.divider()
    st.subheader("Filtri Match (/matches)")
    selected_date = st.date_input("Data", value=date.today())
    timezone_str = st.text_input("Timezone", value="Europe/Rome")
    league_filter_name = st.text_input("Campionato (leagueName)", value="")
    team_filter_name = st.text_input("Squadra (home/away)", value="")
    min_prob_pct = st.slider("Soglia minima probabilità (%)", min_value=50, max_value=90, value=65, step=5)
    state_filter = st.multiselect("Stati partita", options=MATCH_STATES, default=[])

client = HighlightlyClient(api_key=sportapi_key, use_rapidapi=use_rapidapi)

matches, matches_err, used_demo_matches = client.get_matches(
    date_str=str(selected_date),
    league_name=league_filter_name.strip() or None,
    home_team_name=team_filter_name.strip() or None,
    timezone=timezone_str.strip() or "Europe/Rome",
)

if team_filter_name.strip() and not used_demo_matches:
    away_matches, _, _ = client.get_matches(
        date_str=str(selected_date),
        league_name=league_filter_name.strip() or None,
        away_team_name=team_filter_name.strip(),
        timezone=timezone_str.strip() or "Europe/Rome",
    )
    seen = {m.get("id") for m in matches}
    for am in away_matches:
        if am.get("id") not in seen:
            matches.append(am)
            seen.add(am.get("id"))

if state_filter:
    matches = [m for m in matches if m.get("state", {}).get("description") in state_filter]

if matches_err:
    st.info(matches_err)

if not matches:
    st.warning("Nessun match trovato con i filtri correnti.")
    st.stop()

match_labels = {
    f"#{m.get('id')} | {m.get('league', {}).get('name', 'League')} — {m.get('homeTeam', {}).get('name', 'Home')} vs {m.get('awayTeam', {}).get('name', 'Away')} [{m.get('state', {}).get('description', '')}]": m
    for m in matches
}
chosen_label = st.selectbox("Seleziona match", options=list(match_labels.keys()))
selected_match = match_labels[chosen_label]
match_id = int(selected_match.get("id", 9001))

match_detail, _, _ = client.get_match_by_id(match_id)
match_stats, stats_err, _ = client.get_match_statistics(match_id)
match_odds, _, _ = client.get_odds(match_id=match_id, date_str=str(selected_date), timezone=timezone_str)

home_name = match_detail.get("homeTeam", {}).get("name", "Home")
away_name = match_detail.get("awayTeam", {}).get("name", "Away")
score_curr = match_detail.get("state", {}).get("score", {}).get("current", "0 - 0")
state_desc = match_detail.get("state", {}).get("description", "N/D")
clock_val = match_detail.get("state", {}).get("clock")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Match", f"{home_name} vs {away_name}")
c2.metric("Stato", f"{state_desc}" + (f" ({clock_val}')" if clock_val is not None else ""))
c3.metric("Risultato", score_curr)
c4.metric("Campionato", match_detail.get("league", {}).get("name", "N/D"))

tab_picks, tab_stats, tab_teams, tab_players, tab_odds_hl = st.tabs(
    [
        "🎯 Pronostici Alta Probabilità",
        "📊 Statistiche & Eventi Match",
        "🏆 Squadre & Classifiche",
        "🏃 Giocatori",
        "💶 Quote, Bookmakers & Highlights",
    ]
)

with tab_picks:
    st.subheader("Pronostici ad alta probabilità")
    picks = generate_high_prob_picks(match_detail, match_stats, match_odds, min_prob=min_prob_pct / 100.0)
    if picks:
        df_picks = pd.DataFrame(picks)
        st.dataframe(df_picks, use_container_width=True, hide_index=True)
        fig = px.bar(
            df_picks,
            x="Selezione",
            y="Probabilità Stimata",
            color="Mercato",
            text="Probabilità Stimata",
            title=f"Probabilità stimate (>= {min_prob_pct}%)",
            range_y=[0, 100],
        )
        fig.update_traces(texttemplate="%{text}%", textposition="outside")
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.warning(f"Nessun pronostico sopra il {min_prob_pct}%. Abbassa la soglia o cambia match.")

    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown("#### Predictions API")
        st.json(match_detail.get("predictions", {}))
    with col_b:
        st.markdown("#### Contesto Match")
        st.json({
            "venue": match_detail.get("venue"),
            "referee": match_detail.get("referee"),
            "forecast": match_detail.get("forecast"),
            "news": match_detail.get("news"),
        })

    if groq_api_key.strip() and st.button("Genera commento AI con Groq"):
        with st.spinner("Elaborazione..."):
            txt = generate_groq_commentary(groq_api_key, match_detail, picks)
        if txt:
            st.success(txt)

with tab_stats:
    st.subheader("Statistiche di Singola Partita (/statistics/{matchId})")
    if stats_err:
        st.caption(stats_err)

    rows_stats: List[Dict[str, Any]] = []
    for entry in match_stats or []:
        t_name = entry.get("team", {}).get("name", "Team")
        for item in entry.get("statistics", []) or []:
            label = item.get("displayName") or item.get("name") or "Metric"
            try:
                fval = float(item.get("value", 0))
            except (TypeError, ValueError):
                fval = 0.0
            rows_stats.append({"Squadra": t_name, "Metrica": label, "Valore": fval})

    if rows_stats:
        df_s = pd.DataFrame(rows_stats)
        st.dataframe(df_s.pivot(index="Metrica", columns="Squadra", values="Valore").fillna(0), use_container_width=True)
        df_chart = df_s[~df_s["Metrica"].str.lower().str.contains("possession")]
        if not df_chart.empty:
            st.plotly_chart(px.bar(df_chart, x="Metrica", y="Valore", color="Squadra", barmode="group"), use_container_width=True)

    c_ev1, c_ev2 = st.columns(2)
    with c_ev1:
        st.markdown("#### Eventi Match")
        events = match_detail.get("events", []) or []
        st.dataframe(pd.DataFrame(events), use_container_width=True, hide_index=True) if events else st.info("Nessun evento.")
    with c_ev2:
        st.markdown("#### Top Players")
        tp = match_detail.get("topPlayers", []) or []
        if tp:
            tp_rows = [
                {
                    "Giocatore": x.get("name"),
                    "Ruolo": x.get("position"),
                    "Stats": ", ".join([f"{s.get('name')}: {s.get('value')}" for s in (x.get("statistics") or [])]),
                }
                for x in tp
            ]
            st.dataframe(pd.DataFrame(tp_rows), use_container_width=True, hide_index=True)
        else:
            st.info("Nessun dato topPlayers.")

with tab_teams:
    st.subheader("Statistiche Squadra & Classifiche")
    col_t1, col_t2 = st.columns(2)
    with col_t1:
        tid = st.number_input("Team ID", min_value=1, value=11, step=1)
        fdate = st.text_input("fromDate (YYYY-MM-DD)", value="2026-08-01")
        if st.button("Carica Team Statistics"):
            t_st, _, _ = client.get_team_statistics(int(tid), fdate.strip(), timezone_str)
            st.session_state["last_team_stats"] = t_st
        for block in st.session_state.get("last_team_stats") or []:
            st.markdown(f"**{block.get('leagueName')} ({block.get('season')})**")
            s_rows = []
            for sk in ["total", "home", "away"]:
                sp = block.get(sk, {}) or {}
                g = sp.get("games", {}) or {}
                gl = sp.get("goals", {}) or {}
                s_rows.append(
                    {
                        "Split": sk,
                        "G": g.get("played", 0),
                        "V": g.get("wins", 0),
                        "P": g.get("draws", 0),
                        "S": g.get("loses", 0),
                        "GF": gl.get("scored", 0),
                        "GS": gl.get("received", 0),
                    }
                )
            st.dataframe(pd.DataFrame(s_rows), use_container_width=True, hide_index=True)

    with col_t2:
        lid = st.number_input("League ID Classifica", min_value=1, value=101, step=1)
        seas = st.number_input("Season", min_value=2000, max_value=2035, value=2026, step=1)
        if st.button("Carica Classifica"):
            st_d, _, _ = client.get_standings(int(lid), int(seas))
            st.session_state["last_standings"] = st_d
        for grp in (st.session_state.get("last_standings") or {}).get("groups", []) or []:
            st.markdown(f"**{grp.get('name', 'Gruppo')}**")
            r_rows = []
            for r in grp.get("standings", []) or []:
                tot = r.get("total", {}) or {}
                r_rows.append(
                    {
                        "Pos": r.get("position"),
                        "Squadra": r.get("team", {}).get("name"),
                        "PT": r.get("points"),
                        "G": tot.get("games"),
                        "V": tot.get("wins"),
                        "P": tot.get("draws"),
                        "S": tot.get("loses"),
                        "GF": tot.get("scoredGoals"),
                        "GS": tot.get("receivedGoals"),
                    }
                )
            if r_rows:
                st.dataframe(pd.DataFrame(r_rows), use_container_width=True, hide_index=True)

with tab_players:
    st.subheader("Giocatori (/players, /players/{id}, /players/{id}/statistics)")
    q_name = st.text_input("Nome giocatore", value="Ivan Perišić")
    if st.button("Cerca Giocatore"):
        p_res, _, _ = client.get_players(name=q_name.strip() or None)
        st.session_state["player_search_results"] = p_res
    p_list = st.session_state.get("player_search_results") or client._demo_players()
    p_opts = {f"{p.get('name')} (ID: {p.get('id')})": int(p.get("id")) for p in p_list if p.get("id")}
    pid = p_opts[st.selectbox("Seleziona giocatore", options=list(p_opts.keys()))]
    prof, _, _ = client.get_player_by_id(pid)
    p_st, _, _ = client.get_player_statistics(pid)
    cp1, cp2 = st.columns(2)
    with cp1:
        st.json(prof)
    with cp2:
        if p_st.get("perCompetition"):
            st.markdown("**Per Competizione**")
            st.dataframe(pd.DataFrame(p_st["perCompetition"]), use_container_width=True, hide_index=True)
        if p_st.get("perClub"):
            st.markdown("**Per Club**")
            st.dataframe(pd.DataFrame(p_st["perClub"]), use_container_width=True, hide_index=True)

with tab_odds_hl:
    st.subheader("Quote, Bookmakers & Highlights")
    co1, co2 = st.columns(2)
    with co1:
        st.markdown("#### Quote Match")
        o_rows = []
        for mo in match_odds or []:
            for blk in mo.get("odds", []) or []:
                for v in blk.get("values", []) or []:
                    o_rows.append(
                        {
                            "Bookmaker": blk.get("bookmakerName"),
                            "Tipo": blk.get("type"),
                            "Mercato": blk.get("market"),
                            "Esito": v.get("value"),
                            "Quota": v.get("odd"),
                        }
                    )
        st.dataframe(pd.DataFrame(o_rows), use_container_width=True, hide_index=True) if o_rows else st.info("Nessuna quota.")
        bms, _, _ = client.get_bookmakers()
        st.write("Bookmakers:", ", ".join([f"{b.get('name')} (#{b.get('id')})" for b in bms]))
        st.write("Mercati:", ", ".join(SUPPORTED_MARKETS))
    with co2:
        st.markdown("#### Highlights")
        hls, _, _ = client.get_highlights(match_id=match_id)
        for h in hls:
            with st.expander(f"{h.get('title')} [{h.get('type', 'N/D')} • {h.get('category', 'other')}]"):
                st.write("Canale:", h.get("channel"), "| Fonte:", h.get("source"))
                if st.button("Geo Restrictions", key=f"g_{h.get('id')}"):
                    geo, _, _ = client.get_highlight_geo_restrictions(int(h.get("id", 501)))
                    st.json(geo)
        with st.expander("Campionati piano Free Highlights"):
            st.dataframe(pd.DataFrame(FREE_PLAN_HIGHLIGHT_LEAGUES, columns=["Paese", "Campionato"]), use_container_width=True, hide_index=True)
