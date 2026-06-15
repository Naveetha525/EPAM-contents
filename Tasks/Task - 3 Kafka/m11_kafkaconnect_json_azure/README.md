# KafkaConnect [json]

#   Project Overview

```markdown

   1. This project demonstrates an end-to-end data ingestion pipeline using Kafka Connect with Azure Blob Storage as a source. The system is designed to read structured data from Azure Blob Storage, process it using Kafka Connect, and stream it into Kafka topics deployed on a Kubernetes cluster (AKS).

   2. The infrastructure is fully provisioned using Terraform, ensuring a reproducible and scalable environment. Confluent Platform is deployed on Kubernetes to manage Kafka, Schema Registry, Kafka Connect, and other components.

   3. This project simulates a real-world data pipeline where cloud storage acts as a data lake, and Kafka acts as a real-time streaming platform.
```

---

#  Tech Stack Used

```markdown

- Cloud Platform: Microsoft Azure  
- Infrastructure as Code: Terraform  
- Containerization: Docker  
- Container Registry: Azure Container Registry (ACR)  
- Orchestration: Azure Kubernetes Service (AKS)  
- Streaming Platform: Apache Kafka (Confluent Platform)  
- Data Integration: Kafka Connect (Azure Blob Storage Source Connector)  
- Storage: Azure Blob Storage  
- Package Manager: Helm  
- CLI Tools: Azure CLI, kubectl  
```

---

#  Architecture

```markdown

The architecture consists of the following components:

1. Azure Blob Storage
   - Stores input data files in partitioned format.

2. Kafka Connect (Azure Source Connector)
   - Reads data from Azure Blob Storage.
   - Applies transformations (e.g., MaskField).
   - Pushes data into Kafka topics.

3. Apache Kafka (on AKS)
   - Acts as a distributed streaming platform.
   - Stores and processes incoming data streams.

4. Schema Registry
   - Manages schemas for structured data (Avro format).

5. KSQLDB (Optional Processing Layer)
   - Enables stream processing and transformations.

6. *Control Center*
   - Provides UI for monitoring Kafka clusters and topics.

7. Azure Kubernetes Service (AKS)
   - Hosts all Kafka and Confluent components.

8. Azure Container Registry (ACR)
   - Stores custom Docker images for Kafka Connect.

9. Terraform
   - Automates provisioning of Azure infrastructure.

---

### Data Flow

Azure Blob Storage → Kafka Connect → Kafka Topic (`expedia`) → Control Center (Monitoring)
```

---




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

### **Using Azure CLI [Recomended]**

1. **Authenticate with Azure CLI**

Run the following command to authenticate:

```bash
az login
```
![Azure Login](Output_Screenshots/1_az_login.png)

💡 **Notes**:
- This will open a browser for authentication.
- If you have **multiple subscriptions**, you will be prompted to **choose one**.
- If you only have **one subscription**, it will be selected by default.
- **Please read the output carefully** to ensure you are using the correct subscription.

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

### ** Using Azure CLI**

- Retrieve it using Azure CLI:  

```bash
az account show --query id --output tsv
```
![Account Show](Output_Screenshots/2_azure_account_show.png)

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
      resource_group_name  = "<RESOURCE_GROUP_NAME>"
      storage_account_name = "<STORAGE_ACCOUNT_NAME>"
      container_name       = "<CONTAINER_NAME>"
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

![Terraform init](Output_Screenshots/4_terraform_init.png)


```bash
terraform plan -out terraform.plan
```  

![Terraform plan](Output_Screenshots/5_terraform_plan.png)

```bash
terraform apply terraform.plan
```  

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

![Azure resource List](Output_Screenshots/6_az_resource_list.png)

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

3. Switch to the project kubernetes namespace:

```bash
kubectl config set-context --current --namespace confluent
```

Verify Kubernetes Cluster Connectivity:

```bash
kubectl get nodes
```

![Get kube nodes](Output_Screenshots/7_kube_get_nodes.png)

4. Install Confluent for Kubernetes

- Add the Confluent for Kubernetes Helm repository:

```bash
helm repo add confluentinc https://packages.confluent.io/helm
helm repo update
 ```

- Install Confluent for Kubernetes:

```bash
helm upgrade --install confluent-operator confluentinc/confluent-for-kubernetes
```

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

![ACR Login](Output_Screenshots/8_acr_login.png)

## 8. Build and push `azure-connector` into ACR

1. Go into folder `connectors/`, modify the Dockerfile if required.
2. To build the Docker image, choose the correct command based on your CPU architecture: 

    <details>
    <summary><code>Linux</code>, <code>Windows</code>, <code>&lt;Intel-based macOS&gt;</code> (<i>click to expand</i>)</summary>

    ```bash
    docker build -t <ACR_NAME>/azure-connector:latest .
    ```

    ![Docker build](Output_Screenshots/10_Docker_build.png)

    </details>

3. Push Docker Image to ACR:

```bash
docker push <ACR_NAME>/azure-connector
```

![Docker push](Output_Screenshots/11_docker_push.png)

4. Verify Image in ACR:

```bash
az acr repository list --name <ACR_NAME> --output table
```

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

![Install Confluent Platform](Output_Screenshots/20_confluent_install.png)

- Install a sample producer app and topic:

```bash
kubectl apply -f producer-app-data.yaml
```
![Install Producer app](Output_Screenshots/21_producer_install.png)


- Check that everything is deployed (all pods should be in the `Running` state and have a ready status of `1/1`):
It will take approximately **15–20 minutes** to set up all resources.

```bash
kubectl get pods -o wide 
```

![Get pods](Output_Screenshots/13_get_pods.png)

![Get pods](Output_Screenshots/14_get_pods.png)


### View Control Center

- Set up port forwarding to Control Center web UI from local machine:

- Browse to Control Center: [http://localhost:9021](http://localhost:9021)

![Control Cneter UI](Output_Screenshots/24_control_center_ui.png)

## 10. Create a kafka topic

The topic should have at least 3 partitions because the azure blob storage has 3 partitions. Name the new topic: `expedia`.

- Create a connection for kafka:

    <details>
    <summary><code>Linux</code>, <code>MacOS</code> (<i>click to expand</i>)</summary>

    ```bash
    kubectl port-forward connect-0 8083:8083 &>/dev/null &
    ```
    ![Port forward](Output_Screenshots/22_port_forwarding.png)

    </details>
    <details>
    <summary><code>Windows - [powershell]</code></code>  (<i>click to expand</i>)</summary>

    ```bash
    Start-Process powershell -WindowStyle Hidden -ArgumentList 'kubectl port-forward connect-0 8083:8083 *> $null'
    ```

    </details>

- execute below command to create Kafka topic with a name `expedia`

```bash
kubectl exec kafka-0 -c kafka -- bash -c "/usr/bin/kafka-topics --create --topic expedia --replication-factor 3 --partitions 3 --bootstrap-server kafka:9092"
```

![Topic Created](Output_Screenshots/17_Topic_creation.png)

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

![Data in Cloud](Output_Screenshots/15_data_uploaded_in_azure_container.png)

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

## 13. Upload the connector file through the API

- go into folder `terraform`, and run a command depends on your OS:

    <details>
    <summary><code>Linux</code>, <code>MacOS</code> (<i>click to expand</i>)</summary>

    ```bash
    curl -s -X POST -H "Content-Type:application/json" --data @azure-source-cc.json http://localhost:8083/connectors
    ```

    </details>
    <details>
    <summary><code>Windows - [powershell]</code>  (<i>click to expand</i>)</summary>

    ```bash
    Remove-item alias:curl
    ```

    then:

    ```bash
    curl -s -X POST -H "Content-Type:application/json" --data @azure-source-cc.json http://localhost:8083/connectors
    ```

    ![Curl output](Output_Screenshots/23_curl_output.png)

    </details>

## 14. Verify the messages in Kafka

- Browse to Control Center: [http://localhost:9021](http://localhost:9021)
- Go into Cluster => Topics
- Choose your topic name
- In the `messages` tab you should able to see incoming messages

![Messages](Output_Screenshots/32_Messages.png)

## Overview UI

![Overview](Output_Screenshots/25_overview_ui.png)

## Brokers Overview and brokers - 0,1,2

![Broker Overview](Output_Screenshots/26_brokers_overview.png)

![Broker 0](Output_Screenshots/27_broker0.png)

![Broker 1](Output_Screenshots/28_broker1.png)

![Broker 2](Output_Screenshots/29_broker2.png)


## Expedia UI and Overview

![Expedia Overview](Output_Screenshots/33_expedia_overview.png)

![Expedia UI](Output_Screenshots/30_expedia_ui.png)


## Consumer Groups 
![Consumer groups](Output_Screenshots/31_consumer_groups.png)


## 15. Destroy Infrastructure (Required Step)

After completing all steps, **destroy the infrastructure** to clean up all deployed resources.

 **Warning:** This action is **irreversible**. Running the command below will **delete all infrastructure components** created in previous steps.

To remove all deployed resources, run:

- Clean Kubernetes Resources run from the git `root` folder:

```bash
kubectl delete -f producer-app-data.yaml
```

```bash
kubectl delete -f confluent-platform.yaml
```

![Deleting kubectl](Output_Screenshots/34_deleting_confluent_and_producer.png)


```bash
helm uninstall confluent-operator
```

- To remove all Azure deployed resources, run from the `terraform` folder:

```bash
terraform destroy
```

![Terraform Destroy](Output_Screenshots/35_terraform_destroy.png)


##   Completed Tasks

```markdown

- Successfully provisioned Azure infrastructure using Terraform.
- Deployed Confluent Platform on Kubernetes (AKS).
- Built and pushed custom Kafka Connect Docker image to Azure Container Registry.
- Configured Azure Blob Storage as a data source for Kafka Connect.
- Implemented data ingestion pipeline from Blob Storage to Kafka topic.
- Applied data transformation using Kafka Connect SMT (MaskField).
- Created and managed Kafka topics with partitioning.
- Verified real-time data ingestion using Confluent Control Center UI.
- Handled real-world challenges such as:
  - Kubernetes pod failures and scaling issues
  - Azure vCPU quota limitations
  - Namespace deletion and cleanup issues
  - Docker and ACR authentication errors
```

---

