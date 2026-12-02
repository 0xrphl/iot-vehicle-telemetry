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
            "vcObjects": {
                "title": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "text": {"expr": {"Literal": {"Value": f"'{title}'"}}}}}],
                "background": [{"properties": {"color": {"solid": {"color": {"expr": {"Literal": {"Value": "'#1e293b'"}}}}}}}],
                "border": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "color": {"solid": {"color": {"expr": {"Literal": {"Value": "'#38bdf8'"}}}}}, "radius": {"expr": {"Literal": {"Value": "8D"}}}}}],
            },
        },
    }
    return {"x": x, "y": y, "z": z, "width": w, "height": h, "config": json.dumps(cfg), "filters": "[]"}


def _line_visual(name: str, title: str, x_col: str, y_cols: list, x: int, y: int, w: int, h: int, z: int) -> dict:
    selects = [{"Column": {"Expression": {"SourceRef": {"Source": "k"}}, "Property": x_col}, "Name": f"KartTelemetry.{x_col}"}]
    y_proj = []
    for col in y_cols:
        selects.append({"Aggregation": {"Expression": {"Column": {"Expression": {"SourceRef": {"Source": "k"}}, "Property": col}}, "Function": 1}, "Name": f"Avg(KartTelemetry.{col})"})
        y_proj.append({"queryRef": f"Avg(KartTelemetry.{col})"})
    cfg = {
        "name": name,
        "layouts": [{"id": 0, "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": z}}],
        "singleVisual": {
            "visualType": "lineChart",
            "projections": {"Category": [{"queryRef": f"KartTelemetry.{x_col}"}], "Y": y_proj},
            "prototypeQuery": {
                "Version": 2,
                "From": [{"Name": "k", "Entity": "KartTelemetry", "Type": 0}],
                "Select": selects,
            },
            "vcObjects": {
                "title": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "text": {"expr": {"Literal": {"Value": f"'{title}'"}}}}}],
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
    page1_visuals = [
        _card_visual("kpi_vbus", "Avg 48V Bus Voltage", "Avg 48V Bus Voltage (V)", 20, 20, 235, 110, 1000),
        _card_visual("kpi_curr", "Peak ESP-NOW Current", "Peak ESP-NOW Current (A)", 270, 20, 235, 110, 2000),
        _card_visual("kpi_pwr", "Peak Traction Power", "Peak Traction Power (W)", 520, 20, 235, 110, 3000),
        _card_visual("kpi_wh", "Total Energy Used", "Total Energy Used (Wh)", 770, 20, 235, 110, 4000),
        _card_visual("kpi_dur", "Session Duration", "Session Duration (min)", 1020, 20, 240, 110, 5000),
        _line_visual("ch_vbus", "48V DC Traction Bus Voltage (INA228) over Time", "elapsed_sec", ["ina_bus_v"], 20, 148, 610, 270, 6000),
        _line_visual("ch_curr", "Remote ESP-NOW Current (ACS758) & Power (W)", "elapsed_sec", ["abs_current_a", "traction_power_w"], 650, 148, 610, 270, 7000),
        _line_visual("ch_energy", "Cumulative Traction Energy (Wh) & 18650 VBAT (V)", "elapsed_sec", ["cumulative_energy_wh", "vbat_v"], 20, 434, 1240, 266, 8000),
    ]
    page2_visuals = [
        _card_visual("kpi_wspd", "Max Wheel Speed (ESP-NOW)", "Max Wheel Speed (km/h)", 20, 20, 300, 110, 1000),
        _card_visual("kpi_gspd", "Max GNSS Speed", "Max GNSS Speed (km/h)", 335, 20, 300, 110, 2000),
        _card_visual("kpi_omega", "Max Angular Vel (Theta-Dot)", "Max Angular Vel ThetaDot (rad/s)", 650, 20, 300, 110, 3000),
        _card_visual("kpi_gps", "Valid 3D GPS Fix %", "Valid GPS Fix (%)", 965, 20, 295, 110, 4000),
        _line_visual("ch_spd", "Wheel Speed (Node 2) vs GNSS Speed (km/h)", "elapsed_sec", ["espnow_vel_kmh", "speed_kmh"], 20, 148, 610, 268, 5000),
        _line_visual("ch_omega", "Wheel Angular Velocity Theta-Dot (rad/s)", "elapsed_sec", ["espnow_omega_rads"], 20, 432, 610, 268, 6000),
        _map_visual("map_track", "Electric Delta-Kart GNSS Track (UTP)", 650, 148, 610, 552, 7000),
    ]
    page3_visuals = [
        _card_visual("kpi_ctrl_t", "Peak Controller Temp (DS18B20)", "Peak Controller Temp (C)", 20, 20, 300, 110, 1000),
        _card_visual("kpi_sht_t", "Avg Ambient Temp (SHT31 -1.5C)", "Avg Ambient Temp Cal (C)", 335, 20, 300, 110, 2000),
        _card_visual("kpi_rh", "Avg Relative Humidity", "Avg Humidity (%RH)", 650, 20, 300, 110, 3000),
        _card_visual("kpi_g", "Peak G-Force (BMI160)", "Peak G-Force (G)", 965, 20, 295, 110, 4000),
        _line_visual("ch_therm", "Thermal Profile: Controller DS18B20 vs SHT31 Calibrated & RTC (C)", "elapsed_sec", ["ds18_ctrl_c", "sht_temp_cal_c", "rtc_temp_c"], 20, 148, 1240, 268, 5000),
        _line_visual("ch_imu", "IMU Dynamics: Roll / Pitch (deg) & Vibration RMS", "elapsed_sec", ["roll", "pitch", "peak_g"], 20, 432, 1240, 268, 6000),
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
        "resourcePackages": [
            {
                "resourcePackage": {
                    "disabled": False,
                    "items": [{"name": "KartDarkTheme.json", "path": "KartDarkTheme.json", "type": 201}],
                    "name": "RegisteredResources",
                    "type": 1,
                }
            }
        ],
        "sections": [
            {"displayName": "Powertrain & Executive KPIs", "displayOption": 1, "height": 720, "width": 1280, "name": "PowertrainPage", "ordinal": 0, "visualContainers": page1_visuals},
            {"displayName": "Speed, Theta-Dot & GPS Track", "displayOption": 1, "height": 720, "width": 1280, "name": "SpeedGpsPage", "ordinal": 1, "visualContainers": page2_visuals},
            {"displayName": "Thermal & IMU Dynamics", "displayOption": 1, "height": 720, "width": 1280, "name": "ThermalImuPage", "ordinal": 2, "visualContainers": page3_visuals},
        ],
    }


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> None:
    pbi_dir = Path(__file__).resolve().parent
    repo_root = pbi_dir.parent
    raw_csv = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else (repo_root / "kart_session_0569.csv")
    clean_csv = pbi_dir / "data" / f"{raw_csv.stem}_clean.csv"

    ensure_headers_and_clean(raw_csv, clean_csv)

    pbip_name = "Kart_Telemetry_Dashboard"
    model_dir = pbi_dir / f"{pbip_name}.SemanticModel"
    report_dir = pbi_dir / f"{pbip_name}.Report"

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
    write_json(report_dir / "StaticResources" / "RegisteredResources" / "KartDarkTheme.json", {
        "name": "KartDarkTheme",
        "dataColors": ["#38bdf8", "#f59e0b", "#10b981", "#ec4899", "#a855f7", "#ef4444", "#06b6d4", "#eab308"],
        "background": "#0b1120",
        "foreground": "#f8fafc",
        "tableAccent": "#38bdf8",
    })
    write_json(report_dir / "report.json", build_report_json())
    print(f"[PBIP] Generated editable Power BI Project at: {pbi_dir / (pbip_name + '.pbip')}")


if __name__ == "__main__":
    main()

