"""
CEE Risk Monitor: тест за новини от Европейската централна банка (ECB).

Сваля RSS емисията на ECB и отпечатва последните 10 прессъобщения (линкове с /press/pr/).

Пускане (от папката на проекта):
    .venv/bin/python news_test.py
"""

import xml.etree.ElementTree as ET

import requests

# Адресът на RSS емисията с прессъобщения на ECB
FEED_URL = "https://www.ecb.europa.eu/rss/press.html"

# Колко заглавия да покажем
LIMIT = 10


def fetch_feed(url):
    """Сваля емисията и връща суровия XML текст."""
    r = requests.get(url, headers={"User-Agent": "cee-risk-monitor/0.1"}, timeout=30)
    r.raise_for_status()  # спира с грешка, ако сайтът върне 404, 500 и т.н.
    return r.content


def parse_items(xml_bytes, limit):
    """Чете XML и връща списък от (дата, заглавие, линк)."""
    root = ET.fromstring(xml_bytes)
    items = []
    for item in root.findall(".//item"):
        title = (item.findtext("title") or "").strip()
        link = clean_link((item.findtext("link") or "").strip())
        date = (item.findtext("pubDate") or "").strip()
        if "/press/pr/" not in link:
            continue  # пропускаме речи, интервюта и др.: оставяме само прессъобщенията
        items.append((date, title, link))
        if len(items) == limit:
            break
    return items


def clean_link(link):
    """Маха двойните наклонени черти в адреса (но не тази след https:)."""
    if "://" not in link:
        return link
    scheme, rest = link.split("://", 1)
    while "//" in rest:
        rest = rest.replace("//", "/")
    return f"{scheme}://{rest}"


if __name__ == "__main__":
    xml_bytes = fetch_feed(FEED_URL)
    items = parse_items(xml_bytes, LIMIT)

    if not items:
        print("Не намерих новини в емисията. Може би адресът или форматът са се променили.")

    for i, (date, title, link) in enumerate(items, start=1):
        print(f"{i}. {title}")
        print(f"   {date}")
        print(f"   {link}\n")
