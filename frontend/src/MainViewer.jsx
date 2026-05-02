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

const AXIS_CONFIG = [
  { axis: "axial",   label: "Axial",   color: "#4fc3f7" },
  { axis: "sagital", label: "Sagital", color: "#81c784" },
  { axis: "coronal", label: "Coronal", color: "#ffb74d" },
];

const INITIAL_PANEL_EXPANDED = { axial: true, sagital: true, coronal: true };

/** max-height CSS para animar acordeón de Controles */
const CONTROLS_BODY_MAX_CSS = "min(70vh, 720px)";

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

function MRICanvas({ volumeId, indices, texIndices }) {
  const p = (idx) => (idx - 90) / 90;
  const url = (axis) => `${API}/volumes/${volumeId}/slice?axis=${axis}&index=${texIndices[axis]}`;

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

// Cabecera en la franja inferior: abre/cierra el panel flotante sobre el 3D.
function BottomAxisHeader({ label, color, index, expanded, onToggle }) {
  const onHeaderKeyDown = (e) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      onToggle();
    }
  };

  return (
    <div
      style={{
        flex: 1,
        minWidth: 0,
        background: "#161b22",
        border: `1px solid ${expanded ? color : "#21262d"}`,
        borderRadius: 10,
        overflow: "hidden",
        boxShadow: expanded ? `0 0 0 1px ${color}40, 0 -2px 12px rgba(0,0,0,0.4)` : "none",
        transition: "border-color 0.2s, box-shadow 0.2s",
      }}
    >
      <div
        role="button"
        tabIndex={0}
        aria-expanded={expanded}
        aria-label={`${expanded ? "Cerrar" : "Abrir"} panel ${label}`}
        onClick={(e) => { e.preventDefault(); onToggle(); }}
        onKeyDown={onHeaderKeyDown}
        style={{
          padding: "6px 12px",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          flexShrink: 0,
          cursor: "pointer",
          outline: "none",
        }}
      >
        <span style={{ fontSize: 11, fontWeight: 700, color, textTransform: "uppercase", letterSpacing: "0.06em" }}>{label}</span>
        <span style={{ background: "#0d0d0d", borderRadius: 4, padding: "1px 6px", fontSize: 11, color: "#ccc" }}>{index}</span>
      </div>
    </div>
  );
}

// Panel flotante sobre el canvas 3D: imagen + slider + cerrar (mismo patrón sin-flicker).
function FloatingSlicePanel({ volumeId, axis, label, color, index, texIndex, onSliderChange, onClose, closing }) {
  const [displaySrc, setDisplaySrc] = useState(null);
  const [initialLoading, setInitialLoading] = useState(true);

  const targetSrc = `${API}/volumes/${volumeId}/slice?axis=${axis}&index=${texIndex}`;

  useEffect(() => {
    setDisplaySrc(null);
    setInitialLoading(true);
  }, [volumeId, axis]);

  useEffect(() => {
    const img = new Image();
    img.onload = () => {
      setDisplaySrc(targetSrc);
      setInitialLoading(false);
    };
    img.src = targetSrc;
    return () => { img.onload = null; };
  }, [targetSrc]);

  return (
    <div
      className={closing ? "slice-panel-closing" : undefined}
      style={{
        display: "flex",
        flexDirection: "column",
        background: "#161b22",
        border: `1px solid ${color}66`,
        borderRadius: 10,
        overflow: "hidden",
        boxShadow: "0 -12px 40px rgba(0,0,0,0.55), 0 0 0 1px #21262d",
        animation: closing ? undefined : "slicePanelFloatIn 0.36s ease-out",
        maxHeight: "min(52vh, 420px)",
        width: "100%",
      }}
    >
      <div style={{ padding: "5px 8px 5px 12px", borderBottom: "1px solid #21262d", display: "flex", alignItems: "center", justifyContent: "space-between", flexShrink: 0, background: "#161b22" }}>
        <span style={{ fontSize: 11, fontWeight: 700, color, textTransform: "uppercase", letterSpacing: "0.06em" }}>{label}</span>
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <span style={{ background: "#0d0d0d", borderRadius: 4, padding: "1px 6px", fontSize: 11, color: "#ccc", fontFamily: "monospace" }}>{index}</span>
          <button
            type="button"
            aria-label="Cerrar panel"
            onClick={(e) => { e.stopPropagation(); onClose(); }}
            style={{
              width: 26,
              height: 26,
              borderRadius: 6,
              border: "1px solid #30363d",
              background: "#21262d",
              color: "#8b949e",
              cursor: "pointer",
              fontSize: 18,
              lineHeight: 1,
              padding: 0,
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
            }}
          >
            ×
          </button>
        </div>
      </div>

      <div style={{ position: "relative", background: "#000", flex: "1 1 auto", minHeight: 140, display: "flex", alignItems: "center", justifyContent: "center", overflow: "hidden" }}>
        {initialLoading && (
          <div style={{ position: "absolute", width: 24, height: 24, border: "3px solid #21262d", borderTop: `3px solid ${color}`, borderRadius: "50%", animation: "spin 0.8s linear infinite", zIndex: 2 }} />
        )}
        {displaySrc && (
          <img src={displaySrc} alt={axis} style={{ width: "100%", height: "100%", objectFit: "contain", display: "block", maxHeight: "min(36vh, 320px)" }} />
        )}
        <div style={{ position: "absolute", top: 6, right: 6, background: "#00000088", borderRadius: 4, padding: "2px 5px", pointerEvents: "none" }}>
          <span style={{ fontSize: 9, fontWeight: 700, color: "#ffffff88", letterSpacing: "0.1em" }}>{label.toUpperCase()}</span>
        </div>
      </div>

      <div style={{ padding: "7px 12px", borderTop: "1px solid #21262d", background: "#0d1117", flexShrink: 0 }}>
        <input
          type="range" min={0} max={180} value={index}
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
  const [indices, setIndices]         = useState({ axial: 90, sagital: 90, coronal: 90 });
  const [texIndices, setTexIndices]   = useState({ axial: 90, sagital: 90, coronal: 90 });
  const [panelExpanded, setPanelExpanded] = useState(INITIAL_PANEL_EXPANDED);
  const [panelClosing, setPanelClosing]   = useState({ axial: false, sagital: false, coronal: false });
  const [controlsExpanded, setControlsExpanded] = useState(false);
  const [sliceHintDismissed, setSliceHintDismissed] = useState(false);
  const [sliceHintReady, setSliceHintReady] = useState(false);
  const [controlsHintDismissed, setControlsHintDismissed] = useState(false);
  const [controlsHintReady, setControlsHintReady] = useState(false);
  const debounceRef                   = useRef({});
  const preloadCancelRef              = useRef(null);
  const chatBootstrappedRef           = useRef(false);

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

  useEffect(() => {
    let t = null;

    const scheduleCollapse = () => {
      clearTimeout(t);
      t = setTimeout(() => {
        const axes = ["axial", "sagital", "coronal"];
        setPanelClosing({ axial: true, sagital: true, coronal: true });
        setTimeout(() => {
          setPanelExpanded({ axial: false, sagital: false, coronal: false });
          setPanelClosing({ axial: false, sagital: false, coronal: false });
        }, 360);
      }, 2000);
    };

    if (typeof document !== "undefined" && document.readyState === "complete") scheduleCollapse();
    else window.addEventListener("load", scheduleCollapse);

    return () => {
      window.removeEventListener("load", scheduleCollapse);
      clearTimeout(t);
    };
  }, []);

  useEffect(() => {
    setSliceHintDismissed(false);
    setSliceHintReady(false);
  }, [selectedId]);

  useEffect(() => {
    if (!selectedId || sliceHintDismissed) {
      setSliceHintReady(false);
      return;
    }
    const allCollapsed =
      !panelExpanded.axial && !panelExpanded.sagital && !panelExpanded.coronal;
    if (!allCollapsed) {
      setSliceHintReady(false);
      return;
    }
    const show = () => setSliceHintReady(true);
    const t = setTimeout(show, 850);
    return () => clearTimeout(t);
  }, [
    selectedId,
    sliceHintDismissed,
    panelExpanded.axial,
    panelExpanded.sagital,
    panelExpanded.coronal,
  ]);

  useEffect(() => {
    if (!sliceHintReady || sliceHintDismissed) return;
    const t = setTimeout(() => setSliceHintDismissed(true), 12000);
    return () => clearTimeout(t);
  }, [sliceHintReady, sliceHintDismissed]);

  useEffect(() => {
    if (controlsHintDismissed) {
      setControlsHintReady(false);
      return;
    }
    if (controlsExpanded) {
      setControlsHintReady(false);
      return;
    }
    const t = setTimeout(() => setControlsHintReady(true), 1400);
    return () => clearTimeout(t);
  }, [controlsExpanded, controlsHintDismissed]);

  useEffect(() => {
    if (!controlsHintReady || controlsHintDismissed) return;
    const t = setTimeout(() => setControlsHintDismissed(true), 12000);
    return () => clearTimeout(t);
  }, [controlsHintReady, controlsHintDismissed]);

  const togglePanelExpanded = (axis) => {
    setSliceHintDismissed(true);
    setPanelExpanded((prev) => ({ ...prev, [axis]: !prev[axis] }));
  };

  const closePanelExpanded = (axis) => {
    setPanelClosing((prev) => ({ ...prev, [axis]: true }));
    setTimeout(() => {
      setPanelExpanded((prev) => ({ ...prev, [axis]: false }));
      setPanelClosing((prev) => ({ ...prev, [axis]: false }));
    }, 360);
  };

  const handleSlider = (axis, val) => {
    setIndices((prev) => ({ ...prev, [axis]: val }));
    clearTimeout(debounceRef.current[axis]);
    debounceRef.current[axis] = setTimeout(() => {
      setTexIndices((prev) => ({ ...prev, [axis]: val }));
    }, 50);
  };

  const toggleControlsAccordion = () => {
    setControlsExpanded((prev) => {
      if (!prev) setControlsHintDismissed(true);
      return !prev;
    });
  };

  const onControlsHeaderKeyDown = (e) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      toggleControlsAccordion();
    }
  };

  const filterSections = (
    <>
      <section className="filter-section">
        <h3 style={S.title}>Clase</h3>
        <div style={{ display: "flex", gap: 8 }}>
          {["normal", "ms"].map((c) => (
            <FilterPill key={c} label={c === "normal" ? "🟢 Normal" : "🔴 MS"} active={activeClass === c} onClick={() => setActiveClass(c)} />
          ))}
        </div>
      </section>
      <section className="filter-section">
        <h3 style={S.title}>Modalidad</h3>
        <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
          {MODALITIES.map((m) => <FilterPill key={m} label={m} active={modality === m} onClick={() => setModality(m)} />)}
        </div>
      </section>
      <section className="filter-section">
        <h3 style={S.title}>Ruido (%)</h3>
        <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
          {NOISES.map((n) => <FilterPill key={n} label={n} active={noise === n} onClick={() => setNoise(n)} />)}
        </div>
      </section>
      <section className="filter-section">
        <h3 style={S.title}>No Unif. RF (%)</h3>
        <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
          {RFS.map((r) => <FilterPill key={r} label={r} active={rf === r} onClick={() => setRf(r)} />)}
        </div>
      </section>
      <section className="filter-section filter-section-full">
        <h3 style={S.title}>Volumen</h3>
        <select
          value={selectedId || ""}
          onChange={(e) => setSelectedId(e.target.value)}
          style={{ width: "100%", background: "#1e1e1e", color: "#eee", border: "1px solid #444", borderRadius: 6, padding: "6px 8px", fontSize: 13 }}
        >
          {classVolumes.length === 0 && <option value="">Sin volúmenes</option>}
          {classVolumes.map((v) => <option key={v.volume_id} value={v.volume_id}>{v.volume_id}</option>)}
        </select>
      </section>
    </>
  );

  return (
    <div className="outer-wrap" style={{ display: "flex", flexDirection: "column", height: "100vh", background: "#0d0d0d", color: "#eee", fontFamily: "sans-serif" }}>
      <style>{`
        @keyframes spin { to { transform: rotate(360deg); } }
        @keyframes slicePanelFloatIn {
          from { opacity: 0; transform: translateY(20px); }
          to   { opacity: 1; transform: translateY(0); }
        }
        @keyframes slicePanelFloatOut {
          from { opacity: 1; transform: translateY(0); }
          to   { opacity: 0; transform: translateY(16px); }
        }
        .slice-panel-closing {
          animation: slicePanelFloatOut 0.35s ease-in forwards;
          pointer-events: none;
        }
        @keyframes chatPulse {
          0%, 80%, 100% { transform: scale(0.7); opacity: 0.5; }
          40% { transform: scale(1); opacity: 1; }
        }
        @keyframes sliceHintIn {
          from { opacity: 0; transform: translate(-50%, 14px); }
          to { opacity: 1; transform: translate(-50%, 0); }
        }
        @keyframes controlsHintDropIn {
          from { opacity: 0; transform: translate(-50%, -10px); }
          to { opacity: 1; transform: translate(-50%, 0); }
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
          .slice-float-layer   {
            grid-template-columns: 1fr 1fr 1fr !important;
            align-items: end !important;
            padding: 0 8px 8px !important;
            gap: 6px !important;
          }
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
          .slice-float-layer   {
            grid-template-columns: 1fr !important;
            justify-items: center !important;
            padding: 0 6px 6px !important;
            gap: 4px !important;
          }
          .bottom-panels       { flex-wrap: wrap !important; gap: 4px !important; padding: 6px !important; }
          .site-header img     { height: 28px !important; }
        }

        /* ── pantalla grande (> 1440 px) ─────────────────── */
        @media (min-width: 1440px) {
          .filters-aside       { width: 320px !important; }
          .sidebar-chat-slot   { min-height: 200px !important; }
        }
        @media (min-width: 1920px) {
          .filters-aside       { width: 360px !important; }
        }
      `}</style>

      {/* ── Cabecera institucional ─────────────────────────────────────────── */}
      <div className="site-header" style={{ background: "#ffffff", display: "flex", alignItems: "center", justifyContent: "space-between", padding: "8px 24px", boxShadow: "0 1px 4px rgba(0,0,0,0.2)", flexShrink: 0, zIndex: 10 }}>
        <img src={unisimonLogo} alt="Universidad Simón Bolívar" style={{ height: 36, objectFit: "contain" }} />
        <div className="header-title" style={{ display: "flex", alignItems: "center", gap: 10 }}>
          <span style={{ fontSize: 13, fontWeight: 700, color: "#161b22", letterSpacing: "-0.01em" }}>
            🧠 Plataforma Interactiva de BrainWeb
          </span>
          <span style={{ fontSize: 11, fontWeight: 600, padding: "3px 9px", borderRadius: 20, border: "1px solid #1f6feb", color: "#1f6feb", background: "#1f6feb18" }}>
            BrainWeb SBD
          </span>
        </div>
      </div>

      {/* ── Fila superior: filtros + canvas 3D ───────────────────────────── */}
      <div className="top-row" style={{ display: "flex", flex: "1 1 0", minHeight: 0 }}>

        <aside
          className="filters-aside sidebar-stack"
          style={{
            width: "clamp(260px, 22vw, 320px)",
            minWidth: 0,
            flexShrink: 0,
            borderRight: "1px solid #2a2a2a",
            display: "flex",
            flexDirection: "column",
            minHeight: 0,
            overflow: "visible",
            background: "#0d0d0d",
          }}
        >
          <div
            className="sidebar-chat-slot"
            style={{
              flex: 1,
              minHeight: 0,
              minWidth: 0,
              padding: "12px 12px 8px",
              display: "flex",
              flexDirection: "column",
              overflow: "hidden",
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
            />
          </div>

          <div style={{ flexShrink: 0, borderTop: "1px solid #1f6feb44", background: "#0d1117", position: "relative", zIndex: 3 }}>
            <div
              role="button"
              tabIndex={0}
              aria-expanded={controlsExpanded}
              onClick={(e) => { e.preventDefault(); toggleControlsAccordion(); }}
              onKeyDown={onControlsHeaderKeyDown}
              style={{
                padding: "12px 14px",
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                cursor: "pointer",
                userSelect: "none",
                background: controlsExpanded
                  ? "linear-gradient(90deg, #1f6feb18 0%, transparent 100%)"
                  : "transparent",
                transition: "background 0.2s",
              }}
            >
              <span style={{ fontSize: 12, fontWeight: 700, color: "#4fc3f7", textTransform: "uppercase", letterSpacing: "0.08em" }}>⚙ Controles</span>
              <span aria-hidden style={{ color: "#4fc3f7", fontSize: 11 }}>{controlsExpanded ? "▼" : "◀"}</span>
            </div>

            {controlsHintReady && !controlsHintDismissed && !controlsExpanded && (
              <div
                role="status"
                aria-live="polite"
                style={{
                  position: "absolute",
                  left: "50%",
                  top: "100%",
                  marginTop: 6,
                  zIndex: 30,
                  maxWidth: "calc(100% - 24px)",
                  width: "max-content",
                  padding: "10px 36px 10px 12px",
                  background: "linear-gradient(155deg, #1f3a54 0%, #161b22 100%)",
                  border: "1px solid #58a6ff88",
                  borderRadius: 10,
                  boxShadow: "0 14px 32px rgba(0,0,0,0.5), 0 0 0 1px #21262d",
                  animation: "controlsHintDropIn 0.45s ease-out forwards",
                  pointerEvents: "auto",
                }}
              >
                <div
                  aria-hidden
                  style={{
                    position: "absolute",
                    left: "50%",
                    top: -8,
                    marginLeft: -7,
                    width: 14,
                    height: 14,
                    background: "#1f3a54",
                    borderLeft: "1px solid #58a6ff55",
                    borderTop: "1px solid #58a6ff55",
                    transform: "rotate(45deg)",
                  }}
                />
                <button
                  type="button"
                  aria-label="Cerrar aviso"
                  onClick={(e) => { e.preventDefault(); e.stopPropagation(); setControlsHintDismissed(true); }}
                  style={{
                    position: "absolute",
                    top: 6,
                    right: 8,
                    width: 24,
                    height: 24,
                    borderRadius: 6,
                    border: "1px solid #30363d",
                    background: "#21262d",
                    color: "#8b949e",
                    cursor: "pointer",
                    fontSize: 16,
                    lineHeight: 1,
                    padding: 0,
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                  }}
                >
                  ×
                </button>
                <p style={{ margin: 0, fontSize: 12.5, lineHeight: 1.48, color: "#e6edf3", position: "relative", zIndex: 1 }}>
                  <strong style={{ color: "#58a6ff" }}>Tocá «Controles»</strong>
                  {' '}para desplegar clase, modalidad, ruido, RF y el selector de volumen.
                </p>
              </div>
            )}
            <div
              style={{
                overflow: "hidden",
                maxHeight: controlsExpanded ? CONTROLS_BODY_MAX_CSS : 0,
                transition: "max-height 0.32s ease",
              }}
            >
              <div
                style={{
                  padding: "0 14px 16px",
                  paddingTop: 4,
                  display: "flex",
                  flexDirection: "column",
                  gap: 14,
                  maxHeight: "min(62vh, 640px)",
                  overflowY: controlsExpanded ? "auto" : "hidden",
                  borderTop: controlsExpanded ? "1px solid #21262d" : "none",
                }}
              >
                {filterSections}
              </div>
            </div>
          </div>
        </aside>

        <div className="content-col" style={{ flex: 1, display: "flex", flexDirection: "column", minWidth: 0 }}>

          <div className="canvas-stack" style={{ flex: 1, minHeight: 0, minWidth: 0, position: "relative", display: "flex", flexDirection: "column" }}>
            <main className="canvas-main" style={{ flex: 1, minWidth: 0, minHeight: 0 }}>
              {selectedId ? (
                <MRICanvas volumeId={selectedId} indices={indices} texIndices={texIndices} />
              ) : (
                <div style={{ display: "flex", alignItems: "center", justifyContent: "center", height: "100%", color: "#555" }}>
                  Selecciona un volumen para visualizar
                </div>
              )}
            </main>

            {selectedId && (
              <div
                className="slice-float-layer"
                style={{
                  position: "absolute",
                  inset: 0,
                  display: "grid",
                  gridTemplateColumns: "1fr 1fr 1fr",
                  gap: 10,
                  padding: "0 14px 10px",
                  alignItems: "end",
                  pointerEvents: "none",
                  zIndex: 5,
                }}
              >
                {AXIS_CONFIG.map(({ axis, label, color }) => (
                  <div key={axis} style={{ minWidth: 0, alignSelf: "end", justifySelf: "stretch", pointerEvents: (panelExpanded[axis] && !panelClosing[axis]) ? "auto" : "none" }}>
                    {(panelExpanded[axis] || panelClosing[axis]) && (
                      <FloatingSlicePanel
                        volumeId={selectedId}
                        axis={axis}
                        label={label}
                        color={color}
                        index={indices[axis]}
                        texIndex={texIndices[axis]}
                        onSliderChange={(val) => handleSlider(axis, val)}
                        onClose={() => closePanelExpanded(axis)}
                        closing={panelClosing[axis]}
                      />
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>

          <div
            style={{
              position: "relative",
              flexShrink: 0,
              width: "100%",
              zIndex: 1,
            }}
          >
            {selectedId && sliceHintReady && !sliceHintDismissed && (
              <div
                role="status"
                aria-live="polite"
                style={{
                  position: "absolute",
                  left: "50%",
                  bottom: "100%",
                  marginBottom: 6,
                  zIndex: 24,
                  maxWidth: "min(428px, calc(100vw - 40px))",
                  width: "max-content",
                  padding: "10px 32px 10px 12px",
                  background: "linear-gradient(155deg, #1f3a54 0%, #161b22 100%)",
                  border: "1px solid #58a6ff88",
                  borderRadius: 10,
                  boxShadow: "0 10px 32px rgba(0,0,0,0.45), 0 0 0 1px #21262d",
                  animation: "sliceHintIn 0.45s ease-out forwards",
                  pointerEvents: "auto",
                }}
              >
                <div
                  aria-hidden
                  style={{
                    position: "absolute",
                    left: "50%",
                    bottom: -8,
                    marginLeft: -8,
                    width: 14,
                    height: 14,
                    background: "#161b22",
                    borderRight: "1px solid #58a6ff55",
                    borderBottom: "1px solid #58a6ff55",
                    transform: "rotate(45deg)",
                  }}
                />
                <button
                  type="button"
                  aria-label="Cerrar aviso"
                  onClick={() => setSliceHintDismissed(true)}
                  style={{
                    position: "absolute",
                    top: 6,
                    right: 8,
                    width: 24,
                    height: 24,
                    borderRadius: 6,
                    border: "1px solid #30363d",
                    background: "#21262d",
                    color: "#8b949e",
                    cursor: "pointer",
                    fontSize: 16,
                    lineHeight: 1,
                    padding: 0,
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                  }}
                >
                  ×
                </button>
                <p style={{ margin: 0, fontSize: 12.5, lineHeight: 1.5, color: "#e6edf3", position: "relative", zIndex: 1 }}>
                  <strong style={{ color: "#58a6ff" }}>¿Ves axial, sagital o coronal abajo?</strong>
                  {' '}Hacé clic en cualquiera para desplegar el corte grande sobre el modelo&nbsp;3D.
                </p>
              </div>
            )}
            <div
              className="bottom-panels"
              style={{
                display: "flex",
                alignItems: "center",
                gap: 10,
                padding: "10px 14px",
                borderTop: "1px solid #2a2a2a",
                flexShrink: 0,
                boxSizing: "border-box",
                width: "100%",
                minHeight: 0,
              }}
            >
              {selectedId ? (
                AXIS_CONFIG.map(({ axis, label, color }) => (
                  <BottomAxisHeader
                    key={axis}
                    label={label}
                    color={color}
                    expanded={panelExpanded[axis]}
                    index={indices[axis]}
                    onToggle={() => togglePanelExpanded(axis)}
                  />
                ))
              ) : (
                <div style={{ flex: 1, display: "flex", alignItems: "center", justifyContent: "center", color: "#555" }}>
                  Los cortes 2D aparecerán aquí
                </div>
              )}
            </div>
          </div>

        </div>{/* content-col */}
      </div>{/* top-row */}

      <Footer />
    </div>
  );
}

const S = {
  title: { margin: "0 0 8px", fontSize: 11, color: "#888", textTransform: "uppercase", letterSpacing: 1 },
};
