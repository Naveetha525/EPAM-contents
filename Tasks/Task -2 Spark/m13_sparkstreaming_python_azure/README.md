
#  Hotel Weather Data Engineering Project

### Medallion Architecture with Spark Structured Streaming (Bronze → Silver → Gold)

---

##  Project Overview

This project implements a **real-time data engineering pipeline** using:

* Apache Spark Structured Streaming
* Delta Lake
* Databricks
* Auto Loader
* Medallion Architecture (Bronze → Silver → Gold)
* Encryption/Decryption Utility packaged as `.whl`

The system processes **hotel and weather data (2016 & 2017)** in real time and builds a dashboard showing weather trends for the **Top 5 cities by number of reported hotels**.

---

#  Architecture

## 🔹 Medallion Architecture

```
Cloud Storage (2016 & 2017 Data)
            ↓
        Bronze Layer
 (Raw Ingested + Encrypted)
            ↓
        Silver Layer
 (Cleaned + Decrypted + Transformed)
            ↓
        Gold Layer
 (Aggregated Business Metrics)
            ↓
        Databricks Dashboard
```

---

##  Architecture Diagram

![Architecture](Output_Screenshots/02_Architecture_diagram.png)

---

#  Bronze Layer – Raw Streaming Ingestion

### 🔹 Auto Loader Ingestion

```python
    hotel_weather_df = spark.readStream \
        .format("cloudFiles") \
        .option("cloudFiles.format", "parquet") \
        .option("cloudFiles.schemaLocation", SCHEMA_LOCATION) \
        .load(HOTEL_WEATHER_SRC_PATH)
```

### 🔹 Encryption of PII Columns

```python
    pii_columns = ["name", "city", "country", "address"]

    encrypted_df = encrypt_df(hotel_weather_df, pii_columns)
```

### 🔹 Write to Bronze Delta Table

```python
    query = encrypted_df.writeStream \
        .format("delta") \
        .option("checkpointLocation", CHECKPOINT_PATH) \
        .outputMode("append") \
        .trigger(processingTime="30 seconds") \
        .toTable("bronze_expedia_stream")
```

###  Bronze Table Screenshot

![Bronze Table](Output_Screenshots/14_wrote_encrypted_Data_to_Bronze_Cloud.png)

---

#  Silver Layer – Cleaned & Transformed Data

### 🔹 Reading Bronze table

```python
        # Read from Bronze data
        bronze_stream_df = spark.readStream \
            .format("delta") \
            .load(BRONZE_PATH)
```

### 🔹 Decrypting of Bronze data

```python
    # Decrypt PII
    decrypted_df = decrypt_df(
        bronze_stream_df,
        ["name", "city", "country","address"]
)
```

### 🔹 Tranformations of the data

```python
        # Transformation of data
        from pyspark.sql.functions import (
            trim, col, to_date, when
        )

        transformed_df = (
            decrypted_df
            
            # 1️⃣ Trim whitespace
            .withColumn("name", trim(col("name")))
            .withColumn("city", trim(col("city")))
            .withColumn("country", trim(col("country")))
            
            # 2️⃣ Replace blanks with null
            .withColumn("name", when(col("name") == "", None).otherwise(col("name")))
            .withColumn("city", when(col("city") == "", None).otherwise(col("city")))
            .withColumn("country", when(col("country") == "", None).otherwise(col("country")))
            
            # 3️⃣ Standardize date format
            .withColumn("wthr_date", to_date(col("wthr_date"), "yyyy-MM-dd"))
            
            # 4️⃣ Cast data types
            .withColumn("avg_tmpr_c", col("avg_tmpr_c").cast("double"))
            .withColumn("avg_tmpr_f", col("avg_tmpr_f").cast("double"))
            
            # 5️⃣ Remove records with null in critical fields
            .filter(
                col("id").isNotNull() &
                col("wthr_date").isNotNull()
            )
            
            # 6️⃣ Remove duplicates (Streaming safe)
            .dropDuplicates(["id", "wthr_date"])
        )

```
###  Transformed data Screenshot


![Display of transformed data](Output_Screenshots/17_displayed_transform_data.png)


### 🔹 Encrypting before writing to silver

```python
    # Encrypt PII
    pii_columns = ["name", "city", "country", "address"]

    encrypted_transformed_df = encrypt_df(transformed_df, pii_columns)

```
### 🔹 Write to Silver Table

```python
silver_query = (
    encrypted_transformed_df
        .writeStream
        .format("delta")
        .outputMode("append")
        .option("checkpointLocation", "/mnt/checkpoints/hotel_weather_silver")
        .toTable("hotel_weather_silver")
)

```

---

#  Gold Layer – Aggregated Metrics

### 🔹 Reading data from Silver 

```python
    SILVER_PATH = "abfss://data@stdevwesteuropeqxgg.dfs.core.windows.net/silver/hotel_weather_silver"

    silver_df = spark.readStream \
        .format("delta") \
        .load(SILVER_PATH)

```
![Data read from silver](Output_Screenshots/18_read_silver_data.png)


### 🔹 Aggregation Logic

```python
# Aggregation code
    from pyspark.sql.functions import approx_count_distinct, avg, max, min, col

    gold_df = decrypted_silver_df.groupBy(
        "country",
        "city",
        "wthr_date"
    ).agg(
        approx_count_distinct("id").alias("distinct_hotels"),
        avg("avg_tmpr_c").alias("avg_temperature"),
        max("avg_tmpr_c").alias("max_temperature"),
        min("avg_tmpr_c").alias("min_temperature")
    ).withColumn(
        "temperature_difference",
        col("max_temperature") - col("min_temperature")
    )
```

### 🔹 Write to Gold Table

```python
    gold_query = gold_df.writeStream \
        .format("delta") \
        .outputMode("complete") \
        .option("checkpointLocation", "/mnt/checkpoints/gold_hotel_weather") \
        .toTable("hotel_weather_metrics")

```

###  Gold Table Screenshot

![Gold Table](Output_Screenshots/19_outputs_written_to_gold.png)

---

#  Real-Time Streaming Execution

All layers run continuously in real-time.

###  Streaming Graph Screenshot


##  Bronze Streaming Graph Before 2017

![Bronze Streaming Graph Before 2017](Output_Screenshots/graph_of_bronze_layer_before2017.png)


##  Silver Streaming Graph Before 2017

![Silver Streaming Graph Before 2017](Output_Screenshots/graph_of_silver_layer_before2017.png)


##  Gold Streaming Graph Before 2017

![Gold Streaming Graph Before 2017](Output_Screenshots/graph_of_gold_layer_before2017.png)


##  Bronze Streaming Graph After 2017

![Bronze Streaming Graph After 2017](Output_Screenshots/20_bronze_writestream_after2017.png)


##  Silver Streaming Graph After 2017

![Silver Streaming Graph After 2017](Output_Screenshots/21_bronze_to_silver_after2017.png)


##  Gold Streaming Graph After 2017

![Gold Streaming Graph After 2017](Output_Screenshots/22_writestream_on_gold_after_2017.png)


When 2017 data was uploaded, the pipeline automatically processed new files without restart.

---

#  Dashboard – Top 5 Cities Weather Metrics

## 🔹 Batch Mode Dashboard (No Streaming Used)

Gold table is queried in batch:

```python
gold_df = spark.table("hotel_weather_metrics")
```

## 🔹 Top 5 Cities Identification

```python
from pyspark.sql.functions import sum as _sum, desc

top5_cities = (
    gold_df
        .groupBy("country", "city")
        .agg(_sum("distinct_hotels").alias("total_hotels"))
        .orderBy(desc("total_hotels"))
        .limit(5)
)
```

## 🔹 Example Dataset for One City (Paris)

```python
city1_df = (
    gold_df
        .filter((col("city") == "Paris") & (col("country") == "FR"))
        .select(
            col("wthr_date"),
            col("distinct_hotels").alias("number_of_reported_hotels"),
            col("avg_temperature").alias("avg_tmpr_c"),
            col("max_temperature").alias("max_tmpr_c"),
            col("min_temperature").alias("min_tmpr_c")
        )
        .orderBy("wthr_date")
)

display(city1_df)
```

---

##  Dashboard Visualizations

Each chart includes:

* X-axis: `wthr_date`
* Y-axis:

  * number_of_reported_hotels
  * avg_tmpr_c
  * max_tmpr_c
  * min_tmpr_c


###  Graphs for top 5 cities

![Graph for Paris](Output_Screenshots/31_Paris_Graph.png)

![Graph for London](Output_Screenshots/32_London_graph.png)

![Graph for Barcelona](Output_Screenshots/33_Barcelona_graph.png)

![Graph for Milan](Output_Screenshots/34_Milan_Graph.png)

![Graph for Amsterdam](Output_Screenshots/35_amsterdam_graph.png)


---

#  Encryption Utility – Packaged as .whl

A reusable encryption utility was implemented and packaged as a wheel file.


###  Wheel Installation

* Installed on cluster via Libraries → Upload
* Cluster restarted
* Successfully imported in notebook

###  Wheel Installed Screenshot

![Wheel Installed](Output_Screenshots/04_wheel_file_as_library.png)

---

#  Key Features Implemented

✔ Auto Loader with schema inference
✔ Schema enforcement & evolution
✔ Streaming Bronze → Silver → Gold
✔ Delta Lake format
✔ Checkpointing
✔ Encryption & Decryption utility
✔ Real-time ingestion of 2016 & 2017 data
✔ Batch-mode dashboard
✔ 5 separate city visualizations
✔ Production-style medallion architecture

---

#  Output folders creation in cloud

![Output folders in cloud storage](Output_Screenshots/29_schema_creation_in_cloud.png)

## Setting up base path 
```python

    BASE_PATH = "abfss://data@stdevwesteuropeqxgg.dfs.core.windows.net"

    HOTEL_WEATHER_SRC_PATH = f"{BASE_PATH}/hotel-weather"
    BRONZE_PATH = f"{BASE_PATH}/bronze/hotel_weather"
    CHECKPOINT_PATH = f"{BASE_PATH}/checkpoints/hotel_weather"
    SCHEMA_LOCATION = f"{BASE_PATH}/checkpoints/schema/hotel_weather"
```

![Checkpoints creation in cloud storage](Output_Screenshots/29_schema_creation_in_cloud.png)


## Terraform Destroy after completing all tasks

![Terraform Destroy](Output_Screenshots/36_terraform_destroy.png)

---


✔ Auto Loader with schema inference
✔ Schema enforcement & evolution
✔ Streaming Bronze → Silver → Gold
✔ Delta Lake format
✔ Checkpointing
✔ Encryption & Decryption utility
✔ Real-time ingestion of 2016 & 2017 data
✔ Batch-mode dashboard
✔ 5 separate city visualizations
✔ Production-style medallion architecture

---


#  Validation

* Streaming pipeline runs continuously
* 2017 data auto-processed without restart
* Gold table updates in real-time
* Dashboard reflects updated metrics
* End-to-end execution successful

---

#  Repository Contents

```
/notebooks
  - 01_create_metadata
  - 02_load_bronze_data
  - 03_bronze_to_silver
  - 04_silver_to_gold
  - 05_dashboard


/encryption_utils
  - 00_encryption_utils.py
  - setup.py
  - __init__.py

/Output Screenshots
```



#  Final Outcome

The pipeline successfully processes hotel and weather data in real time using a Medallion Architecture and visualizes insights through a professional Databricks dashboard.

---



