from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import date

class PolicyFilter(BaseModel):
    year: int = Field(..., ge = 1950, le = 2050, description = "Year of Policy")
    month: int = Field(..., ge = 1, le = 12, description = "Month of Policy")
    page: int = Field(..., ge = 1, description = "Page Number")
    

class PolicyData(BaseModel):
    pol_no: int
    pol_type: str
    endorsment_id: int
    pol_start_dt: date
    pol_end_dt: date
    endorsment_start_dt: date
    endorsment_end_dt: date
    client_id: int
    client_name: str
    client_dob: date
    client_gender: str
    client_address: str
    client_city: Optional[str]
    client_state: Optional[str] = None
    client_country: Optional[str] = None
    client_pincode: Optional[str] = None
    client_phone: Optional[str]
    client_email: Optional[str]
    main_driver_age: int
    young_driver_age: int
    main_driver_expiriance: int
    young_driver_expiriance: int
    vehicle_id: int
    vehicle_make: str
    vehicle_model: str
    vehicle_year: int
    vehicle_color: str
    agent_id: int
    agent_name: Optional[str]
    insurance_limit: Optional[int]
    premium: Optional[float]
    deductible: Optional[int]
    ncd1: Optional[int]
    ncd2: Optional[int]
    ncd3: Optional[int]

    class Config:
        from_attributes = True

class PaginatedPolicies(BaseModel):
    page: int
    total_rows: int
    data: List[PolicyData]
