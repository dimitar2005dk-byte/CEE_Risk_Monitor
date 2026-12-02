"""
CEE Risk Monitor: добавя прессъобщенията на Европейската комисия в news.csv.

1) Сваля фийда на DG ECFIN (същия като в news_test_ec.py).
2) Оставя само прессъобщенията (линкове с /ip_).
3) Определя държавата по заглавието (15-те държави от news_rules.py), иначе "EU".
4) Добавя ги в news.csv чрез news_store.py, без повторения.

Пускане (от папката на проекта):
    .venv/bin/python fetch_ec.py
"""

from news_rules import COUNTRY_NAMES, mentions_country
from news_store import add_items, load, save
from news_test_ec import FEED_URL, fetch_feed, parse_items

SOURCE = "European Commission"


def detect_country(title):
    """Първата от 15-те държави, спомената в заглавието, или "EU", ако няма такава."""
    for country in COUNTRY_NAMES:
        if mentions_country(title, country):
            return country
    return "EU"


def fetch_ec():
    """Сваля фийда и връща прессъобщенията като списък от речници за add_items()."""
    xml_bytes = fetch_feed(FEED_URL)  # при грешка fetch_feed() казва какво е станало и връща None
    if xml_bytes is None:
        return []
    items = []
    for date, title, link in parse_items(xml_bytes, None):  # None = всички новини, без ограничение
        if "/ip_" not in link:
            continue  # пропускаме изявления, речи, въпроси и отговори
        items.append({"date": date, "country": detect_country(title), "title": title, "url": link})
    return items


if __name__ == "__main__":
    items = fetch_ec()
    print(f"Във фийда: {len(items)} прессъобщения (ip_)")
    if not items:
        print("Няма какво да добавя. news.csv не е променен.")
    else:
        news = load()
        before = len(news)
        news = add_items(news, items, source=SOURCE, source_type="official", public_ok=True)
        save(news)
        print(f"Нови: {len(news) - before} | Общо в news.csv: {len(news)}\n")
        for it in items:
            print(f"  {it['date']}  [{it['country']}]  {it['title']}")
