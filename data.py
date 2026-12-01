"""
CEE Risk Monitor: сваля данните и изчислява индекса на риска.

Пускане (от папката на проекта):
    .venv/bin/python data.py

Резултат: обновява файла cee_risk_data.csv в същата папка.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import requests
import statsmodels.api as sm

# Къде да запишем резултата: до самия скрипт
OUT_FILE = Path(__file__).parent / "cee_risk_data.csv"

# Периоди: макроданни средно 2023-2024, доходности средно 2025
WB_YEARS = "2023:2024"
DEBT_YEARS = [2024]
BUDGET_YEARS = [2023, 2024]
YIELD_FROM, YIELD_TO = "2025-01", "2025-12"

# --- 1. Държави: код Eurostat, код ISO, име, дали е в еврозоната през 2025 ---
# България е 0, защото влиза в еврозоната от 1 януари 2026 г.
COUNTRIES = pd.DataFrame([
    ("BG", "BGR", "Bulgaria", 0), ("RO", "ROU", "Romania", 0), ("PL", "POL", "Poland", 0),
    ("HU", "HUN", "Hungary", 0),  ("CZ", "CZE", "Czechia", 0), ("HR", "HRV", "Croatia", 1),
    ("SK", "SVK", "Slovakia", 1), ("SI", "SVN", "Slovenia", 1), ("EL", "GRC", "Greece", 1),
    ("LT", "LTU", "Lithuania", 1), ("LV", "LVA", "Latvia", 1), ("IT", "ITA", "Italy", 1),
    ("ES", "ESP", "Spain", 1),    ("PT", "PRT", "Portugal", 1), ("AT", "AUT", "Austria", 1),
], columns=["eu", "iso", "name", "euro"]).set_index("name")


# --- 2. Функции за сваляне на данни ---

def world_bank(indicator):
    """Показател от World Bank, средно за WB_YEARS, по ISO код."""
    url = f"https://api.worldbank.org/v2/country/{';'.join(COUNTRIES['iso'])}/indicator/{indicator}"
    r = requests.get(url, params={"format": "json", "per_page": 2000, "date": WB_YEARS}, timeout=60)
    r.raise_for_status()
    rows = r.json()[1] or []
    df = pd.DataFrame([(x["countryiso3code"], x["value"]) for x in rows], columns=["iso", "v"]).dropna()
    return df.groupby("iso")["v"].mean()


def imf(indicator, years):
    """Показател от IMF, средно за дадените години, по ISO код."""
    out = {}
    for iso in COUNTRIES["iso"]:
        try:
            url = f"https://www.imf.org/external/datamapper/api/v1/{indicator}/{iso}"
            series = requests.get(url, timeout=30).json()["values"][indicator][iso]
            values = [series[str(y)] for y in years if series.get(str(y)) is not None]
            out[iso] = float(np.mean(values)) if values else np.nan
        except Exception:
            out[iso] = np.nan
    return pd.Series(out)


def eurostat_yields():
    """Средна доходност на 10-годишни облигации (Eurostat), по код Eurostat."""
    params = [("format", "JSON"), ("lang", "EN"), ("int_rt", "MCBY"),
              ("sinceTimePeriod", YIELD_FROM), ("untilTimePeriod", YIELD_TO)]
    params += [("geo", c) for c in COUNTRIES["eu"]]
    url = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/irt_lt_mcby_m"
    js = requests.get(url, params=params, timeout=60).json()

    # Eurostat връща стойностите като един дълъг списък; тук намираме коя е за коя държава
    ids, sizes = js["id"], js["size"]
    strides = [int(np.prod(sizes[i + 1:])) if i + 1 < len(sizes) else 1 for i in range(len(sizes))]
    gi, ti = ids.index("geo"), ids.index("time")
    geo_pos = js["dimension"]["geo"]["category"]["index"]
    time_pos = js["dimension"]["time"]["category"]["index"]
    vals = js["value"]
    if isinstance(vals, list):
        vals = {str(i): v for i, v in enumerate(vals)}

    rows = []
    for g, gp in geo_pos.items():
        for t, tp in time_pos.items():
            v = vals.get(str(gp * strides[gi] + tp * strides[ti]))
            if v is not None:
                rows.append((g, v))
    return pd.DataFrame(rows, columns=["eu", "y"]).groupby("eu")["y"].mean()


# --- 3. Индекс на риска (5 показателя, равни тегла) ---

def scale(s, higher_is_riskier=True):
    """Превръща показател в число от 0 до 1, където 1 = най-рисковата държава."""
    x = (s - s.min()) / (s.max() - s.min())
    return x if higher_is_riskier else 1 - x


def build_table():
    print("Свалям данни от World Bank, IMF и Eurostat...")
    d = pd.DataFrame(index=COUNTRIES.index)
    d["Инфлация"] = COUNTRIES["iso"].map(world_bank("FP.CPI.TOTL.ZG"))
    d["Растеж"] = COUNTRIES["iso"].map(world_bank("NY.GDP.MKTP.KD.ZG"))
    d["Текуща сметка"] = COUNTRIES["iso"].map(world_bank("BN.CAB.XOKA.GD.ZS"))
    d["Дълг"] = COUNTRIES["iso"].map(imf("GGXWDG_NGDP", DEBT_YEARS))
    d["Бюджетен баланс"] = COUNTRIES["iso"].map(imf("GGXCNL_NGDP", BUDGET_YEARS))
    d["Доходност"] = COUNTRIES["eu"].map(eurostat_yields())
    d["Еврозона"] = COUNTRIES["euro"]

    missing = d[d.isna().any(axis=1)]
    if not missing.empty:
        print("ВНИМАНИЕ: липсват данни, тези държави се пропускат:", ", ".join(missing.index))
        d = d.dropna()

    parts = pd.DataFrame({
        "Инфлация": scale(d["Инфлация"], True),
        "Растеж": scale(d["Растеж"], False),
        "Текуща сметка": scale(d["Текуща сметка"], False),
        "Дълг": scale(d["Дълг"], True),
        "Бюджетен баланс": scale(d["Бюджетен баланс"], False),
    })
    d["Индекс"] = parts.mean(axis=1) * 100

    # ISO кодът ще трябва на картата (стъпка 3)
    d["iso"] = COUNTRIES["iso"]
    return d.round(3)


# --- 4. Проверка: регресиите от анализа ---

def check_regressions(d):
    m1 = sm.OLS(d["Доходност"], sm.add_constant(d[["Индекс"]])).fit()
    m2 = sm.OLS(d["Доходност"], sm.add_constant(d[["Индекс", "Еврозона"]])).fit()
    print(f"Модел 1 (само индекс):       R² = {m1.rsquared:.2f}")
    print(f"Модел 2 (индекс + еврозона): R² = {m2.rsquared:.2f}, "
          f"ефект на еврозоната = {m2.params['Еврозона']:.2f} п.п.")


if __name__ == "__main__":
    table = build_table()
    table.to_csv(OUT_FILE, index_label="name")
    print(f"Записах {len(table)} държави в {OUT_FILE.name}\n")
    print(table[["Индекс", "Доходност", "Еврозона"]].sort_values("Индекс", ascending=False).round(1))
    print()
    check_regressions(table)
