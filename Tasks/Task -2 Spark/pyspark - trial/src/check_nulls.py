from pyspark.sql import SparkSession
from pyspark.sql import functions as F
 
def count_nulls(df):
    return df.select([
        F.sum(F.col(c).isNull().cast("int")).alias(c)
        for c in df.columns
    ])
 
def main():
 
    print(">>> Spark job started <<<")

    spark = (
        SparkSession.builder
            .appName("null-checks")
            .master("local[*]")
            .getOrCreate()
    )
    spark.sparkContext.setLogLevel("ERROR")  # <— hide INFO/WARN noise
    
    print(">>> Reading hotels data <<<")

    hotels = (
        spark.read
             .option("header", True)
             .option("inferSchema", True)
             .csv("data/hotels")
    )

    print(">>> Reading weather data <<<")
    weather = spark.read.parquet("data/weather")
 
    print("\n=== NULL CHECK — HOTELS ===")
    count_nulls(hotels).show(truncate=False)
 
    print("\n=== NULL CHECK — WEATHER ===")
    count_nulls(weather).show(truncate=False)
 
    spark.stop()
    print(">>> Spark job finished <<<")
 
if __name__ == "__main__":
    main()
 