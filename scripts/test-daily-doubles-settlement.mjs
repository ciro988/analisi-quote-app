import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

const source = await readFile(new URL("../functions/api/daily-doubles.js", import.meta.url), "utf8");
const moduleUrl = new URL("../functions/api/daily-doubles.js", import.meta.url).href; // import diretto: il file usa ../_lib/
const { onRequestGet, onRequestPost } = await import(moduleUrl);

const stored = {
  id: "daily-2026-12-10-afternoon",
  day: "2026-12-10",
  slot: "afternoon",
  published_at: "2026-12-10T12:00:00.000Z",
  total_odds: 2.2,
  selections_json: JSON.stringify([
    { home:"Jagiellonia", away:"Crystal Palace", competition:"Europa League", competitionSlug:"UEFA_1_europa-league", date:"2026-12-10", time:"18:45", market:"Over 1.5", odd:1.4, prob:80, result:"pending" },
    { home:"Omonia", away:"Celtic", competition:"Europa League", competitionSlug:"UEFA_1_europa-league", date:"2026-12-10", time:"18:45", market:"1X", odd:1.57, prob:70, result:"pending" },
    { home:"Leicester City", away:"Sheffield Wednesday", competition:"England · League One", competitionSlug:"ENG_3_league-one", date:"2026-12-10", time:"20:00", market:"1X", odd:1.5, prob:70, result:"pending" }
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
    const competition = new URL(url).searchParams.get("competition");
    const matches = competition === "english-football-league-one"
      ? [{ home:"Leicester City", away:"Sheffield Wednesday", home_score:"2", away_score:"0", status:"finished", time:"2026-12-10T20:00:00+00:00", url:"/football/match/leicester-city-vs-sheffield-wednesday/test/" }]
      : [
          { home:"Jagiellonia Bialystok", away:"Crystal Palace", home_score:"2", away_score:"2", status:"finished", time:"2026-12-10T17:45:00+00:00", url:"/football/match/jagiellonia-bialystok-vs-crystal-palace/k82rekhg5lozrep/" },
          { home:"Omonia Nicosia FC", away:"Celtic FC", home_score:"2", away_score:"3", status:"finished", time:"2026-12-10T17:45:00+00:00", url:"/football/match/omonia-nicosia-fc-vs-celtic-fc/zp5rzghgn819q82/" }
        ];
    return new Response(JSON.stringify({ matches }), { status: 200, headers: { "content-type":"application/json" } });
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
assert.equal(body.dailyDoubles[0].selections[2].result, "won", "English League One 1X must win at 2-0");
assert.equal(body.dailyDoubles[0].selections[2].resultSource, "SportScore");
assert.equal(body.dailyDoubles[0].selections[0].score, "2-2");
assert.equal(body.dailyDoubles[0].selections[1].score, "2-3");
console.log("PASS: SportScore settles both fixtures; Over 1.5=won, 1X=lost, ticket=lost.");

const inserted = [];
const postDb = {
  prepare(sql) {
    let args = [];
    return {
      bind(...values) { args = values; return this; },
      async run() {
        if (sql.startsWith("INSERT OR IGNORE INTO daily_doubles")) inserted.push(args);
        return { meta: { changes: 1 } };
      },
      async first() {
        if (sql.includes("SELECT version FROM daily_doubles_schema")) return { version: 2 };
        if (sql.includes("SELECT id,day,slot,published_at,total_odds,status FROM daily_doubles")) {
          const row = inserted.find(values => values[0] === args[0]);
          return row ? { id: row[0], day: row[1], slot: row[2], published_at: row[3], total_odds: row[4], status: row[6] } : null;
        }
        return null;
      }
    };
  }
};
const validPayload = {
  day: "2026-12-11",
  slot: "afternoon",
  modelVersion: "validation-test",
  selections: [
    { home:"Lazio", away:"Roma", competition:"Serie A", competitionSlug:"ITA_1_serie-a", date:"2026-12-11", time:"20:45", market:"Over 1.5", odd:1.4, prob:80, bookmaker:"TestBook" },
    { home:"Inter", away:"Milan", competition:"Serie A", competitionSlug:"ITA_1_serie-a", date:"2026-12-11", time:"9:05", market:"1X", odd:1.5, prob:70, bookmaker:"TestBook" }
  ]
};
const postRequest = payload => new Request("https://winpulse.pages.dev/api/daily-doubles", {
  method: "POST",
  headers: { "content-type":"application/json", "authorization":"Bearer test-token" },
  body: JSON.stringify(payload)
});
const accepted = await onRequestPost({ request: postRequest(validPayload), env: { WINPULSE_DB: postDb, WINPULSE_AUTOMATION_TOKEN: "test-token" } });
assert.equal(accepted.status, 200, "valid 24-hour and single-digit kickoff times should be accepted");
assert.equal(inserted.length, 1, "valid ticket should be inserted once");
const invalidPayload = structuredClone(validPayload);
invalidPayload.selections[0].time = "24:00";
const rejected = await onRequestPost({ request: postRequest(invalidPayload), env: { WINPULSE_DB: postDb, WINPULSE_AUTOMATION_TOKEN: "test-token" } });
assert.equal(rejected.status, 400, "invalid kickoff time should be rejected");
assert.equal(inserted.length, 1, "invalid ticket must not be inserted");
console.log("PASS: Daily Doubles accepts 20:45 and 9:05, rejects 24:00.");

