# from pyspark.sql import SparkSession
# from pyspark.sql import functions as F
# from pyspark.sql.types import StringType
# from src.geohash_utils import encode_geohash




# if __name__ == "__main__":
#     spark = (
#         SparkSession.builder
#         .appName("GenerateHotelGeohash")
#         .getOrCreate()
#     )

#     spark.sparkContext.setLogLevel("ERROR")

#     # Read filled hotels dataset (Step 1 output)
#     hotels_filled = spark.read.parquet(
#         "output/hotels_with_coords_filled_only"
#     )

#     # Register UDF
#     geohash_udf = F.udf(
#         lambda lat, lon: encode_geohash(lat, lon, precision=4),
#         StringType()
#     )

#     # Add geohash column
#     hotels_with_geohash = (
#         hotels_filled
#         .withColumn(
#             "geohash_4",
#             geohash_udf(F.col("Latitude"), F.col("Longitude"))
#         )
#     )

#     print("📍 Sample with geohash:")
#     hotels_with_geohash.select(
#         "Id", "City", "Latitude", "Longitude", "geohash_4"
#     ).show(10, truncate=False)

#     # Write final enriched dataset
#     hotels_with_geohash.write.mode("overwrite").parquet(
#         "output/hotels_enriched_with_geohash"
#     )

#     spark.stop()

from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import StringType

# IMPORTANT: plain import (no src.)
from utils.geohash_utils import generate_geohash


if __name__ == "__main__":
    spark = (
        SparkSession.builder
        .appName("GenerateHotelGeohash")
        .getOrCreate()
    )

    spark.sparkContext.setLogLevel("ERROR")

    # Read filled hotel dataset
    hotels = spark.read.parquet(
        "output/hotels_with_coords_filled_only"
    )

    geohash_udf = F.udf(
        lambda lat, lon: generate_geohash(lat, lon, precision=4),
        StringType()
    )

    hotels_with_geohash = hotels.withColumn(
        "Geohash",
        geohash_udf(F.col("Latitude"), F.col("Longitude"))
    )

    print(" Sample with geohash:")
    hotels_with_geohash.select(
        "Id", "City", "Latitude", "Longitude", "Geohash"
    ).show(10, truncate=False)

    hotels_with_geohash.write.mode("overwrite").parquet(
        "output/hotels_with_geohash"
    )

    spark.stop()
