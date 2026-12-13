// Diagnostica: risultati finali da PitchAPI per alcune partite (usa PITCHAPI_API_KEY, non la stampa).
const { pitchResults } = await import("../functions/_lib/pitch-results.js");
const picks = [
  { date: "2026-12-12", home: "Fleetwood Town", away: "Swindon Town" },
  { date: "2026-12-12", home: "Sampdoria", away: "Vicenza" },
  { date: "2026-12-12", home: "Lecce", away: "Sassuolo" },
  { date: "2026-12-12", home: "Stevenage", away: "Stockport County" },
  { date: "2026-12-13", home: "Bandirmaspor", away: "Kayserispor" },
  { date: "2026-12-13", home: "Willem II", away: "ADO Den Haag" },
  { date: "2026-12-10", home: "Jagiellonia", away: "Crystal Palace" },
];
const t = Date.now();
const r = await pitchResults({ PITCHAPI_API_KEY: process.env.PITCHAPI_API_KEY }, picks, p => p.date + "|" + p.home + "|" + p.away);
console.log("ms", Date.now() - t);
for (const p of picks) { const x = r.get(p.date + "|" + p.home + "|" + p.away); console.log("ESITO", p.date, p.home, "-", p.away, "=>", x ? x.ft_home + "-" + x.ft_away + (x.ht_home != null ? " (HT " + x.ht_home + "-" + x.ht_away + ")" : "") : "non trovata/non finita"); }
