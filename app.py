import streamlit as st
import pandas as pd
import os
import plotly.express as px
from utils import get_weather_cached

# -----------------------------
# Page Config
# -----------------------------
st.set_page_config(page_title="City Weather & AQI Monitor", layout="wide")

st.markdown("""
<style>

/* ===== APP BACKGROUND ===== */
.stApp {
    background: #020617;
}

/* Force white text everywhere */
html, body, [class*="css"] {
    color: #f8fafc !important;
}

/* ===== HEADER ===== */
h1, h2, h3, h4, h5, h6, p, span, label {
    color: #f8fafc !important;
}

/* ===== CARDS ===== */
.card {
    background: #020617;
    color: #f8fafc;
    border-radius: 16px;
    padding: 18px;
    margin-bottom: 16px;
    border: 1px solid #1e293b;
    box-shadow: 0 10px 30px rgba(0,0,0,0.7);
}

/* ===== AQI COLORS ===== */
.aqi-good {color:#22c55e; font-weight:700;}
.aqi-fair {color:#a3e635; font-weight:700;}
.aqi-moderate {color:#facc15; font-weight:700;}
.aqi-poor {color:#f87171; font-weight:700;}
.aqi-verypoor {color:#ef4444; font-weight:800;}

/* ===== INPUT BOX ===== */
div.stTextInput > div > div > input {
    background-color: #020617 !important;
    color: #f8fafc !important;
    border: 1px solid #334155 !important;
    border-radius: 10px !important;
    padding: 12px 14px !important;
    font-size: 16px !important;
}

div.stTextInput > div > div > input::placeholder {
    color: #94a3b8 !important;
}

div.stTextInput > label {
    color: #e5e7eb !important;
}

/* ===== BUTTON ===== */
div.stButton > button {
    background: linear-gradient(135deg, #2563eb, #1d4ed8) !important;
    color: white !important;
    border-radius: 10px !important;
    padding: 12px 26px !important;
    border: none !important;
    font-weight: 600 !important;
}

div.stButton > button:hover {
    background: linear-gradient(135deg, #1d4ed8, #1e40af) !important;
}

/* ===== SIDEBAR ===== */
section[data-testid="stSidebar"] {
    background-color: #020617 !important;
    border-right: 1px solid #1e293b;
}

/* ===== CHART CONTAINERS ===== */
.element-container {
    background: #020617 !important;
}

</style>
""", unsafe_allow_html=True)



# -----------------------------
# AQI Helpers
# -----------------------------
def aqi_info(aqi):
    if aqi == 1:
        return "Good", "Air quality is satisfactory", "aqi-good"
    elif aqi == 2:
        return "Fair", "Acceptable air quality", "aqi-fair"
    elif aqi == 3:
        return "Moderate", "Sensitive groups take care", "aqi-moderate"
    elif aqi == 4:
        return "Poor", "Limit outdoor activity", "aqi-poor"
    else:
        return "Very Poor", "Health alert for all", "aqi-verypoor"

# -----------------------------
# Sidebar Controls
# -----------------------------
st.sidebar.header("Dashboard Controls")
auto_refresh = st.sidebar.checkbox("Auto refresh every 10 min", value=False)
date_range = st.sidebar.date_input("Filter history by date", [])

if auto_refresh:
    st.experimental_rerun()

# -----------------------------
# Header
# -----------------------------
st.markdown("## 🌍 City Weather & AQI Monitor")
st.caption("Real-time environmental analytics dashboard")

# -----------------------------
# Search Section
# -----------------------------
with st.container():
    st.markdown("**Enter city names (comma-separated):**")
    c1, c2 = st.columns([4,1])
    with c1:
        cities_input = st.text_input("", placeholder="Delhi, Mumbai, London, Tokyo")
    with c2:
        search = st.button("Search")

# -----------------------------
# Fetch Data
# -----------------------------
city_data = {}
if search and cities_input:
    cities = [c.strip().title() for c in cities_input.split(",") if c.strip()]
    for city in cities:
        result = get_weather_cached(city)
        if result is None:
            st.warning(f"{city}: API error or city not found.")
        else:
            weather, aqi = result
            city_data[city] = {"weather": weather, "aqi": aqi}

# -----------------------------
# KPI Cards
# -----------------------------
if city_data:
    st.markdown("### Current Conditions")
    cols = st.columns(3)
    i = 0
    for city, data in city_data.items():
        with cols[i % 3]:
            weather = data["weather"]
            aqi = data["aqi"]
            label, msg, css = aqi_info(aqi)
            st.markdown(f"""
            <div class="card">
                <h3>{city}</h3>
                <b>Temperature:</b> {weather['temperature']} °C<br>
                <b>Feels Like:</b> {weather['feels_like']} °C<br>
                <b>Humidity:</b> {weather['humidity']}%<br>
                <b>AQI:</b> <span class="{css}">{label}</span><br>
                <small>{msg}</small>
            </div>
            """, unsafe_allow_html=True)
        i += 1

# -----------------------------
# Historical Trends
# -----------------------------
DATA_FILE = "data/history.csv"
if city_data and os.path.exists(DATA_FILE):
    df = pd.read_csv(DATA_FILE)
    df["Date"] = pd.to_datetime(df["Date"])
    if len(date_range) == 2:
        start, end = pd.to_datetime(date_range[0]), pd.to_datetime(date_range[1])
        df = df[(df["Date"] >= start) & (df["Date"] <= end)]

    st.markdown("### 📈 Historical Trends")
    for city in city_data:
        city_df = df[df["City"] == city]
        if not city_df.empty:
            st.markdown(f"**{city} Trends**")
            fig_t = px.line(city_df, x="Date", y="Temperature", markers=True)
            st.plotly_chart(fig_t, use_container_width=True)
            fig_a = px.line(city_df, x="Date", y="AQI", markers=True)
            st.plotly_chart(fig_a, use_container_width=True)

# -----------------------------
# Comparison Charts
# -----------------------------
if len(city_data) > 1:
    st.markdown("### 📊 City Comparison")
    temp_df = pd.DataFrame({city: city_data[city]["weather"]["temperature"] for city in city_data}, index=["Temperature"]).T
    aqi_df = pd.DataFrame({city: city_data[city]["aqi"] for city in city_data}, index=["AQI"]).T

    st.plotly_chart(px.bar(temp_df, y="Temperature", title="Temperature Comparison"), use_container_width=True)
    st.plotly_chart(px.bar(aqi_df, y="AQI", title="AQI Comparison"), use_container_width=True)
    st.plotly_chart(px.pie(aqi_df, values="AQI", names=aqi_df.index, title="AQI Distribution"), use_container_width=True)

