from __future__ import annotations

from io import BytesIO
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt
from docx.oxml import OxmlElement
from docx.oxml.ns import qn


PRINT_STATIONS = [
    "Бишкек",
    "Жаны-Жер",
    "Кара-Балта",
    "Токмок",
    "Иссык-Ата",
    "Жэж AWS",
    "Шабдан AWS",
    "Байтик",
    "Ала-Арча",
    "Суусамыр",
    "Тео-Ашуу",

    "Кызыл-Адыр",
    "Талас",
    "Бакай-Ата AWS",

    "Баткен",
    "Исфана",
    "Кулунду AWS",
    "Марказ AWS",
    "Исфам-С АМС",
    "Чек AWS",
    "Ак-Турпак AWS",

    "Ош",
    "Ош Жетиген",
    "Кара-Суу",
    "Ноокат",
    "Тоо-Моюн (Араван)",
    "Узген",
    "Гульча",
    "Кызыл-жар",
    "Сары-Таш",

    "Джалал-Абад",
    "Ала-Бука AWS",
    "Сары-Челек",
    "Ак-Терек",
    "Пача-Ата",
    "Токтогул",
    "Ит-Агар",
    "Чаткал",
    "Чапчыма",

    "Балыкчы",
    "Балбай AWS",
    "Каракол",
    "Кызыл-Суу",
    "Чолпон-Ата",
    "Чон-Ашуу",
    "Тянь-Шань",

    "Ат-Баши AWS",
    "Нарын",
    "Чаек",
    "Баетово AWS",
    "Кочкор (AWS)",
    "Долон (Microstep)",
    "Кара-Кужур",
]

# Чтобы значения из БД попадали в нужные строки бланка
STATION_ALIASES = {
    "Ысык-Ата": "Иссык-Ата",
    "Кызыл-Жар": "Кызыл-жар",
    "Джалал-Абад": "Джалал-Абад",
    "Долон": "Долон (Microstep)",
}


def normalize_station_name(name: str | None) -> str:
    if not name:
        return ""
    return STATION_ALIASES.get(name, name)


def blank(v) -> str:
    if v is None:
        return ""
    return str(v)


def fmt_temp(v) -> str:
    if v is None:
        return ""
    return f"{v:.1f}"


def fmt_humidity(v) -> str:
    if v is None:
        return ""
    return str(round(v))


def fmt_pressure(v) -> str:
    if v is None:
        return ""
    return f"{v / 100:.2f}"


def fmt_wind(direction, speed) -> str:
    if direction is None and speed is None:
        return ""
    if direction is None:
        return f"{speed}"
    if speed is None:
        return f"{direction}"
    return f"{direction}/{speed}"


def set_cell_text(cell, text: str, bold: bool = False, size: int = 8, align="center"):
    cell.text = ""
    p = cell.paragraphs[0]
    if align == "center":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif align == "left":
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    else:
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT

    run = p.add_run(text)
    run.bold = bold
    run.font.name = "Arial"
    run.font.size = Pt(size)

    rpr = run._element.get_or_add_rPr()
    rfonts = OxmlElement("w:rFonts")
    rfonts.set(qn("w:ascii"), "Arial")
    rfonts.set(qn("w:hAnsi"), "Arial")
    rfonts.set(qn("w:cs"), "Arial")
    rpr.append(rfonts)

    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def build_word_document(selected_datetime: str, rows: list[dict]) -> BytesIO:
    doc = Document()

    section = doc.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(1.0)
    section.bottom_margin = Cm(1.0)
    section.left_margin = Cm(0.8)
    section.right_margin = Cm(0.8)

    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run(f"Фактическая погода за срок {selected_datetime}")
    run.bold = True
    run.font.name = "Arial"
    run.font.size = Pt(11)

    # Собираем данные по станции
    data_by_station: dict[str, dict] = {}
    for row in rows:
        station_name = normalize_station_name(row.get("station_name"))
        if station_name:
            data_by_station[station_name] = row

    headers = [
        "Станция",
        "Тср.",
        "Tmin",
        "Осад",
        "Снег",
        "Бар.\nтнд",
        "Ветер",
        "МДВ",
        "Погода",
        "Бал-\nлы",
        "Ниж.\nгрц",
        "Влажн.",
    ]

    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"

    widths = [
        4.0,   # station
        1.0,   # t avg
        1.0,   # t min
        1.0,   # precip
        1.0,   # snow
        1.2,   # pressure
        1.3,   # wind
        1.1,   # visibility
        2.0,   # weather
        1.0,   # cloud points
        1.2,   # cloud base
        1.2,   # humidity
    ]

    for i, head in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.width = Cm(widths[i])
        set_cell_text(cell, head, bold=True, size=8)

    for station in PRINT_STATIONS:
        row_data = data_by_station.get(station, {})

        tr = table.add_row().cells

        values = [
            station,
            fmt_temp(row_data.get("air_temperature")),
            fmt_temp(row_data.get("minimum_temperature")),
            fmt_temp(row_data.get("precipitation_24h")),
            fmt_temp(row_data.get("snow_depth")),
            fmt_pressure(row_data.get("station_pressure") if row_data.get("station_pressure") is not None else row_data.get("sea_level_pressure")),
            fmt_wind(row_data.get("wind_direction"), row_data.get("wind_speed")),
            blank(row_data.get("visibility")),
            blank(row_data.get("present_weather")),
            blank(row_data.get("cloud_cover")),
            blank(row_data.get("lowest_cloud_base")),
            fmt_humidity(row_data.get("relative_humidity")),
        ]

        for i, value in enumerate(values):
            set_cell_text(tr[i], value, size=8, align="left" if i == 0 else "center")

    output = BytesIO()
    doc.save(output)
    output.seek(0)
    return output