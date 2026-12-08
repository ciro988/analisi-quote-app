# QuoteRadar

QuoteRadar is a Streamlit football analysis app. The goal is to compare available match, team and player data and present a small shortlist of evidence-based selections.

## Current prediction engine

- Full-time 1X2, goal totals and both-teams-to-score estimates use an independent Poisson model.
- Team scoring and conceding rates come from the selected competition's season standings.
- The model requires at least five played matches for both teams and actual goals-for/goals-against values.
- The automatic shortlist shows at most four distinct matches and only selections above its configured probability threshold.
- Markets that need unavailable event-level/player-level inputs are marked as unavailable; they are not assigned invented percentages.
- The displayed probability is a model estimate, not a guarantee or a historically calibrated win rate. "Fair odds" are the inverse of that estimate and are not bookmaker odds.

## Data providers

Configure the required API keys in the Streamlit deployment secrets. The app can use API-Football, SportAPI, Highlightly and The Odds API depending on which keys are configured. Never commit API keys to this repository.

## Run locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Tests

```bash
python -m unittest discover -s tests -v
python -m py_compile app.py prediction_engine.py scripts/sync_sofascore.py
```


## Alternative data provider: Football Charts

Set `FOOTBALL_CHARTS_API_KEY` in Streamlit Secrets to enable the fallback provider for supported competitions. The app currently maps Serie A, Serie B, Premier League, Championship, La Liga, Bundesliga, 2. Bundesliga, Ligue 1, Eredivisie and Primeira Liga.

The provider supplies CSV endpoints for current-season tables, fixtures and results. The app caches responses for 15 minutes and normalizes season labels (for example `2026/27` to `2026-2027`). A free key is intended for private/personal projects and requires attribution; check the provider's current terms before making this app public or sharing access. Without a key, requests use the provider's lower anonymous daily limit.

Add the secret in Streamlit as:

```toml
FOOTBALL_CHARTS_API_KEY = "your_key_here"
```


## Brand
WINPULSE — Football Intelligence. Piattaforma di analisi calcistica con dati verificabili, statistiche di squadra e giocatori e copertura dei principali campionati europei. Le informazioni statistiche non costituiscono garanzie di risultato né consigli di scommessa.
