from pyspark.sql import SparkSession
from pyspark.sql.functions import col

# -------------------------------------------------
# 1. CREATE SPARK SESSION
# -------------------------------------------------
spark = SparkSession.builder \
    .appName("FindNullLatitudeLongitude") \
    .getOrCreate()

# -------------------------------------------------
# 2. INPUT PATH (READ ALL PART FILES)
# -------------------------------------------------
HOTELS_PATH = "m06sparkbasics/hotels/"

# Spark automatically reads all part-* files
hotels_df = spark.read \
    .option("header", "true") \
    .option("inferSchema", "true") \
    .csv(HOTELS_PATH)

# -------------------------------------------------
# 3. BASIC VALIDATION
# -------------------------------------------------
print("Schema of hotels data:")
hotels_df.printSchema()

print("Total records:")
hotels_df.count()

# -------------------------------------------------
# 4. FIND NULL LAT / LONG
# -------------------------------------------------
null_lat_long_df = hotels_df.filter(
    col("latitude").isNull() | col("longitude").isNull()
)

# -------------------------------------------------
# 5. RESULTS
# -------------------------------------------------
print("Records with NULL latitude or longitude:")
null_lat_long_df.count()

print("Sample records:")
null_lat_long_df.show(10, truncate=False)

# -------------------------------------------------
# 6. STOP SPARK
# -------------------------------------------------
spark.stop()
