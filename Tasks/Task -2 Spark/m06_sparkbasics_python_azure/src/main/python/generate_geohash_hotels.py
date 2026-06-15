"""
====================================================================
Spark Geohash Generation Job -  Hotel Dataset
--------------------------------------------------------------------
This Spark application generates Geohash values for hotels using
their Latitude and Longitude coordinates.

Purpose:
    • Enable spatial indexing of hotel locations
    • Improve efficiency of location-based joins
    • Prepare dataset for weather enrichment (spatial matching)
    • Support geospatial aggregation in Gold layer

Geohash:
    A geospatial encoding system that converts latitude and longitude
    into a short alphanumeric string representing a geographic area.
====================================================================
"""

# ---------------------------------------------------------------
# Import Required Libraries
# ---------------------------------------------------------------
from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import StringType

# Import custom geohash utility function
# (Modular design – geohash logic separated from Spark logic)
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
        .appName("GenerateHotelGeohash")
        .getOrCreate()
    )

    # Reduce Spark log verbosity
    spark.sparkContext.setLogLevel("ERROR")

    # -----------------------------------------------------------
    # Step 2: Read Enriched Hotels Dataset (Silver Layer)
    # -----------------------------------------------------------
    # Dataset already contains filled Latitude and Longitude values
    hotels = spark.read.parquet(
        "abfss://data@stdevwesteuropeqx7s.dfs.core.windows.net/output/hotels_with_coords_filled_only"
    )

    # -----------------------------------------------------------
    # Step 3: Create Geohash UDF (User Defined Function)
    # -----------------------------------------------------------
    # UDF wraps custom Python geohash function for Spark execution
    # precision=4 gives moderate spatial granularity
    # (higher precision = smaller geographic area)
    geohash_udf = F.udf(
        lambda lat, lon: generate_geohash(lat, lon, precision=4),
        StringType()
    )

    # -----------------------------------------------------------
    # Step 4: Generate Geohash Column
    # -----------------------------------------------------------
    # Adds new column "Geohash" to the DataFrame
    hotels_with_geohash = hotels.withColumn(
        "Geohash",
        geohash_udf(F.col("Latitude"), F.col("Longitude"))
    )

    # -----------------------------------------------------------
    # Step 5: Preview Sample Output
    # -----------------------------------------------------------
    print("Sample with Geohash:")
    hotels_with_geohash.select(
        "Id", "City", "Latitude", "Longitude", "Geohash"
    ).show(10, truncate=False)

    # -----------------------------------------------------------
    # Step 6: Write Output to ADLS (Silver/Gold Prep Layer)
    # -----------------------------------------------------------
    hotels_with_geohash.write.mode("overwrite").parquet(
        "abfss://data@stdevwesteuropeqx7s.dfs.core.windows.net/output/hotels_with_geohash"
    )

    # -----------------------------------------------------------
    # Step 7: Stop Spark Session
    # -----------------------------------------------------------
    spark.stop()