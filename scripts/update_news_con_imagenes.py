#!/usr/bin/env python3
"""Descarga titulares RSS y busca la imagen principal de cada artículo."""
import json
import re
import urllib.request
import urllib.error
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from html import unescape
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "news.json"
FEEDS = [
    ("NBA", "ESPN", "https://www.espn.com/espn/rss/nba/news"),
    ("WNBA", "ESPN", "https://www.espn.com/espn/rss/wnba/news"),
    ("G League", "Google News", "https://news.google.com/rss/search?q=NBA+G+League+basketball&hl=es-419&gl=AR&ceid=AR:es-419"),
]
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; BuzzerBeaterARG/1.0; +https://buzzerbeaterarg.netlify.app)"}

class MetaImageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.image = ""
    def handle_starttag(self, tag, attrs):
        if tag.lower() != "meta":
            return
        data = {str(k).lower(): v for k, v in attrs}
        key = (data.get("property") or data.get("name") or "").lower()
        if key in ("og:image", "og:image:url", "twitter:image", "twitter:image:src"):
            value = data.get("content", "").strip()
            if value.startswith("https://") or value.startswith("http://"):
                self.image = value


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


def fetch_xml(url):
    request = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(request, timeout=25) as response:
        return ET.fromstring(response.read())


def find_image_on_article(url):
    """Obtiene og:image/twitter:image del artículo; si no responde, devuelve vacío."""
    try:
        request = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(request, timeout=7) as response:
            content_type = response.headers.get("Content-Type", "")
            if "html" not in content_type.lower():
                return ""
            html = response.read(900_000).decode("utf-8", errors="replace")
        parser = MetaImageParser()
        parser.feed(html)
        return parser.image
    except Exception:
        return ""


articles = []
seen = set()
for category, source, feed_url in FEEDS:
    try:
        root = fetch_xml(feed_url)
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
                if tag in ("content", "thumbnail", "enclosure") and child.attrib.get("url"):
                    candidate = child.attrib["url"]
                    if candidate.startswith(("https://", "http://")):
                        image = candidate
                        break
            if not title or not link or link in seen:
                continue
            seen.add(link)
            articles.append({
                "category": category, "source": source, "title": title,
                "excerpt": description[:260], "url": link,
                "date": date, "image": image,
            })
    except Exception as exc:
        print(f"Feed falló ({source} / {category}): {exc}")

articles.sort(key=lambda item: item.get("date", ""), reverse=True)
# Completa las imágenes faltantes leyendo los metadatos de las páginas originales.
# Se limita a las primeras 30 noticias para que el proceso no tarde demasiado.
for article in articles[:30]:
    if not article["image"]:
        article["image"] = find_image_on_article(article["url"])
    if article["image"]:
        print(f"Imagen encontrada: {article['title'][:65]}")

payload = {"updated_at": datetime.now(timezone.utc).isoformat(), "articles": articles[:60]}
OUTPUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"Se guardaron {len(payload['articles'])} noticias; {sum(bool(a['image']) for a in payload['articles'])} tienen imagen.")
if not articles:
    raise SystemExit("No se pudo obtener ninguna noticia; no se debe publicar un JSON vacío.")
