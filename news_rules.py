"""
CEE Risk Monitor: прости правила за „червена точка“ от заглавия на новини.

Без AI: само търсене на ключови думи в заглавията.

Пускане на теста (от папката на проекта):
    .venv/bin/python news_rules.py
"""

import re
from datetime import date, datetime, timedelta

# Силни сигнали: достатъчен е 1 (по-конкретните фрази са първи)
STRONG = [
    "credit rating downgrade", "sovereign downgrade", "rating downgrade",
    "outlook negative", "negative outlook", "IMF programme", "bailout",
    "government collapse", "snap election", "no-confidence",
]

# Средни сигнали: трябват поне 2
MEDIUM = [
    "rate hike", "rate cut", "central bank decision", "inflation surges", "inflation hits",
    "budget deficit", "debt ceiling", "bond yield", "recession", "GDP contraction",
    "downgrade",
]

# Как се срещат държавите в заглавия: име, прилагателно, жители
COUNTRY_NAMES = {
    "Bulgaria":  ["Bulgaria", "Bulgarian", "Bulgarians"],
    "Romania":   ["Romania", "Romanian", "Romanians"],
    "Poland":    ["Poland", "Polish"],
    "Hungary":   ["Hungary", "Hungarian", "Hungarians"],
    "Czechia":   ["Czechia", "Czech Republic", "Czech", "Czechs"],
    "Slovakia":  ["Slovakia", "Slovak", "Slovakian", "Slovaks"],
    "Slovenia":  ["Slovenia", "Slovenian", "Slovene", "Slovenians"],
    "Croatia":   ["Croatia", "Croatian", "Croatians", "Croat", "Croats"],
    "Latvia":    ["Latvia", "Latvian", "Latvians"],
    "Lithuania": ["Lithuania", "Lithuanian", "Lithuanians"],
    "Austria":   ["Austria", "Austrian", "Austrians"],
    "Greece":    ["Greece", "Greek", "Greeks"],
    "Spain":     ["Spain", "Spanish"],
    "Italy":     ["Italy", "Italian", "Italians"],
    "Portugal":  ["Portugal", "Portuguese"],
}

WINDOW_DAYS = 7   # колко дни назад гледаме (днес + 6 дни преди това)
MIN_STRONG = 1    # колко силни заглавия стигат за червена точка
MIN_MEDIUM = 2    # колко средни заглавия стигат за червена точка


def contains(title, phrase):
    """Дали заглавието съдържа фразата като начало на дума (главни/малки букви без значение)."""
    return re.search(r"\b" + re.escape(phrase), title, re.IGNORECASE) is not None


def first_match(title, keywords):
    """Връща първата ключова дума от списъка, която е в заглавието, или None."""
    for kw in keywords:
        if contains(title, kw):
            return kw
    return None


def mentions_country(title, country):
    """Връща името, с което държавата е спомената в заглавието, или None.
    Търси цели думи и различава главни от малки букви, за да не хваща
    глагола „polish“ като Polish или „Slovak“ в „Slovakia“."""
    for name in COUNTRY_NAMES.get(country, [country]):
        if re.search(r"\b" + re.escape(name) + r"\b", title):
            return name
    return None


def check_country(headlines, country, today=None):
    """
    headlines: списък от (дата, заглавие); датата е date или datetime.
    country: име на държавата на английски, напр. "Bulgaria".
    Връща речник: red_dot (True/False) и кои заглавия са хванати като силни/средни.
    """
    today = today or date.today()
    start = today - timedelta(days=WINDOW_DAYS - 1)
    strong, medium = [], []

    for when, title in headlines:
        d = when.date() if isinstance(when, datetime) else when
        if not (start <= d <= today):
            continue  # извън последните 7 дни
        name = mentions_country(title, country)
        if not name:
            continue  # заглавието не споменава държавата
        kw = first_match(title, STRONG)
        if kw:
            strong.append((d, title, kw, name))
            continue  # едно заглавие се брои само веднъж, като най-силния си сигнал
        kw = first_match(title, MEDIUM)
        if kw:
            medium.append((d, title, kw, name))

    red = len(strong) >= MIN_STRONG or len(medium) >= MIN_MEDIUM
    return {"red_dot": red, "strong": strong, "medium": medium}


# --- Малък тест с ИЗМИСЛЕНИ заглавия (не са реални новини) ---

def run_case(label, headlines, country, expected, today):
    r = check_country(headlines, country, today)
    mark = "🔴" if r["red_dot"] else "⚪"
    ok = "OK" if r["red_dot"] == expected else "ГРЕШКА"
    print(f"{mark} {label}: червена точка = {r['red_dot']} "
          f"(силни: {len(r['strong'])}, средни: {len(r['medium'])}) [{ok}]")
    for d, title, kw, name in r["strong"]:
        print(f"     СИЛЕН  [{kw}] чрез „{name}“ {d}  {title}")
    for d, title, kw, name in r["medium"]:
        print(f"     СРЕДЕН [{kw}] чрез „{name}“ {d}  {title}")
    return r["red_dot"] == expected


if __name__ == "__main__":
    TODAY = date(2026, 12, 2)  # фиксирана дата, за да дава тестът винаги един и същ резултат

    SAMPLE = [
        (date(2026, 12, 1), "Rating agency announces credit rating downgrade for Bulgaria"),
        (date(2026, 11, 30), "Bulgaria awaits central bank decision next week"),
        (date(2026, 12, 1), "Romania budget deficit widens again"),
        (date(2026, 11, 29), "Romania bond yield climbs to new high"),
        (date(2026, 12, 2), "Poland considers rate cut as prices cool"),
        (date(2026, 11, 20), "Hungary snap election called"),              # преди 12 дни: извън прозореца
        (date(2026, 12, 1), "Snap election called, Czech analysts say"),   # "Czech" се брои за Czechia
        (date(2026, 11, 28), "Agency moves Greek debt to negative outlook"),   # нов силен сигнал
        (date(2026, 11, 30), "Slovenian government collapse feared"),         # Slovenia да, Slovakia не
        (date(2026, 12, 1), "Retailers polish forecasts ahead of rate hike"), # "polish" не е Polish
    ]

    EXPECTED = {"Bulgaria": True, "Romania": True, "Poland": False,
                "Hungary": False, "Czechia": True, "Greece": True,
                "Slovenia": True, "Slovakia": False}

    results = [run_case(c, SAMPLE, c, exp, TODAY) for c, exp in EXPECTED.items()]

    # Испания: два отделни случая, защото заедно щяха да дадат червена точка
    print()
    results.append(run_case(
        "Spain (банка)",
        [(date(2026, 12, 2), "Spanish lender shares fall after downgrade")],   # само 1 среден
        "Spain", False, TODAY))
    results.append(run_case(
        "Spain (държава)",
        [(date(2026, 12, 2), "Rating downgrade hits Spain")],                  # силен сигнал
        "Spain", True, TODAY))

    print(f"\n{sum(results)} от {len(results)} теста минаха.")
