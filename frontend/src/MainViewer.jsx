import { useState, useEffect, useMemo, useRef } from "react";
import { Canvas } from "@react-three/fiber";
import { OrbitControls, Html } from "@react-three/drei";
import * as THREE from "three";
import unisimonLogo from "./assets/unisimon-logo.png";
import Footer from "./Footer";
import ChatPanel from "./ChatPanel";
import { useChatStore } from "./useChatStore";

const API = "/api";

const MODALITIES = ["T1", "T2", "PD"];
const NOISES     = ["0", "1", "3", "5", "7", "9"];
const RFS        = ["0", "20", "40"];
const FILTERS    = [
  { id: "none", label: "Sin filtro",    defaultC: 20, defaultIter: 5, defaultLam: 0.25 },
  { id: "f1",   label: "f1 Lorentzian", defaultC: 12, defaultIter: 5, defaultLam: 0.25 },
  { id: "f2",   label: "f2 Leclerc",    defaultC: 36, defaultIter: 5, defaultLam: 0.25 },
  { id: "f3",   label: "f3 Vera",       defaultC: 26, defaultIter: 5, defaultLam: 0.25 },
  { id: "f4",   label: "f4 Bravo",      defaultC: 20, defaultIter: 5, defaultLam: 0.25 },
];

const AXIS_CONFIG = [
  { axis: "axial",   label: "Axial",   color: "#4fc3f7" },
  { axis: "sagital", label: "Sagital", color: "#81c784" },
  { axis: "coronal", label: "Coronal", color: "#ffb74d" },
];

const FILTER_PARAM_CONFIG = [
  { key: "C",    label: "Umbral C",    color: "#4fc3f7", min: 1,    max: 150,  step: 1 },
  { key: "iter", label: "Iteraciones", color: "#81c784", min: 1,    max: 30,   step: 1 },
  { key: "lam",  label: "Lambda (λ)",  color: "#ffb74d", min: 0.01, max: 0.25, step: 0.01 },
];


const pill = (active) => ({
  padding: "4px 12px",
  borderRadius: 20,
  border: `1px solid ${active ? "#4fc3f7" : "#444"}`,
  background: active ? "#1a3a4a" : "#1e1e1e",
  color: active ? "#4fc3f7" : "#aaa",
  cursor: "pointer",
  fontSize: 13,
  transition: "all .15s",
});

function FilterPill({ label, active, onClick }) {
  return <button style={pill(active)} onClick={onClick}>{label}</button>;
}

// Plano ortogonal 3D. Carga la textura en background y solo la muestra cuando está lista.
function OrthoPlane({ url, rotation, position, labelText, labelColor, labelOffset }) {
  const [texture, setTexture] = useState(null);
  const loadedUrl = useRef(null);

  useEffect(() => {
    if (url === loadedUrl.current) return;
    const loader = new THREE.TextureLoader();
    loader.load(url, (tex) => {
      tex.colorSpace = THREE.SRGBColorSpace;
      setTexture(tex);
      loadedUrl.current = url;
    });
  }, [url]);

  if (!texture) return null;

  return (
    <group position={position}>
      <mesh rotation={rotation}>
        <planeGeometry args={[2, 2]} />
        <meshBasicMaterial map={texture} side={THREE.DoubleSide} />
      </mesh>
      <Html position={labelOffset} style={{ pointerEvents: "none" }} zIndexRange={[1, 0]}>
        <span style={{ color: labelColor, fontSize: 12, fontWeight: "bold", textShadow: "0 0 4px #000" }}>
          {labelText}
        </span>
      </Html>
    </group>
  );
}

function WebGLUnsupportedBanner() {
  return (
    <div style={{
      display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center",
      height: "100%", background: "#0d1117", padding: "24px", textAlign: "center", gap: 16,
    }}>
      <span style={{ fontSize: 40 }}>⚠️</span>
      <p style={{ color: "#e6edf3", fontSize: 15, fontWeight: 700, margin: 0 }}>
        Tu navegador no soporta WebGL
      </p>
      <p style={{ color: "#8b949e", fontSize: 13, margin: 0, maxWidth: 340, lineHeight: 1.6 }}>
        El visor 3D de resonancias magnéticas requiere WebGL para funcionar.
        Por favor abre esta página en <strong style={{ color: "#e6edf3" }}>Google Chrome</strong> o{" "}
        <strong style={{ color: "#e6edf3" }}>Microsoft Edge</strong> para una experiencia completa.
      </p>
      <a
        href="https://www.google.com/chrome/"
        target="_blank"
        rel="noopener noreferrer"
        style={{
          marginTop: 4, padding: "8px 20px", borderRadius: 20,
          background: "#1f6feb", color: "#fff", fontSize: 13,
          fontWeight: 600, textDecoration: "none", border: "none",
        }}
      >
        Descargar Google Chrome
      </a>
    </div>
  );
}

function buildFilterQuery(filter, filterParams) {
  if (!filter || filter === "none") return "";
  const p = filterParams || {};
  const cPart = p.C != null ? `&C=${p.C}` : "";
  const iPart = p.iter != null ? `&iter=${p.iter}` : "";
  const lPart = p.lam != null ? `&lam=${p.lam}` : "";
  return `&filter=${filter}${cPart}${iPart}${lPart}`;
}

function MRICanvas({ volumeId, indices, texIndices, filter = "none", filterParams = null }) {
  const p = (idx) => (idx - 90) / 90;
  const filterQuery = buildFilterQuery(filter, filterParams);
  const url = (axis) => `${API}/volumes/${volumeId}/slice?axis=${axis}&index=${texIndices[axis]}${filterQuery}`;

  const webglSupported = useMemo(() => {
    try {
      const canvas = document.createElement("canvas");
      return !!(
        window.WebGLRenderingContext &&
        (canvas.getContext("webgl") || canvas.getContext("experimental-webgl"))
      );
    } catch {
      return false;
    }
  }, []);

  if (!webglSupported) return <WebGLUnsupportedBanner />;

  return (
    <Canvas camera={{ position: [3, 3, 3], fov: 50 }} style={{ width: "100%", height: "100%", background: "#000" }}>
      <ambientLight intensity={1} />
      <OrbitControls enableZoom enablePan={false} />
      <OrthoPlane url={url("axial")}   rotation={[-Math.PI / 2, 0, 0]} position={[0, p(indices.axial), 0]}    labelText="Axial"   labelColor="#4fc3f7" labelOffset={[1.1, 0.15, -1.1]} />
      <OrthoPlane url={url("coronal")} rotation={[0, 0, 0]}            position={[0, 0, p(indices.coronal)]}  labelText="Coronal" labelColor="#ffb74d" labelOffset={[-1.1, 1.1, 0]} />
      <OrthoPlane url={url("sagital")} rotation={[0, -Math.PI / 2, 0]} position={[p(indices.sagital), 0, 0]}  labelText="Sagital" labelColor="#81c784" labelOffset={[0.15, 1.1, -1.1]} />
    </Canvas>
  );
}

function BottomSlicePanel({ volumeId, axis, label, color, index, texIndex, onSliderChange, filter = "none", filterParams = null }) {
  const [displaySrc, setDisplaySrc] = useState(null);
  const [loading, setLoading] = useState(true);

  const filterQuery = buildFilterQuery(filter, filterParams);
  const targetSrc = `${API}/volumes/${volumeId}/slice?axis=${axis}&index=${texIndex}${filterQuery}`;

  useEffect(() => {
    setDisplaySrc(null);
    setLoading(true);
  }, [volumeId, axis, filter]);

  useEffect(() => {
    const img = new Image();
    img.onload = () => {
      setDisplaySrc(targetSrc);
      setLoading(false);
    };
    img.onerror = () => { setLoading(false); };
    img.src = targetSrc;
    return () => { img.onload = null; img.onerror = null; };
  }, [targetSrc]);

  return (
    <div
      style={{
        flex: 1,
        minWidth: 0,
        display: "flex",
        flexDirection: "column",
        background: "#161b22",
        border: `1px solid ${color}66`,
        borderRadius: 8,
        overflow: "hidden",
      }}
    >
      <div
        style={{
          padding: "4px 10px",
          borderBottom: "1px solid #21262d",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          flexShrink: 0,
          background: "#161b22",
        }}
      >
        <span
          style={{
            fontSize: 11,
            fontWeight: 700,
            color,
            textTransform: "uppercase",
            letterSpacing: "0.06em",
          }}
        >
          {label}
        </span>
        <span
          style={{
            background: "#0d0d0d",
            borderRadius: 4,
            padding: "1px 6px",
            fontSize: 11,
            color: "#ccc",
            fontFamily: "monospace",
          }}
        >
          {index}
        </span>
      </div>

      <div
        style={{
          flex: 1,
          background: "#000",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          position: "relative",
          overflow: "hidden",
          minHeight: 0,
        }}
      >
        {loading && (
          <div
            style={{
              width: 20,
              height: 20,
              border: "3px solid #21262d",
              borderTop: `3px solid ${color}`,
              borderRadius: "50%",
              animation: "spin 0.8s linear infinite",
            }}
          />
        )}
        {displaySrc && (
          <img
            src={displaySrc}
            alt={axis}
            style={{
              width: "100%",
              height: "100%",
              objectFit: "contain",
              display: "block",
            }}
          />
        )}
      </div>

      <div
        style={{
          padding: "5px 10px",
          borderTop: "1px solid #21262d",
          background: "#0d1117",
          flexShrink: 0,
        }}
      >
        <input
          type="range"
          min={0}
          max={180}
          value={index}
          onChange={(e) => onSliderChange(Number(e.target.value))}
          style={{ width: "100%", accentColor: color, cursor: "pointer" }}
        />
      </div>
    </div>
  );
}

export default function MainViewer() {
  const [allVolumes, setAllVolumes]   = useState([]);
  const [activeClass, setActiveClass] = useState("normal");
  const [modality, setModality]       = useState("T1");
  const [noise, setNoise]             = useState("0");
  const [rf, setRf]                   = useState("0");
  const [selectedId, setSelectedId]   = useState(null);
  const [activeFilter, setActiveFilter] = useState("none");
  const [filterParams, setFilterParams] = useState({ C: 12, iter: 5, lam: 0.25 });
  const [texFilterParams, setTexFilterParams] = useState({ C: 12, iter: 5, lam: 0.25 });
  const [indices, setIndices]         = useState({ axial: 90, sagital: 90, coronal: 90 });
  const [texIndices, setTexIndices]   = useState({ axial: 90, sagital: 90, coronal: 90 });
  const [controlsExpanded, setControlsExpanded] = useState(true);
  const [chatModalOpen, setChatModalOpen]       = useState(false);
  const debounceRef                   = useRef({});
  const preloadCancelRef              = useRef(null);
  const chatBootstrappedRef           = useRef(false);

  const handleSelectFilter = (filterId) => {
    setActiveFilter(filterId);
    const spec = FILTERS.find((f) => f.id === filterId);
    if (spec && filterId !== "none") {
      const defaults = { C: spec.defaultC, iter: spec.defaultIter, lam: spec.defaultLam };
      setFilterParams(defaults);
      setTexFilterParams(defaults);
    }
  };

  const handleFilterParamSlider = (key, val) => {
    setFilterParams((prev) => ({ ...prev, [key]: val }));
    const timerKey = `fparam_${key}`;
    clearTimeout(debounceRef.current[timerKey]);
    debounceRef.current[timerKey] = setTimeout(() => {
      setTexFilterParams((prev) => ({ ...prev, [key]: val }));
    }, 80);
  };

  const chat = useChatStore({
    setActiveClass,
    setModality,
    setNoise,
    setRf,
    setSelectedId,
    selectedId,
    activeClass,
    modality,
    noise,
    rf,
  });

  useEffect(() => {
    if (chatBootstrappedRef.current) return;
    chatBootstrappedRef.current = true;
    chat.open();
  }, []); // eslint-disable-line react-hooks/exhaustive-deps — arranque único equivalente al abrir FAB

  useEffect(() => {
    fetch(`${API}/volumes?page_size=200`)
      .then((r) => r.json())
      .then((data) => setAllVolumes(data.items || []))
      .catch(console.error);
  }, []);

  const classVolumes = useMemo(
    () => allVolumes.filter((v) => v.class === activeClass),
    [allVolumes, activeClass]
  );

  const filtered = useMemo(
    () => classVolumes.filter((v) =>
      String(v.modality).toUpperCase() === modality &&
      String(v.noise) === noise &&
      String(v.rf) === rf
    ),
    [classVolumes, modality, noise, rf]
  );

  useEffect(() => {
    if (filtered.length > 0) setSelectedId(filtered[0].volume_id);
    else setSelectedId(null);
  }, [filtered]);

  // Precarga todos los cortes en background, radiando desde el centro hacia afuera
  useEffect(() => {
    if (!selectedId) return;
    if (preloadCancelRef.current) preloadCancelRef.current();
    let cancelled = false;
    preloadCancelRef.current = () => { cancelled = true; };

    const axes = ["axial", "sagital", "coronal"];
    const orderedIndices = [];
    for (let d = 1; d <= 90; d++) { orderedIndices.push(90 + d); orderedIndices.push(90 - d); }
    const urls = orderedIndices.flatMap((i) =>
      axes.map((axis) => `${API}/volumes/${selectedId}/slice?axis=${axis}&index=${i}`)
    );
    const BATCH = 6;

    const run = async () => {
      await new Promise((r) => setTimeout(r, 700));
      for (let i = 0; i < urls.length; i += BATCH) {
        if (cancelled) break;
        await Promise.all(urls.slice(i, i + BATCH).map((src) =>
          new Promise((resolve) => { const img = new Image(); img.onload = img.onerror = resolve; img.src = src; })
        ));
      }
    };
    run();
    return () => { cancelled = true; };
  }, [selectedId]);


  const handleSlider = (axis, val) => {
    setIndices((prev) => ({ ...prev, [axis]: val }));
    clearTimeout(debounceRef.current[axis]);
    debounceRef.current[axis] = setTimeout(() => {
      setTexIndices((prev) => ({ ...prev, [axis]: val }));
    }, 50);
  };

  const toggleControlsAccordion = () => {
    setControlsExpanded((prev) => !prev);
  };

  const onControlsHeaderKeyDown = (e) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      toggleControlsAccordion();
    }
  };

  const filterSections = (
    <>
      {/* Clase + Modalidad en dos columnas */}
      <div style={{ display: "grid", gridTemplateColumns: "1.15fr 1fr", gap: 6 }}>
        <section className="filter-section">
          <h3 style={S.title}>Clase</h3>
          <div style={{ display: "flex", gap: 5, flexWrap: "nowrap", justifyContent: "center" }}>
            {["normal", "ms"].map((c) => (
              <FilterPill key={c} label={c === "normal" ? "🟢 Normal" : "🔴 MS"} active={activeClass === c} onClick={() => setActiveClass(c)} />
            ))}
          </div>
        </section>
        <section className="filter-section">
          <h3 style={S.title}>Modalidad</h3>
          <div style={{ display: "flex", gap: 5, flexWrap: "nowrap", justifyContent: "center" }}>
            {MODALITIES.map((m) => <FilterPill key={m} label={m} active={modality === m} onClick={() => setModality(m)} />)}
          </div>
        </section>
      </div>
      {/* Ruido + No Unif. RF en dos columnas para ahorrar espacio vertical */}
      <div style={{ display: "grid", gridTemplateColumns: "1.45fr 1fr", gap: 6 }}>
        <section className="filter-section">
          <h3 style={S.title}>Ruido (%)</h3>
          <div style={{ display: "flex", gap: 4, flexWrap: "wrap", justifyContent: "center" }}>
            {NOISES.map((n) => <FilterPill key={n} label={n} active={noise === n} onClick={() => setNoise(n)} />)}
          </div>
        </section>
        <section className="filter-section">
          <h3 style={S.title}>No Unif. RF (%)</h3>
          <div style={{ display: "flex", gap: 4, flexWrap: "wrap", justifyContent: "center" }}>
            {RFS.map((r) => <FilterPill key={r} label={r} active={rf === r} onClick={() => setRf(r)} />)}
          </div>
        </section>
      </div>
      <section className="filter-section">
        <h3 style={S.title}>Filtro</h3>
        <div style={{ display: "flex", gap: 5, flexWrap: "wrap", justifyContent: "center" }}>
          {FILTERS.map((f) => (
            <FilterPill
              key={f.id}
              label={f.label}
              active={activeFilter === f.id}
              onClick={() => handleSelectFilter(f.id)}
            />
          ))}
        </div>
      </section>
      <section className="filter-section filter-section-full">
        <h3 style={S.title}>Volumen</h3>
        <select
          value={selectedId || ""}
          onChange={(e) => setSelectedId(e.target.value)}
          style={{ width: "100%", background: "#1e1e1e", color: "#eee", border: "1px solid #444", borderRadius: 6, padding: "5px 8px", fontSize: 13 }}
        >
          {classVolumes.length === 0 && <option value="">Sin volúmenes</option>}
          {classVolumes.map((v) => {
            const [cls, mod, pn, rf_] = v.volume_id.split("_");
            const label = `${cls === "normal" ? "Normal" : "MS"} · ${mod?.toUpperCase()} · Ruido ${pn?.replace("pn", "")}% · RF ${rf_?.replace("rf", "")}%`;
            return <option key={v.volume_id} value={v.volume_id}>{label}</option>;
          })}
        </select>
      </section>
    </>
  );

  return (
    <div className="outer-wrap" style={{ display: "flex", flexDirection: "column", height: "100vh", background: "#0d0d0d", color: "#eee", fontFamily: "sans-serif" }}>
      <style>{`
        @keyframes spin { to { transform: rotate(360deg); } }
        @keyframes chatPulse {
          0%, 80%, 100% { transform: scale(0.7); opacity: 0.5; }
          40% { transform: scale(1); opacity: 1; }
        }
        /* ── tablet vertical / móvil grande ─────────────────── */
        @media (max-width: 768px) {
          .header-title    { display: none !important; }
          .top-row         { flex-direction: column !important; }
          .filters-aside   {
            width: 100% !important;
            border-right: none !important;
            border-bottom: 1px solid #2a2a2a;
            flex-direction: column !important;
            flex-wrap: nowrap !important;
            gap: 0 !important;
            padding: 0 !important;
            overflow-y: auto !important;
            flex-shrink: 0 !important;
            min-height: 0 !important;
            max-height: min(50vh, 480px);
          }
          .sidebar-chat-slot {
            flex: 0 0 auto !important;
            min-height: min(200px, 34vh) !important;
            max-height: min(260px, 38vh) !important;
            padding-bottom: 4px !important;
          }
          .content-col         { flex-direction: column-reverse !important; }
          .canvas-main         { height: 38vh !important; flex: none !important; min-height: 0 !important; }
          .canvas-stack        { flex: none !important; height: 38vh !important; min-height: 0 !important; }
          .bottom-panels       { height: auto !important; flex: none !important; min-height: 0 !important; gap: 6px !important; padding: 8px !important; }
          .outer-wrap          { height: 100svh !important; overflow: hidden !important; }
          .site-header         { justify-content: center !important; padding: 6px 12px !important; }
        }

        /* ── móvil pequeño (< 480 px) ────────────────────── */
        @media (max-width: 480px) {
          .filters-aside       { max-height: min(44vh, 380px) !important; }
          .sidebar-chat-slot   {
            min-height: min(160px, 28vh) !important;
            max-height: min(200px, 32vh) !important;
          }
          .canvas-main         { height: 32vh !important; }
          .canvas-stack        { height: 32vh !important; }
          .bottom-panels       { flex-wrap: wrap !important; gap: 4px !important; padding: 6px !important; }
          .site-header img     { height: 28px !important; }
        }

        /* ── pantalla grande (> 1440 px) ─────────────────── */
        @media (min-width: 1440px) {
          .filters-aside       { width: 350px !important; }
          .sidebar-chat-slot   { min-height: 0 !important; }
        }
        @media (min-width: 1920px) {
          .filters-aside       { width: 380px !important; }
        }
      `}</style>

      {/* ── Cabecera institucional ─────────────────────────────────────────── */}
      <div className="site-header" style={{ background: "#ffffff", display: "flex", alignItems: "center", justifyContent: "space-between", padding: "8px 24px", boxShadow: "0 1px 4px rgba(0,0,0,0.2)", flexShrink: 0, zIndex: 10 }}>
        <img src={unisimonLogo} alt="Universidad Simón Bolívar" style={{ height: 36, objectFit: "contain" }} />
        <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
          <div className="header-title" style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap", justifyContent: "flex-end" }}>
            <span style={{ fontSize: 13, fontWeight: 700, color: "#161b22", letterSpacing: "-0.01em" }}>
              🧠 Plataforma Interactiva de BrainWeb
            </span>
            <span style={{ fontSize: 11, fontWeight: 600, padding: "3px 9px", borderRadius: 20, border: "1px solid #1f6feb", color: "#1f6feb", background: "#1f6feb18" }}>
              BrainWeb SBD
            </span>
          </div>
          <a
            href="/docs/index.html"
            style={{
              fontSize: 12, fontWeight: 700, color: "#7c3aed", textDecoration: "none",
              whiteSpace: "nowrap", padding: "5px 13px", borderRadius: 20,
              border: "1px solid #7c3aed55", background: "#7c3aed14",
              display: "inline-flex", alignItems: "center", gap: 5,
              transition: "background 0.15s, border-color 0.15s",
            }}
            onMouseEnter={(e) => { e.currentTarget.style.background = "#7c3aed26"; e.currentTarget.style.borderColor = "#7c3aed99"; }}
            onMouseLeave={(e) => { e.currentTarget.style.background = "#7c3aed14"; e.currentTarget.style.borderColor = "#7c3aed55"; }}
          >
            📚 Docs
          </a>
        </div>
      </div>

      {/* ── Fila superior: filtros + canvas 3D ───────────────────────────── */}
      <div className="top-row" style={{ display: "flex", flex: "1 1 0", minHeight: 0 }}>

        <aside
          className="filters-aside sidebar-stack"
          style={{
            width: "clamp(300px, 23vw, 360px)",
            minWidth: 0,
            flexShrink: 0,
            borderRight: "1px solid #2a2a2a",
            display: "flex",
            flexDirection: "column",
            minHeight: 0,
            overflow: "hidden",
            background: "#0d0d0d",
          }}
        >
          {/* ── Controles (arriba, compacto para dejar amplio espacio al chat) ── */}
          <div
            style={{
              flex: "0 0 auto",
              minHeight: 0,
              display: "flex",
              flexDirection: "column",
              borderBottom: "1px solid #1f6feb44",
              background: "#0d1117",
              overflow: "hidden",
              position: "relative",
              zIndex: 3,
            }}
          >
            <div
              role="button"
              tabIndex={0}
              aria-expanded={controlsExpanded}
              onClick={(e) => { e.preventDefault(); toggleControlsAccordion(); }}
              onKeyDown={onControlsHeaderKeyDown}
              style={{
                padding: "8px 14px",
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                cursor: "pointer",
                userSelect: "none",
                flexShrink: 0,
                background: controlsExpanded
                  ? "linear-gradient(90deg, #1f6feb18 0%, transparent 100%)"
                  : "transparent",
                transition: "background 0.2s",
              }}
            >
              <span style={{ fontSize: 12, fontWeight: 700, color: "#4fc3f7", textTransform: "uppercase", letterSpacing: "0.08em" }}>⚙ Controles</span>
              <span aria-hidden style={{ color: "#4fc3f7", fontSize: 11 }}>{controlsExpanded ? "▲" : "▼"}</span>
            </div>

            <div
              style={{
                flex: 1,
                minHeight: 0,
                overflow: "hidden",
                maxHeight: controlsExpanded ? "100%" : 0,
                transition: "max-height 0.32s ease",
              }}
            >
              <div
                style={{
                  padding: "6px 10px 8px",
                  display: "flex",
                  flexDirection: "column",
                  gap: 7,
                  overflowY: "auto",
                  height: "100%",
                  boxSizing: "border-box",
                  borderTop: controlsExpanded ? "1px solid #21262d" : "none",
                }}
              >
                {filterSections}
              </div>
            </div>
          </div>

          {/* ── Chat (abajo, toma todo el resto disponible sin cortarse) ──── */}
          <div
            className="sidebar-chat-slot"
            style={{
              flex: 1,
              minHeight: 0,
              minWidth: 0,
              padding: "8px 10px 8px",
              display: "flex",
              flexDirection: "column",
              overflow: "hidden",
              borderTop: "1px solid #2a2a2a",
            }}
          >
            <ChatPanel
              variant="embedded"
              isOpen
              messages={chat.messages}
              currentOptions={chat.currentOptions}
              isLoading={chat.isLoading}
              onSendMessage={chat.sendMessage}
              onSelectOption={chat.selectOption}
              onReset={chat.reset}
              onClose={chat.close}
              onExpand={() => setChatModalOpen(true)}
            />
          </div>
        </aside>

        <div
          className="content-col"
          style={{
            flex: 1,
            display: "flex",
            flexDirection: activeFilter === "none" ? "column" : "row",
            minWidth: 0,
            minHeight: 0,
          }}
        >
          {(activeFilter === "none"
            ? [{ key: "original", title: null, filter: "none", filterParams: null }]
            : [
                {
                  key: "original",
                  title: `Original · ${activeClass === "normal" ? "Normal" : "MS"} · ${modality} · Ruido ${noise}% · RF ${rf}%`,
                  filter: "none",
                  filterParams: null,
                },
                {
                  key: "filtered",
                  title: `Con Filtro · ${FILTERS.find((f) => f.id === activeFilter)?.label || activeFilter}`,
                  filter: activeFilter,
                  filterParams: texFilterParams,
                },
              ]
          ).map((pane, idx) => (
            <div
              key={pane.key}
              style={{
                flex: 1,
                display: "flex",
                flexDirection: "column",
                minWidth: 0,
                minHeight: 0,
                borderLeft: idx > 0 ? "1px solid #2a2a2a" : "none",
              }}
            >
              {pane.title && (
                <div
                  style={{
                    padding: "6px 14px",
                    background: "#161b22",
                    borderBottom: "1px solid #21262d",
                    fontSize: 11,
                    fontWeight: 700,
                    color: idx === 0 ? "#8b949e" : "#4fc3f7",
                    textTransform: "uppercase",
                    letterSpacing: "0.06em",
                    flexShrink: 0,
                  }}
                >
                  {pane.title}
                </div>
              )}

              {pane.key === "filtered" && (
                <div
                  style={{
                    display: "flex",
                    alignItems: "stretch",
                    gap: 10,
                    padding: "6px 14px",
                    background: "#0d1117",
                    borderBottom: "1px solid #21262d",
                    flexShrink: 0,
                  }}
                >
                  {FILTER_PARAM_CONFIG.map(({ key, label, color, min, max, step }) => (
                    <div
                      key={key}
                      style={{
                        flex: 1,
                        minWidth: 0,
                        display: "flex",
                        flexDirection: "column",
                        background: "#161b22",
                        border: `1px solid ${color}66`,
                        borderRadius: 8,
                        overflow: "hidden",
                      }}
                    >
                      <div
                        style={{
                          padding: "3px 10px",
                          borderBottom: "1px solid #21262d",
                          display: "flex",
                          alignItems: "center",
                          justifyContent: "space-between",
                          background: "#161b22",
                        }}
                      >
                        <span
                          style={{
                            fontSize: 11,
                            fontWeight: 700,
                            color,
                            textTransform: "uppercase",
                            letterSpacing: "0.06em",
                          }}
                        >
                          {label}
                        </span>
                        <span
                          style={{
                            background: "#0d0d0d",
                            borderRadius: 4,
                            padding: "1px 6px",
                            fontSize: 11,
                            color: "#ccc",
                            fontFamily: "monospace",
                          }}
                        >
                          {key === "lam" ? Number(filterParams[key]).toFixed(2) : filterParams[key]}
                        </span>
                      </div>
                      <div
                        style={{
                          padding: "4px 10px",
                          background: "#0d1117",
                        }}
                      >
                        <input
                          type="range"
                          min={min}
                          max={max}
                          step={step}
                          value={filterParams[key]}
                          onChange={(e) => handleFilterParamSlider(key, Number(e.target.value))}
                          style={{ width: "100%", accentColor: color, cursor: "pointer" }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              )}

              <div className="canvas-stack" style={{ flex: 1, minHeight: 0, minWidth: 0, position: "relative", display: "flex", flexDirection: "column" }}>
                <main className="canvas-main" style={{ flex: 1, minWidth: 0, minHeight: 0 }}>
                  {selectedId ? (
                    <MRICanvas
                      volumeId={selectedId}
                      indices={indices}
                      texIndices={texIndices}
                      filter={pane.filter}
                      filterParams={pane.filterParams}
                    />
                  ) : (
                    <div style={{ display: "flex", alignItems: "center", justifyContent: "center", height: "100%", color: "#555" }}>
                      Selecciona un volumen para visualizar
                    </div>
                  )}
                </main>
              </div>

              <div
                style={{
                  position: "relative",
                  flexShrink: 0,
                  width: "100%",
                  zIndex: 1,
                }}
              >
                <div
                  className="bottom-panels"
                  style={{
                    display: "flex",
                    alignItems: "stretch",
                    gap: 10,
                    padding: "8px 14px",
                    borderTop: "1px solid #2a2a2a",
                    flexShrink: 0,
                    boxSizing: "border-box",
                    width: "100%",
                    height: 200,
                  }}
                >
                  {selectedId ? (
                    AXIS_CONFIG.map(({ axis, label, color }) => (
                      <BottomSlicePanel
                        key={axis}
                        volumeId={selectedId}
                        axis={axis}
                        label={label}
                        color={color}
                        index={indices[axis]}
                        texIndex={texIndices[axis]}
                        onSliderChange={(val) => handleSlider(axis, val)}
                        filter={pane.filter}
                        filterParams={pane.filterParams}
                      />
                    ))
                  ) : (
                    <div
                      style={{
                        flex: 1,
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "center",
                        color: "#555",
                      }}
                    >
                      Los cortes 2D aparecerán aquí
                    </div>
                  )}
                </div>
              </div>
            </div>
          ))}

        </div>{/* content-col */}
      </div>{/* top-row */}

      {chatModalOpen && (
        <>
          <div
            onClick={() => setChatModalOpen(false)}
            style={{
              position: "fixed", inset: 0, zIndex: 2000,
              background: "rgba(0,0,0,0.6)", backdropFilter: "blur(3px)",
            }}
          />
          <div
            className="chat-modal-container"
            style={{
              position: "fixed",
              top: "50%", left: "50%",
              transform: "translate(-50%, -50%)",
              zIndex: 2001,
              width: "min(660px, 90vw)",
              height: "min(80vh, 700px)",
              background: "#161b22",
              border: "1px solid #30363d",
              borderRadius: 14,
              boxShadow: "0 24px 64px rgba(0,0,0,0.7)",
              display: "flex", flexDirection: "column", overflow: "hidden",
            }}
          >
            <ChatPanel
              variant="modal"
              isOpen
              messages={chat.messages}
              currentOptions={chat.currentOptions}
              isLoading={chat.isLoading}
              onSendMessage={chat.sendMessage}
              onSelectOption={chat.selectOption}
              onReset={chat.reset}
              onClose={() => setChatModalOpen(false)}
            />
          </div>
          <style>{`
            @media (max-width: 767px) {
              .chat-modal-container {
                width: 100vw !important;
                height: 100svh !important;
                border-radius: 0 !important;
                top: 0 !important;
                left: 0 !important;
                transform: none !important;
              }
            }
          `}</style>
        </>
      )}

      <Footer />
    </div>
  );
}

const S = {
  title: { margin: "0 0 4px", fontSize: 11, color: "#888", textTransform: "uppercase", letterSpacing: 1 },
};
