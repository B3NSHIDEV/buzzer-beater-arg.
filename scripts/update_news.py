#!/usr/bin/env python3
"""Descarga titulares de feeds RSS públicos y genera news.json."""
import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from html import unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "news.json"
FEEDS = [
    ("NBA", "ESPN", "https://www.espn.com/espn/rss/nba/news"),
    ("WNBA", "ESPN", "https://www.espn.com/espn/rss/wnba/news"),
    ("G League", "Google News", "https://news.google.com/rss/search?q=NBA+G+League+basketball&hl=es-419&gl=AR&ceid=AR:es-419"),
]

def clean(value):
    value = re.sub(r"<[^>]+>", " ", value or "")
    return re.sub(r"\s+", " ", unescape(value)).strip()

def child_text(element, names):
    for child in element.iter():
        if child.tag.split("}")[-1].lower() in names and child.text:
            return child.text.strip()
    return ""

def parse_date(value):
    if not value:
        return ""
    try:
        return parsedate_to_datetime(value).astimezone(timezone.utc).isoformat()
    except Exception:
        return value

def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "BuzzerBeaterARG/1.0 (RSS reader)"})
    with urllib.request.urlopen(request, timeout=25) as response:
        return ET.fromstring(response.read())

articles = []
seen = set()
for category, source, url in FEEDS:
    try:
        root = fetch(url)
        for item in root.iter():
            if item.tag.split("}")[-1].lower() not in ("item", "entry"):
                continue
            title = clean(child_text(item, {"title"}))
            link = child_text(item, {"link"})
            if not link:
                for child in item:
                    if child.tag.split("}")[-1].lower() == "link":
                        link = child.attrib.get("href", "")
                        if link:
                            break
            description = clean(child_text(item, {"description", "summary", "content"}))
            date = parse_date(child_text(item, {"pubdate", "published", "updated"}))
            image = ""
            for child in item.iter():
                tag = child.tag.split("}")[-1].lower()
                if tag in ("content", "thumbnail") and child.attrib.get("url"):
                    image = child.attrib["url"]
                    break
                if tag == "enclosure" and child.attrib.get("url"):
                    image = child.attrib["url"]
                    break
            if not title or not link or link in seen:
                continue
            seen.add(link)
            articles.append({
                "category": category,
                "source": source,
                "title": title,
                "excerpt": description[:260],
                "url": link,
                "date": date,
                "image": image,
            })
    except Exception as exc:
        print(f"Feed falló ({source} / {category}): {exc}")

articles.sort(key=lambda item: item.get("date", ""), reverse=True)
payload = {
    "updated_at": datetime.now(timezone.utc).isoformat(),
    "articles": articles[:60],
}
OUTPUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"Se guardaron {len(payload['articles'])} noticias en {OUTPUT}")
if not articles:
    raise SystemExit("No se pudo obtener ninguna noticia; no se debe publicar un JSON vacío.")
