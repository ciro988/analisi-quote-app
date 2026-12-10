# WINPULSE — archiviatore web di riserva

Questo progetto è isolato nel branch `reserve-web-archive-bot`: non modifica il sito pubblicato e non viene eseguito da GitHub Actions.

## Cosa fa
- legge pagine HTML pubbliche con richieste HTTP standard (nessuna API);
- estrae testo e link;
- resta sullo stesso host;
- verifica `robots.txt` prima di ogni pagina;
- applica un intervallo minimo di 5 secondi tra le richieste;
- limita le pagine e la dimensione delle risposte;
- salva record JSONL con URL, data di raccolta e testo estratto.

## Limiti deliberati
Non usa login, cookie di sessione, browser automation, CAPTCHA solving, proxy rotation o tecniche per aggirare blocchi. Se un host vieta lo scraping o richiede autorizzazione, non va aggiunto alla allowlist senza il consenso del gestore.

## Diretta.it
I Termini d'uso di Livesport/Diretta.it vietano le richieste automatiche che appesantiscono i server e lo scraping/riutilizzo dei contenuti senza consenso esplicito. Per questo `diretta.it` NON è incluso e non è stato interrogato. Serve un'autorizzazione scritta prima di abilitarlo.

## Esecuzione dopo autorizzazione
```bash
python scripts/web_archive_bot.py --url https://HOST_AUTORIZZATO/ --allow-host HOST_AUTORIZZATO --max-pages 20 --output archive/pages.jsonl
```

## Test offline
```bash
python -m unittest tests.test_web_archive_bot
```
