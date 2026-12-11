import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

const source = await readFile(new URL("../functions/api/predictions.js", import.meta.url), "utf8");
const moduleUrl = "data:text/javascript;base64," + Buffer.from(source).toString("base64");
const { onRequestGet } = await import(moduleUrl);

const stored = {
  id: "prediction-serie-b-test",
  created_at: "2026-12-10T12:00:00.000Z",
  stake: 10,
  target: 20,
  competitions_json: JSON.stringify(["Serie B"]),
  picks_json: JSON.stringify([
    { home: "Palermo", away: "Sampdoria", date: "2026-12-10", competition: "Serie B", market: "Over 1.5", prob: 72, sample: 8, model: "Poisson", odd: 1.8, bookmaker: "TestBook", result: "pending" },
    { home: "Palermo", away: "Sampdoria", date: "2026-12-10", competition: "Serie B", market: "1T 1", prob: 65, result: "pending" },
    { home: "Palermo", away: "Sampdoria", date: "2026-12-10", competition: "Serie B", market: "1T X", prob: 20, result: "pending" },
    { home: "Palermo", away: "Sampdoria", date: "2026-12-10", competition: "Serie B", market: "1T Over 0.5", prob: 75, result: "pending" }
  ]),
  status: "pending"
};

const db = {
  prepare(sql) {
    let args = [];
    return {
      bind(...values) { args = values; return this; },
      async all() {
        if (sql.includes("SELECT id, created_at, stake, target, competitions_json, picks_json, status FROM predictions")) {
          return { results: [{ ...stored }] };
        }
        return { results: [] };
      },
      async run() {
        if (sql.startsWith("UPDATE predictions SET picks_json")) {
          stored.picks_json = args[0];
          stored.status = args[1];
        }
        return { meta: { changes: 1 } };
      }
    };
  }
};

globalThis.fetch = async input => {
  const url = String(input);
  if (url.includes("/ITA_2_serie-b/results_2627.csv")) {
    return new Response(
      "date,home,away,ft_home,ft_away,ht_home,ht_away\n2026-12-10,Palermo,Sampdoria,2,1,1,0\n",
      { status: 200, headers: { "content-type": "text/csv" } }
    );
  }
  throw new Error("Unexpected fetch in prediction settlement test: " + url);
};

const response = await onRequestGet({
  env: { WINPULSE_DB: db }
});
assert.equal(response.status, 200, "prediction archive should return HTTP 200");
const body = await response.json();
assert.equal(body.predictions.length, 1);
assert.equal(body.predictions[0].status, "lost", "one losing selection must make the prediction ticket lost");
assert.equal(body.predictions[0].picks[0].result, "won", "Over 1.5 must win at 2-1");
assert.equal(body.predictions[0].picks[0].score, "2-1");
assert.equal(body.predictions[0].picks[1].result, "won", "1T 1 must win at half-time 1-0");
assert.equal(body.predictions[0].picks[2].result, "lost", "1T X must lose at half-time 1-0");
assert.equal(body.predictions[0].picks[3].result, "won", "1T Over 0.5 must win at half-time 1-0");
console.log("PASS: public prediction archive settles a Serie B Over 1.5 selection.");
