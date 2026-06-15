#  Spark ML End-to-End Pipeline – Databricks

---

##  Project Overview

This project demonstrates a complete **Machine Learning lifecycle implementation in Azure Databricks**, covering the entire workflow from data exploration to real-time model serving.

The implementation includes:

- Data visualization using Seaborn & Matplotlib  
- Parallel hyperparameter tuning  
- Experiment tracking with MLflow  
- Model comparison and evaluation  
- Model registration in MLflow Registry  
- Batch inference using Spark UDF  
- Real-time model serving using Databricks Serving Endpoint  

The notebook used for this implementation:

> **ML End-to-End Example**

---

##  Workflow Architecture

The end-to-end workflow follows the below sequence:

1. Data Loading  
2. Data Visualization (Seaborn + Matplotlib)  
3. Feature Engineering  
4. Parallel Hyperparameter Sweep  
5. MLflow Experiment Tracking  
6. Best Model Registration  
7. Spark UDF Batch Inference  
8. Model Serving Endpoint (Real-time inference)

---

#  Infrastructure Setup

## Azure Login

The Azure CLI was used to authenticate before provisioning resources.

```python
    az login
```
---

## Terraform Initialization

Terraform was initialized to configure the Azure backend and download provider plugins.

![Terraform Init](Output_Screenshots/02_terraform_init.png)


#  Step 1 – Import & Run Notebook in Databricks

### Steps Performed

1. Open **Azure Databricks Workspace**
2. Import notebook: `ML End-to-End Example`
3. Attach notebook to an active cluster
4. Execute all cells step-by-step
5. Validate outputs at each stage

###  Databricks Workspace Home Page

![Workspace](Output_Screenshots/03_databricks_workspace_welcome_page.png)

---

#  Step 2 – Data Loading & Visualization

The dataset was loaded and explored to understand feature distribution and relationships.

### Tools Used

- `matplotlib`
- `seaborn`


### Reading Dataset

```python
    import pandas as pd

    white_wine = pd.read_csv("/databricks-datasets/wine-quality/winequality-white.csv", sep=";")
    red_wine = pd.read_csv("/databricks-datasets/wine-quality/winequality-red.csv", sep=";")
```

![Read data](Output_Screenshots/04_read_data.png)


### Analysis Performed

- Checked dataset schema and preview
- Identified missing values
- Visualized feature correlations
- Analyzed outliers using boxplots
- Split dataset into training and testing sets



## Data head preview  

![Data head](Output_Screenshots/06_data_head.png)

## Seaborn pairplot graph  

```python
  import seaborn as sns
  sns.displot(data.quality, kde=False)
```

![Seaborn](Output_Screenshots/06_data_head.png)

##  Boxplot visualization 

```python
    import matplotlib.pyplot as plt

    dims = (3, 4)

    f, axes = plt.subplots(dims[0], dims[1], figsize=(25, 15))
    axis_i, axis_j = 0, 0
    for col in data.columns:
      if col == 'is_red' or col == 'quality':
        continue # Box plots cannot be used on indicator variables
      sns.boxplot(x=high_quality, y=data[col], ax=axes[axis_i, axis_j])
      axis_j += 1
      if axis_j == dims[1]:
        axis_i += 1
        axis_j = 0
```

![Box plot](Output_Screenshots/06_data_head.png)

## Null value check output  

![null check](Output_Screenshots/06_data_head.png)

 ##  Train-test split result    

 ```python
      from sklearn.model_selection import train_test_split

      X = data.drop(["quality"], axis=1)
      y = data.quality

      # Split out the training data
      X_train, X_rem, y_train, y_rem = train_test_split(X, y, train_size=0.6, random_state=123)

      # Split the remaining data equally into validation and test
      X_val, X_test, y_val, y_test = train_test_split(X_rem, y_rem, test_size=0.5, random_state=123)
```

![test train split](Output_Screenshots/06_data_head.png)
  

---

#  Step 3 – Parallel Hyperparameter Sweep

Multiple models were trained using different hyperparameter combinations to identify the best-performing model.

### Hyperparameters Tuned

- `max_depth`
- `learning_rate`
- `n_estimators`

### What Happened Internally

- Models trained in parallel
- Each run logged automatically in MLflow
- Metrics recorded for comparison
- Best run identified based on evaluation metric (AUC)


## MLflow experiment runs page  

![ML Flow runs](Output_Screenshots/11_ML_flow_runs.png)

## Feature importance graph 

```python
    feature_importances = pd.DataFrame(model.feature_importances_, index=X_train.columns.tolist(), columns=['importance'])
    feature_importances.sort_values('importance', ascending=False)
```

![Feature Importance](Output_Screenshots/12_feature_importance.png)

## AUC score output  

![AUC for existing model](Output_Screenshots/14_AUC.png)


---

#  Step 4 – MLflow Experiment Tracking

MLflow was used to track:

- Parameters  
- Metrics  
- Model artifacts  
- Run duration  

### Evaluation Metrics

- AUC Score  
- Accuracy  
- Training time  

The best-performing run was selected based on highest AUC.

## Model registration for all models

```python

    #Model Registration
    model_name = "wine_quality"
    model_version = mlflow.register_model(f"runs:/{run_id}/random_forest_model", model_name)

    # Registering the model takes a few seconds, so add a small delay
    time.sleep(15)
```

![Register](Output_Screenshots/13_model_registry_version_creation.png)

## Best Run highlighted  

## Experiment comparison view  
![Experiment runs](Output_Screenshots/16_Experiment_runs.png)

![Experiment runs](Output_Screenshots/17_Experiment_runs.png)

![Experiment runs](Output_Screenshots/18_Experiment_runs.png)


## AUC for Best Run (New Model)

```python

    best_run = mlflow.search_runs(order_by=['metrics.auc DESC']).iloc[0]
    print(f'AUC of Best Run: {best_run["metrics.auc"]}')

```

![Experiment runs](Output_Screenshots/19_AUC_Best_Run.png)


---

#  Step 5 – Register Best Model in MLflow

The best model was registered into **MLflow Model Registry** for lifecycle management.

### Code Used

```python

    # Registering the new model
    new_model_version = mlflow.register_model(f"runs:/{best_run.run_id}/model", model_name)
    time.sleep(15)

```

### Model Stages

- None  
- Staging  
- Production  

This enables version control and controlled deployment.


## Model registry page  

![Model registry page](Output_Screenshots/33_model_registry.png)

## Model version creation  

![Model versions](Output_Screenshots/32_serving_endpoint.png)

---

#  Step 6 – Apply Registered Model Using Spark UDF

The registered model was loaded and applied to another dataset using a Spark UDF.

### Code Used

```python
      # Loading the model to Spark UDF
      import mlflow.pyfunc
      apply_model_udf = mlflow.pyfunc.spark_udf(spark, f"models:/{model_name}@production")
```

### Outcome

- Distributed batch inference performed
- Predictions generated at scale
- Integrated within Spark DataFrame workflow


 ## Spark UDF loading output  

 ![Spark UDF](Output_Screenshots/25_loading_the_data_to_sparkUDF.png)


---

#  Step 7 – Model Serving (Low-Latency Endpoint)

A **Databricks Model Serving Endpoint** was created for real-time predictions.

### Steps Performed

1. Navigate to **Serving**
2. Create new endpoint
3. Select registered model version
4. Deploy model
5. Generate Personal Access Token
6. Test endpoint using REST API

---

##  REST API Integration

```python
    import requests
    import os
    import json

    url = "<DATABRICKS_SERVING_ENDPOINT_URL>"
    headers = {
        "Authorization": f"Bearer {os.environ.get('DATABRICKS_TOKEN')}",
        "Content-Type": "application/json"
    }

    data = {"inputs": sample_data}
    response = requests.post(url, headers=headers, data=json.dumps(data))

    print(response.json())
```

### What Was Achieved

- Low-latency inference
- REST API integration inside notebook
- Endpoint metrics monitored (CPU, memory, concurrency, error rate)


## Serving endpoint creation page  

![Serving endpoint](Output_Screenshots/31_serving_endpoint_events.png)

## Serving Endpoint metrics   

![Serving endpoint metrics](Output_Screenshots/28_serving_endpoint_metrics.png)

## CPU & memory usage graphs  

![CPU and error rates](Output_Screenshots/29_cpu_usage_and_errorRates.png)

![Memory usage](Output_Screenshots/30_memory_usage_and_concurrency.png)


## Final comparison of Model Prediction and Served Model Prediction

![Final Comparison](Output_Screenshots/27_final_comparison.png)


---

#  Expected Results – Achieved

✅ Notebook executed successfully  
✅ Hyperparameter sweep completed  
✅ MLflow experiments tracked  
✅ Best model registered  
✅ Spark UDF inference working  
✅ Serving endpoint created  
✅ REST integration successful  
✅ Endpoint monitoring validated  

---

#  Repository Structure

```
m08_sparkml_python_azure/
│
├── notebooks/
│   └── ML_End_to_End_Example.dbc
│
├── terraform/
│   └── main.tf
│   └── variables.tf
│   └── versions.tf
│
├── Output_Screenshots/
│   └── (All execution screenshots)
│
└── README.md
```

---

#  Key Learnings

- Complete ML lifecycle implementation in Databricks  
- Parallel hyperparameter tuning using MLflow  
- Model comparison using AUC metric  
- Model versioning and lifecycle management  
- Distributed inference using Spark UDF  
- Real-time serving with REST API  
- Monitoring production model endpoints  

---


#  Final Conclusion

This project successfully demonstrates a **production-grade Spark ML pipeline**, integrating:

✔ Batch inference  
✔ Real-time inference  
✔ Experiment tracking  
✔ Model versioning  
✔ Scalable deployment  
✔ Production monitoring  

