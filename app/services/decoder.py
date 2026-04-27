from __future__ import annotations

from typing import Any

from synop2bufr import parse_synop


def _to_float(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _to_int(value: Any) -> int | None:
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _k_to_c(value: Any) -> float | None:
    num = _to_float(value)
    if num is None:
        return None
    return round(num - 273.15, 2)


def decode_synop(raw_synop: str, year: int, month: int) -> dict[str, Any]:
    message = raw_synop.strip().rstrip("=")
    parsed = parse_synop(message, year, month)

    if isinstance(parsed, tuple):
        decoded = parsed[0]
    elif isinstance(parsed, list) and parsed and isinstance(parsed[0], dict):
        decoded = parsed[0]
    elif isinstance(parsed, dict):
        decoded = parsed
    else:
        raise ValueError(f"Unexpected parse_synop result: {type(parsed)}")

    return {
        "station_code": decoded.get("station_id"),
        "observation_day": _to_int(decoded.get("day")),
        "observation_hour": _to_int(decoded.get("hour")),
        "air_temperature": _k_to_c(decoded.get("air_temperature")),
        "dewpoint_temperature": _k_to_c(decoded.get("dewpoint_temperature")),
        "relative_humidity": _to_float(decoded.get("relative_humidity")),
        "station_pressure": _to_float(decoded.get("station_pressure")),
        "sea_level_pressure": _to_float(decoded.get("sea_level_pressure")),
        "wind_direction": _to_float(decoded.get("wind_direction")),
        "wind_speed": _to_float(decoded.get("wind_speed")),
        "visibility": _to_float(decoded.get("visibility")),
        "lowest_cloud_base": _to_float(decoded.get("lowest_cloud_base")),
        "present_weather": _to_int(decoded.get("present_weather")),
        "maximum_temperature": _k_to_c(decoded.get("maximum_temperature")),
        "minimum_temperature": _k_to_c(decoded.get("minimum_temperature")),
        "cloud_cover": _to_float(decoded.get("cloud_cover")),
        "snow_depth": _to_float(decoded.get("snow_depth")),
        "precipitation_24h": _to_float(decoded.get("precipitation_24h")),
        "decoded_json": decoded,
    }