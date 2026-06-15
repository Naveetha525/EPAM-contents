import pandas as pd
import requests
import time
import glob
from config.config import OPENCAGE_API_KEY

# ---------------- PATHS ----------------
HOTEL_DATA_PATH = "m06sparkbasics/hotels/"
OUTPUT_PATH = "m06sparkbasics/hotels_filled/"

# ---------------- LOAD ALL PART FILES ----------------
all_files = glob.glob(HOTEL_DATA_PATH + "part-*")

df_list = []
for file in all_files:
    df_list.append(pd.read_csv(file))

df = pd.concat(df_list, ignore_index=True)

print("Total records:", len(df))

# ---------------- OPENCAGE FUNCTION ----------------
def get_lat_long(city):
    url = "https://api.opencagedata.com/geocode/v1/json"
    params = {
        "q": city,
        "key": OPENCAGE_API_KEY,
        "limit": 1
    }

    response = requests.get(url, params=params)

    if response.status_code == 200:
        data = response.json()
        if data["results"]:
            lat = data["results"][0]["geometry"]["lat"]
            lng = data["results"][0]["geometry"]["lng"]
            return lat, lng

    return None, None

# ---------------- FILL NULL VALUES ----------------
for index, row in df.iterrows():
    if pd.isna(row["latitude"]) or pd.isna(row["longitude"]):
        city = row["city"]
        print(f"Fetching coordinates for {city}")

        lat, lng = get_lat_long(city)

        if lat and lng:
            df.at[index, "latitude"] = lat
            df.at[index, "longitude"] = lng

        time.sleep(1)  # avoid rate limit

# ---------------- SAVE OUTPUT ----------------
import os
os.makedirs(OUTPUT_PATH, exist_ok=True)

df.to_csv(OUTPUT_PATH + "hotels_with_lat_long.csv", index=False)

print("✅ Missing latitude & longitude filled successfully")
