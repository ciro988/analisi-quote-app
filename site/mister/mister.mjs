// "Mister" — l'assistente vocale di WINPULSE: personaggio 3D che parla, ascolta ("Ehi Mister") e comanda il sito.
import { tools, targetFor, context, prefetch } from "./mister-tools.mjs";

const W = window;
const $ = s => document.querySelector(s);
const store = { get(k, d) { try { const v = localStorage.getItem(k); return v === null ? d : JSON.parse(v); } catch { return d; } }, set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* */ } } };
const M = { head: null, ready: false, speaking: false, listening: false, wake: store.get("mister-wake", true), convo: false, tts: true, idle: null, lastUse: Date.now(), contents: [], busy: false, homeTimer: null };
W.__mister = M;

// ---------------- Interfaccia ----------------
function buildUI() {
  const stage = document.createElement("div");
  stage.id = "misterStage";
  stage.innerHTML = '<div id="misterAvatar" aria-hidden="true"></div><div id="misterLoading">Mister sta arrivando…</div><button id="misterTap" type="button" aria-label="Parla con Mister"></button><button id="misterHint" type="button" hidden>🎤 Tocca qui una volta e poi chiamami: "Ehi Mister"</button>';
  const panel = document.createElement("div");
  panel.id = "misterPanel"; panel.hidden = true;
  panel.innerHTML = '<div class="mister-head"><b>Mister</b><span id="misterStatus">Pronto</span><button type="button" id="misterClose" aria-label="Chiudi">✕</button></div>' +
    '<div id="misterLog" aria-live="polite"></div>' +
    '<div class="mister-input"><button type="button" id="misterMic" aria-label="Parla">🎤</button><input id="misterText" type="text" placeholder="Scrivi o tocca il microfono…" autocomplete="off"><button type="button" id="misterSend" aria-label="Invia">➤</button></div>' +
    '<label class="mister-wake"><input type="checkbox" id="misterWake" ' + (M.wake ? "checked" : "") + '> "Ehi Mister" sempre in ascolto (con il sito aperto)</label>' +
    '<div class="mister-foot"><button type="button" id="misterReset">Nuova chiacchierata</button><button type="button" id="misterHide">Nascondi Mister</button></div>';
  const badge = document.createElement("button");
  badge.id = "misterBadge"; badge.type = "button"; badge.textContent = "M"; badge.title = "Mostra Mister"; badge.hidden = true;
  document.body.append(stage, panel, badge);
  $("#misterTap").addEventListener("click", () => { togglePanel(true); M.convo = true; if (!M.listening) listenOnce(); });
  $("#misterHint").addEventListener("click", () => { $("#misterHint").hidden = true; M.wake = true; store.set("mister-wake", true); const c = $("#misterWake"); if (c) c.checked = true; startWake(true); say("Eccomi! Quando vuoi, chiamami: ehi Mister."); });
  $("#misterClose").addEventListener("click", () => togglePanel(false));
  $("#misterMic").addEventListener("click", () => { M.convo = true; listenOnce(); });
  $("#misterSend").addEventListener("click", sendTyped);
  $("#misterText").addEventListener("keydown", e => { if (e.key === "Enter") sendTyped(); });
  $("#misterWake").addEventListener("change", e => { M.wake = e.target.checked; store.set("mister-wake", M.wake); if (M.wake) startWake(); else stopWake(); });
  $("#misterReset").addEventListener("click", () => { M.contents = []; $("#misterLog").innerHTML = ""; say("Riparto da zero. Dimmi tutto!"); });
  $("#misterHide").addEventListener("click", () => { store.set("mister-on", false); store.set("mister-3d", false); stage.hidden = true; panel.hidden = true; badge.hidden = false; stopWake(); });
  badge.addEventListener("click", () => { store.set("mister-on", true); store.set("mister-3d", true); badge.hidden = true; stage.hidden = false; if (!M.head) startAvatar().then(() => idleLoop()); });
  // Torna nell'angolo quando si cambia pagina dal menu.
  document.addEventListener("click", e => { if (e.target.closest("[data-page]") && !e.target.closest("#misterPanel")) goHome(); }, true);
}
function togglePanel(open) { if (open) wakeUpIdle(); $("#misterPanel").hidden = !open; document.body.classList.toggle("mister-open", open); }
function status(t) { const s = $("#misterStatus"); if (s) s.textContent = t; }
function log(who, text) {
  const box = $("#misterLog"); if (!box) return;
  const p = document.createElement("p"); p.className = who === "tu" ? "mister-you" : "mister-him";
  p.textContent = text; box.append(p);
  while (box.children.length > 12) box.firstChild.remove();
  box.scrollTop = box.scrollHeight;
}
function sendTyped() { const i = $("#misterText"); const t = i.value.trim(); if (!t) return; i.value = ""; M.convo = false; ask(t); }

// ---------------- Personaggio 3D ----------------
async function startAvatar() {
  const box = $("#misterAvatar");
  try {
    const { TalkingHead } = await import("./talkinghead.mjs");
    M.head = new TalkingHead(box, {
      ttsEndpoint: "", lipsyncModules: ["it"], lipsyncLang: "it", cameraView: "full", cameraRotateEnable: false, cameraPanEnable: false, cameraZoomEnable: false,
      // La libreria moltiplica già per la densità dello schermo: prima risultava 2×3 = 6 volte la risoluzione sui telefoni (lentissimo).
      // Ora al massimo 1,5× in totale e 24 fotogrammi al secondo: a quella misura la differenza non si vede, il telefono respira.
      modelPixelRatio: Math.min(1, 1.5 / (W.devicePixelRatio || 1)), modelFPS: 24, avatarMood: "happy", lightAmbientIntensity: 1.15, lightDirectColor: 0xffe8d2, lightDirectIntensity: 12, lightSpotIntensity: 4, lightSpotColor: 0xfff3e0, lightSpotPhi: 0.2, lightSpotTheta: 3.6
    });
    await M.head.showAvatar({
      url: "./mister/mister.glb?v=suit2", body: "M", avatarMood: "happy", lipsyncLang: "it",
      retarget: { Neck: { z: -0.01, rx: -0.15 }, Neck1: { z: -0.01, rx: -0.15 }, Neck2: { z: -0.01, rx: -0.15 }, LeftShoulder: { rz: -0.3 }, RightShoulder: { rz: 0.3 }, scaleToEyesLevel: 1.0, origin: { y: -0.1 } },
      baseline: { headRotateX: -0.04, eyeBlinkLeft: 0.05, eyeBlinkRight: 0.05 }
    }, ev => { if (ev.lengthComputable) $("#misterLoading").textContent = "Mister sta arrivando… " + Math.round(100 * ev.loaded / ev.total) + "%"; });
    // Pelle meno lucida: niente macchie chiare sul viso.
    try { M.head.armature.traverse(o => { if (o.isMesh && /Head|Body/i.test(o.name) && o.material) { o.material.roughness = Math.max(0.72, o.material.roughness ?? 0); if ("specularIntensity" in o.material) o.material.specularIntensity = 0.25; o.material.needsUpdate = true; } }); } catch { /* */ }
    M.ready = true;
    $("#misterLoading").remove();
    document.getElementById("misterStage").classList.add("ready");
    document.addEventListener("visibilitychange", () => { if (document.hidden) { pauseWake(); } else if (!M.listening && !M.speaking) { resumeWake(); } if (!M.head) return; if (document.hidden) M.head.stop(); else M.head.start(); });
    if (!store.get("mister-hello", false)) { store.set("mister-hello", true); setTimeout(() => { M.head.playGesture("handup", 2.5); }, 800); }
  } catch (e) {
    // Senza 3D Mister funziona lo stesso: voce e comandi restano attivi.
    const l = $("#misterLoading"); if (l) l.textContent = "Mister (solo voce)";
    document.getElementById("misterStage").classList.add("no3d");
    console.warn("Mister 3D non disponibile:", e?.message || e);
  }
}
function gesture(name, mirror = false) { try { M.head?.playGesture(name, 2.5, mirror); } catch { /* */ } }
function mood(m) { try { M.head?.setMood(m); } catch { /* */ } }

// Si sposta accanto alla parte della pagina di cui parla e la indica.
function goTo(el) {
  const stage = $("#misterStage"); if (!stage || !el) return;
  el.scrollIntoView({ behavior: "smooth", block: "center" });
  setTimeout(() => {
    const r = el.getBoundingClientRect(), vw = W.innerWidth, vh = W.innerHeight, cur = stage.getBoundingClientRect(), sw = cur.width, sh = cur.height;
    const right = r.left + r.width / 2 < vw / 2;            // elemento a sinistra -> Mister a destra
    const x = right ? vw - sw - 6 : 6;
    const y = Math.max(70, Math.min(vh - sh - 80, r.top + Math.min(r.height, 300) / 2 - sh / 2));
    M.tx = (M.tx || 0) + (x - cur.left); M.ty = (M.ty || 0) + (y - cur.top);
    stage.style.transform = `translate(${M.tx}px, ${M.ty}px)`;
    el.classList.add("mister-highlight"); setTimeout(() => el.classList.remove("mister-highlight"), 4000);
    gesture("index", !right);
    clearTimeout(M.homeTimer); M.homeTimer = setTimeout(goHome, 12000);
  }, 450);
}
function goHome() { const s = $("#misterStage"); M.tx = 0; M.ty = 0; if (s) s.style.transform = ""; }

// ---------------- Voce: parlare ----------------
let voices = [];
function loadVoices() { voices = (W.speechSynthesis?.getVoices?.() || []).filter(v => /^it(-|_|$)/i.test(v.lang)); }
if (W.speechSynthesis) { loadVoices(); W.speechSynthesis.onvoiceschanged = loadVoices; }
function pickVoice() {
  const male = voices.find(v => /luca|diego|cosimo|giorgio|paolo|marco|male|uomo|itd|itc|-itc-|-itd-/i.test(v.name + " " + v.voiceURI));
  M.maleVoice = !!male;
  return male || voices.find(v => /google/i.test(v.name)) || voices[0] || null;
}
function cleanForSpeech(t) { return String(t).replace(/[*_#`>|]/g, " ").replace(/\s+/g, " ").trim(); }
function speakSentence(text) {
  return new Promise(resolve => {
    const words = text.split(" ").filter(Boolean);
    const rate = 1.2, wtimes = [], wdurations = []; let t = 0;
    for (const w of words) { const d = Math.max(140, w.replace(/[^\p{L}\p{N}]/gu, "").length * 62 / rate); wtimes.push(t); wdurations.push(d); t += d + 40; if (/[,;:]$/.test(w)) t += 180; }
    const lips = () => { try { M.head?.speakAudio({ words, wtimes, wdurations }, { lipsyncLang: "it" }); if (Math.random() < 0.6) M.head?.speakWithHands?.(); } catch { /* */ } };
    if (!W.speechSynthesis || !W.SpeechSynthesisUtterance) { lips(); setTimeout(resolve, t + 300); return; }
    const u = new SpeechSynthesisUtterance(text); u.lang = "it-IT"; u.rate = rate; const v = pickVoice(); if (v) u.voice = v; u.pitch = M.maleVoice ? 0.95 : 0.6;
    let done = false; const end = () => { if (!done) { done = true; resolve(); } };
    u.onstart = lips; u.onend = end; u.onerror = end;
    W.speechSynthesis.speak(u);
    setTimeout(end, t + 8000); // rete di sicurezza
  });
}
// Voce maschile neurale (Gemini). Se non disponibile, si usa la voce del telefono.
const VOICE = "Charon";
async function fetchVoice(text) {
  if (!M.tts) return null;
  try {
    const r = await fetch("./api/mister", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ tts: text, voice: VOICE }) });
    const d = await r.json().catch(() => ({}));
    if (!r.ok || !d.audio) { if (r.status === 429 || r.status === 503) { M.tts = false; setTimeout(() => { M.tts = true; }, 10 * 60000); } return null; }
    return d;
  } catch { return null; }
}
function audioCtx() { return M.head?.audioCtx || (M.ctx ||= new (W.AudioContext || W.webkitAudioContext)()); }
// Velocità della voce: 1 = originale. Accelera senza alzare il tono (WSOLA) e toglie i silenzi a inizio e fine frase.
const VOICE_SPEED = 1.2;
export function trimSilence(x, rate) {
  const thr = 0.012, pad = Math.round(rate * 0.04); let a = 0, b = x.length - 1;
  while (a < b && Math.abs(x[a]) < thr) a++; while (b > a && Math.abs(x[b]) < thr) b--;
  return x.subarray(Math.max(0, a - pad), Math.min(x.length, b + pad));
}
export function timeStretch(x, rate, speed) {
  if (speed <= 1.01 || x.length < rate * 0.2) return x;
  const N = Math.round(rate * 0.03), Hs = N >> 1, Ha = Math.round(Hs * speed), tol = Math.round(rate * 0.006);
  const win = new Float32Array(N); for (let i = 0; i < N; i++) win[i] = 0.5 - 0.5 * Math.cos(2 * Math.PI * i / N);
  const outLen = Math.ceil(x.length / speed) + N, y = new Float32Array(outLen), norm = new Float32Array(outLen);
  let prev = 0, o = 0;
  for (let ia = 0; ia + N + tol < x.length && o + N < outLen; ia += Ha, o += Hs) {
    let best = 0;
    if (o > 0) { let bc = -Infinity; const ref = prev + Hs;
      for (let d = -tol; d <= tol; d += 2) { const st = ia + d; if (st < 0) continue; let c = 0; for (let i = 0; i < Hs; i += 2) c += x[st + i] * x[ref + i]; if (c > bc) { bc = c; best = d } } }
    const st = Math.max(0, ia + best);
    for (let i = 0; i < N; i++) { y[o + i] += x[st + i] * win[i]; norm[o + i] += win[i]; }
    prev = st;
  }
  let end = outLen; while (end > 0 && norm[end - 1] === 0) end--;
  for (let i = 0; i < end; i++) if (norm[i] > 1e-3) y[i] /= norm[i];
  return y.subarray(0, end);
}
function pcmToBuffer(b64, rate) {
  const bin = atob(b64), n = bin.length >> 1, raw = new Float32Array(n);
  for (let i = 0; i < n; i++) { let v = bin.charCodeAt(2 * i) | (bin.charCodeAt(2 * i + 1) << 8); if (v >= 32768) v -= 65536; raw[i] = v / 32768; }
  let x = raw; try { x = timeStretch(trimSilence(raw, rate), rate, VOICE_SPEED); } catch { x = raw; }
  const buf = audioCtx().createBuffer(1, Math.max(1, x.length), rate); buf.getChannelData(0).set(x);
  return buf;
}
async function playVoice(text, d) {
  const buf = pcmToBuffer(d.audio, d.rate || 24000), ms = buf.duration * 1000;
  try { if (audioCtx().state !== "running") await audioCtx().resume(); } catch { /* */ }
  if (audioCtx().state !== "running") return false;
  const words = text.split(" ").filter(Boolean), weights = words.map(w => Math.max(2, w.length)), tot = weights.reduce((a, b) => a + b, 0);
  let t = 120; const wtimes = [], wdurations = [];
  for (const w of weights) { const dd = (ms - 250) * w / tot; wtimes.push(t); wdurations.push(dd * 0.9); t += dd; }
  if (M.head?.armature) { try { M.head.speakAudio({ audio: buf, words, wtimes, wdurations }, { lipsyncLang: "it" }); if (Math.random() < 0.6) M.head.speakWithHands?.(); } catch { return false; } }
  else { const src = audioCtx().createBufferSource(); src.buffer = buf; src.connect(audioCtx().destination); src.start(); }
  await new Promise(r => setTimeout(r, ms + 150));
  return true;
}
async function say(text) {
  log("mister", text);
  const clean = cleanForSpeech(text); if (!clean) return;
  M.speaking = true; status("Parla…"); pauseWake(); wakeUpIdle();
  const parts = (clean.match(/[^.!?]+[.!?]*/g) || [clean]).map(x => x.trim()).filter(Boolean);
  // Frasi corte unite a due a due: meno richieste, voce più fluida.
  const chunks = []; for (const p of parts) { if (chunks.length && (chunks[chunks.length - 1] + " " + p).length < 160) chunks[chunks.length - 1] += " " + p; else chunks.push(p); }
  let next = fetchVoice(chunks[0]);
  for (let i = 0; i < chunks.length; i++) {
    const d = await next;
    next = i + 1 < chunks.length ? fetchVoice(chunks[i + 1]) : null;
    if (!(d && await playVoice(chunks[i], d))) await speakSentence(chunks[i]);
  }
  M.speaking = false;
  if (M.convo && SR && !M.busyFollow) { status("Ti ascolto…"); setTimeout(() => listenOnce(true), 250); return; }
  status(M.wake ? "Dì \"Ehi Mister\"" : "Pronto"); resumeWake();
}

// ---------------- Voce: ascoltare ----------------
const SR = W.SpeechRecognition || W.webkitSpeechRecognition;
function listenOnce(followUp = false) {
  if (!SR) { togglePanel(true); status("Il microfono funziona in Chrome: intanto scrivi qui."); $("#misterText")?.focus(); return; }
  stopWake(true);
  try { W.speechSynthesis?.cancel(); } catch { /* */ }
  const rec = new SR(); rec.lang = "it-IT"; rec.interimResults = true; rec.maxAlternatives = 1;
  M.listening = true; status("Ti ascolto…"); $("#misterMic")?.classList.add("on");
  try { M.head?.lookAtCamera(500); M.head?.setMood("neutral"); } catch { /* */ }
  let final = "";
  rec.onresult = e => { let interim = ""; for (const r of e.results) { if (r.isFinal) final = r[0].transcript; else interim += r[0].transcript; } const i = $("#misterText"); if (i) i.value = final || interim; };
  rec.onerror = e => { if (e.error === "not-allowed") status("Consenti il microfono per parlare con Mister."); };
  rec.onend = () => { M.listening = false; $("#misterMic")?.classList.remove("on"); const i = $("#misterText"); const t = (final || i?.value || "").trim(); if (i) i.value = ""; if (t) { M.convo = true; ask(t); } else { M.convo = false; status(M.wake ? "Dì \"Ehi Mister\"" : "Pronto"); resumeWake(); } };
  rec.start();
}
// "Ehi Mister": ascolto continuo mentre il sito è aperto.
let wakeRec = null, wakePaused = false;
function startWake(fromTap = false) {
  if (!SR || !M.wake || wakeRec || M.listening || M.speaking) return;
  wakeRec = new SR(); wakeRec.lang = "it-IT"; wakeRec.continuous = true; wakeRec.interimResults = false;
  wakeRec.onresult = e => {
    const last = e.results[e.results.length - 1]; if (!last?.isFinal) return;
    const text = last[0].transcript.trim(), m = text.match(/\b(?:mist(?:er|e|a|ar|ero)|mr\.?|miste r)\b[\s,!.]*(.*)$/i);
    if (!m) return;
    togglePanel(true); M.convo = true;
    if (m[1] && m[1].trim().length > 3) ask(m[1].trim()); else { gesture("handup"); say("Dimmi tutto!"); }
  };
  wakeRec.onend = () => { wakeRec = null; if (M.wake && !wakePaused && !M.listening) setTimeout(startWake, 400); };
  wakeRec.onerror = e => { if (e.error === "network" || e.error === "audio-capture") { wakePaused = true; setTimeout(() => { wakePaused = false; if (M.wake && !document.hidden) startWake(); }, 3000); } if (e.error === "not-allowed" || e.error === "service-not-allowed") { wakeRec = null; const h = $("#misterHint"); if (h) h.hidden = false; status("Tocca Mister per attivare il microfono."); } };
  wakeRec.onstart = () => { const h = $("#misterHint"); if (h) h.hidden = true; };
  try { wakeRec.start(); status("Dì \"Ehi Mister\""); } catch { wakeRec = null; const h = $("#misterHint"); if (h) h.hidden = false; }
}
function stopWake(temporary = false) { if (!temporary) wakePaused = false; try { wakeRec?.abort(); } catch { /* */ } wakeRec = null; }
function pauseWake() { wakePaused = true; try { wakeRec?.abort(); } catch { /* */ } wakeRec = null; }
function resumeWake() { wakePaused = false; if (M.wake) setTimeout(startWake, 500); }

// Frase breve mentre lavora, così non resta in silenzio.
const FILLERS = {
  apri_partita: ["Fammi aprire la partita…", "Un attimo che te la apro…"], dati_partita: ["Fammi dare un'occhiata ai numeri…", "Un secondo che guardo bene…"],
  crea_schedina: ["Ti preparo la schedina, dammi un attimo…"], giocate_di_oggi: ["Vediamo cosa offre la giornata…"], statistiche_giocatore: ["Vediamo un po' le sue statistiche…"],
  aggiungi_alla_schedina: ["Te la metto subito in schedina…"], cerca_sul_web: ["Faccio una ricerca veloce…"]
};
const fillerAudio = {};
async function filler(tool) {
  const list = FILLERS[tool]; if (!list) return;
  const t = list[Math.floor(Math.random() * list.length)];
  log("mister", t);
  // La voce di Mister per le frasi di attesa viene preparata una volta e poi riusata subito.
  let d = fillerAudio[t] || store.get("mister-f-" + t, null);
  if (d) { fillerAudio[t] = d; playVoice(t, d); return; }
  try { M.head?.playGesture("index", 1.5); } catch { /* */ }
  fetchVoice(t).then(v => { if (v) { fillerAudio[t] = v; store.set("mister-f-" + t, v); } });
}

// ---------------- Animazioni quando non è in uso ----------------
let THREE = null;
async function three() { if (!THREE) THREE = await import("three"); return THREE; }
function freezeMoodPose() { const a = M.head?.animQueue?.find(x => x.template?.name === "pose"); if (a) a.ts[0] = Infinity; }
function clearProps() { for (const o of M.props || []) { o.parent?.remove(o); } M.props = []; const z = document.getElementById("misterZzz"); if (z) z.remove(); }
async function mug() {
  const T = await three(), g = new T.Group();
  const white = new T.MeshStandardMaterial({ color: 0x1b2333, roughness: 0.35 }), lime = new T.MeshStandardMaterial({ color: 0xc8ff3d, roughness: 0.5 }), coffee = new T.MeshStandardMaterial({ color: 0x3b2314, roughness: 0.2 });
  const body = new T.Mesh(new T.CylinderGeometry(0.038, 0.032, 0.09, 24), white); g.add(body);
  const band = new T.Mesh(new T.CylinderGeometry(0.0385, 0.0385, 0.018, 24, 1, true), lime); band.position.y = 0.012; g.add(band);
  const top = new T.Mesh(new T.CircleGeometry(0.034, 24), coffee); top.rotation.x = -Math.PI / 2; top.position.y = 0.04; g.add(top);
  const handle = new T.Mesh(new T.TorusGeometry(0.022, 0.006, 8, 16, Math.PI), white); handle.position.x = 0.04; handle.rotation.z = -Math.PI / 2; g.add(handle);
  return g;
}
async function desk() {
  const T = await three(), g = new T.Group();
  const wood = new T.MeshStandardMaterial({ color: 0x2a2f3a, roughness: 0.6 }), metal = new T.MeshStandardMaterial({ color: 0x111622, roughness: 0.4 }), screen = new T.MeshStandardMaterial({ color: 0x0b1222, emissive: 0x3dffb0, emissiveIntensity: 0.25 });
  const top = new T.Mesh(new T.BoxGeometry(0.9, 0.04, 0.42), wood); top.position.y = 0.42; g.add(top);
  for (const x of [-0.41, 0.41]) for (const z of [-0.17, 0.17]) { const leg = new T.Mesh(new T.BoxGeometry(0.035, 0.42, 0.035), metal); leg.position.set(x, 0.21, z); g.add(leg); }
  const lap = new T.Mesh(new T.BoxGeometry(0.32, 0.012, 0.22), metal); lap.position.set(0.18, 0.446, 0); g.add(lap);
  const scr = new T.Mesh(new T.BoxGeometry(0.32, 0.2, 0.01), screen); scr.position.set(0.18, 0.55, -0.11); scr.rotation.x = -0.25; g.add(scr);
  const m = await mug(); m.position.set(-0.25, 0.485, 0.05); g.add(m);
  g.position.set(0, 0, 0.34);
  return g;
}
async function idleRoutine(name) {
  const h = M.head; if (!h?.armature || M.busy || M.speaking || M.listening) return;
  clearProps(); M.idle = name;
  if (name === "caffe") {
    h.setMood("happy"); h.setPoseFromTemplate(h.poseTemplates.sitting, 1500); freezeMoodPose();
    // La tazza segue la mano destra (posizione nel mondo), così resta sempre visibile davanti a lui.
    const T = await three(), m = await mug(), hand = h.armature.getObjectByName("RightHand"), v = new T.Vector3();
    m.scale.setScalar(1.35); h.scene.add(m); M.props.push(m);
    const follow = () => { if (M.idle !== "caffe" || !m.parent) return; if (hand) { hand.getWorldPosition(v); m.position.set(v.x + 0.01, v.y + 0.035, v.z + 0.1); } requestAnimationFrame(follow); };
    follow();
  } else if (name === "pisolino") {
    h.setMood("sleep"); h.setPoseFromTemplate(h.poseTemplates.sitting, 1500); freezeMoodPose();
    const d = await desk(); h.scene.add(d); M.props.push(d);
    const z = document.createElement("div"); z.id = "misterZzz"; z.textContent = "Z z z"; document.getElementById("misterStage")?.append(z);
  } else if (name === "stiracchiata") {
    h.setMood("happy"); gesture("handup"); setTimeout(() => gesture("shrug"), 3000); setTimeout(() => { if (M.idle === "stiracchiata") M.idle = null; }, 7000);
  } else if (name === "passeggiata") {
    h.setMood("happy");
    try { await h.playAnimation("./mister/walking.fbx", null, 6); } catch { /* */ }
    setTimeout(() => { if (M.idle === "passeggiata") { try { h.stopAnimation(); } catch { /* */ } M.idle = null; } }, 6500);
  }
}
function wakeUpIdle() {
  M.lastUse = Date.now();
  if (!M.idle || !M.head?.armature) { M.idle = null; return; }
  const was = M.idle; M.idle = null; clearProps();
  try { M.head.stopAnimation?.(); M.head.setMood("happy"); M.head.setPoseFromTemplate(M.head.poseTemplates.side, 800); } catch { /* */ }
  if (was === "pisolino") gesture("handup");
}
function idleLoop() {
  setInterval(() => {
    const open = !document.getElementById("misterPanel")?.hidden;
    if (M.idle || open || M.busy || M.speaking || M.listening || document.hidden) return;
    const quiet = Date.now() - M.lastUse;
    if (quiet < 45000) return;
    const r = Math.random();
    idleRoutine(quiet > 5 * 60000 ? "pisolino" : r < 0.4 ? "caffe" : r < 0.65 ? "stiracchiata" : r < 0.85 ? "passeggiata" : "pisolino");
  }, 15000);
  // Dopo un po' si cambia attività.
  setInterval(() => { if (M.idle === "caffe" && Date.now() - M.lastUse > 4 * 60000) wakeUpIdle(); }, 60000);
}

// ---------------- Cervello ----------------
async function ask(text) {
  if (M.busy) return;
  wakeUpIdle();
  M.busy = true; togglePanel(true); log("tu", text); status("Ci penso…"); mood("neutral");
  M.contents.push({ role: "user", parts: [{ text }] });
  let saidFiller = false;
  try {
    for (let step = 0; step < 6; step++) {
      const res = await fetch("./api/mister", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ contents: M.contents, ctx: context() }) });
      const data = await res.json().catch(() => ({}));
      if (!res.ok || data.error) { M.contents.pop(); if (data.detail) console.warn("Mister:", data.detail); await say(data.error || "Non riesco a collegarmi, riprova tra poco."); break; }
      M.contents = data.contents || M.contents;
      if (data.text) { mood("happy"); await say(data.text); break; }
      const parts = [...(data.ready || [])];
      if (!saidFiller && (data.calls || []).length) { saidFiller = true; filler(data.calls[0].name); }
      for (const call of data.calls || []) {
        status("Sto facendo: " + call.name.replace(/_/g, " "));
        let out;
        if (call.name === "mostra") { const el = targetFor(call.args?.cosa); if (el) goTo(el); out = { ok: !!el, nota: el ? "indicato" : "questa parte non è sulla pagina aperta" }; }
        else if (tools[call.name]) { try { out = await tools[call.name](call.args || {}); } catch (e) { out = { errore: e.message }; } }
        else out = { errore: "strumento sconosciuto" };
        if (call.name === "apri_partita" && out?.ok) setTimeout(() => goTo(document.getElementById("marketSheet")), 900);
        parts.push({ functionResponse: { ...(call.id ? { id: call.id } : {}), name: call.name, response: out && typeof out === "object" && !Array.isArray(out) ? out : { risultato: out } } });
      }
      M.contents.push({ role: "user", parts });
    }
  } catch (e) { await say("Mi si è staccata la linea: " + (e.message || "errore") + "."); }
  // Tiene la conversazione corta (memoria della sessione).
  if (M.contents.length > 24) { const c = M.contents.slice(-24); const i = c.findIndex(x => x.role === "user" && x.parts?.[0]?.text); M.contents = i >= 0 ? c.slice(i) : []; }
  M.busy = false; status(M.wake ? "Dì \"Ehi Mister\"" : "Pronto");
}

// ---------------- Avvio ----------------
function boot() {
  buildUI();
  // Il personaggio 3D (modello da 5 MB animato di continuo) rallenta i telefoni: parte solo se lo accendi tu.
  if (store.get("mister-3d", false) !== true) { $("#misterStage").hidden = true; $("#misterBadge").hidden = false; return; }
  startAvatar().then(() => {
    idleLoop();
    const forced = new URLSearchParams(location.search).get("misteridle");
    if (forced) setTimeout(() => idleRoutine(forced), 1500);
  });
  setTimeout(prefetch, 4000);
  if (!SR) return;
  if (M.wake) startWake(); else { const h = $("#misterHint"); if (h) h.hidden = false; }
}
// Mister parte dopo che il sito ha caricato i dati, così i suoi 5 MB non rallentano la prima apertura.
const bootLater = () => setTimeout(() => (W.requestIdleCallback || (f => f()))(boot, { timeout: 4000 }), 4000);
if (document.readyState === "complete") bootLater(); else W.addEventListener("load", bootLater);
