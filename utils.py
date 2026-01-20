import requests
import pandas as pd
from datetime import datetime
import os
from time import time

# ---------------------------
# API Key
# ---------------------------
import os

API_KEY = os.getenv("OPENWEATHER_API_KEY")


# ---------------------------
# File for historical data
# ---------------------------
DATA_FILE = "data/history.csv"

# ---------------------------
# In-memory cache
# ---------------------------
CACHE = {}
CACHE_EXPIRY = 10 * 60  # 10 minutes

# ---------------------------
# Fetch current weather
# ---------------------------
def get_weather(city):
    city = city.strip().title()
    url = f"https://api.openweathermap.org/data/2.5/weather?q={city}&appid={API_KEY}&units=metric"
    try:
        response = requests.get(url, timeout=5)
        response.raise_for_status()
        data = response.json()
    except requests.exceptions.RequestException:
        return None

    return {
        "temperature": data["main"]["temp"],
        "feels_like": data["main"]["feels_like"],
        "humidity": data["main"]["humidity"],
        "lat": data["coord"]["lat"],
        "lon": data["coord"]["lon"]
    }

# ---------------------------
# Fetch AQI for given coordinates
# ---------------------------
def get_aqi(lat, lon):
    url = f"http://api.openweathermap.org/data/2.5/air_pollution?lat={lat}&lon={lon}&appid={API_KEY}"
    try:
        response = requests.get(url, timeout=5)
        response.raise_for_status()
        data = response.json()
    except requests.exceptions.RequestException:
        return None

    return data["list"][0]["main"]["aqi"]

# ---------------------------
# Save history to CSV
# ---------------------------
def save_history(city, weather, aqi_value):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    record = pd.DataFrame([{
        "City": city,
        "Date": now,
        "Temperature": weather["temperature"],
        "Feels_Like": weather["feels_like"],
        "Humidity": weather["humidity"],
        "AQI": aqi_value
    }])
    
    if os.path.exists(DATA_FILE) and os.path.getsize(DATA_FILE) > 0:
        df = pd.read_csv(DATA_FILE)
        df = pd.concat([df, record], ignore_index=True)
    else:
        df = record
    
    df.to_csv(DATA_FILE, index=False)

# ---------------------------
# Fallback functions
# ---------------------------
def get_last_known_weather(city):
    if os.path.exists(DATA_FILE) and os.path.getsize(DATA_FILE) > 0:
        df = pd.read_csv(DATA_FILE)
        df_city = df[df["City"] == city]
        if not df_city.empty:
            last_row = df_city.iloc[-1]
            return {
                "temperature": last_row["Temperature"],
                "feels_like": last_row["Feels_Like"],
                "humidity": last_row["Humidity"],
                "lat": 0,  # placeholder
                "lon": 0
            }
    return None

def get_last_known_aqi(city):
    if os.path.exists(DATA_FILE) and os.path.getsize(DATA_FILE) > 0:
        df = pd.read_csv(DATA_FILE)
        df_city = df[df["City"] == city]
        if not df_city.empty:
            return int(df_city.iloc[-1]["AQI"])
    return None

# ---------------------------
# Cached weather + AQI fetch
# ---------------------------
def get_weather_cached(city):
    city = city.strip().title()
    
    # Check cache
    if city in CACHE:
        cached_time, data = CACHE[city]
        if time() - cached_time < CACHE_EXPIRY:
            return data  # (weather, aqi_value)

    # Fetch fresh data
    weather = get_weather(city)
    aqi_value = None
    if weather:
        aqi_value = get_aqi(weather["lat"], weather["lon"])

    # Fallback if API fails
    if weather is None or aqi_value is None:
        weather = get_last_known_weather(city)
        aqi_value = get_last_known_aqi(city)
        if weather is None or aqi_value is None:
            return None  # no data available

    # Save fresh API data to CSV
    if weather and aqi_value:
        save_history(city, weather, aqi_value)

    # Save in cache
    CACHE[city] = (time(), (weather, aqi_value))

    return weather, aqi_value



