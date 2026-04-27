from datetime import date, datetime, time
from fastapi.responses import StreamingResponse
from fastapi import APIRouter, Depends, Request
from fastapi.templating import Jinja2Templates
from sqlalchemy import desc, func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import SynopReport
from app.services.stations import get_station_name
from app.services.word_export import build_word_document

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


@router.get("/")
def dashboard(request: Request):
    return templates.TemplateResponse(
        request,
        "dashboard.html",
        {"request": request},
    )

@router.get("/api/reports/export-word")
def export_word(
    selected_date: str | None = None,
    selected_hour: int | None = None,
    db: Session = Depends(get_db),
):
    if selected_date and selected_hour is not None:
        d = date.fromisoformat(selected_date)
        dt = datetime.combine(d, time(hour=selected_hour))
    else:
        latest = (
            db.query(SynopReport.observation_datetime)
            .filter(SynopReport.observation_datetime.isnot(None))
            .order_by(desc(SynopReport.observation_datetime))
            .first()
        )
        dt = latest[0] if latest else None

    if dt is None:
        return {"error": "Нет данных для экспорта"}

    rows = (
        db.query(SynopReport)
        .filter(SynopReport.observation_datetime == dt)
        .order_by(SynopReport.station_code.asc())
        .all()
    )

    prepared_rows = [
        {
            "id": r.id,
            "station_code": r.station_code,
            "station_name": get_station_name(r.station_code),
            "air_temperature": r.air_temperature,
            "dewpoint_temperature": r.dewpoint_temperature,
            "maximum_temperature": r.maximum_temperature,
            "minimum_temperature": r.minimum_temperature,
            "relative_humidity": r.relative_humidity,
            "station_pressure": r.station_pressure,
            "sea_level_pressure": r.sea_level_pressure,
            "wind_direction": r.wind_direction,
            "wind_speed": r.wind_speed,
            "visibility": r.visibility,
            "lowest_cloud_base": r.lowest_cloud_base,
            "cloud_cover": r.cloud_cover,
            "snow_depth": r.snow_depth,
            "precipitation_24h": r.precipitation_24h,
            "present_weather": r.present_weather,
            "status": r.status,
        }
        for r in rows
    ]

    file_dt = dt.strftime("%Y-%m-%d_%H-%M")
    display_dt = dt.strftime("%d.%m.%Y %H:%M")

    buffer = build_word_document(display_dt, prepared_rows)

    return StreamingResponse(
        buffer,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={
            "Content-Disposition": f'attachment; filename="weather_{file_dt}.docx"'
        },
    )
@router.get("/api/available-dates")
def available_dates(db: Session = Depends(get_db)):
    rows = (
        db.query(func.date(SynopReport.observation_datetime))
        .filter(SynopReport.observation_datetime.isnot(None))
        .distinct()
        .order_by(desc(func.date(SynopReport.observation_datetime)))
        .all()
    )

    items = [row[0].isoformat() for row in rows if row[0] is not None]
    latest = items[0] if items else None

    return {
        "latest": latest,
        "items": items,
    }


@router.get("/api/available-hours")
def available_hours(selected_date: str | None = None, db: Session = Depends(get_db)):
    allowed_hours = [0, 3, 6, 9, 12, 15, 18, 21]

    if selected_date:
        selected = date.fromisoformat(selected_date)

        rows = (
            db.query(func.extract("hour", SynopReport.observation_datetime))
            .filter(SynopReport.observation_datetime.isnot(None))
            .filter(func.date(SynopReport.observation_datetime) == selected)
            .distinct()
            .order_by(func.extract("hour", SynopReport.observation_datetime))
            .all()
        )

        existing_hours = {int(row[0]) for row in rows if row[0] is not None}
    else:
        existing_hours = set()

    return {
        "items": [
            {
                "hour": h,
                "label": f"{h:02d}:00",
                "available": h in existing_hours,
            }
            for h in allowed_hours
        ]
    }


@router.get("/api/reports/by-date-hour")
def reports_by_date_hour(
    selected_date: str | None = None,
    selected_hour: int | None = None,
    db: Session = Depends(get_db),
):
    if selected_date and selected_hour is not None:
        d = date.fromisoformat(selected_date)
        dt = datetime.combine(d, time(hour=selected_hour))
    else:
        latest = (
            db.query(SynopReport.observation_datetime)
            .filter(SynopReport.observation_datetime.isnot(None))
            .order_by(desc(SynopReport.observation_datetime))
            .first()
        )
        dt = latest[0] if latest else None

    if dt is None:
        return {
            "selected_datetime": None,
            "rows": [],
        }

    rows = (
        db.query(SynopReport)
        .filter(SynopReport.observation_datetime == dt)
        .order_by(SynopReport.station_code.asc())
        .all()
    )

    return {
        "selected_datetime": dt.isoformat(),
        "rows": [
            {
                "id": r.id,
                "station_code": r.station_code,
                "station_name": get_station_name(r.station_code),
                "air_temperature": r.air_temperature,
                "dewpoint_temperature": r.dewpoint_temperature,
                "maximum_temperature": r.maximum_temperature,
                "minimum_temperature": r.minimum_temperature,
                "relative_humidity": r.relative_humidity,
                "station_pressure": r.station_pressure,
                "sea_level_pressure": r.sea_level_pressure,
                "wind_direction": r.wind_direction,
                "wind_speed": r.wind_speed,
                "cloud_cover": r.cloud_cover,
                "snow_depth": r.snow_depth,
                "precipitation_24h": r.precipitation_24h,
                "present_weather": r.present_weather,
                "status": r.status,
            }
            for r in rows
        ],
    }


@router.get("/api/reports/latest")
def latest_reports(limit: int = 100, db: Session = Depends(get_db)):
    rows = (
        db.query(SynopReport)
        .order_by(desc(SynopReport.id))
        .limit(limit)
        .all()
    )

    return [
        {
            "id": r.id,
            "station_code": r.station_code,
            "station_name": get_station_name(r.station_code),
            "air_temperature": r.air_temperature,
            "dewpoint_temperature": r.dewpoint_temperature,
            "relative_humidity": r.relative_humidity,
            "station_pressure": r.station_pressure,
            "sea_level_pressure": r.sea_level_pressure,
            "wind_direction": r.wind_direction,
            "wind_speed": r.wind_speed,
            "visibility": r.visibility,
            "lowest_cloud_base": r.lowest_cloud_base,
            "present_weather": r.present_weather,
            "maximum_temperature": r.maximum_temperature,
            "minimum_temperature": r.minimum_temperature,
            "cloud_cover": r.cloud_cover,
            "snow_depth": r.snow_depth,
            "precipitation_24h": r.precipitation_24h,
            "status": r.status,
            "error": r.error,
            "observation_datetime": r.observation_datetime.isoformat() if r.observation_datetime else None,
        }
        for r in rows
    ]


@router.get("/api/reports/{report_id}")
def report_details(report_id: int, db: Session = Depends(get_db)):
    row = db.query(SynopReport).filter(SynopReport.id == report_id).first()
    if not row:
        return {"error": "Not found"}

    return {
        "id": row.id,
        "station_code": row.station_code,
        "station_name": get_station_name(row.station_code),
        "raw_synop": row.raw_synop,
        "status": row.status,
        "error": row.error,
        "observation_datetime": row.observation_datetime.isoformat() if row.observation_datetime else None,
        "decoded_json": row.decoded_json or {},
    }