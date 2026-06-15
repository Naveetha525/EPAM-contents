import os, sys, traceback
from pyspark.sql import SparkSession

print("=== ENV CHECK ===")
print("Python:", sys.version)
print("PYSPARK_PYTHON:", os.environ.get("PYSPARK_PYTHON"))
print("PYSPARK_DRIVER_PYTHON:", os.environ.get("PYSPARK_DRIVER_PYTHON"))
print("JAVA_HOME:", os.environ.get("JAVA_HOME"))
try:
    import pyspark
    print("PySpark:", pyspark.__version__)
except Exception as e:
    print("PySpark import failed:", e)

print("\n=== START SPARK ===")
try:
    spark = SparkSession.builder.appName("sanity").getOrCreate()
    print("Spark version:", spark.version)
    print("Collect:", spark.range(1,5).collect())
    spark.stop()
    print("OK ✅")
except Exception as e:
    print("FAILED ❌")
    traceback.print_exc()
    sys.exit(1)