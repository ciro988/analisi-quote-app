// Diagnostica: manda una domanda a /api/mister del sito indicato e stampa la risposta (senza segreti).
const base = (process.argv[2] || "https://winpulse.pages.dev").replace(/\/$/, "");
const q = process.argv[3] || "Trovami 10 eventi over 1,5 primo tempo con alte probabilità di uscita";
const ctx = { today: "sabato 12 dicembre 2026", page: "home", competition: "Serie A", match: "nessuna", ticket: "vuota" };
const post = async b => { const r = await fetch(base + "/api/mister", { method: "POST", headers: { "content-type": "application/json", origin: base }, body: JSON.stringify(b) }); return { status: r.status, body: await r.json().catch(() => ({})) }; };
let contents = [{ role: "user", parts: [{ text: q }] }];
for (let step = 1; step <= 3; step++) {
  const t = Date.now(); const r = await post({ contents, ctx });
  const d = r.body; console.log(`step ${step}: HTTP ${r.status} in ${Date.now() - t} ms model=${d.model || "-"}`);
  if (d.error) { console.log("errore:", d.error, "| dettaglio:", d.detail, "| status:", d.status); break; }
  if (d.text) { console.log("testo:", d.text); break; }
  if (d.calls) {
    console.log("strumenti chiesti:", JSON.stringify(d.calls).slice(0, 600));
    const parts = [...(d.ready || []), ...d.calls.map(c => ({ functionResponse: { ...(process.env.WITH_ID ? { id: c.id } : {}), name: c.name, response: { esito: "ok", nota: "risposta di prova dalla diagnostica" } } }))];
    contents = [...d.contents, { role: "user", parts }];
  }
}
