### **Cloud-Based Stock Trading Strategy Backtester**

#### **DCSC Project**

---

### **Table of Contents**

1. Introduction
2. Requirements
3. Installation
4. Working
5. Usage
6. Debugging and Troubleshooting
7. Comments and Additional Notes

---

### **Introduction**

The Cloud-Based Stock Trading Strategy Backtester is a web application designed to allow users to backtest stock trading strategies using historical market data. It leverages Google Cloud services and Kubernetes for a scalable and robust deployment. The application features a Flask-based web interface, PostgreSQL database, and Docker containerization.

---

### **Requirements**

Ensure you have the following installed:

- Docker
- Kubernetes CLI (`kubectl`)
- Google Cloud SDK (`gcloud`)
- Python dependencies listed in `requirements.txt`

### **Dependencies**

- Flask==3.0.0
- PostgreSQL==13
- jsonpickle==3.0.2
- redis==5.0.1
- flask-cors==4.0.0
- psycopg2-binary==2.9.6

---

### **Installation**

1. **Authenticate with Google Cloud**:
   ```bash
   gcloud auth login
   ```
2. **Create Kubernetes Cluster**:
   ```bash
   gcloud container clusters create stock-backtester-cluster \
       --num-nodes=3 \
       --machine-type=e2-standard-2 \
       --zone us-central1-a
   ```
3. **Set Up PostgreSQL**:

   ```bash
   gcloud sql instances create stock-postgres-instance \
       --database-version=POSTGRES_13 \
       --cpu=2 \
       --memory=4GB \
       --zone us-central1-a

   gcloud sql databases create stock_data --instance=stock-postgres-instance

   gcloud sql users create stock_user --instance=stock-postgres-instance --password=[YOUR_PASSWORD]
   ```

4. **Set Up Secrets**:

   ```bash
   kubectl create secret generic cloud-sql-instance-service-account \
       --from-file=key.json=/path/to/your/service-account.json

   kubectl create secret generic postgres-secret \
       --from-literal=POSTGRES_USER=stock_user \
       --from-literal=POSTGRES_PASSWORD=<DATABASE_PASSWORD>
   ```

---

### **Working**

The application consists of the following components:

1. **Flask Application**:
   - Manages the user interface and backend logic for uploading strategies, fetching data, and backtesting.
2. **PostgreSQL Database**:
   - Stores historical stock data and results of backtests.
3. **Dockerized Deployment**:
   - Ensures portability and ease of deployment across environments.
4. **Kubernetes Deployment**:
   - Handles scaling and manages application services.

#### **Setup Steps**:

1. **Build Docker Image**:

   ```bash
   docker build -t gcr.io/[YOUR_PROJECT_ID]/stock-backtester:latest .
   docker push gcr.io/[YOUR_PROJECT_ID]/stock-backtester:latest
   ```

2. **Apply Kubernetes Configuration**:

   ```bash
   kubectl apply -f backtester-deployment.yaml
   kubectl apply -f backtester-service.yaml
   ```

3. **Expose Service**:

   ```bash
   kubectl expose deployment stock-backtester --type=LoadBalancer --port 80 --target-port 5000
   ```

4. **Expose the Application**:
   Expose the application to make it accessible externally.

   1. **Expose the Deployment**:

      ```bash
      kubectl expose deployment stock-backtester --type=LoadBalancer --port 80 --target-port 5000
      ```

   2. **Retrieve the External IP**:

      ```bash
      kubectl get service stock-backtester
      ```

      This command will display the details of the `stock-backtester` service, including an **External IP** address.

   3. **Access the Application**:
      - Open your browser and navigate to the **External IP**.
      - This will open the interface where you can upload trading strategies and view the backtesting results.

---

### **Usage**

1. **Access the Application**:

   - Open your browser and go to the service's external IP (use `kubectl get service stock-backtester` to retrieve the IP).

2. **Database Initialization**:

   ```bash
   ./cloud_sql_proxy -instances=dcsc2024-437818:us-central1:stock-postgres-instance=tcp:5432
   ```

3. **Set Up Database Schema**:

   ```sql
   CREATE TABLE historical_data (
       id SERIAL PRIMARY KEY,
       date DATE NOT NULL,
       ticker VARCHAR(10) NOT NULL,
       open NUMERIC,
       high NUMERIC,
       low NUMERIC,
       close NUMERIC,
       adj_close NUMERIC,
       volume BIGINT
   );

   ALTER DATABASE stock_data OWNER TO stock_user;
   GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO stock_user;
   ```

4. **Run Backtests**:
   - Upload trading strategies via the web interface.
   - View results with detailed metrics and visualizations.

---

### **Debugging and Troubleshooting**

1. **Check Kubernetes Secrets**:

   ```bash
   kubectl get secrets
   ```

2. **Verify Service Connectivity**:

   ```bash
   kubectl get service stock-backtester
   ```

3. **Inspect Logs**:

   - For Docker containers:
     ```bash
     docker logs [container_id]
     ```
   - For Kubernetes pods:
     ```bash
     kubectl logs [pod_name]
     ```

4. **Validate Database Connection**:
   ```bash
   psql -h 127.0.0.1 -p 5432 -U stock_user -d stock_data
   ```
