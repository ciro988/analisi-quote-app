// Esito delle giocate durante e dopo la partita (versione leggera di settleMarket del sito, per le funzioni Cloudflare).
// Restituisce true (vinta), false (persa) o null (ancora in corso / mercato non gestito).
export function parseMarket(label) {
  const raw = String(label || "").trim();
  const half = /^1T /.test(raw), name = raw.replace(/^1T /, "");
  let m;
  if (["1", "X", "2", "1X", "X2", "12"].includes(name)) return { half, kind: "result", pick: name };
  if ((m = name.match(/^(Over|Under) (\d+(?:\.\d+)?)$/))) return { half, kind: m[1].toLowerCase(), line: Number(m[2]) };
  if (name === "Goal" || name === "No Goal") return { half, kind: name === "Goal" ? "btts" : "nobtts" };
  if ((m = name.match(/^Multigol (\d+)-(\d+)$/))) return { half, kind: "multigol", lo: +m[1], hi: +m[2] };
  return null;
}

function final(p, h, a) {
  const t = h + a;
  switch (p.kind) {
    case "result": { const r = h > a ? "1" : h === a ? "X" : "2"; return p.pick.includes(r); }
    case "over": return t > p.line;
    case "under": return t < p.line;
    case "btts": return h > 0 && a > 0;
    case "nobtts": return !(h > 0 && a > 0);
    case "multigol": return t >= p.lo && t <= p.hi;
  }
  return null;
}
// Esiti già decisi anche se la partita (o il tempo) non è finita.
function early(p, h, a) {
  const t = h + a;
  if (p.kind === "over" && t > p.line) return true;
  if (p.kind === "under" && t > p.line) return false;
  if (p.kind === "btts" && h > 0 && a > 0) return true;
  if (p.kind === "nobtts" && h > 0 && a > 0) return false;
  if (p.kind === "multigol" && t > p.hi) return false;
  return null;
}

// m: { h, a, h1, a1, finished, secondHalf }
export function liveSettle(label, m) {
  const p = parseMarket(label);
  if (!p || !Number.isFinite(m.h) || !Number.isFinite(m.a)) return null;
  if (p.half) {
    if ((m.secondHalf || m.finished) && Number.isFinite(m.h1) && Number.isFinite(m.a1)) return final(p, m.h1, m.a1);
    return early(p, m.h, m.a);
  }
  if (m.finished) return final(p, m.h, m.a);
  return early(p, m.h, m.a);
}
