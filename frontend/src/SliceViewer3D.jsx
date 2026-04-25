import { Canvas } from "@react-three/fiber";
import { OrbitControls, useTexture, Html } from "@react-three/drei";
import * as THREE from "three";
import { useState, useEffect } from "react";
import unisimonLogo from "./assets/unisimon-logo.png";

const API = "/api";

function OrthoPlane({ url, rotation, position, label, labelColor, loading }) {
  const texture = useTexture(url);
  texture.colorSpace = THREE.SRGBColorSpace;

  return (
    <group>
      <mesh rotation={rotation} position={position}>
        <planeGeometry args={[2, 2]} />
        <meshBasicMaterial
          map={texture}
          side={THREE.DoubleSide}
          transparent
          opacity={loading ? 0.4 : 1}
        />
      </mesh>
      <Html position={position} style={{ color: labelColor, fontWeight: 700, fontSize: 13, pointerEvents: "none", whiteSpace: "nowrap", textShadow: "0 0 6px #000" }}>
        {label}
      </Html>
    </group>
  );
}

export default function SliceViewer3D() {
  const params = new URLSearchParams(window.location.search);
  const [volumeId, setVolumeId] = useState(params.get("volumeId") || "");
  const [volumes, setVolumes] = useState([]);
  const [indices, setIndices] = useState({ axial: 90, sagital: 90, coronal: 90 });
  const [loadingAxis] = useState({ axial: false, sagital: false, coronal: false });

  const sliceUrl = (axis) =>
    volumeId
      ? `${API}/volumes/${volumeId}/slice?axis=${axis}&index=${indices[axis]}`
      : null;

  useEffect(() => {
    fetch(`${API}/volumes?page_size=200`)
      .then((r) => r.json())
      .then((d) => setVolumes(d.items ?? []));
  }, []);

  return (
    <div style={styles.page}>
      <div style={styles.uniBar}>
        <img src={unisimonLogo} alt="Universidad Simón Bolívar" style={styles.uniLogo} />
      </div>
      <header style={styles.header}>
        <span style={styles.logoIcon}>🧠</span>
        <div>
          <h1 style={styles.title}>Visor 3D Ortogonal — BrainWeb</h1>
          <p style={styles.subtitle}>Planos axial · sagital · coronal con zoom y rotación libre</p>
        </div>
      </header>

      <main style={styles.main}>
        {/* Dropdown selector */}
        <div style={styles.selectorBar}>
          <label style={styles.selectorLabel}>Volumen</label>
          <select
            value={volumeId}
            onChange={(e) => setVolumeId(e.target.value)}
            style={styles.select}
          >
            <option value="">— Seleccioná un volumen —</option>
            {volumes.map((v) => (
              <option key={v.volume_id} value={v.volume_id}>
                {v.class === "normal" ? "Normal" : "MS"} · {v.modality?.toUpperCase()} — Ruido {v.noise}% RF {v.rf}%
              </option>
            ))}
          </select>
        </div>

        {/* Canvas Three.js */}
        <div style={styles.canvasWrapper}>
          {!volumeId ? (
            <div style={styles.emptyCanvas}>Seleccioná un volumen para visualizar</div>
          ) : (
            <Canvas camera={{ position: [3, 3, 3], fov: 50 }} style={{ background: "#000" }}>
              <ambientLight intensity={1} />
              <OrbitControls enableZoom enablePan={false} />
              {volumeId && (
                <>
                  <OrthoPlane
                    url={sliceUrl("axial")}
                    rotation={[-Math.PI / 2, 0, 0]}
                    position={[0, 0, 0]}
                    label="AXIAL"
                    labelColor="#4fc3f7"
                    loading={loadingAxis.axial}
                  />
                  <OrthoPlane
                    url={sliceUrl("coronal")}
                    rotation={[0, 0, 0]}
                    position={[0, 0, 0]}
                    label="CORONAL"
                    labelColor="#ffb74d"
                    loading={loadingAxis.coronal}
                  />
                  <OrthoPlane
                    url={sliceUrl("sagital")}
                    rotation={[0, -Math.PI / 2, 0]}
                    position={[0, 0, 0]}
                    label="SAGITAL"
                    labelColor="#81c784"
                    loading={loadingAxis.sagital}
                  />
                </>
              )}
            </Canvas>
          )}
        </div>

        {/* Sliders — se agregan en Task 4 */}
      </main>
    </div>
  );
}

const styles = {
  page: { minHeight: "100vh", background: "#0d1117", color: "#e6edf3", fontFamily: "'Inter','Segoe UI',system-ui,sans-serif", display: "flex", flexDirection: "column" },
  uniBar: { background: "#ffffff", display: "flex", justifyContent: "center", padding: "12px 32px", boxShadow: "0 1px 4px rgba(0,0,0,0.15)" },
  uniLogo: { height: 40, objectFit: "contain" },
  header: { borderBottom: "1px solid #21262d", background: "#161b22", padding: "16px 32px", display: "flex", alignItems: "center", gap: 14 },
  logoIcon: { fontSize: 36 },
  title: { margin: 0, fontSize: 20, fontWeight: 700, color: "#e6edf3" },
  subtitle: { margin: "2px 0 0", fontSize: 12, color: "#8b949e" },
  main: { flex: 1, maxWidth: 1100, margin: "0 auto", padding: "24px 32px", width: "100%", boxSizing: "border-box" },
  selectorBar: { display: "flex", alignItems: "center", gap: 12, marginBottom: 16, background: "#161b22", border: "1px solid #30363d", borderRadius: 8, padding: "12px 16px" },
  selectorLabel: { fontSize: 12, fontWeight: 700, color: "#8b949e", textTransform: "uppercase", letterSpacing: "0.06em", flexShrink: 0 },
  select: { flex: 1, padding: "8px 12px", fontSize: 13, fontWeight: 600, borderRadius: 6, border: "1px solid #30363d", background: "#0d1117", color: "#e6edf3", outline: "none" },
  canvasWrapper: { borderRadius: 10, overflow: "hidden", border: "1px solid #21262d", height: "60vh", display: "flex", alignItems: "center", justifyContent: "center", background: "#000" },
  emptyCanvas: { color: "#484f58", fontSize: 14 },
};
