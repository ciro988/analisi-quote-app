import assert from "node:assert/strict";
import { buildSnapshot, mergeSnapshots } from "./capture-odds-history.mjs";

const payload = {
  provider: "odss-api", fetchedAt: "2026-12-11T00:00:00.000Z",
  odds: [
    { event: "Team A – Team B", competition: "Serie A", market: "1X2", bookmakers: [
      { name: "Book A", outcomes: { "1": 2.1, X: 3.2, "2": 3.5 } },
      { name: "Exchange", is_exchange: true, outcomes: { "1": 2.2 } }
    ] },
    { event: "No bookies", bookmakers: [] }
  ]
};
const snapshot = buildSnapshot(payload, "2026-12-11T06:00:00.000Z");
assert.equal(snapshot.rows.length, 1);
assert.equal(snapshot.rows[0].bookmakers.length, 1);
assert.equal(snapshot.rows[0].bookmakers[0].outcomes["1"], 2.1);
assert.equal(snapshot.feedAt, payload.fetchedAt);
const paged = buildSnapshot({ ...payload, returned: 5000 });
assert.equal(paged.truncated, true);
assert.equal(paged.returned, 5000);
assert.equal(snapshot.truncated, false);
const oversized = buildSnapshot({ ...payload, odds: Array.from({ length: 251 }, (_, i) => ({ event: "Event " + i, bookmakers: [{ name: "Book", outcomes: { "1": 2 } }] })) });
assert.equal(oversized.rows.length, 250);
assert.equal(oversized.returned, 251);
assert.equal(oversized.truncated, true);
assert.throws(() => buildSnapshot({ mock: true, odds: payload.odds }));
const merged = mergeSnapshots([{ capturedAt: "2026-12-11T00:00:00.000Z" }], snapshot, 30);
assert.equal(merged.length, 2);
assert.equal(merged[0].capturedAt, snapshot.capturedAt);
assert.equal(mergeSnapshots(merged, snapshot, 30).length, 2);
assert.equal(mergeSnapshots(Array.from({length: 35}, (_, i) => ({capturedAt: String(i).padStart(2, "0")})), snapshot, 30).length, 30);
console.log("WINPULSE odds-history tests passed: real-feed validation, exchange exclusion, timestamp retention, deduplication and 30-snapshot cap.");
