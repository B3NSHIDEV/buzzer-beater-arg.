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
