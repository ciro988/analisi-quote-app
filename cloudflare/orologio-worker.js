// WINPULSE · Orologio
// Worker Cloudflare con "Cron Trigger" ogni 2 minuti:
//  - ogni 2 minuti chiede al sito di controllare le partite in corso (notifiche in diretta delle schedine);
//  - ogni 30 minuti fa partire le automazioni su GitHub.
// Serve perché gli orari automatici di GitHub su questo progetto partono in ritardo o saltano.
// Segreto richiesto nel Worker: GITHUB_TOKEN (token GitHub con permesso "Actions: Read and write" sul repository).
const REPO = "ciro988/analisi-quote-app";

function rome() {
  const p = Object.fromEntries(new Intl.DateTimeFormat("en-GB", { timeZone: "Europe/Rome", hour: "2-digit", minute: "2-digit", hourCycle: "h23" }).formatToParts(new Date()).map(x => [x.type, x.value]));
  return { h: +p.hour, m: +p.minute };
}

async function dispatch(env, workflow, inputs) {
  const res = await fetch(`https://api.github.com/repos/${REPO}/actions/workflows/${workflow}/dispatches`, {
    method: "POST",
    headers: { authorization: "Bearer " + env.GITHUB_TOKEN, accept: "application/vnd.github+json", "x-github-api-version": "2022-11-28", "user-agent": "winpulse-orologio", "content-type": "application/json" },
    body: JSON.stringify(inputs ? { ref: "main", inputs } : { ref: "main" })
  });
  return workflow + ": " + res.status;
}

async function tick(env) {
  const { h, m } = rome(), first = m < 30, out = [];
  out.push(await dispatch(env, "winpulse-bots.yml", { bots: "auto" }));                       // bot: ogni 30 minuti
  out.push(await dispatch(env, "winpulse-daily-doubles-settlement.yml"));                      // chiusura quota del giorno
  if (first && h % 3 === 0) out.push(await dispatch(env, "winpulse-pitchapi-archive.yml"));    // dati PitchAPI: ogni 3 ore
  if (first && [8, 9, 10, 11, 14, 15, 16, 17].includes(h)) out.push(await dispatch(env, "winpulse-daily-doubles.yml")); // quota del giorno (non crea doppioni)
  if (first && h % 6 === 1) { out.push(await dispatch(env, "winpulse-odds-history.yml")); out.push(await dispatch(env, "winpulse-data-health.yml")); }
  if (first && h === 6) out.push(await dispatch(env, "winpulse-daily-archive.yml"));
  return out;
}

async function livePush() {
  try { const r = await fetch("https://winpulse.pages.dev/api/live-push", { method: "POST", headers: { "user-agent": "winpulse-orologio" } }); return "live: " + r.status; }
  catch (e) { return "live: errore " + e.message; }
}

export default {
  async scheduled(_event, env, ctx) {
    const { m } = rome();
    const jobs = [livePush()];
    // Le automazioni GitHub solo due volte l'ora (come prima), anche se l'orologio ora gira ogni 2 minuti.
    if (m % 30 < 2) jobs.push(tick(env).then(r => r.join(" | ")));
    ctx.waitUntil(Promise.all(jobs).then(r => console.log(r.join(" | "))));
  },
  // Apri l'indirizzo del Worker con /prova per vedere se funziona (risponde con i codici: 204 = partito).
  async fetch(request, env) {
    if (new URL(request.url).pathname !== "/prova") return new Response("WINPULSE orologio attivo", { headers: { "content-type": "text/plain; charset=utf-8" } });
    if (!env.GITHUB_TOKEN) return new Response("Manca il segreto GITHUB_TOKEN", { status: 500 });
    const r = await dispatch(env, "winpulse-data-health.yml");
    return new Response("Prova: " + r + (r.endsWith("204") ? "  → funziona!" : "  → controlla il token"), { headers: { "content-type": "text/plain; charset=utf-8" } });
  }
};
