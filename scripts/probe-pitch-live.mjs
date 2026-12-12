// Diagnostica: esegue la funzione /api/live-scores con la chiave PitchAPI e riassume il risultato.
const { onRequestGet } = await import("../functions/api/live-scores.js");
const t = Date.now(); const r = await onRequestGet({ env: { PITCHAPI_API_KEY: process.env.PITCHAPI_API_KEY } }); const d = await r.json();
console.log("HTTP", r.status, "in", Date.now() - t, "ms | fonte:", d.provider, "| partite:", d.count, "| live:", d.live, d.error || "", d.note || "");
const live = (d.matches || []).filter(m => m.status === "live");
for (const m of live.slice(0, 8)) console.log("LIVE", m.live_minute, m.period, m.home, m.home_score + "-" + m.away_score, m.away, "|", m.competition, "| HT", m.ht_home ?? "-", m.ht_away ?? "-", "| eventi", (m.events || []).length);
const fin = (d.matches || []).filter(m => m.status === "finished"); console.log("finite:", fin.length, "es:", fin.slice(-2).map(m => m.home + " " + m.home_score + "-" + m.away_score + " " + m.away + " HT " + (m.ht_home ?? "-") + "-" + (m.ht_away ?? "-")).join(" ; "));
console.log("programmate:", (d.matches || []).filter(m => m.status === "scheduled").length, "| es. campi:", Object.keys(live[0] || d.matches?.[0] || {}).join(","));
