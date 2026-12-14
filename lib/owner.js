// Funzioni riservate al proprietario del sito (sincronizzazione schedine, notifiche, Mister):
// così il sito non raccoglie dati di altre persone. Il codice è salvato solo sul telefono del proprietario;
// qui c'è soltanto la sua impronta SHA-256.
const OWNER_HASH = "16302f13f7034f8537509ee769a41e3b812e6e2cce35d38056463685bac1d443";

export async function isOwner(request) {
  const code = String(request.headers.get("x-winpulse-owner") || "").trim().toUpperCase();
  if (!code) return false;
  const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(code));
  const hex = [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2, "0")).join("");
  return hex === OWNER_HASH;
}

export function ownerOnly() {
  return new Response(JSON.stringify({ error: "Funzione riservata al proprietario di WINPULSE.", owner: true }), { status: 403, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" } });
}
