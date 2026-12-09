# WINPULSE — Football Intelligence

WINPULSE è una piattaforma gratuita di analisi calcistica. Questa versione viene sviluppata sul ramo `winpulse-rebuild`, separatamente dall'applicazione precedente.

## Avvio

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

## Funzioni presenti

- **Classifiche:** ricalcolate dai risultati conclusi disponibili nella fonte CSV.
- **Campionati:** calendario e risultati per Serie A, Premier League, Bundesliga, La Liga, Ligue 1, Champions League, Europa League e Conference League.
- **Statistiche squadre:** rendimento casa/trasferta, forma recente, gol medi e statistiche corner quando pubblicate dal dataset 11footy.
- **Statistiche giocatori:** presenze, titolarità, subentri, minuti medi, gol/90, assist/90, tiri, cartellini e altre metriche solo se pubblicate dal dataset.
- **Analisi giocatori:** mercati empirici soltanto quando è disponibile un campione minimo; nessun dato mancante viene trasformato in zero.
- **Bolla automatica:** scansione dei calendari delle otto competizioni supportate, selezione di mercati con campione casa/trasferta sufficiente e spiegazione dei fattori statistici. Quote bookmaker inserite dall'utente.
- **Pronostici:** modello Poisson illustrativo con rendimento casa/trasferta; non è una previsione calibrata e non garantisce esiti.
- **Schedina manuale:** da 2 a 10 eventi; le quote sono inserite dall'utente e i calcoli restituiscono importi teorici.
- **Archivio schedine:** salvataggio nella sessione, esportazione/importazione JSON e verifica degli esiti rispetto ai risultati finali della fonte. L'archivio non è conservato automaticamente tra sessioni: esportare il JSON per conservarlo.

## Fonti e limiti dei dati

### Calendari e risultati
Fonte pubblica [Open Matchday](https://github.com/oladeeayo/open-matchday). I file sono letti direttamente dal repository pubblico; copertura e aggiornamento dipendono dalla pubblicazione della fonte.

### Statistiche individuali
Fonte [11footy Dataset](https://github.com/fm-devlab/11footy-dataset), distribuita con licenza CC BY-NC 4.0. È richiesto l'uso non commerciale e l'attribuzione. La release utilizzata e la sua data vengono mostrate nell'app; se i dati sono vecchi, l'app lo segnala. Non tutte le competizioni o stagioni hanno necessariamente copertura individuale.

### Quote
La schedina non finge di leggere quote live dai bookmaker: l'utente inserisce le quote realmente visualizzate dal proprio operatore. Quote teoriche del modello e quote bookmaker sono concetti distinti.

## Pubblicazione di una seconda app Streamlit

Per provare la nuova versione senza modificare quella esistente, creare una nuova app su [Streamlit Community Cloud](https://share.streamlit.io/), scegliendo:

- Repository: `ciro988/analisi-quote-app`
- Branch: `winpulse-rebuild`
- Main file path: `app.py`
- URL suggerito: `winpulse-test` (se disponibile)

La vecchia app sul ramo `main` resta separata. Dopo il primo deploy, i commit sul ramo `winpulse-rebuild` aggiornano la nuova app.

## Test

```bash
python -m unittest discover -s tests -p 'test_winpulse_v2*.py' -v
python -m compileall -q app.py winpulse tests
```

WINPULSE è gratuita e non richiede registrazione. Le statistiche sono strumenti informativi: nessuna analisi garantisce una vincita. Gioca responsabilmente.
