"""
CEE Risk Monitor: уеб приложение с карта на риска.

Пускане (от папката на проекта):
    .venv/bin/streamlit run app.py
"""

from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

DATA_FILE = Path(__file__).parent / "cee_risk_data.csv"

# --- Цветове (приглушени, за тъмен фон) ---
BG = "#0b1220"
CARD = "#141d30"
LAND = "#1c2638"
MUTED = "#8b96ab"
LOW, MID, HIGH = "#6fbf9f", "#e9c77b", "#e58f7b"  # нисък, среден, висок риск
RISK_SCALE = [[0.0, LOW], [0.5, MID], [1.0, HIGH]]

NAMES_BG = {
    "BGR": "България", "ROU": "Румъния", "POL": "Полша", "HUN": "Унгария",
    "CZE": "Чехия", "HRV": "Хърватия", "SVK": "Словакия", "SVN": "Словения",
    "GRC": "Гърция", "LTU": "Литва", "LVA": "Латвия", "ITA": "Италия",
    "ESP": "Испания", "PRT": "Португалия", "AUT": "Австрия",
}

# Петте показателя: колона, мерна единица, дали по-високо = по-рисково, обяснение
INDICATORS = [
    ("Инфлация", "%", True,
     "Колко бързо растат цените. Висока инфлация обезценява парите и кара "
     "инвеститорите да искат по-висока лихва."),
    ("Растеж", "%", False,
     "Колко бързо расте икономиката (реален БВП). По-бърз растеж прави дълга "
     "по-лесен за обслужване."),
    ("Текуща сметка", "% от БВП", False,
     "Разликата между парите, които страната получава от чужбина, и тези, които "
     "харчи там. Голям минус означава зависимост от чужд капитал."),
    ("Дълг", "% от БВП", True,
     "Колко дължи държавата спрямо цялата си годишна икономика. По-висок дълг "
     "означава по-голяма тежест и по-голям риск."),
    ("Бюджетен баланс", "% от БВП", False,
     "Приходи минус разходи на държавата. Минус означава дефицит, който се "
     "покрива с нов дълг."),
]


# --- Данни ---

@st.cache_data
def load_data():
    df = pd.read_csv(DATA_FILE).set_index("iso")
    df["bg"] = [NAMES_BG.get(iso, name) for iso, name in zip(df.index, df["name"])]
    # Същото мащабиране 0-1 като в индекса (1 = най-рисковата държава)
    for col, _, riskier_up, _ in INDICATORS:
        s = df[col]
        x = (s - s.min()) / (s.max() - s.min())
        df[f"{col}_risk"] = x if riskier_up else 1 - x
    df["Място"] = df["Индекс"].rank(ascending=False).astype(int)
    # Модел 2 (индекс + еврозона): очаквана доходност
    X = np.column_stack([np.ones(len(df)), df["Индекс"], df["Еврозона"]])
    coef, *_ = np.linalg.lstsq(X, df["Доходност"], rcond=None)
    df["Очаквана доходност"] = X @ coef
    return df


def risk_level(x):
    """x е от 0 до 1. Връща текст и цвят."""
    if x < 1 / 3:
        return "нисък риск", LOW
    if x < 2 / 3:
        return "среден риск", MID
    return "висок риск", HIGH


# --- Карта ---

def make_map(df, selected):
    hover = (
        "<b>%{customdata[0]}</b><br>"
        "Индекс на риска: %{z:.1f} / 100<br>"
        "Доходност 10Y: %{customdata[1]:.2f}%"
        "<extra></extra>"
    )
    fig = go.Figure(go.Choropleth(
        locations=df.index,
        z=df["Индекс"],
        zmin=0, zmax=100,
        colorscale=RISK_SCALE,
        customdata=np.column_stack([df["bg"], df["Доходност"]]),
        hovertemplate=hover,
        marker_line_color=BG, marker_line_width=0.8,
        unselected=dict(marker=dict(opacity=1)),
        colorbar=dict(
            title=dict(text="Риск", font=dict(color=MUTED)),
            tickvals=[0, 50, 100], ticktext=["0 нисък", "50", "100 висок"],
            tickfont=dict(color=MUTED), outlinewidth=0, thickness=12, len=0.6,
            x=0.98,
        ),
    ))
    # Светъл контур около избраната държава
    fig.add_trace(go.Choropleth(
        locations=[selected], z=[0],
        colorscale=[[0, "rgba(0,0,0,0)"], [1, "rgba(0,0,0,0)"]],
        showscale=False,
        marker_line_color="#f2f5fa", marker_line_width=2.5,
        customdata=[[df.loc[selected, "bg"], df.loc[selected, "Доходност"]]],
        hovertemplate=hover.replace("%{z:.1f}", f"{df.loc[selected, 'Индекс']:.1f}"),
        unselected=dict(marker=dict(opacity=1)),
    ))
    fig.update_geos(
        scope="europe",
        projection_type="conic conformal",
        lataxis_range=[34, 60], lonaxis_range=[-12, 34],
        bgcolor=BG,
        showland=True, landcolor=LAND,
        showcountries=True, countrycolor=BG,
        showocean=True, oceancolor=BG,
        showlakes=False, showcoastlines=False, showframe=False,
    )
    fig.update_layout(
        paper_bgcolor=BG, plot_bgcolor=BG,
        margin=dict(l=0, r=0, t=0, b=0), height=560,
        hoverlabel=dict(bgcolor=CARD, bordercolor="#2a3550", font=dict(color="#e6eaf2")),
        dragmode=False,
    )
    return fig


def on_map_click():
    """Когато потребителят кликне върху държава, я избираме и в списъка."""
    points = st.session_state.get("map", {}).get("selection", {}).get("points", [])
    order = load_data().index
    for p in points:
        iso = p.get("location")
        # резервен вариант: по номера на точката в основния слой на картата
        if iso is None and p.get("curve_number") == 0 and p.get("point_index") is not None:
            iso = order[p["point_index"]]
        if iso in NAMES_BG:
            st.session_state["country"] = iso
            break


# --- Панел вдясно ---

def card(html):
    st.markdown(
        f'<div style="background:{CARD};border:1px solid #222c42;border-radius:10px;'
        f'padding:14px 16px;margin-bottom:10px">{html}</div>',
        unsafe_allow_html=True,
    )


def bar(x, color):
    return (
        f'<div style="background:#222c42;border-radius:4px;height:6px;margin:8px 0 8px">'
        f'<div style="width:{max(x, 0.03) * 100:.0f}%;background:{color};height:6px;'
        f'border-radius:4px"></div></div>'
    )


def show_panel(df, iso):
    r = df.loc[iso]
    avg = df.mean(numeric_only=True)
    zone = "Еврозона" if r["Еврозона"] == 1 else "Извън еврозоната"
    level, color = risk_level(r["Индекс"] / 100)

    st.markdown(f"## {r['bg']}")
    st.markdown(f'<span style="color:{MUTED}">{zone} · данни за 2023–2025</span>',
                unsafe_allow_html=True)

    c1, c2 = st.columns(2)
    c1.metric("Индекс на риска", f"{r['Индекс']:.1f} / 100")
    c2.metric("Доходност 10Y", f"{r['Доходност']:.2f}%")

    gap = r["Доходност"] - r["Очаквана доходност"]
    gap_text = "по-висока" if gap > 0 else "по-ниска"
    card(
        f'<b style="color:{color}">{level.capitalize()}</b> · място {r["Място"]} от {len(df)} '
        f'(1 = най-рискова){bar(r["Индекс"] / 100, color)}'
        f'<span style="color:{MUTED};font-size:0.9em">'
        f'<b>Доходността</b> е лихвата, която държавата плаща годишно, за да заеме пари за '
        f'10 години. Според модела (индекс + еврозона) очакваната доходност е '
        f'{r["Очаквана доходност"]:.2f}%, а реалната е с {abs(gap):.2f} п.п. {gap_text}.</span>'
    )

    st.markdown("#### Петте показателя")
    for col, unit, _, text in INDICATORS:
        x = r[f"{col}_risk"]
        lvl, clr = risk_level(x)
        card(
            f'<div style="display:flex;justify-content:space-between;align-items:baseline">'
            f'<b>{col}</b><span style="font-size:1.15em">{r[col]:.1f} {unit}</span></div>'
            f'{bar(x, clr)}'
            f'<span style="color:{clr};font-size:0.85em">{lvl}</span>'
            f'<span style="color:{MUTED};font-size:0.85em"> · средно за групата: '
            f'{avg[col]:.1f} {unit}</span><br>'
            f'<span style="color:{MUTED};font-size:0.88em">{text}</span>'
        )


# --- Страница ---

st.set_page_config(page_title="CEE Risk Monitor", page_icon="🗺️", layout="wide")
df = load_data()

if "country" not in st.session_state:
    st.session_state["country"] = "BGR"

st.markdown("# CEE Risk Monitor")
st.markdown(
    f'<span style="color:{MUTED}">Индекс на макроикономическия риск за 15 европейски '
    f'държави, сравнен с доходността на 10-годишните им облигации.</span>',
    unsafe_allow_html=True,
)

left, right = st.columns([3, 2], gap="large")

with left:
    st.plotly_chart(
        make_map(df, st.session_state["country"]),
        key="map", on_select=on_map_click, selection_mode="points",
        config={"displayModeBar": False, "scrollZoom": False},
        width="stretch",
    )
    order = df.sort_values("bg").index.tolist()
    st.selectbox(
        "Избери държава (или кликни върху нея на картата)",
        options=order, format_func=lambda i: NAMES_BG.get(i, i), key="country",
    )
    st.markdown(
        f'<div style="color:{MUTED};font-size:0.85em;margin-top:6px">'
        f'<b>Бележка:</b> индексът е <b>относителен</b>: 0 е най-ниският, а 100 най-високият '
        f'риск <i>сред тези 15 държави</i>, а не абсолютна оценка. Сивите държави не са '
        f'включени и нямат данни.<br>'
        f'Макроданни: средно 2023–2024 (World Bank, IMF). Доходности: средно 2025 (Eurostat). '
        f'Пет показателя с равни тегла.</div>',
        unsafe_allow_html=True,
    )

with right:
    show_panel(df, st.session_state["country"])
