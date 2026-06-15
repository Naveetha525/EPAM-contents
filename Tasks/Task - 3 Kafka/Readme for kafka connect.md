Perfect, Naveetha!  
Here is a **clean, professional, submission‑ready README.md template** tailored exactly for your Kafka Connect + Azure + Confluent Platform assignment.

You can **copy → paste → fill in your values + screenshots**, and your submission will look polished and complete.

***

# 📝 **README.md — Kafka Connect Cloud Source → Kafka Topic (expedia)**

## 📌 **Project Title**

**Kafka Connect Cloud Source with Data Masking → Confluent Platform on AKS (Azure)**

***

# 📖 **1. Overview**

This project demonstrates how to:

*   Deploy infrastructure on **Azure** using **Terraform**
*   Run **Confluent Platform on AKS** using Confluent Operator
*   Configure **Kafka Connect Azure Blob Storage Source Connector**
*   Apply **MaskField Single Message Transformation (SMT)**
*   Stream data from **Azure Blob Storage → Kafka Topic expedia**
*   Verify the data flow using **Control Center**

This README provides the full implementation steps, commands, configurations, and screenshots.

***

# 🚀 **2. Architecture Diagram**

*(Optional — you can insert your diagram if available)*

***

# 🧰 **3. Tools and Technologies Used**

| Tool                               | Purpose                              |
| ---------------------------------- | ------------------------------------ |
| **Terraform**                      | Provision Azure infrastructure       |
| **Azure CLI**                      | Manage Azure services                |
| **Azure Blob Storage**             | Store input `.avro` data             |
| **Azure Kubernetes Service (AKS)** | Run Confluent Platform               |
| **Azure Container Registry (ACR)** | Store custom connector image         |
| **Confluent Operator**             | Deploy Confluent Kafka on Kubernetes |
| **Kafka Connect**                  | Load data into Kafka                 |
| **MaskField SMT**                  | Mask date fields                     |
| **Docker**                         | Build custom connector image         |

***

# 📂 **4. Repository Structure**

    /
    ├── terraform/
    │   ├── main.tf
    │   ├── outputs.tf
    │   ├── variables.tf
    │   ├── azure-source-cc.json        # Kafka Connect config (edited)
    │
    ├── connectors/
    │   ├── Dockerfile
    │   ├── LICENSE
    │   └── other connector files
    │
    ├── confluent-platform.yaml
    ├── producer-app-data.yaml
    ├── README.md   (this file)
    └── screenshots/

***

# 🔧 **5. Step-by-Step Implementation**

***

## ✅ **5.1 Terraform Backend Setup (State Storage)**

### Create resource group

```bash
az group create --name <RESOURCE_GROUP_NAME> --location <REGION>
```

### Create storage account

```bash
az storage account create \
  --name <STORAGE_ACCOUNT_NAME> \
  --resource-group <RESOURCE_GROUP_NAME> \
  --location <REGION> \
  --sku Standard_LRS
```

### Create storage container

```bash
az storage container create \
  --name <CONTAINER_NAME> \
  --account-name <STORAGE_ACCOUNT_NAME>
```

***

## ✅ **5.2 Update `main.tf` Backend**

    terraform {
      backend "azurerm" {
        resource_group_name  = "<RESOURCE_GROUP_NAME>"
        storage_account_name = "<STORAGE_ACCOUNT_NAME>"
        container_name       = "<CONTAINER_NAME>"
        key                  = "<STORAGE_KEY>"
      }
    }

***

## ✅ **5.3 Deploy Infrastructure**

    cd terraform/
    terraform init
    terraform plan -out terraform.plan
    terraform apply terraform.plan

### **Screenshots to insert:**

*   Terraform apply success
*   Azure Portal → Resource Group → Created resources

***

## ✅ **5.4 Connect to AKS**

    terraform output -raw aks_name
    terraform output resource_group_name

<!---->

    az aks get-credentials --resource-group <RG> --name <AKS_NAME>
    kubectl config set-context --current --namespace confluent
    kubectl get nodes

### **Screenshot:**

*   `kubectl get nodes`

***

## ✅ **5.5 Install Confluent Operator**

    helm repo add confluentinc https://packages.confluent.io/helm
    helm repo update
    helm upgrade --install confluent-operator confluentinc/confluent-for-kubernetes

***

## ✅ **5.6 Install Confluent Platform**

    kubectl apply -f confluent-platform.yaml

### **Screenshot:**

*   Pods Running (`kubectl get pods -o wide`)

***

## ✅ **5.7 Build and Push Connector Image to ACR**

### Get ACR name

    terraform output acr_login_server

### Login

    az acr login --name <ACR_NAME>

### Build (Intel/macOS/Windows)

    docker build -t <ACR_NAME>/azure-connector:latest .

### Push image

    docker push <ACR_NAME>/azure-connector

### **Screenshot:**

*   ACR repository showing your image

***

## ✅ **5.8 Upload Input Data to Azure Blob Storage**

Upload using Azure Portal:

    <YOUR_DIR>/
       topics/
          expedia/
             partition=0/*.avro
             partition=1/*.avro
             partition=2/*.avro

### **Screenshot:**

*   Azure Storage → Container structure

***

## ✅ **5.9 Create Kafka Topic expedia**

    kubectl exec kafka-0 -c kafka -- \
      bash -c "/usr/bin/kafka-topics --create \
               --topic expedia \
               --replication-factor 3 \
               --partitions 3 \
               --bootstrap-server kafka:9092"

### **Screenshot:**

*   Topic created in Control Center

***

## ✅ **5.10 Configure Azure Source Connector (MOST IMPORTANT)**

Edit file:  
`terraform/azure-source-cc.json`

Example:

```json
{
  "name": "azure-blob-source",
  "config": {
    "connector.class": "io.confluent.connect.azure.blob.storage.AzureBlobStorageSourceConnector",
    "tasks.max": "1",
    "azure.account.name": "<ACCOUNT_NAME>",
    "azure.account.key": "<ACCOUNT_KEY>",
    "azure.container.name": "<DATA_CONTAINER>",
    "format.class": "io.confluent.connect.azure.blob.storage.format.avro.AvroBlobFormat",
    "topics.dir": "<YOUR_DIR>",
    "topics": "expedia",
    "transforms": "maskDate",
    "transforms.maskDate.type": "org.apache.kafka.connect.transforms.MaskField$Value",
    "transforms.maskDate.fields": "srch_ci",
    "transforms.maskDate.replacement": "0000-00-00 00:00:00",
    "bootstrap.servers": "kafka:9071"
  }
}
```

***

## ✅ **5.11 Deploy Connector**

    curl -s -X POST -H "Content-Type:application/json" \
     --data @azure-source-cc.json http://localhost:8083/connectors

### **Screenshot:**

*   connector created (JSON response)

***

## ✅ **5.12 Verify Messages in Control Center**

Navigate:

    http://localhost:9021

➡ Cluster  
➡ Topics  
➡ expedia  
➡ Messages

### **Screenshot:**

*   Masked date field values in topic messages

***

# 🧪 **6. Validation Checklist**

| Requirement                            | Status |
| -------------------------------------- | ------ |
| Infrastructure deployed with Terraform | ✔      |
| AKS + Confluent Platform running       | ✔      |
| Kafka topic created                    | ✔      |
| Azure Blob Storage data uploaded       | ✔      |
| Kafka Connect configured               | ✔      |
| MaskField applied successfully         | ✔      |
| Messages shown in Control Center       | ✔      |

***

# 🧹 **7. Cleanup — Destroy All Resources**

### Kubernetes cleanup

    kubectl delete -f producer-app-data.yaml
    kubectl delete -f confluent-platform.yaml
    helm uninstall confluent-operator

### Azure cleanup

    terraform destroy

***

# 📸 **8. Screenshots Included**

    screenshots/
       01_terraform_apply.png
       02_storage_account.png
       03_uploaded_data.png
       04_aks_nodes.png
       05_confluent_pods.png
       06_acr_images.png
       07_topic_expedia.png
       08_connector_created.png
       09_masked_messages.png

***

# 🧑‍💻 **9. Author**

**Name:** Naveetha S R  
**Role:** Junior Software Engineer

***

# 🎉 **10. Conclusion**

This project demonstrates a fully working cloud-based data ingestion pipeline using:

*   Azure Blob Storage
*   Kafka Connect
*   AKS
*   Confluent Platform
*   MaskField SMT

It showcases real-world, production-grade data streaming concepts.

***

If you want, I can also generate:

✅ Your exact `azure-source-cc.json`  
✅ Your exact Dockerfile  
✅ Commands cheat sheet  
✅ Screenshot checklist in your repo

Just tell me **“Generate now”**!
