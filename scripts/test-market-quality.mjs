import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";

const source=fs.readFileSync("site/app.js","utf8");
function extract(start,end){
 const a=source.indexOf(start),b=source.indexOf(end,a);
 assert.ok(a>=0&&b>a,`Missing helper: ${start}`);
 return source.slice(a,b).trim();
}
const code=[
 extract("function calculateOddsOutliers(","function renderOddsOutliers("),
 extract("function poisson(","function modelBacktest("),
 extract("function mergeOddsResponses(","function generatorOddsCoverageTarget("),
 extract("function generatorOddsCoverageTarget(","async function refreshOddsForGenerator("),
 extract("function bestPriceForMarket(","function renderMatchOdds("),
 extract("function uniquePredictionSamples(","async function renderModelAccuracy(")
].join("\n");
const sandbox={quoteRowsForMatch:()=>[],state:{},num:value=>value===null||value===undefined||value===""?null:Number(value),played:row=>row.ft_home!==""&&row.ft_home!=null&&row.ft_away!==""&&row.ft_away!=null&&Number.isFinite(Number(row.ft_home))&&Number.isFinite(Number(row.ft_away))};
vm.runInNewContext(code+"\nglobalThis.outliers=calculateOddsOutliers;globalThis.complements=addComplementMarkets;globalThis.estimate=estimate;globalThis.mergeOdds=mergeOddsResponses;globalThis.bestPrice=bestPriceForMarket;globalThis.coverageTarget=generatorOddsCoverageTarget;globalThis.compareOdds=compareOddsSnapshots;globalThis.accuracy=calculateModelAccuracy;globalThis.chronological=calculateChronologicalMarketAudit;globalThis.unique=uniquePredictionSamples;",sandbox);

assert.equal(sandbox.coverageTarget(10,1),300);
assert.equal(sandbox.coverageTarget(10,10),300);
assert.equal(sandbox.coverageTarget(30,1),300);
sandbox.quoteRowsForMatch=()=>[{market:"corners_ou",line:8.5,period:"match",scope:"match",bookmakers:[{key:"book-a",name:"Book A",outcomes:{OVER:1.75,UNDER:2.1}}]}];
const underCorner=sandbox.bestPrice({},"Under 8.5 corner");
const overCorner=sandbox.bestPrice({},"Over 8.5 corner");
assert.equal(underCorner.odd,2.1);
assert.equal(overCorner.odd,1.75);

sandbox.quoteRowsForMatch=()=>[{market:"total_corners",line:8.5,period:"match",scope:"match",bookmakers:[{key:"book-b",name:"Book B",outcomes:{"OVER 8.5":1.82,"UNDER 8.5":2.02}}]}];
assert.equal(sandbox.bestPrice({},"Over 8.5 corner").odd,1.82);
assert.equal(sandbox.bestPrice({},"Under 8.5 corner").odd,2.02);
sandbox.quoteRowsForMatch=()=>[{market:"other:book-label",market_key:"corners_ou",line:8.5,period:"match",scope:"match",bookmakers:[{key:"book-x",name:"Book X",outcomes:{OVER:1.88,UNDER:1.94}}]}];
assert.equal(sandbox.bestPrice({},"Over 8.5 corner").odd,1.88);
sandbox.quoteRowsForMatch=()=>[{market:"total_shots",line:19.5,period:"match",scope:"match",bookmakers:[{key:"book-c",name:"Book C",outcomes:{"OVER 19.5":1.91,"UNDER 19.5":1.91}}]}];
assert.equal(sandbox.bestPrice({},"Over 19.5 tiri").odd,1.91);
console.log("WINPULSE quote mapping tests passed: statistical Under/Over markets match the correct provider outcomes.");

const modelHistory=[];
for(let i=0;i<8;i++){
 modelHistory.push({home:"Home",away:"Opponent "+i,ft_home:2,ft_away:1,ht_home:1,ht_away:0,home_corners:5,away_corners:4,home_shots:12,away_shots:10,home_target:5,away_target:4,home_fouls:12,away_fouls:11,home_yellow:2,away_yellow:2});
 modelHistory.push({home:"Opponent "+i,away:"Away",ft_home:1,ft_away:2,ht_home:0,ht_away:1,home_corners:4,away_corners:5,home_shots:10,away_shots:12,home_target:4,away_target:5,home_fouls:11,away_fouls:12,home_yellow:2,away_yellow:2});
}
const estimated=sandbox.estimate("Home","Away",modelHistory);
assert.equal(estimated.ok,true);
for(const market of ["Over 0.5","Under 0.5","Under 1.5","Under 2.5","Under 3.5","Under 8.5 corner","Under 21.5 tiri","Under 7.5 tiri in porta","Under 21.5 falli","Under 3.5 ammonizioni"])assert.ok(estimated.markets.some(x=>x[0]===market),"Missing model market "+market);
console.log("WINPULSE model market tests passed: goal, corner, shot, foul and card Under probabilities are generated.");

const complementMarkets=[["Over 2.5",63],["Over 8.5 corner",58]];
const complementSamples={"Over 2.5":12,"Over 8.5 corner":9};
sandbox.complements(complementMarkets,complementSamples,[["Over 2.5","Under 2.5"],["Over 8.5 corner","Under 8.5 corner"]]);
assert.equal(complementMarkets.find(x=>x[0]==="Under 2.5")[1],37);
assert.equal(complementMarkets.find(x=>x[0]==="Under 8.5 corner")[1],42);
assert.equal(complementSamples["Under 2.5"],12);
assert.equal(complementSamples["Under 8.5 corner"],9);

const oddsA={pagesFetched:1,odds:[{event_id:"fixture-1",market:"1x2",bookmakers:[{key:"book-a",name:"Book A",outcomes:{HOME:2.1}}]}]};
const oddsB={pagesFetched:2,odds:[{event_id:"fixture-1",market:"1x2",bookmakers:[{key:"book-b",name:"Book B",outcomes:{HOME:2.2}}]},{event_id:"fixture-2",market:"totals",bookmakers:[{key:"book-a",name:"Book A",outcomes:{OVER:1.9}}]}]};
const merged=sandbox.mergeOdds([oddsA,oddsB]);
assert.equal(merged.odds.length,2);
assert.equal(merged.odds.find(x=>x.event_id==="fixture-1").bookmakers.length,2);
assert.equal(merged.pagesFetched,3);
assert.equal(merged.bookmakerCount,2);
assert.equal(merged.returned,2);
console.log("WINPULSE generator tests passed: complementary markets and merged odds from selected competitions.");

const row={event_id:"fixture-1",event:"Alpha - Beta",competition:"Test League",market:"1x2",market_key:"h2h",commence_time:"2026-12-12T18:00:00Z",bookmakers:[
 {name:"Book A",outcomes:{HOME:2.00}},
 {name:"Book B",outcomes:{HOME:2.10}},
 {name:"Book C",outcomes:{HOME:2.05}},
 {name:"Book D",outcomes:{HOME:2.20}},
 {name:"Book E",outcomes:{HOME:3.00}}
]};
const result=sandbox.outliers([row]);
assert.equal(result.comparisons,1);
assert.equal(result.outliers.length,1);
assert.equal(result.outliers[0].bookmaker,"Book E");
assert.ok(result.outliers[0].deviation>40);
assert.equal(sandbox.outliers([{...row,bookmakers:row.bookmakers.slice(0,3)}]).comparisons,0);
assert.equal(sandbox.outliers([{...row,bookmakers:row.bookmakers.map(b=>({...b,is_exchange:true}))}]).comparisons,0);

const metrics=sandbox.accuracy([
 {status:"won",prob:80,market:"1",model:"Poisson",odd:2},
 {status:"lost",prob:40,market:"1",model:"Poisson",odd:3},
 {status:"won",prob:60,market:"Over 2.5",model:"Empirico"},
 {status:"lost",prob:20,market:"Over 2.5",model:"Empirico"},
 {status:"won",prob:null,market:"1",odd:2}
]);
assert.equal(metrics.done.length,5);
assert.equal(metrics.calibrated.length,4);
assert.ok(Math.abs(metrics.brier-0.1)<1e-10);
assert.ok(Math.abs(metrics.ece-0.3)<1e-10);
assert.equal(metrics.roiN,3);
assert.equal(metrics.profit,1);
assert.ok(Math.abs(metrics.roi-(100/3))<1e-10);
assert.equal(metrics.byMarket.get("1").n,2);
assert.equal(metrics.byModel.get("Poisson").n,2);
console.log("WINPULSE market-quality tests passed: bookmaker outliers, minimum coverage, exchange exclusion, Brier, ECE and unit-stake ROI.");

const chronologicalRows=[];
for(let i=0;i<40;i++){const day=String(i+1).padStart(2,"0");chronologicalRows.push({date:"2026-01-"+day,competition:"Test League",home:"Home "+i,away:"Away "+i,market:"Over 2.5",savedAt:"2026-01-"+day+"T08:00:00Z",status:i%2===0?"won":"lost",prob:55,modelProb:55,marketProb:50})}
// Repeated saves of the same fixture/market must not inflate the sample; retain the earliest record.
chronologicalRows.push({...chronologicalRows[0],savedAt:"2026-01-31T08:00:00Z",status:"lost",prob:99,modelProb:99,marketProb:99});
const audit=sandbox.chronological(chronologicalRows)[0];
assert.equal(audit.total,40);
assert.equal(audit.train,24);
assert.equal(audit.test,16);
assert.equal(audit.eligible,true);
assert.equal(audit.model.n,16);
assert.equal(audit.market.n,16);
assert.equal(audit.combined.n,16);
assert.ok(audit.modelVsMarket<0,"Model Brier skill should be negative when model is worse than market");
assert.equal(sandbox.unique(chronologicalRows).length,40);
const tooSmall=sandbox.chronological(chronologicalRows.slice(0,20))[0];
assert.equal(tooSmall.eligible,false);
console.log("WINPULSE chronological audit tests passed: date-ordered holdout, duplicate-fixture removal, per-market sample thresholds, separate Brier scores and skill vs market.");

const oldSnapshot={capturedAt:"2026-12-11T06:00:00Z",rows:[{home:"Alpha",away:"Beta",event:"Alpha - Beta",competition:"League",market:"1X2",line:null,commence_time:"2026-12-12T18:00:00Z",bookmakers:[{name:"Book A",outcomes:{"1":2.0,X:3.2,"2":4.0}},{name:"Book B",outcomes:{"1":2.1}}]}]};
const newSnapshot={capturedAt:"2026-12-11T12:00:00Z",rows:[{home:"Alpha",away:"Beta",event:"Alpha - Beta",competition:"League",market:"1X2",line:null,commence_time:"2026-12-12T18:00:00Z",bookmakers:[{name:"Book A",outcomes:{"1":2.2,X:3.0,"2":4.0}},{name:"Book B",outcomes:{"1":2.1}}]}]};
const movement=sandbox.compareOdds(oldSnapshot,newSnapshot);
assert.equal(movement.matchedEvents,1);
assert.equal(movement.matchedQuotes,4);
assert.equal(movement.up,1);
assert.equal(movement.down,1);
assert.equal(movement.unchanged,2);
assert.equal(movement.movements.length,2);
assert.ok(Math.abs(movement.movements.find(x=>x.outcome==="1"&&x.bookmaker==="Book A").change-10)<1e-9);
assert.equal(sandbox.compareOdds(oldSnapshot,{...newSnapshot,rows:[]}).matchedQuotes,0);
console.log("WINPULSE odds movement tests passed: event/market/bookmaker/outcome matching, percent changes, direction counts and unmatched events.");
