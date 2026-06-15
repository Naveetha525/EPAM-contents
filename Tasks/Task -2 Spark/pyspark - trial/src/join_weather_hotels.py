# from pyspark.sql import SparkSession

# if __name__ == "__main__":

#     spark = SparkSession.builder \
#         .appName("Weather-Hotels-Left-Join") \
#         .getOrCreate()

#     # --------------------------------------------------
#     # Read WEATHER (already has geohash_4)
#     # --------------------------------------------------
#     weather_df = spark.read.parquet(
#         "/opt/spark/work-dir/output/weather_enriched"
#     )

#     # --------------------------------------------------
#     # Read HOTELS (already has geohash_4)
#     # --------------------------------------------------
#     hotels_df = spark.read.parquet(
#         "/opt/spark/work-dir/output/hotels_enriched"
#     )

#     # --------------------------------------------------
#     # Verify required column exists
#     # --------------------------------------------------
#     if "geohash_4" not in weather_df.columns:
#         raise Exception("weather_df missing geohash_4")

#     if "geohash_4" not in hotels_df.columns:
#         raise Exception("hotels_df missing geohash_4")

#     # --------------------------------------------------
#     # Deduplicate hotels (CRITICAL for idempotency)
#     # --------------------------------------------------
#     hotels_dedup = hotels_df.dropDuplicates(["geohash_4"])

#     # --------------------------------------------------
#     # LEFT JOIN
#     # --------------------------------------------------
#     joined_df = weather_df.join(
#         hotels_dedup,
#         on="geohash_4",
#         how="left"
#     )

#     # --------------------------------------------------
#     # Write output
#     # --------------------------------------------------
#     joined_df.write \
#         .mode("overwrite") \
#         .parquet("/opt/spark/work-dir/output/weather_hotels_joined")

#     spark.stop()


from pyspark.sql import SparkSession
from pyspark.sql.functions import col

spark = (
    SparkSession.builder
    .appName("WeatherHotelsLeftJoin")
    .config("spark.sql.shuffle.partitions", "8")
    .config("spark.driver.memory", "4g")
    .config("spark.executor.memory", "4g")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("ERROR")

# -----------------------------
# Paths
# -----------------------------
HOTELS_PATH = "output/hotels_with_geohash"
WEATHER_PATH = "output/weather_enriched"
OUTPUT_PATH = "output/weather_hotels_joined"

# -----------------------------
# Read data
# -----------------------------
hotels_df = spark.read.parquet(HOTELS_PATH)
weather_df = spark.read.parquet(WEATHER_PATH)

print("Hotels columns:", hotels_df.columns)
print("Weather columns:", weather_df.columns)

# -----------------------------
# 🔑 NORMALIZE JOIN KEY
# -----------------------------
hotels_df = hotels_df.withColumnRenamed("Geohash", "geohash_4")

# -----------------------------
# Reduce data size EARLY
# -----------------------------
hotels_df = hotels_df.select(
    "Id",
    "Name",
    "Address",
    "City",
    "Country",
    "Latitude",
    "Longitude",
    "geohash_4"
)

weather_df = weather_df.select(
    "geohash_4",
    "wthr_date",
    "avg_tmpr_c",
    "avg_tmpr_f"
)

# -----------------------------
# DEDUP WEATHER (CRITICAL)
# -----------------------------
weather_df = weather_df.dropDuplicates(["geohash_4", "wthr_date"])

# -----------------------------
# Repartition on join key
# -----------------------------
hotels_df = hotels_df.repartition("geohash_4")
weather_df = weather_df.repartition("geohash_4")

# -----------------------------
# LEFT JOIN (HOTELS = LEFT TABLE)
# -----------------------------
joined_df = hotels_df.join(
    weather_df,
    on="geohash_4",
    how="left"
)

# -----------------------------
# Write output safely
# -----------------------------
(
    joined_df
    .repartition(8)
    .write
    .mode("overwrite")
    .parquet(OUTPUT_PATH)
)

spark.stop()
