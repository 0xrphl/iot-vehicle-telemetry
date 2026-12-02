#!/usr/bin/env python3
"""
build_powerbi_dashboard.py
--------------------------
1. Ensures the raw SD-card CSV (default: ../kart_session_0569.csv) has the exact
   40-column header row from main/sensors/sd_logger.h.
2. Cleans the CSV (normalizes -0.000 -> 0.000, computes elapsed_sec, abs_current_a,
   traction_power_w, cumulative_energy_wh, gps_valid, sht_temp_cal_c with -1.5 C
   calibration offset) into power_bi_dashboard/data/<stem>_clean.csv.
3. Generates a complete, editable Power BI Project (.pbip) with:
   - SemanticModel/definition.pbism + model.bim (Power Query M + 15 DAX measures)
   - Report/definition.pbir + report.json (3 dark-themed telemetry pages)
   - StaticResources/RegisteredResources/KartDarkTheme.json

Open Kart_Telemetry_Dashboard.pbip in Power BI Desktop and click File -> Save As -> .pbix
whenever you want a bundled single-file .pbix package.
"""

import csv
import json
import shutil
import sys
from pathlib import Path

HEADERS_40 = [
    "rtc_ts", "uptime_ms", "vbat_mv", "vbat_v", "solar_mv",
    "gyro_temp_c", "rtc_temp_c",
    "ax", "ay", "az", "gx", "gy", "gz", "roll", "pitch", "yaw", "peak_g", "vib_rms",
    "lat", "lon", "speed_kmh", "alt_m", "course_deg", "sats", "gps_fix",
    "sht_temp_c", "sht_hum_rh", "dew_point_c", "hdop", "sats_view",
    "ds18_ctrl_c", "ds18_motor_c",
    "ina_bus_v", "ina_current_a", "ina_power_w", "ina_energy_wh",
    "espnow_curr_a", "espnow_vel_kmh", "espnow_omega_rads", "espnow_theta_deg",
]

DERIVED_HEADERS = [
    "row_id", "elapsed_sec", "abs_current_a", "traction_power_w",
    "cumulative_energy_wh", "gps_valid", "sht_temp_cal_c",
]

SHT31_TEMP_OFFSET_C = -1.5


def normalize_num_str(val: str) -> str:
    s = val.strip()
    if s in ("-0", "-0.0", "-0.00", "-0.000", "-0.0000"):
        return s.lstrip("-")
    return s


def ensure_headers_and_clean(raw_csv_path: Path, clean_csv_path: Path) -> dict:
    with raw_csv_path.open("r", encoding="utf-8", errors="replace", newline="") as f:
        rows = [r for r in csv.reader(f) if r]

    if not rows:
        raise ValueError(f"Empty CSV: {raw_csv_path}")

    has_header = rows[0][0].strip() == "rtc_ts"
    data_rows = rows[1:] if has_header else rows

    # Validate 40-column rows
    valid_rows = [r for r in data_rows if len(r) == len(HEADERS_40)]

    # Write header back into raw_csv_path if missing
    if not has_header:
        with raw_csv_path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(HEADERS_40)
            writer.writerows(valid_rows)
        print(f"[CSV] Added 40-column header to {raw_csv_path} ({len(valid_rows)} rows)")
    else:
        print(f"[CSV] Header already present in {raw_csv_path} ({len(valid_rows)} rows)")

    idx = {name: i for i, name in enumerate(HEADERS_40)}
    clean_csv_path.parent.mkdir(parents=True, exist_ok=True)

    t0_ms = float(valid_rows[0][idx["uptime_ms"]])
    prev_ms = t0_ms
    cum_wh = 0.0
    neg_zero_fixed = 0

    with clean_csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(HEADERS_40 + DERIVED_HEADERS)

        for row_num, raw_row in enumerate(valid_rows, start=1):
            cleaned = []
            for v in raw_row:
                nv = normalize_num_str(v)
                if nv != v.strip():
                    neg_zero_fixed += 1
                cleaned.append(nv)

            up_ms = float(cleaned[idx["uptime_ms"]])
            elapsed_s = max(0.0, (up_ms - t0_ms) / 1000.0)
            dt_hr = max(0.0, (up_ms - prev_ms) / 3_600_000.0)
            prev_ms = up_ms

            bus_v = float(cleaned[idx["ina_bus_v"]])
            curr_a = abs(float(cleaned[idx["espnow_curr_a"]]))
            power_w = bus_v * curr_a
            if dt_hr < 0.05:  # guard against reboot/timestamp jumps
                cum_wh += power_w * dt_hr

            gps_valid = 1 if int(float(cleaned[idx["gps_fix"]])) >= 2 else 0
            sht_cal_c = float(cleaned[idx["sht_temp_c"]]) + SHT31_TEMP_OFFSET_C

            writer.writerow(
                cleaned + [
                    row_num,
                    f"{elapsed_s:.2f}",
                    f"{curr_a:.3f}",
                    f"{power_w:.2f}",
                    f"{cum_wh:.4f}",
                    gps_valid,
                    f"{sht_cal_c:.2f}",
                ]
            )

    stats = {
        "rows": len(valid_rows),
        "neg_zero_fixed": neg_zero_fixed,
        "duration_min": round((float(valid_rows[-1][idx["uptime_ms"]]) - t0_ms) / 60000.0, 2),
        "total_energy_wh": round(cum_wh, 3),
    }
    print(f"[CLEAN] Wrote {clean_csv_path} | {stats}")
    return stats


def build_semantic_model(clean_csv_path: Path) -> dict:
    """Builds Power BI Tabular Model (model.bim) wired to the local cleaned CSV."""
    csv_win_path = str(clean_csv_path.resolve()).replace("\\", "\\\\")

    int_cols = {"uptime_ms", "vbat_mv", "solar_mv", "sats", "gps_fix", "sats_view", "row_id", "gps_valid"}
    str_cols = {"rtc_ts"}
    all_cols = HEADERS_40 + DERIVED_HEADERS

    m_types = []
    bim_columns = []
    for col in all_cols:
        if col in str_cols:
            m_types.append(f'{{"{col}", type datetimezone}}')
            bim_columns.append({
                "name": col,
                "dataType": "dateTime",
                "sourceColumn": col,
                "formatString": "yyyy-MM-dd HH:mm:ss",
            })
        elif col in int_cols:
            m_types.append(f'{{"{col}", Int64.Type}}')
            bim_columns.append({
                "name": col,
                "dataType": "int64",
                "sourceColumn": col,
                "summarizeBy": "none" if col in ("row_id", "uptime_ms", "gps_fix", "gps_valid") else "average",
            })
        else:
            m_types.append(f'{{"{col}", type number}}')
            col_def = {
                "name": col,
                "dataType": "double",
                "sourceColumn": col,
                "summarizeBy": "average",
            }
            if col == "lat":
                col_def["dataCategory"] = "Latitude"
            elif col == "lon":
                col_def["dataCategory"] = "Longitude"
            bim_columns.append(col_def)

    m_expression = [
        "let",
        f'    Source = Csv.Document(File.Contents("{csv_win_path}"),[Delimiter=",", Columns={len(all_cols)}, Encoding=65001, QuoteStyle=QuoteStyle.None]),',
        '    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),',
        '    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{' + ", ".join(m_types) + "})",
        "in",
        '    #"Changed Type"',
    ]

    measures = [
        {"name": "Avg 48V Bus Voltage (V)", "expression": "AVERAGE(KartTelemetry[ina_bus_v])", "formatString": "0.00\" V\""},
        {"name": "Min 48V Bus Voltage (V)", "expression": "MIN(KartTelemetry[ina_bus_v])", "formatString": "0.00\" V\""},
        {"name": "Max 48V Bus Voltage (V)", "expression": "MAX(KartTelemetry[ina_bus_v])", "formatString": "0.00\" V\""},
        {"name": "Peak ESP-NOW Current (A)", "expression": "MAX(KartTelemetry[abs_current_a])", "formatString": "0.00\" A\""},
        {"name": "Avg ESP-NOW Current (A)", "expression": "AVERAGE(KartTelemetry[abs_current_a])", "formatString": "0.00\" A\""},
        {"name": "Peak Traction Power (W)", "expression": "MAX(KartTelemetry[traction_power_w])", "formatString": "#,0.0\" W\""},
        {"name": "Avg Traction Power (W)", "expression": "AVERAGE(KartTelemetry[traction_power_w])", "formatString": "#,0.0\" W\""},
        {"name": "Total Energy Used (Wh)", "expression": "MAX(KartTelemetry[cumulative_energy_wh])", "formatString": "0.00\" Wh\""},
        {"name": "Max Wheel Speed (km/h)", "expression": "MAX(KartTelemetry[espnow_vel_kmh])", "formatString": "0.00\" km/h\""},
        {"name": "Max GNSS Speed (km/h)", "expression": "MAX(KartTelemetry[speed_kmh])", "formatString": "0.0\" km/h\""},
        {"name": "Max Angular Vel ThetaDot (rad/s)", "expression": "MAX(KartTelemetry[espnow_omega_rads])", "formatString": "0.00\" rad/s\""},
        {"name": "Peak Controller Temp (C)", "expression": "MAX(KartTelemetry[ds18_ctrl_c])", "formatString": "0.0\" °C\""},
        {"name": "Avg Ambient Temp Cal (C)", "expression": "AVERAGE(KartTelemetry[sht_temp_cal_c])", "formatString": "0.00\" °C\""},
        {"name": "Avg Humidity (%RH)", "expression": "AVERAGE(KartTelemetry[sht_hum_rh])", "formatString": "0.0\" %\""},
        {"name": "Peak G-Force (G)", "expression": "MAX(KartTelemetry[peak_g])", "formatString": "0.00\" G\""},
        {"name": "Valid GPS Fix (%)", "expression": "DIVIDE(SUM(KartTelemetry[gps_valid]), COUNTROWS(KartTelemetry), 0)", "formatString": "0.0%"},
        {"name": "Session Duration (min)", "expression": "DIVIDE(MAX(KartTelemetry[elapsed_sec]), 60, 0)", "formatString": "0.0\" min\""},
    ]

    return {
        "name": "Kart_Telemetry_SemanticModel",
        "compatibilityLevel": 1567,
        "model": {
            "culture": "en-US",
            "defaultPowerBIDataSourceVersion": "powerBI_V3",
            "tables": [
                {
                    "name": "KartTelemetry",
                    "columns": bim_columns,
                    "measures": measures,
                    "partitions": [
                        {
                            "name": "KartTelemetry_CSV",
                            "mode": "import",
                            "source": {
                                "type": "m",
                                "expression": m_expression,
                            },
                        }
                    ],
                }
            ],
        },
    }


def _image_visual(name: str, resource_name: str, x: int, y: int, w: int, h: int, z: int, bg_hex: str = "#ffffff") -> dict:
    cfg = {
        "name": name,
        "layouts": [{"id": 0, "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": z}}],
        "singleVisual": {
            "visualType": "image",
            "drillFilterOtherVisuals": True,
            "objects": {
                "general": [{
                    "properties": {
                        "imageUrl": {
                            "expr": {
                                "ResourcePackageItem": {
                                    "PackageName": "RegisteredResources",
                                    "PackageType": 1,
                                    "ItemName": resource_name,
                                }
                            }
                        }
                    }
                }],
                "imageScaling": [{"properties": {"imageScalingType": {"expr": {"Literal": {"Value": "'Fit'"}}}}}],
            },
            "vcObjects": {
                "background": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "color": {"solid": {"color": {"expr": {"Literal": {"Value": f"'{bg_hex}'"}}}}}}}],
                "border": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "color": {"solid": {"color": {"expr": {"Literal": {"Value": "'#38bdf8'"}}}}}, "radius": {"expr": {"Literal": {"Value": "8D"}}}}}],
            },
        },
    }
    return {"x": x, "y": y, "z": z, "width": w, "height": h, "config": json.dumps(cfg), "filters": "[]"}


def _textbox_visual(name: str, title_text: str, subtitle_text: str, x: int, y: int, w: int, h: int, z: int) -> dict:
    cfg = {
        "name": name,
        "layouts": [{"id": 0, "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": z}}],
        "singleVisual": {
            "visualType": "textbox",
            "objects": {
                "general": [{
                    "properties": {
                        "paragraphs": [
                            {"textRuns": [{"value": title_text, "textStyle": {"fontWeight": "bold", "fontSize": "14pt", "color": "#ffffff"}}]},
                            {"textRuns": [{"value": subtitle_text, "textStyle": {"fontSize": "9.5pt", "color": "#e2e8f0"}}]},
                        ]
                    }
                }]
            },
            "vcObjects": {
                "background": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "color": {"solid": {"color": {"expr": {"Literal": {"Value": "'#0f172a'"}}}}}}}],
                "border": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "color": {"solid": {"color": {"expr": {"Literal": {"Value": "'#38bdf8'"}}}}}, "radius": {"expr": {"Literal": {"Value": "8D"}}}}}],
            },
        },
    }
    return {"x": x, "y": y, "z": z, "width": w, "height": h, "config": json.dumps(cfg), "filters": "[]"}


def _page_header(page_tag: str, page_subtitle: str) -> list:
    return [
        _image_visual(f"{page_tag}_logo_utp", "logo_utp.png", 16, 10, 134, 56, 100, "#0f172a"),
        _textbox_visual(
            f"{page_tag}_banner",
            "UTP × COLOMBIA RACING TEAM (CRT) — ELECTRIC DELTA-KART TELEMETRY",
            page_subtitle,
            160, 10, 960, 56, 200,
        ),
        _image_visual(f"{page_tag}_logo_crt", "logo_crt.png", 1130, 10, 134, 56, 300, "#0f172a"),
    ]


def _card_visual(name: str, title: str, measure: str, x: int, y: int, w: int, h: int, z: int) -> dict:
    cfg = {
        "name": name,
        "layouts": [{"id": 0, "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": z}}],
        "singleVisual": {
            "visualType": "card",
            "projections": {"Values": [{"queryRef": f"KartTelemetry.{measure}"}]},
            "prototypeQuery": {
                "Version": 2,
                "From": [{"Name": "k", "Entity": "KartTelemetry", "Type": 0}],
                "Select": [{"Measure": {"Expression": {"SourceRef": {"Source": "k"}}, "Property": measure}, "Name": f"KartTelemetry.{measure}"}],
            },
            "objects": {
                "labels": [{"properties": {"color": {"solid": {"color": {"expr": {"Literal": {"Value": "'#ffffff'"}}}}}, "fontSize": {"expr": {"Literal": {"Value": "20D"}}}}}],
                "categoryLabels": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "color": {"solid": {"color": {"expr": {"Literal": {"Value": "'#e2e8f0'"}}}}}}}],
            },
            "vcObjects": {
                "title": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "text": {"expr": {"Literal": {"Value": f"'{title}'"}}}, "fontColor": {"solid": {"color": {"expr": {"Literal": {"Value": "'#ffffff'"}}}}}}}],
                "background": [{"properties": {"color": {"solid": {"color": {"expr": {"Literal": {"Value": "'#1e293b'"}}}}}}}],
                "border": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "color": {"solid": {"color": {"expr": {"Literal": {"Value": "'#38bdf8'"}}}}}, "radius": {"expr": {"Literal": {"Value": "8D"}}}}}],
            },
        },
    }
    return {"x": x, "y": y, "z": z, "width": w, "height": h, "config": json.dumps(cfg), "filters": "[]"}


def _line_visual(name: str, title: str, x_col: str, y_cols: list, x: int, y: int, w: int, h: int, z: int, vtype: str = "lineChart") -> dict:
    selects = [{"Column": {"Expression": {"SourceRef": {"Source": "k"}}, "Property": x_col}, "Name": f"KartTelemetry.{x_col}"}]
    y_proj = []
    for col in y_cols:
        selects.append({"Aggregation": {"Expression": {"Column": {"Expression": {"SourceRef": {"Source": "k"}}, "Property": col}}, "Function": 1}, "Name": f"Avg(KartTelemetry.{col})"})
        y_proj.append({"queryRef": f"Avg(KartTelemetry.{col})"})
    cfg = {
        "name": name,
        "layouts": [{"id": 0, "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": z}}],
        "singleVisual": {
            "visualType": vtype,
            "projections": {"Category": [{"queryRef": f"KartTelemetry.{x_col}"}], "Y": y_proj},
            "prototypeQuery": {
                "Version": 2,
                "From": [{"Name": "k", "Entity": "KartTelemetry", "Type": 0}],
                "Select": selects,
            },
            "objects": {
                "categoryAxis": [{"properties": {"labelColor": {"solid": {"color": {"expr": {"Literal": {"Value": "'#f8fafc'"}}}}}, "titleColor": {"solid": {"color": {"expr": {"Literal": {"Value": "'#ffffff'"}}}}}}}],
                "valueAxis": [{"properties": {"labelColor": {"solid": {"color": {"expr": {"Literal": {"Value": "'#f8fafc'"}}}}}, "titleColor": {"solid": {"color": {"expr": {"Literal": {"Value": "'#ffffff'"}}}}}}}],
                "legend": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "labelColor": {"solid": {"color": {"expr": {"Literal": {"Value": "'#ffffff'"}}}}}}}],
            },
            "vcObjects": {
                "title": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "text": {"expr": {"Literal": {"Value": f"'{title}'"}}}, "fontColor": {"solid": {"color": {"expr": {"Literal": {"Value": "'#ffffff'"}}}}}}}],
                "background": [{"properties": {"color": {"solid": {"color": {"expr": {"Literal": {"Value": "'#0f172a'"}}}}}}}],
                "border": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "color": {"solid": {"color": {"expr": {"Literal": {"Value": "'#334155'"}}}}}, "radius": {"expr": {"Literal": {"Value": "8D"}}}}}],
            },
        },
    }
    return {"x": x, "y": y, "z": z, "width": w, "height": h, "config": json.dumps(cfg), "filters": "[]"}


def _scatter_visual(name: str, title: str, x_col: str, y_col: str, x: int, y: int, w: int, h: int, z: int) -> dict:
    cfg = {
        "name": name,
        "layouts": [{"id": 0, "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": z}}],
        "singleVisual": {
            "visualType": "scatterChart",
            "projections": {
                "Details": [{"queryRef": "KartTelemetry.row_id"}],
                "X": [{"queryRef": f"Avg(KartTelemetry.{x_col})"}],
                "Y": [{"queryRef": f"Avg(KartTelemetry.{y_col})"}],
            },
            "prototypeQuery": {
                "Version": 2,
                "From": [{"Name": "k", "Entity": "KartTelemetry", "Type": 0}],
                "Select": [
                    {"Column": {"Expression": {"SourceRef": {"Source": "k"}}, "Property": "row_id"}, "Name": "KartTelemetry.row_id"},
                    {"Aggregation": {"Expression": {"Column": {"Expression": {"SourceRef": {"Source": "k"}}, "Property": x_col}}, "Function": 1}, "Name": f"Avg(KartTelemetry.{x_col})"},
                    {"Aggregation": {"Expression": {"Column": {"Expression": {"SourceRef": {"Source": "k"}}, "Property": y_col}}, "Function": 1}, "Name": f"Avg(KartTelemetry.{y_col})"},
                ],
            },
            "vcObjects": {
                "title": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "text": {"expr": {"Literal": {"Value": f"'{title}'"}}}, "fontColor": {"solid": {"color": {"expr": {"Literal": {"Value": "'#ffffff'"}}}}}}}],
                "background": [{"properties": {"color": {"solid": {"color": {"expr": {"Literal": {"Value": "'#0f172a'"}}}}}}}],
                "border": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "color": {"solid": {"color": {"expr": {"Literal": {"Value": "'#334155'"}}}}}, "radius": {"expr": {"Literal": {"Value": "8D"}}}}}],
            },
        },
    }
    return {"x": x, "y": y, "z": z, "width": w, "height": h, "config": json.dumps(cfg), "filters": "[]"}


def _table_visual(name: str, title: str, cols: list, x: int, y: int, w: int, h: int, z: int) -> dict:
    proj = [{"queryRef": f"KartTelemetry.{c}"} for c in cols]
    selects = [{"Column": {"Expression": {"SourceRef": {"Source": "k"}}, "Property": c}, "Name": f"KartTelemetry.{c}"} for c in cols]
    cfg = {
        "name": name,
        "layouts": [{"id": 0, "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": z}}],
        "singleVisual": {
            "visualType": "tableEx",
            "projections": {"Values": proj},
            "prototypeQuery": {
                "Version": 2,
                "From": [{"Name": "k", "Entity": "KartTelemetry", "Type": 0}],
                "Select": selects,
            },
            "vcObjects": {
                "title": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "text": {"expr": {"Literal": {"Value": f"'{title}'"}}}, "fontColor": {"solid": {"color": {"expr": {"Literal": {"Value": "'#ffffff'"}}}}}}}],
                "background": [{"properties": {"color": {"solid": {"color": {"expr": {"Literal": {"Value": "'#0f172a'"}}}}}}}],
                "border": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "color": {"solid": {"color": {"expr": {"Literal": {"Value": "'#334155'"}}}}}, "radius": {"expr": {"Literal": {"Value": "8D"}}}}}],
            },
        },
    }
    return {"x": x, "y": y, "z": z, "width": w, "height": h, "config": json.dumps(cfg), "filters": "[]"}


def _map_visual(name: str, title: str, x: int, y: int, w: int, h: int, z: int) -> dict:
    cfg = {
        "name": name,
        "layouts": [{"id": 0, "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": z}}],
        "singleVisual": {
            "visualType": "map",
            "projections": {
                "Y": [{"queryRef": "KartTelemetry.lat"}],
                "X": [{"queryRef": "KartTelemetry.lon"}],
                "Size": [{"queryRef": "Avg(KartTelemetry.espnow_vel_kmh)"}],
            },
            "prototypeQuery": {
                "Version": 2,
                "From": [{"Name": "k", "Entity": "KartTelemetry", "Type": 0}],
                "Select": [
                    {"Column": {"Expression": {"SourceRef": {"Source": "k"}}, "Property": "lat"}, "Name": "KartTelemetry.lat"},
                    {"Column": {"Expression": {"SourceRef": {"Source": "k"}}, "Property": "lon"}, "Name": "KartTelemetry.lon"},
                    {"Aggregation": {"Expression": {"Column": {"Expression": {"SourceRef": {"Source": "k"}}, "Property": "espnow_vel_kmh"}}, "Function": 1}, "Name": "Avg(KartTelemetry.espnow_vel_kmh)"},
                ],
            },
            "vcObjects": {
                "title": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "text": {"expr": {"Literal": {"Value": f"'{title}'"}}}}}],
                "background": [{"properties": {"color": {"solid": {"color": {"expr": {"Literal": {"Value": "'#0f172a'"}}}}}}}],
            },
        },
    }
    return {"x": x, "y": y, "z": z, "width": w, "height": h, "config": json.dumps(cfg), "filters": "[]"}


def build_report_json() -> dict:
    p1 = _page_header("p1", "Page 1: 48V DC Traction Powertrain (INA228), Remote ESP-NOW Current (ACS758) & Energy KPIs") + [
        _card_visual("kpi_vbus", "Avg 48V Bus (V)", "Avg 48V Bus Voltage (V)", 16, 76, 196, 86, 1000),
        _card_visual("kpi_vmin", "Min Voltage Sag", "Min 48V Bus Voltage (V)", 224, 76, 196, 86, 1500),
        _card_visual("kpi_curr", "Peak ESP-NOW Amps", "Peak ESP-NOW Current (A)", 432, 76, 196, 86, 2000),
        _card_visual("kpi_pwr", "Peak Power (W)", "Peak Traction Power (W)", 640, 76, 196, 86, 3000),
        _card_visual("kpi_wh", "Total Energy (Wh)", "Total Energy Used (Wh)", 848, 76, 196, 86, 4000),
        _card_visual("kpi_dur", "Duration (min)", "Session Duration (min)", 1056, 76, 208, 86, 5000),
        _line_visual("ch_vbus", "48V DC Traction Bus Voltage (INA228) vs Time", "elapsed_sec", ["ina_bus_v"], 16, 174, 616, 256, 6000),
        _line_visual("ch_curr", "Remote ESP-NOW Current (A) & Traction Power (W)", "elapsed_sec", ["abs_current_a", "traction_power_w"], 648, 174, 616, 256, 7000),
        _line_visual("ch_energy", "Cumulative Traction Energy (Wh) & 18650 VBAT (V)", "elapsed_sec", ["cumulative_energy_wh", "vbat_v"], 16, 442, 616, 264, 8000, "areaChart"),
        _scatter_visual("sc_pwr_spd", "Traction Power (W) vs Wheel Speed (km/h)", "espnow_vel_kmh", "traction_power_w", 648, 442, 616, 264, 9000),
    ]
    p2 = _page_header("p2", "Page 2: Remote ESP-NOW Wheel Speed (Node 2 B8:BB:11:58:B6:48), Theta-Dot & UTP GNSS Track") + [
        _card_visual("kpi_wspd", "Max Wheel Speed (Node 2)", "Max Wheel Speed (km/h)", 16, 76, 300, 86, 1000),
        _card_visual("kpi_gspd", "Max GNSS Speed", "Max GNSS Speed (km/h)", 332, 76, 300, 86, 2000),
        _card_visual("kpi_omega", "Max Angular Vel Theta-Dot", "Max Angular Vel ThetaDot (rad/s)", 648, 76, 300, 86, 3000),
        _card_visual("kpi_gps", "Valid 3D GPS Fix %", "Valid GPS Fix (%)", 964, 76, 300, 86, 4000),
        _line_visual("ch_spd", "Wheel Speed (Node 2) vs Multi-GNSS Speed (km/h)", "elapsed_sec", ["espnow_vel_kmh", "speed_kmh"], 16, 174, 616, 170, 5000),
        _line_visual("ch_omega", "Angular Velocity Theta-Dot (rad/s) & Theta (deg)", "elapsed_sec", ["espnow_omega_rads", "espnow_theta_deg"], 16, 356, 616, 170, 6000),
        _line_visual("ch_sats", "Multi-GNSS Satellites Locked vs HDOP Precision", "elapsed_sec", ["sats", "hdop"], 16, 538, 616, 168, 6500),
        _map_visual("map_track", "Electric Delta-Kart Live GNSS Track — UTP Pereira", 648, 174, 616, 532, 7000),
    ]
    p3 = _page_header("p3", "Page 3: Thermal Profile (DS18B20 + SHT31 -1.5C Calibrated + RTC) & BMI160 IMU Dynamics") + [
        _card_visual("kpi_ctrl_t", "Peak Controller Temp (DS18B20)", "Peak Controller Temp (C)", 16, 76, 300, 86, 1000),
        _card_visual("kpi_sht_t", "Avg Ambient Temp (SHT31 -1.5C)", "Avg Ambient Temp Cal (C)", 332, 76, 300, 86, 2000),
        _card_visual("kpi_rh", "Avg Relative Humidity (%RH)", "Avg Humidity (%RH)", 648, 76, 300, 86, 3000),
        _card_visual("kpi_g", "Peak G-Force (BMI160)", "Peak G-Force (G)", 964, 76, 300, 86, 4000),
        _line_visual("ch_therm", "Thermal Curve: DS18B20 vs SHT31 (-1.5C), RTC & Gyro (C)", "elapsed_sec", ["ds18_ctrl_c", "sht_temp_cal_c", "rtc_temp_c", "gyro_temp_c"], 16, 174, 616, 256, 5000),
        _line_visual("ch_hum", "SHT31 Relative Humidity (%RH) & Dew Point (C)", "elapsed_sec", ["sht_hum_rh", "dew_point_c"], 648, 174, 616, 256, 5500),
        _line_visual("ch_imu", "BMI160 Chassis Attitude: Roll & Pitch (deg)", "elapsed_sec", ["roll", "pitch"], 16, 442, 616, 264, 6000),
        _line_visual("ch_g", "Chassis Dynamics: Peak G-Force & Vibration RMS (g)", "elapsed_sec", ["peak_g", "vib_rms"], 648, 442, 616, 264, 6500),
    ]
    p4 = _page_header("p4", "Page 4: Full Cleaned Telemetry Log Table & Sensor Diagnostics (4,485 Samples @ ~5 Hz)") + [
        _table_visual(
            "tbl_all", "Cleaned SD-Card Telemetry Samples (All Key Subsystems)",
            ["rtc_ts", "elapsed_sec", "ina_bus_v", "abs_current_a", "traction_power_w", "cumulative_energy_wh", "espnow_vel_kmh", "espnow_omega_rads", "ds18_ctrl_c", "sht_temp_cal_c", "sht_hum_rh", "sats", "gps_fix"],
            16, 78, 1248, 628, 1000,
        ),
    ]
    return {
        "config": json.dumps({
            "version": "5.55",
            "themeCollection": {
                "baseTheme": {"name": "CY24SU06", "version": "5.55", "type": 2},
                "customTheme": {"name": "KartDarkTheme.json", "version": "5.55", "type": 1},
            },
            "activeSectionIndex": 0,
        }),
        "layoutOptimization": 0,
        "resourcePackages": [{
            "resourcePackage": {
                "disabled": False,
                "items": [
                    {"name": "KartDarkTheme.json", "path": "KartDarkTheme.json", "type": 201},
                    {"name": "logo_utp.png", "path": "logo_utp.png", "type": 100},
                    {"name": "logo_crt.png", "path": "logo_crt.png", "type": 100},
                ],
                "name": "RegisteredResources",
                "type": 1,
            }
        }],
        "sections": [
            {"displayName": "1. Powertrain & KPIs", "displayOption": 1, "height": 720, "width": 1280, "name": "PowertrainPage", "ordinal": 0, "visualContainers": p1},
            {"displayName": "2. Speed, Theta-Dot & GPS", "displayOption": 1, "height": 720, "width": 1280, "name": "SpeedGpsPage", "ordinal": 1, "visualContainers": p2},
            {"displayName": "3. Thermal & IMU", "displayOption": 1, "height": 720, "width": 1280, "name": "ThermalImuPage", "ordinal": 2, "visualContainers": p3},
            {"displayName": "4. Telemetry Table", "displayOption": 1, "height": 720, "width": 1280, "name": "TelemetryTablePage", "ordinal": 3, "visualContainers": p4},
        ],
    }


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def build_dark_theme() -> dict:
    white = {"solid": {"color": "#ffffff"}}
    soft_white = {"solid": {"color": "#f8fafc"}}
    dark_card = {"solid": {"color": "#0f172a"}}
    return {
        "name": "KartDarkTheme",
        "dataColors": ["#38bdf8", "#f59e0b", "#10b981", "#ec4899", "#a855f7", "#ef4444", "#06b6d4", "#eab308"],
        "background": "#0b1120",
        "foreground": "#ffffff",
        "tableAccent": "#38bdf8",
        "textClasses": {
            "callout": {"fontSize": 22, "fontFace": "Segoe UI Semibold", "color": "#ffffff"},
            "title": {"fontSize": 12, "fontFace": "Segoe UI Bold", "color": "#ffffff"},
            "header": {"fontSize": 11, "fontFace": "Segoe UI Semibold", "color": "#ffffff"},
            "label": {"fontSize": 10, "fontFace": "Segoe UI", "color": "#f8fafc"},
        },
        "visualStyles": {
            "*": {
                "*": {
                    "background": [{"color": dark_card, "transparency": 0}],
                    "title": [{"show": True, "fontColor": white}],
                    "categoryAxis": [{"labelColor": soft_white, "titleColor": white}],
                    "valueAxis": [{"labelColor": soft_white, "titleColor": white}],
                    "legend": [{"show": True, "labelColor": white, "titleColor": white}],
                    "labels": [{"color": white}],
                }
            },
            "page": {"*": {"background": [{"color": {"solid": {"color": "#0b1120"}}, "transparency": 0}]}},
            "card": {"*": {"labels": [{"color": white}], "categoryLabels": [{"color": soft_white}]}},
            "tableEx": {
                "*": {
                    "columnHeaders": [{"fontColor": white, "backColor": {"solid": {"color": "#1e293b"}}}],
                    "values": [{"fontColorPrimary": soft_white, "backColorPrimary": dark_card, "fontColorSecondary": soft_white, "backColorSecondary": {"solid": {"color": "#111827"}}}],
                    "total": [{"fontColor": white, "backColor": {"solid": {"color": "#1e293b"}}}],
                }
            },
        },
    }


def main() -> None:
    pbi_dir = Path(__file__).resolve().parent
    repo_root = pbi_dir.parent
    raw_csv = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else (repo_root / "data" / "kart_session_0569.csv")
    clean_csv = pbi_dir / "data" / f"{raw_csv.stem}_clean.csv"

    ensure_headers_and_clean(raw_csv, clean_csv)

    pbip_name = "Kart_Telemetry_Dashboard"
    model_dir = pbi_dir / f"{pbip_name}.SemanticModel"
    report_dir = pbi_dir / f"{pbip_name}.Report"
    res_dir = report_dir / "StaticResources" / "RegisteredResources"
    res_dir.mkdir(parents=True, exist_ok=True)

    for logo in ("logo_utp.png", "logo_crt.png"):
        src_logo = pbi_dir / "assets" / logo
        if src_logo.exists():
            shutil.copy2(src_logo, res_dir / logo)

    write_json(pbi_dir / f"{pbip_name}.pbip", {
        "version": "1.0",
        "artifacts": [{"report": {"path": f"{pbip_name}.Report"}}],
        "settings": {"enableAutoRecovery": True},
    })
    write_json(model_dir / "definition.pbism", {"version": "1.0", "settings": {}})
    write_json(model_dir / "model.bim", build_semantic_model(clean_csv))
    write_json(report_dir / "definition.pbir", {
        "version": "1.0",
        "datasetReference": {"byPath": {"path": f"../{pbip_name}.SemanticModel"}, "byConnection": None},
    })
    write_json(res_dir / "KartDarkTheme.json", build_dark_theme())
    write_json(report_dir / "report.json", build_report_json())
    print(f"[PBIP] Generated 4-page dark/white-font Power BI Project with UTP+CRT logos at: {pbi_dir / (pbip_name + '.pbip')}")


if __name__ == "__main__":
    main()

