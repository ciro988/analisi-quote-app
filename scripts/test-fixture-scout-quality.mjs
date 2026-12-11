import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";

const source = fs.readFileSync("site/app.js", "utf8");
const helperMatch = source.match(/function trendWilsonLowerBound\([\s\S]*?\n}\nfunction trendSampleLabel\([\s\S]*?\n}/);
assert.ok(helperMatch, "Fixture Scout statistical helpers must exist");

const sandbox = {};
vm.runInNewContext(helperMatch[0] + "\nglobalThis.wilson = trendWilsonLowerBound; globalThis.sampleLabel = trendSampleLabel;", sandbox);

const closeTo = (actual, expected, tolerance = 0.15) =>
  assert.ok(Math.abs(actual - expected) <= tolerance, `expected ${actual} to be within ${tolerance} of ${expected}`);

closeTo(sandbox.wilson(5, 5), 56.55);
closeTo(sandbox.wilson(4, 5), 37.55);
closeTo(sandbox.wilson(10, 10), 72.24);
assert.equal(sandbox.wilson(0, 0), null);
assert.equal(sandbox.wilson(6, 5), null);
assert.equal(sandbox.wilson(-1, 5), null);
assert.equal(sandbox.sampleLabel(7), "Campione limitato");
assert.equal(sandbox.sampleLabel(10), "Campione intermedio");
assert.equal(sandbox.sampleLabel(15), "Campione relativamente ampio");

assert.match(source, /trendMinSample:7/);
assert.match(source, /Limite prudenziale 95%/);
assert.match(source, /Campione limitato/);
console.log("Fixture Scout quality tests passed: Wilson bounds, invalid samples, sample labels and UI markers.");
