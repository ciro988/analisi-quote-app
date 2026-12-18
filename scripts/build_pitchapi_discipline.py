#!/usr/bin/env python3
"""Cartellini e ruolo dei giocatori da PitchAPI (eventi e formazioni delle partite finite).

Per ogni partita archiviata in site/data/pitchapi/matches legge una volta:
  /matches/{id}/events   -> ammonizioni, doppie ammonizioni ed espulsioni per giocatore
  /matches/{id}/lineups  -> posizione in campo (portiere, difesa, centrocampo, attacco)
e salva un riassunto compatto in site/data/pitchapi/discipline.json. Lavora a blocchi
(PITCHAPI_DISCIPLINE_MAX partite per avvio, dalle più recenti) lasciando una riserva di quota.

Poi aggiunge ai file giocatori site/data/players/pitchapi-*.json:
  ruolo (se la fonte non lo dà), cartellini {gialli, rossi, partite}, disciplina {stato, nota}.
Diffidati e squalificati sono una STIMA basata sulle soglie di ammonizioni di ogni competizione.
"""
import json
import os
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_pitchapi_player_archive as arch  # noqa: E402
from build_pitchapi_season_players import resolve_comp, metric_values  # noqa: E402

PITCH = Path("site/data/pitchapi")
MATCH_DIR = PITCH / "matches"
OUT = PITCH / "discipline.json"
PLAYERS = Path("site/data/players")
RESULTS = PITCH / "player-results.json"
RESULT_DAYS = 10
# Ordine dei valori salvati per ogni giocatore in player-results.json
RESULT_FIELDS = ["Minuti", "Gol", "Tiri", "Tiri in porta", "Assist", "Falli commessi"]
MAX_MATCHES = int(os.environ.get("PITCHAPI_DISCIPLINE_MAX", "400"))
RESERVE = int(os.environ.get("PITCHAPI_DISCIPLINE_RESERVE", "2500"))

# Soglie di ammonizioni che fanno scattare una giornata di squalifica (stima, solo campionato/coppa stessa).
THRESHOLDS = {
    "Serie A": [5, 10, 14, 17, 19, 21, 23, 25], "Serie B": [5, 10, 14, 17, 19, 21, 23, 25],
    "Premier League": [5, 10, 15], "Championship": [5, 10, 15],
    "La Liga": [5, 10, 15, 20], "Segunda División": [5, 10, 15, 20],
    "Bundesliga": [5, 10, 15, 20], "2. Bundesliga": [5, 10, 15, 20],
    "Champions League": [3, 5, 7, 9], "Europa League": [3, 5, 7, 9], "Conference League": [3, 5, 7, 9],
}
GENERIC = [5, 10, 15, 20]
NO_YELLOW_RULE = {"Ligue 1", "Ligue 2"}  # sistema a punti: si stima solo l'espulsione


def role_from_pos(pos):
    try:
        row = int(pos) // 10
    except (TypeError, ValueError):
        return None
    if row <= 0:
        return None
    if row == 1:
        return "Portiere"
    if row <= 4:
        return "Difensore"
    if row <= 8:
        return "Centrocampista"
    return "Attaccante"


def text_of(*values):
    return " ".join(str(v) for v in values if v is not None).lower().replace("-", "_").replace(" ", "_")


def card_kind(event):
    """'Y' ammonizione, 'YR' doppia ammonizione, 'R' rosso diretto, None se non è un cartellino."""
    t = text_of(event.get("type"), event.get("event_type"), event.get("kind"), event.get("detail"),
                event.get("name"), event.get("card"), event.get("card_type"), event.get("incident_type"),
                event.get("subtype"), event.get("class"))
    if not t:
        return None
    if "second_yellow" in t or "yellow_red" in t or "yellowred" in t or "secondyellow" in t:
        return "YR"
    if "red" in t:
        return "R"
    if "yellow" in t or "booking" in t:
        return "Y"
    if "card" in t:  # card senza colore: si guarda il campo colore
        color = text_of(event.get("color"), event.get("colour"))
        return "R" if "red" in color else "Y" if "yellow" in color else None
    return None


def player_of(event):
    p = event.get("player")
    if isinstance(p, dict):
        return p.get("id") or p.get("player_id"), p.get("name")
    return event.get("player_id"), event.get("player_name") or (p if isinstance(p, str) else None)


def fetch(match_id):
    rec = {"k": [], "p": {}}
    ev = arch.api("/matches/" + match_id + "/events")
    items = arch.rows(ev, "events", "items", "results", "incidents", "data")
    types = Counter()
    for e in items:
        if not isinstance(e, dict):
            continue
        types[text_of(e.get("type"), e.get("event_type"), e.get("kind"))[:40]] += 1
        kind = card_kind(e)
        if not kind:
            continue
        pid, name = player_of(e)
        if not pid:
            continue
        minute = e.get("minute") or e.get("time") or e.get("min")
        team = e.get("team_id") or ((e.get("team") or {}).get("id") if isinstance(e.get("team"), dict) else None)
        rec["k"].append([pid, kind, minute, team, name])
    lu = arch.api("/matches/" + match_id + "/lineups") or {}
    for side in ("home", "away"):
        s = lu.get(side) if isinstance(lu, dict) else None
        if not isinstance(s, dict):
            continue
        for p in s.get("starters") or []:
            if isinstance(p, dict) and p.get("player_id") and p.get("position_id") is not None:
                rec["p"][p["player_id"]] = p["position_id"]
    rec["n"] = len(items)
    return rec, types


def thresholds_for(comp):
    return THRESHOLDS.get(comp, GENERIC)


def discipline_state(comp, cards, last_appearance):
    """cards: lista ordinata di (data, tipo). Ritorna (stato, nota) o (None, None)."""
    yellows = [d for d, k in cards if k == "Y"]
    n = len(yellows)
    last_red = max([d for d, k in cards if k in ("R", "YR")], default=None)
    if last_red and last_appearance and last_red >= last_appearance:
        return "squalificato", "Espulso nell'ultima partita giocata (" + last_red + ")"
    if comp in NO_YELLOW_RULE:
        return None, None
    th = thresholds_for(comp)
    if n in th and yellows and last_appearance and yellows[-1] >= last_appearance:
        return "squalificato", str(n) + "ª ammonizione nell'ultima partita: probabile turno di squalifica"
    if n + 1 in th:
        return "diffidato", str(n) + " ammonizioni: alla prossima scatta la squalifica"
    return None, None


def main():
    if not arch.KEY:
        print("PITCHAPI_API_KEY assente: cartellini non aggiornati (uso l'archivio già salvato).")
    archive = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {"matches": {}}
    done = archive.setdefault("matches", {})
    todo = []
    for f in MATCH_DIR.glob("*.json"):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not d.get("available") or str((d.get("match") or {}).get("status", "")).lower() != "finished":
            continue
        league = d.get("competition") or {}
        comp = resolve_comp(league.get("name"), league.get("country_code"))
        if not comp:
            continue
        mid = d.get("matchId")
        if mid in done:
            done[mid]["c"] = comp
            continue
        todo.append((d.get("matchDate") or "", mid, comp))
    todo.sort(reverse=True)  # prima le partite più recenti: servono per diffidati e squalificati
    fetched, types = 0, Counter()
    if arch.KEY:
        for day, mid, comp in todo[:MAX_MATCHES]:
            if arch.quota_remaining is not None and arch.quota_remaining <= RESERVE:
                print("Riserva quota raggiunta: riprendo al prossimo giro.")
                break
            try:
                rec, t = fetch(mid)
            except Exception as error:
                print("Partita", mid, "non letta:", str(error)[:120])
                if "429" in str(error) or "quota" in str(error).lower():
                    break
                continue
            rec.update({"d": day, "c": comp})
            done[mid] = rec
            types.update(t)
            fetched += 1
    archive["updatedAt"] = datetime.now(timezone.utc).isoformat()
    archive["pending"] = max(0, len(todo) - fetched)
    if types:
        archive["eventTypes"] = dict(types.most_common(30))
    OUT.write_text(json.dumps(archive, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    cards_total = sum(len(r.get("k", [])) for r in done.values())
    print("Cartellini/ruoli: partite lette ora", fetched, "| in archivio", len(done), "| da leggere", archive["pending"],
          "| cartellini", cards_total, "| richieste", arch.requests_used, "| tipi evento", dict(types.most_common(12)))
    apply_to_players(done)
    build_player_results(done)
    build_lite_players()


LITE_FIELDS = ["id", "nome", "squadra", "ruolo", "presenze", "minuti", "minutiMedia", "gol", "assist", "gialli", "rossi", "stato", "nota"]


def build_lite_players():
    """Versione leggera dei giocatori (pochi KB invece di MB) per le pagine che servono solo
    a nomi, minuti, gol, assist e cartellini: es. Probabili formazioni."""
    index_path = PLAYERS / "pitchapi-index.json"
    if not index_path.exists():
        return
    index = json.loads(index_path.read_text(encoding="utf-8"))
    out_dir = PLAYERS / "lite"
    out_dir.mkdir(exist_ok=True)
    total = 0
    for comp, meta in (index.get("competitions") or {}).items():
        path = PLAYERS / (meta.get("file") or "")
        if not meta.get("file") or not path.exists():
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        rows = []
        for p in data.get("players") or []:
            st = p.get("stagione") or {}
            tot = lambda k: (st.get(k) or {}).get("totale") or 0
            c = p.get("cartellini") or {}
            d = p.get("disciplina") or {}
            rows.append([p.get("id"), p.get("nome"), p.get("squadra"), p.get("ruolo"), p.get("presenze"), p.get("minuti"),
                         p.get("minutiMedia"), tot("Gol"), tot("Assist"), c.get("gialli", 0), c.get("rossi", 0), d.get("stato"), d.get("nota")])
        (out_dir / meta["file"]).write_text(json.dumps({"competition": comp, "fields": LITE_FIELDS, "players": rows},
                                                       ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        total += 1
    # Ruoli dall'archivio precedente (11footy): file minuscoli al posto di archivi da 8–18 MB.
    legacy_path = PLAYERS / "index.json"
    if legacy_path.exists():
        legacy = json.loads(legacy_path.read_text(encoding="utf-8"))
        for comp, meta in (legacy.get("competitions") or {}).items():
            for f in (meta.get("files") or [meta.get("file")]):
                if not f or not (PLAYERS / f).exists() or (out_dir / ("roles-" + f)).exists():
                    continue
                try:
                    data = json.loads((PLAYERS / f).read_text(encoding="utf-8"))
                except Exception:
                    continue
                rows = [[p.get("nome"), p.get("squadra"), p.get("ruolo"), p.get("foto")] for p in data.get("players") or [] if p.get("ruolo") or p.get("foto")]
                (out_dir / ("roles-" + f)).write_text(json.dumps({"fields": ["nome", "squadra", "ruolo", "foto"], "players": rows}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("Giocatori in versione leggera:", total, "competizioni")


def build_player_results(done):
    """Statistiche dei giocatori nelle partite degli ultimi giorni: servono a chiudere da sole
    le giocate sui giocatori (gol, tiri, tiri in porta, assist, falli, ammonizioni)."""
    today = datetime.now(timezone.utc).date()
    dates = {}
    for f in MATCH_DIR.glob("*.json"):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        day = d.get("matchDate") or ""
        try:
            if (today - date.fromisoformat(day)).days > RESULT_DAYS:
                continue
        except ValueError:
            continue
        if not d.get("available"):
            continue
        cards = defaultdict(int)
        for pid, kind, *_ in (done.get(d.get("matchId")) or {}).get("k", []):
            cards[pid] += 1
        bucket = dates.setdefault(day, {})
        for row in d.get("playerStats") or []:
            player = row.get("player") or {}
            pid = player.get("id")
            if not pid:
                continue
            minutes = 0.0
            for group in row.get("stats") or []:
                for entry in (group.get("stats") or {}).values():
                    if (entry or {}).get("key") == "minutes_played":
                        try:
                            minutes = float((entry.get("stat") or {}).get("value") or 0)
                        except (TypeError, ValueError):
                            pass
            vals = metric_values(row)
            vals["Minuti"] = minutes
            if minutes <= 0:
                continue
            item = [vals.get(k, 0) or 0 for k in RESULT_FIELDS]
            # Ammonizioni solo se la partita è stata letta negli eventi (altrimenti null = non verificabile).
            item.append(cards.get(pid, 0) if d.get("matchId") in done else None)
            bucket[pid] = item
    RESULTS.write_text(json.dumps({"generatedAt": datetime.now(timezone.utc).isoformat(), "fields": RESULT_FIELDS + ["Cartellini"],
                                   "dates": dates}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("Risultati giocatori:", sum(len(v) for v in dates.values()), "righe su", len(dates), "giorni")


def apply_to_players(done):
    index_path = PLAYERS / "pitchapi-index.json"
    if not index_path.exists():
        return
    index = json.loads(index_path.read_text(encoding="utf-8"))
    by_comp = defaultdict(list)
    for mid, r in done.items():
        if r.get("c"):
            by_comp[r["c"]].append(r)
    for comp, meta in (index.get("competitions") or {}).items():
        recs = by_comp.get(comp)
        if not recs or not meta.get("file"):
            continue
        path = PLAYERS / meta["file"]
        if not path.exists():
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        cards = defaultdict(list)
        roles = defaultdict(Counter)
        for r in recs:
            for pid, kind, *_ in r.get("k", []):
                cards[pid].append((r.get("d") or "", kind))
            for pid, pos in (r.get("p") or {}).items():
                role = role_from_pos(pos)
                if role:
                    roles[pid][role] += 1
        checked = len(recs)
        for p in data.get("players") or []:
            pid = p.get("id")
            if roles.get(pid) and (not p.get("ruolo") or p.get("ruolo") == "Non disponibile"):
                p["ruolo"] = roles[pid].most_common(1)[0][0]
            cs = sorted(cards.get(pid, []))
            p["cartellini"] = {
                "gialli": sum(1 for _, k in cs if k == "Y"),
                "rossi": sum(1 for _, k in cs if k in ("R", "YR")),
                "ultimo": cs[-1][0] if cs else None,
            }
            state, note = discipline_state(comp, cs, p.get("ultimaPresenza"))
            if state:
                p["disciplina"] = {"stato": state, "nota": note, "stima": True}
            else:
                p.pop("disciplina", None)
        data["disciplineMatches"] = checked
        data["disciplineCoverage"] = round(checked / max(1, data.get("matchesWithStats") or checked), 4)
        path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        meta["disciplineCoverage"] = data["disciplineCoverage"]
    index_path.write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


if __name__ == "__main__":
    main()
