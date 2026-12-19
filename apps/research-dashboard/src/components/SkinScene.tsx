"use client";

import { Canvas } from "@react-three/fiber";
import { OrbitControls, RoundedBox } from "@react-three/drei";
import { useEffect, useMemo, useRef, useState } from "react";
import * as THREE from "three";

const layers = [
  { id: "epidermis", label: "Épiderme", color: "#68d7c1", y: 1.05, depth: 0.34 },
  { id: "dermis", label: "Derme", color: "#4ca6d8", y: 0.35, depth: 0.72 },
  { id: "hypoderme", label: "Hypoderme", color: "#d59b62", y: -0.75, depth: 1.05 },
] as const;

function Follicles() {
  const ref = useRef<THREE.InstancedMesh>(null);
  const points = useMemo(() => {
    const values: [number, number, number][] = [];
    for (let i = 0; i < 13; i++) {
      const x = -2.35 + (i % 7) * 0.78;
      const z = -0.8 + Math.floor(i / 7) * 0.9;
      values.push([x, 0.8 + (i % 3) * 0.08, z]);
    }
    return values;
  }, []);
  const dummy = useMemo(() => new THREE.Object3D(), []);
  useEffect(() => {
    if (!ref.current) return;
    points.forEach(([x, y, z], index) => {
      dummy.position.set(x, y, z);
      dummy.rotation.set(0, 0.12 * (index % 2 ? 1 : -1), 0);
      dummy.scale.set(0.12, 0.55 + (index % 3) * 0.1, 0.12);
      dummy.updateMatrix();
      ref.current?.setMatrixAt(index, dummy.matrix);
    });
    ref.current.instanceMatrix.needsUpdate = true;
  }, [dummy, points]);
  return (
    <instancedMesh ref={ref} args={[undefined, undefined, points.length]}>
      <capsuleGeometry args={[0.08, 0.44, 4, 8]} />
      <meshStandardMaterial color="#f0c39b" roughness={0.62} />
    </instancedMesh>
  );
}

function Cells() {
  const ref = useRef<THREE.InstancedMesh>(null);
  const points = useMemo(() => {
    const values: [number, number, number][] = [];
    for (let i = 0; i < 28; i++) {
      const angle = (i / 28) * Math.PI * 2;
      values.push([
        Math.cos(angle) * (1.9 + (i % 3) * 0.18),
        -0.2 + ((i * 7) % 9) * 0.07,
        Math.sin(angle) * (0.72 + (i % 2) * 0.15),
      ]);
    }
    return values;
  }, []);
  const dummy = useMemo(() => new THREE.Object3D(), []);
  useEffect(() => {
    points.forEach(([x, y, z], index) => {
      dummy.position.set(x, y, z);
      const scale = 0.045 + (index % 4) * 0.012;
      dummy.scale.setScalar(scale);
      dummy.updateMatrix();
      ref.current?.setMatrixAt(index, dummy.matrix);
    });
    if (ref.current) ref.current.instanceMatrix.needsUpdate = true;
  }, [dummy, points]);
  return (
    <instancedMesh ref={ref} args={[undefined, undefined, points.length]}>
      <sphereGeometry args={[1, 8, 8]} />
      <meshStandardMaterial color="#f6cf98" roughness={0.75} emissive="#8c4d43" emissiveIntensity={0.12} />
    </instancedMesh>
  );
}

function Vessels() {
  const curves = useMemo(
    () =>
      [-1, 0, 1].map(
        (offset) =>
          new THREE.CatmullRomCurve3([
            new THREE.Vector3(-2.2, -0.2 + offset * 0.22, 0.7),
            new THREE.Vector3(-0.9, 0.1 + offset * 0.15, 0.85),
            new THREE.Vector3(0.4, -0.2 - offset * 0.12, 0.72),
            new THREE.Vector3(2.1, 0.15 + offset * 0.16, 0.55),
          ]),
      ),
    [],
  );
  return (
    <group>
      {curves.map((curve, index) => (
        <mesh key={index} geometry={new THREE.TubeGeometry(curve, 32, 0.018, 6, false)}>
          <meshBasicMaterial color={index === 1 ? "#ff7285" : "#d85c7a"} transparent opacity={0.72} />
        </mesh>
      ))}
    </group>
  );
}

function SkinModel({ active, structure }: { active: string; structure: string }) {
  const group = useRef<THREE.Group>(null);
  return (
    <group ref={group} position={[0, -0.15, 0]} rotation={[0.05, -0.2, 0]}>
      {layers.map((layer) => {
        const selected = active === layer.id;
        return (
          <RoundedBox key={layer.id} position={[0, layer.y, 0]} scale={[3.25, layer.depth, 1.55]} radius={0.12} smoothness={3}>
            <meshPhysicalMaterial
              color={layer.color}
              transparent
              opacity={selected ? 0.9 : 0.62}
              roughness={0.68}
              metalness={0.03}
              transmission={0.05}
              clearcoat={selected ? 0.35 : 0.08}
            />
          </RoundedBox>
        );
      })}
      <Follicles />
      {(structure === "cells" || structure === "layers") && <Cells />}
      {(structure === "vessels" || structure === "layers") && <Vessels />}
      <mesh position={[-0.95, 0.52, 0.92]} rotation={[Math.PI / 2, 0, 0]}>
        <torusGeometry args={[0.42, 0.035, 8, 32]} />
        <meshBasicMaterial color="#f4bd86" transparent opacity={0.8} />
      </mesh>
      <mesh position={[0.96, -0.4, 0.92]} rotation={[Math.PI / 2, 0, 0]}>
        <torusGeometry args={[0.52, 0.025, 8, 32]} />
        <meshBasicMaterial color="#fb7185" transparent opacity={0.65} />
      </mesh>
    </group>
  );
}

export default function SkinScene({ active }: { active: string }) {
  const [quality, setQuality] = useState<"eco" | "standard" | "detail">("standard");
  const [resetKey, setResetKey] = useState(0);
  const [structure, setStructure] = useState("layers");
  const dpr: [number, number] = quality === "eco" ? [1, 1] : quality === "detail" ? [1, 2] : [1, 1.5];
  return (
    <div className="skin-scene" role="group" aria-label="Coupe de peau stylisée, illustration pédagogique">
      <div className="skin-scene-toolbar" role="toolbar" aria-label="Contrôles de la scène pédagogique">
        <div className="mode-switch" role="group" aria-label="Structure affichée">
          {[['layers', 'Couches'], ['cells', 'Cellules'], ['vessels', 'Réseau illustratif']].map(([id, label]) => (
            <button key={id} aria-pressed={structure === id} onClick={() => setStructure(id)}>{label}</button>
          ))}
        </div>
        <label className="skin-quality">Qualité
          <select value={quality} onChange={(event) => setQuality(event.target.value as typeof quality)}>
            <option value="eco">Éco</option><option value="standard">Standard</option><option value="detail">Détaillée</option>
          </select>
        </label>
        <button className="button secondary" onClick={() => setResetKey((value) => value + 1)}>Réinitialiser la vue</button>
        <button className="button secondary" onClick={() => {
          const element = document.querySelector<HTMLElement>(".skin-scene");
          if (element && !document.fullscreenElement) void element.requestFullscreen?.();
          else if (document.fullscreenElement) void document.exitFullscreen?.();
        }}>Plein écran</button>
      </div>
      <Canvas
        key={resetKey}
        frameloop="demand"
        dpr={dpr}
        camera={{ position: [0, 0.1, 7.2], fov: 34 }}
        fallback={<p role="status">Aperçu 3D indisponible : la vue pédagogique reste accessible en 2D.</p>}
      >
        <ambientLight intensity={1.7} />
        <directionalLight position={[3, 5, 5]} intensity={3.2} color="#b9efff" />
        <directionalLight position={[-4, 2, -3]} intensity={1.5} color="#9c8cff" />
        <SkinModel active={active} structure={structure} />
        <OrbitControls enablePan={false} minDistance={5} maxDistance={10} enableDamping={false} />
      </Canvas>
      <div className="skin-scene-labels" aria-hidden="true">
        {layers.map((layer) => <span key={layer.id}>{layer.label}</span>)}
      </div>
      <p className="skin-scene-caption" role="status">
        {structure === "layers" ? "Couches cutanées séparées pour l'apprentissage." : structure === "cells" ? "Cellules stylisées ajoutées comme repères visuels." : "Réseau vasculaire illustratif, sans mesure anatomique."}
      </p>
    </div>
  );
}

