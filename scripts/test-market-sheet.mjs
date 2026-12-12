import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";

const source = fs.readFileSync("site/app.js", "utf8");
const extract = (start, end) => {
  const a = source.indexOf(start), b = source.indexOf(end, a);
  assert.ok(a >= 0 && b > a, `Missing helper: ${start}`);
  return source.slice(a, b);
};
const code = [
  extract("function poisson(", "function modelBacktest("),
  extract("function calculateOddsOutliers(", "function renderOddsOutliers(")
].join("\n") + "\n" + extract("function goalsShareLeft(", "function renderLiveSimulator(");
const sandbox = {
  state: {}, quoteRowsForMatch: () => [],
  num: v => v === null || v === undefined || v === "" ? null : Number(v),
  played: r => r.ft_home !== "" && r.ft_home != null && Number.isFinite(Number(r.ft_home)) && Number.isFinite(Number(r.ft_away))
};
vm.runInNewContext(code + "\nglobalThis.estimate=estimate;globalThis.sheet=marketSheet;globalThis.liveModel=liveModel;", sandbox);

// Synthetic league: 6 teams, double round robin with deterministic scores and half-time data.
const teams = ["Alfa", "Beta", "Gamma", "Delta", "Epsilon", "Zeta"];
const history = [];
let day = 1;
for (let round = 0; round < 2; round++) for (const h of teams) for (const a of teams) {
  if (h === a) continue;
  const hs = (h.length + a.length + round) % 4, as = (h.length * 2 + round) % 3;
  history.push({ date: `2026-09-${String(day++ % 28 + 1).padStart(2, "0")}`, home: h, away: a,
    ft_home: String(hs), ft_away: String(as), ht_home: String(Math.min(hs, 1)), ht_away: String(Math.min(as, 1)) });
}

const model = sandbox.estimate("Alfa", "Beta", history);
assert.ok(model.ok, "model should run on synthetic league");
assert.ok(model.lh1 > 0 && model.la1 > 0 && model.lh1 < model.lh && model.la1 < model.la, "half-time rates must be positive and below full-time");

const rows = sandbox.sheet(model);
const get = name => {
  const row = rows.find(r => r.name === name);
  assert.ok(row, `missing market ${name}`);
  return row.prob;
};
const close = (a, b, msg) => assert.ok(Math.abs(a - b) < 0.05, `${msg}: ${a} vs ${b}`);

for (const r of rows) assert.ok(r.prob >= 0 && r.prob <= 100 && Number.isFinite(r.prob), `out of range: ${r.name}`);
assert.equal(new Set(rows.map(r => r.name)).size, rows.length, "market names must be unique");

close(get("1") + get("X") + get("2"), 100, "1X2 sums to 100");
close(get("1X"), get("1") + get("X"), "double chance 1X");
close(get("12"), get("1") + get("2"), "double chance 12");
for (const l of [0.5, 1.5, 2.5, 3.5, 4.5, 5.5]) close(get("Over " + l) + get("Under " + l), 100, `O/U ${l}`);
for (const [a, b] of [[0.5, 1.5], [1.5, 2.5], [2.5, 3.5], [3.5, 4.5], [4.5, 5.5]]) assert.ok(get("Over " + a) >= get("Over " + b), `Over ${a} >= Over ${b}`);
close(get("Goal") + get("No Goal"), 100, "GG/NG");
assert.ok(get("Goal + Over 2.5") <= Math.min(get("Goal"), get("Over 2.5")) + 1e-9, "combo bounded by components");
assert.ok(get("1 + Over 2.5") <= Math.min(get("1"), get("Over 2.5")) + 1e-9, "1 + Over 2.5 bounded");
close(get("1 + Over 2.5") + get("1 + Under 2.5"), get("1"), "1 split by 2.5 line");
close(get("Multigol 1-3"), get("Over 0.5") - get("Over 3.5"), "multigol 1-3");
close(get("Pari") + get("Dispari"), 100, "even/odd");
for (const h of ["-2", "-1", "+1", "+2"]) close(get(`Handicap casa ${h} · 1`) + get(`Handicap casa ${h} · X`) + get(`Handicap casa ${h} · 2`), 100, `handicap ${h}`);
close(get("Handicap casa +1 · 1"), get("1X"), "handicap +1 home equals 1X");
close(get("Over 0.5 gol casa") + get("Under 0.5 gol casa"), 100, "home team total");
close(get("1T 1") + get("1T X") + get("1T 2"), 100, "1T 1X2");
close(get("2T Over 0.5") + get("2T Under 0.5"), 100, "2T O/U");
close(get("Più gol nel 1° tempo") + get("Più gol nel 2° tempo") + get("Stessi gol nei due tempi"), 100, "tempo con più gol");
const exact = rows.filter(r => r.group === "Risultato esatto");
assert.equal(exact.length, 12, "12 exact scores");
assert.ok(exact.reduce((s, r) => s + r.prob, 0) <= 100.0001, "exact scores sum <= 100");

// A team with a single home game must not get an extreme expected-goals value (shrinkage).
const tiny = [...history.slice(0, 40), { date: "2026-10-01", home: "Nuova", away: "Alfa", ft_home: "6", ft_away: "0", ht_home: "3", ht_away: "0" },
  { date: "2026-10-02", home: "Beta", away: "Nuova", ft_home: "0", ft_away: "5", ht_home: "0", ht_away: "2" }];
const shrunk = sandbox.estimate("Nuova", "Gamma", tiny);
assert.ok(shrunk.ok && shrunk.lh < 3.2, `shrinkage keeps lambda moderate, got ${shrunk.lh}`);

// In-play: probabilities follow the current score and the time left.
const liveProb = (min, h, a, name) => sandbox.sheet(sandbox.liveModel(model, min, h, a)).find(r => r.name === name).prob;
close(liveProb(0, 0, 0, "1"), get("1"), "kick-off live equals pre-match");
assert.ok(liveProb(89, 1, 0, "1") > 90, "1-0 at 89' is almost won");
assert.ok(liveProb(30, 1, 0, "Over 0.5") > 99.9, "a goal already scored settles Over 0.5");
assert.ok(liveProb(80, 0, 0, "Under 2.5") > liveProb(20, 0, 0, "Under 2.5"), "time passing favours the Under");
assert.ok(liveProb(60, 0, 1, "2") > liveProb(60, 0, 0, "2"), "away lead raises away win");
const redAway = sandbox.sheet(sandbox.liveModel(model, 30, 0, 0, 0, 1)).find(r => r.name === "1").prob;
assert.ok(redAway > liveProb(30, 0, 0, "1"), "away red card helps the home side");
console.log(`WINPULSE market sheet tests passed: ${rows.length} markets, coherent 1X2/DC/O-U/combo/handicap/halves/exact scores and shrinkage.`);
