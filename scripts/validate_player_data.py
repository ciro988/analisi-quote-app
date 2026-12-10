#!/usr/bin/env python3
"""Validate the public WINPULSE player feed before publishing it.

This checks structure and arithmetic consistency only. It never fills missing
statistics or treats an absent value as zero.
"""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "site" / "data" / "players"
EXPECTED = {
    "Serie A", "Premier League", "Bundesliga", "La Liga", "Ligue 1",
    "Champions League", "Europa League", "Conference League",
}


def fail(message):
    raise SystemExit("ERRORE qualità dati giocatori: " + message)


def load(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        fail(f"{path.name}: JSON non valido ({exc})")


def validate_stat_block(block, appearances, label):
    if not isinstance(block, dict):
        fail(f"{label}: blocco statistiche non valido")
    for metric, stat in block.items():
        if not isinstance(stat, dict):
            fail(f"{label}/{metric}: statistica non strutturata")
        sample = stat.get("campione")
        if not isinstance(sample, (int, float)) or sample < 0 or sample > appearances:
            fail(f"{label}/{metric}: campione incoerente ({sample})")
        for field in ("totale", "media", "per90"):
            value = stat.get(field)
            if value is not None and (
                not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0
            ):
                fail(f"{label}/{metric}: valore {field} non valido ({value})")
        total, average = stat.get("totale"), stat.get("media")
        if total is not None and average is not None and sample:
            if abs(average - total / sample) > 0.035:
                fail(f"{label}/{metric}: media non coerente con totale/campione")


def main():
    index_path = DATA / "index.json"
    if not index_path.is_file():
        fail("indice index.json assente")
    index = load(index_path)
    if index.get("source") != "11footy" or not index.get("release"):
        fail("fonte o release non dichiarata")
    competitions = index.get("competitions")
    if not isinstance(competitions, dict) or set(competitions) != EXPECTED:
        fail("copertura competizioni diversa dalle 8 attese")

    total_players = 0
    for competition, meta in competitions.items():
        filename = meta.get("file")
        if not filename or Path(filename).name != filename:
            fail(f"{competition}: nome file non valido")
        files = meta.get("files") or [filename]
        if not isinstance(files, list) or not files:
            fail(f"{competition}: elenco file non valido")
        players = []
        for part_name in files:
            if not isinstance(part_name, str) or Path(part_name).name != part_name:
                fail(f"{competition}: nome file shard non valido")
            path = DATA / part_name
            if not path.is_file():
                fail(f"{competition}: file dati assente ({part_name})")
            feed = load(path)
            shard_players = feed.get("players")
            if not isinstance(shard_players, list):
                fail(f"{competition}: elenco giocatori non valido ({part_name})")
            if bool(feed.get("stale", False)) != bool(meta.get("stale", False)):
                fail(f"{competition}: indicatore stale non coerente")
            players.extend(shard_players)
        if len(players) != meta.get("playerCount"):
            fail(f"{competition}: playerCount nell'indice non coincide coi file")
        if meta.get("available") and not players:
            fail(f"{competition}: feed dichiarato disponibile ma vuoto")

        seen = set()
        for player in players:
            if not isinstance(player, dict):
                fail(f"{competition}: scheda giocatore non valida")
            pid, name, team = player.get("id"), player.get("nome"), player.get("squadra")
            if pid is None or not name or not team:
                fail(f"{competition}: identità giocatore incompleta")
            key = (str(pid), str(team).strip().casefold())
            if key in seen:
                fail(f"{competition}: duplicato giocatore/squadra {name} - {team}")
            seen.add(key)
            appearances = player.get("presenze")
            if not isinstance(appearances, int) or appearances < 1:
                fail(f"{competition}: presenze non valide per {name}")
            minutes = player.get("minuti")
            if minutes is not None and (
                not isinstance(minutes, (int, float)) or not math.isfinite(minutes) or minutes < 0
            ):
                fail(f"{competition}: minutaggio non valido per {name}")

            for scope in ("stagione", "casa", "trasferta", "ultime5", "ultime10"):
                block = player.get(scope, {})
                validate_stat_block(block, appearances, f"{competition}/{name}/{scope}")
                limit = 5 if scope == "ultime5" else 10 if scope == "ultime10" else None
                if limit is not None and any(
                    stat.get("campione", 0) > limit for stat in block.values()
                ):
                    fail(f"{competition}/{name}: campione oltre il limite {scope}")
        total_players += len(players)

    print(
        f"Qualità dati OK: {len(competitions)} competizioni, "
        f"{total_players} profili; release {index['release']} "
        f"(pubblicata {index.get('publishedAt') or 'N/D'})."
    )
    if index.get("fresh") is False:
        print("AVVISO: release del fornitore non recente; i dati non vengono aggiornati artificialmente.")


if __name__ == "__main__":
    main()
