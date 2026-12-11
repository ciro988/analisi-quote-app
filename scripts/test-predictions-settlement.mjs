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
  competitions_json: JSON.stringify(["Serie B", "Europa League", "Conference League", "England · League One"]),
  picks_json: JSON.stringify([
    { home: "Palermo", away: "Sampdoria", date: "2026-12-10", competition: "Serie B", market: "Over 1.5", prob: 72, sample: 8, model: "Poisson", odd: 1.8, bookmaker: "TestBook", result: "pending" },
    { home: "Palermo", away: "Sampdoria", date: "2026-12-10", competition: "Serie B", market: "1T 1", prob: 65, result: "pending" },
    { home: "Palermo", away: "Sampdoria", date: "2026-12-10", competition: "Serie B", market: "1T X", prob: 20, result: "pending" },
    { home: "Palermo", away: "Sampdoria", date: "2026-12-10", competition: "Serie B", market: "1T Over 0.5", prob: 75, result: "pending" },
    { home: "Jagiellonia", away: "Crystal Palace", date: "2026-12-10", competition: "Europa League", market: "Over 1.5", prob: 74, result: "pending" },
    { home: "Test United", away: "Test City", date: "2026-12-10", competition: "Conference League", market: "1X", prob: 66, result: "pending" },
    { home: "Test League One", away: "Test Town", date: "2026-12-10", competition: "England · League One", market: "1X", prob: 70, result: "pending" },
    { home: "ESPN United", away: "ESPN City", date: "2026-12-10", competition: "Conference League", market: "Over 1.5", prob: 70, result: "pending" }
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
  if (url.includes("/UEFA_1_europa-league/results_2627.csv") || url.includes("/UEFA_1_conference-league/results_2627.csv")) {
    return new Response("not found", { status: 404 });
  }
  if (url.includes("/ENG_3_league-one/results_2627.csv")) {
    return new Response("not found", { status: 404 });
  }
  if (url.includes("site.api.espn.com/apis/site/v2/sports/soccer/uefa.europa.conference/scoreboard")) {
    return new Response(JSON.stringify({events:[{date:"2026-12-10T20:00:00Z",links:[{href:"https://www.espn.com/soccer/match/espn-test"}],competitions:[{status:{type:{completed:true,state:"post"}},competitors:[
      {homeAway:"home",score:"2",team:{displayName:"ESPN United"}},
      {homeAway:"away",score:"1",team:{displayName:"ESPN City"}}
    ]}]}]}),{status:200,headers:{"content-type":"application/json"}});
  }
  if (url.includes("sportscore.com/api/v1/fixtures/")) {
    const parsed = new URL(url);
    const competition = parsed.searchParams.get("competition");
    const matches = competition === "uefa-europa-conference-league"
      ? [{ status:"finished", home:"Test United", away:"Test City", home_score:0, away_score:1, url:"/match/test-conference" }]
      : competition === "english-football-league-one"
        ? [{ status:"finished", home:"Test League One", away:"Test Town", home_score:2, away_score:0, url:"/match/test-league-one" }]
        : [];
    return new Response(JSON.stringify({ matches }), { status: 200, headers: { "content-type":"application/json" } });
  }
  if (url.endsWith("/data/daily-doubles-result-overrides.json")) {
    return new Response(JSON.stringify({ overrides: [
      { date:"2026-12-10", home:"Jagiellonia", away:"Crystal Palace", ft_home:2, ft_away:2, source:"DFB test", sourceUrl:"https://datencenter.dfb.de/test" }
    ] }), { status:200, headers: { "content-type":"application/json" } });
  }
  throw new Error("Unexpected fetch in prediction settlement test: " + url);
};

const response = await onRequestGet({
  request: new Request("https://winpulse.pages.dev/api/predictions"),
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
assert.equal(body.predictions[0].picks[4].result, "won", "verified Europa League override must settle Over 1.5");
assert.equal(body.predictions[0].picks[4].resultSource, "DFB test");
assert.equal(body.predictions[0].picks[5].result, "lost", "SportScore Conference League result must settle 1X");
assert.equal(body.predictions[0].picks[5].resultSource, "SportScore");
assert.equal(body.predictions[0].picks[6].result, "won", "English League One SportScore result must settle 1X");
assert.equal(body.predictions[0].picks[6].resultSource, "SportScore");
assert.equal(body.predictions[0].picks[7].result, "won", "ESPN fallback should settle a Conference League pick when SportScore has no match");
assert.equal(body.predictions[0].picks[7].resultSource, "ESPN");
console.log("PASS: prediction archive settles Serie B, first-half markets, Europa League override, Conference League and English League One SportScore fallbacks.");
