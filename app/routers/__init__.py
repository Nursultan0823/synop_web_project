from fastapi import APIRouter, Depends, Request
from fastapi.templating import Jinja2Templates
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import SynopReport

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


@router.get("/")
def dashboard(request: Request):
    return templates.TemplateResponse(
        request,
        "dashboard.html",
        {"request": request},
    )


@router.get("/api/reports/latest")
def latest_reports(limit: int = 100, db: Session = Depends(get_db)):
    limit = min(max(limit, 1), 200)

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
            "air_temperature": r.air_temperature,
            "dewpoint_temperature": r.dewpoint_temperature,
            "station_pressure": r.station_pressure,
            "sea_level_pressure": r.sea_level_pressure,
            "wind_direction": r.wind_direction,
            "wind_speed": r.wind_speed,
            "status": r.status,
            "error": r.error,
            "observation_datetime": r.observation_datetime.isoformat() if r.observation_datetime else None,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]