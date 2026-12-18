"use client";

import { Canvas } from "@react-three/fiber";
import { OrbitControls } from "@react-three/drei";
import { useEffect, useMemo, useRef } from "react";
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

function SkinModel({ active }: { active: string }) {
  const group = useRef<THREE.Group>(null);
  return (
    <group ref={group} position={[0, -0.15, 0]} rotation={[0.05, -0.2, 0]}>
      {layers.map((layer) => {
        const selected = active === layer.id;
        return (
          <mesh key={layer.id} position={[0, layer.y, 0]} scale={[3.25, layer.depth, 1.55]}>
            <boxGeometry args={[1, 1, 1]} />
            <meshPhysicalMaterial
              color={layer.color}
              transparent
              opacity={selected ? 0.9 : 0.62}
              roughness={0.68}
              metalness={0.03}
              transmission={0.05}
              clearcoat={selected ? 0.35 : 0.08}
            />
          </mesh>
        );
      })}
      <Follicles />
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
  return (
    <div className="skin-scene" role="img" aria-label="Coupe de peau stylisée, illustration pédagogique">
      <Canvas
        frameloop="demand"
        dpr={[1, 1.5]}
        camera={{ position: [0, 0.1, 7.2], fov: 34 }}
        fallback={<p role="status">Aperçu 3D indisponible : la vue pédagogique reste accessible en 2D.</p>}
      >
        <ambientLight intensity={1.7} />
        <directionalLight position={[3, 5, 5]} intensity={3.2} color="#b9efff" />
        <directionalLight position={[-4, 2, -3]} intensity={1.5} color="#9c8cff" />
        <SkinModel active={active} />
        <OrbitControls enablePan={false} minDistance={5} maxDistance={10} enableDamping={false} />
      </Canvas>
      <div className="skin-scene-labels" aria-hidden="true">
        {layers.map((layer) => <span key={layer.id}>{layer.label}</span>)}
      </div>
    </div>
  );
}

