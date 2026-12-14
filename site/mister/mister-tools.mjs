// Strumenti di "Mister": quello che l'assistente può fare sul sito WINPULSE.
// Usano le stesse funzioni del sito (site/app.js), quindi i numeri sono identici a quelli mostrati nelle pagine.
const W = window;
const wp = () => W.__wp;
const st = () => wp().state;
const C = () => wp().C;
const norm = s => String(s || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().replace(/[^a-z0-9]/g, "");
const sameTeam = (a, b) => { const x = norm(a).replace(/^(fc|ac|as|ss|us)/, ""), y = norm(b).replace(/^(fc|ac|as|ss|us)/, ""); return !!x && !!y && (x === y || (Math.min(x.length, y.length) >= 4 && (x.includes(y) || y.includes(x)))) || (typeof W.pitchSameTeam === "function" && W.pitchSameTeam(a, b)); };
const r1 = v => Math.round(v * 10) / 10;

// ---------- Ricerca partita ----------
let allUpcoming = null;
function upcomingIn(list, home, away) {
  const today = W.romeToday();
  const rows = (list || []).filter(r => W.dateKey(r.date) >= today && (!W.isFutureFixture || W.isFutureFixture(r)));
  const hit = r => sameTeam(r.home, home) && (!away || sameTeam(r.away, away)) || (!away && sameTeam(r.away, home)) || (away && sameTeam(r.home, away) && sameTeam(r.away, home));
  return rows.filter(hit).sort((a, b) => W.dateKey(a.date).localeCompare(W.dateKey(b.date)))[0] || null;
}
const found = new Map();
// Scarica in sottofondo i calendari dei campionati principali, così le ricerche dopo sono immediate.
export async function prefetch() {
  if (allUpcoming) return;
  try { allUpcoming = await W.getAllUpcomingForAuto(C().SMART_TOP_COMPS.filter(c => C().COMPS[c])); } catch { /* riproverà alla prima domanda */ }
}
export async function findFixture(home, away) {
  const key = norm(home) + "|" + norm(away);
  if (found.has(key)) return found.get(key);
  const f = await findFixtureSlow(home, away);
  if (f) found.set(key, f);
  return f;
}
async function findFixtureSlow(home, away) {
  const s = st();
  const local = upcomingIn((s.fixtures || []).map(r => ({ ...r, _competition: s.competition })), home, away);
  if (local) return local;
  if (s.eventsAll) { const f = upcomingIn(s.eventsAll, home, away); if (f) return f; }
  if (allUpcoming) { const f = upcomingIn(allUpcoming, home, away); if (f) return f; }
  // Indizio dal calendario PitchAPI (26 campionati) per sapere in che campionato cercare.
  const up = (s.upcoming || []).find(u => sameTeam(u.home, home) && (!away || sameTeam(u.away, away)) || (!away && sameTeam(u.away, home)));
  const comps = Object.keys(C().COMPS);
  if (up?.competition && C().COMPS[up.competition]) { const f = upcomingIn(await W.getAllUpcomingForAuto([up.competition]), home, away); if (f) return f; }
  if (!allUpcoming) allUpcoming = await W.getAllUpcomingForAuto(C().SMART_TOP_COMPS.filter(c => C().COMPS[c]));
  let f = upcomingIn(allUpcoming, home, away); if (f) return f;
  const rest = await W.getAllUpcomingForAuto(comps.filter(c => !C().SMART_TOP_COMPS.includes(c)));
  allUpcoming = [...allUpcoming, ...rest];
  return upcomingIn(allUpcoming, home, away);
}
async function modelFor(f) {
  const comp = f._competition || st().competition;
  const hist = (await W.loadResultsFor(comp)).filter(W.played);
  const mf = W.loadMarketFixtures(comp); for (let i = 0; i < 50 && mf?.loading; i++) await new Promise(r => setTimeout(r, 100));
  const base = W.estimate(f.home, f.away, hist);
  if (!base?.ok) return { error: base?.reason || "Dati insufficienti per questa partita.", hist };
  return { model: W.modelWithMarket(f, W.absenceAdjust ? W.absenceAdjust({ ...f, _competition: comp }, base) : base, comp), hist, comp };
}
const label = f => f.home + " – " + f.away;

// ---------- Strumenti ----------
const KEY_MARKETS = ["1", "X", "2", "1X", "X2", "12", "Over 1.5", "Over 2.5", "Under 2.5", "Under 3.5", "Goal", "No Goal", "Multigol 1-3", "Multigol 2-4"];
function marketRow(f, r) {
  let q = null; try { q = W.bestPriceForMarket(f, r.name); } catch { /* nessuna quota */ }
  const t = W.marketTrack ? W.marketTrack(r.name, r.prob) : null;
  return { mercato: r.name, probabilita: r1(r.prob) + "%", quota_equa: r.prob > 0 ? +(100 / r.prob).toFixed(2) : null, miglior_quota: q?.odd ? +q.odd.toFixed(2) : null, bookmaker: q?.bookmaker ? W.bk(q.bookmaker) : null, storico_modello: t ? Math.round(t.pct) + "% su " + t.n + " partite (stime " + t.label + ")" : null };
}

export async function datiFor(f) {
    const m = await modelFor(f);
    if (m.error) return { partita: label(f), errore: m.error };
    const rows = W.marketSheet(m.model) || [];
    const key = KEY_MARKETS.map(n => rows.find(r => r.name === n)).filter(Boolean).map(r => marketRow(f, r));
    const top = rows.filter(r => r.prob <= 95 && r.group !== "Risultato esatto" && !KEY_MARKETS.includes(r.name)).sort((a, b) => b.prob - a.prob).slice(0, 5).map(r => marketRow(f, r));
    const H = W.teamRecent ? W.teamRecent(f.home, m.hist) : null, A = W.teamRecent ? W.teamRecent(f.away, m.hist) : null;
    const form = (n, x) => x ? `${n}: ${x.w}V ${x.d}N ${x.l}P nelle ultime ${x.n}, gol fatti ${x.gf?.toFixed?.(1) ?? "?"} e subiti ${x.ga?.toFixed?.(1) ?? "?"} a partita` : null;
    const up = W.upcomingFor ? W.upcomingFor(f) : null;
    return {
      partita: label(f), campionato: m.comp, data: W.dateKey(f.date), ora: f.time || null,
      gol_attesi: { casa: r1(m.model.lh), ospite: r1(m.model.la), totale: r1(m.model.lh + m.model.la) },
      quote_di_mercato_usate: !!m.model.market,
      forma: [form(f.home, H), form(f.away, A)].filter(Boolean),
      arbitro: up?.referee || null,
      formazioni: up?.lineups ? (up.lineups.home?.confirmed && up.lineups.away?.confirmed ? "ufficiali" : "probabili") : "non ancora disponibili",
      mercati_principali: key, altri_mercati_probabili: top
    };
}

export const tools = {
  // Probabilità vera della schedina attuale e confronto delle quote totali tra operatori.
  async probabilita_schedina({ margine }) {
    const t = (st().ticket || []).filter(x => Number(x.odd) > 1);
    if (!t.length) return { errore: "La schedina è vuota o le giocate non hanno ancora la quota." };
    const m = Number.isFinite(+margine) ? +margine : 5;
    const ps = t.map(x => x.prob > 0 && x.prob < 100 ? x.prob / 100 : (1 / x.odd) / (1 + m / 100));
    const P = ps.reduce((a, b) => a * b, 1), tot = t.reduce((a, x) => a * x.odd, 1);
    const weak = t.map((x, i) => ({ x, p: ps[i] })).sort((a, b) => a.p - b.p).slice(0, 2).map(w => ({ partita: w.x.home + " – " + w.x.away, mercato: w.x.market, probabilita: r1(100 * w.p) + "%", senza_questa: r1(100 * P / w.p) + "%" }));
    let dove = null;
    try {
      if (!st().marketOdds && W.loadOdds) await W.loadOdds();
      const plan = W.bookPlan(st().ticket || []), best = plan.full[0], sisal = plan.full.find(z => z.b === "sisal");
      if (best) dove = { operatore: W.bk(best.b), quota_totale: +best.odd.toFixed(2), quota_operatore_riferimento: sisal ? +sisal.odd.toFixed(2) : null, in_piu_del_riferimento: sisal ? r1(100 * (best.odd / sisal.odd - 1)) + "%" : null };
    } catch { /* quote non disponibili */ }
    return { eventi: t.length, quota_totale: +tot.toFixed(2), probabilita_vera: (100 * P < 1 ? (100 * P).toFixed(2) : r1(100 * P)) + "%", una_volta_su: P > 0 ? Math.round(1 / P) : null, eventi_piu_a_rischio: weak, quota_piu_alta: dove, nota: "Stima tolto il margine del bookmaker; dove l'utente ha una stima WINPULSE si usa quella." };
  },
  async probabilita_scalata({ partenza, obiettivo, quota, margine }) {
    const s0 = +partenza || 1, tgt = +obiettivo || 100, q = +quota || 1.3, m = Number.isFinite(+margine) ? +margine : 5;
    if (!(q > 1 && tgt > s0)) return { errore: "Servono una quota maggiore di 1 e un obiettivo più alto della partenza." };
    const n = Math.ceil(Math.log(tgt / s0) / Math.log(q) - 1e-9), p1 = (1 / q) / (1 + m / 100), P = Math.pow(p1, n);
    return { vittorie_di_fila: n, arrivo: +(s0 * Math.pow(q, n)).toFixed(2), probabilita_ogni_passo: r1(100 * p1) + "%", probabilita_totale: (100 * P < 1 ? (100 * P).toFixed(2) : r1(100 * P)) + "%", una_volta_su: Math.round(1 / P) };
  },
  async il_mio_saldo() {
    let s = { limit: 0, entries: [] }; try { s = JSON.parse(localStorage.getItem("winpulse-bankroll") || "null") || s; } catch {}
    const ym = W.romeToday().slice(0, 7), e = (s.entries || []).filter(x => String(x.date).slice(0, 7) === ym);
    const giocato = e.reduce((a, x) => a + (+x.stake || 0), 0), vinto = e.reduce((a, x) => a + (+x.win || 0), 0);
    return { mese: ym, giocate: e.length, giocato: +giocato.toFixed(2), vinto: +vinto.toFixed(2), saldo: +(vinto - giocato).toFixed(2), tetto: +s.limit || null, tetto_usato: s.limit ? Math.round(100 * giocato / s.limit) + "%" : null, nota: e.length ? "" : "Nessuna giocata registrata in 'Il mio saldo' questo mese." };
  },
  async quote_in_calo({ quante }) {
    const d = await fetch("./api/odds-drops", { cache: "no-store" }).then(r => r.json()).catch(() => null);
    const rows = (d?.rows || []).filter(x => Date.parse(x.start) > Date.now()).slice(0, Math.max(1, Math.min(10, Math.round(+quante || 5))));
    if (!rows.length) return { quote_in_calo: [], nota: "Nessun crollo di quota in questo momento." };
    return { quote_in_calo: rows.map(x => ({ partita: x.home + " – " + x.away, campionato: x.competition, mercato: x.market, da: x.from, a: x.to, calo: Math.round(x.drop) + "%" })), aggiornato: d.updatedAt };
  },
  async apri_pagina({ pagina }) {
    W.setPage(pagina);
    return { ok: true, pagina };
  },

  async apri_partita({ squadra_casa, squadra_ospite }) {
    const f = await findFixture(squadra_casa, squadra_ospite);
    if (!f) return { errore: "Non trovo questa partita nei prossimi 7 giorni." };
    const s = st(), comp = f._competition || s.competition;
    s.selected = { ...f };
    if (comp !== s.competition) { s.competition = comp; const sel = document.getElementById("competition"); if (sel) sel.value = comp; await W.loadCompetition(); s.selected = { ...f }; }
    W.setPage("analysis");
    return { ok: true, pagina_aperta: true, ...(await datiFor(f)) };
  },

  async dati_partita({ squadra_casa, squadra_ospite }) {
    const f = await findFixture(squadra_casa, squadra_ospite);
    if (!f) return { errore: "Non trovo questa partita nei prossimi 7 giorni." };
    return datiFor(f);
  },
  async giocate_di_oggi() {
    const s = st();
    if (!s.todayPicks || s.todayPicks.day !== W.romeToday()) { await W.loadTodayPicks(); }
    for (let i = 0; i < 300 && s.todayPicksLoading; i++) await new Promise(r => setTimeout(r, 200));
    const t = s.todayPicks;
    if (!t || t.error) return { errore: t?.error || "Non riesco a calcolare le giocate di oggi." };
    return { partite_oggi: t.total, giocate: t.picks.map(p => ({ partita: p.fixture.home + " – " + p.fixture.away, campionato: p.fixture._competition, ora: p.fixture.time || null, mercato: p.market, probabilita: Math.round(p.prob) + "%", quota: +p.odd.toFixed(2), quota_reale: !!p.real, bookmaker: p.bookmaker ? W.bk(p.bookmaker) : null, perche: (p.why || [])[0] || null })) };
  },

  // Le partite (oggi / domani / prossimi giorni) con la probabilità più alta per un certo mercato, es. "1T Over 1.5".
  async migliori_per_mercato({ mercato, quanti, giorni, campionati }) {
    const norm = x => String(x || "").toLowerCase().replace(/primo tempo|1° tempo|1 tempo/g, "1t").replace(/secondo tempo|2° tempo|2 tempo/g, "2t").replace(/,/g, ".").replace(/\s+/g, " ").trim();
    const toks = x => x.split(" ").filter(Boolean).sort().join(" "), sameTokens = (a, b) => toks(a) === toks(b);
    const want = norm(mercato); if (!want) return { errore: "Dimmi quale mercato, es. 1T Over 1.5, Over 2.5, Goal." };
    const n = Math.max(1, Math.min(30, Math.round(+quanti || 10)));
    const today = W.romeToday(), addDay = i => new Date(new Date(today + "T12:00:00Z").getTime() + i * 86400000).toISOString().slice(0, 10);
    const g = String(giorni || "oggi").toLowerCase(), days = g === "domani" ? [addDay(1)] : /^\d+$/.test(g) ? Array.from({ length: Math.min(7, +g) }, (_, i) => addDay(i)) : g.startsWith("prossim") ? [0, 1, 2].map(addDay) : [today];
    const comps = campionati === "tutti" ? Object.keys(C().COMPS) : C().SMART_TOP_COMPS.filter(c => C().COMPS[c]);
    const fixtures = (await W.getAllUpcomingForAuto(comps)).filter(r => days.includes(W.dateKey(r.date)) && W.isFutureFixture(r));
    if (!fixtures.length) return { errore: "Nessuna partita in programma nei giorni scelti." };
    const byComp = {}; for (const f of fixtures) (byComp[f._competition] ||= []).push(f);
    const rows = []; let nomeMercato = null;
    for (const [comp, list] of Object.entries(byComp)) {
      const hist = (await W.loadResultsFor(comp)).filter(W.played);
      const mf = W.loadMarketFixtures(comp); for (let i = 0; i < 40 && mf?.loading; i++) await new Promise(r => setTimeout(r, 100));
      for (const f of list) {
        const cands = W.smartCandidates(f, hist, { minProb: 0, realOnly: false, market: true, all: true });
        const c = cands.find(x => norm(x.market) === want) || cands.find(x => sameTokens(norm(x.market), want)) || cands.find(x => norm(x.market).includes(want));
        if (c) { nomeMercato ||= c.market; rows.push(c); }
      }
      await new Promise(r => setTimeout(r, 0));
    }
    if (!rows.length) return { errore: "Non trovo il mercato '" + mercato + "'. Esempi di nomi: 1T Over 0.5, 1T Over 1.5, Over 2.5, Under 3.5, Goal, 1X, Multigol 2-4, Over 0.5 gol casa." };
    rows.sort((a, b) => b.prob - a.prob);
    const top = rows.slice(0, n);
    return { mercato: nomeMercato, partite_valutate: rows.length, giorni: days, elenco: top.map(p => ({ partita: label(p.fixture), campionato: p.fixture._competition, data: W.dateKey(p.fixture.date), ora: p.fixture.time || null, probabilita: Math.round(p.prob) + "%", quota: +p.odd.toFixed(2), quota_reale: p.real })),
      probabilita_tutte_insieme: Math.max(0.01, +(100 * top.reduce((x, p) => x * p.prob / 100, 1)).toFixed(2)) + "%" };
  },

  // Come sarebbero andate le schedine con gli stessi filtri nelle ultime settimane.
  async verifica_passato({ settimane }) {
    const s = st(), o = s.smartOpts;
    if (!o) return { errore: "Prima crea una schedina o imposta i filtri nel Generatore." };
    const weeks = [2, 4, 8].reduce((b, v) => Math.abs(v - (+settimane || 4)) < Math.abs(b - (+settimane || 4)) ? v : b, 4);
    W.setPage("smartslip");
    const bt = await W.backtestSmartSlip(o, weeks);
    s.smartBacktest = bt; W.render();
    return { settimane: weeks, schedine: bt.slips.length, vinte: bt.won, attese_dal_modello: +bt.expected.toFixed(1), eventi_indovinati: bt.picksWon + " su " + bt.picks, previsto_medio: Math.round(bt.avgProb) + "%", bilancio_euro_quote_stimate: +(bt.returned - bt.staked).toFixed(2), per_giocata: Object.entries(bt.byMarket).slice(0, 6).map(([k, g]) => k + ": " + g.w + "/" + g.n) };
  },

  async statistiche_giocatore({ nome, apri }) {
    const idx = await (await fetch("./data/players/pitchapi-index.json", { cache: "no-store" })).json();
    const s = st(), alias = C().PITCH_COMP_ALIAS || {};
    const entries = Object.entries(idx.competitions || {});
    const first = alias[s.competition] || s.competition;
    entries.sort((a, b) => (b[0] === first) - (a[0] === first));
    const q = norm(nome);
    for (const [comp, entry] of entries) {
      if (!entry?.file) continue;
      let data; try { data = await (await fetch("./data/players/" + encodeURIComponent(entry.file))).json(); } catch { continue; }
      const p = (data.players || []).find(x => norm(x.nome) === q) || (data.players || []).find(x => norm(x.nome).includes(q) || q.includes(norm(x.nome).split(" ").pop?.() || "@@"));
      if (!p) continue;
      const g = k => p.stagione?.[k];
      const v = k => g(k) ? { totale: g(k).totale, a_partita: +(+g(k).media).toFixed(2), ultime: (g(k).ultimiValori || []).slice(0, 5) } : null;
      if (apri) {
        const wpComp = Object.keys(C().COMPS).find(c => (alias[c] || c) === comp) || comp;
        if (C().COMPS[wpComp] && wpComp !== s.competition) { s.competition = wpComp; const sel = document.getElementById("competition"); if (sel) sel.value = wpComp; await W.loadCompetition(); }
        W.setPage("players");
        for (let i = 0; i < 60 && !document.getElementById("playerSearch"); i++) await new Promise(r => setTimeout(r, 200));
        const input = document.getElementById("playerSearch"); if (input) { input.value = p.nome; W.render(); }
      }
      return { nome: p.nome, squadra: p.squadra, campionato: comp, presenze: p.presenze, minuti_medi: Math.round(p.minutiMedia || 0), ultima_presenza: p.ultimaPresenza, gol: v("Gol"), assist: v("Assist"), tiri: v("Tiri"), tiri_in_porta: v("Tiri in porta"), passaggi_chiave: v("Passaggi chiave"), ammonizioni: v("Ammonizioni"), aperta_pagina: !!apri };
    }
    return { errore: "Non trovo " + nome + " negli archivi giocatori (coperti i principali campionati e le coppe europee)." };
  },

  async aggiungi_alla_schedina({ squadra_casa, squadra_ospite, mercato }) {
    const f = await findFixture(squadra_casa, squadra_ospite);
    if (!f) return { errore: "Non trovo questa partita nei prossimi 7 giorni." };
    const m = await modelFor(f);
    if (m.error) return { errore: m.error };
    const rows = W.marketSheet(m.model) || [];
    const want = norm(String(mercato).replace(/,/g, ".").replace(/\bgol\b/i, "Goal").replace(/\bno gol\b/i, "No Goal"));
    const r = rows.find(x => norm(x.name) === want) || rows.find(x => norm(x.name) === norm(mercato));
    if (!r) return { errore: "Mercato non riconosciuto: " + mercato, mercati_simili: rows.filter(x => norm(x.name).includes(want.slice(0, 4))).slice(0, 8).map(x => x.name) };
    const s = st();
    if (s.ticket.some(t => t.home === f.home && t.away === f.away && t.market === r.name)) return { ok: true, gia_presente: true, mercato: r.name };
    let q = null; try { q = W.bestPriceForMarket(f, r.name); } catch { /* */ }
    s.ticket.push({ home: f.home, away: f.away, date: f.date, competition: f._competition || s.competition, market: r.name, prob: +r.prob.toFixed(1), odd: q?.odd || "", bookmaker: q?.bookmaker || "" });
    W.persistTicket();
    if (s.page === "builder" || s.page === "analysis") W.render();
    return { ok: true, partita: label(f), mercato: r.name, probabilita: r1(r.prob) + "%", quota: q?.odd ? +q.odd.toFixed(2) : null, bookmaker: q?.bookmaker ? W.bk(q.bookmaker) : null, eventi_in_schedina: s.ticket.length };
  },

  async togli_dalla_schedina({ squadra, tutto }) {
    const s = st(), before = s.ticket.length;
    s.ticket = tutto ? [] : s.ticket.filter(t => !(sameTeam(t.home, squadra) || sameTeam(t.away, squadra)));
    W.persistTicket(); if (s.page === "builder") W.render();
    return { ok: true, tolte: before - s.ticket.length, rimaste: s.ticket.length };
  },

  async leggi_schedina() {
    const t = st().ticket;
    if (!t.length) return { vuota: true };
    const odds = t.map(x => Number(x.odd)), all = odds.every(o => o > 1);
    return { eventi: t.map(x => ({ partita: x.home + " – " + x.away, mercato: x.market, probabilita: x.prob ? Math.round(x.prob) + "%" : null, quota: Number(x.odd) > 1 ? +Number(x.odd).toFixed(2) : null })), quota_totale: all ? +odds.reduce((a, b) => a * b, 1).toFixed(2) : null, probabilita_totale: Math.round(100 * t.reduce((a, x) => a * ((+x.prob || 0) / 100), 1) * 10) / 10 + "%" };
  },

  async salva_schedina({ importo }) {
    const s = st(), t = s.ticket;
    if (!t.length) return { errore: "La schedina è vuota." };
    const odd = t.every(x => Number(x.odd) > 1) ? t.reduce((a, x) => a * Number(x.odd), 1) : 0;
    const rec = { id: "m" + Date.now(), savedAt: new Date().toISOString(), stake: Number(importo) || 0, odd, prob: 100 * t.reduce((a, x) => a * ((+x.prob || 0) / 100), 1), picks: t.map(x => ({ home: x.home, away: x.away, date: W.dateKey(x.date), competition: x.competition || "", market: x.market, group: "", prob: +x.prob || 0, odd: Number(x.odd) || 0, real: Number(x.odd) > 1 })) };
    W.writeSmartSlips([...W.readSmartSlips(), rec]);
    try { if (!W.syncCode()) localStorage.setItem("winpulse-sync-code", W.newSyncCode()); await W.syncSlips(); } catch { /* sincronizzazione più tardi */ }
    return { ok: true, eventi: t.length, quota: odd ? +odd.toFixed(2) : null, nota: "Salvata: la trovi in Le mie statistiche e la seguono gli avvisi e i bot." };
  },

  async crea_schedina({ importo, vincita, eventi, solo_oggi, mercati, campionati, sicurezza }) {
    const s = st();
    const o = s.smartOpts || (s.smartOpts = { stake: 10, win: 30, events: "auto", minProb: 55, realOnly: false, scope: "top", days: [] });
    o.stake = Math.max(1, Number(importo) || 10); o.win = Math.min(50000, Math.max(o.stake * 1.05, Number(vincita) || o.stake * 3));
    o.events = eventi ? String(Math.max(1, Math.min(30, Math.round(eventi)))) : "auto"; o.days = solo_oggi ? [W.romeToday()] : [];
    // Giocate da usare (es. solo Over, solo 1° tempo) e campionati scelti.
    const keys = (W.SMART_MARKET_FILTERS_KEYS || []);
    const nm = x => String(x || "").toLowerCase().replace(/primo tempo|1° tempo/g, "1t").replace(/secondo tempo|2° tempo/g, "2t").replace(/,/g, ".").replace(/\s+/g, " ").trim().split(" ").sort().join(" ");
    o.markets = Array.isArray(mercati) ? mercati.map(m => keys.find(k => nm(k) === nm(m)) || ({ over: "OVER", under: "UNDER", multigol: "MULTI", combo: "COMBO" })[nm(m)] || null).filter(Boolean) : [];
    if (Array.isArray(campionati) && campionati.length) { const all = Object.keys(C().COMPS); o.comps = campionati.map(c => all.find(x => x.toLowerCase() === String(c).toLowerCase()) || all.find(x => x.toLowerCase().includes(String(c).toLowerCase()))).filter(Boolean); o.scope = o.comps.length ? "pick" : "top"; } else o.scope = o.scope === "pick" ? "top" : o.scope || "top";
    if (sicurezza) o.minProb = [30, 40, 45, 55, 65, 75].reduce((b, v) => Math.abs(v - sicurezza) < Math.abs(b - sicurezza) ? v : b, 55); else if (o.markets.some(k => /^1T|^2T/.test(k))) o.minProb = Math.min(o.minProb || 55, 40);
    W.setPage("smartslip");
    await W.runSmartSlip();
    const r = s.smartResult;
    if (!r || r.error) return { errore: r?.error || "Non sono riuscito a creare la schedina." };
    return { ok: true, eventi: r.picks.length, quota: +r.odd.toFixed(2), probabilita_vincita: r1(r.prob) + "%", vincita_potenziale: +(Math.min(50000, o.stake * r.odd)).toFixed(2), giocate: r.picks.map(p => p.fixture.home + " – " + p.fixture.away + ": " + p.market + " (" + Math.round(p.prob) + "%)"), statistiche: r.picks.slice(0, 6).map(p => p.fixture.home + " – " + p.fixture.away + ": " + (p.why || []).filter(x => !/^Storico del modello/.test(x)).slice(0, 1).join(" ")), note: r.notes || [], consiglio: "Leggi in breve 1-2 statistiche delle partite più importanti, poi la quota e la vincita." };
  }
};

// Dove indicare le parti della pagina.
export function targetFor(cosa) {
  const byTitle = t => [...document.querySelectorAll("#content section, #content .panel")].find(x => (x.querySelector("h3,h2")?.textContent || "").toLowerCase().includes(t));
  return ({
    probabilita: () => document.getElementById("marketSheet"),
    formazioni: () => document.getElementById("lineupPanel"),
    arbitro: () => document.getElementById("refPanel"),
    giocatori: () => document.getElementById("playerSheet"),
    precedenti: () => byTitle("testa a testa") || byTitle("precedenti"),
    schedina: () => document.querySelector(".slip") || byTitle("schedina"),
    live: () => document.getElementById("livePanel"),
    inizio: () => document.getElementById("content")
  })[cosa]?.() || null;
}

export function context() {
  const s = st();
  const t = s.ticket || [];
  return {
    today: W.romeToday(),
    page: s.page, competition: s.competition,
    match: s.selected ? s.selected.home + " – " + s.selected.away + " (" + W.dateKey(s.selected.date) + ")" : "",
    ticket: t.length ? t.map(x => x.home + "–" + x.away + " " + x.market).join("; ") : ""
  };
}
