#!/usr/bin/env python3
"""
Genera el Documento Técnico Completo del Proyecto en español (Word .docx):
  docs/DOCUMENTO_TECNICO_TELEMETRIA_IOT_DELTA_KART_UTP_CRT.docx
Incluye portada UTP x CRT, tabla de contenido, arquitectura hardware/software,
procesos de impresión 3D PETG, decisiones científicas y calibraciones,
auditoría de datos 2026-12-02, tabla completa de costos (USD/COP) y bibliografía.
"""
from pathlib import Path
import openpyxl
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

REPO = Path(__file__).resolve().parent.parent
DRIVE = REPO.parent / "Proyecto_vehiculo_electrico_ing_datos_google_drive_repo"
OUT_DOCX = REPO / "docs" / "DOCUMENTO_TECNICO_TELEMETRIA_IOT_DELTA_KART_UTP_CRT.docx"


def add_heading_styled(doc, text, level=1):
    h = doc.add_heading(text, level=level)
    for r in h.runs:
        r.font.color.rgb = RGBColor(0x0B, 0x3D, 0x91) if level == 1 else RGBColor(0x02, 0x84, 0xC7)
    return h


def add_styled_table(doc, headers, rows):
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.style = "Light Grid Accent 1"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for c_idx, h in enumerate(headers):
        cell = tbl.rows[0].cells[c_idx]
        cell.text = str(h)
        for p in cell.paragraphs:
            for r in p.runs:
                r.bold = True
                r.font.size = Pt(9.5)
    for r_idx, row in enumerate(rows, start=1):
        for c_idx, val in enumerate(row):
            cell = tbl.rows[r_idx].cells[c_idx]
            cell.text = "" if val is None else str(val)
            for p in cell.paragraphs:
                for r in p.runs:
                    r.font.size = Pt(9)
    doc.add_paragraph()


def add_img_safe(doc, img_path: Path, width_in: float, caption: str):
    if img_path.exists():
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(str(img_path), width=Inches(width_in))
        cap = doc.add_paragraph(caption)
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for r in cap.runs:
            r.italic = True
            r.font.size = Pt(9)
            r.font.color.rgb = RGBColor(0x47, 0x55, 0x69)


def load_bom_rows():
    xlsx = DRIVE / "parts_stock" / "inventario_telemetria_iot.xlsx"
    if not xlsx.exists():
        return [], 0.0, 0.0
    wb = openpyxl.load_workbook(xlsx, data_only=True)
    ws = wb.active
    bom = []
    tot_usd, tot_cop = 0.0, 0.0
    for row in list(ws.iter_rows(values_only=True))[2:]:
        comp = row[2]
        if not comp or str(comp).strip().upper().startswith("TOTAL") or not isinstance(row[6], (int, float)):
            continue
        qty = float(row[4] or 1)
        usd = float(row[6] or 0)
        cop = float(row[8] or 0)
        func = row[11] or row[3] or "Instrumentación IoT"
        donor = row[12] or "Equipo UTP"
        tot_usd += usd
        tot_cop += cop
        bom.append([str(comp)[:52], f"{qty:g}", f"${usd:,.2f}", f"${cop:,.0f}", str(func)[:48], str(donor)])
    return bom, tot_usd, tot_cop


def build_document():
    doc = Document()
    for sec in doc.sections:
        sec.top_margin = Inches(0.85)
        sec.bottom_margin = Inches(0.85)
        sec.left_margin = Inches(0.9)
        sec.right_margin = Inches(0.9)

    # ==================== PORTADA ====================
    p_logos = doc.add_paragraph()
    p_logos.alignment = WD_ALIGN_PARAGRAPH.CENTER
    utp_logo = REPO.parent.parent / "src" / "assets" / "company" / "UTP.png"
    crt_logo = REPO / "images" / "logo_crt.png"
    if utp_logo.exists():
        p_logos.add_run().add_picture(str(utp_logo), width=Inches(1.5))
        p_logos.add_run("      ")
    if crt_logo.exists():
        p_logos.add_run().add_picture(str(crt_logo), width=Inches(1.7))

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p_title.add_run("\nSISTEMA DE TELEMETRÍA VEHICULAR IoT DE ALTA FRECUENCIA\nPARA DELTA-KART ELÉCTRICO (48V DC)\n")
    r.bold = True
    r.font.size = Pt(18)
    r.font.color.rgb = RGBColor(0x0B, 0x3D, 0x91)

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rs = p_sub.add_run(
        "Arquitectura Embebida LilyGO T-SIM7672G (ESP32-S3) · Red Inalámbrica ESP-NOW (2 Nodos) · "
        "Impresión 3D PETG · Descomposición 3D IMU · Dashboard 3D React Three Fiber · Supabase & Power BI\n"
    )
    rs.font.size = Pt(11.5)
    rs.font.color.rgb = RGBColor(0x33, 0x41, 0x55)

    meta = doc.add_paragraph()
    meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    meta.add_run(
        "\nUniversidad Tecnológica de Pereira (UTP) — Ingeniería de Datos / Mecatrónica\n"
        "Colombia Racing Team (CRT) · Pereira, Risaralda, Colombia\n"
        "Fecha: Diciembre de 2026\n\n"
        "Dashboard 3D en Vivo: https://0xraphael.com/college/iot-vehicle-telemetry/\n"
        "Repositorio GitHub: https://github.com/0xrphl/iot-vehicle-telemetry\n"
    ).font.size = Pt(10.5)
    doc.add_page_break()

    # ==================== TABLA DE CONTENIDO ====================
    add_heading_styled(doc, "Tabla de Contenido", 1)
    for item in [
        "1. Resumen Ejecutivo y Objetivos del Proyecto",
        "2. Arquitectura de Hardware, Buses Aislados y Red Inalámbrica ESP-NOW (2 Nodos)",
        "3. Diseño Mecánico CAD e Impresión 3D en PETG (100% Infill)",
        "4. Firmware Modular, Almacenamiento MicroSD vs. Supabase y Auditoría de Tasas",
        "5. Decisiones Científicas, Calibraciones Metrológicas y Descomposición 3D de Gravedad",
        "6. Análisis Forense de Datos Reales en Pista (Sesión 2026-12-02)",
        "7. Visualización 3D en Tiempo Real (React Three Fiber + Leaflet) y Power BI (.pbip)",
        "8. Lista de Materiales (BOM) y Presupuesto Detallado (USD / COP)",
        "9. Bibliografía y Referencias Técnicas",
    ]:
        p = doc.add_paragraph(item)
        p.paragraph_format.space_after = Pt(3)
    doc.add_page_break()

    # ==================== CAPÍTULO 1 & 2 ====================
    add_heading_styled(doc, "1. Resumen Ejecutivo y Objetivos del Proyecto", 1)
    doc.add_paragraph(
        "Este documento técnico presenta el diseño, construcción, calibración metrológica y validación en pista "
        "de un sistema completo de telemetría vehicular IoT para el Delta-Kart Eléctrico de 48 V DC del equipo "
        "Colombia Racing Team (CRT) en la Universidad Tecnológica de Pereira (UTP). La arquitectura integra "
        "registro local en tarjeta MicroSD (~3.45 Hz con encabezados CSV garantizados), dos nodos inalámbricos "
        "remotos ESP-NOW (corriente ACS758 y velocidad angular de rueda Hall), sincronización 4G LTE / Wi-Fi "
        "hacia Supabase PostgreSQL, un dashboard web 3D interactivo en React Three Fiber + Leaflet con "
        "reproducción 1x–1000x (https://0xraphael.com/college/iot-vehicle-telemetry/) y un proyecto analítico "
        "editable en Power BI (.pbip)."
    )

    add_heading_styled(doc, "2. Arquitectura de Hardware, Buses Aislados y Red ESP-NOW", 1)
    doc.add_paragraph(
        "Se diseñó una topología de 4 buses I2C aislados (2 por hardware + 2 Open-Drain dedicados), 1 bus 1-Wire "
        "con pull-up externa de 4.7 kΩ y 2 nodos remotos ESP-NOW en canal Wi-Fi 1 apuntando a la MAC STA del "
        "gateway maestro LilyGO T-SIM7672G (28:84:85:38:CB:C4)."
    )
    add_styled_table(doc, ["Bus / Interfaz", "Pines", "Módulo / Sensor", "Dirección / MAC", "Variables"], [
        ["I2C HW0 (400kHz)", "IO1 / IO2", "Bosch BMI160 6-DOF IMU", "0x68", "Ax,Ay,Az (g), Gx,Gy,Gz (°/s), Roll/Pitch"],
        ["I2C HW1 (100kHz)", "IO42 / IO41", "Maxim DS3231SN + AT24C32", "0x68 / 0x57", "Timestamp UTC ISO-8601, Temp RTC"],
        ["I2C Bus2 Open-Drain", "IO40 / IO39", "Sensirion SHT31-DIS Rojo", "0x44 (CRC-8)", "Temp (-1.5°C cal), %HR, Rocío, VPD"],
        ["I2C Bus3 Open-Drain", "IO6 / IO7", "TI INA228 (20-bit 85V)", "0x40", "Tensión 48V DC (V), Shunt, Potencia, Wh"],
        ["Maxim 1-Wire", "IO15 + 4.7kΩ", "DS18B20 Inox M12", "ROM 64-bit", "Temp Controlador y Motor (°C, 11-bit)"],
        ["ESP-NOW Nodo 1", "DevKit V1 IO34", "Sensor Hall ACS758", "Auto -> RX Ch1", "Corriente de tracción (A) cada 250 ms"],
        ["ESP-NOW Nodo 2", "DevKit V1 IO27", "Sensor Hall Rueda (D=0.80m)", "B8:BB:11:58:B6:48", "Vel (km/h), θ̇ (rad/s), θ (°) @ 1 Hz"],
        ["SPI / Módem LTE", "SD(13,14,21,47)", "MicroSD 32GB + SIM7672G", "4G + Multi-GNSS", "CSV 40 cols + GPS/GLONASS/Galileo/BDS"],
    ])
    add_img_safe(doc, REPO / "hardware_schematics" / "circuit_layout_full.png", 6.4,
                 "Figura 1. Esquema eléctrico completo: LilyGO T-SIM7672G, 4 buses I2C, 1-Wire y 2 nodos remotos ESP-NOW.")

    # ==================== CAPÍTULO 3 ====================
    add_heading_styled(doc, "3. Diseño Mecánico CAD e Impresión 3D en PETG (100% Infill)", 1)
    doc.add_paragraph(
        "El chasis tubular del Delta-Kart emplea tubería de Ø 38.4 mm y perfil de 30 mm. Para proteger el "
        "hardware frente a vibraciones (>1.08 g pico) y condiciones de pista, se modelaron en SolidWorks "
        "Premium 2025 y laminaron en ElegooSlicer (capa 0.2 mm, 100% de relleno en filamento PETG) los "
        "siguientes sub-ensambles estructurales:"
    )
    add_styled_table(doc, ["Sub-ensamble 3D", "Iteraciones CAD", "Parámetros de Impresión", "Función Mecánica"], [
        ["sujecion_axial_d38_4", "V1 → V2 → V2.1 → V3 → V4 → V4.5 (tapas)", "PETG · 0.2 mm · 100% infill · 4 bandejas", "Abrazadera axial Ø 38.4 mm con base M5 y caja estanca con tapas para LilyGO."],
        ["Sujeción sensor de velocidad", "Modelos JD + conector.SLDPRT", "PETG · 0.2 mm · 100% infill", "Soporte rígido alineado a la rueda (D = 0.80 m) para el sensor Hall GPIO 27."],
        ["Magnetico", "Soporte imán en rueda", "PETG · ajuste a presión", "Alojamiento balanceado del imán excitador del tacómetro inalámbrico Nodo 2."],
        ["panel de distribución", "Carcasa bloque 462D", "PETG · 100% infill", "Aislamiento mecánico y eléctrico del panel de distribución de potencia 48V."],
    ])
    add_img_safe(doc, REPO / "images" / "petg_tube_clamp_solidworks.png", 4.5,
                 "Figura 2. Diseño CAD en SolidWorks 2025 de la abrazadera axial de 38.4 mm (sujecion_axial_d38_4).")
    add_img_safe(doc, REPO / "images" / "petg_enclosure_printed.jpg", 4.3,
                 "Figura 3. Carcasa estanca y abrazaderas impresas en 3D en PETG al 100% de relleno.")

    # ==================== CAPÍTULO 4 ====================
    add_heading_styled(doc, "4. Firmware Modular, Almacenamiento MicroSD vs. Supabase", 1)
    doc.add_paragraph(
        "El firmware maestro reside en main/main.ino (arquitectura modular en sensors/, calibration/, boot_test/ "
        "y local_dashboard/). Los códigos de los dos ESP32 DevKit remotos se aislaron en main/espnow_remote_nodes/ "
        "para que Arduino IDE nunca los compile ni flashee en la LilyGO. En main/sensors/sd_logger.h se corrigió "
        "el manejo FatFS utilizando !SD.exists() + FILE_WRITE + flush() para garantizar el encabezado CSV de 40 "
        "columnas en cada sesión, y en main/config.h se fijó lat = 0.0 / lon = 0.0 hasta obtener fijación GNSS real."
    )
    add_styled_table(doc, ["Capa de Datos", "Cadencia Configurada", "Medición Real (2026-12-02)", "Tasa Efectiva", "¿Promedia Datos?"], [
        ["WebSocket Local 3D (Wi-Fi AP_STA)", "33 ms (30 Hz)", "Flujo RAM en vivo (ventana 45 pts)", "~30 Hz", "No (instantáneo)"],
        ["MicroSD 32 GB (kart_session_0569.csv)", "200 ms (5 Hz)", "4,485 filas en 1,301.2 s (mediana 202 ms)", "3.447 filas/s", "No (cada muestra)"],
        ["Supabase Nube (kart_telemetry)", "4 s activo / 30 s reposo", "471 filas en 6,768.0 s (14.37 s/fila)", "0.070 filas/s", "No (solo peak_g máximo)"],
    ])

    # ==================== CAPÍTULO 5 & 6 ====================
    add_heading_styled(doc, "5. Decisiones Científicas, Calibraciones y Descomposición 3D IMU", 1)
    add_styled_table(doc, ["Sensor", "Ecuación / Constante Calibrada", "Evidencia Metrológica"], [
        ["SHT31-DIS (IO40/39)", "T_cal = T_raw − 1.5000 °C (SHT31_DEFAULT_TEMP_OFFSET_C)", "Compensación térmica de encapsulado verificada en banco."],
        ["INA228 48V (IO6/7)", "V_corr = 0.9956008335 · V_ina + 0.4829914332 V", "Regresión 2 puntos vs. multímetro patrón · RMSE = 4.28 mV."],
        ["BMI160 IMU (IO1/2)", "Matriz 3D de Rodrigues R_mount desde u = (−0.1386, −0.9526, −0.2707)", "Corrige montaje vertical (105.70° respecto a +Z) → 0.0° en reposo."],
        ["Giroscopio BMI160", "Sesgo estático: gx=−0.898, gy=−0.299, gz=+0.316 °/s · ψ₀=+32.83°", "Eliminación de giro continuo fijando yaw al vector de velocidad GPS."],
        ["DS18B20 (IO15)", "Resolución 11 bits (0.125 °C) + CRC-8 + Pull-Up 4.7 kΩ", "Rango real en pista: 32.38 °C → 47.25 °C en controlador."],
        ["ESP-NOW Nodo 2", "D = 0.80 m · v = (πD/Δt)·3600 · θ̇ = (v/3.6)/(D/2)", "Correlación cruzada r = 0.8100 vs. GNSS (adelanto +0.58 s)."],
    ])

    add_heading_styled(doc, "6. Análisis Forense de Datos en Pista (Sesión 2026-12-02)", 1)
    doc.add_paragraph(
        "La correlación cruzada sobre las 4,485 muestras de la sesión 2026-12-02 confirmó que la velocidad de "
        "rueda (Nodo 2, pico 18.56 km/h, θ̇ = 12.89 rad/s) adelanta +0.58 s (+2 muestras) al filtro Kalman GNSS "
        "(r = 0.8100), y la caída de voltaje del banco 48 V (52.38 V → 45.12 V, ΔV = −7.26 V) precede en +2.90 s "
        "al pico de velocidad (r = −0.6147). Por contraste, el canal de corriente ACS758 (Nodo 1) presentó deriva "
        "en vacío (−12.8 A a −30.5 A con bus estable en 52.14 V) y lectura 0.00 A durante la máxima aceleración, "
        "documentándose la acción correctiva de estabilización de Vcc y tara manual en /cal con pinza amperimétrica."
    )
    # ==================== CAPÍTULO 7 ====================
    add_heading_styled(doc, "7. Visualización 3D (React Three Fiber + Leaflet) y Power BI (.pbip)", 1)
    doc.add_paragraph(
        "El dashboard web en React Three Fiber + Leaflet (https://0xraphael.com/college/iot-vehicle-telemetry/) "
        "integra 6 vistas de ingeniería: (1) Estudio 3D con logos rotatorios UTP × CRT, mapa oscuro UTP con zoom "
        "profundo (niveles 13–22) y reproducción progresiva 1x / 5x / 10x / 100x / 1000x; (2) Replay histórico "
        "multicanal desde Supabase o CSV local; (3) Pista GPS pantalla completa con modelo 3D y cámara de "
        "persecución; (4) Arquitectura isométrica; (5) Partes y BOM; (6) Esquema y firmware. Adicionalmente, "
        "power_bi_dashboard/Kart_Telemetry_Dashboard.pbip provee un proyecto editable de 4 páginas en Power BI "
        "Desktop con 17 medidas DAX, tipografía blanca sobre fondo oscuro y logos institucionales."
    )
    add_img_safe(doc, REPO / "images" / "3d three js and leaflet dashboard demo screenshot.png", 6.2,
                 "Figura 4. Dashboard 3D React Three Fiber + Mapa Leaflet UTP con datos reales del 2026-12-02 y logos 3D UTP × CRT.")
    add_img_safe(doc, REPO / "images" / "3d three js and leaflet dashboard demo screenshot 2d tilt screenshot.png", 6.2,
                 "Figura 5. Vista 2 de Replay Histórico (1x–1000x) y gráficas multicanal (48V INA228, Velocidad/θ̇, IMU y Térmica).")
    add_img_safe(doc, REPO / "images" / "dashboard_view3_gps_track.jpg", 6.2,
                 "Figura 6. Vista 3 de Pista GPS completa en la UTP (Zoom 13–22) con traza progresiva y Delta-Kart 3D.")

    # ==================== CAPÍTULO 8 ====================
    add_heading_styled(doc, "8. Lista de Materiales (BOM) y Presupuesto Detallado (USD / COP)", 1)
    bom_rows, tot_usd, tot_cop = load_bom_rows()
    doc.add_paragraph(
        f"El presupuesto consolidado del inventario de telemetría IoT (TRM de referencia: $3,200 COP/USD, "
        f"fuente: inventario_telemetria_iot.xlsx) totaliza ${tot_usd:,.2f} USD (${tot_cop:,.0f} COP) distribuidos "
        f"en {len(bom_rows)} ítems de instrumentación, conectividad celular, nodos ESP32 y prototipado 3D PETG:"
    )
    if bom_rows:
        bom_rows.append(["TOTAL CONSOLIDADO", "", f"${tot_usd:,.2f}", f"${tot_cop:,.0f}", "Sistema completo IoT + Nodos + 3D", "UTP × CRT"])
        add_styled_table(doc, ["Componente / Descripción", "Cant.", "Total USD", "Total COP", "Función en Telemetría", "Aporte"], bom_rows)

    # ==================== CAPÍTULO 9 ====================
    add_heading_styled(doc, "9. Bibliografía y Referencias Técnicas", 1)
    refs = [
        "[1] Espressif Systems. (2025). ESP32-S3 Series Datasheet & ESP-NOW Wireless Communication Protocol User Guide. https://docs.espressif.com/",
        "[2] SIMCom Wireless Solutions. (2024). SIM7672X Series Hardware Design V1.02 & AT Command Manual (4G LTE Cat-1 + Multi-GNSS).",
        "[3] Texas Instruments. (2024). INA228 85-V, 20-Bit, Ultra-Precise I2C Output Current/Voltage/Power Monitor Datasheet (SBOS936).",
        "[4] Sensirion AG. (2023). Datasheet SHT3x-DIS Humidity and Temperature Sensor (CMOSens Technology, CRC-8 & Section 4.13 Transfer Equations).",
        "[5] Bosch Sensortec. (2023). BMI160 Small, Low Power Inertial Measurement Unit (6-DOF) Datasheet (BST-BMI160-DS000).",
        "[6] Analog Devices / Maxim Integrated. (2022). DS3231 Extremely Accurate I2C-Integrated RTC/TCXO/Crystal & DS18B20 Programmable 1-Wire Digital Thermometer Datasheets.",
        "[7] Allegro MicroSystems. (2022). ACS758xCB Thermally Enhanced, Fully Integrated, Hall-Effect-Based Linear Current Sensor IC Datasheet.",
        "[8] Rodrigues, O. (1840). Des lois géométriques qui régissent les déplacements d'un système solide dans l'espace (Rotación 3D de vectores).",
        "[9] Alduchov, O. A., & Eskridge, R. E. (1996). Improved Magnus Form Approximation of Saturation Vapor Pressure. Journal of Applied Meteorology, 35(4), 601–609.",
        "[10] Poimandres / Three.js / Leaflet / Supabase / Microsoft Power BI Project (.pbip) Official Documentation (2025–2026).",
        "[11] Sánchez, R., Flórez, D. F., & Colombia Racing Team (CRT). (2026). Repositorio Oficial IoT Vehicle Telemetry. https://github.com/0xrphl/iot-vehicle-telemetry | https://0xraphael.com/college/iot-vehicle-telemetry/",
    ]
    for ref in refs:
        p = doc.add_paragraph(ref)
        p.paragraph_format.space_after = Pt(4)
        for r in p.runs:
            r.font.size = Pt(9.5)

    OUT_DOCX.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUT_DOCX))
    print(f"[DOCX] Generated full Spanish Word report: {OUT_DOCX} ({OUT_DOCX.stat().st_size:,} bytes)")


if __name__ == "__main__":
    build_document()

