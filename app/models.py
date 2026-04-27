from datetime import datetime

from sqlalchemy import (
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

class ProcessedFTPFile(Base):
    __tablename__ = "processed_ftp_files"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(255), unique=True, nullable=False, index=True)
    processed_at = Column(DateTime, default=datetime.utcnow, nullable=False)
class Bulletin(Base):
    __tablename__ = "bulletins"

    id = Column(Integer, primary_key=True, index=True)
    source_name = Column(String(100), nullable=False)
    bulletin_header = Column(String(100), nullable=True)
    aaxx = Column(String(20), nullable=True)
    raw_text = Column(Text, nullable=False)
    received_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    reports = relationship(
        "SynopReport",
        back_populates="bulletin",
        cascade="all, delete-orphan",
    )


class SynopReport(Base):
    __tablename__ = "synop_reports"

    __table_args__ = (
        UniqueConstraint("station_code", "aaxx", "raw_synop", name="uq_synop_report_unique_raw"),
    )

    id = Column(Integer, primary_key=True, index=True)
    bulletin_id = Column(Integer, ForeignKey("bulletins.id"), nullable=False)

    station_code = Column(String(20), index=True, nullable=True)
    aaxx = Column(String(20), nullable=True)
    raw_synop = Column(Text, nullable=False)
    decoded_json = Column(JSONB, nullable=True)

    observation_day = Column(Integer, nullable=True)
    observation_hour = Column(Integer, nullable=True)
    observation_datetime = Column(DateTime, index=True, nullable=True)

    air_temperature = Column(Float, nullable=True)
    dewpoint_temperature = Column(Float, nullable=True)
    relative_humidity = Column(Float, nullable=True)

    station_pressure = Column(Float, nullable=True)
    sea_level_pressure = Column(Float, nullable=True)

    wind_direction = Column(Float, nullable=True)
    wind_speed = Column(Float, nullable=True)

    visibility = Column(Float, nullable=True)
    lowest_cloud_base = Column(Float, nullable=True)
    present_weather = Column(Integer, nullable=True)

    maximum_temperature = Column(Float, nullable=True)
    minimum_temperature = Column(Float, nullable=True)
    cloud_cover = Column(Float, nullable=True)
    snow_depth = Column(Float, nullable=True)
    precipitation_24h = Column(Float, nullable=True)

    status = Column(String(20), nullable=False, default="ok")
    error = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    bulletin = relationship("Bulletin", back_populates="reports")