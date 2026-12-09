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


## WINPULSE v2 rebuild

La nuova interfaccia è disponibile nel ramo `winpulse-rebuild` e si avvia con `streamlit run app.py`.

### Funzioni attualmente implementate nel ramo v2
- Classifiche ricalcolate dai risultati conclusi della fonte CSV pubblica Open Matchday.
- Calendario delle partite per gli otto campionati/coppie di coppe configurati.
- Statistiche squadra con rendimento casa/trasferta e forma recente.
- Modello Poisson con attacco/difesa separati casa/trasferta; richiede almeno tre gare nel contesto casa/trasferta usato.
- Statistiche individuali aggregate dalle presenze effettive del dataset 11footy, quando la release pubblicata contiene la competizione.
- Analisi empirica dei mercati individuali solo con almeno cinque osservazioni valide.
- Schedina manuale da almeno due eventi, con quote inserite dall'utente, quota totale, ritorno lordo e profitto netto teorici.

### Dati giocatori e licenza
La sezione giocatori utilizza il progetto [11footy Dataset](https://github.com/fm-devlab/11footy-dataset), con attribuzione e condizioni CC BY-NC 4.0. Il dataset è destinato a usi non commerciali; i dati possono essere più vecchi della stagione in corso. L'app mostra la release e la sua età e non etichetta dati vecchi come aggiornati. Se la fonte non fornisce statistiche per la competizione richiesta, la sezione resta indisponibile invece di inventare valori.

### Quote e schedina
La schedina manuale non recupera quote dai bookmaker: l'utente inserisce la quota visualizzata dal proprio bookmaker. WINPULSE calcola solo il prodotto delle quote e gli importi teorici. Un collegamento a quote automatiche richiede una fonte con copertura, accesso e condizioni d'uso verificabili.
