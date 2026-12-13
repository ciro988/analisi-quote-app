import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

const source = await readFile(new URL("../functions/api/match-results.js", import.meta.url), "utf8");
const moduleUrl = new URL("../functions/api/match-results.js", import.meta.url).href; // import diretto: il file usa ../_lib/
const { onRequestPost } = await import(moduleUrl);

globalThis.fetch = async input => {
  const url = String(input);
  if (url.includes("sportscore.com/api/v1/fixtures/")) {
    const competition = new URL(url).searchParams.get("competition");
    const matches = competition === "uefa-europa-conference-league"
      ? [{status:"finished",home:"Test United",away:"Test City",home_score:0,away_score:1,url:"/match/test-conference"}]
      : competition === "english-football-league-one"
        ? [{status:"finished",home:"Leicester City",away:"Sheffield Wednesday",home_score:2,away_score:0,url:"/match/test-league-one"}]
        : [];
    return new Response(JSON.stringify({matches}),{status:200,headers:{"content-type":"application/json"}});
  }
  if (url.endsWith("/data/daily-doubles-result-overrides.json")) {
    return new Response(JSON.stringify({overrides:[
      {date:"2026-12-10",home:"Jagiellonia",away:"Crystal Palace",ft_home:2,ft_away:2,source:"DFB test",sourceUrl:"https://datencenter.dfb.de/test"}
    ]}),{status:200,headers:{"content-type":"application/json"}});
  }
  throw new Error("Unexpected fetch in match results test: "+url);
};

const matches = [
  {date:"2026-12-10",home:"Jagiellonia",away:"Crystal Palace",competition:"Europa League"},
  {date:"2026-12-10",home:"Test United",away:"Test City",competition:"Conference League"},
  {date:"2026-12-10",home:"Leicester City",away:"Sheffield Wednesday",competition:"England · League One"}
];
const request = new Request("https://winpulse.pages.dev/api/match-results",{
  method:"POST",
  headers:{"content-type":"application/json","origin":"https://winpulse.pages.dev"},
  body:JSON.stringify({matches})
});
const response=await onRequestPost({request});
assert.equal(response.status,200);
const body=await response.json();
assert.equal(body.results.length,3,"all three secondary sources should return a verified result");
assert.equal(body.results[0].source,"DFB test","Europa League should use the verified override");
assert.equal(body.results[0].ft_home,2);
assert.equal(body.results[1].source,"SportScore");
assert.equal(body.results[1].ft_away,1);
assert.equal(body.results[2].source,"SportScore");
assert.equal(body.results[2].ft_home,2);

const blocked=await onRequestPost({request:new Request("https://winpulse.pages.dev/api/match-results",{
  method:"POST",headers:{"content-type":"application/json","origin":"https://example.com"},body:JSON.stringify({matches})
})});
assert.equal(blocked.status,403,"cross-origin requests must be rejected");
console.log("PASS: local prediction result endpoint resolves Europa League overrides, Conference League and English League One via SportScore.");
