import numpy as np
from faker import Faker
from faker_vehicle import VehicleProvider
import polars as pl
import random
from datetime import datetime, timedelta
import os


#############################################
## Wait to server to start

import time
import psycopg2


def is_server_up() -> bool:
    df_url = os.getenv("DATABASE_URL")
    attempts = 0

    while attempts < 60:
        try:
            conn = psycopg2.connect(df_url)
            return True
        except psycopg2.OperationalError as e:
            print("not ready")
            print(e)

            attempts += 1
            time.sleep(5)
    raise Exception("Server not ready")

is_server_up()

#######################################################

fake = Faker(['en_US'])

clients_N = 100_000
MIN_YEAR = 2015
NUM_YEARS = 10

# 1. generate age of clinet at the time of join. generated from truncated normal distribution
from scipy.stats import truncnorm
# age of year of join
low, high = 17, 90
mean, sd = 35, 15

# Calculate the bounds in standard deviation units
a = (low - mean) / sd
b = (high - mean) / sd
############################################################################################

# Create Client table
df_clients = pl.DataFrame({
    'join_year': (np.random.default_rng().integers(0, NUM_YEARS + 1, size = clients_N)) + MIN_YEAR,
    'join_month': np.random.default_rng().integers(1, 13, size = clients_N),
    'client_age': truncnorm.rvs(a, b, loc=mean, scale=sd, size = clients_N).astype(int)
}).with_columns(
    pl.int_range(1, pl.len() + 1).alias("id"),
    pl.date(pl.col("join_year"), pl.col("join_month"), pl.lit(1)).alias("join_date"),
).with_columns(
    (
        (
            pl.col("join_date") - pl.duration(days=pl.int_range(0, pl.len()).shuffle() % 364)
        ).dt.offset_by("-" + pl.col("client_age").cast(pl.String) + "y")
    ).alias("birth_dt"),
    pl.Series([fake.first_name() for _ in range(clients_N)]).alias("name"),
    pl.Series([fake.last_name() for _ in range(clients_N)]).alias("surname"),
    pl.Series("gender", random.choices(['M', 'F'], k = clients_N)),
    pl.Series([fake.city() for _ in range(clients_N)]).alias("city"),
    pl.Series([fake.street_name() for _ in range(clients_N)]).alias("street_name"),
    pl.Series([fake.building_number() for _ in range(clients_N)]).alias("house_number"),
    pl.Series([fake.basic_phone_number() for _ in range(clients_N)]).alias("phone_number"),
    pl.Series([fake.email() for _ in range(clients_N)]).alias("email"),
)

# make uri to connect to dynamic server

uri = os.getenv("DATABASE_URL")

df_clients.select(
    "join_date",
    "birth_dt",
    "name",
    "surname",
    "gender",
    "city",
    "street_name",
    "house_number",
    "phone_number",
    "email",
).write_database(table_name = "prod.clients", connection = uri, if_table_exists = "append", engine = "adbc")

print("clients done")

## Vehicle table
vehicle_N = 3000
fake.add_provider(VehicleProvider)

df_vehicles = pl.DataFrame({
    "plate_id": [fake.license_plate() for _ in range(vehicle_N)],
    "make": [fake.vehicle_make() for _ in range(vehicle_N)],
    "model": [fake.vehicle_model() for _ in range(vehicle_N)],
    "year": [fake.vehicle_year() for _ in range(vehicle_N)],
    "category": [fake.vehicle_category() for _ in range(vehicle_N)],
    "engine_capacity": [random.randint(998, 3500) for _ in range(vehicle_N)],
    "horse_power": [random.randint(50, 250) for _ in range(vehicle_N)],
    "number_seats": [random.randint(2, 7) for _ in range(vehicle_N)],
    "fuel_type": random.choices(['disel', 'petrol', 'hybrid', 'gas', 'electric', 'unknown'], k = vehicle_N),
    "transmission": random.choices(['manual', 'auto', 'robotic'], k = vehicle_N),
    "color": [fake.color_name() for _ in range(vehicle_N)],
}).with_columns(
    pl.col("horse_power", "engine_capacity", "number_seats").cast(pl.Int32)
)

df_vehicles.write_database(table_name = "prod.vehicles", connection = uri, if_table_exists = "append", engine = "adbc")

print("vehicles done")
#################################################################

## Agent Name
agent_N = 200

df_agents = pl.DataFrame({
    "name": [fake.name() for _ in range(agent_N)]
}).select(
    pl.int_range(1, agent_N + 1).alias("agent_id"),
    pl.col("name")
)

df_agents.write_database(table_name = "prod.agents", connection = uri, if_table_exists = "append", engine = "adbc")
print("agents done")
#################################################################


# Parameters
weibull_shape = 0.85  # k < 1: Loyalty increases over time
weibull_scale = 3  # Average stay approx 3-4 years
poisson_lambda = 1.5 # Average gap of 1.05 years if they return
winback_prob = 0.2  # 15% chance to even consider returning



SIMULATION_END_DT = datetime(df_clients['join_date'].dt.year().max() + 1, 1, 1)

for i in range(1, 4):
    start_col = f"start_date_{i}"
    end_col = f"end_date_{i}"
    
    if i == 1:
        # First start is the join date
        df_clients = df_clients.with_columns(pl.col("join_date").alias(start_col))
    else:
        # Subsequent starts depend on previous end + Poisson gap
        prev_end = f"end_date_{i-1}"
        
        # Generate gaps (Poisson) and a return mask (Binomial)
        df_clients = df_clients.with_columns(
            pl.Series("gaps", np.random.poisson(poisson_lambda, clients_N)),
            pl.Series("will_return", np.random.binomial(1, winback_prob, clients_N)),
        ).with_columns(
            # Calculate potential new start
            pl.when(
                pl.col(prev_end).is_not_null() &
                (pl.col("will_return") == 1) &
                (pl.col("gaps") > 0) &
                (pl.col(prev_end).dt.offset_by(pl.col("gaps").cast(pl.String) + "y").dt.truncate("1m") < SIMULATION_END_DT)
            ).then(
                pl.col(prev_end).dt.offset_by(pl.col("gaps").cast(pl.String) + "y").dt.truncate("1m")
            ).otherwise(None).alias(start_col)
        )
        
    # 3. Simulate "Duration" for this lifecycle using Weibull
    # We only simulate duration if the start_date for this cycle is not null
    df_clients = df_clients.with_columns(
        pl.Series(f"pol_type_{i}", random.choices(['Third-party', 'comprehensive'], k = clients_N)),
        pl.Series("duration", (np.random.weibull(weibull_shape, clients_N) * weibull_scale).clip(min=1) * 364).cast(pl.Int32)
    ).with_columns(
        pl.when(
            pl.col(start_col).is_not_null()
            # (pl.col(start_col).dt.offset_by(pl.col("duration").cast(pl.String) + "d") < SIMULATION_END_DT)
        ).then(
            pl.col(start_col).dt.offset_by(pl.col("duration").cast(pl.String) + "d")
        ).otherwise(None).alias(end_col)
    )


df_policies = df_clients.select(
    "id",
    "start_date_1",
    "end_date_1",
    "pol_type_1",
    "start_date_2",
    "end_date_2",
    "pol_type_2",
    "start_date_3",
    "end_date_3",
    "pol_type_3",
)

df_policies = pl.concat(
    [
        df_policies.filter(
            pl.col(f"start_date_{idx}").is_not_null()
        ).join(
            pl.DataFrame({"year": range(MIN_YEAR, SIMULATION_END_DT.year)}),
            how = "cross"
        ).filter(
            (pl.col(f"start_date_{idx}").dt.year() <= pl.col("year")) &
            (
                (pl.col(f"end_date_{idx}").dt.year() > pl.col("year")) |
                (pl.col(f"end_date_{idx}").dt.year() == pl.col(f"start_date_{idx}").dt.year())
            )
        ).with_columns(
            pl.col(f"pol_type_{idx}").alias("pol_type"),
            pl.col(f"start_date_{idx}").dt.replace(year = pl.col("year")).alias("pol_start_dt"),
            pl.col(f"start_date_{idx}").dt.replace(year = pl.col("year")).dt.offset_by("1y").dt.offset_by("-1d").alias("pol_end_dt"),
        )
        for idx in range(1, 4)
    ],
    how = 'vertical',
)

policies_N = df_policies.height

df_policies = df_policies.select(
    pl.int_range(1, pl.len() + 1).alias("pol_no"),
    pl.col("pol_type"),
    "pol_start_dt",
    "pol_end_dt",
    pl.col("pol_start_dt").alias("endorsment_start_dt"),
    pl.col("pol_end_dt").alias("endorsment_end_dt"),
    pl.col("id").alias("client_id"),
    pl.Series("main_driver_age", truncnorm.rvs(a, b, loc=mean, scale=sd, size = policies_N).astype(int)),
    pl.Series("young_driver_age", truncnorm.rvs(a, b, loc=mean, scale=sd, size = policies_N).astype(int)),
).with_columns(
    pl.min_horizontal(pl.col("main_driver_age"), pl.col("young_driver_age")).alias("young_driver_age"),
    pl.Series("agent_id", np.random.default_rng().integers(1, agent_N + 1, size = policies_N)),
    pl.Series("vehicle_id", np.random.default_rng().integers(1, agent_N + 1, size = policies_N)),
    pl.Series("insurance_limit", np.random.default_rng().integers(1, 10, size = policies_N) * 100_000),
    pl.Series("deductible", np.random.default_rng().integers(1, 5, size = policies_N) * 500),
    pl.Series("ncd1", np.random.poisson(.03, policies_N)),
    pl.Series("ncd2", np.random.poisson(.03, policies_N)),
    pl.Series("ncd3", np.random.poisson(.03, policies_N)),
    pl.Series("premium", np.random.gamma(shape = 5, scale = 6000, size = policies_N).round(4))
).with_columns(
    (pl.col("main_driver_age") - pl.lit(17)).map_batches(
        lambda s: np.random.randint(0, s + 1)
    ).alias("main_driver_expiriance"),
    (pl.col("young_driver_age") - pl.lit(17)).map_batches(
        lambda s: np.random.randint(0, s + 1)
    ).alias("young_driver_expiriance")
).with_columns(
    pl.min_horizontal(pl.col("main_driver_expiriance"), pl.col("young_driver_expiriance")).alias("young_driver_expiriance")
)

# endorsments
# calculate zero inflated Poiss for number of endorsments for policy
list_df = []
zero_p = .15
lambda_p = 4

is_always_zero = np.random.binomial(1, zero_p, df_policies.height)
zip_cnt = np.where(is_always_zero == 1, 0, np.random.poisson(lambda_p, df_policies.height))

df_policies1 = df_policies.with_columns(
    pl.Series("num_endorsments", zip_cnt),
).with_columns(
    pl.int_ranges(0, pl.col("num_endorsments") + 1).alias("endorsment_id"),
    
    # generate random time deltas by number of endorsments
    pl.col("num_endorsments").map_elements(
        lambda n: [0.0] + (sorted(list(np.random.default_rng().random(n))) if n > 0 else []),
        return_dtype = pl.List(pl.Float64)
    ).alias("time_delta")
).explode("endorsment_id").with_columns(
    # calculate start date of endorsment
        (
            pl.col("pol_start_dt") + (
                pl.col("pol_end_dt") - pl.col("pol_start_dt")
            ) * (pl.col("time_delta").list.get((pl.col("endorsment_id"))))
        ).dt.truncate("1d").alias("endormnet_start_dt")
).sort(["pol_no", "endormnet_start_dt"], descending = [False, False]).with_columns(
    pl.coalesce(
        (pl.col("endormnet_start_dt").shift(-1).over("pol_no") - pl.duration(days = 1)),
        pl.col("pol_end_dt")
    ).alias("endorsment_end_dt")
).drop("time_delta")


changes_dict = {
    "main_driver_age": (.3, np.random.gamma(shape = 100, scale = 5, size = df_policies1.height) * random.choices([-1, 1], k = df_policies1.height)),
    "young_driver_age": (.1, np.random.gamma(shape = 100, scale = 5, size = df_policies1.height) * random.choices([-1, 1], k = df_policies1.height)),
    "address": (.3, np.zeros(df_policies1.height)),
    "agent": (.02, np.zeros(df_policies1.height)),
    "vehicle_id": (.13, np.random.gamma(shape = 1000, scale = 5, size = df_policies1.height) * random.choices([-1, 1], k = df_policies1.height)),
    "insurance_limit": (.05, np.random.gamma(shape = 50, scale = 5, size = df_policies1.height) * random.choices([-1, 1], k = df_policies1.height)),
    "deductible": (.1, np.random.gamma(shape = 100, scale = 5, size = df_policies1.height) * random.choices([-1, 1], k = df_policies1.height))
}

# create premium by change in endorsment
df_policies2 = pl.concat(
    [
        df_policies1.with_columns(
            pl.Series("change_type",
                    random.choices(list(changes_dict.keys()), list(map(lambda x: x[0], changes_dict.values())), k = df_policies1.height)
            )
        ),
        pl.DataFrame(dict(zip(changes_dict.keys(), map(lambda x: x[1], changes_dict.values())))).rename(lambda x: f"{x}_val")
    ],
    how = 'horizontal'
).with_columns(
    pl.when(pl.col("endorsment_id") == 0).then(pl.col("premium")).otherwise(
        pl.sum_horizontal(
            *[pl.when(pl.col("change_type") == k).then(pl.col(f"{k}_val")).otherwise(0) for k in changes_dict.keys()]
        )
    ).alias("premium").round(4)
).select(
    pl.exclude(*[f"{c}_val" for c in changes_dict.keys()] + ["change_type"])
)

df_policies2.select(
    "pol_no",
    "pol_type",
    pl.col("endorsment_id").cast(pl.Int32),
    "pol_start_dt",
    "pol_end_dt",
    "endorsment_start_dt",
    "endorsment_end_dt",
    "client_id",
    pl.col("main_driver_age").cast(pl.Int32),
    pl.col("young_driver_age").cast(pl.Int32),
    pl.col("main_driver_expiriance").cast(pl.Int32),
    pl.col("young_driver_expiriance").cast(pl.Int32),
    "agent_id",
    "vehicle_id",
    "insurance_limit",
    "deductible",
    pl.col("ncd1").cast(pl.Int32),
    pl.col("ncd2").cast(pl.Int32),
    pl.col("ncd3").cast(pl.Int32),
    "premium",
    pl.col("endorsment_start_dt").dt.offset_by("-1mo").dt.truncate("1mo").alias("created_at"),
    pl.col("endorsment_start_dt").dt.offset_by("-1mo").dt.truncate("1mo").alias("updated_at"),
).write_database(table_name = "prod.vehicle_policies", connection = uri, if_table_exists = "append", engine = "adbc")

print("policies done")
#################################################################