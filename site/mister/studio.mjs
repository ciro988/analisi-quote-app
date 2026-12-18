// Studio video di WINPULSE: Mister presenta le statistiche in un video verticale 9:16 (60-80 secondi),
// registrato direttamente nel telefono. Gratis: testo e voce da Gemini, personaggio 3D TalkingHead.
import { tools, findFixture, datiFor } from "./mister-tools.mjs";
import { trimSilence, timeStretch } from "./mister.mjs";

const W = window, st = () => W.__wp.state;
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const KEY = "winpulse-studio";
const load = () => { try { return JSON.parse(localStorage.getItem(KEY) || "null") || {}; } catch { return {}; } };
const save = s => { try { localStorage.setItem(KEY, JSON.stringify(s)); } catch { /* */ } };
const VOICE = "Charon", SPEED = 1.1;

// Sfondo animato dei video: bagliori che si muovono, griglia in prospettiva, battiti che scorrono, numeri che salgono.
const BG_NUMS = ["62%", "xG 1.84", "2.1", "71%", "1-0", "xG 0.97", "58%", "3.2", "45%", "2-1", "88%", "1.6", "0.74", "66%"];
const BG_P = Array.from({ length: 26 }, (_, i) => ({ x: (i * 397) % 1080, y: (i * 733) % 1920, v: 18 + (i * 13) % 26, s: 26 + (i * 7) % 22, txt: BG_NUMS[i % BG_NUMS.length], ph: i * 1.7 }));
function drawBg(g, t) {
  const bg = g.createLinearGradient(0, 0, 1080, 1920); bg.addColorStop(0, "#14213f"); bg.addColorStop(1, "#060912"); g.fillStyle = bg; g.fillRect(0, 0, 1080, 1920);
  // Bagliori morbidi che si spostano lentamente.
  for (const [cx, cy, r, col] of [[540 + Math.sin(t * .35) * 260, 620 + Math.cos(t * .27) * 180, 620, "61,255,176"], [300 + Math.cos(t * .22) * 220, 1500 + Math.sin(t * .31) * 160, 560, "34,211,238"]]) {
    const rg = g.createRadialGradient(cx, cy, 0, cx, cy, r); rg.addColorStop(0, "rgba(" + col + ",.16)"); rg.addColorStop(1, "rgba(" + col + ",0)"); g.fillStyle = rg; g.fillRect(0, 0, 1080, 1920);
  }
  // Griglia in prospettiva che scorre verso chi guarda.
  g.save(); g.strokeStyle = "rgba(61,255,176,.10)"; g.lineWidth = 2; const hy = 1240;
  for (let i = -12; i <= 12; i++) { g.beginPath(); g.moveTo(540 + i * 40, hy); g.lineTo(540 + i * 260, 1920); g.stroke(); }
  for (let k = 0; k < 9; k++) { const p = ((k + (t * .5) % 1) / 9), y = hy + (1920 - hy) * p * p; g.globalAlpha = Math.min(1, p * 2); g.beginPath(); g.moveTo(0, y); g.lineTo(1080, y); g.stroke(); }
  g.restore();
  // Battiti che scorrono con la testa luminosa.
  const beat = x => { const m = ((x % 360) + 360) % 360; return m < 120 ? 0 : m < 140 ? -(m - 120) * 2 : m < 170 ? -40 + (m - 140) * 6 : m < 200 ? 140 - (m - 170) * 9 : m < 215 ? -130 + (m - 200) * 8.7 : 0; };
  for (const [y0, sp, a, sc] of [[330, 160, .22, 1], [1360, 110, .14, .7]]) {
    const head = (t * sp) % 1380 - 150; g.save(); g.lineJoin = "round"; g.lineCap = "round";
    for (const [w, al] of [[16, a * .35], [5, a * 2.4]]) { g.strokeStyle = "rgba(61,255,176," + al + ")"; g.lineWidth = w; g.beginPath(); for (let x = Math.max(0, head - 700); x <= Math.min(1080, head); x += 6) { const y = y0 + beat(x - t * 40) * sc; x === Math.max(0, head - 700) ? g.moveTo(x, y) : g.lineTo(x, y); } g.stroke(); }
    if (head > 0 && head < 1080) { g.fillStyle = "rgba(255,255,255," + Math.min(1, a * 4) + ")"; g.beginPath(); g.arc(head, y0 + beat(head - t * 40) * sc, 8, 0, 7); g.fill(); }
    g.restore();
  }
  // Numeri e statistiche che salgono piano.
  g.save(); g.textAlign = "center";
  for (const p of BG_P) { const y = ((p.y - t * p.v) % 2000 + 2000) % 2000 - 40; g.globalAlpha = .07 + .05 * Math.sin(t + p.ph); g.fillStyle = "#C8FF3D"; g.font = "700 " + p.s + "px Sora, Inter, system-ui, sans-serif"; g.fillText(p.txt, p.x + Math.sin(t * .6 + p.ph) * 14, y); }
  g.restore(); g.textAlign = "left";
}

// Niente quote né bookmaker nei dati che arrivano al testo del video.
function clean(x) {
  if (Array.isArray(x)) return x.map(clean);
  if (x && typeof x === "object") { const o = {}; for (const [k, v] of Object.entries(x)) { if (/quota|bookmaker|book|odd/i.test(k)) continue; o[k] = clean(v); } return o; }
  return x;
}

// Giocatori: probabili marcatori, tiratori e falli (le ammonizioni dei singoli non sono nella fonte gratuita).
const PM = [["segna", "Gol", 1, true], ["tiri_2_o_piu", "Tiri", 2, true], ["tiri_in_porta_1_o_piu", "Tiri in porta", 1, true], ["falli_2_o_piu", "Falli commessi", 2, false]];
export async function playerData(f, ga) {
  const comp = f._competition || st().competition;
  let feed = W.loadPitchPlayers(comp);
  for (let i = 0; i < 80 && feed?.loading; i++) { await new Promise(r => setTimeout(r, 150)); feed = W.loadPitchPlayers(comp); }
  if (!feed?.data?.players) return null;
  const all = feed.data.players, priors = W.playerPriors(all), squads = [...new Set(all.map(p => p.squadra))], up = W.upcomingFor ? W.upcomingFor(f) : null;
  const side = (team, key, lambda) => {
    const name = W.pitchFindTeam(team, squads); if (!name) return null;
    const lu = up?.lineups?.[key], ids = lu ? new Set(lu.starters.map(p => p.id)) : null;
    const pool = all.filter(p => p.squadra === name && p.presenze >= 3 && (p.minutiMedia || 0) >= 30 && (!ids || ids.has(p.id)));
    const avg = 1.35, factor = lambda > 0 ? Math.max(.6, Math.min(1.6, lambda / avg)) : 1;
    const out = { squadra: team, formazione: lu ? (lu.confirmed ? "ufficiale" : "probabile") : "non ancora uscita" };
    for (const [label, metric, k, ctx] of PM) {
      const rows = pool.map(p => ({ p, pr: W.playerMarketProb(p, { metric, k, ctx, id: label }, factor, priors) })).filter(x => x.pr != null).sort((a, b) => b.pr - a.pr).slice(0, 3);
      out[label] = rows.map(x => ({ giocatore: x.p.nome, probabilita: Math.round(100 * x.pr) + "%", media_stagione: Math.round(100 * (x.p.stagione?.[metric]?.media || 0)) / 100 }));
    }
    return out;
  };
  return [side(f.home, "home", ga?.casa), side(f.away, "away", ga?.ospite)].filter(Boolean);
}

async function gatherData(s) {
  if (s.topic === "partita") {
    if (!s.home) throw Error("Scrivi almeno la squadra di casa.");
    const f = await findFixture(s.home, s.away || "");
    if (!f) throw Error("Non trovo questa partita nei prossimi giorni.");
    const d = await datiFor(f);
    if (d.errore) throw Error(d.errore);
    try { const g = await playerData(f, d.gol_attesi); if (g?.length) d.giocatori = g; } catch { /* giocatori non disponibili */ }
    try { const up = W.upcomingFor ? W.upcomingFor(f) : null; if (up?.referee) d.arbitro = up.referee; } catch { /* */ }
    return { topic: "analisi statistica della partita " + d.partita, data: clean(d), meta: { home: f.home, away: f.away, competition: f._competition || "" } };
  }
  if (s.topic === "testo") throw Error("__testo");
  if (s.topic === "presentazione") {
    return { topic: "il video di presentazione del nuovo canale YouTube e TikTok WINPULSE (trailer del canale): chi siamo e cosa troverà chi si iscrive", data: {
      canale: "WINPULSE", conduttore: "Mister, il presentatore del canale",
      cosa_trovi: ["analisi statistiche delle partite dei principali campionati europei e delle coppe", "probabilità calcolate da un modello matematico con intelligenza artificiale che si ricontrolla su migliaia di partite reali", "gol attesi, forma delle squadre, formazioni e assenti, stanchezza e calendario", "le giocate statisticamente più probabili del giorno, spiegate in un minuto", "i risultati verificati della settimana: ogni previsione resta registrata, anche quando va male"],
      tono: "trasparenza prima di tutto: numeri veri, nessuna promessa di vincita",
      invito_finale: "iscriversi al canale e attivare la campanella"
    }, meta: { promo: true } };
  }
  if (s.topic === "settimana") {
    const r = await fetch("./api/daily-doubles", { cache: "no-store" }).then(x => x.json());
    const since = new Date(Date.now() - 7 * 864e5).toISOString().slice(0, 10);
    const rows = (r.dailyDoubles || []).filter(x => x.day >= since && (x.status === "won" || x.status === "lost"));
    if (!rows.length) throw Error("Nessuna giocata del giorno chiusa negli ultimi 7 giorni.");
    return { topic: "i risultati verificati della settimana delle giocate del giorno di WINPULSE, registrate prima delle partite", data: {
      vinte: rows.filter(x => x.status === "won").length, perse: rows.filter(x => x.status === "lost").length,
      giocate: rows.map(x => ({ giorno: x.day, esito: x.status === "won" ? "vinta" : "persa", partite: (x.selections || []).map(p => ({ partita: p.home + " – " + p.away, mercato: p.market, probabilita_stimata: Math.round(p.prob) + "%", risultato: p.score || null, esito: p.result })) }))
    } };
  }
  const t = await tools.giocate_di_oggi();
  if (t.errore) throw Error(t.errore);
  return { topic: "le giocate statisticamente più probabili di oggi secondo il modello WINPULSE", data: clean({ partite_analizzate: t.partite_oggi, giocate: (t.giocate || []).slice(0, 5) }) };
}

export function mountStudio(c) {
  const s = Object.assign({ topic: "oggi", seconds: 70, home: "", away: "" }, load());
  c.innerHTML = '<div class="section-head"><div><div class="auto-kicker">WINPULSE / STUDIO VIDEO</div><h2>Studio video con Mister</h2><p>Crea un video verticale da 1 a 4 minuti per YouTube, Shorts e TikTok: Mister presenta le statistiche con la sua voce. Gratis, si registra sul telefono.</p></div></div>' +
    '<div class="panel"><h3>1. Di cosa parla</h3><div class="calc-grid"><label>Argomento<select id="stTopic"><option value="oggi">Le giocate più probabili di oggi</option><option value="partita">Una partita</option><option value="settimana">I risultati della settimana</option><option value="presentazione">Presentazione del canale WINPULSE</option><option value="testo">Testo mio (Mister legge quello che scrivo)</option></select></label>' +
    '<label>Durata<select id="stSecs"><option value="60">1 minuto</option><option value="80">1 minuto e 20</option><option value="120">2 minuti</option><option value="180">3 minuti</option><option value="240">4 minuti</option></select></label></div>' +
    '<div class="calc-grid" id="stMatch" style="margin-top:8px"><label>Squadra di casa<input id="stHome" type="text" placeholder="es. Inter"></label><label>Squadra ospite<input id="stAway" type="text" placeholder="es. Milan"></label><label>Di cosa parlare<select id="stFocus"><option value="completo">Tutto: squadre, giocatori, falli</option><option value="squadre">Squadre: forma, gol attesi, risultato</option><option value="giocatori">Giocatori: marcatori e tiri</option><option value="falli">Falli, cartellini e arbitro</option></select></label></div>' +
    '<div id="stOwn" style="margin-top:8px"><label class="calc-grid"><span>Il tuo testo (Mister lo legge così com\'è)<textarea id="stOwnText" rows="7" placeholder="Scrivi qui quello che deve dire Mister…" style="width:100%;padding:9px;border-radius:10px;border:1px solid var(--line,#26314d);background:rgba(255,255,255,.04);color:inherit;font:inherit"></textarea></span></label></div>' +
    '<label class="calc-grid" id="stNoteBox" style="margin-top:8px"><span>Indicazioni per Mister (facoltativo)<input id="stNote" type="text" placeholder="es. parla soprattutto di Lautaro e dei tiri in porta"></span></label>' +
    '<div class="actions" style="margin-top:12px"><button class="primary" id="stWrite">✍️ Scrivi il testo</button></div><div id="stMsg"></div></div>' +
    '<div id="stScript"></div>' +
    '<p class="small-note">Il video parla solo di statistiche: niente nomi di bookmaker, quote da giocare o inviti a scommettere. Quando lo carichi, segnala su YouTube e TikTok che è un contenuto creato con l\'IA.</p>';
  const $ = q => c.querySelector(q);
  $("#stTopic").value = s.topic; $("#stSecs").value = String(s.seconds); $("#stHome").value = s.home; $("#stAway").value = s.away; $("#stFocus").value = s.focus || "completo"; $("#stNote").value = s.note || ""; $("#stOwnText").value = s.own || "";
  const showMatch = () => { const v = $("#stTopic").value; $("#stMatch").style.display = v === "partita" ? "" : "none"; $("#stFocus").closest("label").style.display = v === "partita" ? "" : "none"; $("#stOwn").style.display = v === "testo" ? "" : "none"; $("#stNoteBox").style.display = v === "testo" ? "none" : ""; $("#stSecs").closest("label").style.display = v === "testo" ? "none" : ""; };
  showMatch();
  const read = () => { s.topic = $("#stTopic").value; s.seconds = +$("#stSecs").value; s.home = $("#stHome").value.trim(); s.away = $("#stAway").value.trim(); s.focus = $("#stFocus").value; s.note = $("#stNote").value.trim(); s.own = $("#stOwnText").value; save(s); };
  c.addEventListener("change", e => { if (e.target.id === "stTopic") { showMatch(); read(); msg(""); if (s.topic === "testo") buildOwn(); else drawScript(); return; } read(); });
  c.addEventListener("input", e => { if (e.target.id === "stOwnText" || e.target.id === "stNote") read(); if (e.target.id === "stOwnText") { clearTimeout(ownT); ownT = setTimeout(buildOwn, 400); } });
  // Testo mio: il riquadro 2 e il tasto Registra si aggiornano mentre scrivi, senza passaggi in più.
  const buildOwn = () => {
    const txt = (s.own || "").replace(/\s+/g, " ").trim();
    if (txt.length < 10) { if (s.script?.topic === "testo") { s.script = null; save(s); drawScript(); } return false; }
    const sent = txt.match(/[^.!?]+[.!?]*/g) || [txt], segs = [];
    for (const x of sent.map(z => z.trim()).filter(Boolean)) { if (segs.length && (segs[segs.length - 1] + " " + x).length < 170) segs[segs.length - 1] += " " + x; else segs.push(x); }
    s.script = { titolo: txt.split(" ").slice(0, 8).join(" "), segmenti: segs.map(x => ({ testo: x, schermo: "" })), descrizione: "", hashtag: ["#calcio", "#statistiche", "#WINPULSE"], meta: {}, topic: "testo" };
    save(s); drawScript(); return true;
  };
  let ownT = 0;
  const msg = (t, warn) => { $("#stMsg").innerHTML = t ? '<div class="notice' + (warn ? " warn" : "") + '" style="margin-top:10px">' + t + '</div>' : ""; };
  $("#stWrite").addEventListener("click", async () => {
    read(); const b = $("#stWrite"); b.disabled = true; msg("Raccolgo i numeri…");
    if (s.topic === "testo") { const ok = buildOwn(); b.disabled = false; if (!ok) { msg("Scrivi prima il testo che deve leggere Mister.", true); return; } msg("✅ Testo pronto: tocca 🎬 Registra il video qui sotto."); $("#stScript").scrollIntoView({ behavior: "smooth", block: "start" }); return; }
    try {
      const d = await gatherData(s);
      if (s.topic === "partita") { d.focus = s.focus; }
      msg("Mister scrive il testo…");
      const r = await fetch("./api/mister", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ script: { topic: d.topic, data: d.data, seconds: s.seconds, focus: d.focus || null, note: s.note || "" } }) });
      const j = await r.json(); if (!r.ok) throw Error(j.error || "Testo non disponibile");
      j.meta = d.meta || {}; j.topic = s.topic; s.script = j; save(s); msg(""); drawScript();
    } catch (e) { msg(esc(e.message), true); }
    finally { b.disabled = false; }
  });
  function drawScript() {
    const j = s.script; if (!j || (j.topic ? j.topic !== s.topic : s.topic === "testo")) { $("#stScript").innerHTML = ""; return; } // Mostra solo il testo dell'argomento scelto.
    const words = j.segmenti.reduce((a, x) => a + x.testo.split(/\s+/).length, 0);
    $("#stScript").innerHTML = '<div class="panel"><h3>2. Il testo</h3><label class="calc-grid"><span>Titolo<input id="stTitle" type="text" value="' + esc(j.titolo || "") + '"></span></label>' +
      '<p class="small-note">' + words + ' parole · circa ' + Math.round(words / 2.6) + ' secondi. Puoi correggere ogni frase e la scritta a schermo.</p>' +
      j.segmenti.map((x, i) => '<div class="st-seg"><input type="text" data-sc="' + i + '" value="' + esc(x.schermo) + '" placeholder="Scritta a schermo"><textarea data-tx="' + i + '" rows="2">' + esc(x.testo) + '</textarea></div>').join("") +
      '<div class="actions" style="margin-top:12px;flex-wrap:wrap"><button class="primary" id="stRec">🎬 Registra il video</button><button class="secondary" id="stCopy">📋 Copia titolo, descrizione e hashtag</button></div><div id="stRecMsg"></div></div>';
    c.querySelectorAll("[data-tx]").forEach(t => t.addEventListener("input", () => { j.segmenti[+t.dataset.tx].testo = t.value; save(s); }));
    c.querySelectorAll("[data-sc]").forEach(t => t.addEventListener("input", () => { j.segmenti[+t.dataset.sc].schermo = t.value; save(s); }));
    $("#stTitle").addEventListener("input", e => { j.titolo = e.target.value; save(s); });
    $("#stCopy").addEventListener("click", async () => { const txt = (j.titolo || "") + "\n\n" + (j.descrizione || "") + "\nContenuto creato con l'IA. Statistiche, non certezze. 18+\n\n" + (j.hashtag || []).join(" "); try { await navigator.clipboard.writeText(txt); $("#stCopy").textContent = "✅ Copiato"; } catch { prompt("Copia il testo:", txt); } });
    $("#stRec").addEventListener("click", () => record(j, $("#stRec"), $("#stRecMsg")));
  }
  if (s.topic === "testo" && (s.own || "").trim().length >= 10) buildOwn(); else drawScript();
}

// ---------------- Registrazione ----------------
function pcmToBuffer(ctx, b64, rate) {
  const bin = atob(b64), n = bin.length >> 1, raw = new Float32Array(n);
  for (let i = 0; i < n; i++) { let v = bin.charCodeAt(2 * i) | (bin.charCodeAt(2 * i + 1) << 8); if (v >= 32768) v -= 65536; raw[i] = v / 32768; }
  let x = raw; try { x = timeStretch(trimSilence(raw, rate), rate, SPEED); } catch { x = raw; }
  const buf = ctx.createBuffer(1, Math.max(1, x.length), rate); buf.getChannelData(0).set(x); return buf;
}
// Divide l'audio di un gruppo di frasi: punto stimato dalla lunghezza del testo, poi la pausa più silenziosa lì vicino.
function splitBuffer(ctx, buf, texts) {
  if (texts.length < 2) return [buf];
  const x = buf.getChannelData(0), rate = buf.sampleRate, tot = texts.reduce((a, t) => a + t.length, 0), win = Math.round(rate * .02), cuts = [0];
  let acc = 0;
  for (let i = 0; i < texts.length - 1; i++) {
    acc += texts[i].length; const est = Math.round(x.length * acc / tot), r = Math.round(rate * .6);
    let best = est, bestE = Infinity;
    for (let p = Math.max(cuts[cuts.length - 1] + win, est - r); p < Math.min(x.length - win, est + r); p += win >> 1) { let e = 0; for (let j = 0; j < win; j++) e += x[p + j] * x[p + j]; e += Math.abs(p - est) / r * 1e-3 * win; if (e < bestE) { bestE = e; best = p + (win >> 1); } }
    cuts.push(best);
  }
  cuts.push(x.length);
  return texts.map((_, i) => { const a = cuts[i], b = cuts[i + 1], out = ctx.createBuffer(1, Math.max(1, b - a), rate); out.getChannelData(0).set(x.subarray(a, b)); return out; });
}
async function voice(text) {
  for (let i = 0; i < 4; i++) {
    const r = await fetch("./api/mister", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ tts: text, voice: VOICE }) });
    const d = await r.json().catch(() => ({}));
    if (r.ok && d.audio) return d;
    if (r.status === 429 || r.status === 503) { await new Promise(res => setTimeout(res, 12000 * (i + 1))); continue; }
    throw Error(d.error || "voce non disponibile");
  }
  throw Error("La voce di Mister è occupata (limite gratuito di Google). Riprova tra qualche minuto.");
}
function wrap(g, text, max) { const out = []; let line = ""; for (const w of String(text).split(/\s+/)) { const t = line ? line + " " + w : w; if (g.measureText(t).width > max && line) { out.push(line); line = w; } else line = t; } if (line) out.push(line); return out; }
function round(g, x, y, w, h, r) { g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r); g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath(); }

async function record(j, btn, out) {
  const say = (t, warn) => { out.innerHTML = t ? '<div class="notice' + (warn ? " warn" : "") + '" style="margin-top:10px">' + t + '</div>' : ""; };
  if (typeof MediaRecorder === "undefined" || !HTMLCanvasElement.prototype.captureStream) { say("Questo browser non può registrare video. Usa Chrome aggiornato.", true); return; }
  const segs = j.segmenti.filter(x => x.testo.trim());
  btn.disabled = true;
  const overlay = document.createElement("div"); overlay.className = "st-overlay";
  overlay.innerHTML = '<canvas width="1080" height="1920"></canvas><div class="st-avatar"></div><div class="st-status">Preparo lo studio…</div><button class="secondary st-stop" type="button">Annulla</button>';
  document.body.appendChild(overlay);
  const status = t => { overlay.querySelector(".st-status").textContent = t; };
  let cancelled = false; overlay.querySelector(".st-stop").onclick = () => { cancelled = true; };
  const main = W.__mister; try { main?.head?.stop(); W.speechSynthesis?.cancel(); } catch { /* */ }
  let head = null, rec = null;
  try {
    // 1. Personaggio
    const { TalkingHead } = await import("./talkinghead.mjs");
    const box = overlay.querySelector(".st-avatar"), dpr = W.devicePixelRatio || 1;
    head = new TalkingHead(box, { ttsEndpoint: "", lipsyncModules: ["it"], lipsyncLang: "it", cameraView: "upper", cameraRotateEnable: false, cameraPanEnable: false, cameraZoomEnable: false, modelPixelRatio: 2 / dpr, modelFPS: 30, avatarMood: "happy", lightAmbientIntensity: 1.15, lightDirectColor: 0xffe8d2, lightDirectIntensity: 12, lightSpotIntensity: 4, lightSpotColor: 0xfff3e0, lightSpotPhi: 0.2, lightSpotTheta: 3.6 });
    try { await head.audioCtx.resume(); } catch { /* */ }
    status("Mister si prepara…");
    await head.showAvatar({ url: "./mister/mister.glb?v=suit2", body: "M", avatarMood: "happy", lipsyncLang: "it", retarget: { Neck: { z: -0.01, rx: -0.15 }, Neck1: { z: -0.01, rx: -0.15 }, Neck2: { z: -0.01, rx: -0.15 }, LeftShoulder: { rz: -0.3 }, RightShoulder: { rz: 0.3 }, scaleToEyesLevel: 1.0, origin: { y: -0.1 } }, baseline: { headRotateX: -0.04, eyeBlinkLeft: 0.05, eyeBlinkRight: 0.05 } });
    try { head.armature.traverse(o => { if (o.isMesh && /Head|Body/i.test(o.name) && o.material) { o.material.roughness = Math.max(0.72, o.material.roughness ?? 0); if ("specularIntensity" in o.material) o.material.specularIntensity = 0.25; o.material.needsUpdate = true; } }); } catch { /* */ }
    // 2. Voce di tutte le frasi prima di registrare
    // Poche richieste a Google: le frasi vanno a gruppi (max 560 caratteri) e l'audio di ogni gruppo si divide per frase.
    const groups = []; for (let i = 0; i < segs.length; i++) { const last = groups[groups.length - 1], t = segs[i].testo; if (last && (last.text + " " + t).length <= 560) { last.ids.push(i); last.text += " " + t; } else groups.push({ ids: [i], text: t }); }
    const bufs = [];
    for (let k = 0; k < groups.length; k++) { if (cancelled) throw Error("annullato"); status("Preparo la voce " + (k + 1) + "/" + groups.length + "…"); const gr = groups[k], d = await voice(gr.text); splitBuffer(head.audioCtx, pcmToBuffer(head.audioCtx, d.audio, d.rate || 24000), gr.ids.map(i => segs[i].testo)).forEach(b => bufs.push(b)); }
    // 3. Composizione del fotogramma (dentro il disegno 3D, quando l'immagine del personaggio è pronta)
    const cv = overlay.querySelector("canvas"), g = cv.getContext("2d"), glc = box.querySelector("canvas");
    let logo = null; try { logo = new Image(); logo.src = "./icons/icon-512.png"; await logo.decode(); } catch { logo = null; }
    const meta = j.meta || {};
    // Niente loghi ufficiali dei club nei video pubblici (sono marchi registrati): solo iniziali e nome.
    const lh = null, la = null;
    const initials = n => String(n || "").split(/\s+/).filter(w => w.length > 2 || /^[A-Z]/.test(w)).slice(0, 2).map(w => w[0]).join("").toUpperCase() || "?";
    let cur = -1, segStart = 0, t0 = performance.now();
    const acc = g.createLinearGradient(0, 0, 1080, 0); acc.addColorStop(0, "#C8FF3D"); acc.addColorStop(.55, "#3DFFB0"); acc.addColorStop(1, "#22D3EE");
    const F = (w, s) => w + " " + s + "px Sora, Inter, system-ui, sans-serif";
    const compose = () => {
      const t = (performance.now() - t0) / 1000;
      drawBg(g, t);
      // Dietro a Mister: la scritta WINPULSE e, per una partita, i loghi delle due squadre.
      g.save(); g.globalAlpha = .09; g.fillStyle = "#C8FF3D"; g.font = F(800, 210); g.textAlign = "center"; g.fillText("WIN", 540, 1010); g.fillText("PULSE", 540, 1215); g.restore();
      if (meta.home || meta.away) {
        const badge = (img, name, cx) => { const cy = 760, r = 125; g.save(); g.globalAlpha = .92; g.beginPath(); g.arc(cx, cy, r, 0, 7); g.fillStyle = "rgba(255,255,255,.07)"; g.fill(); g.lineWidth = 4; g.strokeStyle = "rgba(200,255,61,.45)"; g.stroke();
          if (img) { const s = 190, k = Math.min(s / img.width, s / img.height); g.drawImage(img, cx - img.width * k / 2, cy - img.height * k / 2, img.width * k, img.height * k); }
          else { g.fillStyle = "#e8eefc"; g.font = F(800, 92); g.textAlign = "center"; g.fillText(initials(name), cx, cy + 32); }
          g.font = F(700, 34); g.fillStyle = "#e8eefc"; g.textAlign = "center"; g.fillText(String(name).slice(0, 18), cx, cy + r + 50); g.restore(); };
        badge(lh, meta.home, 175); badge(la, meta.away, 905);
        g.save(); g.fillStyle = "rgba(255,255,255,.55)"; g.font = F(800, 54); g.textAlign = "center"; g.fillText("VS", 540, 780); g.restore();
      } else if (meta.promo && logo) { g.save(); g.globalAlpha = .95; g.drawImage(logo, 540 - 130, 640, 260, 260); g.restore(); }
      if (glc && glc.width) { const h = 1330, w = h * glc.width / glc.height; g.drawImage(glc, (1080 - w) / 2, 470, w, h); }
      if (logo) g.drawImage(logo, 60, 70, 84, 84);
      g.fillStyle = "#e8eefc"; g.font = F(800, 46); g.fillText("WINPULSE", 162, 118); g.fillStyle = "#8d9abb"; g.font = F(600, 24); g.fillText("STATISTICHE DI CALCIO", 164, 152);
      g.fillStyle = "#e8eefc"; g.font = F(800, 50); wrap(g, j.titolo || "", 960).slice(0, 2).forEach((l, i) => g.fillText(l, 60, 240 + i * 62));
      const seg = segs[cur];
      if (seg?.schermo) { const k = Math.min(1, (t - segStart) / .35), sc = .85 + .15 * k; g.save(); g.globalAlpha = k; g.translate(540, 450); g.scale(sc, sc); g.font = F(800, 66); const ls = wrap(g, seg.schermo, 880).slice(0, 2), bw = Math.min(980, Math.max(...ls.map(l => g.measureText(l).width)) + 80), bh = ls.length * 78 + 40; round(g, -bw / 2, -bh / 2, bw, bh, 30); g.fillStyle = "rgba(8,12,24,.82)"; g.fill(); g.strokeStyle = "rgba(200,255,61,.7)"; g.lineWidth = 4; g.stroke(); g.fillStyle = acc; g.textAlign = "center"; ls.forEach((l, i) => g.fillText(l, 0, -bh / 2 + 20 + 62 + i * 78)); g.restore(); g.textAlign = "left"; }
      if (seg) { g.font = F(700, 44); const ls = wrap(g, seg.testo, 940).slice(0, 4), bh = ls.length * 58 + 44; round(g, 50, 1700 - bh, 980, bh, 26); g.fillStyle = "rgba(6,9,18,.78)"; g.fill(); g.fillStyle = "#ffffff"; ls.forEach((l, i) => g.fillText(l, 76, 1700 - bh + 62 + i * 58)); }
      g.fillStyle = "#8d9abb"; g.font = F(600, 28); g.textAlign = "center"; g.fillText("Statistiche, non certezze · Contenuto creato con l'IA · 18+", 540, 1860); g.textAlign = "left";
    };
    const rr = head.renderer, render0 = rr.render.bind(rr);
    rr.render = (scene, cam) => { render0(scene, cam); try { compose(); } catch { /* */ } };
    // 4. Audio + video in un unico file
    const dest = head.audioCtx.createMediaStreamDestination(); head.audioReverbNode.connect(dest);
    const stream = new MediaStream([...cv.captureStream(30).getVideoTracks(), ...dest.stream.getAudioTracks()]);
    const types = ["video/mp4;codecs=avc1,mp4a.40.2", "video/mp4", "video/webm;codecs=vp9,opus", "video/webm"], type = types.find(x => MediaRecorder.isTypeSupported(x)) || "video/webm";
    rec = new MediaRecorder(stream, { mimeType: type, videoBitsPerSecond: segs.length > 14 ? 3.5e6 : 5e6 }); const chunks = []; rec.ondataavailable = e => e.data.size && chunks.push(e.data);
    const stopped = new Promise(r => rec.onstop = r);
    const total = bufs.reduce((a, b) => a + b.duration + .35, 1.6);
    rec.start(500); t0 = performance.now(); status("● Registrazione…");
    try { head.playGesture("handup", 2); } catch { /* */ }
    await new Promise(r => setTimeout(r, 700));
    for (let i = 0; i < segs.length; i++) {
      if (cancelled) break;
      cur = i; segStart = (performance.now() - t0) / 1000;
      status("● Registrazione " + Math.round(segStart) + "/" + Math.round(total) + " s");
      const buf = bufs[i], ms = buf.duration * 1000, words = segs[i].testo.split(/\s+/).filter(Boolean), wts = words.map(w => Math.max(2, w.length)), tot = wts.reduce((a, b) => a + b, 0);
      let tt = 120; const wtimes = [], wdurations = []; for (const w of wts) { const dd = (ms - 250) * w / tot; wtimes.push(tt); wdurations.push(dd * .9); tt += dd; }
      head.speakAudio({ audio: buf, words, wtimes, wdurations }, { lipsyncLang: "it" });
      try { if (i % 3 === 1) head.speakWithHands?.(); if (i % 4 === 0) head.lookAtCamera?.(1500); } catch { /* */ }
      await new Promise(r => setTimeout(r, ms + 350));
    }
    cur = segs.length - 1; await new Promise(r => setTimeout(r, 900));
    rec.stop(); await stopped;
    if (cancelled) throw Error("annullato");
    const ext = type.includes("mp4") ? "mp4" : "webm", blob = new Blob(chunks, { type: type.split(";")[0] }), name = "winpulse-mister-" + new Date().toISOString().slice(0, 10) + "." + ext;
    overlay.remove();
    const file = new File([blob], name, { type: blob.type });
    const url = URL.createObjectURL(blob), mb = (blob.size / 1048576).toFixed(1);
    say('✅ Video pronto: ' + Math.round(total) + ' secondi, ' + ext.toUpperCase() + ', ' + mb + ' MB.<div class="actions" style="margin-top:10px;flex-wrap:wrap"><a class="primary" id="stDl" href="' + url + '" download="' + name + '" style="text-decoration:none">⬇️ Scarica il video</a><button class="secondary" id="stShare" type="button">📤 Condividi</button></div><video src="' + url + '" controls playsinline style="width:100%;max-width:320px;margin-top:10px;border-radius:14px;background:#000"></video><small class="small-note" style="display:block">Il video si salva nella cartella Download del telefono. Resta qui finché non chiudi la pagina.</small>');
    const share = async () => { try { if (navigator.canShare && navigator.canShare({ files: [file] })) { await navigator.share({ files: [file], title: j.titolo || "WINPULSE" }); return; } } catch (e) { if (e?.name === "AbortError") return; } out.querySelector("#stDl").click(); };
    out.querySelector("#stShare").addEventListener("click", share);
  } catch (e) {
    try { if (rec && rec.state !== "inactive") rec.stop(); } catch { /* */ }
    overlay.remove();
    if (e.message !== "annullato") say("Registrazione non riuscita: " + esc(e.message), true);
  } finally {
    try { head?.stop(); head?.renderer?.dispose?.(); head?.audioCtx?.close?.(); } catch { /* */ }
    try { main?.head?.start(); } catch { /* */ }
    btn.disabled = false;
  }
}
