import { Canvas } from "@react-three/fiber";
import { OrbitControls, useTexture, Html } from "@react-three/drei";
import * as THREE from "three";
import { useState, useEffect, useRef, useCallback } from "react";
import unisimonLogo from "./assets/unisimon-logo.png";
import Footer from "./Footer";

const API = "/api";

function useDebounce(fn, delay) {
  const timer = useRef(null);
  return useCallback((...args) => {
    clearTimeout(timer.current);
    timer.current = setTimeout(() => fn(...args), delay);
  }, [fn, delay]);
}

function OrthoPlane({ url, rotation, position, label, labelColor, loading, labelOffset, onTimeout }) {
  const texture = useTexture(url);
  texture.colorSpace = THREE.SRGBColorSpace;

  useEffect(() => {
    const timer = setTimeout(() => onTimeout?.(), 3000);
    return () => clearTimeout(timer);
  }, [url]);

  const lpos = [
    position[0] + labelOffset[0],
    position[1] + labelOffset[1],
    position[2] + labelOffset[2],
  ];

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
      <Html position={lpos} center style={{ pointerEvents: "none" }} zIndexRange={[1, 0]}>
        <div style={{
          color: labelColor,
          fontWeight: 800,
          fontSize: 11,
          letterSpacing: "0.12em",
          textTransform: "uppercase",
          background: "#00000099",
          border: `1px solid ${labelColor}`,
          borderRadius: 4,
          padding: "2px 8px",
          whiteSpace: "nowrap",
          userSelect: "none",
        }}>
          {label}
        </div>
      </Html>
    </group>
  );
}

function checkWebGL() {
  try {
    const canvas = document.createElement("canvas");
    return !!(canvas.getContext("webgl") || canvas.getContext("experimental-webgl"));
  } catch {
    return false;
  }
}

export default function SliceViewer3D() {
  const params = new URLSearchParams(window.location.search);
  const [volumeId, setVolumeId] = useState(params.get("volumeId") || "");
  const [volumes, setVolumes] = useState([]);
  const webglAvailable = checkWebGL();
  const [indices, setIndices] = useState({ axial: 90, sagital: 90, coronal: 90 });
  const [loadingAxis] = useState({ axial: false, sagital: false, coronal: false });
  const [retries, setRetries] = useState({ axial: 0, sagital: 0, coronal: 0 });

  const handleSliderChange = useDebounce((axis, value) => {
    setIndices((prev) => ({ ...prev, [axis]: value }));
    setRetries((prev) => ({ ...prev, [axis]: 0 }));
  }, 150);

  const sliceUrl = (axis) => {
    if (!volumeId) return null;
    const base = `${API}/volumes/${volumeId}/slice?axis=${axis}&index=${indices[axis]}`;
    return retries[axis] > 0 ? `${base}&_r=${retries[axis]}` : base;
  };

  useEffect(() => {
    fetch(`${API}/volumes?page_size=200`)
      .then((r) => r.json())
      .then((d) => {
        const items = d.items ?? [];
        setVolumes(items);
        if (!params.get("volumeId") && items.length > 0) {
          setVolumeId(items[0].volume_id);
        }
      });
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
          {!webglAvailable ? (
            <div style={styles.noWebGL}>
              <div style={{ fontSize: 32, marginBottom: 12 }}>⚠️</div>
              <div style={{ fontWeight: 700, marginBottom: 6 }}>WebGL no disponible</div>
              <div style={{ fontSize: 12, color: "#8b949e", maxWidth: 320, textAlign: "center" }}>
                Tu navegador no puede crear un contexto WebGL. Activá la aceleración de hardware en la configuración del navegador, o probá con Firefox / Chrome en otro equipo.
              </div>
            </div>
          ) : !volumeId ? (
            <div style={styles.emptyCanvas}>Seleccioná un volumen para visualizar</div>
          ) : (
            <Canvas camera={{ position: [3, 3, 3], fov: 50 }} style={{ background: "#000" }}>
              <ambientLight intensity={1} />
              <OrbitControls enableZoom enablePan={false} />
              <>
                <OrthoPlane
                  url={sliceUrl("axial")}
                  rotation={[-Math.PI / 2, 0, 0]}
                  position={[0, 0, 0]}
                  label="AXIAL"
                  labelColor="#4fc3f7"
                  loading={loadingAxis.axial}
                  labelOffset={[1.1, 0.15, -1.1]}
                  onTimeout={() => setRetries((p) => ({ ...p, axial: p.axial < 3 ? p.axial + 1 : p.axial }))}
                />
                <OrthoPlane
                  url={sliceUrl("coronal")}
                  rotation={[0, 0, 0]}
                  position={[0, 0, 0]}
                  label="CORONAL"
                  labelColor="#ffb74d"
                  loading={loadingAxis.coronal}
                  labelOffset={[-1.1, 1.1, 0]}
                  onTimeout={() => setRetries((p) => ({ ...p, coronal: p.coronal < 3 ? p.coronal + 1 : p.coronal }))}
                />
                <OrthoPlane
                  url={sliceUrl("sagital")}
                  rotation={[0, -Math.PI / 2, 0]}
                  position={[0, 0, 0]}
                  label="SAGITAL"
                  labelColor="#81c784"
                  loading={loadingAxis.sagital}
                  labelOffset={[0.15, 1.1, -1.1]}
                  onTimeout={() => setRetries((p) => ({ ...p, sagital: p.sagital < 3 ? p.sagital + 1 : p.sagital }))}
                />
              </>
            </Canvas>
          )}
        </div>

        {volumeId && (
          <div style={styles.slidersPanel}>
            {[
              { axis: "axial", label: "Axial", color: "#4fc3f7" },
              { axis: "sagital", label: "Sagital", color: "#81c784" },
              { axis: "coronal", label: "Coronal", color: "#ffb74d" },
            ].map(({ axis, label, color }) => (
              <div key={axis} style={styles.sliderRow}>
                <span style={{ ...styles.sliderLabel, color }}>{label}</span>
                <input
                  type="range"
                  min={0}
                  max={180}
                  defaultValue={90}
                  onChange={(e) => handleSliderChange(axis, Number(e.target.value))}
                  style={styles.sliderInput}
                />
                <span style={styles.sliderValue}>{indices[axis]}</span>
              </div>
            ))}
          </div>
        )}

        <div style={styles.navBar}>
          <a href={volumeId ? `/demo?volumeId=${volumeId}` : "/demo"} style={styles.navBtn}>
            ← Explorador de Volúmenes
          </a>
        </div>
      </main>
      <Footer />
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
  canvasWrapper: { borderRadius: 10, overflow: "hidden", border: "1px solid #21262d", height: "60vh", display: "flex", alignItems: "center", justifyContent: "center", background: "#000", position: "relative", isolation: "isolate" },
  emptyCanvas: { color: "#484f58", fontSize: 14 },
  noWebGL: { display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", color: "#f78166", fontSize: 14, padding: 32 },
  slidersPanel: { marginTop: 16, background: "#161b22", border: "1px solid #21262d", borderRadius: 8, padding: "16px 20px", display: "flex", flexDirection: "column", gap: 12 },
  sliderRow: { display: "flex", alignItems: "center", gap: 12 },
  sliderLabel: { width: 70, fontSize: 12, fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.06em", flexShrink: 0 },
  sliderInput: { flex: 1, accentColor: "#58a6ff", cursor: "pointer" },
  sliderValue: { width: 32, textAlign: "right", fontSize: 12, color: "#8b949e", fontFamily: "monospace" },
  navBar: { marginTop: 20, display: "flex", justifyContent: "flex-start" },
  navBtn: { display: "inline-flex", alignItems: "center", gap: 6, padding: "8px 16px", fontSize: 12, fontWeight: 600, borderRadius: 6, border: "1px solid #30363d", background: "#161b22", color: "#8b949e", textDecoration: "none", letterSpacing: "0.02em", transition: "border-color 0.15s, color 0.15s" },
};
