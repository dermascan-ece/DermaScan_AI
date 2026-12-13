"use client";
import { Canvas, useThree, useFrame } from "@react-three/fiber";
import { OrbitControls } from "@react-three/drei";
import {
  useEffect,
  useMemo,
  useRef,
  useState,
  Component,
  type ReactNode,
} from "react";
import * as THREE from "three";
import type { Graph } from "@/lib/api";
import { graphColor, GRAPH_COLORS, LIGHT_GRAPH_COLORS } from "@/lib/graph";
import { useGraphLayout } from "./useGraphLayout";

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
  selected,
  path,
  onSelect,
}: {
  positions: Float32Array;
  graph: Graph;
  selected: string[];
  path: string[];
  onSelect: (s: string) => void;
}) {
  const ref = useRef<THREE.InstancedMesh>(null);
  const [palette, setPalette] = useState(GRAPH_COLORS);
  useEffect(() => {
    const change = () =>
      setPalette(
        document.documentElement.dataset.theme === "light"
          ? LIGHT_GRAPH_COLORS
          : GRAPH_COLORS,
      );
    change();
    const observer = new MutationObserver(change);
    observer.observe(document.documentElement, {
      attributes: true,
      attributeFilter: ["data-theme"],
    });
    return () => observer.disconnect();
  }, []);
  const { invalidate } = useThree();
  useEffect(() => {
    const mesh = ref.current;
    if (!mesh) return;
    const dummy = new THREE.Object3D();
    for (let i = 0; i < graph.nodes.length; i++) {
      dummy.position.fromArray(positions, i * 3);
      dummy.updateMatrix();
      mesh.setMatrixAt(i, dummy.matrix);
      mesh.setColorAt(
        i,
        new THREE.Color(graphColor(graph.nodes[i], selected, path, palette)),
      );
    }
    mesh.instanceMatrix.needsUpdate = true;
    if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
    mesh.computeBoundingSphere();
    invalidate();
  }, [positions, graph, selected, path, invalidate, palette]);
  return (
    <instancedMesh
      ref={ref}
      args={[undefined, undefined, graph.nodes.length]}
      onClick={(e) => {
        e.stopPropagation();
        if (e.instanceId !== undefined) onSelect(graph.nodes[e.instanceId].id);
      }}
    >
      <sphereGeometry
        args={[
          0.035,
          graph.nodes.length > 5000 ? 4 : 8,
          graph.nodes.length > 5000 ? 3 : 6,
        ]}
      />
      <meshBasicMaterial />
    </instancedMesh>
  );
}
function Runtime({
  rotate,
  reset,
  onLost,
  onStats,
}: {
  rotate: boolean;
  reset: number;
  onLost: () => void;
  onStats: (s: string) => void;
}) {
  const { gl, invalidate, setFrameloop, setDpr, camera } = useThree();
  const controls = useRef<React.ComponentRef<typeof OrbitControls>>(null);
  const samples = useRef<number[]>([]);
  useEffect(() => {
    const canvas = gl.domElement;
    const lost = (e: Event) => {
      e.preventDefault();
      onLost();
    };
    const visibility = () => {
      setFrameloop(document.hidden ? "never" : "demand");
      if (!document.hidden) {
        samples.current = [];
        invalidate();
      }
    };
    canvas.addEventListener("webglcontextlost", lost);
    document.addEventListener("visibilitychange", visibility);
    const timer = setInterval(
      () =>
        onStats(
          JSON.stringify({
            calls: gl.info.render.calls,
            triangles: gl.info.render.triangles,
            geometries: gl.info.memory.geometries,
            textures: gl.info.memory.textures,
            pixel_ratio: gl.getPixelRatio(),
          }),
        ),
      1000,
    );
    return () => {
      clearInterval(timer);
      canvas.removeEventListener("webglcontextlost", lost);
      document.removeEventListener("visibilitychange", visibility);
    };
  }, [gl, invalidate, setFrameloop, onLost, onStats]);
  useEffect(() => {
    camera.position.set(0, 0, 9);
    controls.current?.reset();
    invalidate();
  }, [reset, camera, invalidate]);
  useEffect(() => {
    invalidate();
  }, [rotate, invalidate]);
  useFrame((_, delta) => {
    if (rotate) invalidate();
    if (delta > 0 && delta < 0.2) {
      samples.current.push(delta);
      if (samples.current.length === 30) {
        const average = samples.current.reduce((a, b) => a + b) / 30;
        if (average > 0.035 && gl.getPixelRatio() > 1) setDpr(1);
        samples.current = [];
      }
    }
  });
  return (
    <OrbitControls
      ref={controls}
      enableDamping={false}
      autoRotate={rotate}
      autoRotateSpeed={1}
    />
  );
}
export default function GPUScene({
  graph,
  onSelect,
  selected = [],
  path = [],
}: {
  graph: Graph;
  onSelect: (s: string) => void;
  selected?: string[];
  path?: string[];
}) {
  const layout = useGraphLayout(graph),
    [lost, setLost] = useState(false),
    [epoch, setEpoch] = useState(0),
    [rotate, setRotate] = useState(false),
    [reset, setReset] = useState(0),
    [stats, setStats] = useState("");
  const lostCallback = useRef(() => setLost(true)).current;
  const fallback = (
    <p role="status">
      Rendu GPU indisponible. Utiliser l’alternative 2D et le tableau.
    </p>
  );
  const positions = layout?.positions;
  const edgePositions = useMemo(() => {
    const buffer = new Float32Array(Math.min(graph.edges.length, 12000) * 6);
    if (positions)
      for (let i = 0; i < Math.min(graph.edges.length, 12000); i++) {
        const [a, b] = graph.edges[i];
        buffer.set(positions.subarray(a * 3, a * 3 + 3), i * 6);
        buffer.set(positions.subarray(b * 3, b * 3 + 3), i * 6 + 3);
      }
    return buffer;
  }, [graph, positions]);
  if (layout?.error) return <p role="alert">{layout.error}</p>;
  return (
    <div>
      <div className="graph-controls">
        <button onClick={() => setReset((r) => r + 1)}>
          Réinitialiser la caméra
        </button>
        <button aria-pressed={rotate} onClick={() => setRotate((v) => !v)}>
          Rotation continue
        </button>
        <span>
          Qualité adaptative ·{" "}
          {graph.nodes.length > 5000
            ? "géométrie réduite"
            : "géométrie standard"}
        </span>
      </div>
      {lost ? (
        <>
          {fallback}
          <button
            onClick={() => {
              setLost(false);
              setEpoch((e) => e + 1);
            }}
          >
            Relancer le rendu GPU
          </button>
        </>
      ) : (
        <Boundary key={epoch} fallback={fallback}>
          <div
            className="canvas"
            role="img"
            aria-label="Graphe tridimensionnel illustratif des similarités"
          >
            <Canvas
              frameloop="demand"
              dpr={[1, 1.5]}
              camera={{ position: [0, 0, 9], fov: 48 }}
              fallback={fallback}
            >
              {positions && (
                <>
                  <Nodes
                    positions={positions}
                    graph={graph}
                    selected={selected}
                    path={path}
                    onSelect={onSelect}
                  />
                  <lineSegments>
                    <bufferGeometry>
                      <bufferAttribute
                        attach="attributes-position"
                        args={[edgePositions, 3]}
                      />
                    </bufferGeometry>
                    <lineBasicMaterial
                      color="#4d7480"
                      transparent
                      opacity={0.35}
                    />
                  </lineSegments>
                </>
              )}
              <Runtime
                rotate={rotate}
                reset={reset}
                onLost={lostCallback}
                onStats={setStats}
              />
            </Canvas>
          </div>
        </Boundary>
      )}
      <details>
        <summary>Mesures du rendu</summary>
        <output data-render-stats={stats}>
          {stats || "Mesures disponibles après initialisation"}
        </output>
        <p>
          Comptages du moteur, sans estimation inventée de mémoire GPU ni de son
          utilisation.
        </p>
      </details>
    </div>
  );
}
