// Web Push for WINPULSE without third-party services.
// VAPID keys are generated once and kept in D1; pushes carry no payload (no encryption needed):
// the service worker fetches the latest message from /api/push?latest=1 and shows it.
const b64u = buf => btoa(String.fromCharCode(...new Uint8Array(buf))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const enc = s => new TextEncoder().encode(s);

export async function ensurePushSchema(db) {
  await db.batch([
    db.prepare("CREATE TABLE IF NOT EXISTS push_keys (id TEXT PRIMARY KEY, private_jwk TEXT NOT NULL, public_raw TEXT NOT NULL, created_at TEXT NOT NULL)"),
    db.prepare("CREATE TABLE IF NOT EXISTS push_subs (endpoint TEXT PRIMARY KEY, created_at TEXT NOT NULL, topics TEXT NOT NULL DEFAULT 'all')"),
    db.prepare("CREATE TABLE IF NOT EXISTS push_messages (id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL, title TEXT NOT NULL, body TEXT NOT NULL, url TEXT NOT NULL, topic TEXT NOT NULL DEFAULT 'all')")
  ]);
}

export async function vapidKeys(db) {
  await ensurePushSchema(db);
  const row = await db.prepare("SELECT private_jwk, public_raw FROM push_keys WHERE id='vapid'").first();
  if (row) return { privateJwk: JSON.parse(row.private_jwk), publicKey: row.public_raw };
  const pair = await crypto.subtle.generateKey({ name: "ECDSA", namedCurve: "P-256" }, true, ["sign", "verify"]);
  const privateJwk = await crypto.subtle.exportKey("jwk", pair.privateKey);
  const publicKey = b64u(await crypto.subtle.exportKey("raw", pair.publicKey));
  await db.prepare("INSERT OR IGNORE INTO push_keys (id, private_jwk, public_raw, created_at) VALUES ('vapid', ?, ?, ?)").bind(JSON.stringify(privateJwk), publicKey, new Date().toISOString()).run();
  const saved = await db.prepare("SELECT private_jwk, public_raw FROM push_keys WHERE id='vapid'").first();
  return { privateJwk: JSON.parse(saved.private_jwk), publicKey: saved.public_raw };
}

export async function vapidHeader(endpoint, keys, subject = "mailto:winpulse@example.com") {
  const aud = new URL(endpoint).origin;
  const header = b64u(enc(JSON.stringify({ typ: "JWT", alg: "ES256" })));
  const claims = b64u(enc(JSON.stringify({ aud, exp: Math.floor(Date.now() / 1000) + 12 * 3600, sub: subject })));
  const key = await crypto.subtle.importKey("jwk", keys.privateJwk, { name: "ECDSA", namedCurve: "P-256" }, false, ["sign"]);
  const sig = await crypto.subtle.sign({ name: "ECDSA", hash: "SHA-256" }, key, enc(header + "." + claims));
  return `vapid t=${header}.${claims}.${b64u(sig)}, k=${keys.publicKey}`;
}

// Store a message and wake every subscribed device. Expired subscriptions are removed.
export async function broadcast(db, { title, body, url = "/", topic = "all" }) {
  const keys = await vapidKeys(db);
  await db.prepare("INSERT INTO push_messages (created_at, title, body, url, topic) VALUES (?, ?, ?, ?, ?)").bind(new Date().toISOString(), String(title).slice(0, 80), String(body).slice(0, 240), String(url).slice(0, 300), topic).run();
  const { results = [] } = await db.prepare("SELECT endpoint FROM push_subs").all();
  let sent = 0, removed = 0;
  await Promise.all(results.map(async ({ endpoint }) => {
    try {
      const res = await fetch(endpoint, { method: "POST", headers: { Authorization: await vapidHeader(endpoint, keys), TTL: "86400", Urgency: "normal", "Content-Length": "0" } });
      if (res.status === 404 || res.status === 410) { await db.prepare("DELETE FROM push_subs WHERE endpoint=?").bind(endpoint).run(); removed++; }
      else if (res.ok) sent++;
    } catch { /* network error: keep the subscription */ }
  }));
  return { subscribers: results.length, sent, removed };
}
