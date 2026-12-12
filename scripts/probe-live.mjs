// Diagnostica: prova varianti della fonte live SportScore e conta partite live e "popolari".
const base = "https://sportscore.com/api/widget/matches/?sport=football&src=winpulse.pages.dev&";
const qs = process.argv.slice(2).length ? process.argv.slice(2) : ["limit=50", "limit=500", "limit=1000", "limit=200&status=live", "limit=200&live=1", "limit=200&popular=1", "limit=200&offset=200", "limit=200&page=2", "limit=200&order=desc", "limit=200&status=inprogress"];
for (const q of qs) {
  try {
    const r = await fetch(base + q); const d = await r.json().catch(() => ({}));
    const m = d.matches || [], live = m.filter(x => x.status === "live" || x.live_minute), pop = m.filter(x => x.competition_popular);
    console.log(q, "HTTP", r.status, "n=" + m.length, "live=" + live.length, "popolari=" + pop.length, "prima=" + (m[0]?.time || ""), "ultima=" + (m[m.length - 1]?.time || ""), "stati=" + [...new Set(m.map(x => x.status))].join("/"), "| es.live: " + live.slice(0, 3).map(x => x.home + "-" + x.away + " " + x.live_minute + "' " + x.competition).join(" ; "), "| chiavi=" + Object.keys(d).join(","));
  } catch (e) { console.log(q, "errore", e.message); }
}
