"""
CEE Risk Monitor: тест за новини от Европейската комисия (DG ECFIN, икономика и финанси).

Сваля официалната RSS емисия „ECFIN News“ и отпечатва последните 10 новини.
Нищо не записва: само показва резултата.

Адресът на емисията е от линка „RSS“ на страницата
https://economy-finance.ec.europa.eu/ecfin-news_en

Пускане (от папката на проекта):
    .venv/bin/python news_test_ec.py
"""

import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

import requests

FEED_URL = "https://economy-finance.ec.europa.eu/node/3162/rss_en"
LIMIT = 10


def fetch_feed(url):
    """Сваля емисията. При грешка казва какво се е случило и връща None."""
    try:
        r = requests.get(url, headers={"User-Agent": "cee-risk-monitor/0.1"}, timeout=30)
    except requests.RequestException as e:
        print(f"Заявката не успя: {e}")
        return None
    if r.status_code != 200:
        print(f"Сайтът върна грешка HTTP {r.status_code}. Не опитвам да я заобикалям.")
        return None
    return r.content


def parse_items(xml_bytes, limit):
    """Чете XML и връща списък от (дата, заглавие, линк)."""
    root = ET.fromstring(xml_bytes)
    items = []
    for item in root.findall(".//item")[:limit]:
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        raw_date = (item.findtext("pubDate") or "").strip()
        try:
            date = parsedate_to_datetime(raw_date).strftime("%Y-%m-%d")
        except (TypeError, ValueError):
            date = raw_date  # ако датата е в непознат формат, показваме я както е
        items.append((date, title, link))
    return items


if __name__ == "__main__":
    print(f"Източник: {FEED_URL}\n")
    xml_bytes = fetch_feed(FEED_URL)
    if xml_bytes is not None:
        items = parse_items(xml_bytes, LIMIT)
        if not items:
            print("Емисията не съдържа новини.")
        for i, (date, title, link) in enumerate(items, start=1):
            print(f"{i}. {date}  {title}")
            print(f"   {link}\n")
