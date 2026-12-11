import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";

const api=fs.readFileSync("functions/api/predictions.js","utf8");
const start=api.indexOf("function scoreValue(value)");
const end=api.indexOf("const SPORT_SCORE_COMPETITIONS=",start);
assert.ok(start>=0&&end>start,"Prediction settlement helpers must exist");
const sandbox={};
vm.runInNewContext(api.slice(start,end)+"\nglobalThis.settle=settle;",sandbox);

const archive=JSON.parse(fs.readFileSync("site/data/daily-doubles-result-overrides.json","utf8"));
const match=archive.overrides.find(x=>x.date==="2026-12-10"&&x.home==="Thun"&&x.away==="Gent");
assert.ok(match,"Verified Thun-Gent result override is missing");
assert.equal(match.ft_home,2);
assert.equal(match.ft_away,3);
assert.match(match.sourceUrl,/sport\.sky\.it/);

for(const market of ["Under 1.5","Under 3.5"]) {
  assert.equal(sandbox.settle(match,{market}),"lost",market+" must be settled as lost");
}
assert.equal(sandbox.settle(match,{market:"Over 2.5"}),"won");
assert.equal(sandbox.settle(match,{market:"1X"}),"lost");
assert.equal(sandbox.settle(match,{market:"Goal"}),"won");
assert.equal(sandbox.settle(match,{market:"No Goal"}),"lost");

console.log("WINPULSE result override tests passed: verified Thun-Gent 2-3 source and settlement for goal totals and 1X2 markets.");
