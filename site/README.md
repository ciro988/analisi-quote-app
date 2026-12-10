# WINPULSE Web

Sito web responsive per desktop e smartphone, con supporto PWA: su Android si può aggiungere alla schermata Home dal menu del browser. Non richiede un'app nativa o un account utente.

## Pubblicazione

Il contenuto del sito è nella cartella `site/`. Il branch `winpulse-web` è collegato a Cloudflare Pages; la pubblicazione avviene tramite l'integrazione Git di Cloudflare. Il workflow GitHub Actions di validazione controlla gli asset, la sintassi JavaScript, il manifest e il service worker, ma non sostituisce il controllo del deployment Cloudflare.

Indirizzo pubblico: https://winpulse.pages.dev/

## Funzioni presenti

- Fixture Scout: scanner multi-competizione basato sulle frequenze storiche e sui campioni disponibili.
- Player Props Finder: incrocio fra mercati giocatore ODSS e statistiche 11footy; mostra solo prezzi restituiti dal feed, con avviso di obsolescenza dell'archivio.\n- Value Bet Scanner: confronta le probabilità Poisson con le probabilità bookmaker depurate dal margine quando il feed fornisce tutti gli esiti; calcola edge ed EV teorico sulla migliore quota reale disponibile.\n- Probability Engine sperimentale: affianca al Poisson un modello empirico casa/trasferta con prior del campionato e confronto combinato 50/50; non è ancora calibrato e non alimenta il Value Bet Scanner.
- Match Center: calendario aggregato dei prossimi 14 giorni con accesso alla scheda analitica completa.
- Avvisi intelligenti: regole statistiche salvate localmente e notifiche del browser mentre WINPULSE è aperto; non è ancora un servizio push in background.

- Panoramica, calendario e classifiche per Serie A, Premier League, Bundesliga, La Liga, Ligue 1, Champions League, Europa League e Conference League.
- Statistiche squadre: forma ultime 5, split casa/trasferta, gol, clean sheet, entrambe a segno, Over 2.5 e medie di corner, tiri in porta e cartellini quando pubblicate.
- Statistiche giocatori: presenze, minuti, gol, assist, tiri, tiri in porta, ammonizioni, falli e altre metriche disponibili; medie stagione, casa/trasferta, ultime 5/10 e per 90 minuti.
- Archivio storico partita: risultati FT/HT, stadio, arbitro, spettatori, statistiche squadre e giocatori, formazioni, eventi e tiri/xG quando presenti nella release.
- Analisi partita: Poisson per gol e 1X2; frequenze storiche smussate per corner, tiri, tiri in porta, falli e ammonizioni; medie descrittive per mercato.
- Calendario aggregato dei prossimi 3 giorni.
- Generatore automatico che scansiona le competizioni supportate e filtra i mercati per categoria; mercati giocatori esclusi finché non è disponibile una titolarità affidabile.
- Schedina manuale con quote inserite dall'utente e calcolo aritmetico del ritorno teorico.
- Backtest cronologico 1X2, Over 2.5 e primo tempo che usa solo partite con data precedente a quella valutata.\n- Model Accuracy Lab: Brier Score, Log Loss e fasce descrittive di calibrazione sulle previsioni registrate e verificate.
- Service worker per cache della shell e dei dati statici già visitati.

## Fonti, aggiornamento e licenze

- **Open Matchday**: calendari, risultati e statistiche di gara 2026/27 in CSV. La repository dichiara aggiornamento giornaliero e uso gratuito non commerciale; verificare sempre il README e la licenza della fonte prima di riutilizzare i dati.
- **11footy Dataset**: archivio giocatori e partite. Licenza **CC BY-NC 4.0**: attribuzione obbligatoria e uso non commerciale. Il feed disponibile al momento della generazione indicava la release `11footy-2026-11-10`; la pipeline gira ogni 6 ore ma non può rendere più recente una release che il provider non ha pubblicato.

## Limiti da non nascondere

- Gli avvisi intelligenti della prima versione controllano le regole mentre il sito è aperto e visibile; non inviano notifiche quando il browser è chiuso.
- Player Props Finder dipende dalla disponibilità effettiva dei mercati giocatore nel feed ODSS e dalla freschezza dei dati 11footy; non inventa prezzi e non certifica titolarità.

- Le percentuali Poisson sono stime statistiche, non certezze e non probabilità calibrate. Il modello combinato è sperimentale e non ha ancora un backtest dedicato. Il backtest è diagnostico, non dimostra redditività.
- Il feed ODSS fornisce quote prematch. Il Value Bet Scanner confronta soltanto mercati con prezzi reali completi e probabilità normalizzabili; non considera correlazioni, limiti bookmaker o movimenti successivi.\n- API-Football è attualmente verificata solo tramite endpoint di autenticazione; fixture, infortuni, formazioni ufficiali/probabili e notizie live non sono ancora integrate nel modello.
- Le statistiche individuali storiche non confermano che un giocatore sarà titolare. Per questo non vengono trasformate automaticamente in pronostici marcatori/ammoniti.
- La probabilità di una multipla non viene calcolata come prodotto ingenuo: gli eventi possono essere correlati.
- La cache offline conserva la shell e i dati statici già scaricati; i CSV live esterni richiedono connessione.
- Se una statistica non è pubblicata o il campione è insufficiente, WINPULSE mostra N/D o non genera la proposta.

## Sviluppo e controlli

Dopo ogni modifica al branch `winpulse-web`, controllare:
1. workflow GitHub Actions `Validate WINPULSE website for Cloudflare Pages`;
2. workflow `WINPULSE rebuild tests`;
3. deployment effettivo nella dashboard Cloudflare Pages;
4. sito da smartphone e desktop, inclusi menu, selettori e dati.
