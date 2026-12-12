// WINPULSE self-correction: re-tunes the model parameters on every finished match
// of the season (chronological backtest, each match predicted only from earlier games)
// and publishes them only if they beat the current defaults on the most recent 30%
// of matches that were NOT used to choose them.
// Output: site/data/pitchapi/model-params.json (loaded by the site at startup).
import fs from "node:fs";
import vm from "node:vm";

const src = fs.readFileSync("site/app.js", "utf8");
const ex = (a, b) => { const i = src.indexOf(a), j = src.indexOf(b, i); if (i < 0 || j < 0) throw Error("missing " + a); return src.slice(i, j); };
const code = ex("function settleMarket(", "\n}\n") + "\n}\n" + ex("function poisson(", "function modelBacktest(") + "\n" + ex("const PITCH_COMP_ALIAS", "function loadPitchPlayers(") + "\n" + ex("function calculateOddsOutliers(", "function renderOddsOutliers(");
const sb = { state: {}, quoteRowsForMatch: () => [], num: v => v === null || v === undefined || v === "" ? null : Number(v), played: r => r.ft_home !== "" && r.ft_home != null && Number.isFinite(Number(r.ft_home)) && Number.isFinite(Number(r.ft_away)) };
vm.createContext(sb);
vm.runInContext(code + ";globalThis.M=settleMarket;globalThis.E=estimate;globalThis.P=MODEL_PARAMS;globalThis.A=attachTeamXg;globalThis.S=marketSheet;globalThis.B=blendWithMarket;globalThis.I=marketImplied;", sb);
const COMPS = JSON.parse(src.match(/const COMPS=(\{[^}]*\})/)[1]);
const ROOT = "https://raw.githubusercontent.com/oladeeayo/open-matchday/master/data";
const domestic = Object.entries(COMPS).filter(([name]) => !/Champions|Europa|Conference/.test(name));

function csv(text) {
  const rows = []; let row = [], v = "", q = false;
  for (let i = 0; i < text.length; i++) { const c = text[i]; if (q) { if (c === '"' && text[i + 1] === '"') { v += '"'; i++ } else if (c === '"') q = false; else v += c } else if (c === '"') q = true; else if (c === ",") { row.push(v); v = "" } else if (c === "\n") { row.push(v.replace(/\r$/, "")); if (row.some(x => x !== "")) rows.push(row); row = []; v = "" } else v += c }
  if (v || row.length) { row.push(v); rows.push(row) }
  const heads = rows.shift() || []; return rows.map(r => Object.fromEntries(heads.map((h, i) => [h, (r[i] ?? "").trim()])));
}

const xg = fs.existsSync("site/data/pitchapi/team-xg.json") ? JSON.parse(fs.readFileSync("site/data/pitchapi/team-xg.json", "utf8")).matches : [];
const leagues = [];
for (const [name, slug] of domestic) {
  try {
    const res = await fetch(`${ROOT}/${slug}/results_2627.csv`, { signal: AbortSignal.timeout(20000) });
    if (!res.ok) continue;
    const rows = csv(await res.text()).filter(sb.played).sort((a, b) => a.date.localeCompare(b.date));
    if (rows.length < 40) continue;
    sb.A(rows, xg, name);
    // Pre-compute, for every match, the strictly earlier games it may learn from.
    const cases = rows.map((m, i) => ({ m, prior: rows.filter(x => x.date < m.date) })).filter(c => c.prior.length >= 30);
    leagues.push({ name, cases });
  } catch { /* skip unreachable league */ }
}
const all = leagues.flatMap(l => l.cases).sort((a, b) => a.m.date.localeCompare(b.m.date));
if (all.length < 200) { console.log("Campione insufficiente per la ricalibrazione:", all.length); process.exit(0); }
const cutDate = all[Math.floor(all.length * 0.7)].m.date;
const fitSet = all.filter(c => c.m.date < cutDate), testSet = all.filter(c => c.m.date >= cutDate);

function score(params, set) {
  Object.assign(sb.P, params);
  let n = 0, ll = 0, o25 = 0, gg = 0, br = 0;
  for (const { m, prior } of set) {
    const e = sb.E(m.home, m.away, prior); if (!e.ok) continue;
    const g = k => (e.markets.find(x => x[0] === k)?.[1] ?? 0) / 100, a = +m.ft_home, b = +m.ft_away, act = a > b ? 0 : a === b ? 1 : 2, p = [g("1"), g("X"), g("2")];
    n++; ll -= Math.log(Math.max(1e-6, p[act])); br += p.reduce((s, v, i) => s + (v - (i === act ? 1 : 0)) ** 2, 0);
    o25 += (g("Over 2.5") - (a + b >= 3)) ** 2; gg += (g("Goal") - (a > 0 && b > 0)) ** 2;
  }
  return { n, logLoss1x2: ll / n, brier1x2: br / n, brierOver25: o25 / n, brierGoal: gg / n, objective: ll / n + o25 / n + gg / n };
}

const defaults = { xgWeight: 0.6, halfLifeDays: 120, goalScale: 1, drawBoost: 0, marketWeight: 0.6 };
const grid = { xgWeight: [0.3, 0.45, 0.6, 0.75, 0.9], halfLifeDays: [0, 60, 120, 240], goalScale: [0.92, 0.96, 1, 1.04, 1.08], drawBoost: [0, 0.05, 0.1, 0.15, 0.2] };
let best = { ...defaults }, bestScore = score(best, fitSet).objective;
for (let pass = 0; pass < 2; pass++) for (const key of Object.keys(grid)) for (const value of grid[key]) {
  const cand = { ...best, [key]: value }, s = score(cand, fitSet).objective;
  if (s < bestScore - 1e-6) { best = cand; bestScore = s; }
}
const before = score(defaults, testSet), after = score(best, testSet);
const adopted = after.objective < before.objective;
const params = { ...(adopted ? best : defaults) };

// Probability calibration ("temperature"): the raw model is slightly over-confident,
// so probabilities are pulled toward 50% by p' = sigmoid(T * logit(p)), T fitted on the
// fit set and kept only if it also lowers the Brier score on the hold-out.
const BIN_MARKETS = ["1", "X", "2", "Over 1.5", "Over 2.5", "Under 2.5", "Goal", "No Goal", "1X", "X2", "Over 3.5"];
function binarySamples(set) {
  Object.assign(sb.P, params, { temperature: 1 });
  const out = [];
  for (const { m, prior } of set) {
    const e = sb.E(m.home, m.away, prior); if (!e.ok) continue;
    const a = +m.ft_home, b = +m.ft_away, hit = { "1": a > b, "X": a === b, "2": a < b, "Over 1.5": a + b >= 2, "Over 2.5": a + b >= 3, "Under 2.5": a + b < 3, "Goal": a > 0 && b > 0, "No Goal": !(a > 0 && b > 0), "1X": a >= b, "X2": a <= b, "Over 3.5": a + b >= 4 };
    for (const k of BIN_MARKETS) { const p = (e.markets.find(x => x[0] === k)?.[1] ?? 0) / 100; out.push([Math.min(.999, Math.max(.001, p)), hit[k] ? 1 : 0]); }
  }
  return out;
}
const calib = (p, T) => 1 / (1 + Math.exp(-T * Math.log(p / (1 - p))));
const brierT = (rows, T) => rows.reduce((s, [p, y]) => s + (calib(p, T) - y) ** 2, 0) / rows.length;
const llT = (rows, T) => -rows.reduce((s, [p, y]) => { const q = Math.min(.999999, Math.max(1e-6, calib(p, T))); return s + (y ? Math.log(q) : Math.log(1 - q)); }, 0) / rows.length;
const fitRows = binarySamples(fitSet), testRows = binarySamples(testSet);
let bestT = 1, bestLL = llT(fitRows, 1);
for (let T = 0.6; T <= 1.2001; T += 0.02) { const v = llT(fitRows, T); if (v < bestLL) { bestLL = v; bestT = +T.toFixed(2); } }
const calibration = { temperature: bestT, holdoutBrierBefore: brierT(testRows, 1), holdoutBrierAfter: brierT(testRows, bestT) };
params.temperature = calibration.holdoutBrierAfter < calibration.holdoutBrierBefore ? bestT : 1;
calibration.adopted = params.temperature !== 1;

// Reliability table on the hold-out: when the model says X%, how often did it happen?
Object.assign(sb.P, params);
const bins = Array.from({ length: 10 }, (_, i) => ({ from: i * 10, to: i * 10 + 10, n: 0, predicted: 0, hit: 0 }));
for (const { m, prior } of testSet) {
  const e = sb.E(m.home, m.away, prior); if (!e.ok) continue;
  const a = +m.ft_home, b = +m.ft_away, outcome = { "1": a > b, "X": a === b, "2": a < b, "Over 2.5": a + b >= 3, "Under 2.5": a + b < 3, "Goal": a > 0 && b > 0, "No Goal": !(a > 0 && b > 0), "Over 1.5": a + b >= 2 };
  for (const [k, hit] of Object.entries(outcome)) { const p = (e.markets.find(x => x[0] === k)?.[1] ?? 0) / 100, bin = bins[Math.min(9, Math.floor(p * 10))]; bin.n++; bin.predicted += p; bin.hit += hit ? 1 : 0; }
}
// Per-market track record on the hold-out (matches never used to tune the model):
// "when the model gave this market 70-80%, how often did it come in?". Shown next to each pick.
const REL_GROUPS = ["Esito finale", "Doppia chance", "Under/Over", "Goal/No Goal", "Multigol", "Gol squadre", "Combo", "1° tempo"];
const marketReliability = {};
for (const { m, prior } of testSet) {
  const e = sb.E(m.home, m.away, prior); if (!e.ok) continue;
  const h = +m.ft_home, a = +m.ft_away, h1 = m.ht_home !== undefined && m.ht_home !== "" ? +m.ht_home : null, a1 = m.ht_away !== undefined && m.ht_away !== "" ? +m.ht_away : null;
  let rows = []; try { rows = sb.S(e) || []; } catch { continue; }
  for (const r of rows) {
    if (!REL_GROUPS.includes(r.group) || !(r.prob >= 50)) continue;
    const won = sb.M(r.name, h, a, h1, a1); if (won === null || won === undefined) continue;
    const band = r.prob >= 90 ? "90-100" : `${Math.floor(r.prob / 10) * 10}-${Math.floor(r.prob / 10) * 10 + 10}`;
    const slot = (marketReliability[r.name] ||= {}); const c = (slot[band] ||= [0, 0]); c[0]++; if (won) c[1]++;
  }
}
// Market weight: learned only once enough archived pre-match odds have a final result.
let market = { weight: params.marketWeight ?? 0.6, adopted: false, matches: 0 };
try {
  const arch = Object.values(JSON.parse(fs.readFileSync("site/data/pitchapi/market-archive.json", "utf8")).matches || {});
  const k = x => String(x || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]/g, "");
  const idx = new Map(arch.map(a => [a.date + "|" + k(a.home) + "|" + k(a.away), a]));
  const withOdds = all.map(c => ({ ...c, odds: idx.get(c.m.date.slice(0, 10) + "|" + k(c.m.home) + "|" + k(c.m.away)) })).filter(c => c.odds && sb.I(c.odds));
  market.matches = withOdds.length;
  if (withOdds.length >= 150) {
    Object.assign(sb.P, params);
    const evalW = (w, set) => { let n = 0, s = 0; for (const c of set) { const base = sb.E(c.m.home, c.m.away, c.prior); if (!base.ok) continue; const rows = sb.S(sb.B(base, sb.I(c.odds), w)); const g = name => (rows.find(r => r.name === name)?.prob ?? 0) / 100; const a = +c.m.ft_home, b = +c.m.ft_away, act = a > b ? "1" : a === b ? "X" : "2"; s += -Math.log(Math.max(1e-6, g(act))) + (g("Over 2.5") - (a + b >= 3)) ** 2; n++; } return n ? s / n : Infinity; };
    const cut = Math.floor(withOdds.length * 0.7), fitM = withOdds.slice(0, cut), testM = withOdds.slice(cut);
    let bw = 0, bs = Infinity; for (const w of [0, 0.2, 0.4, 0.6, 0.8, 1]) { const v = evalW(w, fitM); if (v < bs) { bs = v; bw = w; } }
    const before = evalW(params.marketWeight ?? 0.6, testM), after = evalW(bw, testM);
    market = { weight: after <= before ? bw : (params.marketWeight ?? 0.6), adopted: after <= before, matches: withOdds.length, holdoutBefore: before, holdoutAfter: after };
  }
} catch { /* no archive yet */ }
params.marketWeight = market.weight;
const out = {
  generatedAt: new Date().toISOString(), adopted, params, defaults, calibration, market,
  sample: { leagues: leagues.length, matches: all.length, fit: fitSet.length, holdout: testSet.length, holdoutFrom: cutDate },
  holdout: { before, after },
  marketReliability,
  reliability: bins.filter(b => b.n).map(b => ({ range: `${b.from}-${b.to}%`, n: b.n, predicted: +(100 * b.predicted / b.n).toFixed(1), observed: +(100 * b.hit / b.n).toFixed(1) }))
};
fs.mkdirSync("site/data/pitchapi", { recursive: true });
fs.writeFileSync("site/data/pitchapi/model-params.json", JSON.stringify(out, null, 1));
console.log("Calibrazione:", calibration);
console.log(`Ricalibrazione: ${leagues.length} campionati, ${all.length} partite. Holdout ${before.objective.toFixed(4)} -> ${after.objective.toFixed(4)} ${adopted ? "ADOTTATA" : "scartata"}`, params);
