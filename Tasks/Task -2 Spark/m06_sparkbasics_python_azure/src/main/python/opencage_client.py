import os
import requests
import time

# OPENCAGE_API_KEY = os.getenv("OPENCAGE_API_KEY")
OPENCAGE_API_KEY = "57697e43731d4d9091472f617034f85c"

def get_lat_long(city, country):
    """
    Calls OpenCage Geocoding API and returns (lat, lng)
    """
    if not OPENCAGE_API_KEY:
        return None, None

    if not city or not country:
        return None, None

    url = "https://api.opencagedata.com/geocode/v1/json"
    params = {
        "q": f"{city}, {country}",
        "key": OPENCAGE_API_KEY,
        "limit": 1
    }

    try:
        response = requests.get(url, params=params, timeout=10)
        data = response.json()

        if data.get("results"):
            geometry = data["results"][0]["geometry"]
            return geometry.get("lat"), geometry.get("lng")

    except Exception:
        pass

    time.sleep(1)  # Respect API rate limits
    return None, None
