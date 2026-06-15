# from pyspark.sql import SparkSession
# from pyspark.sql.functions import col, udf
# from pyspark.sql.types import StringType

# from geohash_utils import generate_geohash


# if __name__ == "__main__":
#     spark = (
#         SparkSession.builder
#         .appName("GenerateWeatherGeohash")
#         .getOrCreate()
#     )

#     # INPUT: all weather parquet files (recursive)
#     input_path = "/opt/spark/work-dir/data/weather"

#     # OUTPUT
#     output_path = "/opt/spark/work-dir/output/weather_enriched"

#     # Read all partitioned weather data
#     weather_df = (
#         spark.read
#         .option("basePath", input_path)
#         .parquet(input_path)
#     )

#     print(f"📊 Total weather rows: {weather_df.count()}")

#     # UDF
#     geohash_udf = udf(lambda lat, lng: generate_geohash(lat, lng, 4), StringType())

#     # Add geohash column
#     weather_with_geohash = (
#         weather_df
#         .withColumn(
#             "geohash_4",
#             geohash_udf(col("lat"), col("lng"))
#         )
#     )

#     print("📍 Sample weather rows with geohash:")
#     weather_with_geohash.select(
#         "lat", "lng", "geohash_4",
#         "wthr_year", "wthr_month", "wthr_day"
#     ).show(5, truncate=False)

#     # Write back with same partitions
#     (
#         weather_with_geohash
#         .write
#         .mode("overwrite")
#         .partitionBy("wthr_year", "wthr_month", "wthr_day")
#         .parquet(output_path)
#     )

#     print("✅ Weather geohash generation completed")
#     print(f"📂 Output path: {output_path}")

#     spark.stop()


from pyspark.sql import SparkSession
from pyspark.sql.functions import col, udf
from pyspark.sql.types import StringType

from utils.geohash_utils import generate_geohash


if __name__ == "__main__":
    spark = (
        SparkSession.builder
        .appName("GenerateWeatherGeohash")
        .getOrCreate()
    )

    # input_path = "/opt/spark/work-dir/data/weather"  #for docker execution
    input_path = "data/weather"
    output_path = "output/weather_enriched"
    # output_path = "/opt/spark/work-dir/output/weather_enriched" #for docker execution

    # Read weather data (Spark infers year/month/day)
    weather_df = (
        spark.read
        .option("basePath", input_path)
        .parquet(input_path)
    )

    print(" Weather data loaded")

    # 🔁 Rename partition columns to match spec
    weather_df = (
        weather_df
        .withColumnRenamed("year", "wthr_year")
        .withColumnRenamed("month", "wthr_month")
        .withColumnRenamed("day", "wthr_day")
    )

    # Geohash UDF
    geohash_udf = udf(
        lambda lat, lng: generate_geohash(lat, lng, 4),
        StringType()
    )

    weather_with_geohash = (
        weather_df
        .withColumn(
            "geohash_4",
            geohash_udf(col("lat"), col("lng"))
        )
    )

    # ✅ Safe sample (no OOM)
    print(" Sample weather rows with geohash:")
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

    # Write back using CORRECT partition columns
    (
        weather_with_geohash
        .write
        .mode("overwrite")
        .partitionBy("wthr_year", "wthr_month", "wthr_day")
        .parquet(output_path)
    )

    print(" Weather geohash generation completed")
    print(f" Output written to: {output_path}")

    spark.stop()
