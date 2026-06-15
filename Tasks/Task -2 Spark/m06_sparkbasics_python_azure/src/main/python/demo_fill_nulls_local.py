"""
====================================================================
Spark Batch Geocoding Job  - Fill Missing Hotel Coordinates
--------------------------------------------------------------------
This Spark application identifies hotels with missing Latitude and 
Longitude values and enriches them using the OpenCage Geocoding API.

Key Features:
    • Detects rows with missing coordinates
    • Uses batch processing to prevent memory overflow (OOM)
    • Calls external OpenCage API safely with throttling
    • Writes enriched records back to Azure Data Lake Storage (ADLS)

Purpose:
    • Improve data quality
    • Prepare cleaned dataset for Silver/Gold layer processing
    • Ensure geospatial completeness before downstream joins
====================================================================
"""

# ---------------------------------------------------------------
# Import Required Libraries
# ---------------------------------------------------------------
import os
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

# Custom function that calls OpenCage API
from fill_missing_coords import fill_missing_lat_lon_rows


# ---------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------

# Batch size for API calls (kept small to avoid rate limits and OOM)
BATCH_SIZE = 20  # Safe batch size for controlled API usage


# ---------------------------------------------------------------
# Main Execution Block
# ---------------------------------------------------------------
if __name__ == "__main__":

    # -----------------------------------------------------------
    # Step 1: Create Spark Session
    # -----------------------------------------------------------
    spark = (
        SparkSession.builder
        .appName("FillMissingCoordsBatchSafe")
        .getOrCreate()
    )

    # Reduce verbose Spark logs
    spark.sparkContext.setLogLevel("ERROR")

    # -----------------------------------------------------------
    # Step 2: Read Hotels Dataset (Bronze Layer)
    # -----------------------------------------------------------
    hotels = (
        spark.read
        .option("header", True)          # First row contains column names
        .option("inferSchema", True)     # Automatically infer data types
        .csv("data/hotels")
        # Ensure Latitude and Longitude are numeric (double type)
        .withColumn("Latitude", F.col("Latitude").cast("double"))
        .withColumn("Longitude", F.col("Longitude").cast("double"))
    )

    # -----------------------------------------------------------
    # Step 3: Identify Rows with Missing Coordinates
    # -----------------------------------------------------------
    missing_df = hotels.filter(
        F.col("Latitude").isNull() | F.col("Longitude").isNull()
    ).select("Id", "Name", "City", "Country", "Address")

    # Convert Spark DataFrame rows into Python dictionaries
    # Using toLocalIterator() to prevent full dataset collection in memory
    missing_rows = [r.asDict() for r in missing_df.toLocalIterator()]

    print(f"Hotels missing BEFORE fill: {len(missing_rows)}")

    # -----------------------------------------------------------
    # Step 4: Retrieve API Key from Environment Variables
    # -----------------------------------------------------------
    api_key = os.getenv("OPENCAGE_API_KEY")

    # List to store successfully enriched records
    filled_records = []

    # -----------------------------------------------------------
    # Step 5: Process Missing Records in Batches
    # -----------------------------------------------------------
    # Batch processing prevents:
    #   • API rate limit violations
    #   • Excessive memory usage
    #   • Out-of-Memory (OOM) errors

    for i in range(0, len(missing_rows), BATCH_SIZE):

        # Slice current batch
        batch = missing_rows[i:i + BATCH_SIZE]

        # Call external OpenCage API function
        # sleep_seconds ensures safe throttling between requests
        id_to_coords = fill_missing_lat_lon_rows(
            batch,
            api_key=api_key,
            sleep_seconds=1.2,
        )

        # Update batch records with returned coordinates
        for r in batch:
            if r["Id"] in id_to_coords:
                lat, lon = id_to_coords[r["Id"]]
                r["Latitude"] = lat
                r["Longitude"] = lon
                filled_records.append(r)

    print(f"Rows filled using OpenCage API: {len(filled_records)}")

    # -----------------------------------------------------------
    # Step 6: Write Enriched Records to ADLS (Silver Layer)
    # -----------------------------------------------------------
    if filled_records:

        # Convert Python list back into Spark DataFrame
        filled_df = spark.createDataFrame(filled_records)

        # Write enriched dataset in Parquet format
        filled_df.write.mode("overwrite").parquet(
            "abfss://data@stdevwesteuropeqx7s.dfs.core.windows.net//output/hotels_with_coords_filled_only"
        )

        print("Written to output/hotels_with_coords_filled_only")

    # -----------------------------------------------------------
    # Step 7: Stop Spark Session
    # -----------------------------------------------------------
    spark.stop()