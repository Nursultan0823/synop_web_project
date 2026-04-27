from __future__ import annotations

import os

from fastapi import APIRouter, HTTPException, Query
from dotenv import load_dotenv
from app.services.ftp_ingest import FTPIngestService

load_dotenv()

router = APIRouter(prefix="/ingest", tags=["ingest"])


def get_ftp_service() -> FTPIngestService:
    host = os.getenv("FTP_HOST")
    username = os.getenv("FTP_USERNAME")
    password = os.getenv("FTP_PASSWORD")
    remote_dir = os.getenv("FTP_REMOTE_DIR", "/")
    port = int(os.getenv("FTP_PORT", "21"))

    print("FTP_HOST =", host)
    print("FTP_PORT =", port)
    print("FTP_USERNAME =", username)
    print("FTP_PASSWORD =", password)
    print("FTP_REMOTE_DIR =", remote_dir)

    if not host or not username or not password:
        raise ValueError("FTP credentials are not configured")

    return FTPIngestService(
        host=host,
        username=username,
        password=password,
        remote_dir=remote_dir,
        port=port,
    )
@router.post("/ftp/file")
def ingest_one_file(filename: str = Query(...)):
    try:
        service = get_ftp_service()
        return service.ingest_file(filename)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/ftp/pair")
def ingest_pair(prefix: str = Query(...)):
    try:
        service = get_ftp_service()
        return service.ingest_pair_by_prefix(prefix)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/ftp/latest-two")
def ingest_latest_two():
    try:
        service = get_ftp_service()
        return service.ingest_latest_two_txt_files()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))