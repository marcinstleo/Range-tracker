#!/usr/bin/env python3
"""
Daily Range Tracker – multi-instrument dashboard
Optimized for large screens (Galaxy Fold unfolded, tablets, desktop)
"""

import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings("ignore")

# ─────────────────────────────────────────────
# Page config
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="Daily Range Tracker",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

INSTRUMENTS = {
    "Gold (GC=F)":       "GC=F",
    "Silver (SI=F)":     "SI=F",
    "S&P 500 (^GSPC)":   "^GSPC",
    "Bitcoin (BTC-USD)": "BTC-USD",
    "GBP/USD":           "GBPUSD=X",
    "USD/JPY":           "USDJPY=X",
}

DEFAULT_THREE = ["Gold (GC=F)", "Bitcoin (BTC-USD)", "S&P 500 (^GSPC)"]

# ─────────────────────────────────────────────
# CSS – large screen + Fold friendly
# ─────────────────────────────────────────────
st.markdown("""
<style>
    .block-container {
        padding-top: 1rem;
        padding-bottom: 1.5rem;
        max-width: 1400px;
    }
    h1 {
        font-size: 1.7rem !important;
        margin-bottom: 0.15rem !important;
    }
    .subtitle {
        color: #999;
        font-size: 0.9rem;
        margin-bottom: 1rem;
    }
    /* Instrument card */
    .inst-card {
        background: linear-gradient(160deg, #1a1a22 0%, #121218 100%);
        border: 1px solid #2e2e3a;
        border-radius: 14px;
        padding: 16px 18px;
        height: 100%;
        min-height: 210px;
    }
    .inst-title {
        font-size: 1.05rem;
        font-weight: 700;
        color: #e8e8e8;
        margin-bottom: 2px;
    }
    .inst-ticker {
        font-size: 0.72rem;
        color: #888;
        margin-bottom: 12px;
    }
    .inst-close {
        font-size: 1.55rem;
        font-weight: 700;
        color: #D4AF37;
        letter-spacing: -0.02em;
        margin-bottom: 2px;
    }
    .inst-change {
        font-size: 0.85rem;
        margin-bottom: 14px;
    }
    .pos { color: #2ecc71; }
    .neg { color: #e74c3c; }
    .row-label {
        font-size: 0.72rem;
        color: #888;
        margin-bottom: 1px;
    }
    .row-value {
        font-size: 0.95rem;
        font-weight: 600;
        color: #ddd;
    }
    .range-bar-bg {
        background: #2a2a35;
        border-radius: 4px;
        height: 8px;
        margin-top: 6px;
        overflow: hidden;
    }
    .range-bar-fill {
        height: 100%;
        background: linear-gradient(90deg, #b8962e, #D4AF37);
        border-radius: 4px;
    }
    /* Metrics */
    [data-testid="stMetricValue"] { font-size: 1.1rem !important; }
    [data-testid="stMetricLabel"] { font-size: 0.75rem !important; }
    .stDataFrame { font-size: 0.85rem; }
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────
@st.cache_data(ttl=300)
def fetch_data(ticker: str, days: int) -> pd.DataFrame:
    end = datetime.now()
    start = end - timedelta(days=days + 15)
    df = yf.download(ticker, start=start.strftime("%Y-%m-%d"),
                     end=end.strftime("%Y-%m-%d"), progress=False, auto_adjust=True)
    if df.empty:
        return pd.DataFrame()
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df = df.dropna(subset=["High", "Low"])
    df["Range"] = df["High"] - df["Low"]
    df = df.tail(days).copy().reset_index()
    df["Date"] = pd.to_datetime(df["Date"]).dt.strftime("%Y-%m-%d")
    return df

def format_price(value: float, ticker: str) -> str:
    if ticker == "GBPUSD=X":
        return f"{value:.5f}"
    if ticker == "USDJPY=X":
        return f"{value:.3f}"
    if ticker == "BTC-USD":
        return f"${value:,.0f}"
    if ticker == "^GSPC":
        return f"{value:,.2f}"
    return f"${value:,.2f}"

def format_range(value: float, ticker: str) -> str:
    if ticker == "GBPUSD=X":
        return f"{value:.5f}"
    if ticker == "USDJPY=X":
        return f"{value:.3f}"
    if ticker == "BTC-USD":
        return f"${value:,.0f}"
    return f"${value:,.2f}"

def make_card_html(name: str, ticker: str, latest: pd.Series, prev_close: float, max_range: float) -> str:
    close = float(latest["Close"])
    high = float(latest["High"])
    low = float(latest["Low"])
    rng = float(latest["Range"])
    change = close - prev_close
    change_pct = (change / prev_close * 100) if prev_close else 0
    change_class = "pos" if change >= 0 else "neg"
    sign = "+" if change >= 0 else ""

    # Format change text
    if ticker in ("GBPUSD=X", "USDJPY=X"):
        change_str = f"{change:+.5f}"
    elif ticker == "BTC-USD":
        change_str = f"{sign}${abs(change):,.0f}"
    else:
        change_str = f"{sign}${abs(change):,.2f}"

    pct = min(100.0, (rng / max_range * 100)) if max_range > 0 else 0

    title = name.split(" (")[0]
    return f"""
    <div class="inst-card">
        <div class="inst-title">{title}</div>
        <div class="inst-ticker">{ticker}</div>
        <div class="inst-close">{format_price(close, ticker)}</div>
        <div class="inst-change {change_class}">{change_str} ({sign}{change_pct:.2f}%)</div>
        
        <div style="display:flex; justify-content:space-between; margin-bottom:8px;">
            <div>
                <div class="row-label">High</div>
                <div class="row-value">{format_price(high, ticker)}</div>
            </div>
            <div style="text-align:right;">
                <div class="row-label">Low</div>
                <div class="row-value">{format_price(low, ticker)}</div>
            </div>
        </div>
        
        <div class="row-label">Range (High − Low)</div>
        <div class="row-value" style="color:#D4AF37;">{format_range(rng, ticker)}</div>
        <div class="range-bar-bg">
            <div class="range-bar-fill" style="width:{pct:.1f}%;"></div>
        </div>
    </div>
    """

# ─────────────────────────────────────────────
# Sidebar
# ─────────────────────────────────────────────
with st.sidebar:
    st.header("Settings")
    
    st.subheader("Multi-view (up to 3)")
    selected = st.multiselect(
        "Instruments to show",
        options=list(INSTRUMENTS.keys()),
        default=DEFAULT_THREE,
        max_selections=3
    )
    
    days = st.slider("Lookback days", 15, 60, 25)
    
    st.markdown("---")
    detail_options = selected if selected else list(INSTRUMENTS.keys())
    detail_name = st.selectbox("Detailed view for", options=detail_options, index=0)
    
    st.markdown("---")
    st.caption("Yahoo Finance · 5-min cache")
    if st.button("Refresh all data", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

# ─────────────────────────────────────────────
# Header
# ─────────────────────────────────────────────
st.title("📊 Daily Range Tracker")
st.markdown(
    '<p class="subtitle">Multi-instrument view · optimized for large screens (Galaxy Fold / tablet / desktop)</p>',
    unsafe_allow_html=True
)

if not selected:
    st.warning("Select at least one instrument in the sidebar.")
    st.stop()

# ─────────────────────────────────────────────
# Fetch data
# ─────────────────────────────────────────────
data_map = {}
with st.spinner("Loading data..."):
    for name in selected:
        t = INSTRUMENTS[name]
        df = fetch_data(t, days)
        if not df.empty:
            data_map[name] = df

if not data_map:
    st.error("Could not load any data. Try refreshing.")
    st.stop()

# Consistent bar scale across the 3 cards
max_ranges = [df["Range"].max() for df in data_map.values()]
global_max_range = max(max_ranges) if max_ranges else 1.0

# ─────────────────────────────────────────────
# 3 instrument cards in one row
# ─────────────────────────────────────────────
st.subheader("Today’s snapshot")
cols = st.columns(len(data_map))

for col, (name, df) in zip(cols, data_map.items()):
    latest = df.iloc[-1]
    prev_close = float(df.iloc[-2]["Close"]) if len(df) > 1 else float(latest["Close"])
    ticker = INSTRUMENTS[name]
    with col:
        st.markdown(
            make_card_html(name, ticker, latest, prev_close, global_max_range),
            unsafe_allow_html=True
        )

st.divider()

# ─────────────────────────────────────────────
# Detailed view
# ─────────────────────────────────────────────
if detail_name not in data_map:
    detail_name = list(data_map.keys())[0]

df = data_map[detail_name]
ticker = INSTRUMENTS[detail_name]
latest = df.iloc[-1]
prev = df.iloc[-2] if len(df) > 1 else latest
ranges = df["Range"].values.astype(float)

st.subheader(f"Detailed · {detail_name}")

m1, m2, m3, m4 = st.columns(4)
delta = float(latest["Close"]) - float(prev["Close"])
m1.metric("Close", format_price(float(latest["Close"]), ticker),
          f"{delta:+.5f}" if ticker.endswith("=X") else f"{delta:+.2f}")
m2.metric("High", format_price(float(latest["High"]), ticker))
m3.metric("Low", format_price(float(latest["Low"]), ticker))
m4.metric("Range", format_range(float(latest["Range"]), ticker))

st.markdown("##### Range percentiles")
percentiles = list(range(10, 100, 10))
perc_values = {p: float(np.percentile(ranges, p)) for p in percentiles}

pcols = st.columns(5)
for i, p in enumerate(percentiles):
    with pcols[i % 5]:
        label = f"P{p}" + (" (med)" if p == 50 else "")
        st.metric(label, format_range(perc_values[p], ticker))

st.info(
    f"Median: **{format_range(perc_values[50], ticker)}**  ·  "
    f"90th: **{format_range(perc_values[90], ticker)}** → bigger moves above this level."
)

left, right = st.columns([1.15, 1])

with left:
    st.markdown("##### Last days")
    display_df = df[["Date", "High", "Low", "Close", "Range"]].copy()
    display_df = display_df.sort_values("Date", ascending=False)
    for c in ["High", "Low", "Close"]:
        display_df[c] = display_df[c].apply(lambda x: format_price(float(x), ticker))
    display_df["Range"] = display_df["Range"].apply(lambda x: format_range(float(x), ticker))
    st.dataframe(display_df, use_container_width=True, hide_index=True, height=380)

with right:
    st.markdown("##### Daily Range chart")
    chart_df = df.set_index("Date")[["Range"]]
    st.bar_chart(chart_df, height=380)

st.markdown("##### Range stats")
s1, s2, s3, s4 = st.columns(4)
s1.metric("Min", format_range(float(ranges.min()), ticker))
s2.metric("Max", format_range(float(ranges.max()), ticker))
s3.metric("Mean", format_range(float(ranges.mean()), ticker))
s4.metric("Std Dev", format_range(float(ranges.std()), ticker))

st.caption(f"{ticker} · Yahoo Finance · {datetime.now().strftime('%Y-%m-%d %H:%M')} · cache 5 min")
