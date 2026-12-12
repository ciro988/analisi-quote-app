import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";

const source = fs.readFileSync("site/app.js", "utf8");
const extract = (start, end) => { const a = source.indexOf(start), b = source.indexOf(end, a); assert.ok(a >= 0 && b > a, `Missing ${start}`); return source.slice(a, b); };
const sandbox = {};
vm.runInNewContext(extract("function settleMarket(", "function smartCandidates(") + extract("function slipFront(", "function readSmartSlips(") + ";globalThis.settle=settleMarket;globalThis.opt=optimiseSlip;", sandbox);
const s = sandbox.settle;

// Settlement of every market family produced by the probability sheet.
assert.equal(s("1", 2, 1), true); assert.equal(s("X2", 2, 1), false); assert.equal(s("12", 1, 1), false);
assert.equal(s("Over 2.5", 2, 1), true); assert.equal(s("Under 2.5", 2, 1), false); assert.equal(s("Over 0.5", 0, 0), false);
assert.equal(s("Goal", 1, 1), true); assert.equal(s("No Goal", 1, 0), true);
assert.equal(s("Goal + Over 2.5", 2, 1), true); assert.equal(s("1X + Under 3.5", 3, 1), false); assert.equal(s("2 + Goal", 1, 2), true);
assert.equal(s("Multigol 2-4", 2, 2), true); assert.equal(s("Multigol 1-3", 2, 2), false);
assert.equal(s("Over 1.5 gol casa", 2, 0), true); assert.equal(s("Under 0.5 gol ospite", 2, 0), true); assert.equal(s("Multigol ospite 1-2", 0, 3), false);
assert.equal(s("Casa vince a zero", 1, 0), true); assert.equal(s("Ospite vince a zero", 1, 2), false);
assert.equal(s("Handicap casa -1 · 1", 2, 0), true); assert.equal(s("Handicap casa -1 · X", 2, 1), true); assert.equal(s("Handicap casa +1 · 2", 0, 2), true);
assert.equal(s("Pari", 1, 1), true); assert.equal(s("Dispari", 1, 1), false); assert.equal(s("Risultato esatto 2-1", 2, 1), true);
assert.equal(s("1T Over 0.5", 2, 1, 0, 0), false); assert.equal(s("2T Over 1.5", 3, 1, 1, 0), true); assert.equal(s("1T X", 2, 1, 1, 1), true);
assert.equal(s("Più gol nel 2° tempo", 3, 1, 1, 0), true); assert.equal(s("Gol in entrambi i tempi", 1, 1, 1, 0), true);
assert.equal(s("1T Over 0.5", 2, 1), null); assert.equal(s("Mercato sconosciuto", 1, 0), null);

// Optimiser: one market per match, target odd from -3% to +12%, joint probability maximised (checked by brute force).
const fx = i => ({ home: "H" + i, away: "A" + i });
const byMatch = [0, 1, 2, 3, 4].map(i => [
  { fixture: fx(i), market: "1X", prob: 80 - i * 3, odd: 1.25 + i * 0.03 },
  { fixture: fx(i), market: "Over 1.5", prob: 72 - i * 2, odd: 1.38 + i * 0.02 },
  { fixture: fx(i), market: "Goal", prob: 55, odd: 1.75 }
]);
const target = 2.5, best = sandbox.opt(byMatch, target, "auto");
assert.ok(best, "a slip must be found");
const ids = best.picks.map(p => p.fixture.home);
assert.equal(new Set(ids).size, ids.length, "one market per match");
const inWin = lo => lo >= Math.log(0.97) - 1e-9 && lo <= Math.log(1.12) + 1e-9;
assert.ok(!best.approx && inWin(Math.log(best.odd / target)), `odd ${best.odd} near ${target}`);
let bruteBest = -Infinity;
const rec = (i, lp, lo) => { if (i === byMatch.length) { if (lo > 0 && inWin(lo - Math.log(target))) bruteBest = Math.max(bruteBest, lp); return; } rec(i + 1, lp, lo); for (const c of byMatch[i]) rec(i + 1, lp + Math.log(c.prob / 100), lo + Math.log(c.odd)); };
rec(0, 0, 0);
assert.ok(best.lp >= bruteBest - 0.03, `optimiser ${best.lp.toFixed(4)} vs brute force ${bruteBest.toFixed(4)}`);
const fixed = sandbox.opt(byMatch, 2.0, "2");
assert.ok(fixed && fixed.picks.length === 2, "fixed number of events respected");
// Obiettivo irraggiungibile: restituisce comunque la combinazione più vicina, segnalata.
const far = sandbox.opt(byMatch, 500, "auto");
assert.ok(far && far.approx && far.picks.length >= 1, "closest combination when the target is unreachable");
console.log(`WINPULSE smart slip tests passed: settlement of all market families and optimiser (${best.picks.length} picks, odd ${best.odd.toFixed(2)}, p ${(100 * Math.exp(best.lp)).toFixed(1)}%).`);
