# KafkaStream [python]

## Project Overview 
This project demonstrates an end-to-end data pipeline using Apache Kafka, Kafka Connect, and Kafka Streams deployed on Kubernetes (AKS). The pipeline reads raw data from Azure Blob Storage, processes it using Kafka Streams, and visualizes insights using KSQL.

The main goal is to build a scalable, real-time data processing system using Confluent Platform.

## Architecture Flow

    1. Data is uploaded to Azure Blob Storage
    2. Kafka Connect reads data from Blob Storage
    3. Data is published to Kafka topic expedia
    4. Kafka Streams processes and enriches the data
    5. Processed data is written to expedia_ext
    6. KSQL is used for querying and visualization


## Technical stack

    1. Cloud Platform: Azure
    2. Container Orchestration: Kubernetes (AKS)
    3. Streaming Platform: Apache Kafka (Confluent Platform)
    4. Kafka Operator: Confluent for Kubernetes
    5. Data Integration: Kafka Connect (Azure Blob Storage Source Connector)
    6. Stream Processing: Kafka Streams
    7. Query Engine: KSQLDB
    8. Containerization: Docker
    9. Infrastructure as Code: Terraform
    10. Container Registry: Azure Container Registry (ACR)


## Prerequisites

Before proceeding, ensure you have the following tools installed:

- Rancher Desktop – Required for running Kubernetes locally (alternative to Docker Desktop). Please keep it running.
- Azure CLI (az) – Used to interact with Azure services and manage resources.
- Terraform – Infrastructure as Code (IaC) tool for provisioning Azure resources.
- Helm - Helps you manage Kubernetes applications. Helm Charts help you define, install, and upgrade them.

📘 Follow the full setup instructions for [Windows environment setup](./setup-windows.md)<br>

📌 **Important Guidelines**
Please read the instructions carefully before proceeding. Follow these guidelines to avoid mistakes:

- If you see `<SOME_TEXT_HERE>`, you need to **replace this text and the brackets** with the appropriate value as described in the instructions.
- Follow the steps in order to ensure proper setup.
- Pay attention to **bolded notes**, warnings, or important highlights throughout the document.
- Clean Up Azure Resources Before Proceeding. Since you are using a **free-tier** Azure account, it’s crucial to clean up any leftover resources from previous lessons or deployments before proceeding. Free-tier accounts
have strict resource quotas, and exceeding these limits may cause deployment failures.

## 1. Create a Storage Account in Azure for Terraform State

Terraform requires a remote backend to store its state file. Follow these steps:

### **Option 1: Using Azure CLI [Recommended]**

1. **Authenticate with Azure CLI**

Run the following command to authenticate:

```bash
az login
```

💡 **Notes**:
- This will open a browser for authentication.
- If you have **multiple subscriptions**, you will be prompted to **choose one**.
- If you only have **one subscription**, it will be selected by default.
- **Please read the output carefully** to ensure you are using the correct subscription.

<!-- ![Azure Login](OutputScreenshots/1_az_login.png) -->

2. **Create a Resource Group:**

📌 **Important! Naming Rules for Azure Resources**

<details>
  <summary>👇<strong> Before proceeding, carefully review the naming rules to avoid deployment failures.</strong> 👇 [⬇️⬇️⬇️ Expand to see Naming Rules ⬇️⬇️⬇️]</summary>

### 📝 **Naming Rules for Azure Resources**
Before creating any resources, ensure that you follow **Azure's naming conventions** to avoid errors.

- **Resource names must follow specific character limits and allowed symbols** depending on the resource type.
- **Using unsupported special characters can cause deployment failures.**
- **Storage accounts, resource groups, and other Azure resources have different rules.**

🔹 **Common Rules Across Most Resources**:
- **Allowed characters:** Only **letters (A-Z, a-z)**, **numbers (0-9)**.
- **Case Sensitivity:** Most names are **lowercase only** (e.g., storage accounts).
- **Length Restrictions:** Vary by resource type (e.g., Storage accounts: **3-24 characters**).
- **No special symbols:** Avoid characters like `@`, `#`, `$`, `%`, `&`, `*`, `!`, etc.
- **Hyphens and underscores:** Some resources support them, but rules differ.

📖 **For complete naming rules, refer to the official documentation:**
🔗 [Azure Naming Rules and Restrictions](https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/resource-name-rules)

</details>

To create a Resource Group name run the command:

```bash
az group create --name <RESOURCE_GROUP_NAME> --location <AZURE_REGION>
```

<!-- ![Resource Group](OutputScreenshots/2_RG_created.png) -->


3. **Create a Storage Account:**  

⚠️  **Storage Account name, are globally unique, so you must choose a name that no other Azure user has already taken.**

```bash
az storage account create --name <STORAGE_ACCOUNT_NAME> --resource-group <RESOURCE_GROUP_NAME> --location <AZURE_REGION> --sku Standard_LRS
```  

4. **Create a Storage Container:**  

```bash
az storage container create --name <CONTAINER_NAME> --account-name <STORAGE_ACCOUNT_NAME>
```  


## 2. Get Your Azure Subscription ID 

### **Using Azure CLI**

- Retrieve it using Azure CLI:  

```bash
az account show --query id --output tsv
```

## 3. Update Terraform Configuration

Navigate into folder `terraform`. Modify `main.tf` and replace placeholders with your actual values.

- Get a Storage Account Key (`<STORAGE_ACCOUNT_KEY>`):

```bash
az storage account keys list --resource-group <RESOURCE_GROUP_NAME> --account-name <STORAGE_ACCOUNT_NAME> --query "[0].value"
```

- **Edit the backend block in `main.tf` :**

```hcl
  terraform {
    backend "azurerm" {
      resource_group_name  = "m12-kafka-rg"
      storage_account_name = "m12kafkastorage123"
      container_name       = "tfstate"
      key                  = "<STORAGE_ACCOUNT_KEY>"
    }
  }
  provider "azurerm" {
    features {}
    subscription_id = "<SUBSCRIPTION_ID>"
  }
```  

## 4. Deploy Infrastructure with Terraform

To start the deployment using Terraform scripts, you need to navigate to the `terraform` folder.

```bash
cd terraform/
```

Run the following Terraform commands:

```bash
terraform init
```  

![Terraform Init](OutputScreenshots/3_terraform_init.png)

```bash
terraform plan -out terraform.plan
```  

![Terraform Plan](OutputScreenshots/4_terraform_plan.png)

```bash
terraform apply terraform.plan
```  

![Terraform Apply](OutputScreenshots/5_terraform_apply.png)


- To see the resource group that was created by terraform (`<RESOURCE_GROUP_NAME_CREATED_BY_TERRAFORM>`) run the command:

```bash
terraform output resource_group_name
```

## 5. Verify Resource Deployment in Azure

After Terraform completes, verify that resources were created:

1. **Go to the [Azure Portal](https://portal.azure.com/)**  
2. Navigate to **Resource Groups** → **Find `<RESOURCE_GROUP_NAME_CREATED_BY_TERRAFORM>`**  
3. Check that the resources (Storage Account, Databricks, etc.) are created.  

Alternatively, check via CLI:

```bash
az resource list --resource-group <RESOURCE_GROUP_NAME_CREATED_BY_TERRAFORM> --output table
```

![Resource List](OutputScreenshots/6_reource_list.png)


## 6. Retrieve kubeconfig.yaml and Set It as Default

1. Extract `kubeconfig.yaml` from the directory `/terraform`:

First we need to recieve the current `<AKS_NAME>`,run a command:

```bash
terraform output -raw aks_name
```

Then we need to get `<RESOURCE_GROUP_NAME_CREATED_BY_TERRAFORM>`, run a commands:

```bash
terraform output resource_group_name
```

2. Set `kubeconfig.yaml` as Default for kubectl in Current Terminal Session:

Before run change the placeholders:

```bash
az aks get-credentials --resource-group <RESOURCE_GROUP_NAME_CREATED_BY_TERRAFORM> --name <AKS_NAME>
```

![Get credentials](OutputScreenshots/7_merge.png)

3. Switch to the project kubernetes namespace:

```bash
kubectl config set-context --current --namespace confluent
```

Verify Kubernetes Cluster Connectivity:

```bash
kubectl get nodes
```

![Kubectl Get Nodes](OutputScreenshots/8_kubectl_get_nodes.png)

4. Install Confluent for Kubernetes

- Add the Confluent for Kubernetes Helm repository:

```bash
helm repo add confluentinc https://packages.confluent.io/helm
helm repo update
 ```

![Helm update](OutputScreenshots/9_helm_create_and_update.png)


- Install Confluent for Kubernetes:

```bash
helm upgrade --install confluent-operator confluentinc/confluent-for-kubernetes
```

![Confluent Install](OutputScreenshots/10_confluent_install.png)

## 7. Configure and Use Azure Container Registry (ACR)

Azure Container Registry (ACR) is used to store container images before deploying them to AKS.

1. Get the `<ACR_NAME>` run the following command:

```bash
terraform output acr_login_server
```

2. Authenticate with ACR.

Change the `<ACR_NAME>` with the output from the step `1`

```bash
az acr login --name <ACR_NAME>
```

![ACR Login](OutputScreenshots/11_acr_login.png)


## 8. Build and push `azure-connector` into ACR

1. Go into folder `connectors/`, modify the Dockerfile if required.
2. ⚠️ To build the Docker image, choose the correct command based on your CPU architecture: 

    ```bash
    docker build -t <ACR_NAME>/azure-connector:latest .
    ```

    ![Docker build](OutputScreenshots/12_docker_build.png)


3. Push Docker Image to ACR:

```bash
docker push <ACR_NAME>/azure-connector
```

![Docker push](OutputScreenshots/13_docker_push.png)


4. Verify Image in ACR:

```bash
az acr repository list --name <ACR_NAME> --output table
```

![ACR repo list](OutputScreenshots/14_az_repo_list.png)


## 9.  Install Confluent Platform

- Go into `root` folder. Modify the file `confluent-platform.yaml` and replace the placeholder with actual value:

```yaml
    image:
    ⦙ application: <ACR_NAME>/azure-connector:latest
    ⦙ init: confluentinc/confluent-init-container:2.10.0
    dependencies:
```

- Install all Confluent Platform components:

```bash
kubectl apply -f confluent-platform.yaml
```

![Confluent Platform Apply](OutputScreenshots/15_confluent_apply.png)


- Install a sample producer app and topic:

```bash
kubectl apply -f producer-app-data.yaml
```

![Product app data apply](OutputScreenshots/16_producer_app_apply.png)


- Check that everything is deployed (all pods should be in the `Running` state and have a ready status of `1/1`):
It will take approximately **15–20 minutes** to set up all resources.

```bash
kubectl get pods -o wide 
```

![Initial Get pods](OutputScreenshots/17_get_pods.png)

![Running state Get pods](OutputScreenshots/18_get_pods.png)


### View Control Center

- Set up port forwarding to Control Center web UI from local machine:

    ```bash
    Start-Process powershell -WindowStyle Hidden -ArgumentList 'kubectl port-forward controlcenter-0 9021:9021 *> $null'
    ```


- Browse to Control Center: [http://localhost:9021](http://localhost:9021)

![Control Center](OutputScreenshots/19_confluent_ui.png)

## 10. Create a kafka topic

The topic should have at least 3 partitions because the azure blob storage has 3 partitions. Name the new topic: `expedia`.

- Create a connection for kafka:

    ```bash
    Start-Process powershell -WindowStyle Hidden -ArgumentList 'kubectl port-forward connect-0 8083:8083 *> $null'
    ```

- execute below command to create Kafka topic with a name 'expedia'

```bash
kubectl exec kafka-0 -c kafka -- bash -c "/usr/bin/kafka-topics --create --topic expedia --replication-factor 3 --partitions 3 --bootstrap-server kafka:9092"
```

![Topic Created](OutputScreenshots/20_topic_created.png)


## 11. Upload the data files into Azure Conatainers

1. Log in to [Azure Portal](https://portal.azure.com/)
2. Go to your STORAGE account => Data Storage => Containers

- to get actual STORAGE account name, you can run a command from the terraform folder:

```bash
terraform output storage_account_name
```

3. Choose the conatiner `data`  
4. You should see the upload button
5. Upload the `data` files here.
6. The folder structure should be like:

```bash
    <YOUR_DIR_NAME_WHERE_IS_TOPIC_LOCATED>
    └── topics
        └── <TOPIC_NAME>
            ├── partition=0
            │   └── example+0+0000000000.avro
            ├── partition=1
            │   └── example+1+0000000000.avro
            └── partition=2
                └── example+2+0000000000.avro
```

## 12. Prepare the `azure connector` configuration file

Modify the file `/terraform/azure-source-cc.json` (example file located in folder `connectors`)

- Modify Kafka Connect to read data from storage container into Kafka topic (`expedia`)
- Use this tutorial [Azure Blob Storage Source Connector for Confluent Platform](https://docs.confluent.io/kafka-connect-azure-blob-storage-source/current/index.html) & [Google Cloud Storage Source Connector for Confluent Platform](https://docs.confluent.io/kafka-connectors/gcs-source/current)
- Before uploading data into Kafka topic, please, mask time from the date field using MaskField transformer like: 2015-08-18 12:37:10 -> 0000-00-00 00:00:00. Use this tutorial [Kafka Connect MaskField](https://docs.confluent.io/kafka-connectors/transforms/current/maskfield.html)
- placeholders in the file must be updated and also add parameters for MaskField

```yaml
    "bootstrap.servers"                 = "kafka:9071"
    "topics"                            = "PUT_YOUR_TOPIC_NAME_HERE"
    "topics.dir"                        = "PUT_YOUR_DIR_NAME_WHERE_IS_TOPIC_LOCATED"
    // please add your MaskField configs here
```

Here's the masking feild that has been added.

```yaml

    "transforms": "MaskDate",
    "transforms.MaskDate.type": "org.apache.kafka.connect.transforms.MaskField$Value",
    "transforms.MaskDate.fields": "date_time",
    "transforms.MaskDate.replacement": "0000-00-00 00:00:00"
```


All configurations except `topics` and `topics.dir` were automatically generated during the execution process. These two parameters require manual updates based on the specific Kafka topic and the corresponding directory structure in the storage container.

Additionally, while the task implementation is complete, the data masking configuration (using the MaskField transformer) could be further detailed for better clarity and reproducibility.

![Masking feilds](OutputScreenshots/masking.png)



## 13. Upload the connector file through the API

- go into folder `terraform`, and run a command depends on your OS:

    ```bash
    Remove-item alias:curl
    ```

    then:

    ```bash
    curl -s -X POST -H "Content-Type:application/json" --data @azure-source-cc.json http://localhost:8083/connectors
    ```

![Remove Curl](OutputScreenshots/22_curl.png)


## 14. Verify the messages in Kafka

- Browse to Control Center: [http://localhost:9021](http://localhost:9021)

![Overview of Kafka](OutputScreenshots/21_overview_of_confluent.png)


- Go into Cluster => Topics
- Choose your topic name
- In the `messages` tab you should able to see incoming messages

## 15. Create an output kafka topic

- Create topic with 3 partitions because the topic `expedia` has 3 partitions. Name the new topic: `expedia_ext`:

```bash
kubectl exec kafka-0 -c kafka -- bash -c "/usr/bin/kafka-topics --create --topic expedia_ext --replication-factor 3 --partitions 3 --bootstrap-server kafka:9092"
```

![Exec](OutputScreenshots/27_exec.png)


## 16. Deploy Stream application

1. Go into git `root` folder
2. Modify the file `/src/main.py` if requiried. (Verify the Kafka topic names)
3. ⚠️ To build the Docker image, choose the correct command based on your CPU architecture: 
    
    ```bash
    docker build -t <ACR_NAME>/stream-app:latest .
    ```
![Docker Build](OutputScreenshots/12_docker_build.png)


4. Push Docker Image to ACR:

```bash
docker push <ACR_NAME>/stream-app:latest
```

![Docker push](OutputScreenshots/13_docker_push.png)

5. Deploy Stream Application into AKS

- modify the file `stream-app.yaml` (change the placeholder):

```yaml
    13   ⦙ ⦙ ⦙ app: kstream-app
    14   ⦙ spec:
    15   ⦙ ⦙ containers:
    16   ⦙ ⦙ ⦙ - name: kstream-app
    17   ⦙ ⦙ ⦙ ⦙ image: <ACR_NAME>/stream-app:latest
```

- deploy stream application by command:

```bash
kubectl apply -f stream-app.yaml
```

![App created](OutputScreenshots/28_app_created.png)


## 17. Verify the messages in Kafka

- Browse to Control Center: [http://localhost:9021](http://localhost:9021)
- Go into Cluster => Topics
- Choose topic name `expedia_ext`
- In the `messages` tab you should able to see messages

## 18.Visualize Data from Kafka Topic `expedia_ext` with KSQL

To work with KSQL, follow these steps:

1. Start by running the following command to access the KSQL command prompt:

```bash
kubectl exec -it ksqldb-0 -- ksql
```

You will be redirected in KSQL command promt.

2. Create a stream from `expedia_ext` topic:

```sql
    CREATE STREAM expedia_stream (
        id BIGINT,
        hotel_id BIGINT,
        stay_category VARCHAR
    ) WITH (
        KAFKA_TOPIC='expedia_ext',
        VALUE_FORMAT='JSON'
    );
```

If successful, you should see the message: `Stream created`.

![Stream created](OutputScreenshots/30_stream_created.png)

3. Create table from stream as select query:

```sql
    CREATE TABLE hotels_count AS
    SELECT
        stay_category,
        COUNT(hotel_id) AS hotels_amount,
        COUNT_DISTINCT(hotel_id) AS distinct_hotels
    FROM expedia_stream
    GROUP BY stay_category;
```

If successful, you should see the message: `Created query with ID ...`

![Query Created](OutputScreenshots/31_query_created.png)

4. Retrieve the total number of hotels (`hotel_id`) and the number of distinct hotels per category:

```sql
    SELECT * FROM hotels_count EMIT CHANGES;
```

This will return a table with results.

![Hotels count](OutputScreenshots/streaming_results_ui.png)

5. To visualize the data in the UI:

- Open Control Center [http://localhost:9021](http://localhost:9021)
- Navigate to  `Cluster` => `ksqlDB` => open the tab `Flow`

![Ksql Flow](OutputScreenshots/ksqldb_flow.png)

## Topics overview

![Topic UI](OutputScreenshots/29_topic_ui.png)

## Brokers Overview

![Broker overview](OutputScreenshots/23_broker_overview.png)

![Broker 0](OutputScreenshots/24_broker0.png)

![Broker 1](OutputScreenshots/25_broker1.png)

![Broker 2](OutputScreenshots/26_broker2.png)


## Expedia Results

![Expedia Results](OutputScreenshots/expedia_ext_results_ui.png)


## 19. Destroy Infrastructure (Required Step)

After completing all steps, **destroy the infrastructure** to clean up all deployed resources.

⚠️ **Warning:** This action is **irreversible**. Running the command below will **delete all infrastructure components** created in previous steps.

To remove all deployed resources, run:

- Clean Kubernetes Resources run from the git `root` folder:

```bash
kubectl delete -f producer-app-data.yaml
```

```bash
kubectl delete -f confluent-platform.yaml
```

```bash
helm uninstall confluent-operator
```

- To remove all Azure deployed resources, run from the `terraform` folder:

```bash
terraform destroy
```

![Terraform destroy](OutputScreenshots/34_terraform_destroy.png)


### Tasks Completed / Achievements
    1. Provisioned Azure infrastructure using Terraform
    2. Uploaded dataset to Azure Blob Storage
    3. Configured Kafka Connect with Azure Blob Source Connector
    4. Implemented MaskField transformation
    5. Successfully ingested data into Kafka topic (expedia)
    6. Built and deployed Kafka Streams application
    7. Processed and categorized stay durations
    8. Generated enriched topic (expedia_ext)
    9. Executed KSQL queries for analytics
    10. Visualized streaming data in Control Center
    11. Deployed all components on Kubernetes using Confluent Operator