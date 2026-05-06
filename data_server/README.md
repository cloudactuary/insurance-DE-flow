
This is pet project to play around modern data stack.
<br>Main idea to create multiple frameworks with data flow between them.

# Table of Contents

- [Policy Generator API](#policy-generator-api)
    - [About](#about)
    - [Architecture](#architecture) 
    - [Prerequisites](#prerequisites)
    - [Getting Started](#getting-started)
        - [Environment Configuration](#environment-configuration)
        - [Running the Application](#running-the-application)
        - [Stopping the Application](#stopping-the-application)
    - [Accessing the Services](#accessing-the-services)
    - [Services](#services)
        - [Policy Generator API](#policy-generator-api-service)
        - [Database](#database-service)
        - [Seeder Service](#seeder-service)
        - [Redis](#redis-service)
        - [pgAdmin](#pgadmin-service)
    - [Network and Volumes](#network-and-volumes)

- [Network and Volumes](#network-and-volumes)


# Policy Generator API

## About
This project is a multi-container application designed to provide a "Policy Generator API". It leverages Docker Compose to orchestrate a backend API, a PostgreSQL database, a Redis cache, and a database management tool (pgAdmin).

## Architecture

The system consists of the following services:

- **`policy-gen-api`**: The main backend service (FastAPI-based).
- **`pols_db`**: A PostgreSQL database for persistent storage.
- **`redis`**: A Redis instance used for limit rate control of requests.
- **`seeder`**: A utility service that automatically populates the database with initial data upon startup.
- **`pgadmin`**: A web-based interface for managing the PostgreSQL database (optional).

## Prerequisites

- [Docker](https://docs.docker.com/get-docker/)
- [Docker Compose](https://docs.docker.com/compose/install/)

## Getting Started

### 1. Environment Configuration

The application uses environment variables defined in a `.env` file. Example values:

```env
# PostgreSQL
PG_CONTAINER_NAME=pol_data_pg
PG_ADMIN=pol
PG_ADMIN_PASSWORD=pass123
PG_MAIN_DB=policies
DB_PORT=5432

# pgAdmin
PGADMIN_EMAIL=admin@admin.com
PG_ADMIN_PASSWORD=pass123
PGADMIN_CONFIG_ENABLE_PSQL="True"
```

### 2. Running the Application

To build and start all core services (API, DB, Redis, Seeder), run:

```bash
# regular start of containers
docker compose up -d --build --force-recreate
```

#### Running with pgAdmin

If you want to include pgAdmin for database management, use the `w_pgadmin` profile:

```bash
docker compose --profile w_pgadmin up -d --build --force-recreate
```

### 3. Stopping the Application

To stop and remove containers, networks, and volumes:

```bash
docker compose down -v --remove-orphans
```

## Accessing the Services

- **API**: [http://localhost:5051](http://localhost:5051)
- **pgAdmin**: [http://localhost:5050](http://localhost:5050)
  - **Email**: (As defined in `.env`, e.g., `admin@admin.com`)
  - **Password**: (As defined in `.env`, e.g., `pass123`)


## Services

### Policy Generator API Service
This service provides an API to query and manage vehicle insurance policies. It is built with FastAPI and utilizes SQLAlchemy for ORM, PostgreSQL for storage, and Redis for rate limiting.

#### Features

- **FastAPI Endpoints**: High-performance asynchronous API endpoints.
- **Policy Filtering**: Search policies by year and month with pagination.
- **Rate Limiting**: Integrated Redis-based middleware to prevent API abuse (100 requests/second per IP, with a 2-minute lockout).
- **Relational Data Model**: Comprehensive schema including Clients, Vehicles, Agents, and Vehicle Policies.


#### Primary Endpoints

##### `GET /policies/`

Retrieves a paginated list of policies that overlap with a specific month and year.

**Query Parameters:**
- `year` (int, required): Year of the policies (1950-2050).
- `month` (int, required): Month of the policies (1-12).
- `page` (int, default=1): Page number for pagination.

#### Rate Limiting

The API implements a sliding window rate limiter:
- Limits requests to **100 per second** per IP address.
- If the limit is exceeded, the IP is blocked for **2 minutes**.
- Uses a Redis instance reachable at `redis4API:6379`.

#### Technical Stack

- **Backend Framework**: [FastAPI](https://fastapi.tiangolo.com/)
- **Database ORM**: [SQLAlchemy](https://www.sqlalchemy.org/)
- **Database**: [PostgreSQL](https://www.postgresql.org/)
- **Cache/Rate Limiting**: [Redis](https://redis.io/)
- **Validation**: [Pydantic](https://docs.pydantic.dev/)
- **Containerization**: [Docker](https://www.docker.com/)
- **Web Server**: [Uvicorn](https://www.uvicorn.org/)

### Database Service

The PostgreSQL database contains information about policies.

#### Database init
The PostgreSQL database is initialized using scripts located in `./postgres/src/`:
- `init.sh`: Custom shell script for post-startup tasks.
- `init.sql`: Initial SQL schema and data.

#### Database Schema:
The database uses a dedicated schema named `prod` and consists of five core tables:
##### 1. `clients`
Stores personal and contact information for insurance clients.
- **Fields:** `id`, `join_date`, `birth_dt`, `name`, `surname`, `gender`, `city`, `street_name`, `house_number`, `phone_number`, `email`.

##### 2. `vehicles`
Contains technical specifications and identification details for insured vehicles.
- **Fields:** `id`, `plate_id` (unique), `make`, `model`, `year`, `category`, `engine_capacity`, `horse_power`, `number_seats`, `fuel_type`, `transmission`, `color`.
##### 3. `agents`
A simple registry of insurance agents.
- **Fields:** `agent_id`, `name`.
##### 4. `vehicle_policies`
The central table linking clients, agents, and vehicles. It tracks policy versions (endorsements) and coverage details.
- **Key Relationships:** References `clients(id)` and `agents(agent_id)`.
- **Fields:** `pol_no`, `pol_type`, `endorsment_id`, coverage dates, driver experience/age, `insurance_limit`, `premium`, `deductible`, and NCD (No Claims Discount) levels.
- **Constraint:** Unique combination of `pol_no` and `endorsment_id`.
##### 5. `CLAIMS`
Records insurance claims against specific policies.
- **Fields:** `claim_id`, `pol_no`, `endorsment_id`, `claim_dt`, `claim_type`, `total_cost`.
- **Note:** It links to policies via the `pol_no` and `endorsment_id` pair.


### `Seeder` Service
The service runs automatically after the database container is healthy to ensure all necessary data is present.
<br>The `seeder.py` script is data generation utility designed to populate the PostgreSQL database with synthetic insurance data. It uses distributions and fake data generators.

#### Overview

The seeder generates thousands of records across the following entities:
- **Clients**: 10,000 records with realistic age distributions.
- **Vehicles**: 3,000 unique vehicles with technical specifications.
- **Agents**: 200 registered insurance agents.
- **Policies**: Thousands of policy records with endorsements.


#### Data Generation Logic

##### 1. Clients
- **Demographics**: Names, addresses, and contact details are generated using the `Faker` library.
- **Age Distribution**: Client ages are generated using a **Truncated Normal Distribution** (mean: 35, SD: 15, range: 17-90) to ensure a realistic population pyramid.
- **Join Dates**: Spread across the last 10 years.

##### 2. Vehicles
- Uses the `faker-vehicle` provider to generate realistic Make/Model/Year combinations.
- Generates technical stats like engine capacity, horse power, and fuel types.

##### 3. Policies & Lifecycles
The seeder uses advanced statistical modeling to simulate customer behavior:
- **Duration**: Policy duration is modeled using a **Weibull Distribution**, reflecting realistic customer retention patterns.
- **Returning Customers**: Uses **Poisson gaps** and **Binomial win-back probabilities** to simulate clients who leave and return later.
- **Endorsements (Versions)**: 
    - Generates policy changes (Endorsements) using a **Zero-Inflated Poisson** distribution.
    - Simulates mid-term changes (age updates, address changes, vehicle swaps) that impact the policy premium.

#### Technical Stack

- **Data Processing**: [Polars](https://pola.rs/) (used for high-performance DataFrame operations).
- **Statistics**: `numpy` and `scipy.stats`.
- **Database Connectivity**: `sqlalchemy` and `adbc` (Arrow Database Connectivity) for fast writes.
- **Mock Data**: `Faker` and `faker-vehicle`.

### Redis Service

Used for rate limiting in the API service.

### pgAdmin Service

For conviniance to see what inside `postgres` db throught web inteface.


## Network and Volumes

- **Network**: `pg_t_network` (bridge) allows services to communicate securely.
- **Volume**: `pols_db_data` ensures database persistence across container restarts.
