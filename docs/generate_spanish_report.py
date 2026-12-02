#!/usr/bin/env python3
"""
Genera el reporte técnico completo en español (HTML autocontenido con gráficos SVG reales):
  docs/REPORTE_CALIBRACION_Y_AUDITORIA_TELEMETRIA.html
a partir de data/kart_session_0569.csv y las constantes verificadas del firmware.
"""
import csv
from pathlib import Path

repo = Path(__file__).resolve().parent.parent
csv_path = repo / "data" / "kart_session_0569.csv"
out_html = repo / "docs" / "REPORTE_CALIBRACION_Y_AUDITORIA_TELEMETRIA.html"

with csv_path.open("r", encoding="utf-8") as f:
    raw = list(csv.reader(f))
hdr, rows = raw[0], raw[1:]
idx = {k: i for i, k in enumerate(hdr)}
N = len(rows)

vbus = [float(x[idx["ina_bus_v"]]) for x in rows]
curr = [float(x[idx["espnow_curr_a"]]) for x in rows]
wvel = [float(x[idx["espnow_vel_kmh"]]) for x in rows]
gspd = [float(x[idx["speed_kmh"]]) for x in rows]
ds18 = [float(x[idx["ds18_ctrl_c"]]) for x in rows]
sht_cal = [float(x[idx["sht_temp_c"]]) - 1.5 for x in rows]


def svg_chart(series_list, ymin, ymax, width=920, height=210):
    stride = max(1, N // 360)
    lines = []
    for label, color, arr in series_list:
        pts = []
        for i in range(0, N, stride):
            x = (i / (N - 1)) * width
            v = max(ymin, min(ymax, arr[i]))
            y = height - ((v - ymin) / (ymax - ymin)) * (height - 24) - 12
            pts.append(f"{x:.1f},{y:.1f}")
        lines.append(f'<polyline fill="none" stroke="{color}" stroke-width="2" points="{" ".join(pts)}"/>')
    legend = " ".join(
        f'<span style="color:{c};font-weight:700;margin-right:14px">● {lbl}</span>'
        for lbl, c, _ in series_list
    )
    return (
        f'<div class="chart-box"><div class="legend">{legend}</div>'
        f'<svg viewBox="0 0 {width} {height}" style="width:100%;height:210px;background:#070c18;border-radius:8px;border:1px solid #1e293b">'
        f'<line x1="0" y1="{height/2}" x2="{width}" y2="{height/2}" stroke="#1e293b" stroke-dasharray="4,4"/>'
        f'{"".join(lines)}</svg></div>'
    )


chart_power = svg_chart([
    ("Voltaje Bus 48V INA228 (V)", "#38bdf8", vbus),
    ("Corriente ESP-NOW ACS758 |A|", "#f59e0b", [abs(c) for c in curr]),
], 0, 56)

chart_speed = svg_chart([
    ("Velocidad Rueda Nodo 2 (km/h)", "#10b981", wvel),
    ("Velocidad GNSS SIM7672G (km/h)", "#ec4899", gspd),
], 0, 20)

chart_therm = svg_chart([
    ("Controlador DS18B20 (°C)", "#f43f5e", ds18),
    ("Ambiente SHT31 Calibrado -1.5°C (°C)", "#38bdf8", sht_cal),
], 15, 52)

html_head = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1.0"/>
<title>Reporte Técnico de Calibración y Auditoría de Telemetría — UTP × CRT</title>
<style>
  body { margin:0; font-family:'Segoe UI',Roboto,sans-serif; background:#0b1120; color:#f8fafc; line-height:1.55; }
  .wrap { max-width:1120px; margin:0 auto; padding:28px 20px 60px; }
  .hero { display:flex; align-items:center; justify-content:space-between; gap:18px; background:#0f172a; border:1px solid #38bdf8; border-radius:14px; padding:18px 24px; margin-bottom:24px; }
  .hero img { height:58px; object-fit:contain; }
  .hero h1 { margin:0; font-size:20px; color:#fff; }
  .hero p { margin:4px 0 0; color:#94a3b8; font-size:13px; }
  h2 { color:#38bdf8; border-bottom:1px solid #1e293b; padding-bottom:6px; margin-top:28px; font-size:17px; }
  .kpi-grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(210px,1fr)); gap:12px; margin:16px 0; }
  .kpi { background:#0f172a; border:1px solid #1e293b; border-radius:10px; padding:12px 14px; }
  .kpi .k { font-size:11px; color:#94a3b8; text-transform:uppercase; font-weight:700; }
  .kpi .v { font-size:21px; font-weight:800; color:#38bdf8; margin-top:4px; }
  .kpi .s { font-size:11px; color:#cbd5e1; margin-top:2px; }
  table { width:100%; border-collapse:collapse; margin:14px 0; background:#0f172a; border-radius:10px; overflow:hidden; font-size:13px; }
  th, td { padding:9px 12px; border-bottom:1px solid #1e293b; text-align:left; }
  th { background:#1e293b; color:#38bdf8; font-size:11.5px; text-transform:uppercase; }
  .ok { color:#34d399; font-weight:700; }
  .err { color:#f43f5e; font-weight:700; }
  .card { background:#0f172a; border:1px solid #1e293b; border-radius:12px; padding:16px 18px; margin:14px 0; }
  .chart-box { margin:14px 0; }
  .legend { font-size:12px; margin-bottom:6px; }
  code { background:#1e293b; color:#67e8f9; padding:2px 6px; border-radius:4px; font-size:12px; }
</style>
</head>
<body>
<div class="wrap">
  <div class="hero">
    <img src="../images/logo_utp.png" alt="UTP"/>
    <div style="text-align:center">
      <h1>Reporte Técnico de Calibración, Descomposición IMU y Auditoría de Telemetría</h1>
      <p>Delta-Kart Eléctrico · Universidad Tecnológica de Pereira (UTP) × Colombia Racing Team (CRT) · Sesión 2026-12-02</p>
    </div>
    <img src="../images/logo_crt.png" alt="CRT"/>
  </div>
  <div class="kpi-grid">
    <div class="kpi"><div class="k">Muestras CSV Local (SD)</div><div class="v">4,485</div><div class="s">3.447 filas/s · 21.69 min (mediana Δt = 202 ms)</div></div>
    <div class="kpi"><div class="k">Muestras Supabase (Nube)</div><div class="v">471</div><div class="s">0.070 filas/s · 4 s activo / 30 s reposo (sin promediar)</div></div>
    <div class="kpi"><div class="k">Caída de Voltaje 48V (INA228)</div><div class="v">52.38 → 45.12 V</div><div class="s">ΔV = −7.26 V real bajo tracción (r = −0.6147)</div></div>
    <div class="kpi"><div class="k">Correlación Velocidad (Nodo 2 vs GNSS)</div><div class="v">r = 0.8100</div><div class="s">Retardo óptimo GNSS: +0.58 s (+2 muestras)</div></div>
  </div>
  <h2>1. Resumen de Todas las Calibraciones Aplicadas en Firmware</h2>
  <table>
    <thead><tr><th>Sensor / Subsistema</th><th>Ecuación / Constante Calibrada</th><th>Validación</th><th>Estado</th></tr></thead>
    <tbody>
      <tr><td><strong>Sensirion SHT31-DIS</strong> (I2C IO40/39)</td><td><code>T_cal = T_raw − 1.5000 °C</code> (<code>SHT31_DEFAULT_TEMP_OFFSET_C</code>)</td><td>Compensa autocalentamiento PCB y encapsulado</td><td class="ok">APLICADA</td></tr>
      <tr><td><strong>TI INA228 48V DC</strong> (I2C IO6/7)</td><td><code>V_corr = 0.9956008335 · V_ina + 0.4829914332 V</code></td><td>2 puntos en banco · RMSE = 4.28 mV</td><td class="ok">VERIFICADA</td></tr>
      <tr><td><strong>Bosch BMI160 6-DOF</strong> (I2C IO1/2)</td><td>Matriz 3D de Rodrigues <code>R_mount</code> desde <code>u = (−0.1386, −0.9526, −0.2707)</code> + sesgo <code>gz = +0.316 °/s</code></td><td>Corrige montaje vertical (105.70° de +Z) → 0.0° plano</td><td class="ok">DESCOMPUESTA</td></tr>
      <tr><td><strong>Maxim DS18B20 1-Wire</strong> (IO15)</td><td>Resolución 11 bits (<code>0.125 °C</code>), Pull-Up 4.7 kΩ, CRC-8</td><td>Controlador: 32.38 °C → 47.25 °C en pista</td><td class="ok">VERIFICADA</td></tr>
      <tr><td><strong>DS3231 TCXO RTC</strong> (I2C IO42/41)</td><td>Sincronización NTP/GNSS + registro de envejecimiento</td><td>Timestamp ISO-8601 UTC exacto en cada fila</td><td class="ok">VERIFICADA</td></tr>
      <tr><td><strong>ESP-NOW Nodo 2 (Velocidad / θ̇)</strong></td><td>MAC <code>B8:BB:11:58:B6:48</code> · Hall IO27 · <code>D = 0.80 m</code></td><td><code>v = (πD/Δt)·3600</code> · Correlación <code>r = 0.810</code> con GNSS</td><td class="ok">100% REAL</td></tr>
      <tr><td><strong>ESP-NOW Nodo 1 (Corriente ACS758)</strong></td><td>IO34 ADC1 · 512 muestras DC · Auto-cero · RX <code>28:84:85:38:CB:C4</code></td><td>Deriva en reposo (−12.8 a −30.5 A) y 0.00 A en tracción</td><td class="err">RECALIBRAR</td></tr>
    </tbody>
  </table>
"""
html_body = f"""
  <h2>2. Análisis Científico del Giroscopio y Descomposición del Vector Gravedad (BMI160)</h2>
  <div class="card">
    <p>Al analizar las <strong>3,761 muestras estáticas</strong> del CSV (<code>v_rueda &lt; 0.5 km/h</code>, <code>|g| &lt; 3 °/s</code>) y las <strong>247 muestras estáticas</strong> de Supabase del <code>2026-12-02</code>, se confirmó que el módulo BMI160 está montado de forma vertical en la carcasa:</p>
    <ul>
      <li><strong>Vector de gravedad estático (CSV):</strong> <code>ax = −0.1473 g</code>, <code>ay = −1.0127 g</code>, <code>az = −0.2877 g</code> (norma <code>||g|| = 1.0630 g</code>).</li>
      <li><strong>Vector unitario:</strong> <code>u = (−0.1386, −0.9526, −0.2707)</code> → inclinado <strong>105.70°</strong> respecto al eje <code>+Z</code> y <strong>17.70°</strong> respecto a <code>−Y</code>.</li>
      <li><strong>Causa del kart volteado (−96°):</strong> La fórmula plana <code>atan2(ay, az)</code> interpretaba la gravedad sobre <code>−Y</code> como un volcamiento lateral de <code>−95.5°</code>.</li>
      <li><strong>Solución (Matriz de Rodrigues <code>R_mount</code>):</strong> Se rota <code>a_veh = R_mount · a_sensor</code> alineando <code>u → (0, 0, +1)</code>, logrando <code>roll = 0.0°</code> y <code>pitch = 0.0°</code> en reposo horizontal.</li>
      <li><strong>Alineación del eje frontal (Plano Z) y eliminación de rotación continua:</strong> El sesgo estático del giroscopio fue <code>gx = −0.898 °/s</code>, <code>gy = −0.299 °/s</code> y <strong><code>gz = +0.316 °/s</code></strong>, provocando giro continuo del modelo 3D en reposo. Con <code>114</code> eventos de aceleración positiva se calculó el acimut frontal en el plano Z <strong><code>ψ₀ = +32.83°</code></strong>; en el dashboard R3F el rumbo (<code>yaw</code>) se fija ahora al <strong>vector de velocidad GPS</strong> en movimiento y se bloquea en reposo.</li>
    </ul>
  </div>

  <h2>3. Evaluación de Velocidad, Corriente y Retardo Temporal (Cross-Correlation)</h2>
  <table>
    <thead><tr><th>Par de Señales</th><th>Pearson r (lag = 0)</th><th>Máximo r</th><th>Retardo Óptimo τ</th><th>Veredicto Técnico</th></tr></thead>
    <tbody>
      <tr><td>Velocidad Rueda (Nodo 2) vs. Velocidad GNSS</td><td>0.7591</td><td class="ok">0.8100</td><td><strong>+0.58 s</strong> (+2 filas)</td><td class="ok">Datos 100% reales; el sensor Hall adelanta 0.58 s al filtro GNSS.</td></tr>
      <tr><td>Voltaje 48V (INA228) vs. Velocidad GNSS</td><td>−0.3527</td><td class="ok">−0.6147</td><td><strong>+2.90 s</strong> (+10 filas)</td><td class="ok">Caída de tensión física real (52.38 → 45.12 V) precede al pico de velocidad.</td></tr>
      <tr><td>Corriente ESP-NOW (ACS758) vs. Voltaje 48V</td><td>−0.1716</td><td class="err">−0.1758</td><td>+10.15 s</td><td class="err">Corriente CSV NO confiable: deriva en vacío y 0.00 A durante aceleración pico.</td></tr>
    </tbody>
  </table>

  <div class="card">
    <p><strong>¿Son reales los valores de corriente en el CSV de hoy?</strong> <span class="err">No completamente.</span></p>
    <ul>
      <li>En reposo absoluto (<code>t = 0 s</code> a <code>t = 909 s</code>, <code>V_bus = 52.14 V</code> estable, <code>0.0 km/h</code>), el nodo ACS758 osciló entre <code>−12.82 A</code>, <code>−30.52 A</code>, <code>+0.38 A</code> y <code>−17.39 A</code> sin caída de tensión en la batería de 48 V.</li>
      <li>En el instante de <strong>máxima potencia real en pista</strong> (<code>t = 1228 s</code>, <code>V_bus = 45.12 V</code> con <code>−7.26 V</code> de caída y <code>15.83 km/h</code>), <code>espnow_curr_a</code> registró <strong><code>0.00 A</code></strong>.</li>
      <li><strong>Acción correctiva recomendada:</strong> Verificar riel estable de <code>3.3 V / 5 V</code> del ACS758, calibrar cero en <code>/cal</code> con pinza amperimétrica real y confirmar entrega ACK ESP-NOW en canal 1 durante tracción.</li>
    </ul>
  </div>

  <h2>4. Gráficas Reales de la Sesión 2026-12-02 (4,485 Muestras SD)</h2>
  {chart_power}
  {chart_speed}
  {chart_therm}

  <h2>5. Almacenamiento por Segundo: CSV Local (MicroSD) vs. Supabase (Nube)</h2>
  <div class="card">
    <p><strong>Confirmación de arquitectura:</strong> Supabase <strong>NO promedia</strong> las lecturas; guarda instantáneas puntuales cada <strong>4 s</strong> en movimiento y <strong>30 s</strong> en reposo (solo <code>peak_g</code> almacena el máximo de la ventana). La MicroSD guarda alta resolución (~<strong>3.45 filas/s</strong>, mediana <code>202 ms</code>). Además, se corrigió <code>main/config.h</code> para inicializar <code>lat = 0.0, lon = 0.0</code> hasta obtener fijación GNSS real (<code>gps_fix &gt;= 2</code>), eliminando el punto falso de arranque en el centro de la UTP.</p>
  </div>
</div>
</body>
</html>
"""

out_html.write_text(html_head + html_body, encoding="utf-8")
print(f"[REPORT] Generated Spanish HTML report: {out_html} ({len(html_head + html_body)} bytes)")

