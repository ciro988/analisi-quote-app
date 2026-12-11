import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

const source = await readFile(new URL("../functions/api/daily-doubles.js", import.meta.url), "utf8");
const moduleUrl = "data:text/javascript;base64," + Buffer.from(source).toString("base64");
const { onRequestGet } = await import(moduleUrl);

const stored = {
  id: "daily-2026-12-10-afternoon",
  day: "2026-12-10",
  slot: "afternoon",
  published_at: "2026-12-10T12:00:00.000Z",
  total_odds: 2.2,
  selections_json: JSON.stringify([
    { home:"Jagiellonia", away:"Crystal Palace", competition:"Europa League", competitionSlug:"UEFA_1_europa-league", date:"2026-12-10", time:"18:45", market:"Over 1.5", odd:1.4, prob:80, result:"pending" },
    { home:"Omonia", away:"Celtic", competition:"Europa League", competitionSlug:"UEFA_1_europa-league", date:"2026-12-10", time:"18:45", market:"1X", odd:1.57, prob:70, result:"pending" }
  ]),
  status: "pending",
  model_version: "test"
};

const db = {
  prepare(sql) {
    let args = [];
    return {
      bind(...values) { args = values; return this; },
      async run() {
        if (sql.startsWith("UPDATE daily_doubles SET selections_json")) {
          stored.selections_json = args[0];
          stored.status = args[1];
          stored.settlement_checked_at = args[2];
          stored.settlement_source = args[3];
        }
        return { meta: { changes: 1 } };
      },
      async first() {
        if (sql.includes("SELECT version FROM daily_doubles_schema")) return { version: 2 };
        return null;
      },
      async all() {
        if (sql.includes("SELECT id,day,slot,published_at")) return { results: [{ ...stored }] };
        return { results: [] };
      }
    };
  }
};

globalThis.fetch = async input => {
  const url = String(input);
  if (url.includes("raw.githubusercontent.com/oladeeayo/open-matchday/")) {
    return new Response("date,home,away,ft_home,ft_away\n", { status: 200 });
  }
  if (url.includes("sportscore.com/api/v1/fixtures/")) {
    return new Response(JSON.stringify({ matches: [
      { home:"Jagiellonia Bialystok", away:"Crystal Palace", home_score:"2", away_score:"2", status:"finished", time:"2026-12-10T17:45:00+00:00", url:"/football/match/jagiellonia-bialystok-vs-crystal-palace/k82rekhg5lozrep/" },
      { home:"Omonia Nicosia FC", away:"Celtic FC", home_score:"2", away_score:"3", status:"finished", time:"2026-12-10T17:45:00+00:00", url:"/football/match/omonia-nicosia-fc-vs-celtic-fc/zp5rzghgn819q82/" }
    ] }), { status: 200, headers: { "content-type":"application/json" } });
  }
  if (url.includes("/data/daily-doubles-result-overrides.json")) {
    return new Response(JSON.stringify({ overrides: [] }), { status: 200, headers: { "content-type":"application/json" } });
  }
  throw new Error("Unexpected fetch in settlement test: " + url);
};

const request = new Request("https://winpulse.pages.dev/api/daily-doubles");
const response = await onRequestGet({ request, env: { WINPULSE_DB: db } });
assert.equal(response.status, 200, "daily doubles endpoint should return HTTP 200");
const body = await response.json();
assert.equal(body.dailyDoubles[0].status, "lost", "one losing selection must make the double lost");
assert.equal(body.dailyDoubles[0].selections[0].result, "won", "Over 1.5 must win at 2-2");
assert.equal(body.dailyDoubles[0].selections[1].result, "lost", "1X must lose at 2-3");
assert.equal(body.dailyDoubles[0].selections[0].resultSource, "SportScore");
assert.equal(body.dailyDoubles[0].selections[1].resultSource, "SportScore");
assert.equal(body.dailyDoubles[0].selections[0].score, "2-2");
assert.equal(body.dailyDoubles[0].selections[1].score, "2-3");
console.log("PASS: SportScore settles both fixtures; Over 1.5=won, 1X=lost, ticket=lost.");
