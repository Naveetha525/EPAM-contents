from pyspark.sql import SparkSession

spark = SparkSession.builder.appName("HelloSpark").getOrCreate()

print("✅ Spark job started")
print("🔥 Spark version:", spark.version)

spark.range(5).show()

print("✅ Spark job finished")

spark.stop()
