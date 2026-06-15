from pyspark.sql import SparkSession
from pyspark.sql.functions import col, when, udf
import pygeohash as pgh
from geocode import GeoCoder
from encryptor import Encryptor

# --------------------------
# CONFIG
# --------------------------
API_KEY = "YOUR_OPENCAGE_KEY"       # replace locally
ENCRYPTION_KEY = Fernet.generate_key()

geocoder = GeoCoder(API_KEY)
encryptor = Encryptor(ENCRYPTION_KEY)

spark = SparkSession.builder \
    .appName("LocalETL") \
    .getOrCreate()

hotels = spark.read.csv("input-data/hotels.csv", header=True, inferSchema=True)
weather = spark.read.csv("input-data/weather.csv", header=True, inferSchema=True)

# --------------------------
# 1. Geocode missing coordinates
# --------------------------
def fill_missing_coords(name, addr, lat, lon):
    if lat is None or lon is None:
        new_lat, new_lon = geocoder.get_lat_lon(name, addr)
        return (new_lat, new_lon)
    return (lat, lon)

@udf("struct<lat:double,lon:double>")
def geocode_udf(name, addr, lat, lon):
    lat, lon = fill_missing_coords(name, addr, lat, lon)
    return (lat, lon)

hotels = hotels.withColumn(
    "coords",
    geocode_udf(col("Hotel_Name"), col("Address"), col("Latitude"), col("Longitude"))
)

hotels = hotels.withColumn("Latitude", col("coords.lat"))
hotels = hotels.withColumn("Longitude", col("coords.lon")).drop("coords")

# --------------------------
# 2. Generate geohash
# --------------------------
@udf("string")
def geohash_udf(lat, lon):
    return pgh.encode(lat, lon, precision=4)

hotels = hotels.withColumn("geohash", geohash_udf(col("Latitude"), col("Longitude")))
weather = weather.withColumn("geohash", geohash_udf(col("Latitude"), col("Longitude")))

# --------------------------
# 3. Join datasets
# --------------------------
final_df = hotels.join(weather, on="geohash", how="left")

# --------------------------
# 4. Encrypt PII fields
# --------------------------
@udf("string")
def encrypt_udf(value):
    return encryptor.encrypt(value)

PII_COLUMNS = ["Hotel_Name", "Address"]

for col_name in PII_COLUMNS:
    final_df = final_df.withColumn(col_name, encrypt_udf(col(col_name)))

# --------------------------
# 5. Store as Parquet
# --------------------------
final_df.write.mode("overwrite").parquet("output-data/enriched/", partitionBy="geohash")

print("ETL completed successfully!")