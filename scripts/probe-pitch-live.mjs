// Diagnostica: struttura dell'elenco partite PitchAPI (paginazione, campionati, nomi squadre).
const KEY = process.env.PITCHAPI_API_KEY;
const get = async p => { const r = await fetch("https://api.pitchapi.dev/v1" + p, { headers: { "X-API-KEY": KEY } }); return { s: r.status, j: await r.json().catch(() => null) }; };
for (const q of ["/date/2026-12-12?status=all", "/date/2026-12-12?status=all&limit=500", "/date/2026-12-12?status=finished"]) {
  const r = await get(q); const d = r.j?.data || {}; const m = d.matches || [];
  console.log("LISTA", q, "HTTP", r.s, "| chiavi data:", Object.keys(d).join(","), "| meta:", JSON.stringify(r.j?.meta || r.j?.pagination || d.pagination || d.next_cursor || null).slice(0, 200), "| partite:", m.length, "| campionati:", [...new Set(m.map(x => x.league?.name))].length);
  for (const t of ["Sampdoria", "Vicenza", "Bandirma", "Kayseri", "Willem"]) { const f = m.filter(x => (x.home_team?.name + " " + x.away_team?.name).includes(t)); console.log("   cerca", t, "→", f.map(x => x.home_team.name + " - " + x.away_team.name + " [" + x.league?.name + "] " + x.status + " " + x.time_utc).join(" ; ") || "nessuna"); }
}
const lg = await get("/leagues"); const L = lg.j?.data?.leagues || lg.j?.data || [];
console.log("LEGHE", Array.isArray(L) ? L.length : typeof L, Array.isArray(L) ? L.filter(x => /ital|turk|serie|lig/i.test(JSON.stringify(x))).map(x => x.name + "(" + (x.country || x.country_name || "") + ")").join(", ") : JSON.stringify(lg.j).slice(0, 300));
