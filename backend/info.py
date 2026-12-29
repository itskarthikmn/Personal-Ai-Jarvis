"""Time, date and weather answers."""
import re
from datetime import datetime

import requests

TIME = re.compile(r"^(?:what(?:'s|s| is)?\s+(?:the\s+)?(?:current\s+)?time(?:\s+is\s+it)?|tell me the time|(?:current\s+)?time)(?:\s+(?:right\s+)?now)?\W*$", re.IGNORECASE)
DATE = re.compile(r"^(?:what(?:'s|s| is)?\s+(?:the\s+)?(?:today'?s\s+)?(?:date|day)(?:\s+is\s+(?:it|today))?|tell me the date|today'?s date|date)(?:\s+today)?\W*$", re.IGNORECASE)
WEATHER = re.compile(r"\bweather\b|\btemperature\s+(?:in|today|tomorrow|outside|now)\b|\bis it going to rain\b|\bwill it rain\b", re.IGNORECASE)
CITY = re.compile(r"\b(?:in|at|for)\s+(?!the\b)([^\W\d_][\w .'-]*?)(?:\s+(?:today|tomorrow|now|right now))?\W*$", re.IGNORECASE)

# the weather service knows these cities by their current names
RENAMED = {"bangalore": "Bengaluru", "mysore": "Mysuru", "mangalore": "Mangaluru", "belgaum": "Belagavi",
           "gulbarga": "Kalaburagi", "bellary": "Ballari", "shimoga": "Shivamogga", "tumkur": "Tumakuru",
           "bijapur": "Vijayapura", "hospet": "Hosapete", "chikmagalur": "Chikkamagaluru",
           "bombay": "Mumbai", "calcutta": "Kolkata", "madras": "Chennai", "poona": "Pune",
           "trivandrum": "Thiruvananthapuram", "cochin": "Kochi", "calicut": "Kozhikode",
           "pondicherry": "Puducherry", "baroda": "Vadodara", "gurgaon": "Gurugram", "allahabad": "Prayagraj",
           "vizag": "Visakhapatnam", "banaras": "Varanasi", "benares": "Varanasi"}

CODES = {0: "clear sky", 1: "mostly clear", 2: "partly cloudy", 3: "cloudy", 45: "fog", 48: "fog",
         51: "light drizzle", 53: "drizzle", 55: "heavy drizzle", 56: "freezing drizzle", 57: "freezing drizzle",
         61: "light rain", 63: "rain", 65: "heavy rain", 66: "freezing rain", 67: "freezing rain",
         71: "light snow", 73: "snow", 75: "heavy snow", 77: "snow", 80: "light showers", 81: "showers",
         82: "heavy showers", 85: "snow showers", 86: "snow showers", 95: "thunderstorms",
         96: "thunderstorms with hail", 99: "thunderstorms with hail"}


def tell_time(now=None):
    return "It is " + (now or datetime.now()).strftime("%I:%M %p").lstrip("0")


def tell_date(now=None):
    now = now or datetime.now()
    return f"Today is {now.strftime('%A')}, {now.day} {now.strftime('%B %Y')}"


def weather_city(query):
    match = CITY.search(query)
    return match.group(1).strip() if match else ""


def weather(city, tomorrow=False):
    """Weather from open-meteo.com, which needs no key. Only the city is sent."""
    try:
        found = requests.get("https://geocoding-api.open-meteo.com/v1/search",
                             params={"name": RENAMED.get(city.lower(), city), "count": 10}, timeout=10)
        found.raise_for_status()
        places = found.json().get("results")
        if not places:
            return f"I could not find a place called {city}"
        # prefer the biggest town over an airport or road with a similar name
        place = max(places, key=lambda p: p.get("population") or 0)
        answer = requests.get("https://api.open-meteo.com/v1/forecast", timeout=10, params={
            "latitude": place["latitude"], "longitude": place["longitude"], "timezone": "auto", "forecast_days": 2,
            "current": "temperature_2m,weather_code",
            "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max"})
        answer.raise_for_status()
        data = answer.json()
    except requests.RequestException as e:
        print(f"Weather error: {e}")
        return "I could not get the weather. Please check your internet connection"

    # say the state or country too, so a wrong match is easy to notice
    where = place["name"]
    region = place.get("admin1") or place.get("country")
    if region and region != where:
        where += ", " + region

    day = 1 if tomorrow else 0
    daily = data["daily"]
    high, low = round(daily["temperature_2m_max"][day]), round(daily["temperature_2m_min"][day])
    rain = daily["precipitation_probability_max"][day]
    rain = f", with a {rain} percent chance of rain" if rain is not None else ""
    if tomorrow:
        sky = CODES.get(daily["weather_code"][day], "mixed weather")
        return f"Tomorrow in {where}: {sky}, {low} to {high} degrees{rain}"
    now = data["current"]
    sky = CODES.get(now["weather_code"], "mixed weather")
    return f"In {where}, it is {round(now['temperature_2m'])} degrees with {sky}. Today is {low} to {high} degrees{rain}"
