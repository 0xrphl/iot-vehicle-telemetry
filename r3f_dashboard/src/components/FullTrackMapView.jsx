import React, { useEffect, useRef, useState } from 'react';
import L from 'leaflet';
import { Canvas } from '@react-three/fiber';
import { DeltaKartAssembly } from '../assets/kart/DeltaKartAssembly';

export function FullTrackMapView({
  telemetry,
  gpsPoints,
  roll,
  pitch,
  yaw,
  historicalRows,
  replayIndex = 0,
  setReplayIndex,
  isPlaying = false,
  setIsPlaying,
  playbackSpeed = 1,
  setPlaybackSpeed,
  selectedDate = '2026-12-02',
  loadDayFromSupabase,
  loadTodayBundledCsv
}) {
  const mapDivRef = useRef(null);
  const mapInstance = useRef(null);
  const polylineRef = useRef(null);
  const markerRef = useRef(null);
  const pointsLayer = useRef(null);
  const [followKart, setFollowKart] = useState(true);
  const followRef = useRef(true);
  followRef.current = followKart;

  useEffect(() => {
    if (!mapDivRef.current || mapInstance.current) return;

    const map = L.map(mapDivRef.current, {
      center: [telemetry.lat, telemetry.lon],
      zoom: 19,
      minZoom: 13,
      maxZoom: 22,
      zoomControl: false,
      scrollWheelZoom: true,
      doubleClickZoom: true,
      touchZoom: true
    });

    L.control.zoom({ position: 'bottomleft' }).addTo(map);
    map.on('dragstart', () => setFollowKart(false));

    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 22,
      maxNativeZoom: 19
    }).addTo(map);

    polylineRef.current = L.polyline([], {
      color: '#38bdf8',
      weight: 4.5,
      opacity: 0.92
    }).addTo(map);

    pointsLayer.current = L.layerGroup().addTo(map);

    markerRef.current = L.circleMarker([telemetry.lat, telemetry.lon], {
      radius: 8,
      color: '#f43f5e',
      fillColor: '#38bdf8',
      fillOpacity: 1,
      weight: 2.5
    }).addTo(map);

    mapInstance.current = map;
    return () => {
      map.remove();
      mapInstance.current = null;
    };
  }, []);

  useEffect(() => {
    const map = mapInstance.current;
    if (!map || !polylineRef.current || !markerRef.current) return;

    polylineRef.current.setLatLngs(gpsPoints);
    markerRef.current.setLatLng([telemetry.lat, telemetry.lon]);

    if (pointsLayer.current) {
      pointsLayer.current.clearLayers();
      const stride = Math.max(1, Math.floor(gpsPoints.length / 120));
      gpsPoints.forEach((pt, idx) => {
        if (idx % stride !== 0 && idx !== gpsPoints.length - 1) return;
        L.circleMarker(pt, {
          radius: idx === gpsPoints.length - 1 ? 5 : 2.5,
          color: '#38bdf8',
          fillColor: '#0284c7',
          fillOpacity: 0.85,
          weight: 1.2
        }).addTo(pointsLayer.current);
      });
    }

    if (followRef.current) {
      map.panTo([telemetry.lat, telemetry.lon], { animate: false });
    }
  }, [telemetry.lat, telemetry.lon, gpsPoints]);

  const handleCenter = () => {
    setFollowKart(true);
    if (mapInstance.current) {
      mapInstance.current.setView([telemetry.lat, telemetry.lon], 19, { animate: true });
    }
  };

  return (
    <div style={{ flex: 1, padding: '10px', display: 'flex', flexDirection: 'column', gap: '6px' }}>
      <div className="glass-stage" style={{ width: '100%', flex: 1 }}>
        <div className="stage-badge" style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <span>VIEW 3: FULL-SCREEN GPS TRACK + 3D KART (ZOOM 13–22)</span>
          <span className="sub">Progressive Track | {gpsPoints.length} Real GNSS Pts</span>
          <button
            className="btn"
            style={{ padding: '2px 7px', fontSize: '10px', pointerEvents: 'auto', background: followKart ? '#0284c7' : '#334155', color: '#fff' }}
            onClick={() => setFollowKart((f) => !f)}
          >
            {followKart ? '🔒 Follow' : '🔓 Free Zoom'}
          </button>
          <button
            className="btn"
            style={{ padding: '2px 7px', fontSize: '10px', pointerEvents: 'auto', background: '#059669', color: '#fff' }}
            onClick={handleCenter}
          >
            📍 Center
          </button>
        </div>

        <div ref={mapDivRef} className="leaflet-map-box" />

        {/* Compact 3D R3F Kart Overlaid Directly Over GPS Point (zero pointer blocking!) */}
        <div className="r3f-map-overlay">
          <Canvas gl={{ alpha: true }} style={{ pointerEvents: 'none' }} camera={{ position: [0, 4.8, -3.6], fov: 38 }}>
            <ambientLight intensity={0.95} />
            <directionalLight position={[3, 8, 3]} intensity={1.6} color="#38bdf8" />
            <directionalLight position={[-3, 4, -3]} intensity={0.9} color="#f43f5e" />
            <DeltaKartAssembly
              roll={roll}
              pitch={pitch}
              yaw={yaw}
              gz={telemetry.gz}
              speedKmh={telemetry.espnow_vel_kmh || telemetry.spd || 0}
              omegaRads={telemetry.espnow_omega || 0}
              scale={0.34}
            />
          </Canvas>
        </div>

        {/* Picture-in-Picture 3D R3F Chase Cam in Top-Right Corner */}
        <div
          style={{
            position: 'absolute',
            top: '14px',
            right: '14px',
            width: '320px',
            height: '215px',
            zIndex: 25,
            background: 'rgba(9, 13, 24, 0.86)',
            backdropFilter: 'blur(12px)',
            border: '1px solid rgba(56, 189, 248, 0.4)',
            borderRadius: '12px',
            overflow: 'hidden',
            boxShadow: '0 10px 30px rgba(0,0,0,0.65)'
          }}
        >
          <div style={{ position: 'absolute', top: '8px', left: '10px', fontSize: '10px', fontWeight: 800, color: '#38bdf8', zIndex: 5 }}>
            3D CHASE CAM (UPRIGHT GRAVITY DECOMPOSED)
          </div>
          <Canvas camera={{ position: [0, 1.4, -2.6], fov: 45 }}>
            <ambientLight intensity={0.9} />
            <directionalLight position={[3, 6, 3]} intensity={1.5} color="#38bdf8" />
            <DeltaKartAssembly
              roll={roll}
              pitch={pitch}
              yaw={yaw}
              gz={telemetry.gz}
              speedKmh={telemetry.espnow_vel_kmh || telemetry.spd || 0}
              omegaRads={telemetry.espnow_omega || 0}
              scale={0.82}
            />
          </Canvas>
        </div>

        <div className="gps-telemetry-bar">
          <div className="hud-glass">
            <div className="lbl">LilyGO GPS Coordinates</div>
            <div><span className="val" style={{ fontSize: '13px' }}>{telemetry.lat.toFixed(6)}, {telemetry.lon.toFixed(6)}</span></div>
          </div>
          <div className="hud-glass">
            <div className="lbl">Wheel / GNSS Speed</div>
            <div><span className="val c-y">{(telemetry.espnow_vel_kmh || telemetry.spd || 0).toFixed(1)}</span><span className="unit">km/h (Hdg {yaw.toFixed(0)}°)</span></div>
          </div>
          <div className="hud-glass">
            <div className="lbl">48V Bus / 18650</div>
            <div><span className="val c-amber">{(telemetry.ina_v || 0).toFixed(2)} V</span><span className="unit">· {telemetry.vbat_v.toFixed(2)}V</span></div>
          </div>
          <div className="hud-glass">
            <div className="lbl">DS18 Ctrl / SHT31 Cal</div>
            <div><span className="val c-x">{(telemetry.ds18_ctrl || 0).toFixed(1)}°C</span><span className="unit">/ {(telemetry.sht_temp || 0).toFixed(1)}°C</span></div>
          </div>
        </div>
      </div>

      {historicalRows && historicalRows.length > 0 && setIsPlaying && (
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px', padding: '5px 14px', background: 'rgba(15,23,42,0.95)', borderRadius: '8px', border: '1px solid rgba(56,189,248,0.28)', fontSize: '11px' }}>
          <button className="btn active" style={{ padding: '3px 10px', fontSize: '10px' }} onClick={() => setIsPlaying((p) => !p)}>
            {isPlaying ? '⏸ PAUSE' : '▶ PLAY'}
          </button>
          {setPlaybackSpeed && (
            <div style={{ display: 'flex', gap: '2px', background: '#090d16', padding: '2px', borderRadius: '6px', border: '1px solid #334155' }}>
              {[1, 5, 10, 100, 1000].map((sp) => (
                <button
                  key={sp}
                  className={`btn ${playbackSpeed === sp ? 'active' : ''}`}
                  style={{ padding: '2px 6px', fontSize: '9.5px', borderRadius: '4px' }}
                  onClick={() => setPlaybackSpeed(sp)}
                >
                  {sp}x
                </button>
              ))}
            </div>
          )}
          {loadDayFromSupabase && (
            <button className="btn" style={{ padding: '3px 9px', fontSize: '10px' }} onClick={() => loadDayFromSupabase(selectedDate)}>
              SUPABASE {selectedDate}
            </button>
          )}
          {loadTodayBundledCsv && (
            <button className="btn" style={{ padding: '3px 9px', fontSize: '10px' }} onClick={loadTodayBundledCsv}>
              SD CSV (4,485 PTS)
            </button>
          )}
          <input
            type="range"
            min={0}
            max={Math.max(0, historicalRows.length - 1)}
            value={replayIndex}
            onChange={(e) => setReplayIndex(Number(e.target.value))}
            style={{ flex: 1, accentColor: '#38bdf8' }}
          />
          <span style={{ color: '#67e8f9', fontFamily: 'monospace', fontWeight: 700 }}>
            {replayIndex + 1} / {historicalRows.length} · {telemetry.ts}
          </span>
        </div>
      )}
    </div>
  );
}
