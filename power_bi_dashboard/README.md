# Electric Delta-Kart Telemetry — Power BI Dashboard (Editable `.pbip` JSON Project)

This folder contains a **Power BI Project (`.pbip`)** generated and maintained via Python (`build_powerbi_dashboard.py`) using the local cleaned telemetry CSV (`data/kart_session_0569_clean.csv`).

## Why `.pbip` + Editable JSONs?
Microsoft's **Power BI Project (`.pbip`)** format stores the report visuals, theme, Power Query M data source, and DAX semantic model as **plain, Git-friendly editable JSON files** (`report.json`, `model.bim`, `KartDarkTheme.json`). You can open `Kart_Telemetry_Dashboard.pbip` directly in **Power BI Desktop**, interact with all 3 pages locally, edit any JSON/DAX/visual, and save as a single `.pbix` via **File -> Save As -> Power BI file (`.pbix`)**.

## Folder Structure
```text
power_bi_dashboard/
├── build_powerbi_dashboard.py           # Cleans raw CSV, adds 40 headers, generates all .pbip JSONs
├── Kart_Telemetry_Dashboard.pbip        # Open this file in Power BI Desktop
├── data/
│   └── kart_session_0569_clean.csv      # Cleaned telemetry + derived Power/Energy/Calibrated Temp cols
├── Kart_Telemetry_Dashboard.SemanticModel/
│   ├── definition.pbism
│   └── model.bim                        # Power Query M + typed schema + 15 DAX measures
└── Kart_Telemetry_Dashboard.Report/
    ├── definition.pbir
    ├── report.json                      # 3-page dark telemetry dashboard layout (editable JSON)
    └── StaticResources/RegisteredResources/KartDarkTheme.json
```

## Dashboard Pages Included
1. **Powertrain & Executive KPIs**: Peak/Avg 48V Bus Voltage (`INA228`), Peak/Avg ESP-NOW Current (`ACS758`), Traction Power (`W`), Cumulative Energy (`Wh`), and Voltage vs. Current/Power timeline.
2. **Speed, Angular Velocity ($\dot{\theta}$) & GPS Track**: ESP-NOW Wheel Speed (`km/h`) vs. GNSS Speed, Angular Velocity $\dot{\theta}$ (`rad/s`), Satellite Fix Quality, and GPS Track Map.
3. **Thermal & IMU Dynamics**: DS18B20 Controller Temp (`°C`), SHT31 Ambient Temp (with `-1.5 °C` calibration offset) & `%RH`, BMI160 Roll/Pitch attitude, and Peak G-Force.

## Regenerating for Any New Session CSV
```bash
python power_bi_dashboard/build_powerbi_dashboard.py
# Or pass a different raw SD card CSV:
python power_bi_dashboard/build_powerbi_dashboard.py path/to/kart_session_0570.csv
```
Then open `Kart_Telemetry_Dashboard.pbip` in Power BI Desktop (enable *Power BI Project (.pbip) save option* in Preview Features if prompted on older versions) and click **Refresh**.
