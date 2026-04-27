from __future__ import annotations

from datetime import datetime

from app.database import SessionLocal
from app.models import Bulletin, SynopReport
from app.services.decoder import decode_synop
from app.services.parser import extract_synop_messages, extract_file_datetime_info


def process_file_text(file_text: str, source_file: str) -> dict:
    messages = extract_synop_messages(file_text)
    file_info = extract_file_datetime_info(file_text)

    now = datetime.utcnow()
    year = now.year
    month = now.month

    db = SessionLocal()

    saved_count = 0
    error_count = 0
    skipped_duplicates = 0

    try:
        bulletin = Bulletin(
            source_name=source_file,
            bulletin_header=None,
            aaxx=file_info.get("raw_aaxx"),
            raw_text=file_text,
        )
        db.add(bulletin)
        db.flush()

        for raw_message in messages:
            try:
                decoded = decode_synop(raw_message, year, month)

                station_code = decoded.get("station_code")
                observation_day = decoded.get("observation_day")
                observation_hour = decoded.get("observation_hour")

                existing = db.query(SynopReport).filter(
                    SynopReport.station_code == (str(station_code) if station_code is not None else None),
                    SynopReport.aaxx == file_info.get("raw_aaxx"),
                    SynopReport.raw_synop == raw_message,
                ).first()

                if existing:
                    skipped_duplicates += 1
                    continue

                observation_datetime = None
                if observation_day is not None and observation_hour is not None:
                    try:
                        observation_datetime = datetime(
                            year=year,
                            month=month,
                            day=observation_day,
                            hour=observation_hour,
                        )
                    except ValueError:
                        observation_datetime = None

                report = SynopReport(
                    bulletin_id=bulletin.id,
                    station_code=str(station_code) if station_code is not None else None,
                    aaxx=file_info.get("raw_aaxx"),
                    raw_synop=raw_message,
                    decoded_json=decoded.get("decoded_json"),
                    observation_day=observation_day,
                    observation_hour=observation_hour,
                    observation_datetime=observation_datetime,
                    air_temperature=decoded.get("air_temperature"),
                    dewpoint_temperature=decoded.get("dewpoint_temperature"),
                    relative_humidity=decoded.get("relative_humidity"),
                    station_pressure=decoded.get("station_pressure"),
                    sea_level_pressure=decoded.get("sea_level_pressure"),
                    wind_direction=decoded.get("wind_direction"),
                    wind_speed=decoded.get("wind_speed"),
                    visibility=decoded.get("visibility"),
                    lowest_cloud_base=decoded.get("lowest_cloud_base"),
                    present_weather=decoded.get("present_weather"),
                    maximum_temperature=decoded.get("maximum_temperature"),
                    minimum_temperature=decoded.get("minimum_temperature"),
                    cloud_cover=decoded.get("cloud_cover"),
                    snow_depth=decoded.get("snow_depth"),
                    precipitation_24h=decoded.get("precipitation_24h"),
                    status="ok",
                    error=None,
                )

                db.add(report)
                saved_count += 1

            except Exception as e:
                report = SynopReport(
                    bulletin_id=bulletin.id,
                    station_code=None,
                    aaxx=file_info.get("raw_aaxx"),
                    raw_synop=raw_message,
                    decoded_json=None,
                    observation_day=None,
                    observation_hour=None,
                    observation_datetime=None,
                    air_temperature=None,
                    dewpoint_temperature=None,
                    relative_humidity=None,
                    station_pressure=None,
                    sea_level_pressure=None,
                    wind_direction=None,
                    wind_speed=None,
                    visibility=None,
                    lowest_cloud_base=None,
                    present_weather=None,
                    maximum_temperature=None,
                    minimum_temperature=None,
                    cloud_cover=None,
                    snow_depth=None,
                    precipitation_24h=None,
                    status="error",
                    error=str(e),
                )
                db.add(report)
                error_count += 1

        db.commit()

        return {
            "source_file": source_file,
            "messages_found": len(messages),
            "saved_count": saved_count,
            "error_count": error_count,
            "skipped_duplicates": skipped_duplicates,
            "bulletin_id": bulletin.id,
        }

    except Exception:
        db.rollback()
        raise
    finally:
        db.close()