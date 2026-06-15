import os
import time
import requests
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, when, coalesce, udf
from pyspark.sql.types import StructType, StructField, DoubleType, StringType

# --------------------------
# CONFIG
# --------------------------
# Prefer reading the API key from environment
OPENCAGE_API_KEY = "dd824e3763a0485094b966d9da496dfc"
INPUT_PATH = "input-data/hotels.csv"
OUTPUT_PATH = "output-data/hotels_with_coordinates_spark"  # directory for CSV output

# --------------------------
# Spark Session
# --------------------------
spark = SparkSession.builder \
    .appName("Spark-Geocode-Only") \
    .getOrCreate()

spark.sparkContext.setLogLevel("WARN")

# --------------------------
# Read input
# --------------------------
df = spark.read.csv(INPUT_PATH, header=True, inferSchema=True)

# Ensure columns exist (adjust names as per your CSV)
required_cols = ["Address", "Latitude", "Longitude"]
for c in required_cols:
    if c not in df.columns:
        raise ValueError(f"Missing required column '{c}' in {INPUT_PATH}")

# --------------------------
# Prepare: Only geocode rows where lat or lon is null
# --------------------------
needs_geo = (col("Latitude").isNull() | col("Longitude").isNull())
df = df.withColumn("address_for_lookup", when(needs_geo, col("Address")).otherwise(None))

# --------------------------
# UDF: Call OpenCage for an address (or return None if no lookup needed)
# --------------------------
def fetch_coords(address):
    """Return (lat, lon) from OpenCage. If address is None/unavailable, returns (None, None)."""
    if not address:
        return (None, None)

    try:
        url = f"https://api.opencagedata.com/geocode/v1/json"
        params = {"q": address, "key": OPENCAGE_API_KEY}
        r = requests.get(url, params=params, timeout=15)
        data = r.json()
        if data.get("results"):
            lat = data["results"][0]["geometry"]["lat"]
            lon = data["results"][0]["geometry"]["lng"]
            # Respect rate limiting (free tier ~1 req/sec)
            time.sleep(1)
            return float(lat), float(lon)
    except Exception as e:
        # You can add logging here if needed
        pass

    return (None, None)

schema_coords = StructType([
    StructField("lat", DoubleType(), True),
    StructField("lon", DoubleType(), True)
])

geocode_udf = udf(fetch_coords, schema_coords)

# Apply UDF only where needed (others will pass None, None)
df = df.withColumn("coords", geocode_udf(col("address_for_lookup")))

# Update Latitude/Longitude safely:
# If original is null, use coords; else keep original (COALESCE does exactly that order)
df = df.withColumn("Latitude",  coalesce(col("Latitude"),  col("coords.lat"))) \
       .withColumn("Longitude", coalesce(col("Longitude"), col("coords.lon"))) \
       .drop("coords", "address_for_lookup")

# --------------------------
# Write output (CSV with header)
# --------------------------
# Note: Spark writes multiple part files. If you want a single file locally:
# df.coalesce(1).write.mode("overwrite").option("header", True).csv(OUTPUT_PATH)
df.write.mode("overwrite").option("header", True).csv(OUTPUT_PATH)

print(f"Updated file(s) written under: {OUTPUT_PATH}")

# Optionally show counts before/after
nulls_after = df.select(
    (col("Latitude").isNull()).cast("int").alias("lat_null"),
    (col("Longitude").isNull()).cast("int").alias("lon_null")
).groupBy().sum().collect()[0]
print("Nulls after:", {"Latitude": nulls_after[0], "Longitude": nulls_after[1]})

spark.stop()