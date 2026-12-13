// "Chiedi a Mister": chat scritta che risponde con schede per partita e crea la schedina con un tocco.
// Le domande più comuni si calcolano nel sito (veloci, senza limiti); le altre passano a Mister (Gemini).
import { tools, findFixture, datiFor, context } from "./mister-tools.mjs";
import { playerData } from "./studio.mjs";

const W = window, st = () => W.__wp.state, C = () => W.__wp.C;
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const today = () => W.romeToday();
const addDay = i => new Date(new Date(today() + "T12:00:00Z").getTime() + i * 864e5).toISOString().slice(0, 10);
const SUGGEST = ["Dammi 6 over 1.5 per stasera", "Le partite da Over 2.5 di oggi", "Quali quote scendono stasera?", "Chi rischia il cartellino oggi?", "Goal di domani", "Marcatori probabili di Milan Como", "Creami una schedina da 5 esiti a quota 10"];
const chat = { log: [], contents: [], busy: false };

const strength = p => p >= 75 ? ["Dato forte", "tag-good"] : p >= 62 ? ["Dato medio", "tag-warn"] : ["Dato debole", "gray"];
function card(o) {
  const [lab, cls] = o.prob != null ? strength(o.prob) : [null, null];
  return '<div class="chat-card"><div class="chat-card-top"><span>' + esc(o.comp || "") + '</span><span>' + esc(o.when || "") + '</span></div>' +
    '<div class="chat-card-match">' + (W.teamBadge ? W.teamBadge(o.home) : "") + '<b>' + esc(o.home) + '</b>' + (o.away ? '<span class="chat-vs">–</span>' + (W.teamBadge ? W.teamBadge(o.away) : "") + '<b>' + esc(o.away) + '</b>' : "") + '</div>' +
    '<div class="chat-card-main"><b class="chat-mk">' + esc(o.market) + '</b>' + (o.right ? '<b class="chat-odd">' + esc(o.right) + '</b>' : "") + '</div>' +
    (o.note || lab ? '<div class="chat-card-note">' + (lab ? '<span class="tag ' + cls + '">' + lab + (o.prob != null ? ": " + Math.round(o.prob) + "%" : "") + '</span> ' : "") + esc(o.note || "") + '</div>' : "") +
    (o.pick ? '<button class="chat-add" data-pick="' + esc(JSON.stringify(o.pick)) + '">+ Schedina</button>' : "") + '</div>';
}
function whenOf(f) { const d = W.dateKey(f.date); return (d === today() ? "Oggi" : d === addDay(1) ? "Domani" : W.fmtDate ? W.fmtDate(d) : d) + (f.time ? " " + String(f.time).slice(0, 5) : ""); }
function pickOf(c) { return { home: c.fixture.home, away: c.fixture.away, date: W.dateKey(c.fixture.date), competition: c.fixture._competition || "", market: c.market, prob: +c.prob.toFixed(1), odd: c.real && c.odd ? +c.odd.toFixed(2) : "", bookmaker: c.real ? c.bookmaker || "" : "" }; }

// ---------------- Risposte calcolate nel sito ----------------
async function marketList(mercato, n, days) {
  const norm = x => String(x || "").toLowerCase().replace(/primo tempo|1° tempo|1 tempo/g, "1t").replace(/,/g, ".").replace(/\s+/g, " ").trim();
  const want = norm(mercato), comps = C().SMART_TOP_COMPS.filter(c => C().COMPS[c]);
  const fixtures = (await W.getAllUpcomingForAuto(comps)).filter(r => days.includes(W.dateKey(r.date)) && W.isFutureFixture(r));
  if (!fixtures.length) return { text: "Non ci sono partite dei campionati principali nei giorni che mi hai chiesto." };
  const byComp = {}; for (const f of fixtures) (byComp[f._competition] ||= []).push(f);
  const rows = [];
  for (const [comp, list] of Object.entries(byComp)) {
    const hist = (await W.loadResultsFor(comp)).filter(W.played);
    const mf = W.loadMarketFixtures(comp); for (let i = 0; i < 40 && mf?.loading; i++) await new Promise(r => setTimeout(r, 100));
    for (const f of list) {
      const cands = W.smartCandidates(f, hist, { minProb: 0, realOnly: false, market: true, all: true });
      const c = cands.find(x => norm(x.market) === want); if (c) rows.push(c);
    }
  }
  if (!rows.length) return { text: "Non trovo il mercato \"" + mercato + "\". Prova con Over 1.5, Over 2.5, Under 3.5, Goal, No Goal, 1X, X2 o 1T Over 0.5." };
  rows.sort((a, b) => b.prob - a.prob);
  const top = rows.slice(0, n), all = top.reduce((x, c) => x * c.prob / 100, 1);
  return {
    text: "Ecco " + top.length + " partite con la probabilità più alta per " + top[0].market + " (" + rows.length + " partite valutate). Tutte insieme entrano circa il " + (100 * all).toFixed(all < .1 ? 1 : 0) + "% delle volte.",
    cards: top.map(c => card({ comp: c.fixture._competition, when: whenOf(c.fixture), home: c.fixture.home, away: c.fixture.away, market: c.market, right: c.real && c.odd ? "@" + c.odd.toFixed(2) : "equa " + (100 / c.prob).toFixed(2), prob: c.prob, note: "Campione " + (c.sample ?? "N/D") + (c.real ? "" : " · quota non ancora nel feed"), pick: pickOf(c) })),
    picks: top.map(pickOf)
  };
}
async function oddsDrops() {
  const d = await tools.quote_in_calo({ quante: 8 });
  if (!d.quote_in_calo?.length) return { text: d.nota || "Nessun crollo di quota in questo momento." };
  return { text: "Le quote principali che sono scese di più sui bookmaker italiani:", cards: d.quote_in_calo.map(x => { const [h, a] = x.partita.split(" – "); return card({ comp: x.campionato, when: "", home: h, away: a, market: x.mercato, right: x.da.toFixed(2) + " → " + x.a.toFixed(2), note: "Calo del " + x.calo }); }) };
}
async function cards(days) {
  const comps = C().SMART_TOP_COMPS.filter(c => C().COMPS[c]);
  const fixtures = (await W.getAllUpcomingForAuto(comps)).filter(r => days.includes(W.dateKey(r.date)) && W.isFutureFixture(r)).slice(0, 16);
  const rows = [];
  for (const f of fixtures) {
    let g = null; try { g = await playerData(f, null); } catch { g = null; }
    for (const side of g || []) for (const p of side.falli_2_o_piu || []) rows.push({ f, team: side.squadra, p });
  }
  if (!rows.length) return { text: "Per le partite di oggi non ho ancora i dati dei giocatori." };
  rows.sort((a, b) => parseInt(b.p.probabilita) - parseInt(a.p.probabilita));
  const top = rows.slice(0, 8);
  return { text: "La fonte gratuita non ha le ammonizioni dei singoli: chi commette più falli è chi rischia di più il cartellino. Ecco i giocatori con più probabilità di fare almeno 2 falli:", cards: top.map(x => card({ comp: x.f._competition, when: whenOf(x.f), home: x.f.home, away: x.f.away, market: x.p.giocatore + " (" + x.team + ")", right: x.p.probabilita, prob: parseInt(x.p.probabilita), note: "2+ falli · media " + x.p.media_stagione + " a partita" })) };
}
async function scorers(home, away) {
  const f = await findFixture(home, away || "");
  if (!f) return { text: "Non trovo questa partita nei prossimi giorni." };
  const d = await datiFor(f), g = await playerData(f, d.gol_attesi).catch(() => null);
  if (!g?.length) return { text: "Per " + f.home + " – " + f.away + " non ho i dati dei giocatori." };
  const out = [];
  for (const side of g) for (const [k, lab] of [["segna", "Segna"], ["tiri_in_porta_1_o_piu", "Almeno 1 tiro in porta"], ["tiri_2_o_piu", "Almeno 2 tiri"]]) for (const p of (side[k] || []).slice(0, k === "segna" ? 3 : 2))
    out.push(card({ comp: f._competition, when: whenOf(f), home: f.home, away: f.away, market: p.giocatore + " · " + lab, right: p.probabilita, prob: parseInt(p.probabilita), note: side.squadra + " · formazione " + side.formazione, pick: { home: f.home, away: f.away, date: W.dateKey(f.date), competition: f._competition || "", market: p.giocatore + " · " + lab, prob: parseInt(p.probabilita), odd: "", bookmaker: "", player: p.giocatore } }));
  return { text: "Giocatori di " + f.home + " – " + f.away + " (gol attesi " + d.gol_attesi.casa + " – " + d.gol_attesi.ospite + "):", cards: out };
}
async function matchCard(home, away) {
  const f = await findFixture(home, away || "");
  if (!f) return null;
  const d = await datiFor(f); if (d.errore) return { text: d.errore };
  const ms = (d.mercati_principali || []).slice().sort((a, b) => parseFloat(b.probabilita) - parseFloat(a.probabilita)).slice(0, 6);
  return { text: d.partita + " · gol attesi " + d.gol_attesi.casa + " – " + d.gol_attesi.ospite + (d.forma?.length ? ". " + d.forma.join(". ") : "") + ".", cards: ms.map(m => card({ comp: d.campionato, when: whenOf(f), home: f.home, away: f.away, market: m.mercato, right: m.miglior_quota ? "@" + m.miglior_quota : "equa " + (m.quota_equa ?? "–"), prob: parseFloat(m.probabilita), note: m.storico_modello ? "Storico: " + m.storico_modello : "", pick: { home: f.home, away: f.away, date: W.dateKey(f.date), competition: f._competition || "", market: m.mercato, prob: parseFloat(m.probabilita), odd: m.miglior_quota || "", bookmaker: m.bookmaker || "" } })) };
}

function parseDays(q) { return /domani/.test(q) ? [addDay(1)] : /settimana|prossimi giorni|weekend/.test(q) ? [0, 1, 2].map(addDay) : [today()]; }
async function local(q0) {
  const q = q0.toLowerCase().replace(/,/g, ".");
  const n = +(q.replace(/\d+\.\d+/g, " ").replace(/quota\s*\d+/g, " ").match(/\b(\d{1,2})\b/)?.[1] || 0);
  if (/quot\w* (in calo|scend|crol)|scendono|in calo/.test(q)) return oddsDrops();
  if (/cartellin|ammonit|falli|giallo/.test(q)) return cards(parseDays(q));
  if (/schedina/.test(q) && /quota/.test(q)) {
    const ev = +(q.match(/(\d+)\s*(?:esiti|eventi|partite|giocate)/)?.[1] || 0), qt = +(q.match(/quota\s*(\d+(?:\.\d+)?)/)?.[1] || 0);
    if (qt > 1) { const r = await tools.crea_schedina({ importo: 10, vincita: 10 * qt, eventi: ev || undefined }); return { text: r.errore || "Fatta: " + r.eventi + " eventi a quota " + r.quota + ", entra circa il " + r.probabilita_vincita + ". Te l'ho aperta nella Schedina intelligente.", go: !r.errore }; }
  }
  const mk = q.match(/\b(1t )?(over|under)\s*(\d(?:\.5)?)/) || q.match(/\b(1t )?(no goal|goal|gg|ng|1x|x2)\b/);
  if (mk) {
    let name = mk[2] === "over" || mk[2] === "under" ? (mk[2] === "over" ? "Over " : "Under ") + (mk[3].includes(".") ? mk[3] : mk[3] + ".5") : ({ gg: "Goal", ng: "No Goal", "no goal": "No Goal", goal: "Goal", "1x": "1X", x2: "X2" })[mk[2]];
    if (mk[1]) name = "1T " + name;
    return marketList(name, Math.max(1, Math.min(15, n || 6)), parseDays(q));
  }
  const teams = q.replace(/marcator\w*|chi segna|probabil\w*|tir\w*|giocator\w*|\b(di|della|del|in|tra|per|oggi|stasera|domani|la|il|lo|e|i|nella|nel|partita|contro|vs|analizza|dimmi|dati)\b|[-–?!.]/g, " ").replace(/\s+/g, " ").trim().split(" ");
  if (/marcator|chi segna|tiri|tiratori|giocator/.test(q) && teams[0]) return scorers(teams[0], teams[1]);
  return null;
}

// ---------------- Altre domande: Mister (Gemini) ----------------
async function askMister(text) {
  chat.contents.push({ role: "user", parts: [{ text: text + "\n(Rispondi per iscritto, breve.)" }] });
  for (let step = 0; step < 6; step++) {
    const res = await fetch("./api/mister", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ contents: chat.contents, ctx: context() }) });
    const data = await res.json().catch(() => ({}));
    if (!res.ok || data.error) { chat.contents.pop(); return { text: data.error || "Non riesco a collegarmi, riprova tra poco." }; }
    chat.contents = data.contents || chat.contents;
    if (data.text) return { text: data.text };
    const parts = [...(data.ready || [])];
    for (const call of data.calls || []) {
      let out; try { out = tools[call.name] ? await tools[call.name](call.args || {}) : { errore: "strumento non disponibile qui" }; } catch (e) { out = { errore: e.message }; }
      parts.push({ functionResponse: { ...(call.id ? { id: call.id } : {}), name: call.name, response: out && typeof out === "object" && !Array.isArray(out) ? out : { risultato: out } } });
    }
    chat.contents.push({ role: "user", parts });
  }
  return { text: "Non sono riuscito a finire la risposta, riprova." };
}

// ---------------- Pagina ----------------
export function mountChat(c) {
  c.innerHTML = '<div class="section-head"><div><div class="auto-kicker">WINPULSE / CHIEDI A MISTER</div><h2>Chiedi a Mister</h2><p>Fai una domanda sulle partite: Mister risponde con i numeri di WINPULSE e puoi mettere tutto in schedina con un tocco.</p></div></div>' +
    '<div id="chatLog" class="chat-log"></div><div class="chat-chips" id="chatChips">' + SUGGEST.map(s => '<button type="button" data-q="' + esc(s) + '">' + esc(s) + '</button>').join("") + '</div>' +
    '<div class="chat-input"><input id="chatText" type="text" placeholder="Scrivi una domanda…" autocomplete="off"><button class="primary" id="chatSend" type="button">➤</button></div>' +
    '<p class="small-note">Risposte basate sulle statistiche di WINPULSE: probabilità, non certezze. 18+</p>';
  const log = c.querySelector("#chatLog");
  const draw = () => { log.innerHTML = chat.log.length ? chat.log.map(m => m.who === "tu" ? '<div class="chat-me">' + esc(m.text) + '</div>' : '<div class="chat-him"><div class="chat-text">' + esc(m.text) + '</div>' + (m.cards || []).join("") + (m.picks?.length ? '<button class="primary chat-all" data-all="' + esc(JSON.stringify(m.picks)) + '">Metti in schedina le ' + m.picks.length + ' partite</button>' : "") + '</div>').join("") : '<div class="empty">Tocca una domanda qui sotto o scrivi la tua.</div>'; log.scrollTop = log.scrollHeight; };
  const add = picks => { const s = st(); let n = 0; for (const p of picks) { if (s.ticket.some(t => t.home === p.home && t.away === p.away && t.market === p.market)) continue; s.ticket.push(p); n++; } try { W.persistTicket?.(); } catch { /* */ } return n; };
  log.addEventListener("click", e => {
    const one = e.target.closest("[data-pick]"), all = e.target.closest("[data-all]");
    if (one) { const n = add([JSON.parse(one.dataset.pick)]); one.textContent = n ? "✓ In schedina" : "Già in schedina"; one.disabled = true; }
    if (all) { const n = add(JSON.parse(all.dataset.all)); all.textContent = "✓ " + n + " aggiunte · apri la schedina"; all.onclick = () => W.setPage("builder"); }
  });
  const send = async text => {
    text = String(text || "").trim(); if (!text || chat.busy) return;
    chat.busy = true; chat.log.push({ who: "tu", text }); chat.log.push({ who: "mister", text: "Ci penso…" }); draw();
    let r; try { r = await local(text) || await askMister(text); } catch (e) { r = { text: "Qualcosa è andato storto: " + e.message }; }
    chat.log.pop(); chat.log.push({ who: "mister", ...r }); chat.busy = false;
    if (W.__wp.state.page === "chat") draw();
    if (r.go) setTimeout(() => W.setPage("smartslip"), 600);
  };
  c.querySelector("#chatSend").addEventListener("click", () => { const i = c.querySelector("#chatText"); send(i.value); i.value = ""; });
  c.querySelector("#chatText").addEventListener("keydown", e => { if (e.key === "Enter") { send(e.target.value); e.target.value = ""; } });
  c.querySelector("#chatChips").addEventListener("click", e => { const b = e.target.closest("[data-q]"); if (b) send(b.dataset.q); });
  draw();
}
