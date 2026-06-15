# import os
# from pyspark.sql import SparkSession
# from pyspark.sql import functions as F
 
# from fill_missing_coords import fill_missing_lat_lon
 
# if __name__ == "__main__":
#     spark = (
#         SparkSession.builder
#         .appName("FillMissingCoordsDemo")
#         .getOrCreate()
#     )
#     spark.sparkContext.setLogLevel("ERROR")
 
#     # Read your hotels CSV folder (same as in check_nulls.py)
#     hotels = (
#         spark.read
#              .option("header", True)
#              .option("inferSchema", True)
#              .csv("data/hotels")
#     )
 
#     # # Ensure correct types
#     # hotels = (hotels
#     #     .withColumn("Id", F.col("Id").cast("long"))
#     #     .withColumn("Latitude", F.col("Latitude").cast("double"))
#     #     .withColumn("Longitude", F.col("Longitude").cast("double"))
#     # )

#     hotels = (
#     hotels
#     .withColumn("Id", F.col("Id").cast("long"))

#     # Clean invalid numeric values BEFORE cast
#     .withColumn(
#         "Latitude",
#         F.when(
#             (F.col("Latitude").isin("NA", "", "null")), None
#         ).otherwise(F.col("Latitude")).cast("double")
#     )
#     .withColumn(
#         "Longitude",
#         F.when(
#             (F.col("Longitude").isin("NA", "", "null")), None
#         ).otherwise(F.col("Longitude")).cast("double")
#     )
# )

 
#     # Subset: IDs that were missing either lat or lon BEFORE filling
#     missing_ids_df = (
#         hotels
#         .filter(F.col("Latitude").isNull() | F.col("Longitude").isNull())
#         .select("Id")
#         .dropDuplicates()
#     )
 
#     missing_before = missing_ids_df.count()
#     print(f"🔎 Missing coords before: {missing_before}")
 
#     # Fill using OpenCage
#     filled = fill_missing_lat_lon(
#         spark,
#         hotels,
#         id_col="Id",
#         name_col="Name",
#         address_col="Address",
#         city_col="City",
#         country_col="Country",
#         lat_col="Latitude",
#         lon_col="Longitude",
#         api_key=os.getenv("OPENCAGE_API_KEY"),  # passed via --env-file .env
#         sleep_seconds=1.2,
#     )
 
#     # Only show rows that were previously missing AND are now filled (both lat & lon present)
#     filled_only = (
#         filled.alias("f")
#         .join(missing_ids_df.alias("m"), on="Id", how="inner")
#         .filter(F.col("f.Latitude").isNotNull() & F.col("f.Longitude").isNotNull())
#         .select("Id", "Name", "Country", "City", "Address", "Latitude", "Longitude")
#         .orderBy("Id")
#     )
 
#     filled_only_count = filled_only.count()
#     still_missing_after = (
#         filled.alias("f")
#         .join(missing_ids_df.alias("m"), on="Id", how="inner")
#         .filter(F.col("f.Latitude").isNull() | F.col("f.Longitude").isNull())
#         .count()
#     )
 
#     print(f"✅ Newly filled rows: {filled_only_count}")
#     print(f"⚠️ Still missing after fill: {still_missing_after}")
 
#     # Show ONLY the rows whose coordinates were filled by the API
#     filled_only.show(50, truncate=False)
 
#     # (Optional) write ONLY the filled rows, or comment this out if you want the full dataset instead
#     filled_only.coalesce(1).write.mode("overwrite").parquet("output/hotels_with_coords_filled_only")
 
#     # If you still want to persist the full dataset with coords applied, you can also write:
#     # filled.coalesce(1).write.mode("overwrite").parquet("output/hotels_with_coords_all")
 
#     spark.stop()



# import os
# from pyspark.sql import SparkSession, functions as F
# from fill_missing_coords import fill_missing_lat_lon


# def clean_lat_lon(df, lat_col, lon_col):
#     return (
#         df
#         .withColumn(
#             lat_col,
#             F.when(F.col(lat_col).isin("NA", "", "null"), None)
#              .otherwise(F.col(lat_col)).cast("double")
#         )
#         .withColumn(
#             lon_col,
#             F.when(F.col(lon_col).isin("NA", "", "null"), None)
#              .otherwise(F.col(lon_col)).cast("double")
#         )
#     )


# if __name__ == "__main__":
#     spark = (
#         SparkSession.builder
#         .appName("FillMissingCoordsFolders")
#         .getOrCreate()
#     )
#     spark.sparkContext.setLogLevel("ERROR")

#     # ===================== HOTELS =====================
#     hotels = (
#         spark.read.option("header", True)
#                   .option("inferSchema", True)
#                   .csv("data/hotels")
#     )

#     hotels = clean_lat_lon(hotels, "Latitude", "Longitude")

#     print("🏨 Hotels missing BEFORE:",
#           hotels.filter(F.col("Latitude").isNull() | F.col("Longitude").isNull()).count())

#     hotels_filled = fill_missing_lat_lon(
#         spark,
#         hotels,
#         city_col="City",
#         country_col="Country",
#         lat_col="Latitude",
#         lon_col="Longitude",
#         api_key=os.getenv("OPENCAGE_API_KEY"),
#     )

#     print("🏨 Hotels filled (sample):")
#     hotels_filled.show(20, truncate=False)
#     spark.stop()


import os
from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from fill_missing_coords import fill_missing_lat_lon_rows


BATCH_SIZE = 20  # VERY SAFE


if __name__ == "__main__":
    spark = (
        SparkSession.builder
        .appName("FillMissingCoordsBatchSafe")
        .getOrCreate()
    )

    spark.sparkContext.setLogLevel("ERROR")

    # Read hotels folder
    hotels = (
        spark.read
        .option("header", True)
        .option("inferSchema", True)
        .csv("data/hotels")
        .withColumn("Latitude", F.col("Latitude").cast("double"))
        .withColumn("Longitude", F.col("Longitude").cast("double"))
    )

    # Filter ONLY rows needing API
    missing_df = hotels.filter(
        F.col("Latitude").isNull() | F.col("Longitude").isNull()
    ).select("Id", "Name", "City", "Country", "Address")

    missing_rows = [r.asDict() for r in missing_df.toLocalIterator()]
    # print(f"🔎 Hotels missing BEFORE fill: {len(missing_rows)}")
    print(f"Hotels missing BEFORE fill: {len(missing_rows)}")

    api_key = os.getenv("OPENCAGE_API_KEY")

    filled_records = []

    # 🔥 Batch processing (NO OOM)
    for i in range(0, len(missing_rows), BATCH_SIZE):
        batch = missing_rows[i:i + BATCH_SIZE]

        id_to_coords = fill_missing_lat_lon_rows(
            batch,
            api_key=api_key,
            sleep_seconds=1.2,
        )

        for r in batch:
            if r["Id"] in id_to_coords:
                lat, lon = id_to_coords[r["Id"]]
                r["Latitude"] = lat
                r["Longitude"] = lon
                filled_records.append(r)

    print(f" Rows filled using OpenCage API: {len(filled_records)}")

    if filled_records:
        filled_df = spark.createDataFrame(filled_records)

        filled_df.write.mode("overwrite").parquet(
            "output/hotels_with_coords_filled_only"
        )

        print(" Written to output/hotels_with_coords_filled_only")

    spark.stop()
