import React, { Suspense, useRef } from 'react';
import { Canvas, useFrame, useLoader } from '@react-three/fiber';
import { OrbitControls, Grid } from '@react-three/drei';
import * as THREE from 'three';
import { DeltaKartAssembly } from '../assets/kart/DeltaKartAssembly';

function FloatingLogo3D({ url, position, ringColor = '#38bdf8', width = 0.72, height = 0.54, phase = 0 }) {
  const grpRef = useRef();
  const texture = useLoader(THREE.TextureLoader, url);
  texture.colorSpace = THREE.SRGBColorSpace;

  useFrame((state, delta) => {
    if (!grpRef.current) return;
    grpRef.current.rotation.y += delta * 0.75;
    grpRef.current.position.y = position[1] + Math.sin(state.clock.elapsedTime * 1.6 + phase) * 0.045;
  });

  return (
    <group ref={grpRef} position={position}>
      {/* Glowing holographic 3D bezel ring */}
      <mesh>
        <torusGeometry args={[Math.max(width, height) * 0.58, 0.014, 16, 48]} />
        <meshStandardMaterial color={ringColor} emissive={ringColor} emissiveIntensity={0.85} metalness={0.85} roughness={0.2} />
      </mesh>
      {/* Front logo plane */}
      <mesh position={[0, 0, 0.008]}>
        <planeGeometry args={[width, height]} />
        <meshBasicMaterial map={texture} transparent alphaTest={0.05} side={THREE.FrontSide} />
      </mesh>
      {/* Back logo plane so 360° rotation shows crisp non-mirrored emblem */}
      <mesh position={[0, 0, -0.008]} rotation={[0, Math.PI, 0]}>
        <planeGeometry args={[width, height]} />
        <meshBasicMaterial map={texture} transparent alphaTest={0.05} side={THREE.FrontSide} />
      </mesh>
    </group>
  );
}

export function KartStudioScene({ roll, pitch, yaw, gz, peakG, speedKmh = 0, omegaRads = 0, inaV = 0, currA = 0 }) {
  return (
    <div className="glass-stage">
      <div className="stage-badge">
        <span>R3F 3D CHASSIS STUDIO</span>
        <span className="sub">30mm Profile Tube Skeleton | 2 Front / 1 Rear</span>
      </div>

      <Canvas shadows camera={{ position: [3.0, 1.9, 3.6], fov: 44 }}>
        <color attach="background" args={['#070a12']} />
        <fog attach="fog" args={['#070a12', 4, 15]} />

        <ambientLight intensity={0.8} />
        <directionalLight position={[4, 6, 4]} intensity={1.4} color="#38bdf8" castShadow />
        <directionalLight position={[-4, 3, -4]} intensity={0.9} color="#f43f5e" />

        <Grid
          position={[0, 0, 0]}
          args={[12, 12]}
          cellSize={0.5}
          cellThickness={0.6}
          cellColor="#1e293b"
          sectionSize={2}
          sectionThickness={1.2}
          sectionColor="#0284c7"
          fadeDistance={11}
        />

        {/* Rotating 3D UTP & CRT Emblems floating in upper corners of the Kart Studio */}
        <Suspense fallback={null}>
          <FloatingLogo3D url="./images/logo_utp.png" position={[-0.78, 1.48, -0.7]} ringColor="#38bdf8" width={0.56} height={0.38} phase={0} />
          <FloatingLogo3D url="./images/logo_crt.png" position={[0.78, 1.48, -0.7]} ringColor="#f59e0b" width={0.52} height={0.44} phase={1.5} />
        </Suspense>

        <DeltaKartAssembly roll={roll} pitch={pitch} yaw={yaw} gz={gz} speedKmh={speedKmh} omegaRads={omegaRads} scale={1.0} />

        <OrbitControls target={[0, 0.38, 0]} enableDamping dampingFactor={0.06} />
      </Canvas>

      <div className="attitude-hud">
        <div className="hud-glass">
          <div className="lbl">Roll / Pitch</div>
          <div>
            <span className="val">{roll.toFixed(1)}°</span>
            <span className="unit"> / {pitch.toFixed(1)}°</span>
          </div>
        </div>
        <div className="hud-glass">
          <div className="lbl">Yaw Heading</div>
          <div>
            <span className="val">{((yaw % 360 + 360) % 360).toFixed(1)}</span>
            <span className="unit">deg</span>
          </div>
        </div>
        <div className="hud-glass">
          <div className="lbl">Wheel Speed / θ̇</div>
          <div>
            <span className="val c-y">{speedKmh.toFixed(1)}</span>
            <span className="unit"> km/h ({omegaRads.toFixed(1)} r/s)</span>
          </div>
        </div>
        <div className="hud-glass">
          <div className="lbl">48V Bus / Amps</div>
          <div>
            <span className="val c-amber">{inaV.toFixed(1)}V</span>
            <span className="unit"> · {Math.abs(currA).toFixed(1)}A</span>
          </div>
        </div>
      </div>
    </div>
  );
}
