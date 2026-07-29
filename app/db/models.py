from sqlalchemy import (Column, String, Float, Integer, Boolean, DateTime, ForeignKey, Enum as SAEnum, Index)
from sqlalchemy.orm import declarative_base, relationship
from datetime import datetime
import enum 
import uuid

Base = declarative_base()

def generate_uuid() -> str:
    return str(uuid.uuid4())

class DriverStatus(str, enum.Enum):
    AVAILABLE = "available"
    BOOKED = "booked"
    OFFLINE = "offline"

class User(Base):

    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    email = Column(String(255), unique=True, nullable=False, index=True)
    full_name = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    wallet = relationship("Wallet", back_populates="user", uselist=False)

class Wallet(Base):

    __tablename__ = "wallets"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, unique=True, index=True)
    balance = Column(Float, nullable=False, default=0.0)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="wallet")

class Driver(Base):

    __tablename__ = "drivers"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    full_name = Column(String(255), nullable=False)
    status = Column(SAEnum(DriverStatus), nullable=False, default=DriverStatus.AVAILABLE, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class TripRecord(Base):

    __tablename__ = "trips"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    rider_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    driver_id = Column(String(36), ForeignKey("drivers.id"), nullable=True, index=True)
    status = Column(String(50), nullable=False, default="requested")
    fare = Column(Float, nullable=True)
    distance_km = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    completed_at = Column(DateTime, nullable=True)


#Composite index
Index("ix_trips_rider_created", TripRecord.rider_id, TripRecord.created_at)
