# Data Engineering Pipeline Platform

A comprehensive, containerized platform for building and orchestrating data engineering pipelines. This project integrates Apache Airflow for orchestration, Hadoop HDFS for distributed storage, and Apache Spark for distributed data processing.

## Table of Contents
- [About](#about)
- [Architecture](#architecture)
- [Prerequisites](#prerequisites)
- [Getting Started](#getting-started)
- [Accessing the Services](#accessing-the-services)
- [Services, Networks, and Volumes](#services-networks-and-volumes)
  - [Services](#services)
  - [Networks](#networks)
  - [Volumes](#volumes)

---

## About
This platform provides a environment for developing, testing, and deploying data pipelines. It leverages industry-standard tools to handle various stages of the data lifecycle:
- **Orchestration**: Manage complex workflows using Airflow DAGs.
- **Distributed Storage**: Store large-scale data in HDFS.
- **Processing**: Execute high-performance data transformations with Spark.
- **Relational Storage**: Persistent relational storage using PostgreSQL.

## Architecture
The platform is built on a microservices architecture using Docker Compose. The components interact over a dedicated bridge network (`de_network`).

1.  **Orchestration Layer**: Airflow 3.2.0 with Celery Executor.
2.  **Storage Layer**: Hadoop HDFS 3.4.0 (Namenode + 2 Datanodes).
3.  **Compute Layer**: Spark (Master + 3 Worker replicas).
4.  **Metadata/Storage Layer**: PostgreSQL and Redis.

## Prerequisites
- [Docker](https://docs.docker.com/get-docker/)
- [Docker Compose](https://docs.docker.com/compose/install/)
- **Resources**: At least 4GB of RAM and 2 CPUs are recommended for running the full stack.

## Getting Started

1.  **Configure Environment**:
    The project uses `.env` and `hadoop.env` files for configuration. Ensure these files are present and correctly configured. Example of `.env` content:

    ```env
# HDFS Configurations
HDFS_NAMENODE_PORT=9870
HDFS_DATANODE_PORT=9864

# Spark Configurations
SPARK_MASTER_PORT=8081
SPARK_MASTER_WEBUI_PORT=8080
SPARK_WORKER_WEBUI_PORT=8081

# Airflow Configurations
AIRFLOW_IMAGE_NAME=apache/airflow:3.2.0
AIRFLOW_CONTAINER_NAME=airflow
AIRFLOW_UID=50000
_AIRFLOW_WWW_USER_USERNAME=admin
_AIRFLOW_WWW_USER_PASSWORD=admin

# Postgres Configurations (Airflow & Final Storage)
POSTGRES_HOST='postgres-database'
POSTGRES_USER=postgres
POSTGRES_PASSWORD=pass123
POSTGRES_DB=pols
POSTGRES_PORT=5432

AIR_POSTGRES_USER=airflow
AIR_POSTGRES_PASSWORD=airflow
AIR_POSTGRES_DB=airflow
    ```

3.  **Initialize and Start**:
    ```bash
    docker-compose up -d
    ```

4.  **Verify Services**:
    Check the status of the containers:
    ```bash
    docker-compose ps
    ```

## Accessing the Services

| Service | Web UI / Access | Credentials |
| :--- | :--- | :--- |
| **Airflow UI** | [http://localhost:8080](http://localhost:8080) | `admin` / `admin` | See `.env`(`_AIRFLOW_WWW_USER_USERNAME`, `_AIRFLOW_WWW_USER_PASSWORD`)
| **Spark Master UI** | [http://localhost:8080](http://localhost:8080) | - |
| **Spark App UI** | [http://localhost:4040](http://localhost:4040) | - |
| **HDFS Namenode** | [http://localhost:9870](http://localhost:9870) | - |
| **Flower (Celery)** | [http://localhost:5555](http://localhost:5555) | - |
| **Postgres (DWH)** | `localhost:5432` | `postgres` / `pass123` | See `.env`(`POSTGRES_HOST`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`)
| **Postgres (Airflow)** | `localhost:5432` | `airflow` / `airflow` | See `.env`(`AIR_POSTGRES_USER`, `AIR_POSTGRES_PASSWORD`)

---

## Services, Networks, and Volumes

### Services

#### Database Services
- **`postgres-data`**: A PostgreSQL instance for general data storage and business logic.
- **`postgres-airflow`**: Dedicated PostgreSQL instance for Airflow's metadata database.
- **`redis`**: Used as a message broker for the Airflow Celery Executor.

#### HDFS Services
- **`namenode`**: The master node for HDFS, managing the filesystem namespace and metadata.
- **`datanode1` & `datanode2`**: Worker nodes that store the actual data blocks in HDFS.

#### Spark Services
- **`spark-master`**: The cluster manager for Spark, responsible for resource allocation.
- **`spark-worker-1`**: Spark workers that execute tasks. Scaled to 3 replicas by default.

#### Airflow Stack
- **`airflow-apiserver`**: The API server for Airflow.
- **`airflow-scheduler`**: Monitors DAGs and tasks, and triggers task instances whose dependencies have been met.
- **`airflow-worker`**: Executes the tasks assigned by the scheduler.
- **`airflow-triggerer`**: Runs an event loop for deferrable tasks.
- **`airflow-dag-processor`**: Processes DAG files and keeps them up to date.
- **`airflow-init`**: Initialization service that sets up the database and users.
- **`flower`**: A web-based tool for monitoring and administrating Celery clusters.

### Networks
- **`de_network`**: A bridge network that facilitates communication between all services in the stack. All containers are connected to this network, allowing them to resolve each other by service name (e.g., `spark-master`, `postgres-data`).

### Volumes
- **`namenode_data`**: Persistent storage for Namenode metadata.
- **`datanode1_data` & `datanode2_data`**: Persistent storage for data blocks on the Datanodes.
- **`postgres_data`**: Persistent storage for the data PostgreSQL database.
- **`airflow-postgres-db-volume`**: Persistent storage for Airflow's metadata database.
- **Local Bind Mounts**:
  - `./dags`: Mapped to `/opt/airflow/dags` for Airflow DAGs.
  - `./logs`: Mapped to `/opt/airflow/logs` for Airflow logs.
  - `./config`: Mapped to `/opt/airflow/config` for Airflow configuration (`airflow.cfg`).
  - `./plugins`: Mapped to `/opt/airflow/plugins` for Airflow plugins.
