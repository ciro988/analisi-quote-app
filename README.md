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

## Database giocatori WINPULSE

Il pannello **Statistiche giocatori** legge anche il database multi-competizione generato da `scripts/sync_player_stats_api_football.py`. Il workflow `.github/workflows/sync-player-stats.yml` lo aggiorna ogni giorno e può essere avviato manualmente da GitHub Actions.

Per attivarlo, aggiungere il secret di repository **`API_FOOTBALL_KEY`** (Settings → Secrets and variables → Actions). La chiave non va mai inserita nel codice.

Il sincronizzatore usa la stagione `2026` (2026/27) e le competizioni Serie A, Premier League, Liga, Bundesliga, Ligue 1, Champions League, Europa League e Conference League. Il piano gratuito API-Football dichiara 100 richieste/giorno e limita l'endpoint giocatori alle prime tre pagine: il database indica quindi la copertura effettiva per ogni competizione e **non deve essere interpretato come una rosa completa** quando il provider limita le pagine. I campi non forniti restano nulli/N/D.

Statistiche stagionali incluse quando presenti nella risposta: presenze, titolarità, minuti, ruolo, voto, gol, assist, tiri, tiri in porta, cartellini, falli, passaggi, contrasti, intercetti, duelli, dribbling, rigori e dati portiere. xG e altri indicatori non restituiti dal provider non vengono simulati.

