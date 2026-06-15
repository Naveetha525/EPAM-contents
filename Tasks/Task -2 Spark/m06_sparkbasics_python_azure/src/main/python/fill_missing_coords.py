"""
====================================================================
Geocoding Utility - Optimized Coordinate Filling Logic
--------------------------------------------------------------------
This module provides a helper function to fill missing latitude and
longitude values for hotel records using the OpenCage Geocoding API.

Key Optimization:
    • Deduplicates City + Country combinations
    • Ensures only ONE API call per unique location
    • Reduces API cost and improves performance

Purpose:
    • Minimize external API calls
    • Improve efficiency of enrichment pipeline
    • Support batch-safe geocoding workflow
====================================================================
"""

# ---------------------------------------------------------------
# Import Required Libraries
# ---------------------------------------------------------------
from collections import defaultdict
from geocoding import OpenCageClient


def fill_missing_lat_lon_rows(rows, api_key, sleep_seconds=1.2):

    # -----------------------------------------------------------
    # Step 1: Initialize OpenCage API Client
    # -----------------------------------------------------------
    client = OpenCageClient(api_key, sleep_seconds)

    # -----------------------------------------------------------
    # Step 2: Deduplicate City + Country Combinations
    # -----------------------------------------------------------
    # This ensures we make only ONE API call per unique city.
    # Example:
    # If 50 hotels exist in "Paris, France",
    # only 1 API call is made instead of 50 to effectively use API requests.

    city_country_map = {}

    for r in rows:
        key = (r["City"], r["Country"])
        city_country_map.setdefault(key, []).append(r["Id"])

    print(f"Unique city+country API calls needed: {len(city_country_map)}")

    # -----------------------------------------------------------
    # Step 3: Call API for Each Unique Location
    # -----------------------------------------------------------
    id_to_coords = {}

    for (city, country), ids in city_country_map.items():

        # Fetch latitude and longitude from API
        lat, lon = client.geocode_city(city, country)

        # If API fails or returns no result, skip
        if lat is None:
            continue

        # Assign returned coordinates to ALL hotels
        # belonging to that city+country
        for hid in ids:
            id_to_coords[hid] = (lat, lon)

    # -----------------------------------------------------------
    # Step 4: Return Final Mapping
    # -----------------------------------------------------------
    return id_to_coords