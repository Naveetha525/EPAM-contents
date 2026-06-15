
---

# **Databricks ETL Pipeline – Bronze → Silver → Gold**

---

## **1. Project Overview**

This project demonstrates a **medallion architecture ETL pipeline** in Databricks, processing **Expedia hotel booking and hotel weather data**.

**Layers Implemented:**

1. **Bronze:** Raw ingested data from ADLS, with sensitive fields encrypted.
2. **Silver:** Cleaned and transformed data, PII encrypted before storage.
3. **Gold:** Aggregated insights for analytics, PII unencrypted for learning purposes.

**Tools Used:**

* Azure Databricks (DBR 17.3 LTS)
* PySpark
* Delta Lake
* Azure Data Lake Storage Gen2 (ADLS)
* Custom Python encryption/decryption library deployed as `.whl`

**Project Flow:**
`01_create_metadata → 02_load_bronze_data → 03_bronze_to_silver → 04_silver_to_gold`

---
# **Launching Databricks Workspace from Azure**

 ![Databricks Workspace Welcome Page](Output_screenshots/Databricks_Welcome_page.png)

## **2. Project Structure**

```
m07_sparksql_python_azure/
│
├─ 01_create_metadata.ipynb
├─ 02_load_bronze_data.ipynb
├─ 03_bronze_to_silver.ipynb
├─ 04_silver_to_gold.ipynb
├─ utils/
│   ├─ __init__.py
│   ├─ utils_encryption.py
├─ setup.py
└─ README.md
```

**Note:** `utils/` contains the encryption/decryption code.

---

## **3. Step 1: Metadata Creation**

* Notebook: `01_create_metadata`
* Tasks:

  * Create paths for Bronze, Silver, and Gold Delta tables.
  * Define table schemas and configuration parameters for Azure Data Lake Storage (ADLS).

  ```python
  spark.sql("CREATE SCHEMA IF NOT EXISTS spark_catalog.bronze")
  spark.sql("CREATE SCHEMA IF NOT EXISTS spark_catalog.silver")
  spark.sql("CREATE SCHEMA IF NOT EXISTS spark_catalog.gold")
  ```

  ![Schema Creation](Output_screenshots/01_Schema_creation.png)

---

## **4. Step 2: Load Bronze Data**

* Notebook: `02_load_bronze_data`
* Tasks:

  1. Read **Expedia raw CSV** and **Hotel Weather CSV** from ADLS.
  2. Encrypt sensitive fields (PII) using `encrypt_df` function.

  ```python
  # Reading Path 
    BASE_PATH = "abfss://data@stdevwesteuroperkhf.dfs.core.windows.net"

    EXPEDIA_SRC_PATH = f"{BASE_PATH}/expedia"
    HOTEL_WEATHER_SRC_PATH = f"{BASE_PATH}/hotel-weather"

    BRONZE_EXPEDIA_PATH = f"{BASE_PATH}/bronze/expedia"
    BRONZE_HOTEL_WEATHER_PATH = f"{BASE_PATH}/bronze/hotel_weather"
  ```

  ## Encryption Applied on PII Columns

![Encryption code](Output_screenshots/02_enc_dec_file_creation.png)

     * Expedia PII: `user_location_country, user_location_region, user_location_city`
     * Hotel PII: `name`
  3. Write encrypted data as **Bronze Delta tables**:

     * `expedia_raw`
     * `hotel_weather_raw`

**Code Example:**

```python
# Bronze table paths
BRONZE_EXPEDIA_PATH = "abfss://data@stdevwesteuroperkhf.dfs.core.windows.net/bronze/expedia_raw"
BRONZE_HOTEL_PATH = "abfss://data@stdevwesteuroperkhf.dfs.core.windows.net/bronze/hotel_weather_raw"

# Write to Bronze Delta
expedia_encrypted_df.write.format("delta").mode("overwrite").save(BRONZE_EXPEDIA_PATH)
hotel_encrypted_df.write.format("delta").mode("overwrite").save(BRONZE_HOTEL_PATH)
```

## Bronze Delta Output

# Expedia Bronze Delta Output

![Bronze Expedia](Output_screenshots/07_encrypted_expedia.png)


# Hotel Bronze Delta Output

![Bronze Hotel](Output_screenshots/06_hotel-weather_encrypted.png)

**Encryption Key Notice**

For assignment purposes, a temporary secret key was hardcoded to implement AES encryption:

```python
SECRET_KEY = "<Original key goes here>"
```

This key was used only to satisfy the task requirement during development and has been removed before pushing the project to GitHub.

No sensitive credentials are stored in this repository.
---

## **5. Step 3: Bronze → Silver Transformation**

* Notebook: `03_bronze_to_silver`
* Tasks:

  1. Read Bronze Delta tables.
  2. Decrypt PII fields in-flight using `decrypt_df`.
  3. Apply **basic transformations**:

     * Trim whitespace: `trim(col("column"))`
     * Standardize date formats: `to_timestamp(col("date_column"))`
     * Cast types: `col("col_name").cast(IntegerType())`
     * Replace blanks with nulls: `nullif(col("col"), "")`
     * Rename columns if needed
     * Remove nulls in critical fields
     * Remove duplicates using `.distinct()`
  4. Encrypt PII fields before writing to Silver tables:

     * `expedia_processed`
     * `hotel_weather_processed`
  
  ## **Apply Basic Transformations**
  Trim & Clean Columns
  ```python
    from pyspark.sql.functions import trim, to_timestamp, nullif

    expedia_cleaned = (
        expedia_decrypted
        .withColumn("user_location_city", trim(col("user_location_city")))
        .withColumn("srch_ci", to_timestamp(col("srch_ci")))
        .withColumn("srch_co", to_timestamp(col("srch_co")))
        .withColumn("srch_adults_cnt", col("srch_adults_cnt").cast(IntegerType()))
        .withColumn("user_location_city", nullif(col("user_location_city"), ""))
        .dropna(subset=["srch_ci", "srch_co"])
        .distinct()
    )
  ```

Re-Encrypt Before Writing Silver
```python
    from encryption_utils import encrypt_df

    expedia_processed = encrypt_df(
        expedia_cleaned,
        ["user_location_country", "user_location_region", "user_location_city"]
    )

    hotel_weather_processed = encrypt_df(
        hotel_weather_cleaned,
        ["name", "address"]
    )
  ```
Write Silver Delta Tables

```python
  SILVER_EXPEDIA_PATH = "abfss://silver@<storage-account>.dfs.core.windows.net/expedia_processed"
  SILVER_HOTEL_WEATHER_PATH = "abfss://silver@<storage-account>.dfs.core.windows.net/hotel_weather_processed"

  expedia_processed.write \
      .format("delta") \
      .mode("overwrite") \
      .save(SILVER_EXPEDIA_PATH)

  hotel_weather_processed.write \
      .format("delta") \
      .mode("overwrite") \
      .save(SILVER_HOTEL_WEATHER_PATH)
```

## Silver Layer Output

![Silver Output](Output_screenshots/13_silver_file_output.png)

---

## **6. Step 4: Silver → Gold Aggregations**

* Notebook: `04_silver_to_gold`

## Gold Layer – Aggregated Results

# Row count of silver layer tables

![Gold Results](Output_screenshots/15_row_count_after_silver_execution.png)

* Tasks:

  1. Read Silver Delta tables.
  2. Decrypt PII fields in-flight.
  3. **Perform calculations:**

     * **Top 10 Hotels with Maximum Temperature Difference per Month**

```python
from pyspark.sql.functions import col, month, max as spark_max, min as spark_min, desc

# Extract month and join
expedia_silver_df = expedia_silver_df.withColumn("checkin_month", month(col("srch_ci")))
joined_df = expedia_silver_df.alias("exp").join(hotel_silver_df.alias("hot"), col("exp.hotel_id") == col("hot.id"), "inner")

# Calculate temp difference
temp_diff_df = joined_df.groupBy("hotel_id", "hot.name", "checkin_month") \
    .agg((spark_max(col("avg_tmpr_c")) - spark_min(col("avg_tmpr_c"))).alias("temp_diff_c")) \
    .orderBy(desc("temp_diff_c"))

top_10_temp_diff_monthly = temp_diff_df.limit(10)
top_10_temp_diff_monthly.show()
```

![Top 10 Temperature difference monthly](Output_screenshots/16_top_10_temp_diff.png)

* **Top 10 Most Visited Hotels per Month:**

```python
busiest_hotels_df = expedia_silver_df.groupBy("hotel_id", "checkin_month") \
    .count() \
    .orderBy(desc("count"))

top_10_busiest_hotels_monthly = busiest_hotels_df.limit(10)
```

![Top 10 Busiest Hotels monthly](Output_screenshots/17_top_10_most_visited_hotels.png)


* **Weather Trend for Extended Stays (>7 days):**

  * Calculate difference between first and last day temperatures.
  * Calculate average temperature during the stay.

  ![Top 10 Busiest Hotels monthly](Output_screenshots/18_weather_trends.png)


**Gold Tables Written:**

* `top_10_temp_diff_monthly`
* `top_10_busiest_hotels_monthly`
* `weather_trend_extended_stay`

---

![Output folders in cloud container](Output_screenshots/21_output_folders_written_in_cloud_container.png)

## **7. Step 5: Databricks Workflow / Job Orchestration**

* **Create a Databricks Job:**

  * Add tasks in this order:

    1. `01_create_metadata` → no dependencies
    2. `02_load_bronze_data` → depends on `01_create_metadata`
    3. `03_bronze_to_silver` → depends on `02_load_bronze_data`
    4. `04_silver_to_gold` → depends on `03_bronze_to_silver`
  * Attach **cluster** to job.
  * Enable **notifications** on failure and success.

![Tasks creation in Databricks](Output_screenshots/19_running_3rd_notebook.png)


* **Run the workflow manually:**

  * Click **Run Now** → monitor task statuses → ensure all tasks succeed.

---

## **8. Step 6: Encryption/Decryption Library Deployment**

* The encryption/decryption class is **packaged as a `.whl` file** and installed on the cluster:

  1. Create `setup.py` in project root.
  2. Run:

```powershell
python -m pip install --upgrade pip setuptools wheel
python setup.py bdist_wheel
```

3. Upload the generated `.whl` file to Databricks cluster → **Libraries → Install New → Upload**.
4. Show a sample import in a notebook:

```python
from utils.utils_encryption import encrypt_df, decrypt_df
```

---

## **9. Verification**

* **Gold tables verification** using `.show()`:

```python
spark.read.format("delta").load("<gold_table_path>").show(10, truncate=False)
```

* Took screenshots for **homework submission**:

  * Bronze, Silver, Gold tables
  * Job workflow run status
  * Installed `.whl` library

---

## **10. Notes / Observations**

* **PII Encryption:** Done in Bronze → Silver layers, but **not encrypted in Gold** for visibility.
* **Cluster Type:** `Standard_D4ds_v4`, 8 workers, DBR 17.3 LTS.
* **Tools:** PySpark SQL functions (`trim`, `to_timestamp`, `cast`, `nullif`, `distinct`) used extensively.
* **Expected Results:**

  * All tables processed successfully through medallion architecture.
  * Workflow orchestrated via Databricks Jobs.
  * Encryption class packaged and deployed as `.whl`.

---

## **11. Successful execution of jobs**

  ![Successful execution of jobs in databricks](Output_screenshots/20_succeeded_run.png)


---

##  **Evaluation Criteria Covered**

| Criteria                     | How Addressed                                             |
| ---------------------------- | --------------------------------------------------------- |
| Application working          | Bronze → Silver → Gold ETL pipeline executed successfully |
| Workflow pipeline            | Databricks Job orchestrates all notebooks sequentially    |
| Encryption/Decryption `.whl` | Packaged and installed on cluster                         |
| Code quality                 | Clean PySpark code with comments and transformations      |
| Screenshots & Documentation  | README includes placeholders for all screenshots          |
| Code well-documented         | Each notebook includes comments and explanations          |




