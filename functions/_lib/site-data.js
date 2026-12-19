// I file in site/data/ vengono aggiornati di continuo dalle GitHub Actions.
// Per non rifare il sito su Cloudflare a ogni aggiornamento, li leggiamo direttamente da GitHub
// (sempre la versione più recente del branch winpulse-web). Se GitHub non risponde, si usa la copia pubblicata col sito.
export const DATA_RAW = "https://raw.githubusercontent.com/ciro988/analisi-quote-app/winpulse-web/site/data/";

export async function fetchSiteData(path, request, init = {}) {
  const clean = String(path).replace(/^\.?\/?data\//, "").replace(/^\//, "");
  try {
    const remote = await fetch(DATA_RAW + clean, init);
    if (remote.ok) return remote;
  } catch {}
  return fetch(new URL("/data/" + clean, request.url), init);
}
