from datetime import datetime, date, timezone
from sqlalchemy import (Column, Integer, String, Float, Text, DateTime, Date, Boolean,
                        ForeignKey, Index, Sequence, JSON, text)
from sqlalchemy.orm import relationship
from geoalchemy2 import Geometry
from .database import Base
from . import constants as C


def utcnow():
    return datetime.now(timezone.utc)


tree_code_seq = Sequence("tree_code_seq")


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, nullable=False, index=True)
    phone = Column(String(20), nullable=False)
    password_hash = Column(String(100), nullable=False)
    role = Column(String(20), nullable=False, default=C.CITIZEN)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class Ward(Base):
    __tablename__ = "wards"
    id = Column(Integer, primary_key=True)          # = ward_id from Ward_Master.xlsx
    ward_no = Column(Integer, nullable=False)
    name = Column(String(100), nullable=False)
    kml_url = Column(Text)
    geom = Column(Geometry("MULTIPOLYGON", srid=4326, spatial_index=True))


class Location(Base):
    __tablename__ = "locations"
    id = Column(Integer, primary_key=True)
    ward_id = Column(Integer, ForeignKey("wards.id"), index=True)
    name = Column(String(150), nullable=False)
    geom = Column(Geometry("POINT", srid=4326, spatial_index=True), nullable=False)
    capacity = Column(Integer, nullable=False)
    soil_ph = Column(Float)
    soil_type = Column(String(60))
    sunlight = Column(String(10))                    # FULL | PARTIAL
    rainfall_mm = Column(Float)                      # optional override of Panvel default
    status = Column(String(12), nullable=False, default=C.VACANT, index=True)
    allotted_to = Column(Integer, ForeignKey("users.id"))
    ward = relationship("Ward")


class Application(Base):
    __tablename__ = "applications"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    location_id = Column(Integer, ForeignKey("locations.id"))   # null = "assign me one in my ward"
    ward_id = Column(Integer, ForeignKey("wards.id"))
    note = Column(Text)
    status = Column(String(10), nullable=False, default=C.PENDING, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    decided_at = Column(DateTime(timezone=True))
    __table_args__ = (
        # DB-level guarantee: a location can be APPROVED only once -> no double allotment
        Index("uq_one_approved_per_location", "location_id", unique=True,
              postgresql_where=text("status = 'APPROVED'")),
    )


class Notification(Base):
    __tablename__ = "notifications"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    message = Column(Text, nullable=False)
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class TreeSpecies(Base):
    __tablename__ = "tree_species"
    id = Column(Integer, primary_key=True)
    tree_cd = Column(Integer, unique=True)
    local_name = Column(String(120), nullable=False)
    scientific_name = Column(String(160))
    tree_type = Column(String(60))
    soil_text = Column(String(120))
    soil_tokens = Column(JSON, default=list)
    water_need = Column(String(60))
    weather = Column(String(60))
    sunlight_text = Column(String(60))
    sunlight = Column(String(10))                    # FULL | PARTIAL | BOTH
    ph_min = Column(Float); ph_max = Column(Float)
    temp_min = Column(Float); temp_max = Column(Float)
    rain_min = Column(Float); rain_max = Column(Float)
    suitability = Column(Text)
    planting_suggestion = Column(Text)
    growth_notes = Column(Text)
    fertilizers = Column(Text)
    diseases = relationship("TreeDisease", back_populates="species", cascade="all, delete-orphan")


class TreeDisease(Base):
    __tablename__ = "tree_diseases"
    id = Column(Integer, primary_key=True)
    species_id = Column(Integer, ForeignKey("tree_species.id"), index=True, nullable=False)
    name = Column(String(200), nullable=False)
    cure = Column(Text)                              # NULL until the horticulture team fills it
    species = relationship("TreeSpecies", back_populates="diseases")


class Plantation(Base):
    __tablename__ = "plantations"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    location_id = Column(Integer, ForeignKey("locations.id"), nullable=False, unique=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    planned = relationship("PlannedTree", cascade="all, delete-orphan")


class PlannedTree(Base):
    __tablename__ = "planned_trees"
    id = Column(Integer, primary_key=True)
    plantation_id = Column(Integer, ForeignKey("plantations.id"), nullable=False)
    species_id = Column(Integer, ForeignKey("tree_species.id"), nullable=False)
    count = Column(Integer, nullable=False)


class Tree(Base):
    __tablename__ = "trees"
    id = Column(Integer, primary_key=True)
    tree_code = Column(String(30), unique=True, nullable=False)
    species_id = Column(Integer, ForeignKey("tree_species.id"), nullable=False)
    plantation_id = Column(Integer, ForeignKey("plantations.id"), nullable=False, index=True)
    location_id = Column(Integer, ForeignKey("locations.id"), nullable=False, index=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    geom = Column(Geometry("POINT", srid=4326, spatial_index=True), nullable=False)
    planted_on = Column(Date, default=date.today)
    photo_path = Column(Text, nullable=False)
    status = Column(String(15), nullable=False, default=C.PLANTED, index=True)
    deleted_at = Column(DateTime(timezone=True))     # soft delete (dead trees)
    species = relationship("TreeSpecies")


class Inspection(Base):
    """Append-only history: a new inspection never overwrites an old one."""
    __tablename__ = "inspections"
    id = Column(Integer, primary_key=True)
    tree_id = Column(Integer, ForeignKey("trees.id"), nullable=False, index=True)
    inspector_id = Column(Integer, ForeignKey("users.id"))
    source = Column(String(10), default="GROUND")    # GROUND | DRONE
    photo_path = Column(Text, nullable=False)
    geom = Column(Geometry("POINT", srid=4326))
    status = Column(String(15))
    green_fraction = Column(Float)
    yellow_brown_fraction = Column(Float)
    disease_name = Column(String(200))
    confidence = Column(Float)
    cure = Column(Text)
    fertilizers = Column(Text)                       # species' Required_Fertilizers from the sheet
    advice = Column(JSON)
    error = Column(Text)                             # set when a 3rd-party call failed -> Retry
    created_at = Column(DateTime(timezone=True), default=utcnow)


class AuditLog(Base):
    __tablename__ = "audit_log"
    id = Column(Integer, primary_key=True)
    entity = Column(String(30)); entity_id = Column(Integer)
    action = Column(String(40)); detail = Column(JSON)
    user_id = Column(Integer)
    created_at = Column(DateTime(timezone=True), default=utcnow)
