import os
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Float, Boolean, Text, DateTime, ForeignKey
)
from sqlalchemy.orm import relationship
from database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100), unique=True, nullable=False, default="farmer")
    email = Column(String(150), unique=True, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    farms = relationship("Farm", back_populates="user", cascade="all, delete-orphan")


class Farm(Base):
    __tablename__ = "farms"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    name = Column(String(150), nullable=False, default="My Farm")
    farmer_name = Column(String(150), nullable=True, default="Farmer")
    location = Column(String(200), nullable=False, default="Maharashtra")
    latitude = Column(Float, nullable=False, default=19.7515)
    longitude = Column(Float, nullable=False, default=75.7139)
    state = Column(String(100), nullable=False, default="Maharashtra")
    district = Column(String(100), nullable=True, default="Aurangabad")
    farm_area = Column(Float, nullable=True, default=5.0)  # in acres

    # Soil baseline
    soil_type = Column(String(50), nullable=False, default="Loamy")
    ph = Column(Float, nullable=False, default=6.7)
    nitrogen = Column(Float, nullable=False, default=60.0)
    phosphorus = Column(Float, nullable=False, default=45.0)
    potassium = Column(Float, nullable=False, default=50.0)
    soil_moisture = Column(Float, nullable=False, default=55.0)
    irrigation_available = Column(Boolean, nullable=False, default=True)

    # Crop cycle
    current_crop = Column(String(100), nullable=True, default="Bajra")
    current_crop_stage = Column(String(100), nullable=True, default="Vegetative")
    season = Column(String(50), nullable=False, default="Kharif")
    sowing_date = Column(String(50), nullable=True)
    expected_harvest_date = Column(String(50), nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="farms")
    soil_profiles = relationship("SoilProfile", back_populates="farm", cascade="all, delete-orphan")
    risk_records = relationship("RiskHistory", back_populates="farm", cascade="all, delete-orphan")
    scenario_runs = relationship("ScenarioHistory", back_populates="farm", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "farmer_name": self.farmer_name,
            "location": self.location,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "state": self.state,
            "district": self.district,
            "farm_area": self.farm_area,
            "soil_type": self.soil_type,
            "ph": self.ph,
            "nitrogen": self.nitrogen,
            "phosphorus": self.phosphorus,
            "potassium": self.potassium,
            "soil_moisture": self.soil_moisture,
            "irrigation_available": self.irrigation_available,
            "current_crop": self.current_crop,
            "current_crop_stage": self.current_crop_stage,
            "season": self.season,
            "sowing_date": self.sowing_date,
            "expected_harvest_date": self.expected_harvest_date,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }


class SoilProfile(Base):
    __tablename__ = "soil_profiles"

    id = Column(Integer, primary_key=True, index=True)
    farm_id = Column(Integer, ForeignKey("farms.id"), nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)
    soil_type = Column(String(50), nullable=False)
    ph = Column(Float, nullable=False)
    nitrogen = Column(Float, nullable=False)
    phosphorus = Column(Float, nullable=False)
    potassium = Column(Float, nullable=False)
    moisture = Column(Float, nullable=False)
    soil_suitability_score = Column(Float, nullable=True)
    soil_stress_score = Column(Float, nullable=True)

    farm = relationship("Farm", back_populates="soil_profiles")


class ClimateObservation(Base):
    __tablename__ = "climate_observations"

    id = Column(Integer, primary_key=True, index=True)
    farm_id = Column(Integer, ForeignKey("farms.id"), nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    location = Column(String(150), nullable=False)
    temperature = Column(Float, nullable=False)
    humidity = Column(Float, nullable=False)
    precipitation = Column(Float, nullable=False)
    rainfall_7day = Column(Float, nullable=False)
    wind_speed = Column(Float, nullable=True)
    weather_condition = Column(String(100), nullable=True)
    temperature_anomaly = Column(Float, nullable=True)
    rainfall_anomaly_percent = Column(Float, nullable=True)
    climate_anomaly_score = Column(Float, nullable=True)


class CropRecommendation(Base):
    __tablename__ = "crop_recommendations"

    id = Column(Integer, primary_key=True, index=True)
    farm_id = Column(Integer, ForeignKey("farms.id"), nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    crop_name = Column(String(100), nullable=False)
    suitability_score = Column(Float, nullable=False)
    ml_confidence = Column(Float, nullable=True)
    ml_predicted_crop = Column(String(100), nullable=True)
    recommendation_rank = Column(Integer, default=1)
    season = Column(String(50), nullable=True)
    reason = Column(Text, nullable=True)


class RiskHistory(Base):
    __tablename__ = "risk_history"

    id = Column(Integer, primary_key=True, index=True)
    farm_id = Column(Integer, ForeignKey("farms.id"), nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)

    # Weather & anomalies
    temperature = Column(Float, nullable=False)
    humidity = Column(Float, nullable=False)
    rainfall = Column(Float, nullable=False)
    temperature_anomaly = Column(Float, nullable=False)
    rainfall_anomaly = Column(Float, nullable=False)
    climate_anomaly_score = Column(Float, nullable=False)

    # Stress breakdowns
    heat_stress = Column(Float, nullable=False)
    excess_rainfall_stress = Column(Float, nullable=False)
    rainfall_deficit_stress = Column(Float, nullable=False)
    soil_stress = Column(Float, nullable=False)

    # Crop and risk metrics
    crop_name = Column(String(100), nullable=False)
    crop_suitability = Column(Float, nullable=False)
    crop_failure_risk = Column(Float, nullable=False)
    crop_resilience = Column(Float, nullable=False)
    dominant_risk = Column(String(100), nullable=False)
    risk_level = Column(String(50), nullable=False)
    climate_risk = Column(Float, nullable=False)
    crop_vulnerability = Column(Float, nullable=False)
    climate_stress = Column(Float, nullable=False)

    farm = relationship("Farm", back_populates="risk_records")

    def to_dict(self):
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "temperature": round(self.temperature, 1),
            "humidity": round(self.humidity, 1),
            "rainfall": round(self.rainfall, 1),
            "temperature_anomaly": round(self.temperature_anomaly, 2),
            "rainfall_anomaly": round(self.rainfall_anomaly, 1),
            "climate_anomaly_score": round(self.climate_anomaly_score, 1),
            "heat_stress": round(self.heat_stress, 1),
            "excess_rainfall_stress": round(self.excess_rainfall_stress, 1),
            "rainfall_deficit_stress": round(self.rainfall_deficit_stress, 1),
            "soil_stress": round(self.soil_stress, 1),
            "crop_name": self.crop_name,
            "crop_suitability": round(self.crop_suitability, 1),
            "crop_failure_risk": round(self.crop_failure_risk, 1),
            "crop_resilience": round(self.crop_resilience, 1),
            "dominant_risk": self.dominant_risk,
            "risk_level": self.risk_level,
            "climate_risk": round(self.climate_risk, 1),
            "crop_vulnerability": round(self.crop_vulnerability, 1),
            "climate_stress": round(self.climate_stress, 1)
        }


class ScenarioHistory(Base):
    __tablename__ = "scenario_history"

    id = Column(Integer, primary_key=True, index=True)
    farm_id = Column(Integer, ForeignKey("farms.id"), nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    rainfall_change_percent = Column(Float, nullable=False)
    temperature_change = Column(Float, nullable=False)
    simulated_crop = Column(String(100), nullable=False)
    simulated_suitability = Column(Float, nullable=False)
    simulated_risk = Column(Float, nullable=False)
    dominant_risk = Column(String(100), nullable=True)

    farm = relationship("Farm", back_populates="scenario_runs")


class PlantScan(Base):
    __tablename__ = "plant_scans"

    id = Column(Integer, primary_key=True, index=True)
    farm_id = Column(Integer, ForeignKey("farms.id"), nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    identified_plant = Column(String(100), nullable=True)
    condition = Column(String(100), nullable=True)
    confidence = Column(String(50), nullable=True)
    main_concern = Column(Text, nullable=True)
    recommended_action = Column(Text, nullable=True)


class AIConversation(Base):
    __tablename__ = "ai_conversations"

    id = Column(Integer, primary_key=True, index=True)
    farm_id = Column(Integer, ForeignKey("farms.id"), nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    user_question = Column(Text, nullable=False)
    assistant_answer = Column(Text, nullable=False)
    model_used = Column(String(50), nullable=True)
