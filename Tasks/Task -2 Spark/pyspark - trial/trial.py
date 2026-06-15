from pyspark.sql import SparkSession
from pyspark.sql.functions import col
from functools import reduce

def count_null_rows(df, name):
    total = df.count()

    null_condition = reduce(
        lambda a, b: a | b,
        [col(c).isNull() for c in df.columns]
    )

    null_rows = df.filter(null_condition).count()

    print(f"\n📊 {name}")
    print(f"Total rows      : {total}")
    print(f"Rows with NULLs : {null_rows}")
    print(f"Clean rows      : {total - null_rows}")

def main():
    spark = (
        SparkSession.builder
        .appName("docker-null-analysis")
        .getOrCreate()
    )

    hotels = spark.read.parquet("/app/data/hotels")
    weather = spark.read.parquet("/app/data/weather")

    print("\n🏨 Hotels Sample")
    hotels.show(5, truncate=False)
    count_null_rows(hotels, "Hotels Data")

    print("\n🌦 Weather Sample")
    weather.show(5, truncate=False)
    count_null_rows(weather, "Weather Data")

    spark.stop()

if __name__ == "__main__":
    main()
