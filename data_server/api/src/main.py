from fastapi import FastAPI, Depends, Query
from fastapi import HTTPException
from sqlalchemy import func
from datetime import datetime, date
import calendar
import math

import models
import schemas
from middleware import rate_limiter
from database import engine, get_db


models.Base.metadata.create_all(bind=engine)

app = FastAPI()

@app.get("/policies/", dependencies=[Depends(rate_limiter)], response_model=schemas.PaginatedPolicies)
def get_policies(
    policies_filter_params: schemas.PolicyFilter = Depends(),
    db = Depends(get_db)
):
    # Calculate first and last day of the requested month
    first_day = date(policies_filter_params.year, policies_filter_params.month, 1)
    last_day = date(policies_filter_params.year, policies_filter_params.month, calendar.monthrange(policies_filter_params.year, policies_filter_params.month)[1])
    
    # Pagination logic
    limit = 25
    offset = (policies_filter_params.page - 1) * limit

    # Base filters
    date_filters = [
        models.VehiclePolicy.endorsment_start_dt <= last_day,
        models.VehiclePolicy.endorsment_end_dt >= first_day
    ]

    # Query: policies overlapping with the requested month
    total_count = db.query(func.count( models.VehiclePolicy.row_id)).filter(*date_filters).scalar()

    total_pages = math.ceil(total_count / limit) if total_count > 0 else 0

    if total_pages < policies_filter_params.page:
        raise HTTPException(status_code=404, detail="Page not found")


    # Quering policies overlapping with the requested month
    query = db.query(
        models.VehiclePolicy,
        models.Client,
        models.Vehicle,
        models.Agent
    ).join(models.Client, models.VehiclePolicy.client_id == models.Client.id) \
     .join(models.Vehicle, models.VehiclePolicy.vehicle_id == models.Vehicle.id) \
     .join(models.Agent, models.VehiclePolicy.agent_id == models.Agent.agent_id) \
     .filter(* date_filters)

    results = query.offset(offset).limit(limit).all()

    data = []
    
    for p, c, v, a in results:
        data.append({
            "pol_no": p.pol_no,
            "pol_type": p.pol_type,
            "endorsment_id": p.endorsment_id,
            "pol_start_dt": p.pol_start_dt,
            "pol_end_dt": p.pol_end_dt,
            "endorsment_start_dt": p.endorsment_start_dt,
            "endorsment_end_dt": p.endorsment_end_dt,
            "client_id": c.id,
            "client_name": f"{c.name} {c.surname}",
            "client_dob": c.birth_dt,
            "client_gender": c.gender,
            "client_address": f"{c.house_number} {c.street_name}" if c.house_number and c.street_name else (c.street_name or ""),
            "client_city": c.city,
            "client_state": None,
            "client_country": None,
            "client_pincode": None,
            "client_phone": c.phone_number,
            "client_email": c.email,
            "main_driver_age": p.main_driver_age,
            "young_driver_age": p.young_driver_age,
            "main_driver_expiriance": p.main_driver_expiriance,
            "young_driver_expiriance": p.young_driver_expiriance,
            "vehicle_id": v.id,
            "vehicle_make": v.make,
            "vehicle_model": v.model,
            "vehicle_year": v.year,
            "vehicle_color": v.color,
            "agent_id": a.agent_id,
            "agent_name": a.name,
            "insurance_limit": p.insurance_limit,
            "premium": p.premium,
            "deductible": p.deductible,
            "ncd1": p.ncd1,
            "ncd2": p.ncd2,
            "ncd3": p.ncd3,
        })

    return {
        "page": policies_filter_params.page,
        "total_rows": total_count,
        "data": data,
    }



if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="debug")