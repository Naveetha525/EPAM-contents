# from pyspark.sql import SparkSession
# from security.pii_encryptor import PIIEncryptor

# spark = (
#     SparkSession.builder
#     .appName("EncryptWeatherHotelsPII")
#     .config("spark.sql.shuffle.partitions", "8")
#     .config("spark.driver.memory", "4g")
#     .getOrCreate()
# )

# spark.sparkContext.setLogLevel("ERROR")

# # -----------------------------
# # Paths
# # -----------------------------
# INPUT_PATH = "output/weather_hotels_joined"
# OUTPUT_PATH = "output/weather_hotels_encrypted"

# # -----------------------------
# # Read joined dataset
# # -----------------------------
# df = spark.read.parquet(INPUT_PATH)

# print("Columns before encryption:", df.columns)

# # -----------------------------
# # PII Columns to Encrypt
# # -----------------------------
# PII_COLUMNS = [
#     "Name",
#     "Address",
#     "City"
# ]

# # -----------------------------
# # Encrypt PII
# # -----------------------------
# encrypted_df = PIIEncryptor.encrypt_columns(
#     df=df,
#     columns=PII_COLUMNS
# )

# print("🔐 Encryption completed")

# # -----------------------------
# # Write encrypted output
# # -----------------------------
# (
#     encrypted_df
#     .repartition(8)
#     .write
#     .mode("overwrite")
#     .parquet(OUTPUT_PATH)
# )

# spark.stop()


from pyspark.sql import SparkSession
from security.pii_encryptor import PIIEncryptor

spark = (
    SparkSession.builder
    .appName("EncryptWeatherHotelsPII")
    .config("spark.sql.shuffle.partitions", "8")
    .config("spark.driver.memory", "4g")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("ERROR")

# -----------------------------
# Paths
# -----------------------------
INPUT_PATH = "output/weather_hotels_joined"
OUTPUT_PATH = "output/weather_hotels_encrypted"

# -----------------------------
# Read joined dataset
# -----------------------------
df = spark.read.parquet(INPUT_PATH)

print("Columns before encryption:")
print(df.columns)

# -----------------------------
# PII Columns (SAFE LIST)
# -----------------------------
PII_COLUMNS = [
    "Name",
    "Address",
    "Phone",
    "Email"
]

# -----------------------------
# Encrypt PII (column-aware)
# -----------------------------
encrypted_df = PIIEncryptor.encrypt_columns(
    df=df,
    columns=PII_COLUMNS
)

print("🔐 PII encryption completed")

# -----------------------------
# Write encrypted output
# -----------------------------
(
    encrypted_df
    .repartition(8)
    .write
    .mode("overwrite")
    .parquet(OUTPUT_PATH)
)

spark.stop()
