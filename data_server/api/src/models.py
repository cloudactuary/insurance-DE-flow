
from sqlalchemy import create_engine, Column, Integer, String, Date, Float, BigInteger, ForeignKey# , MetaData
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
import os

# metadata = MetaData(schema="prod")

Base = declarative_base()

class Client(Base):
    __tablename__ = "clients"
    __table_args__ = {"schema": "prod"}

    id = Column(BigInteger, primary_key=True, index=True)
    join_date = Column(Date, nullable=False)
    birth_dt = Column(Date, nullable=False)
    name = Column(String, nullable=False)
    surname = Column(String, nullable=False)
    gender = Column(String, nullable=False)
    city = Column(String)
    street_name = Column(String)
    house_number = Column(String)
    phone_number = Column(String)
    email = Column(String)

    policies = relationship("VehiclePolicy", back_populates="client")

class Vehicle(Base):
    __tablename__ = "vehicles"
    __table_args__ = {"schema": "prod"}

    id = Column(BigInteger, primary_key=True, index=True)
    plate_id = Column(String, unique=True)
    make = Column(String, nullable=False)
    model = Column(String, nullable=False)
    year = Column(Integer, nullable=False)
    category = Column(String)
    engine_capacity = Column(Integer, nullable=False)
    horse_power = Column(Integer, nullable=False)
    number_seats = Column(Integer, nullable=False)
    fuel_type = Column(String, nullable=False)
    transmission = Column(String, nullable=False)
    color = Column(String, nullable=False)

    policies = relationship("VehiclePolicy", back_populates="vehicle")



class Agent(Base):
    __tablename__ = "agents"
    __table_args__ = {"schema": "prod"}

    agent_id = Column(BigInteger, primary_key=True, index=True)
    name = Column(String)

    policies = relationship("VehiclePolicy", back_populates="agent")

class VehiclePolicy(Base):
    __tablename__ = "vehicle_policies"
    __table_args__ = {"schema": "prod"}

    row_id = Column(BigInteger, primary_key=True, index=True)
    pol_no = Column(BigInteger, nullable=False)
    pol_type = Column(String, nullable=False)
    endorsment_id = Column(Integer, nullable=False)
    pol_start_dt = Column(Date, nullable=False)
    pol_end_dt = Column(Date, nullable=False)
    endorsment_start_dt = Column(Date, nullable=False)
    endorsment_end_dt = Column(Date, nullable=False)
    client_id = Column(BigInteger, ForeignKey("prod.clients.id"), nullable=False)
    main_driver_age = Column(Integer, nullable=False)
    young_driver_age = Column(Integer, nullable=False)
    main_driver_expiriance = Column(Integer, nullable=False)
    young_driver_expiriance = Column(Integer, nullable=False)
    agent_id = Column(BigInteger, ForeignKey("prod.agents.agent_id"), nullable=False)
    vehicle_id = Column(BigInteger, ForeignKey("prod.vehicles.id"), nullable=False)
    insurance_limit = Column(BigInteger)
    deductible = Column(BigInteger)
    ncd1 = Column(Integer)
    ncd2 = Column(Integer)
    ncd3 = Column(Integer)
    premium = Column(Float)
    created_at = Column(Date)
    updated_at = Column(Date)

    client = relationship("Client", back_populates="policies")
    agent = relationship("Agent", back_populates="policies")
    vehicle = relationship("Vehicle", back_populates="policies")


