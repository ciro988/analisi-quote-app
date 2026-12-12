// "Mister" — l'assistente vocale di WINPULSE: personaggio 3D che parla, ascolta ("Ehi Mister") e comanda il sito.
import { tools, targetFor, context } from "./mister-tools.mjs";

const W = window;
const $ = s => document.querySelector(s);
const store = { get(k, d) { try { const v = localStorage.getItem(k); return v === null ? d : JSON.parse(v); } catch { return d; } }, set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* */ } } };
const M = { head: null, ready: false, speaking: false, listening: false, wake: store.get("mister-wake", true), convo: false, contents: [], busy: false, homeTimer: null };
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
  $("#misterHide").addEventListener("click", () => { store.set("mister-on", false); stage.hidden = true; panel.hidden = true; badge.hidden = false; stopWake(); });
  badge.addEventListener("click", () => { store.set("mister-on", true); badge.hidden = true; stage.hidden = false; if (!M.head) startAvatar(); });
  // Torna nell'angolo quando si cambia pagina dal menu.
  document.addEventListener("click", e => { if (e.target.closest("[data-page]") && !e.target.closest("#misterPanel")) goHome(); }, true);
}
function togglePanel(open) { $("#misterPanel").hidden = !open; document.body.classList.toggle("mister-open", open); }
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
      modelPixelRatio: Math.min(W.devicePixelRatio || 1, 1.5), modelFPS: 30, avatarMood: "happy"
    });
    await M.head.showAvatar({
      url: "./mister/mister.glb", body: "M", avatarMood: "happy", lipsyncLang: "it",
      retarget: { Neck: { z: -0.01, rx: -0.15 }, Neck1: { z: -0.01, rx: -0.15 }, Neck2: { z: -0.01, rx: -0.15 }, LeftShoulder: { rz: -0.3 }, RightShoulder: { rz: 0.3 }, scaleToEyesLevel: 1.0, origin: { y: -0.1 } },
      baseline: { headRotateX: -0.04, eyeBlinkLeft: 0.05, eyeBlinkRight: 0.05 }
    }, ev => { if (ev.lengthComputable) $("#misterLoading").textContent = "Mister sta arrivando… " + Math.round(100 * ev.loaded / ev.total) + "%"; });
    M.ready = true;
    $("#misterLoading").remove();
    document.getElementById("misterStage").classList.add("ready");
    document.addEventListener("visibilitychange", () => { if (!M.head) return; if (document.hidden) M.head.stop(); else M.head.start(); });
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
  const male = voices.find(v => /luca|diego|cosimo|giorgio|male|uomo|itd|itc/i.test(v.name));
  return male || voices.find(v => /google/i.test(v.name)) || voices[0] || null;
}
function cleanForSpeech(t) { return String(t).replace(/[*_#`>|]/g, " ").replace(/\s+/g, " ").trim(); }
function speakSentence(text) {
  return new Promise(resolve => {
    const words = text.split(" ").filter(Boolean);
    const rate = 1.05, wtimes = [], wdurations = []; let t = 0;
    for (const w of words) { const d = Math.max(140, w.replace(/[^\p{L}\p{N}]/gu, "").length * 62 / rate); wtimes.push(t); wdurations.push(d); t += d + 40; if (/[,;:]$/.test(w)) t += 180; }
    const lips = () => { try { M.head?.speakAudio({ words, wtimes, wdurations }, { lipsyncLang: "it" }); if (Math.random() < 0.6) M.head?.speakWithHands?.(); } catch { /* */ } };
    if (!W.speechSynthesis || !W.SpeechSynthesisUtterance) { lips(); setTimeout(resolve, t + 300); return; }
    const u = new SpeechSynthesisUtterance(text); u.lang = "it-IT"; u.rate = rate; u.pitch = 0.92; const v = pickVoice(); if (v) u.voice = v;
    let done = false; const end = () => { if (!done) { done = true; resolve(); } };
    u.onstart = lips; u.onend = end; u.onerror = end;
    W.speechSynthesis.speak(u);
    setTimeout(end, t + 8000); // rete di sicurezza
  });
}
async function say(text) {
  log("mister", text);
  const clean = cleanForSpeech(text); if (!clean) return;
  M.speaking = true; status("Parla…"); pauseWake();
  const parts = clean.match(/[^.!?]+[.!?]*/g) || [clean];
  for (const s of parts) { if (s.trim()) await speakSentence(s.trim()); }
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
    const text = last[0].transcript.trim(), m = text.match(/\bmist(?:er|e|a|ar)\b[\s,!.]*(.*)$/i);
    if (!m) return;
    togglePanel(true); M.convo = true;
    if (m[1] && m[1].trim().length > 3) ask(m[1].trim()); else { gesture("handup"); say("Dimmi tutto!"); }
  };
  wakeRec.onend = () => { wakeRec = null; if (M.wake && !wakePaused && !M.listening) setTimeout(startWake, 400); };
  wakeRec.onerror = e => { if (e.error === "not-allowed" || e.error === "service-not-allowed") { wakeRec = null; const h = $("#misterHint"); if (h) h.hidden = false; status("Tocca Mister per attivare il microfono."); } };
  wakeRec.onstart = () => { const h = $("#misterHint"); if (h) h.hidden = true; };
  try { wakeRec.start(); status("Dì \"Ehi Mister\""); } catch { wakeRec = null; const h = $("#misterHint"); if (h) h.hidden = false; }
}
function stopWake(temporary = false) { if (!temporary) wakePaused = false; try { wakeRec?.abort(); } catch { /* */ } wakeRec = null; }
function pauseWake() { wakePaused = true; try { wakeRec?.abort(); } catch { /* */ } wakeRec = null; }
function resumeWake() { wakePaused = false; if (M.wake) setTimeout(startWake, 500); }

// ---------------- Cervello ----------------
async function ask(text) {
  if (M.busy) return;
  M.busy = true; togglePanel(true); log("tu", text); status("Ci penso…"); mood("neutral");
  M.contents.push({ role: "user", parts: [{ text }] });
  try {
    for (let step = 0; step < 6; step++) {
      const res = await fetch("./api/mister", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ contents: M.contents, ctx: context() }) });
      const data = await res.json().catch(() => ({}));
      if (!res.ok || data.error) { M.contents.pop(); if (data.detail) console.warn("Mister:", data.detail); await say(data.error || "Non riesco a collegarmi, riprova tra poco."); break; }
      M.contents = data.contents || M.contents;
      if (data.text) { mood("happy"); await say(data.text); break; }
      const parts = [...(data.ready || [])];
      for (const call of data.calls || []) {
        status("Sto facendo: " + call.name.replace(/_/g, " "));
        let out;
        if (call.name === "mostra") { const el = targetFor(call.args?.cosa); if (el) goTo(el); out = { ok: !!el, nota: el ? "indicato" : "questa parte non è sulla pagina aperta" }; }
        else if (tools[call.name]) { try { out = await tools[call.name](call.args || {}); } catch (e) { out = { errore: e.message }; } }
        else out = { errore: "strumento sconosciuto" };
        if (call.name === "apri_partita" && out?.ok) setTimeout(() => goTo(document.getElementById("marketSheet")), 900);
        parts.push({ functionResponse: { name: call.name, response: out && typeof out === "object" && !Array.isArray(out) ? out : { risultato: out } } });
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
  if (store.get("mister-on", true) === false) { $("#misterStage").hidden = true; $("#misterBadge").hidden = false; return; }
  startAvatar();
  if (!SR) return;
  if (M.wake) startWake(); else { const h = $("#misterHint"); if (h) h.hidden = false; }
}
if (document.readyState === "complete") setTimeout(boot, 1500); else W.addEventListener("load", () => setTimeout(boot, 1500));
