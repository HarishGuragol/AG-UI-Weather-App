import random

# -------------------------
# Fake Coordinates Service
# -------------------------
def get_coordinates(city: str):
    """
    Simulates a geocoding API.
    """
    return {
        "city": city,
        "lat": 12.9716,
        "lon": 77.5946
    }


# -------------------------
# Fake Current Weather API
# -------------------------
def get_current_weather(lat: float, lon: float):
    """
    Simulates a current weather API.
    """
    return {
        "temperature": random.randint(24, 35),   # °C
        "humidity": random.randint(50, 85),       # %
        "condition": random.choice(
            ["Clear", "Cloudy", "Rain", "Thunderstorm"]
        )
    }


# -------------------------
# Fake Forecast API
# -------------------------
def get_forecast(lat: float, lon: float):
    """
    Simulates a 2-day weather forecast.
    """
    return [
        {
            "day": "Today",
            "rain": random.choice([True, False]),
            "max_temp": random.randint(26, 36)
        },
        {
            "day": "Tomorrow",
            "rain": random.choice([True, False]),
            "max_temp": random.randint(26, 36)
        }
    ]