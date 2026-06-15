from pyspark.sql import SparkSession
 
def main():
    spark = (
        SparkSession.builder
        .appName("read-real-data")
        .master("local[*]")
        .getOrCreate()
    )
 
    # Read ALL CSV files under data/hotels (including subfolders)
    hotels = (
        spark.read
             .option("header", True)
             .option("inferSchema", True)
             .csv("data/hotels")
    )
 
    print("Hotels Data:")
    hotels.show(10, truncate=False)
 
    # Read ALL Parquet files under data/weather (including subfolders)
    weather = spark.read.parquet("data/weather")
 
    print("Weather Data:")
    weather.show(10, truncate=False)
 
    spark.stop()
 
if __name__ == "__main__":
    main()