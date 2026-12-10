#!/usr/bin/env python3
"""Conservative public-web archiver. Runs only for explicitly allowlisted hosts."""
from __future__ import annotations

import argparse
import json
import re
import time
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse, urldefrag
from urllib.robotparser import RobotFileParser
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

USER_AGENT = "WinpulseResearchArchive/0.1 (+respectful public-page archiver)"
MAX_BYTES = 2_000_000


class TextExtractor(HTMLParser):
    SKIP = {"script", "style", "noscript", "svg"}
    def __init__(self):
        super().__init__()
        self.parts, self.links, self.skip = [], [], 0
    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self.skip += 1
        if tag == "a" and self.skip == 0:
            href = dict(attrs).get("href")
            if href:
                self.links.append(href)
    def handle_endtag(self, tag):
        if tag in self.SKIP and self.skip:
            self.skip -= 1
    def handle_data(self, data):
        if not self.skip:
            value = re.sub(r"\\s+", " ", data).strip()
            if value:
                self.parts.append(value)


def extract_html(html: str, base_url: str):
    parser = TextExtractor()
    parser.feed(html)
    links = []
    for href in parser.links:
        url, _ = urldefrag(urljoin(base_url, href))
        parsed = urlparse(url)
        if parsed.scheme in ("http", "https"):
            links.append(url)
    return {"text": "\n".join(parser.parts), "links": list(dict.fromkeys(links))}


def fetch(url: str, timeout: int = 20):
    req = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html"})
    with urlopen(req, timeout=timeout) as response:
        content_type = response.headers.get("Content-Type", "")
        if "text/html" not in content_type.lower():
            raise ValueError(f"Tipo contenuto non HTML: {content_type}")
        body = response.read(MAX_BYTES + 1)
        if len(body) > MAX_BYTES:
            raise ValueError("Pagina oltre il limite di 2 MB")
        charset = response.headers.get_content_charset() or "utf-8"
        return body.decode(charset, errors="replace")


def robots_for(host: str):
    robots_url = f"https://{host}/robots.txt"
    parser = RobotFileParser()
    parser.set_url(robots_url)
    try:
        req = Request(robots_url, headers={"User-Agent": USER_AGENT})
        with urlopen(req, timeout=15) as response:
            parser.parse(response.read(256_000).decode("utf-8", errors="replace").splitlines())
        return parser
    except HTTPError as exc:
        if exc.code in (401, 403):
            raise PermissionError(f"robots.txt non accessibile ({exc.code}): scansione bloccata")
        if exc.code == 404:
            parser.parse(["User-agent: *", "Disallow:"])
            return parser
        raise
    except URLError as exc:
        raise RuntimeError(f"Impossibile verificare robots.txt: {exc}") from exc


def crawl(seed: str, allowed_hosts: set[str], output: Path, max_pages: int, delay: float):
    parsed = urlparse(seed)
    host = (parsed.hostname or "").lower()
    if parsed.scheme not in ("http", "https") or not host:
        raise ValueError("Seed deve essere un URL HTTP/HTTPS valido")
    if host not in allowed_hosts:
        raise PermissionError(f"Host {host} non autorizzato: aggiungerlo alla allowlist solo dopo aver verificato i termini e ottenuto eventuale permesso.")
    robots = robots_for(host)
    queue, seen, records = [seed], set(), []
    while queue and len(records) < max_pages:
        url = queue.pop(0)
        if url in seen:
            continue
        seen.add(url)
        if (urlparse(url).hostname or "").lower() != host:
            continue
        if not robots.can_fetch(USER_AGENT, url):
            print(f"ROBOTS DISALLOW: {url}")
            continue
        try:
            html = fetch(url)
            extracted = extract_html(html, url)
            record = {
                "url": url,
                "fetchedAt": datetime.now(timezone.utc).isoformat(),
                "text": extracted["text"],
            }
            records.append(record)
            for link in extracted["links"]:
                if (urlparse(link).hostname or "").lower() == host and link not in seen:
                    queue.append(link)
            print(f"ARCHIVED {url} ({len(extracted['text'])} caratteri)")
        except (HTTPError, URLError, ValueError, PermissionError) as exc:
            print(f"SKIPPED {url}: {exc}")
        if queue and len(records) < max_pages:
            time.sleep(max(5.0, delay))
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("a", encoding="utf-8") as file:
        for record in records:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(f"Salvate {len(records)} pagine in {output}")


def main():
    parser = argparse.ArgumentParser(description="Archiviatore prudente di pagine web pubbliche")
    parser.add_argument("--url", required=True, help="Pagina iniziale")
    parser.add_argument("--allow-host", action="append", default=[], help="Host autorizzato esplicitamente; ripetibile")
    parser.add_argument("--output", default="archive/pages.jsonl")
    parser.add_argument("--max-pages", type=int, default=20)
    parser.add_argument("--delay", type=float, default=10)
    args = parser.parse_args()
    if args.max_pages < 1 or args.max_pages > 100:
        parser.error("--max-pages deve essere tra 1 e 100")
    crawl(args.url, {x.lower() for x in args.allow_host}, Path(args.output), args.max_pages, args.delay)


if __name__ == "__main__":
    main()
