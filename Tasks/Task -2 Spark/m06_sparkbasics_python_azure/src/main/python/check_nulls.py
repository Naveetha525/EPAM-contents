"""
===========================================================
Spark Null Value Analysis Job
-----------------------------------------------------------
This Spark application reads Hotels and Weather datasets 
from Azure Data Lake Storage (ADLS) and calculates the 
number of NULL values present in each column.

Purpose:
    • Perform data quality validation
    • Identify missing values before transformations
    • Ensure dataset readiness for downstream processing
===========================================================
"""

# Import required Spark modules
from pyspark.sql import SparkSession
from pyspark.sql import functions as F


def count_nulls(df):
    """
    Function: count_nulls

    Description:
        Calculates the total number of NULL values in each column
        of the given Spark DataFrame.

    Parameters:
        df (DataFrame) : Input Spark DataFrame

    Returns:
        DataFrame : A single-row DataFrame containing NULL counts
                    for each column
    """

    return df.select([
        # For each column:
        # 1. Check if value is NULL
        # 2. Cast boolean to integer (True → 1, False → 0)
        # 3. Sum all 1's to get total NULL count
        F.sum(F.col(c).isNull().cast("int")).alias(c)
        for c in df.columns
    ])


def main():
    """
    Main driver function for Spark job execution.
    """

    print(">>> Spark job started <<<")

    # -------------------------------------------------------
    # Step 1: Create Spark Session
    # -------------------------------------------------------
    spark = (
        SparkSession.builder
            .appName("Null-Checks-Data-Quality")
            .getOrCreate()
    )

    # Reduce unnecessary Spark log noise
    spark.sparkContext.setLogLevel("ERROR")

    # -------------------------------------------------------
    # Step 2: Read Hotels Dataset from ADLS (CSV Format)
    # -------------------------------------------------------
    print(">>> Reading hotels data from ADLS <<<")

    hotels = (
        spark.read
             .option("header", True)        # First row contains column names
             .option("inferSchema", True)   # Automatically detect column data types
             .csv(
                 "abfss://data@stdevwesteuropeqx7s.dfs.core.windows.net/hotels"
             )
    )

    # -------------------------------------------------------
    # Step 3: Read Weather Dataset from ADLS (Parquet Format)
    # -------------------------------------------------------
    print(">>> Reading weather data from ADLS <<<")

    weather = spark.read.parquet(
        "abfss://data@stdevwesteuropeqx7s.dfs.core.windows.net/weather"
    )

    # -------------------------------------------------------
    # Step 4: Perform NULL Value Analysis
    # -------------------------------------------------------
    print("\n=== NULL CHECK in HOTELS Dataset ===")
    count_nulls(hotels).show(truncate=False)

    print("\n=== NULL CHECK in WEATHER Dataset ===")
    count_nulls(weather).show(truncate=False)

    # -------------------------------------------------------
    # Step 5: Stop Spark Session
    # -------------------------------------------------------
    spark.stop()

    print(">>> Spark job finished <<<")


# Entry point of the Spark application
if __name__ == "__main__":
    main()