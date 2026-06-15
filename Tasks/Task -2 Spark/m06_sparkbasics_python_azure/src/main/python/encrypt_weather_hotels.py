"""
====================================================================
Spark PII Encryption Job - Weather & Hotels Dataset
--------------------------------------------------------------------
This Spark application encrypts Personally Identifiable Information
(PII) columns in the joined Weather-Hotels dataset before storing
the final output.

Purpose:
    • Protect sensitive user data
    • Ensure compliance with data privacy standards
    • Prevent exposure of confidential information
    • Secure data before Gold layer consumption

Security Approach:
    • Column-level encryption
    • Explicit safe-list of PII columns
    • Modular encryption utility (PIIEncryptor)
====================================================================
"""

# ---------------------------------------------------------------
# Import Required Libraries
# ---------------------------------------------------------------
from pyspark.sql import SparkSession
from security.pii_encryptor import PIIEncryptor


# ---------------------------------------------------------------
# Step 1: Create Spark Session (Performance Tuned)
# ---------------------------------------------------------------
spark = (
    SparkSession.builder
    .appName("EncryptWeatherHotelsPII")

    # Control number of shuffle partitions (improves performance)
    .config("spark.sql.shuffle.partitions", "8")

    # Allocate sufficient driver memory
    .config("spark.driver.memory", "4g")

    .getOrCreate()
)

# Reduce verbose logs
spark.sparkContext.setLogLevel("ERROR")


# ---------------------------------------------------------------
# Step 2: Define Input & Output Paths (ADLS)
# ---------------------------------------------------------------
INPUT_PATH = "abfss://data@stdevwesteuropeqx7s.dfs.core.windows.net/output/weather_hotels_joined"
OUTPUT_PATH = "abfss://data@stdevwesteuropeqx7s.dfs.core.windows.net/output/weather_hotels_encrypted"


# ---------------------------------------------------------------
# Step 3: Read Joined Dataset (Hotel + Weather)
# ---------------------------------------------------------------
df = spark.read.parquet(INPUT_PATH)

print("Columns before encryption:")
print(df.columns)


# ---------------------------------------------------------------
# Step 4: Define PII Columns (Explicit Safe List)
# ---------------------------------------------------------------
# Only selected sensitive columns are encrypted.
# This prevents accidental encryption of non-PII fields.
PII_COLUMNS = [
    "Name",
    "Address",
    "Phone",
    "Email"
]


# ---------------------------------------------------------------
# Step 5: Apply Column-Level Encryption
# ---------------------------------------------------------------
# Encryption is handled by a modular utility class (PIIEncryptor).
# This ensures:
#   • Reusability
#   • Centralized security logic

encrypted_df = PIIEncryptor.encrypt_columns(
    df=df,
    columns=PII_COLUMNS
)

print("PII encryption completed successfully")


# ---------------------------------------------------------------
# Step 6: Write Encrypted Output (Optimized)
# ---------------------------------------------------------------
# Repartitioning ensures balanced file distribution
# and avoids small-file problem.
(
    encrypted_df
    .repartition(8)
    .write
    .mode("overwrite")
    .parquet(OUTPUT_PATH)
)


# ---------------------------------------------------------------
# Step 7: Stop Spark Session
# ---------------------------------------------------------------
spark.stop()