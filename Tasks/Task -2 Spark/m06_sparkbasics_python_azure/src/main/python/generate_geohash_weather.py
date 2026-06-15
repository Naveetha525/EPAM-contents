"""
====================================================================
Spark Weather Geohash Enrichment Job
--------------------------------------------------------------------
This Spark application enriches the Weather dataset by generating
Geohash values based on latitude and longitude coordinates.

Purpose:
    • Enable spatial matching with hotel dataset
    • Standardize partition column naming
    • Optimize storage using partitioned Parquet output
    • Prepare dataset for spatial joins (Hotel - Weather)

Key Concepts:
    • Geohash encoding (precision = 4)
    • Partitioned Parquet writing
    • basePath usage for partition inference
====================================================================
"""

# ---------------------------------------------------------------
# Import Required Libraries
# ---------------------------------------------------------------
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, udf
from pyspark.sql.types import StringType

# Import reusable geohash utility function
from utils.geohash_utils import generate_geohash


# ---------------------------------------------------------------
# Main Execution Block
# ---------------------------------------------------------------
if __name__ == "__main__":

    # -----------------------------------------------------------
    # Step 1: Create Spark Session
    # -----------------------------------------------------------
    spark = (
        SparkSession.builder
        .appName("GenerateWeatherGeohash")
        .getOrCreate()
    )

    # -----------------------------------------------------------
    # Step 2: Define Input & Output Paths
    # -----------------------------------------------------------
    # ADLS path for weather dataset
    input_path = "abfss://data@stdevwesteuropeqx7s.dfs.core.windows.net/data/weather"

    # ADLS path for enriched output
    output_path = "abfss://data@stdevwesteuropeqx7s.dfs.core.windows.net/output/weather_enriched"

    # -----------------------------------------------------------
    # Step 3: Read Weather Data (Partition-Aware Read)
    # -----------------------------------------------------------
    # basePath ensures Spark correctly infers partition columns
    weather_df = (
        spark.read
        .option("basePath", input_path)
        .parquet(input_path)
    )

    print("Weather data loaded successfully")

    # -----------------------------------------------------------
    # Step 4: Rename Partition Columns to Match Specification
    # -----------------------------------------------------------
    # Renaming improves clarity and avoids conflicts during joins
    weather_df = (
        weather_df
        .withColumnRenamed("year", "wthr_year")
        .withColumnRenamed("month", "wthr_month")
        .withColumnRenamed("day", "wthr_day")
    )

    # -----------------------------------------------------------
    # Step 5: Create Geohash UDF (Precision = 4)
    # -----------------------------------------------------------
    # Precision 4 → moderate spatial granularity
    # Allows matching hotels and weather within similar regions
    geohash_udf = udf(
        lambda lat, lng: generate_geohash(lat, lng, 4),
        StringType()
    )

    # -----------------------------------------------------------
    # Step 6: Generate Geohash Column
    # -----------------------------------------------------------
    weather_with_geohash = (
        weather_df
        .withColumn(
            "geohash_4",
            geohash_udf(col("lat"), col("lng"))
        )
    )

    # -----------------------------------------------------------
    # Step 7: Display Sample Output (Safe Preview)
    # -----------------------------------------------------------
    # Using limit() prevents large data loading into driver memory
    print("Sample weather rows with geohash:")
    (
        weather_with_geohash
        .select(
            "lat",
            "lng",
            "geohash_4",
            "wthr_year",
            "wthr_month",
            "wthr_day"
        )
        .limit(5)
        .show(truncate=False)
    )

    # -----------------------------------------------------------
    # Step 8: Write Enriched Data (Partitioned Parquet)
    # -----------------------------------------------------------
    # Partitioning improves:
    #   • Query performance
    #   • Filtering efficiency
    #   • Storage organization
    #   • Downstream processing optimization
    (
        weather_with_geohash
        .write
        .mode("overwrite")
        .partitionBy("wthr_year", "wthr_month", "wthr_day")
        .parquet(output_path)
    )

    print("Weather geohash generation completed successfully")
    print(f"Output written to: {output_path}")

    # -----------------------------------------------------------
    # Step 9: Stop Spark Session
    # -----------------------------------------------------------
    spark.stop()