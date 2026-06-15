"""
====================================================================
OpenCage API Client Module
--------------------------------------------------------------------
This module defines a reusable client for interacting with the
OpenCage Geocoding API.

Responsibilities:
    • Authenticate API requests
    • Send HTTP requests for city-level geocoding
    • Handle HTTP errors safely
    • Apply rate-limit throttling
    • Return latitude and longitude coordinates

Design Principle:
    This module isolates external API logic from Spark processing,
    following separation of concerns and modular programming.
====================================================================
"""

# ---------------------------------------------------------------
# Import Required Libraries
# ---------------------------------------------------------------
import time
import requests


class OpenCageClient:
    """
    Class: OpenCageClient

    Description:
        A lightweight wrapper around the OpenCage Geocoding API
        to retrieve geographic coordinates (latitude & longitude)
        for a given city and country.

    Attributes:
        api_key (str)        : API authentication key
        pause (float)        : Delay between API calls (rate control)
        base_url (str)       : OpenCage API endpoint URL
    """

    def __init__(self, api_key: str, pause_seconds: float = 1.2):
        # Validate API key
        if not api_key:
            raise ValueError("OPENCAGE_API_KEY is missing")

        self.api_key = api_key
        self.pause = pause_seconds

        # OpenCage API endpoint
        self.base_url = "https://api.opencagedata.com/geocode/v1/json"

    def geocode_city(self, city: str, country: str):
        # Construct search query
        query = f"{city}, {country}"

        # API request parameters
        params = {
            "q": query,
            "key": self.api_key,
            "limit": 1,            # Retrieve only top result
            "no_annotations": 1,   # Reduce response size
        }

        # -------------------------------------------------------
        # Step 1: Send HTTP GET request
        # -------------------------------------------------------
        resp = requests.get(self.base_url, params=params, timeout=20)

        # Raise exception for HTTP errors (4xx, 5xx)
        resp.raise_for_status()

        # Parse JSON response
        data = resp.json()

        # -------------------------------------------------------
        # Step 2: Apply Rate Limiting Pause
        # -------------------------------------------------------
        # Prevents exceeding OpenCage API request limits
        time.sleep(self.pause)

        # -------------------------------------------------------
        # Step 3: Extract Coordinates
        # -------------------------------------------------------
        if data["results"]:
            g = data["results"][0]["geometry"]
            return g["lat"], g["lng"]

        # Return None if no valid result found
        return None, None