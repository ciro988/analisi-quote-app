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
