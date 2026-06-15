# Spark ETL on Azure Kubernetes Service (AKS)

##  Project Overview

This project implements an **end-to-end Spark ETL pipeline** deployed on **Azure Kubernetes Service (AKS)**.

The pipeline:

* Ingests weather and hotels datasets from Azure Storage
* Enriches missing geospatial data using OpenCage API
* Generates geospatial indexes (Geohash)
* Performs spatial joins
* Encrypts Personally Identifiable Information (PII)
* Writes optimized partitioned Parquet output
* Runs in a containerized Spark-on-Kubernetes environment

The infrastructure is provisioned using **Terraform**, and the application is containerized using **Docker**.

---
#  1. Project Architecture

## High-Level Architecture

```
                +---------------------------+
                |        Terraform          |
                | (Infrastructure as Code)  |
                +------------+--------------+
                             |
                             v
                +---------------------------+
                |   Azure Resource Group    |
                +---------------------------+
                             |
     -------------------------------------------------------
     |                        |                           |
     v                        v                           v
+-----------+        +----------------+           +----------------+
|   AKS     |        | Azure Storage  |           |  Azure ACR     |
| (Spark)   |        | (Blob/ADLS)    |           | (Docker Images)|
+-----------+        +----------------+           +----------------+
     |                        |
     |                        |
     v                        v
+-------------------------------------------------------------+
|                    Spark ETL Pipeline                       |
|-------------------------------------------------------------|
| 1. Read Hotels & Weather                                   |
| 2. Fill Missing Coordinates (OpenCage API)                 |
| 3. Generate Geohash                                        |
| 4. Weather ↔ Hotels Left Join                              |
| 5. Encrypt PII Fields                                      |
| 6. Write Partitioned Parquet Output                        |
+-------------------------------------------------------------+
```

---

## 2. Deployment of Infrastructure

The infrastructure required for this project is provisioned using **Terraform**.
Terraform scripts in this repository create and configure the following Azure resources:

* Resource Group
* Azure Kubernetes Service (AKS)
* Azure Storage Account
* Blob Containers required for input and output data
* Azure Container Registry (ACR) (if applicable)

### Steps to Deploy Infrastructure

1. Navigate to the Terraform directory:

   ```bash
   cd terraform
   ```

2. Initialize Terraform:

   ```bash
   terraform init
   ```

3. Review the execution plan:

   ```bash
   terraform plan
   ```

4. Apply the configuration:

   ```bash
   terraform apply
   ```

5. After successful execution, note down:

   * Storage Account name
   * Container names
   * AKS cluster name
   * Resource Group

These values are used later while configuring and submitting the Spark job.


### Terraform Deployment Screenshots

**Azure Login & Terraform Init**
![Azure Login](Output_Screenshots/01_azure_login.png)

**Docker Build**
![Docker Build](Output_Screenshots/02_docker_build.png)

**Docker Push**
![Docker Push](Output_Screenshots/03_docker_push.png)

---

## 3. Data Preparation

1. Download the dataset archive:

   ```
   m06sparkbasics.zip
   ```

2. Extract the contents locally:

   ```bash
   unzip m06sparkbasics.zip
   ```

3. Upload the extracted datasets (weather and hotels data) into the **Azure Storage Account** created via Terraform, under the appropriate blob container (e.g., `data` or `input`).

   Example using Azure CLI:

   ```bash
   az storage blob upload-batch \
     --account-name <storage-account-name> \
     --destination <container-name> \
     --source <local-data-folder>
   ```

The uploaded data serves as the input for the Spark ETL job.

---

## 4. Data Flow

1. Raw data uploaded to Azure Storage
2. Spark job reads data from cloud storage
3. Missing coordinates enriched via OpenCage API
4. Geohash (precision=4) generated
5. Weather and Hotels joined using Geohash
6. PII fields encrypted
7. Final output written as partitioned Parquet

---

## 5. Implement Spark ETL Job

### Reading Data from Cloud Storage

The Spark job is configured to read data directly from Azure Blob Storage.
Required dependencies are added to enable Spark–Azure connectivity:

* `hadoop-azure`
* `azure-storage`

Example Spark configuration (Azure – Python):

```python
spark.conf.set(
  "fs.azure.account.key.<storage-account-name>.blob.core.windows.net",
  "<storage-access-key>"
)
```

---

#  4. Spark ETL Pipeline Implementation

## 🔹 4.1 Reading Data from Azure Storage

Spark connects to Azure using Hadoop Azure connector.

Example configuration:

```python
spark.conf.set(
  "fs.azure.account.key.<storage-account>.blob.core.windows.net",
  "<storage-access-key>"
)
```

### Data Processing Screenshots

**Check Nulls**
![Check Nulls](Output_Screenshots/04_check_nulls.png)


---

## 🔹 4.2 Handling Missing Coordinates

Problem:
Some hotels contain NULL latitude or longitude.

Solution:

* Identify missing rows
* Deduplicate city-country combinations
* Call OpenCage Geocoding API
* Batch process safely to avoid OOM
* Update missing coordinates

Design Highlights:

* Modular API client
* Rate limiting implemented
* API key injected via environment variable
* No secrets hardcoded

API Request count 

```python
def get_lat_long(city, country):
    """
    Calls OpenCage Geocoding API and returns (lat, lng)
    """
    if not OPENCAGE_API_KEY:
        return None, None

    if not city or not country:
        return None, None

    url = "https://api.opencagedata.com/geocode/v1/json"
    params = {
        "q": f"{city}, {country}",
        "key": OPENCAGE_API_KEY,
        "limit": 1
    }

    try:
        response = requests.get(url, params=params, timeout=10)
        data = response.json()

        if data.get("results"):
            geometry = data["results"][0]["geometry"]
            return geometry.get("lat"), geometry.get("lng")

    except Exception:
        pass

    time.sleep(1)  # Respect API rate limits
    return None, None
```

**API Request Count**
![API Requests](Output_Screenshots/05_API_requests_count.png)

**Fill Missing Coordinates**
![Fill Coordinates](Output_Screenshots/07_fill_missing_coords_hotels.png)

---

## 🔹 4.3 Geohash Generation

A 4-character Geohash is generated from latitude and longitude.

Why Geohash?

* Enables spatial indexing
* Reduces join complexity
* Allows grouping by geographic region

Implementation:

* Custom geohash utility
* Wrapped inside Spark UDF
* Added as new column

**Generate Geohash for Hotels**
![Geohash Hotels](Output_Screenshots/08_generating_geohash_for_hotels.png)


**Generate Geohash for Weather**
![Geohash Weather](Output_Screenshots/09_generating_geohash_for_weather.png)

---

## 🔹 4.4 Weather–Hotels Spatial Join

Join Type: **Left Join**

Join Key: `geohash_4`

This ensures:

* All hotels retained
* Weather data matched spatially
* Idempotent logic (no duplicates)

Join Two tables

```python
# -----------------------------
# LEFT JOIN (HOTELS = LEFT TABLE)
# -----------------------------
joined_df = hotels_df.join(
    weather_df,
    on="geohash_4",
    how="left"
)
```

**Columns for Join**
![Columns Join](Output_Screenshots/10_columns_for_join.png)


**Joined Weather-Hotels**
![Joined Data](Output_Screenshots/11_joined_weather_hotels.png)

---

##  4.5 Encrypting PII Fields

Sensitive columns:

* Name
* Address
* Phone
* Email

Encryption Design:

* AES encryption
* Implemented in reusable `PIIEncryptor` class
* Accepts DataFrame + column list
* Preserves original schema

Security Best Practices:

* Encryption key NOT committed
* Key injected via environment variable
* Modular encryption layer


Encrypting the columns

```python
encrypted_df = PIIEncryptor.encrypt_columns(
    df=df,
    columns=PII_COLUMNS
)

print("PII encryption completed successfully")
```

**Encrypted Weather-Hotels**
![Encrypted Data](Output_Screenshots/12_encrypted_weather_hotels.png)

---

##  4.6 Writing Final Output

Output format: **Parquet**

Why Parquet?

* Columnar format
* Efficient compression
* Optimized for analytics

Data is:

* Partitioned (year/month/day for weather)
* Repartitioned before write
* Overwritten safely

**Output Written to Cloud**
![Output on Cloud](Output_Screenshots/06_output_written_on_cloud.png)

---

#  5. Unit Testing

Unit tests are implemented using `pytest`.

Test Coverage:

* Geohash generation accuracy
* Encryption logic validation
* API enrichment correctness
* Join logic validation

Local Spark session is used for testing.

Example:

```bash
pytest tests/
```

---

#  6. Local Development & Testing

The Spark job is developed locally using:

* Local Spark installation
* Python virtual environment
* Sample datasets
* Local `spark-submit`

Advantages:

* Faster debugging
* Reduced cloud cost
* Rapid iteration

---

#  7. Docker Containerization

## Build Docker Image

```bash
docker build -t <acr-name>.azurecr.io/spark-etl:latest .
```

## Push to ACR

```bash
docker push <acr-name>.azurecr.io/spark-etl:latest
```

---

#  8. Running Spark on AKS

Submit Spark job to Kubernetes cluster:

```bash
spark-submit `
    --master k8s://https://<k8s-apiserver-host>:<k8s-apiserver-port> `
    --deploy-mode cluster `
    --name sparkbasics `
    --conf spark.kubernetes.container.image=<ACR_NAME>/spark-python-06:latest `
    --conf spark.kubernetes.driver.request.cores=500m `
    --conf spark.kubernetes.driver.request.memory=500m `
    --conf spark.kubernetes.executor.request.memory=500m `
    --conf spark.kubernetes.executor.request.cores=500m `
    --conf spark.kubernetes.namespace=default `
    --conf spark.kubernetes.authenticate.driver.serviceAccountName=spark `
    --conf spark.kubernetes.driver.pod.name=spark-driver `
    --conf spark.kubernetes.executor.instances=1 `
    --conf spark.pyspark.python=python3 `
    --conf spark.pyspark.driver.python=python3 `
    --py-files local:///opt/<YOUR_PYTHON_EGG_FILE_NAME> `
    local:///opt/src/main/python/<YOUR_PYTHON_PROJECT_FILE_PY>

```

---

#  Performance Optimizations

* Batch API calls
* Deduplicated geocoding
* Repartition before write
* Partitioned Parquet storage
* Controlled shuffle partitions
* Memory configuration tuning

---

#  Security Considerations

* No secrets in repository
* API key via environment variable
* AES encryption for PII
* Secure ADLS access
* Separation of infrastructure and application layers

---

#  Expected Results

The Spark ETL job:

* Reads weather and hotels data
* Enriches missing coordinates
* Generates geohash
* Performs spatial left join
* Encrypts PII
* Writes optimized partitioned Parquet
* Runs successfully on AKS


* Unit tests validate all critical functionality

* Job runs successfully on Kubernetes (AKS)

* Repository includes:

  * Terraform scripts
  * Docker configuration
  * Spark source code
  * Unit tests
  * Fully documented README with screenshots and comments
  
---

### Output & Cleanup Screenshots

**Creation of Output Folder**
![Output Folder](Output_Screenshots/13_creation_of_output_folder.png)


**Terraform Destroy**
![Terraform Destroy](Output_Screenshots/14_terraform_destroy.png)


**Docker Images**
![Docker Images](Output_Screenshots/15_docker_images.png)

---

#  Key Engineering Concepts Demonstrated

* Infrastructure as Code (Terraform)
* Spark on Kubernetes
* Cloud-native ETL
* Geospatial processing
* API integration
* Data encryption
* Partitioned data lake design
* Containerized big data workloads
* Modular architecture
* Secure secret management

 ## Conclusion

This project demonstrates a complete cloud-native Spark ETL pipeline deployed on Azure Kubernetes Service, integrating infrastructure automation, geospatial enrichment, secure PII handling, and optimized distributed processing.






















