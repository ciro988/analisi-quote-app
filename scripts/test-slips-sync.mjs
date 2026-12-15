import assert from "node:assert/strict";
import { onRequestGet, onRequestPut, saveSlips } from "../functions/api/slips.js";

// Minimal in-memory D1 stand-in for the single table used by /api/slips.
const table = new Map();
const db = { prepare(sql) { let args = []; const st = {
  bind(...a) { args = a; return st; },
  async run() { if (/^INSERT INTO personal_slips/.test(sql)) table.set(args[0], { slips_json: args[1], updated_at: args[2] }); return {}; },
  async first() { return /^SELECT slips_json/.test(sql) ? table.get(args[0]) || null : null; }
}; return st; } };
const env = { WINPULSE_DB: db }, code = "WP-ABCD-EFGH-JK23", url = "https://winpulse.pages.dev/api/slips";
const put = body => saveSlips({ env, request: new Request(url, { method: "PUT", headers: { "content-type": "application/json", origin: "https://winpulse.pages.dev" }, body: JSON.stringify(body) }) });
const slip = (id, at) => ({ id, savedAt: at, stake: 10, odd: 2.5, prob: 40, picks: [{ home: "A", away: "B", date: "2026-12-12", competition: "Serie A", market: "Over 1.5", group: "Under/Over", prob: 75, odd: 1.3, real: true }] });

assert.equal((await put({ code: "bad", slips: [] })).status, 400);
let r = await (await put({ code, slips: [slip("s1", "2026-12-12T08:00")] })).json();
assert.equal(r.slips.length, 1);
r = await (await put({ code, slips: [slip("s2", "2026-12-12T09:00")] })).json();       // second device adds one
assert.deepEqual(r.slips.map(s => s.id), ["s1", "s2"], "merge keeps both devices' slips");
r = await (await put({ code, slips: [slip("s1", "2026-12-12T08:00")] })).json();       // re-sending is idempotent
assert.equal(r.slips.length, 2);
const got = await (await onRequestGet({ env, request: new Request(url + "?code=" + code) })).json();
assert.equal(got.slips.length, 2);
assert.equal((await saveSlips({ env, request: new Request(url, { method: "PUT", headers: { origin: "https://evil.example" }, body: JSON.stringify({ code, slips: [] }) }) })).status, 403);
// Senza il codice proprietario la scrittura è sempre rifiutata.
assert.equal((await onRequestPut({ env, request: new Request(url, { method: "PUT", headers: { "content-type": "application/json", origin: "https://winpulse.pages.dev" }, body: JSON.stringify({ code, slips: [] }) }) })).status, 403);
console.log("WINPULSE slips sync tests passed: validation, merge across devices, idempotent re-send, origin check, owner-only write.");
