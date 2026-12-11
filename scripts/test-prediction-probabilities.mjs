import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";

const api=fs.readFileSync("functions/api/predictions.js","utf8");
const app=fs.readFileSync("site/app.js","utf8");
const start=api.indexOf("const optionalProbability=");
const end=api.indexOf("\nexport async function onRequestOptions",start);
assert.ok(start>=0&&end>start,"Optional probability validator must exist");
const sandbox={};
vm.runInNewContext(api.slice(start,end)+"\nglobalThis.validate=optionalProbability;",sandbox);
for(const value of [0,0.1,50,99.9,100]) assert.equal(sandbox.validate(value),value);
for(const value of [null,undefined,"", "not-a-number", -0.1, 100.1, Infinity]) assert.equal(sandbox.validate(value),null);
assert.match(api,/modelProb:optionalProbability\(p\.modelProb\)/);
assert.match(api,/marketProb:optionalProbability\(p\.marketProb\)/);
assert.match(app,/modelProb:Number\(x\.modelProb\?\?x\.prob\)/);
assert.match(app,/marketProb:Number\.isFinite\(x\.marketProb\)\?Number\(x\.marketProb\):null/);
console.log("WINPULSE prediction probability persistence tests passed: model and market probabilities are validated and retained separately.");
