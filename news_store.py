"""
CEE Risk Monitor: общ формат и склад за новини от различни източници.

Всяка новина е един ред в таблица със следните колони:
    date         кога е публикувана (UTC)
    country      държава (напр. "Bulgaria") или "Euro area"
    title        заглавие
    url          линк към оригиналната новина
    source       кой я публикува (напр. "ECB")
    source_type  "official" (институция) или "media" (медия)
    public_ok    True/False: позволяват ли условията на източника публично показване

Пускане на примера (от папката на проекта):
    .venv/bin/python news_store.py

Резултат: записва news.csv в същата папка.
"""

from email.utils import parsedate_to_datetime
from pathlib import Path

import pandas as pd

NEWS_FILE = Path(__file__).parent / "news.csv"

COLUMNS = ["date", "country", "title", "url", "source", "source_type", "public_ok"]
SOURCE_TYPES = {"official", "media"}


def empty():
    """Празна таблица с правилните колони."""
    return pd.DataFrame(columns=COLUMNS)


def add_items(news, items, source, source_type, public_ok):
    """
    Добавя новини от ЕДИН източник към общата таблица и маха повторенията по url.

    news:        общата таблица досега
    items:       списък от речници с ключове date, country, title, url
    source, source_type, public_ok: еднакви за всички новини от този източник
    Връща нова таблица, подредена от най-новата към най-старата новина.
    """
    if source_type not in SOURCE_TYPES:
        raise ValueError(f"source_type трябва да е 'official' или 'media', а не {source_type!r}")

    new = pd.DataFrame(items, columns=["date", "country", "title", "url"])
    new["source"] = source
    new["source_type"] = source_type
    new["public_ok"] = bool(public_ok)
    new["date"] = pd.to_datetime(new["date"], utc=True)

    if news.empty:
        combined = new
    else:
        combined = pd.concat([news, new], ignore_index=True)
    combined = combined.drop_duplicates(subset="url", keep="first")  # първата версия остава
    return combined.sort_values("date", ascending=False).reset_index(drop=True)[COLUMNS]


def load(path=NEWS_FILE):
    """Чете новините от CSV файла. Ако файлът го няма, връща празна таблица."""
    if not Path(path).exists():
        return empty()
    news = pd.read_csv(path)
    news["date"] = pd.to_datetime(news["date"], utc=True)
    news["public_ok"] = news["public_ok"].astype(bool)
    return news[COLUMNS]


def save(news, path=NEWS_FILE):
    """Записва таблицата в CSV файл."""
    news.to_csv(path, index=False)
    print(f"Записах {len(news)} новини в {Path(path).name}")


# --- Пример: прессъобщенията на ЕЦБ от news_test.py ---

if __name__ == "__main__":
    from news_test import FEED_URL, LIMIT, fetch_feed, parse_items

    ecb = [
        {"date": parsedate_to_datetime(d), "country": "Euro area", "title": t, "url": link}
        for d, t, link in parse_items(fetch_feed(FEED_URL), LIMIT)
    ]

    news = load()
    print(f"Прочетох {len(news)} новини от {NEWS_FILE.name}")

    news = add_items(news, ecb, source="ECB", source_type="official", public_ok=True)
    print(f"След добавянето на {len(ecb)} новини от ECB: {len(news)}")

    save(news)
    print(news.to_string(index=False))
