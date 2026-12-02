# CEE Risk Monitor

CEE Risk Monitor is a simple macroeconomic risk index for 15 Central, Eastern and Southern European countries. It combines five macro indicators into one relative score from 0 to 100 and compares it with each country's 10-year government bond yield. An interactive Streamlit app shows the results on a map, with a breakdown for each country.

## Data and sources

| Indicator | Source | Period |
|---|---|---|
| Inflation (CPI, %) | World Bank (`FP.CPI.TOTL.ZG`) | average 2023–2024 |
| Real GDP growth (%) | World Bank (`NY.GDP.MKTP.KD.ZG`) | average 2023–2024 |
| Current account balance (% of GDP) | World Bank (`BN.CAB.XOKA.GD.ZS`) | average 2023–2024 |
| General government gross debt (% of GDP) | IMF (`GGXWDG_NGDP`) | 2024 |
| General government net lending/borrowing (% of GDP) | IMF (`GGXCNL_NGDP`) | average 2023–2024 |
| 10-year government bond yield (%) | Eurostat (`irt_lt_mcby_m`) | average 2025 (monthly data) |

Countries: Bulgaria, Romania, Poland, Hungary, Czechia (outside the euro area in 2025) and Croatia, Slovakia, Slovenia, Greece, Lithuania, Latvia, Italy, Spain, Portugal, Austria (euro area members). Bulgaria is coded as outside the euro area because it joined on 1 January 2026, after the period covered by the yield data.

`data.py` downloads the data, builds the index and saves the result to `cee_risk_data.csv`.

## How the index is built

1. Each of the five indicators is rescaled to 0–1 with min–max scaling across the 15 countries, where 1 = the riskiest country in the group:
   - **Inflation**: higher is riskier
   - **Growth**: lower is riskier
   - **Current account**: lower (larger deficit) is riskier
   - **Debt**: higher is riskier
   - **Budget balance**: lower (larger deficit) is riskier
2. The five scores are averaged with **equal weights** (20% each) and multiplied by 100.

The index is **relative**: 0 means the lowest risk and 100 the highest risk *within this group of 15 countries*. It is not an absolute rating.

## Key results

| Country | Risk index | 10Y yield, 2025 avg (%) | Euro area |
|---|---:|---:|:---:|
| Romania | 68.5 | 6.94 | No |
| Hungary | 67.7 | about 6.9 | No |
| Slovakia | 52.0 | 3.43 | Yes |
| Italy | 51.9 | 3.59 | Yes |
| Latvia | 51.2 | 3.30 | Yes |
| Austria | 50.9 | 2.99 | Yes |
| Poland | 49.2 | 5.50 | No |
| Greece | 48.6 | 3.38 | Yes |
| Czechia | 41.6 | 4.32 | No |
| Bulgaria | 31.7 | 3.93 | No |
| Spain | 28.4 | 3.22 | Yes |
| Croatia | 26.8 | 3.01 | Yes |
| Slovenia | 25.0 | 3.11 | Yes |
| Lithuania | 24.0 | 2.88 | Yes |
| Portugal | 21.2 | 3.08 | Yes |

*Note: The "Euro area" column shows membership in 2025, the period covered by the yield data. Bulgaria adopted the euro on 1 January 2026, so it is classified as "No" in this analysis.*

Two OLS regressions of the 10-year yield (n = 15):

| Model | R² | Adj. R² | Coefficients |
|---|---:|---:|---|
| 1: yield ~ index | 0.52 | 0.48 | index 0.064 (p = 0.002) |
| 2: yield ~ index + euro area | 0.84 | 0.82 | index 0.040 (p = 0.004); euro area −1.781 (p < 0.001) |

- The risk index alone is associated with about half of the variation in yields across countries.
- Adding euro area membership raises R² to 0.84. For the same index value, euro area members paid about 1.78 percentage points less on 10-year debt.
- In Model 2, controlling for euro area membership, a 10-point higher index is associated with a yield about 0.40 pp higher (10 × 0.040). This is a statistical association across 15 countries, not evidence that a higher index causes higher yields.
- Bulgaria has the 10th highest index of 15 (31.7). Its yield (3.93%) was higher than that of euro area countries with similar or higher scores.

## Running the app

From the project folder:

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/streamlit run app.py
```

If your virtual environment is already activated, `streamlit run app.py` is enough.

To refresh the data from the sources:

```bash
.venv/bin/python data.py
```

## Limitations

- **Small sample.** With only 15 countries, the regressions are illustrative and the coefficients are imprecise.
- **Relative scale.** Min–max scaling depends on which countries are included. Adding or removing one country changes everyone's score.
- **Equal weights** are a simple assumption, not an estimate of what matters most to markets.
- **Different periods.** Macro data (2023–2024) and yields (2025) do not cover the same years, and debt uses a single year (2024).
- **Missing factors.** Credit ratings, market liquidity, political risk, inflation expectations and central bank policy are not included.
- **Correlation, not causation.** The regressions show associations only.
- **Data revisions.** Source data may be revised, so rerunning `data.py` can give slightly different numbers.

## Security note

API keys and other secrets are **never** committed to this repository. Files such as `.env`, `*.env` and `.streamlit/secrets.toml` are listed in `.gitignore`. The current data sources (World Bank, IMF, Eurostat) are public and need no API key.
