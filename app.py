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


@st.cache_data(ttl=900, show_spinner=False)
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

