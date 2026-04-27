from __future__ import annotations

import re
from typing import Any


HEADER_PREFIXES = ("SI", "SM", "SP", "US", "UE", "UW")
SECTION_MARKERS = {"333", "444", "555"}


def normalize_text(file_text: str) -> list[str]:
    return [line.strip() for line in file_text.splitlines() if line.strip()]


def is_service_header(line: str) -> bool:
    if not line:
        return False
    return line.startswith(HEADER_PREFIXES)


def is_aaxx_header(line: str) -> bool:
    return line.startswith("AAXX")


def is_station_line(line: str) -> bool:
    parts = line.split()
    if not parts:
        return False
    return bool(re.fullmatch(r"\d{5}", parts[0]))


def is_section_line(line: str) -> bool:
    parts = line.split()
    if not parts:
        return False
    return parts[0] in SECTION_MARKERS


def extract_aaxx_info(lines: list[str]) -> str | None:
    for line in lines:
        if is_aaxx_header(line):
            return line
    return None


def extract_synop_messages(file_text: str) -> list[str]:
    lines = normalize_text(file_text)
    current_aaxx = extract_aaxx_info(lines)

    messages: list[str] = []
    current_parts: list[str] = []

    for line in lines:
        if is_service_header(line):
            continue

        if is_aaxx_header(line):
            current_aaxx = line
            continue

        if is_station_line(line):
            if current_parts:
                msg = " ".join(current_parts).rstrip("=") + "="
                if len(msg.split()) > 3:
                    messages.append(msg)

            current_parts = []
            if current_aaxx:
                current_parts.append(current_aaxx)
            current_parts.append(line)
            continue

        if is_section_line(line):
            if current_parts:
                current_parts.append(line)
            continue

        if current_parts:
            current_parts.append(line)

    if current_parts:
        msg = " ".join(current_parts).rstrip("=") + "="
        if len(msg.split()) > 3:
            messages.append(msg)

    return messages


def extract_file_datetime_info(file_text: str) -> dict[str, Any]:
    lines = normalize_text(file_text)
    aaxx = extract_aaxx_info(lines)

    if not aaxx:
        return {
            "raw_aaxx": None,
            "day": None,
            "hour": None,
            "wind_indicator": None,
        }

    parts = aaxx.split()
    if len(parts) < 2:
        return {
            "raw_aaxx": aaxx,
            "day": None,
            "hour": None,
            "wind_indicator": None,
        }

    code = parts[1]
    if len(code) >= 5 and code.isdigit():
        return {
            "raw_aaxx": aaxx,
            "day": int(code[:2]),
            "hour": int(code[2:4]),
            "wind_indicator": int(code[4]),
        }

    return {
        "raw_aaxx": aaxx,
        "day": None,
        "hour": None,
        "wind_indicator": None,
    }