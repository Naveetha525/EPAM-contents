import pytest
from pyspark.sql import SparkSession
from pyspark.sql.types import (
    StructType, StructField,
    StringType, DoubleType
)


# --------------------------------------------------
# Spark session fixture (SAFE for Windows)
# --------------------------------------------------
@pytest.fixture(scope="session")
def spark():
    spark = SparkSession.builder.getOrCreate()
    yield spark
    # spark.stop()


# --------------------------------------------------
# Test: LEFT JOIN weather ⟵ hotels
# --------------------------------------------------
def test_weather_hotels_left_join(spark):

    # Weather DF (LEFT)
    weather_schema = StructType([
        StructField("weather_id", StringType(), False),
        StructField("geohash_4", StringType(), True),
        StructField("temperature", DoubleType(), True),
    ])

    weather_data = [
        ("w1", "u4pr", 25.0),
        ("w2", "u4pr", 26.0),
        ("w3", "abcd", 30.0),
    ]

    weather_df = spark.createDataFrame(weather_data, weather_schema)

    # Hotels DF (RIGHT)
    hotels_schema = StructType([
        StructField("hotel_id", StringType(), False),
        StructField("geohash_4", StringType(), True),
        StructField("hotel_name", StringType(), True),
    ])

    hotels_data = [
        ("h1", "u4pr", "Hotel One"),
        ("h2", "zzzz", "Hotel Two"),
    ]

    hotels_df = spark.createDataFrame(hotels_data, hotels_schema)

    # LEFT JOIN
    joined_df = weather_df.join(
        hotels_df,
        on="geohash_4",
        how="left"
    )

    result = joined_df.collect()

    # Assertions

    # 1️⃣ Left join preserves weather rows
    assert joined_df.count() == weather_df.count()

    # 2️⃣ Matching geohash rows
    matched = [r for r in result if r.weather_id in ("w1", "w2")]
    for row in matched:
        assert row.hotel_name == "Hotel One"

    # 3️⃣ Non-matching geohash
    unmatched = [r for r in result if r.weather_id == "w3"][0]
    assert unmatched.hotel_name is None

    # 4️⃣ Idempotent (no duplicates)
    ids = [r.weather_id for r in result]
    assert len(ids) == len(set(ids))
    print("JOIN TEST COMPLETED")

