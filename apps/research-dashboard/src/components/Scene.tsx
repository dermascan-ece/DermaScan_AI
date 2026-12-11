"use client";
import { Canvas, useThree } from "@react-three/fiber";
import { OrbitControls } from "@react-three/drei";
import { useEffect, useRef, useState, Component, type ReactNode } from "react";
import * as THREE from "three";
import type { Graph } from "@/lib/api";
class Boundary extends Component<
  { children: ReactNode; fallback: ReactNode },
  { failed: boolean }
> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    return this.state.failed ? this.props.fallback : this.props.children;
  }
}
function Nodes({
  positions,
  graph,
  onSelect,
}: {
  positions: Float32Array;
  graph: Graph;
  onSelect: (s: string) => void;
}) {
  const ref = useRef<THREE.InstancedMesh>(null);
  useEffect(() => {
    const mesh = ref.current;
    if (!mesh) return;
    const dummy = new THREE.Object3D();
    for (let i = 0; i < graph.nodes.length; i++) {
      dummy.position.set(
        positions[i * 3],
        positions[i * 3 + 1],
        positions[i * 3 + 2],
      );
      dummy.updateMatrix();
      mesh.setMatrixAt(i, dummy.matrix);
      mesh.setColorAt(
        i,
        new THREE.Color(
          graph.nodes[i].articulation
            ? "#e4b760"
            : graph.nodes[i].bridge
              ? "#58b1f3"
              : "#46d8bd",
        ),
      );
    }
    mesh.instanceMatrix.needsUpdate = true;
    if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
  }, [positions, graph]);
  return (
    <instancedMesh
      ref={ref}
      args={[undefined, undefined, graph.nodes.length]}
      onClick={(e) => {
        e.stopPropagation();
        if (e.instanceId !== undefined) onSelect(graph.nodes[e.instanceId].id);
      }}
    >
      <sphereGeometry args={[0.035, 8, 6]} />
      <meshStandardMaterial roughness={0.5} />
    </instancedMesh>
  );
}
function Inactive() {
  const { gl } = useThree();
  useEffect(() => {
    const change = () => {
      if (document.hidden) gl.setAnimationLoop(null);
    };
    document.addEventListener("visibilitychange", change);
    return () => document.removeEventListener("visibilitychange", change);
  }, [gl]);
  return null;
}
export default function Scene({
  graph,
  onSelect,
}: {
  graph: Graph;
  onSelect: (s: string) => void;
}) {
  const [positions, setPositions] = useState<Float32Array | null>(null);
  const [lost, setLost] = useState(false);
  useEffect(() => {
    if (graph.coordinates) {
      const scale = Math.max(1, ...graph.coordinates.flat().map(Math.abs));
      setPositions(
        new Float32Array(graph.coordinates.flat().map((v) => (v * 3) / scale)),
      );
      return;
    }
    const worker = new Worker("/graph-worker.js", { type: "module" });
    worker.onmessage = (e) =>
      e.data.error ? setLost(true) : setPositions(e.data.positions);
    worker.onerror = () => setLost(true);
    worker.postMessage({ count: graph.nodes.length, edges: graph.edges });
    return () => worker.terminate();
  }, [graph]);
  const fallback = (
    <p role="status">
      Rendu GPU indisponible. Utiliser l’alternative 2D et le tableau.
    </p>
  );
  if (lost) return fallback;
  return (
    <Boundary fallback={fallback}>
      <div
        className="canvas"
        role="img"
        aria-label="Graphe tridimensionnel illustratif des similarités"
      >
        <Canvas
          frameloop="demand"
          dpr={[1, 1.5]}
          camera={{ position: [0, 0, 9], fov: 48 }}
          onCreated={({ gl }) => {
            gl.domElement.addEventListener(
              "webglcontextlost",
              () => setLost(true),
              { once: true },
            );
          }}
          fallback={fallback}
        >
          <ambientLight intensity={1.6} />
          <pointLight position={[4, 4, 5]} intensity={40} />
          {positions && (
            <>
              <Nodes positions={positions} graph={graph} onSelect={onSelect} />
              <lineSegments>
                <bufferGeometry>
                  <bufferAttribute
                    attach="attributes-position"
                    args={[
                      new Float32Array(
                        graph.edges
                          .slice(0, 12000)
                          .flatMap(([a, b]) => [
                            positions[a * 3],
                            positions[a * 3 + 1],
                            positions[a * 3 + 2],
                            positions[b * 3],
                            positions[b * 3 + 1],
                            positions[b * 3 + 2],
                          ]),
                      ),
                      3,
                    ]}
                  />
                </bufferGeometry>
                <lineBasicMaterial color="#30515b" transparent opacity={0.35} />
              </lineSegments>
            </>
          )}
          <OrbitControls enableDamping={false} />
          <Inactive />
        </Canvas>
      </div>
    </Boundary>
  );
}
