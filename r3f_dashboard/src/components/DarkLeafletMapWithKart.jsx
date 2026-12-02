import React, { useEffect, useRef, useState } from 'react';
import L from 'leaflet';
import { Canvas } from '@react-three/fiber';
import { DeltaKartAssembly } from '../assets/kart/DeltaKartAssembly';

export function DarkLeafletMapWithKart({ telemetry, gpsPoints, roll, pitch, yaw }) {
  const mapDivRef = useRef(null);
  const mapInstance = useRef(null);
  const polylineRef = useRef(null);
  const markerRef = useRef(null);
  const accCircleRef = useRef(null);
  const pointLayerGroup = useRef(null);
  const [followKart, setFollowKart] = useState(true);
  const followRef = useRef(true);
  followRef.current = followKart;

  const handlePingGps = () => {
    const map = mapInstance.current;
    if (!map) return;
    setFollowKart(true);
    map.setView([telemetry.lat, telemetry.lon], 18, { animate: true });
    L.circleMarker([telemetry.lat, telemetry.lon], {
      radius: 14,
      color: '#10b981',
      fillColor: '#10b981',
      fillOpacity: 0.22,
      weight: 2
    }).addTo(pointLayerGroup.current || map);
  };

  // Initialize Dark-Mode Leaflet Map once with full Zoom In / Zoom Out controls
  useEffect(() => {
    if (!mapDivRef.current || mapInstance.current) return;

    const map = L.map(mapDivRef.current, {
      center: [telemetry.lat, telemetry.lon],
      zoom: 18,
      minZoom: 13,
      maxZoom: 20,
      zoomControl: false,
      scrollWheelZoom: true,
      doubleClickZoom: true,
      touchZoom: true
    });

    L.control.zoom({ position: 'topright' }).addTo(map);
    map.on('dragstart', () => setFollowKart(false));

    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 20,
      maxNativeZoom: 19,
      attribution: '&copy; OpenStreetMap contributors'
    }).addTo(map);

    polylineRef.current = L.polyline([], {
      color: '#38bdf8',
      weight: 3.5,
      opacity: 0.9
    }).addTo(map);

    pointLayerGroup.current = L.layerGroup().addTo(map);

    // UTP Campus Geodetic Benchmark Reference Marker
    L.circleMarker([4.79520, -75.68860], {
      radius: 6,
      color: '#f59e0b',
      fillColor: '#f59e0b',
      fillOpacity: 0.35,
      weight: 2
    }).addTo(map).bindTooltip('UTP Benchmark (4.79520, -75.68860)');

    accCircleRef.current = L.circle([telemetry.lat, telemetry.lon], {
      radius: 15,
      color: '#38bdf8',
      fillOpacity: 0.10,
      weight: 1
    }).addTo(map);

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

  // Update Leaflet GPS points trail & active position marker
  useEffect(() => {
    const map = mapInstance.current;
    if (!map || !polylineRef.current || !markerRef.current) return;

    polylineRef.current.setLatLngs(gpsPoints);
    markerRef.current.setLatLng([telemetry.lat, telemetry.lon]);
    if (accCircleRef.current) {
      accCircleRef.current.setLatLng([telemetry.lat, telemetry.lon]);
      accCircleRef.current.setRadius(Math.min(120, Math.max(4, (telemetry.hdop || 2.5) * 4)));
    }

    // Render individual GPS breadcrumb points along the path
    if (pointLayerGroup.current) {
      pointLayerGroup.current.clearLayers();
      const recentPts = gpsPoints.slice(-30);
      recentPts.forEach((pt, idx) => {
        L.circleMarker(pt, {
          radius: idx === recentPts.length - 1 ? 5 : 2.5,
          color: '#38bdf8',
          fillColor: '#0284c7',
          fillOpacity: 0.75,
          weight: 1
        }).addTo(pointLayerGroup.current);
      });
    }

    if (followRef.current) {
      map.panTo([telemetry.lat, telemetry.lon], { animate: false });
    }
  }, [telemetry.lat, telemetry.lon, gpsPoints]);

  return (
    <div className="glass-stage">
      <div className="stage-badge" style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
        <span>DARK LEAFLET GPS + 3D KART</span>
        <span className="sub">
          {telemetry.fix >= 2
            ? `${telemetry.fix}D GNSS (${telemetry.sats}/${telemetry.sats_view || telemetry.sats} SV · HDOP ${(telemetry.hdop || 1).toFixed(1)})`
            : `SCANNING (${telemetry.sats_view || 0} SV · ${telemetry.cn0_max || 0} dBHz)`}
        </span>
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
          onClick={handlePingGps}
        >
          📍 Center
        </button>
      </div>

      {/* Dark-Mode Leaflet Map Container */}
      <div ref={mapDivRef} className="leaflet-map-box" />

      {/* Transparent React Three Fiber 3D Canvas Overlaid Directly Over GPS Coordinate (Compact Scale) */}
      <div className="r3f-map-overlay">
        <Canvas gl={{ alpha: true }} camera={{ position: [0, 4.6, -3.5], fov: 38 }}>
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
            scale={0.36}
          />
        </Canvas>
      </div>

      <div className="gps-telemetry-bar">
        <div className="hud-glass">
          <div className="lbl">LilyGO GPS Point</div>
          <div>
            <span className="val" style={{ fontSize: '12px' }}>
              {telemetry.lat.toFixed(5)}, {telemetry.lon.toFixed(5)}
            </span>
          </div>
        </div>
        <div className="hud-glass">
          <div className="lbl">Ground Speed</div>
          <div>
            <span className="val c-y">{(telemetry.spd || 0).toFixed(1)}</span>
            <span className="unit">km/h</span>
          </div>
        </div>
        <div className="hud-glass">
          <div className="lbl">Altitude</div>
          <div>
            <span className="val">{Math.round(telemetry.alt || 1411)}</span>
            <span className="unit">m</span>
          </div>
        </div>
        <div className="hud-glass">
          <div className="lbl">GPS Points</div>
          <div>
            <span className="val c-amber">{gpsPoints.length}</span>
            <span className="unit">pts</span>
          </div>
        </div>
      </div>
    </div>
  );
}
