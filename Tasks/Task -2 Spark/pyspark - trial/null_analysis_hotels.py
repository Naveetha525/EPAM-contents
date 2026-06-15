import os
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, sum as spark_sum

def get_all_csv_files(base_path):
    csv_files = []
    for root, dirs, files in os.walk(base_path):
        for file in files:
            if file.lower().endswith(".csv"):
                csv_files.append(os.path.join(root, file))
    return csv_files


def main():
    spark = SparkSession.builder \
        .appName("Hotels Null Value Analysis") \
        .master("local[*]") \
        .getOrCreate()

    spark.sparkContext.setLogLevel("ERROR")
    print("Spark Session Created Successfully")

    # ✅ PYTHON HANDLES FILE DISCOVERY (WINDOWS SAFE)
    hotels_base_path = "m06sparkbasics/m06sparkbasics/hotels"
    hotel_files = get_all_csv_files(hotels_base_path)

    if not hotel_files:
        raise Exception("No CSV files found in hotels directory")

    print(f"\nNumber of hotel files found: {len(hotel_files)}")
    for f in hotel_files:
        print(f)

    # ✅ SPARK READS FILES DIRECTLY (NO HADOOP LISTING)
    hotels_df = spark.read \
        .option("header", "true") \
        .option("inferSchema", "true") \
        .csv(hotel_files)

    # -----------------------------
    # TOTAL ROW COUNT
    # -----------------------------
    total_rows = hotels_df.count()
    print("\nTotal hotel rows:", total_rows)

    # -----------------------------
    # NULL LAT / LONG CHECK
    # -----------------------------
    null_lat_long_df = hotels_df.filter(
        col("Latitude").isNull() | col("Longitude").isNull()
    )

    print("Rows with NULL Latitude or Longitude:", null_lat_long_df.count())

    print("\nSample NULL rows:")
    null_lat_long_df.show(10, truncate=False)

    # -----------------------------
    # COLUMN-WISE NULL SUMMARY
    # -----------------------------
    hotels_df.select(
        spark_sum(col("Latitude").isNull().cast("int")).alias("Latitude_Null_Count"),
        spark_sum(col("Longitude").isNull().cast("int")).alias("Longitude_Null_Count")
    ).show()

    spark.stop()
    print("Spark Session Stopped")


if __name__ == "__main__":
    main()
