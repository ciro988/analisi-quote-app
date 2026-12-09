# WINPULSE Web

Sito web responsive (non PWA e non applicazione installabile). Si apre come una normale pagina web su telefono, tablet e desktop.

## Pubblicazione GitHub Pages

Il sito statico si trova in `site/`. Il workflow `.github/workflows/deploy-winpulse-web.yml` pubblica questa cartella su GitHub Pages quando viene aggiornato il branch `winpulse-web`.

Se GitHub Pages non è ancora abilitato nel repository, il proprietario deve aprire Settings → Pages e selezionare **GitHub Actions** come Build and deployment. Dopo il primo deploy l'indirizzo sarà:
`https://ciro988.github.io/analisi-quote-app/`

## Dati e limiti della prima versione

- Calendari e risultati: file CSV pubblici Open Matchday, stagione 2026/27.
- Classifiche: ricalcolate nel browser dai risultati conclusi.
- Modello 1X2/gol: Poisson leggero su rendimento casa/trasferta, con campione minimo.
- Quote bookmaker: non lette né inventate; per la schedina si inseriscono manualmente.
- Statistiche giocatori, primo tempo e mercati evento (corner, tiri, cartellini): non ancora collegate al backend web. La pagina dichiara la mancanza invece di inventare valori.
- Archivio persistente e IA conversazionale: richiedono un backend e database, da aggiungere in una fase successiva.

Fonti: Open Matchday (calendari/risultati); 11footy Dataset (statistiche individuali, licenza CC BY-NC 4.0, uso non commerciale e attribuzione).
