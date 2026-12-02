import React from 'react';

function MiniSvgChart({ xSeries, ySeries, zSeries, minVal, maxVal }) {
  const width = 340;
  const height = 84;
  const range = maxVal - minVal || 1;

  const toPoints = (arr) =>
    arr
      .map((v, i) => {
        const x = (i / Math.max(1, arr.length - 1)) * width;
        const clamped = Math.max(minVal, Math.min(maxVal, v));
        const y = height - ((clamped - minVal) / range) * (height - 8) - 4;
        return `${x.toFixed(1)},${y.toFixed(1)}`;
      })
      .join(' ');

  const zeroY = height - ((0 - minVal) / range) * (height - 8) - 4;

  return (
    <svg viewBox={`0 0 ${width} ${height}`} className="svg-chart">
      <line x1="0" y1={zeroY} x2={width} y2={zeroY} stroke="#1e293b" strokeWidth="1" strokeDasharray="3,3" />
      <polyline fill="none" stroke="#f43f5e" strokeWidth="1.8" points={toPoints(xSeries)} />
      <polyline fill="none" stroke="#10b981" strokeWidth="1.8" points={toPoints(ySeries)} />
      <polyline fill="none" stroke="#38bdf8" strokeWidth="1.8" points={toPoints(zSeries)} />
    </svg>
  );
}

export function TelemetrySidebar({ telemetry, history, hz, bist }) {
  const bState = (key, fallbackOk, fallbackTxt) => {
    const o = bist?.[key];
    if (o) return { st: o.state || (o.ok ? 'PASS' : 'CHK'), sh: o.short || '', ok: !!o.ok };
    return { st: fallbackOk ? 'PASS' : 'WAIT', sh: fallbackTxt, ok: fallbackOk };
  };
  const bWifi = bState('wifi', telemetry.net === 1, telemetry.net === 1 ? `${telemetry.rssi}dBm` : 'AP 192.168.4.1');
  const b4g   = bState('4g_lte', telemetry.net === 2, telemetry.net === 2 ? 'LTE' : 'WAIT');
  const bGnss = bState('gnss_gps', telemetry.fix >= 2, `${telemetry.sats || 0}/${telemetry.sats_view || 0} SV`);
  const bIna  = bState('ina_48v_dc', !!telemetry.ina_ok, `${(telemetry.ina_v || 0).toFixed(2)}V`);
  const bSht  = bState('sht31_env', !!telemetry.sht_ok, `${(telemetry.sht_temp || 0).toFixed(1)}°C`);
  const bDs18 = bState('ds18b20_probe', !!telemetry.ds18_ok, `${(telemetry.ds18_ctrl || 0).toFixed(1)}°C`);
  const bImu  = bState('gyro_bmi160', Math.abs(telemetry.az) > 0.01, `${(telemetry.gyro_temp || 0).toFixed(1)}°C`);
  const bBat  = bState('battery_18650', telemetry.vbat_mv >= 2500, telemetry.vbat_mv >= 2500 ? `${telemetry.vbat_v.toFixed(2)}V` : 'USB PWR');
  const bRtc  = bState('rtc_ds3231', true, `${(telemetry.rtc_temp || 0).toFixed(1)}°C`);
  const bSd   = bState('sd_32gb', !!telemetry.sd_ok, `${telemetry.sd_kb || 0} KB`);
  const bEn   = bState('espnow_rx', !!(telemetry.espnow_curr_ok || telemetry.espnow_vel_ok), `Ch${telemetry.espnow_ch || 1}`);

  return (
    <div id="sidebar">
      {/* 1. Red SHT31 + DS18B20 + INA228 48V Pack */}
      <div className="glass-card">
        <div className="card-hdr">
          <span>INA228 48V Bus + SHT31 / DS18B20</span>
          <span style={{ color: '#10b981' }}>Calibrated</span>
        </div>
        <div className="grid-3" style={{ marginBottom: '6px' }}>
          <div className="pill">
            <div className="k">INA228 Bus V</div>
            <div className="v c-amber">{telemetry.ina_ok ? `${(telemetry.ina_v || 0).toFixed(2)} V` : 'NO ACK'}</div>
          </div>
          <div className="pill">
            <div className="k">Power / Energy</div>
            <div className="v c-z">{((telemetry.ina_v || 0) * Math.abs(telemetry.espnow_curr_a || telemetry.ina_a || 0)).toFixed(0)}W / {(telemetry.ina_wh || 0).toFixed(1)}Wh</div>
          </div>
          <div className="pill">
            <div className="k">DS18 Ctrl / Mot</div>
            <div className="v c-y">{telemetry.ds18_ok ? `${(telemetry.ds18_ctrl || 0).toFixed(1)}° / ${(telemetry.ds18_mot || 0).toFixed(1)}°` : 'OPEN'}</div>
          </div>
        </div>
        <div className="grid-3">
          <div className="pill">
            <div className="k">SHT31 (-1.5°C)</div>
            <div className="v c-y">{telemetry.sht_ok ? `${(telemetry.sht_temp || 0).toFixed(2)} °C` : '--'}</div>
          </div>
          <div className="pill">
            <div className="k">SHT31 %RH</div>
            <div className="v c-z">{telemetry.sht_ok ? `${(telemetry.sht_hum || 0).toFixed(1)} %` : '--'}</div>
          </div>
          <div className="pill">
            <div className="k">Dew / GNSS HDOP</div>
            <div className="v c-purple">{telemetry.sht_ok ? `${(telemetry.dew_point || 0).toFixed(1)}°` : '--'} · {(telemetry.hdop ?? 99.9).toFixed(1)}</div>
          </div>
        </div>
      </div>

      {/* 2. ESP-NOW 2-Node Wireless Receiver */}
      <div className="glass-card">
        <div className="card-hdr">
          <span>ESP-NOW 2-Node (Curr + Vel / θ̇)</span>
          <span style={{ color: '#38bdf8' }}>RX {telemetry.espnow_rx_mac || '28:84:85:38:CB:C4'} · Ch{telemetry.espnow_ch || 1}</span>
        </div>
        <div className="grid-3">
          <div className="pill">
            <div className="k">Node 1 Current</div>
            <div className="v c-amber">{telemetry.espnow_curr_ok ? `${(telemetry.espnow_curr_a || 0).toFixed(2)} A` : 'WAIT'}</div>
          </div>
          <div className="pill">
            <div className="k">Node 2 Speed</div>
            <div className="v c-y">{telemetry.espnow_vel_ok ? `${(telemetry.espnow_vel_kmh || 0).toFixed(1)} km/h` : 'WAIT'}</div>
          </div>
          <div className="pill">
            <div className="k">θ̇ rad/s | θ°</div>
            <div className="v c-z">{(telemetry.espnow_omega || 0).toFixed(2)} | {(telemetry.espnow_theta || 0).toFixed(0)}°</div>
          </div>
        </div>
      </div>

      {/* 3. 18650 Battery (Strictly V & mV, NO percentage!) + Dual Thermal */}
      <div className="glass-card">
        <div className="card-hdr">
          <span>18650 Power &amp; Dual Thermal</span>
          <span style={{ color: '#38bdf8' }}>Raw V / mV (No %)</span>
        </div>
        <div className="grid-2" style={{ marginBottom: '6px' }}>
          <div className="pill">
            <div className="k">18650 Battery Voltage</div>
            <div className="v c-y">
              {telemetry.vbat_v.toFixed(3)} V{' '}
              <span style={{ fontSize: '10px', color: '#94a3b8' }}>({telemetry.vbat_mv} mV)</span>
            </div>
          </div>
          <div className="pill">
            <div className="k">Solar Input Bus</div>
            <div className="v c-amber">
              {telemetry.solar_mv} mV{' '}
              <span style={{ fontSize: '10px', color: '#94a3b8' }}>
                ({(telemetry.solar_mv / 1000).toFixed(2)} V)
              </span>
            </div>
          </div>
        </div>
        <div className="grid-3">
          <div className="pill">
            <div className="k">BMI160 Gyro Temp</div>
            <div className="v c-x">{telemetry.gyro_temp.toFixed(1)} °C</div>
          </div>
          <div className="pill">
            <div className="k">DS3231 RTC Temp</div>
            <div className="v c-z">{telemetry.rtc_temp.toFixed(2)} °C</div>
          </div>
          <div className="pill">
            <div className="k">Vibration RMS</div>
            <div className="v">{telemetry.vib.toFixed(3)} g</div>
          </div>
        </div>
      </div>

      {/* 2. Gyroscope Rates */}
      <div className="glass-card">
        <div className="card-hdr">
          <span>BMI160 Gyroscope Rates</span>
          <span>deg/s</span>
        </div>
        <div className="grid-3">
          <div className="pill">
            <div className="k c-x">Gx (Roll)</div>
            <div className="v">{telemetry.gx.toFixed(2)}</div>
          </div>
          <div className="pill">
            <div className="k c-y">Gy (Pitch)</div>
            <div className="v">{telemetry.gy.toFixed(2)}</div>
          </div>
          <div className="pill">
            <div className="k c-z">Gz (Yaw)</div>
            <div className="v">{telemetry.gz.toFixed(2)}</div>
          </div>
        </div>
        <MiniSvgChart
          xSeries={history.gx}
          ySeries={history.gy}
          zSeries={history.gz}
          minVal={-200}
          maxVal={200}
        />
      </div>

      {/* 3. Accelerometer Forces */}
      <div className="glass-card">
        <div className="card-hdr">
          <span>BMI160 Accelerometer Forces</span>
          <span>g-force</span>
        </div>
        <div className="grid-3">
          <div className="pill">
            <div className="k c-x">Ax (Lat)</div>
            <div className="v">{telemetry.ax.toFixed(3)}</div>
          </div>
          <div className="pill">
            <div className="k c-y">Ay (Long)</div>
            <div className="v">{telemetry.ay.toFixed(3)}</div>
          </div>
          <div className="pill">
            <div className="k c-z">Az (Vert)</div>
            <div className="v">{telemetry.az.toFixed(3)}</div>
          </div>
        </div>
        <MiniSvgChart
          xSeries={history.ax}
          ySeries={history.ay}
          zSeries={history.az}
          minVal={-2.2}
          maxVal={2.2}
        />
      </div>

      {/* 4. 32GB MicroSD Blackbox & Supabase Cloud Sync */}
      <div className="glass-card">
        <div className="card-hdr">
          <span>32GB MicroSD &amp; Supabase Sync</span>
          <span style={{ color: '#c084fc' }}>Session #{telemetry.boot}</span>
        </div>
        <div className="grid-3">
          <div className="pill">
            <div className="k">32GB MicroSD</div>
            <div className="v c-purple">
              {telemetry.sd_ok ? `OK (${telemetry.sd_kb} KB)` : 'READY'}
            </div>
          </div>
          <div className="pill">
            <div className="k">Supabase Cloud</div>
            <div className="v c-z">{telemetry.cloud} Rows</div>
          </div>
          <div className="pill">
            <div className="k">Stream Rate</div>
            <div className="v">{hz} Hz</div>
          </div>
        </div>
      </div>

      {/* 5. Parametric 11-Subsystem Hardware Self-Test (BIST) Live Matrix */}
      <div className="glass-card">
        <div className="card-hdr">
          <span>11-Sensor Boot &amp; Live Self-Test (BIST)</span>
          <span style={{ color: '#10b981' }}>kart_sessions.test</span>
        </div>
        <div className="grid-3">
          {[
            ['Wi-Fi / WS', bWifi], ['4G LTE', b4g], ['Multi-GNSS', bGnss],
            ['INA228 48V', bIna], ['Red SHT31', bSht], ['DS18B20', bDs18],
            ['BMI160 IMU', bImu], ['18650 Li-Ion', bBat], ['DS3231 RTC', bRtc],
            ['32GB SD', bSd], ['ESP-NOW 2N', bEn]
          ].map(([label, item]) => (
            <div className="pill" key={label}>
              <div className="k">{label}</div>
              <div className={`v ${item.ok ? 'c-y' : 'c-amber'}`} style={{ fontSize: '10.5px' }}>
                {item.st} {item.sh ? `(${item.sh})` : ''}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
