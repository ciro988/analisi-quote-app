import { isOwner, ownerOnly } from "../../lib/owner.js";
import { broadcast, ensurePushSchema, vapidKeys } from "../../lib/push.js";
const json = (b, s = 200) => new Response(JSON.stringify(b), { status: s, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" } });

// GET ?key=1 -> public VAPID key · GET ?latest=1 -> last message (read by the service worker)
export async function onRequestGet({ request, env }) {
  if (!env.WINPULSE_DB) return json({ error: "Database WINPULSE_DB non collegato." }, 503);
  const url = new URL(request.url);
  try {
    if (url.searchParams.has("key")) return json({ publicKey: (await vapidKeys(env.WINPULSE_DB)).publicKey });
    await ensurePushSchema(env.WINPULSE_DB);
    const last = await env.WINPULSE_DB.prepare("SELECT title, body, url, created_at FROM push_messages ORDER BY id DESC LIMIT 1").first();
    return json(last || { title: "WINPULSE", body: "Ci sono novità sul sito.", url: "/" });
  } catch (e) { return json({ error: "Notifiche non disponibili: " + e.message }, 503); }
}

// POST {subscription} from the site (same origin) -> save · POST {title, body, url} with Bearer token -> broadcast
export async function onRequestPost({ request, env }) {
  if (!env.WINPULSE_DB) return json({ error: "Database WINPULSE_DB non collegato." }, 503);
  let x; try { x = await request.json(); } catch { return json({ error: "JSON non valido." }, 400); }
  const db = env.WINPULSE_DB;
  try {
    if (x.subscription) {
      if (!x.unsubscribe && !(await isOwner(request))) return ownerOnly();
      const origin = request.headers.get("origin");
      if (!origin || origin !== new URL(request.url).origin) return json({ error: "Origine non valida." }, 403);
      const endpoint = String(x.subscription.endpoint || "");
      if (!/^https:\/\//.test(endpoint) || endpoint.length > 1000) return json({ error: "Iscrizione non valida." }, 400);
      await ensurePushSchema(db);
      if (x.unsubscribe) await db.prepare("DELETE FROM push_subs WHERE endpoint=?").bind(endpoint).run();
      else await db.prepare("INSERT OR REPLACE INTO push_subs (endpoint, created_at, topics) VALUES (?, ?, 'all')").bind(endpoint, new Date().toISOString()).run();
      return json({ ok: true });
    }
    const secret = env.WINPULSE_AUTOMATION_TOKEN;
    if (!secret || request.headers.get("authorization") !== "Bearer " + secret) return json({ error: "Non autorizzato." }, 401);
    if (!x.title || !x.body) return json({ error: "Servono titolo e testo." }, 400);
    return json({ ok: true, ...(await broadcast(db, { title: x.title, body: x.body, url: x.url || "/" })) });
  } catch (e) { return json({ error: "Errore notifiche: " + e.message }, 503); }
}
