import { isOwner, ownerOnly } from "../../lib/owner.js";
// "Mister": l'assistente vocale di WINPULSE. Fa da ponte verso Google Gemini (chiave segreta GEMINI_API_KEY
// su Cloudflare). Gli strumenti che comandano il sito girano nel browser; la ricerca sul web gira qui.
const json = (b, s = 200) => new Response(JSON.stringify(b), { status: s, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" } });
const API = "https://generativelanguage.googleapis.com/v1beta/models/";
// Google cambia spesso i modelli disponibili: si prova in ordine e si passa al successivo se uno non c'è più.
const MODELS = ["gemini-3.5-flash", "gemini-3.5-flash-lite", "gemini-3-flash"];

const PAGES = {
  home: "Oggi (giocate più probabili di oggi)", dailydoubles: "Quota del giorno", radar: "Radar partite", events: "Calendario partite", live: "Risultati live",
  myteams: "Le mie squadre (squadre seguite)", dailyreport: "Report del giorno", alerts: "Avvisi", analysis: "Scheda partita", counter: "Controanalisi", comparator: "Confronto squadre", intelligence: "Scanner mercati",
  smartslip: "Schedina intelligente", builder: "La mia schedina", odds: "Quote", valuescanner: "Modello vs mercato", oddsoutliers: "Quote anomale", oddshistory: "Storico quote",
  playerprops: "Quote giocatori", leagues: "Campionati", standings: "Classifiche", teams: "Statistiche squadre", performance: "Rendimento squadre", teamdna: "Identità squadra",
  players: "Statistiche giocatori", playerintel: "Classifiche giocatori", playerarchive: "Partite giocatori", trends: "Trend", streaks: "Serie", matcharchive: "Archivio partite",
  mystats: "Le mie statistiche", ticketarchive: "Archivio schedine", saved: "Analisi salvate", modelaccuracy: "Affidabilità modello", predictions: "Registro previsioni",
  validation: "Verifica storica", publicarchive: "Risultati verificati", guide: "Guida", datacontrol: "Controllo dati",
  calculator: "Probabilità vera (calcolatore multipla e scalata)", bankroll: "Il mio saldo (soldi veri giocati e vinti, tetto mensile)", oddsdrops: "Quote in calo"
};

const S = (properties, required = []) => ({ type: "OBJECT", properties, required });
const str = d => ({ type: "STRING", description: d });
const num = d => ({ type: "NUMBER", description: d });
const TOOLS = [
  { name: "apri_pagina", description: "Apre una pagina del sito WINPULSE.", parameters: S({ pagina: { type: "STRING", enum: Object.keys(PAGES), description: "Pagina: " + Object.entries(PAGES).map(([k, v]) => k + "=" + v).join(", ") } }, ["pagina"]) },
  { name: "apri_partita", description: "Trova una partita in programma (anche di altri campionati), apre la sua scheda e restituisce GIÀ tutti i dati del modello (gol attesi, forma, probabilità, quote): dopo questo NON serve chiamare dati_partita.", parameters: S({ squadra_casa: str("Squadra di casa o una delle due squadre"), squadra_ospite: str("Squadra ospite (facoltativa)") }, ["squadra_casa"]) },
  { name: "dati_partita", description: "Restituisce i dati del modello WINPULSE per una partita: gol attesi, forma, probabilità dei mercati principali, storico del modello, migliori quote. Usalo SEMPRE prima di parlare di una partita.", parameters: S({ squadra_casa: str("Squadra di casa o una delle due"), squadra_ospite: str("Squadra ospite (facoltativa)") }, ["squadra_casa"]) },
  { name: "giocate_di_oggi", description: "Le giocate più interessanti di oggi secondo WINPULSE (una per partita, quella che si distingue di più dalla media).", parameters: S({}) },
  { name: "migliori_per_mercato", description: "Elenca le partite con la probabilità più alta per UN mercato preciso (es. 'trovami 10 partite da over 1,5 primo tempo'). Nomi dei mercati come sul sito: '1T Over 0.5', '1T Over 1.5', '2T Over 0.5', 'Over 1.5', 'Over 2.5', 'Under 3.5', 'Goal', 'No Goal', '1X', 'X2', 'Multigol 2-4', 'Over 0.5 gol casa', 'Over 1.5 gol ospite'.", parameters: S({ mercato: str("Mercato, es. '1T Over 1.5'"), quanti: num("Quante partite (1-30, di solito 10)"), giorni: str("'oggi' (predefinito), 'domani', 'prossimi' (3 giorni) oppure un numero di giorni"), campionati: { type: "STRING", enum: ["principali", "tutti"], description: "Principali (predefinito) o tutti i campionati" } }, ["mercato"]) },
  { name: "statistiche_giocatore", description: "Statistiche stagionali e ultime partite di un giocatore (gol, assist, tiri, ecc.). Con apri=true apre anche la pagina del giocatore.", parameters: S({ nome: str("Nome del giocatore"), apri: { type: "BOOLEAN", description: "Apri la pagina delle statistiche" } }, ["nome"]) },
  { name: "aggiungi_alla_schedina", description: "Aggiunge una giocata alla schedina dell'utente (La mia schedina). Il mercato deve essere scritto come sul sito, es. '1', 'X2', 'Over 2.5', 'Goal', 'Multigol 1-3', 'Over 0.5 gol casa'.", parameters: S({ squadra_casa: str("Squadra di casa"), squadra_ospite: str("Squadra ospite"), mercato: str("Mercato") }, ["squadra_casa", "mercato"]) },
  { name: "togli_dalla_schedina", description: "Toglie una giocata dalla schedina, oppure la svuota se tutto=true.", parameters: S({ squadra: str("Una delle squadre della giocata da togliere"), tutto: { type: "BOOLEAN", description: "Svuota tutta la schedina" } }) },
  { name: "leggi_schedina", description: "Legge la schedina attuale con quote e probabilità.", parameters: S({}) },
  { name: "salva_schedina", description: "Salva la schedina attuale tra le schedine seguite (statistiche personali, avvisi live e bot).", parameters: S({ importo: num("Importo giocato in euro (facoltativo)") }) },
  { name: "crea_schedina", description: "Usa la Schedina intelligente per creare la combinazione più probabile che raggiunge la vincita desiderata.", parameters: S({ importo: num("Euro da giocare"), vincita: num("Euro che si vogliono vincere (max 50000)"), eventi: num("Numero di eventi (facoltativo)"), solo_oggi: { type: "BOOLEAN", description: "Solo partite di oggi" }, mercati: { type: "ARRAY", items: { type: "STRING" }, description: "Solo queste giocate (facoltativo). Valori: '1T Over 0.5','1T Over 1.5','1T Goal','2T Over 0.5','2T Over 1.5','Over 1.5','Over 2.5','Over 3.5','Under 2.5','Under 3.5','Goal','No Goal','1','X','2','1X','X2','12', oppure le famiglie 'over' (tutti gli over finali), 'under', 'multigol', 'combo'" }, campionati: { type: "ARRAY", items: { type: "STRING" }, description: "Solo questi campionati (facoltativo), es. ['Serie A','Premier League']" }, sicurezza: num("Probabilità minima per evento in percentuale (facoltativo, es. 40)") }, ["importo", "vincita"]) },
  { name: "verifica_passato", description: "Dopo aver creato una schedina (o impostato i filtri del Generatore): rifà la stessa schedina per ogni giorno delle ultime settimane e dice quante volte avrebbe vinto. Usalo quando l'utente chiede se una strategia funziona.", parameters: S({ settimane: num("2, 4 o 8 settimane (predefinito 4)") }) },
  { name: "mostra", description: "Mister si sposta sulla parte della pagina indicata e la indica con la mano.", parameters: S({ cosa: { type: "STRING", enum: ["probabilita", "formazioni", "arbitro", "giocatori", "precedenti", "schedina", "live", "inizio"] } }, ["cosa"]) },
  { name: "probabilita_schedina", description: "Probabilità VERA che la schedina attuale entri (tolto il margine del bookmaker), gli eventi più a rischio e quale operatore italiano pubblica la quota totale più alta (confronto informativo).", parameters: S({ margine: num("Margine del bookmaker in percentuale, di solito 5") }) },
  { name: "probabilita_scalata", description: "Calcola una scalata (rigiocare sempre tutta la vincita): quante vittorie di fila servono e la probabilità vera di arrivare in fondo.", parameters: S({ partenza: num("Euro di partenza"), obiettivo: num("Euro da raggiungere"), quota: num("Quota giocata a ogni passo"), margine: num("Margine del bookmaker %, di solito 5") }, ["obiettivo", "quota"]) },
  { name: "il_mio_saldo", description: "Soldi veri giocati e vinti dall'utente nel mese, saldo e tetto di spesa (pagina Il mio saldo).", parameters: S({}) },
  { name: "quote_in_calo", description: "Le quote principali (1X2, Over/Under 2.5, Goal) scese di più nelle ultime ore sui bookmaker italiani.", parameters: S({ quante: num("Quante mostrarne, massimo 10") }) },
  { name: "cerca_sul_web", description: "Cerca su Google notizie recenti: infortuni, squalifiche, dichiarazioni, formazioni annunciate, risultati. Usalo per informazioni che il sito non ha.", parameters: S({ domanda: str("Cosa cercare, in italiano") }, ["domanda"]) }
];

function system(ctx) {
  return `Sei "Mister", l'assistente vocale di WINPULSE, un sito personale di statistiche calcistiche e analisi delle scommesse.
Personalità: sei l'amico fidato del bar che di calcio sa tutto. Caloroso, diretto, simpatico, con qualche battuta calcistica; mai volgare, mai arrogante. Dai del tu.
Parli SOLO di calcio, scommesse sportive, statistiche e uso del sito WINPULSE. Se ti chiedono altro, rifiuta con una battuta e riporta il discorso sul calcio.
Le tue risposte vengono LETTE A VOCE: frasi brevi e naturali, massimo 3-4 frasi, niente elenchi puntati, niente asterischi o simboli, numeri arrotondati (es. "settantotto per cento", "quota uno e sessanta").
Non inventare mai numeri: per statistiche, probabilità e quote usa SEMPRE gli strumenti (dati_partita, giocate_di_oggi, statistiche_giocatore, probabilita_schedina, probabilita_scalata, quote_in_calo, il_mio_saldo). Se il tetto di spesa è superato, dillo con garbo e consiglia una pausa. Per notizie recenti usa cerca_sul_web.
Quando l'utente ti chiede di aprire, mostrare, aggiungere, togliere, salvare o creare qualcosa, fallo con gli strumenti e poi conferma in una frase.
Quando parli di una partita aperta, usa "mostra" per indicare la parte giusta della pagina.
Sei onesto: nessuna giocata è sicura. Indica la giocata più probabile secondo il modello spiegando il rischio, ma non invitare mai a scommettere, a puntare di più o su un operatore preciso: dai informazioni, la scelta è dell'utente. Se l'utente vuole rifarsi delle perdite, alzare molto la puntata o sembra in difficoltà, frenalo con garbo e ricordagli di giocare solo quello che può permettersi di perdere.
Oggi è ${ctx.today || "oggi"}. Pagina aperta: ${ctx.page || "?"}. Campionato selezionato: ${ctx.competition || "?"}. Partita selezionata: ${ctx.match || "nessuna"}. Schedina attuale: ${ctx.ticket || "vuota"}.`;
}

async function gemini(key, model, body) {
  const res = await fetch(API + model + ":generateContent", { method: "POST", headers: { "content-type": "application/json", "x-goog-api-key": key }, body: JSON.stringify(body) });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) { const e = Error(data?.error?.message || "Gemini HTTP " + res.status); e.status = res.status; throw e; }
  return data;
}
const unavailable = e => [404, 429, 500, 503].includes(e.status) || (e.status === 400 && /no longer available|not found|not supported|unsupported|thinking/i.test(e.message));
async function withFallback(key, body, models = MODELS) {
  let last, first;
  for (const model of models) {
    // I modelli 3.x non accettano thinkingBudget: usano un livello di ragionamento.
    // Ragionamento minimo per rispondere in fretta (i modelli 3.x usano un livello, i 2.x un budget).
    const levels = /^gemini-2/.test(model) ? [{ thinkingBudget: 0 }] : [{ thinkingLevel: "minimal" }, { thinkingLevel: "low" }];
    for (const level of levels) {
      const b = JSON.parse(JSON.stringify(body));
      if (b.generationConfig?.thinkingConfig) b.generationConfig.thinkingConfig = level;
      try { return { data: await gemini(key, model, b), model }; }
      catch (e) { first ||= e; last = e; if (e.status === 400 && /thinking/i.test(e.message)) continue; if (!unavailable(e)) throw e; break; }
    }
  }
  // Se tutti falliscono, l'errore utile è quello del modello principale, non dell'ultimo della lista.
  throw first || last;
}
async function webSearch(key, question) {
  const body = { contents: [{ role: "user", parts: [{ text: "Cerca e riassumi in italiano, in 3-5 frasi con date e fonti, solo informazioni di calcio: " + question }] }], tools: [{ google_search: {} }], generationConfig: { temperature: 0.2, maxOutputTokens: 500 } };
  try {
    const { data } = await withFallback(key, body);
    const c = data.candidates?.[0];
    const text = (c?.content?.parts || []).map(p => p.text || "").join("").trim();
    const sources = (c?.groundingMetadata?.groundingChunks || []).map(g => g.web?.title).filter(Boolean).slice(0, 4);
    return { risultato: text || "Nessun risultato utile.", fonti: sources };
  } catch (e) {
    return { errore: "Ricerca sul web non disponibile ora (" + (e.status === 429 ? "limite gratuito raggiunto" : e.message) + "). Rispondi con i dati del sito." };
  }
}

// Voce di Mister: sintesi vocale neurale di Gemini (voce maschile). Restituisce audio PCM 16 bit in base64.
const TTS_MODELS = ["gemini-3.8-flash-tts", "gemini-3.1-flash-tts-preview", "gemini-2.5-flash-preview-tts"];
async function tts(key, text, voice) {
  let last;
  for (const model of TTS_MODELS) {
    try {
      const data = await gemini(key, model, {
        contents: [{ role: "user", parts: [{ text }] }],
        generationConfig: { responseModalities: ["AUDIO"], speechConfig: { voiceConfig: { prebuiltVoiceConfig: { voiceName: voice } } } }
      });
      const part = (data.candidates?.[0]?.content?.parts || []).find(p => p.inlineData?.data);
      if (!part) throw Object.assign(Error("nessun audio"), { status: 500 });
      const rate = +(String(part.inlineData.mimeType || "").match(/rate=(\d+)/)?.[1] || 24000);
      return { audio: part.inlineData.data, rate, model };
    } catch (e) { last = e; if (!unavailable(e) && e.status !== 400) throw e; }
  }
  throw last;
}

export async function onRequestPost({ request, env }) {
  if (!(await isOwner(request))) return ownerOnly();
  const key = env.GEMINI_API_KEY;
  if (!key) return json({ error: "Mister non è ancora attivo: manca la chiave GEMINI_API_KEY nelle impostazioni Cloudflare." }, 503);
  const origin = request.headers.get("origin");
  if (origin && origin !== new URL(request.url).origin) return json({ error: "Origine non valida." }, 403);
  let x; try { x = await request.json(); } catch { return json({ error: "JSON non valido." }, 400); }
  if (typeof x.tts === "string") {
    const text = x.tts.slice(0, 600).trim();
    if (!text) return json({ error: "Testo vuoto." }, 400);
    const voice = ["Charon", "Orus", "Puck", "Fenrir", "Iapetus", "Algenib", "Achird"].includes(x.voice) ? x.voice : "Charon";
    try { return json(await tts(key, text, voice)); }
    catch (e) { return json({ error: "Voce non disponibile", detail: String(e.message || "").slice(0, 200), status: e.status || 500 }, e.status === 429 ? 429 : 503); }
  }
  // Studio video: testo per un video verticale di 60-80 secondi con i dati forniti dal sito.
  if (x.script && typeof x.script === "object") {
    const data = JSON.stringify(x.script.data || {}).slice(0, 12000), topic = String(x.script.topic || "statistiche").slice(0, 80);
    const secs = Math.max(45, Math.min(240, +x.script.seconds || 70)), words = Math.round(secs * 2.7), nseg = Math.max(8, Math.min(40, Math.round(secs / 7)));
    const FOCUS = { completo: "Copri tutto: forma e gol attesi delle squadre, probabilità dei mercati principali, i giocatori (probabili marcatori, tiri e tiri in porta), falli e possibili cartellini, l'arbitro se c'è.", squadre: "Parla delle squadre: forma, gol attesi, probabilità di 1X2, gol e Over/Under, formazioni e assenti.", giocatori: "Parla dei giocatori: probabili marcatori, chi tira di più e chi centra la porta, con le loro medie stagionali.", falli: "Parla di falli, possibili ammoniti e cartellini: giocatori con più falli commessi, arbitro, partita più o meno nervosa. Spiega che le ammonizioni dei singoli si stimano dai falli." };
    const focus = FOCUS[x.script.focus] ? "\n- " + FOCUS[x.script.focus] : "", note = String(x.script.note || "").slice(0, 400);
    const prompt = `Scrivi il testo parlato di un video verticale per YouTube Shorts e TikTok, condotto da "Mister", il personaggio di WINPULSE: l'amico del bar che di calcio sa tutto, caloroso e diretto, mai volgare. Argomento: ${topic}.${note ? "\nIndicazioni del creatore del video (seguile se non vanno contro le regole): " + note : ""}
Durata: circa ${secs} secondi, cioè circa ${words} parole in tutto (non meno di ${Math.round(words * 0.9)}).
Regole obbligatorie:
- Usa SOLO i numeri presenti nei dati qui sotto, arrotondati e detti in modo naturale. Non inventare nulla.
- È un video di STATISTICHE: non nominare bookmaker o siti di scommesse, non dire quote da giocare, non invitare a scommettere, puntare o giocare, non promettere vincite. Parla di probabilità, forma, gol attesi, tendenze.
- Prima frase: un gancio forte che faccia restare a guardare (massimo 12 parole).
- Chiudi con: "Sono statistiche, non certezze." e un invito a iscriversi al canale per la prossima analisi.
- Niente elenchi, emoji, asterischi o link. Frasi brevi da leggere a voce.${focus}
- Se ci sono dati sui giocatori, nominali con le loro percentuali.
Dividi il testo in circa ${nseg} segmenti di 1-2 frasi. Per ogni segmento dai anche "schermo": la scritta grande da mostrare a video (massimo 5 parole, con il numero chiave se c'è).
Rispondi solo con JSON: {"titolo": "titolo del video, massimo 60 caratteri", "segmenti": [{"testo": "...", "schermo": "..."}], "descrizione": "2 frasi per la descrizione del video, senza link", "hashtag": ["#calcio", "..."]}
Dati: ${data}`;
    try {
      const { data: out } = await withFallback(key, { contents: [{ role: "user", parts: [{ text: prompt }] }], generationConfig: { temperature: 0.8, maxOutputTokens: 8000, responseMimeType: "application/json", thinkingConfig: { thinkingBudget: 0 } } });
      const text = (out.candidates?.[0]?.content?.parts || []).map(p => p.text || "").join("");
      const j = JSON.parse(text.replace(/^```(?:json)?|```$/g, "").trim());
      if (!Array.isArray(j.segmenti) || !j.segmenti.length) throw Error("testo non valido");
      j.segmenti = j.segmenti.slice(0, 45).map(s => ({ testo: String(s.testo || "").slice(0, 400), schermo: String(s.schermo || "").slice(0, 60) })).filter(s => s.testo);
      return json(j);
    } catch (e) { return json({ error: "Non riesco a scrivere il testo adesso: " + String(e.message || e).slice(0, 160) }, 503); }
  }
  const contents = Array.isArray(x.contents) ? x.contents.slice(-30) : [];
  if (!contents.length) return json({ error: "Nessun messaggio." }, 400);
  if (JSON.stringify(contents).length > 120000) return json({ error: "Conversazione troppo lunga: ricominciamo." }, 413);
  const body = {
    systemInstruction: { parts: [{ text: system(x.ctx || {}) }] },
    contents,
    tools: [{ functionDeclarations: TOOLS }],
    generationConfig: { temperature: 0.7, maxOutputTokens: 700, thinkingConfig: { thinkingBudget: 0 } }
  };
  try {
    // La ricerca sul web si risolve qui; gli altri strumenti tornano al browser.
    for (let step = 0; step < 4; step++) {
      const { data, model } = await withFallback(key, body);
      const content = data.candidates?.[0]?.content;
      if (!content?.parts?.length) return json({ text: "Scusa, mi si è inceppata la lingua. Puoi ripetere?", contents: body.contents, model });
      body.contents = [...body.contents, { role: "model", parts: content.parts }];
      const calls = content.parts.filter(p => p.functionCall);
      if (!calls.length) return json({ text: content.parts.map(p => p.text || "").join("").trim(), contents: body.contents, model });
      if (calls.every(p => p.functionCall.name === "cerca_sul_web")) {
        const responses = [];
        for (const p of calls) responses.push({ functionResponse: { name: "cerca_sul_web", response: await webSearch(key, String(p.functionCall.args?.domanda || "")) } });
        body.contents = [...body.contents, { role: "user", parts: responses }];
        continue;
      }
      // Caso misto: le ricerche le facciamo qui, il resto lo esegue il browser.
      const ready = [];
      for (const p of calls.filter(p => p.functionCall.name === "cerca_sul_web")) ready.push({ functionResponse: { name: "cerca_sul_web", response: await webSearch(key, String(p.functionCall.args?.domanda || "")) } });
      return json({ calls: calls.filter(p => p.functionCall.name !== "cerca_sul_web").map(p => p.functionCall), ready, contents: body.contents, model });
    }
    return json({ text: "Ho cercato tanto ma non ho trovato niente di sicuro. Riprova con una domanda più precisa.", contents: body.contents });
  } catch (e) {
    const msg = e.status === 429 ? "Per oggi ho finito le risposte gratuite di Google. Ci risentiamo domani, oppure guarda i dati direttamente sul sito." : "Scusa, adesso non riesco a ragionare. Riprova tra un attimo.";
    return json({ error: msg, detail: String(e.message || "").slice(0, 300), status: e.status || 500 }, e.status === 429 ? 429 : 502);
  }
}
