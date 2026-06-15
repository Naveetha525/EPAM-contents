from pyspark.sql import SparkSession
import os

spark = SparkSession.builder \
    .appName("Convert_Expedia_Avro_To_Parquet") \
    .getOrCreate()

# Paths
AVRO_INPUT_PATH = "data/m07sparksql/expedia"
PARQUET_OUTPUT_PATH = "data/m07sparksql/expedia_parquet"

# Ensure output folder exists
os.makedirs(PARQUET_OUTPUT_PATH, exist_ok=True)

# Read AVRO (ignore .crc files)
expedia_df = spark.read \
    .format("avro") \
    .option("pathGlobFilter", "*.avro") \
    .load(AVRO_INPUT_PATH)

# Write as Parquet
expedia_df.write.mode("overwrite").parquet(PARQUET_OUTPUT_PATH)

print("Expedia Avro converted to Parquet successfully")

spark.stop()