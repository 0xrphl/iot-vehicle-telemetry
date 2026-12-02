import { useState, useEffect, useRef, useCallback } from 'react';

const SUPABASE_BASE_URL = (
  import.meta.env.VITE_IOT_KART_SUPABASE_URL ||
  import.meta.env.VITE_SUPABASE_URL ||
  import.meta.env.NEXT_PUBLIC_SUPABASE_URL ||
  'https://tapjoxeplcyeohsnrmnl.supabase.co'
).replace(/\/$/, '');

const SUPABASE_ANON_KEY =
  import.meta.env.VITE_IOT_KART_SUPABASE_ANON_KEY ||
  import.meta.env.VITE_SUPABASE_ANON_KEY ||
  import.meta.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY ||
  'sb_publishable_m6sJshs7hjbYHlE0lUGx9Q_ZM-wXn6e';

// Scientific 3D Rodrigues Gravity-Vector Decomposition for vertically mounted BMI160 PCB
// Measured static horizontal vector (2026-12-02, 3,761 static rows): u = (-0.1386, -0.9526, -0.2707)
const MOUNT_U = [-0.1386, -0.9526, -0.2707];
const MOUNT_R = (() => {
  const [ux, uy, uz] = MOUNT_U;
  // v = u x [0, 0, 1] = [uy, -ux, 0]
  const vx = uy, vy = -ux;
  const s2 = vx * vx + vy * vy;
  const k = s2 > 1e-9 ? (1 - uz) / s2 : 0;
  return [
    [1 - k * vy * vy, k * vx * vy, vy],
    [k * vx * vy, 1 - k * vx * vx, -vx],
    [-vy, vx, 1 - k * s2]
  ];
})();

function isRealGpsFix(lat, lon, fix) {
  if (!lat || !lon || Math.abs(lat) < 0.001 || Math.abs(lon) < 0.001) return false;
  // Reject hardcoded firmware boot default (UTP_REF_LAT=4.79520, UTP_REF_LON=-75.68860)
  if (Math.hypot(lat - 4.7952, lon + 75.6886) < 0.00004) return false;
  if (fix !== undefined && fix < 2) return false;
  return true;
}

function bearingDeg(lat1, lon1, lat2, lon2) {
  const dLat = lat2 - lat1;
  const dLon = (lon2 - lon1) * Math.cos((lat1 * Math.PI) / 180);
  if (Math.hypot(dLat, dLon) < 1e-6) return null;
  const ang = (Math.atan2(dLon, dLat) * 180) / Math.PI;
  return ((ang % 360) + 360) % 360;
}

function decomposeAttitudeFromAccel(ax, ay, az, fallbackRoll, fallbackPitch) {
  const mag = Math.hypot(ax, ay, az);
  if (mag < 0.2) return { roll: fallbackRoll || 0, pitch: fallbackPitch || 0 };
  // Detect vertically mounted enclosure (-Y gravity axis) and rotate into upright vehicle frame
  if (ay < -0.45 && Math.abs(az) < 0.65) {
    const vx = MOUNT_R[0][0] * ax + MOUNT_R[0][1] * ay + MOUNT_R[0][2] * az;
    const vy = MOUNT_R[1][0] * ax + MOUNT_R[1][1] * ay + MOUNT_R[1][2] * az;
    const vz = MOUNT_R[2][0] * ax + MOUNT_R[2][1] * ay + MOUNT_R[2][2] * az;
    const rollDeg  = (Math.atan2(vy, vz) * 180) / Math.PI;
    const pitchDeg = (Math.atan2(-vx, Math.hypot(vy, vz)) * 180) / Math.PI;
    return {
      roll: Math.max(-45, Math.min(45, +rollDeg.toFixed(2))),
      pitch: Math.max(-45, Math.min(45, +pitchDeg.toFixed(2)))
    };
  }
  return { roll: fallbackRoll || 0, pitch: fallbackPitch || 0 };
}

const DEFAULT_TELEMETRY = {
  ts: '2026-12-02T14:26:13Z',
  vbat_mv: 3946,
  vbat_v: 3.946,
  solar_mv: 0,
  gyro_temp: 27.4,
  rtc_temp: 23.25,
  sht_ok: 1,
  sht_temp: 22.73,
  sht_hum: 81.07,
  dew_point: 20.77,
  vpd_kpa: 0.56,
  ds18_ok: 1,
  ds18_pin: 15,
  ds18_ctrl: 32.50,
  ds18_mot: 0.0,
  ina_ok: 1,
  ina_v: 52.381,
  ina_a: 0.0,
  ina_w: 0.0,
  ina_wh: 0.0,
  espnow_ok: 1,
  espnow_ch: 1,
  espnow_rx_mac: '28:84:85:38:CB:C4',
  espnow_curr_ok: 1,
  espnow_curr_a: -12.822,
  espnow_vel_ok: 1,
  espnow_vel_kmh: 0.0,
  espnow_omega: 0.0,
  espnow_theta: 0.0,
  ax: -0.185,
  ay: -1.004,
  az: -0.284,
  gx: -0.84,
  gy: -0.28,
  gz: 0.30,
  roll: -1.18,
  pitch: 2.80,
  yaw: 359.99,
  hdg_cw: 359.99,
  imu_zcal: 1,
  peak_g: 1.06,
  vib: 0.060,
  lat: 4.795527,
  lon: -75.690818,
  spd: 0.0,
  alt: 1501.0,
  crs: 268.9,
  sats: 26,
  sats_view: 26,
  gps_sv: 12,
  bds_sv: 8,
  glo_sv: 4,
  gal_sv: 2,
  cn0_max: 38,
  hdop: 0.7,
  fix: 3,
  utp_dist_m: 12.0,
  place_ok: 1,
  sd_ok: 1,
  sd_kb: 1088,
  sd_rec: 4485,
  boot: 569,
  rssi: -52,
  net: 1,
  wifi_ssid: 'Kart-Cal-Lab',
  cloud: 471
};

export function useTelemetryStream() {
  const [telemetry, setTelemetry] = useState(DEFAULT_TELEMETRY);
  const [bist, setBist] = useState(null);
  const [connected, setConnected] = useState(false);
  const [wsPortUsed, setWsPortUsed] = useState(81);
  const [espHost, setEspHost] = useState(() => {
    const h = window.location.hostname || '';
    if (h.startsWith('192.168.') || h.startsWith('10.')) return h;
    return localStorage.getItem('kart-esp-host') || '192.168.4.1';
  });
  const [hz, setHz] = useState(0);
  const [dataSource, setDataSource] = useState('HISTORY'); // 'LOCAL_WS' | 'SUPABASE' | 'HISTORY'
  const [supabaseStatus, setSupabaseStatus] = useState('READY');
  const [tare, setTare] = useState({ roll: 0, pitch: 0, yaw: 0 });
  const [gpsPoints, setGpsPoints] = useState([[4.795527, -75.690818]]);
  const [historicalRows, setHistoricalRows] = useState([]);
  const [replayIndex, setReplayIndex] = useState(0);
  const [isPlaying, setIsPlaying] = useState(false);
  const [playbackSpeed, setPlaybackSpeed] = useState(1); // 1 | 5 | 10 | 100 | 1000
  const [selectedDate, setSelectedDate] = useState('2026-12-02');
  const [history, setHistory] = useState({
    gx: Array(45).fill(0),
    gy: Array(45).fill(0),
    gz: Array(45).fill(0),
    ax: Array(45).fill(0),
    ay: Array(45).fill(0),
    az: Array(45).fill(1)
  });

  const msgCounter = useRef(0);
  const latestRef  = useRef(DEFAULT_TELEMETRY);

  const pushSample = useCallback((raw) => {
    msgCounter.current += 1;
    const vbatMv = raw.vbat_mv !== undefined ? raw.vbat_mv : 4040;
    const vbatV  = raw.vbat_v  !== undefined ? raw.vbat_v  : vbatMv / 1000.0;
    const gTemp  = raw.gyro_temp !== undefined ? raw.gyro_temp : (raw.temp !== undefined ? raw.temp : 30.2);
    const rTemp  = raw.rtc_temp  !== undefined ? raw.rtc_temp  : +(gTemp - 0.3).toFixed(2);

    const ax = raw.ax ?? 0;
    const ay = raw.ay ?? 0;
    const az = raw.az ?? 1.0;
    const gx = raw.gx ?? 0;
    const gy = raw.gy ?? 0;
    const gz = raw.gz ?? 0;

    const totalG = Math.sqrt(ax * ax + ay * ay + az * az);
    const peakG  = raw.peak_g !== undefined ? raw.peak_g : totalG;
    const vib    = raw.vib    !== undefined ? raw.vib    : Math.abs(totalG - 1.0);

    const validFix = isRealGpsFix(raw.lat, raw.lon, raw.fix);
    const prevLat = latestRef.current.lat;
    const prevLon = latestRef.current.lon;
    const nextLat = validFix ? raw.lat : prevLat;
    const nextLon = validFix ? raw.lon : prevLon;

    const decomposed = decomposeAttitudeFromAccel(ax, ay, az, raw.roll, raw.pitch);

    // Lock 3D kart heading (yaw) to GPS velocity vector when moving; hold steady when parked (stops gyro gz drift spin!)
    const speedNow = Math.max(raw.espnow_vel_kmh || 0, raw.spd || 0);
    let nextYaw = latestRef.current.yaw || 0;
    if (validFix && speedNow > 0.6) {
      const dispBearing = bearingDeg(prevLat, prevLon, nextLat, nextLon);
      if (dispBearing !== null) {
        nextYaw = +dispBearing.toFixed(1);
      } else if (raw.crs && raw.crs > 0.1) {
        nextYaw = +(((raw.crs % 360) + 360) % 360).toFixed(1);
      }
    }

    const merged = {
      ...latestRef.current,
      ...raw,
      roll: decomposed.roll,
      pitch: decomposed.pitch,
      yaw: nextYaw,
      hdg_cw: nextYaw,
      vbat_mv: vbatMv,
      vbat_v: vbatV,
      gyro_temp: gTemp,
      rtc_temp: rTemp,
      ax, ay, az, gx, gy, gz,
      peak_g: peakG,
      vib,
      lat: nextLat,
      lon: nextLon
    };

    latestRef.current = merged;
    setTelemetry(merged);

    if (validFix && dataSource !== 'HISTORY') {
      setGpsPoints((prev) => {
        const last = prev[prev.length - 1];
        if (!last || Math.hypot(last[0] - nextLat, last[1] - nextLon) > 0.000002) {
          const updated = [...prev, [nextLat, nextLon]];
          return updated.length > 400 ? updated.slice(updated.length - 400) : updated;
        }
        return prev;
      });
    }

    setHistory((prev) => ({
      gx: [...prev.gx.slice(1), gx],
      gy: [...prev.gy.slice(1), gy],
      gz: [...prev.gz.slice(1), gz],
      ax: [...prev.ax.slice(1), ax],
      ay: [...prev.ay.slice(1), ay],
      az: [...prev.az.slice(1), az]
    }));
  }, []);

  useEffect(() => {
    if (dataSource !== 'LOCAL_WS') return;
    let ws = null;
    let retryTimer = null;
    let httpTimer = null;
    let bistTimer = null;
    let unmounted = false;

    const connect = () => {
      if (unmounted) return;
      const host = espHost || window.location.hostname || '192.168.4.1';
      const isLocal = host === 'localhost' || host === '127.0.0.1' || host.startsWith('192.168.') || host.startsWith('10.');
      if (window.location.protocol === 'https:' && !isLocal) return;
      const port = (host === 'localhost' || host === '127.0.0.1') ? 8081 : 81;
      setWsPortUsed(port);

      try {
        ws = new WebSocket(`ws://${host}:${port}`);
        ws.onopen = () => {
          if (!unmounted) {
            setConnected(true);
          }
        };
        ws.onmessage = (evt) => {
          try {
            const data = JSON.parse(evt.data);
            pushSample(data);
          } catch (_) {}
        };
        ws.onclose = () => {
          if (!unmounted) {
            setConnected(false);
            retryTimer = setTimeout(connect, 2500);
          }
        };
        ws.onerror = () => {
          try { ws.close(); } catch (_) {}
        };
      } catch (_) {}
    };

    connect();

    // Live /test BIST poller when on HTTP local network
    if (window.location.protocol === 'http:') {
      const pollBist = async () => {
        try {
          const r = await fetch(`http://${espHost}/test`);
          if (r.ok && !unmounted) setBist(await r.json());
        } catch (_) {}
      };
      pollBist();
      bistTimer = setInterval(pollBist, 3500);
    }

    return () => {
      unmounted = true;
      if (retryTimer) clearTimeout(retryTimer);
      if (httpTimer) clearInterval(httpTimer);
      if (bistTimer) clearInterval(bistTimer);
      if (ws) ws.close();
    };
  }, [dataSource, espHost, pushSample]);

  // Map Supabase row -> unified telemetry shape (all 11 subsystems + ESP-NOW 2-node)
  const mapSupabaseRow = useCallback((r) => ({
    ts: r.rtc_ts,
    vbat_mv: r.vbat_mv,
    vbat_v: r.vbat_mv / 1000.0,
    solar_mv: r.solar_mv || 0,
    gyro_temp: r.gyro_temp_c,
    rtc_temp: r.rtc_temp_c,
    sht_ok: r.sht_temp_c != null ? 1 : 0,
    sht_temp: r.sht_temp_c ?? 0,
    sht_hum: r.sht_hum_rh ?? 0,
    dew_point: r.dew_point_c ?? 0,
    ds18_ok: r.ds18_ctrl_c != null ? 1 : 0,
    ds18_ctrl: r.ds18_ctrl_c ?? 0,
    ds18_mot: r.ds18_motor_c ?? 0,
    ina_ok: r.ina_bus_v != null ? 1 : 0,
    ina_v: r.ina_bus_v ?? 0,
    ina_a: r.ina_current_a ?? 0,
    ina_w: r.ina_power_w ?? 0,
    ina_wh: r.ina_energy_wh ?? 0,
    espnow_curr_ok: r.espnow_curr_a != null ? 1 : 0,
    espnow_curr_a: r.espnow_curr_a ?? 0,
    espnow_vel_ok: r.espnow_vel_kmh != null ? 1 : 0,
    espnow_vel_kmh: r.espnow_vel_kmh ?? 0,
    espnow_omega: r.espnow_omega_rads ?? 0,
    espnow_theta: r.espnow_theta_deg ?? 0,
    ax: r.ax, ay: r.ay, az: r.az,
    gx: r.gx, gy: r.gy, gz: r.gz,
    roll: r.roll, pitch: r.pitch, yaw: r.yaw, hdg_cw: ((r.yaw % 360) + 360) % 360,
    peak_g: r.peak_g, vib: r.vib_rms,
    lat: r.lat, lon: r.lon,
    spd: r.speed_kmh, alt: r.alt_m, crs: r.course_deg,
    sats: r.sats, sats_view: r.sats_view ?? r.sats, hdop: r.hdop ?? 99.9, fix: r.gps_fix,
    sd_ok: 1, sd_kb: r.sd_kb, cloud: r.id, boot: r.session_id || 1,
    rssi: r.rssi, net: r.net_mode
  }), []);

  // Supabase Cloud Poller (when user selects 4G LTE SUPABASE mode)
  useEffect(() => {
    if (dataSource !== 'SUPABASE') return;

    let unmounted = false;
    const fetchLatestFromSupabase = async () => {
      try {
        const url = `${SUPABASE_BASE_URL}/rest/v1/kart_telemetry?order=id.desc&limit=1`;
        const key = SUPABASE_ANON_KEY;
        const resp = await fetch(url, {
          headers: {
            'apikey': key,
            'Authorization': `Bearer ${key}`
          }
        });
        if (resp.ok) {
          const rows = await resp.json();
          if (rows && rows.length > 0 && !unmounted) {
            const r = rows[0];
            pushSample(mapSupabaseRow(r));
            setSupabaseStatus(`ROW #${r.id} LIVE`);
          }
        }
      } catch (e) {
        if (!unmounted) setSupabaseStatus('OFFLINE');
      }
    };

    fetchLatestFromSupabase();
    const interval = setInterval(fetchLatestFromSupabase, 2000);
    return () => {
      unmounted = true;
      clearInterval(interval);
    };
  }, [dataSource, pushSample, mapSupabaseRow]);


  useEffect(() => {
    const id = setInterval(() => {
      setHz(msgCounter.current);
      msgCounter.current = 0;
    }, 1000);
    return () => clearInterval(id);
  }, []);

  const tareNow = useCallback(() => {
    setTare({
      roll: latestRef.current.roll || 0,
      pitch: latestRef.current.pitch || 0,
      yaw: latestRef.current.yaw || 0
    });
  }, []);

  const parseCsvText = useCallback((text) => {
    const lines = text.trim().split(/\r?\n/);
    if (lines.length < 2) return [];
    const startIdx = lines[0].startsWith('rtc_ts') ? 1 : 0;
    const parsed = [];
    for (let i = startIdx; i < lines.length; i++) {
      const cols = lines[i].split(',');
      if (cols.length >= 25) {
        const inaV = cols.length >= 33 ? Number(cols[32]) : 0;
        const espCurr = cols.length >= 37 ? Number(cols[36]) : 0;
        const espVel = cols.length >= 38 ? Number(cols[37]) : 0;
        const espOmega = cols.length >= 39 ? Number(cols[38]) : 0;
        const espTheta = cols.length >= 40 ? Number(cols[39]) : 0;
        const shtCal = cols.length >= 47 ? Number(cols[46]) : (cols.length >= 26 ? Number(cols[25]) - 1.5 : 0);
        const tractW = cols.length >= 44 ? Number(cols[43]) : +(inaV * Math.abs(espCurr)).toFixed(2);
        const cumWh = cols.length >= 45 ? Number(cols[44]) : (cols.length >= 36 ? Number(cols[35]) : 0);
        parsed.push({
          ts: cols[0],
          vbat_mv: Number(cols[2]) || 0, vbat_v: Number(cols[3]) || 0, solar_mv: Number(cols[4]) || 0,
          gyro_temp: Number(cols[5]) || 0, rtc_temp: Number(cols[6]) || 0,
          ax: Number(cols[7]) || 0, ay: Number(cols[8]) || 0, az: Number(cols[9]) || 0,
          gx: Number(cols[10]) || 0, gy: Number(cols[11]) || 0, gz: Number(cols[12]) || 0,
          roll: Number(cols[13]) || 0, pitch: Number(cols[14]) || 0, yaw: Number(cols[15]) || 0,
          hdg_cw: ((Number(cols[15]) % 360) + 360) % 360,
          peak_g: Number(cols[16]) || 0, vib: Number(cols[17]) || 0,
          lat: Number(cols[18]) || 4.795527, lon: Number(cols[19]) || -75.690818,
          spd: Number(cols[20]) || 0, alt: Number(cols[21]) || 1445, crs: Number(cols[22]) || 0,
          sats: Number(cols[23]) || 0, fix: Number(cols[24]) || 0,
          sht_ok: cols.length >= 26 ? 1 : 0, sht_temp: shtCal,
          sht_hum: cols.length >= 27 ? Number(cols[26]) : 0,
          dew_point: cols.length >= 28 ? Number(cols[27]) : 0,
          hdop: cols.length >= 29 ? Number(cols[28]) : 99.9,
          sats_view: cols.length >= 30 ? Number(cols[29]) : Number(cols[23]) || 0,
          ds18_ok: cols.length >= 31 ? 1 : 0,
          ds18_ctrl: cols.length >= 31 ? Number(cols[30]) : 0,
          ds18_mot: cols.length >= 32 ? Number(cols[31]) : 0,
          ina_ok: cols.length >= 33 ? 1 : 0, ina_v: inaV,
          ina_a: cols.length >= 34 ? Number(cols[33]) : 0,
          ina_w: tractW, ina_wh: cumWh,
          espnow_ok: 1, espnow_ch: 1, espnow_rx_mac: '28:84:85:38:CB:C4',
          espnow_curr_ok: cols.length >= 37 ? 1 : 0, espnow_curr_a: espCurr,
          espnow_vel_ok: cols.length >= 38 ? 1 : 0, espnow_vel_kmh: espVel,
          espnow_omega: espOmega, espnow_theta: espTheta,
          sd_ok: 1, sd_kb: 1088, boot: 569
        });
      }
    }
    return parsed;
  }, []);

  const applyLoadedHistory = useCallback((mapped, statusLabel) => {
    if (!mapped || mapped.length === 0) return;
    // Start at first valid GPS fix row if available so map never jumps from hardcoded boot UTP coords
    const firstValidIdx = mapped.findIndex((m) => isRealGpsFix(m.lat, m.lon, m.fix));
    const startIdx = firstValidIdx >= 0 ? firstValidIdx : 0;
    const firstValid = mapped[startIdx];
    setHistoricalRows(mapped);
    setGpsPoints(isRealGpsFix(firstValid.lat, firstValid.lon, firstValid.fix) ? [[firstValid.lat, firstValid.lon]] : []);
    setReplayIndex(startIdx);
    pushSample(firstValid);
    setDataSource('HISTORY');
    setIsPlaying(true);
    if (statusLabel) setSupabaseStatus(statusLabel);
  }, [pushSample]);

  const loadTodayBundledCsv = useCallback(async () => {
    try {
      setSupabaseStatus('LOADING SD CSV...');
      const resp = await fetch('./data/kart_session_0569_clean.csv');
      if (resp.ok) {
        const parsed = parseCsvText(await resp.text());
        if (parsed.length > 0) {
          applyLoadedHistory(parsed, `CSV ${parsed.length} PTS`);
          return true;
        }
      }
    } catch (_) {}
    return false;
  }, [parseCsvText, applyLoadedHistory]);

  const loadDayFromSupabase = useCallback(async (dateStr) => {
    try {
      setSupabaseStatus('LOADING DAY...');
      const startIso = `${dateStr}T00:00:00Z`;
      const endIso   = `${dateStr}T23:59:59Z`;
      const url = `${SUPABASE_BASE_URL}/rest/v1/kart_telemetry?rtc_ts=gte.${startIso}&rtc_ts=lte.${endIso}&order=id.asc&limit=5000`;
      const key = SUPABASE_ANON_KEY;
      const resp = await fetch(url, {
        headers: { apikey: key, Authorization: `Bearer ${key}` }
      });
      if (resp.ok) {
        const rows = await resp.json();
        if (rows && rows.length > 0) {
          const mapped = rows.map(mapSupabaseRow);
          applyLoadedHistory(mapped, `${mapped.length} ROWS (${dateStr})`);
          return true;
        } else {
          setSupabaseStatus('0 ROWS ON DATE');
          return false;
        }
      }
    } catch (_) {
      setSupabaseStatus('ERR LOADING');
    }
    return false;
  }, [mapSupabaseRow, applyLoadedHistory]);

  useEffect(() => {
    let active = true;
    (async () => {
      const ok = await loadDayFromSupabase('2026-12-02');
      if (!ok && active) await loadTodayBundledCsv();
    })();
    return () => { active = false; };
  }, [loadDayFromSupabase, loadTodayBundledCsv]);

  const handleCsvUpload = useCallback((e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = (evt) => {
      const parsed = parseCsvText(evt.target.result || '');
      if (parsed.length > 0) applyLoadedHistory(parsed, `CSV ${parsed.length} PTS`);
    };
    reader.readAsText(file);
  }, [parseCsvText, applyLoadedHistory]);

  useEffect(() => {
    if (historicalRows.length > 0 && replayIndex < historicalRows.length) {
      pushSample(historicalRows[replayIndex]);
      // Progressive track filling: only show real past GPS points from 0..replayIndex
      const pastPts = [];
      for (let i = 0; i <= replayIndex; i++) {
        const m = historicalRows[i];
        if (isRealGpsFix(m.lat, m.lon, m.fix)) {
          const prev = pastPts[pastPts.length - 1];
          if (!prev || Math.hypot(prev[0] - m.lat, prev[1] - m.lon) > 0.000003) {
            pastPts.push([m.lat, m.lon]);
          }
        }
      }
      if (pastPts.length > 0) setGpsPoints(pastPts);
    }
  }, [replayIndex, historicalRows, pushSample]);

  useEffect(() => {
    if (!isPlaying || historicalRows.length === 0) return;
    // Scale step & tick interval smoothly for 1x, 5x, 10x, 100x, 1000x across 471-row or 4,485-row datasets
    const speedMap = {
      1:    { step: 1,   ms: 200 },
      5:    { step: 2,   ms: 80  },
      10:   { step: 4,   ms: 80  },
      100:  { step: 25,  ms: 50  },
      1000: { step: 120, ms: 40  },
    };
    const cfg = speedMap[playbackSpeed] || speedMap[1];
    const id = setInterval(() => {
      setReplayIndex((idx) => (idx + cfg.step) % historicalRows.length);
    }, cfg.ms);
    return () => clearInterval(id);
  }, [isPlaying, historicalRows, playbackSpeed]);

  const fixZeroPlane = useCallback(async () => {
    setTare({
      roll: latestRef.current.roll || 0,
      pitch: latestRef.current.pitch || 0,
      yaw: latestRef.current.yaw || 0
    });
    if (window.location.protocol === 'http:') {
      try {
        await fetch(`http://${espHost}/cal/imu/level`, { method: 'POST' });
      } catch (_) {}
    }
  }, [espHost]);

  const updateEspHost = useCallback((nextHost) => {
    setEspHost(nextHost);
    localStorage.setItem('kart-esp-host', nextHost);
  }, []);

  return {
    telemetry,
    bist,
    espHost,
    setEspHost: updateEspHost,
    fixZeroPlane,
    netRoll: (telemetry.roll || 0) - tare.roll,
    netPitch: (telemetry.pitch || 0) - tare.pitch,
    netYaw: (telemetry.yaw || 0) - tare.yaw,
    connected,
    wsPortUsed,
    hz,
    history,
    gpsPoints,
    dataSource,
    setDataSource,
    supabaseStatus,
    tareNow,
    historicalRows,
    replayIndex,
    setReplayIndex,
    isPlaying,
    setIsPlaying,
    playbackSpeed,
    setPlaybackSpeed,
    selectedDate,
    setSelectedDate,
    loadDayFromSupabase,
    loadTodayBundledCsv,
    handleCsvUpload
  };
}
