// Loghi delle squadre (TheSportsDB) serviti dallo stesso indirizzo del sito, così lo Studio video
// può disegnarli nel video senza blocchi del browser. Solo immagini di thesportsdb.com.
export async function onRequestGet({ request }) {
  const u = new URL(request.url).searchParams.get("u") || "";
  let target;
  try { target = new URL(u); } catch { return new Response("URL non valido", { status: 400 }); }
  if (target.protocol !== "https:" || !/(^|\.)thesportsdb\.com$/i.test(target.hostname)) return new Response("Origine non consentita", { status: 403 });
  const r = await fetch(target.href, { cf: { cacheTtl: 604800, cacheEverything: true } });
  const type = r.headers.get("content-type") || "";
  if (!r.ok || !/^image\//.test(type)) return new Response("Logo non disponibile", { status: 404 });
  return new Response(r.body, { headers: { "content-type": type, "cache-control": "public, max-age=604800" } });
}
