/**
 * DemoApiViewer.jsx
 *
 * Visor de cortes MRI organizado por clase (Normal / Esclerosis Múltiple).
 * Consume GET /api/volumes/{id}/slice?axis=axial|sagital|coronal
 */

import { useEffect, useState, useMemo } from "react";
import unisimonLogo from "./assets/unisimon-logo.png";
import Footer from "./Footer";

const API = "/api";

const MODALITIES = ["T1", "T2", "DP"];
const NOISE_LEVELS = ["0", "1", "3", "5", "7", "9"];
const RF_LEVELS = ["0", "20", "40"];
const AXES = ["axial", "sagital", "coronal"];

const LABELS_AXIS = { axial: "Axial", sagital: "Sagital", coronal: "Coronal" };

function FilterPill({ label, active, onClick }) {
  return (
    <button
      onClick={onClick}
      style={{
        padding: "4px 12px",
        fontSize: 12,
        fontWeight: 600,
        borderRadius: 20,
        border: `1px solid ${active ? "#58a6ff" : "#30363d"}`,
        background: active ? "#1f3a5f" : "#161b22",
        color: active ? "#58a6ff" : "#8b949e",
        cursor: "pointer",
        transition: "all 0.15s",
        letterSpacing: "0.03em",
      }}
    >
      {label}
    </button>
  );
}

function SlicePanel({ volumeId, axis }) {
  const baseSrc = `${API}/volumes/${volumeId}/slice?axis=${axis}`;
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);
  const [retry, setRetry] = useState(0);

  // Reset al cambiar de volumen o eje
  useEffect(() => {
    setLoading(true);
    setError(false);
    setRetry(0);
  }, [volumeId, axis]);

  // Auto-retry: si lleva mas de 5s cargando, reintentar (max 3 veces)
  useEffect(() => {
    if (!loading) return;
    const timer = setTimeout(() => {
      if (loading && retry < 3) {
        setRetry((r) => r + 1);
      }
    }, 3000);
    return () => clearTimeout(timer);
  }, [loading, retry]);

  // Agregar retry al src para forzar nueva peticion
  const src = retry > 0 ? `${baseSrc}&_r=${retry}` : baseSrc;

  return (
    <div style={styles.sliceCard}>
      <div style={styles.sliceHeader}>
        <span style={styles.axisTag}>{LABELS_AXIS[axis]}</span>
      </div>
      <div className="slice-img-wrapper" style={styles.imgWrapper}>
        {loading && !error && (
          <div style={styles.spinner} />
        )}
        <img
          key={retry}
          src={src}
          alt={axis}
          style={{ ...styles.img, opacity: loading ? 0 : 1 }}
          onLoad={() => setLoading(false)}
          onError={() => {
            if (retry < 3) {
              setTimeout(() => setRetry((r) => r + 1), 2000);
            } else {
              setLoading(false);
              setError(true);
            }
          }}
        />
        {error && (
          <div style={styles.errorOverlay}>Cargando datos...</div>
        )}
        <div style={styles.imgOverlay}>
          <span style={styles.overlayAxis}>{LABELS_AXIS[axis].toUpperCase()}</span>
        </div>
      </div>
      <code style={styles.endpoint}>GET /api/volumes/{volumeId}/slice?axis={axis}</code>
    </div>
  );
}

export default function DemoApiViewer() {
  const [allVolumes, setAllVolumes] = useState([]);
  const [activeClass, setActiveClass] = useState("normal");
  const [modality, setModality] = useState("T1");
  const [noise, setNoise] = useState("3");
  const [rf, setRf] = useState("0");
  const [selectedId, setSelectedId] = useState("");
  const [error, setError] = useState(null);

  useEffect(() => {
    fetch(`${API}/volumes?page_size=200`)
      .then((r) => r.json())
      .then((data) => setAllVolumes(data.items ?? []))
      .catch((err) => setError(err.message));
  }, []);

  // Todos los volúmenes de la clase activa (para el combobox)
  const classVolumes = useMemo(() => {
    return allVolumes.filter((v) => v.class === activeClass);
  }, [allVolumes, activeClass]);

  // Volumen que coincide con los filtros activos
  const matchByFilters = useMemo(() => {
    return classVolumes.find((v) => {
      if (modality && v.modality?.toUpperCase() !== modality) return false;
      if (noise !== "" && String(v.noise) !== noise) return false;
      if (rf !== "" && String(v.rf) !== rf) return false;
      return true;
    });
  }, [classVolumes, modality, noise, rf]);

  // Auto-seleccionar cuando cambian filtros
  useEffect(() => {
    if (matchByFilters) {
      setSelectedId(matchByFilters.volume_id);
    } else if (classVolumes.length > 0 && !classVolumes.find((v) => v.volume_id === selectedId)) {
      setSelectedId(classVolumes[0].volume_id);
    }
  }, [matchByFilters, classVolumes]);

  // Cuando cambia el combobox, sincronizar filtros con el volumen seleccionado
  const handleSelectVolume = (id) => {
    setSelectedId(id);
    const vol = allVolumes.find((v) => v.volume_id === id);
    if (vol) {
      setModality(vol.modality?.toUpperCase() || "");
      setNoise(String(vol.noise));
      setRf(String(vol.rf));
    }
  };

  const formatVolumeName = (v) => {
    const cls = v.class === "normal" ? "Normal" : "MS";
    return `${cls} · ${v.modality?.toUpperCase()} — Ruido ${v.noise}% — RF ${v.rf}%`;
  };

  const toggle = (val, setter, current) =>
    setter(current === val ? "" : val);

  return (
    <div style={styles.page}>
      <style>{`
        @media (min-width: 1024px) {
          .slice-img-wrapper { aspect-ratio: 1.15 / 1 !important; }
        }
        @media (max-width: 640px) {
          .slices-grid { grid-template-columns: 1fr !important; }
          .main-content { padding: 16px 14px !important; }
          .class-selector { flex-direction: column !important; }
          .volume-selector { flex-direction: column !important; align-items: flex-start !important; }
          .volume-selector-select { max-width: 100% !important; width: 100% !important; }
        }
      `}</style>
      {/* ── Header institucional ── */}
      <div style={styles.uniBar}>
        <img src={unisimonLogo} alt="Universidad Simón Bolívar" style={styles.uniLogo} />
      </div>

      {/* ── Header ── */}
      <header style={styles.header}>
        <div style={styles.headerInner}>
          <div style={styles.logoArea}>
            <div style={styles.logoIcon}>🧠</div>
            <div>
              <h1 style={styles.title}>Plataforma Interactiva de BrainWeb</h1>
              <p style={styles.subtitle}>Visualización de volúmenes MRI simulados — Base de Datos BrainWeb SBD</p>
            </div>
          </div>
          <div style={styles.badge}>Demo · API → PNG</div>
        </div>
      </header>

      <main style={styles.main} className="main-content">
        {/* ── Selector de clase ── */}
        <div style={styles.classSelector} className="class-selector">
          {[
            { key: "normal", label: "Cerebro Normal", color: "#3fb950" },
            { key: "ms", label: "Esclerosis Múltiple (MS)", color: "#f78166" },
          ].map(({ key, label, color }) => (
            <button
              key={key}
              onClick={() => setActiveClass(key)}
              style={{
                ...styles.classBtn,
                borderColor: activeClass === key ? color : "#30363d",
                background: activeClass === key ? `${color}18` : "#161b22",
                color: activeClass === key ? color : "#8b949e",
                boxShadow: activeClass === key ? `0 0 0 1px ${color}40` : "none",
              }}
            >
              <span style={{ fontSize: 18, marginRight: 8 }}>
                {key === "normal" ? "🟢" : "🔴"}
              </span>
              {label}
              <span style={{
                marginLeft: 10, fontSize: 11,
                background: activeClass === key ? `${color}30` : "#21262d",
                color: activeClass === key ? color : "#8b949e",
                padding: "2px 8px", borderRadius: 10,
              }}>
                {allVolumes.filter(v => v.class === key).length} vol.
              </span>
            </button>
          ))}
        </div>

        {/* ── Panel de filtros ── */}
        <div style={styles.filterPanel}>
          <div style={styles.filterGroup}>
            <span style={styles.filterLabel}>Modalidad</span>
            <div style={styles.pillRow}>
              {MODALITIES.map((m) => (
                <FilterPill
                  key={m}
                  label={m}
                  active={modality === m}
                  onClick={() => toggle(m, setModality, modality)}
                />
              ))}
            </div>
          </div>

          <div style={styles.filterDivider} />

          <div style={styles.filterGroup}>
            <span style={styles.filterLabel}>Nivel de ruido (%)</span>
            <div style={styles.pillRow}>
              {NOISE_LEVELS.map((n) => (
                <FilterPill
                  key={n}
                  label={`${n}%`}
                  active={noise === n}
                  onClick={() => toggle(n, setNoise, noise)}
                />
              ))}
            </div>
          </div>

          <div style={styles.filterDivider} />

          <div style={styles.filterGroup}>
            <span style={styles.filterLabel}>No uniformidad RF (%)</span>
            <div style={styles.pillRow}>
              {RF_LEVELS.map((r) => (
                <FilterPill
                  key={r}
                  label={`${r}%`}
                  active={rf === r}
                  onClick={() => toggle(r, setRf, rf)}
                />
              ))}
            </div>
          </div>

        </div>

        {/* ── Selector de volumen ── */}
        <div style={styles.volumeSelector} className="volume-selector">
          <div style={styles.volumeSelectorLeft}>
            <span style={styles.volumeSelectorIcon}>🧬</span>
            <div>
              <span style={styles.volumeSelectorTitle}>Volumen activo</span>
              <span style={styles.volumeSelectorCount}>{classVolumes.length} disponibles</span>
            </div>
          </div>
          <div style={styles.selectWrapper} className="volume-selector-select">
            <select
              value={selectedId}
              onChange={(e) => handleSelectVolume(e.target.value)}
              style={styles.select}
            >
              {classVolumes.map((v) => (
                <option key={v.volume_id} value={v.volume_id}>
                  {formatVolumeName(v)}
                </option>
              ))}
            </select>
            <span style={styles.selectArrow}>▾</span>
          </div>
        </div>

        {selectedId && (
          <div style={{ display: "flex", justifyContent: "flex-end", marginBottom: 8 }}>
            <a
              href={`/viewer?volumeId=${selectedId}`}
              style={{
                display: "inline-flex",
                alignItems: "center",
                gap: 6,
                padding: "7px 14px",
                fontSize: 12,
                fontWeight: 700,
                borderRadius: 6,
                border: "1px solid #1f6feb",
                background: "#1f3a5f",
                color: "#58a6ff",
                textDecoration: "none",
                letterSpacing: "0.03em",
                transition: "background 0.15s",
              }}
            >
              Ver en 3D ↗
            </a>
          </div>
        )}

        {error && (
          <div style={styles.errorBox}>
            Error al conectar con la API: {error}
          </div>
        )}

        {/* ── Metadata del volumen seleccionado ── */}
        {selectedId && (() => {
          const vol = allVolumes.find(v => v.volume_id === selectedId);
          return vol ? (
            <div style={styles.metaBar}>
              <MetaItem label="ID" value={vol.volume_id} mono />
              <MetaItem label="Clase" value={vol.class === "normal" ? "Normal" : "Esclerosis Múltiple"} />
              <MetaItem label="Modalidad" value={vol.modality?.toUpperCase()} />
              <MetaItem label="Ruido" value={`${vol.noise}%`} />
              <MetaItem label="RF" value={`${vol.rf}%`} />
              <MetaItem label="Tamaño" value={`${(vol.size_bytes / 1024 / 1024).toFixed(1)} MB`} />
            </div>
          ) : null;
        })()}

        {/* ── Cortes MRI ── */}
        {selectedId ? (
          <div style={styles.slicesSection}>
            <div style={styles.slicesGrid} className="slices-grid">
              {AXES.map((axis) => (
                <SlicePanel key={axis} volumeId={selectedId} axis={axis} />
              ))}
            </div>
          </div>
        ) : (
          <div style={styles.emptyState}>
            {classVolumes.length === 0
              ? "No hay volúmenes disponibles."
              : "Selecciona un volumen para visualizar los cortes."}
          </div>
        )}
      </main>

      <Footer />
    </div>
  );
}

function MetaItem({ label, value, mono }) {
  return (
    <div style={styles.metaItem}>
      <span style={styles.metaLabel}>{label}</span>
      <span style={{ ...styles.metaValue, fontFamily: mono ? "monospace" : "inherit" }}>
        {value}
      </span>
    </div>
  );
}

const styles = {
  // Universidad header
  uniBar: {
    background: "#ffffff",
    display: "flex",
    justifyContent: "center",
    alignItems: "center",
    padding: "12px 32px",
    boxShadow: "0 1px 4px rgba(0,0,0,0.15)",
    position: "relative",
    zIndex: 10,
  },
  uniLogo: {
    height: 40,
    objectFit: "contain",
  },

  page: {
    minHeight: "100vh",
    background: "#0d1117",
    color: "#e6edf3",
    fontFamily: "'Inter', 'Segoe UI', system-ui, sans-serif",
    display: "flex",
    flexDirection: "column",
  },

  // Header
  header: {
    borderBottom: "1px solid #21262d",
    background: "#161b22",
    padding: "16px 32px",
  },
  headerInner: {
    maxWidth: 1100,
    margin: "0 auto",
    display: "flex",
    alignItems: "center",
    justifyContent: "space-between",
  },
  logoArea: {
    display: "flex",
    alignItems: "center",
    gap: 14,
  },
  logoIcon: {
    fontSize: 36,
    lineHeight: 1,
  },
  title: {
    margin: 0,
    fontSize: 20,
    fontWeight: 700,
    color: "#e6edf3",
    letterSpacing: "-0.02em",
  },
  subtitle: {
    margin: "2px 0 0",
    fontSize: 12,
    color: "#8b949e",
  },
  badge: {
    fontSize: 11,
    fontWeight: 600,
    padding: "4px 10px",
    borderRadius: 20,
    border: "1px solid #30363d",
    color: "#58a6ff",
    background: "#1f3a5f30",
    letterSpacing: "0.05em",
  },

  // Main
  main: {
    flex: 1,
    maxWidth: 1100,
    margin: "0 auto",
    padding: "28px 32px",
    width: "100%",
    boxSizing: "border-box",
  },

  // Class selector
  classSelector: {
    display: "flex",
    gap: 12,
    marginBottom: 20,
  },
  classBtn: {
    display: "flex",
    alignItems: "center",
    padding: "10px 20px",
    fontSize: 14,
    fontWeight: 600,
    borderRadius: 8,
    border: "1px solid",
    cursor: "pointer",
    transition: "all 0.15s",
    flex: 1,
    justifyContent: "center",
  },

  // Filter panel
  filterPanel: {
    background: "#161b22",
    border: "1px solid #21262d",
    borderRadius: 10,
    padding: "16px 20px",
    display: "flex",
    flexWrap: "wrap",
    gap: 16,
    alignItems: "center",
    marginBottom: 16,
  },
  filterGroup: {
    display: "flex",
    flexDirection: "column",
    gap: 8,
  },
  filterLabel: {
    fontSize: 10,
    fontWeight: 700,
    color: "#8b949e",
    textTransform: "uppercase",
    letterSpacing: "0.08em",
  },
  pillRow: {
    display: "flex",
    flexWrap: "wrap",
    gap: 6,
  },
  filterDivider: {
    width: 1,
    alignSelf: "stretch",
    background: "#21262d",
    margin: "0 4px",
  },
  // Volume selector
  volumeSelector: {
    display: "flex",
    alignItems: "center",
    justifyContent: "space-between",
    background: "linear-gradient(135deg, #161b22 0%, #1c2333 100%)",
    border: "1px solid #30363d",
    borderRadius: 10,
    padding: "14px 20px",
    marginBottom: 16,
    gap: 16,
  },
  volumeSelectorLeft: {
    display: "flex",
    alignItems: "center",
    gap: 10,
    flexShrink: 0,
  },
  volumeSelectorIcon: {
    fontSize: 24,
    lineHeight: 1,
  },
  volumeSelectorTitle: {
    display: "block",
    fontSize: 13,
    fontWeight: 700,
    color: "#e6edf3",
    letterSpacing: "-0.01em",
  },
  volumeSelectorCount: {
    display: "block",
    fontSize: 11,
    color: "#8b949e",
    marginTop: 1,
  },
  selectWrapper: {
    position: "relative",
    flex: 1,
    maxWidth: 420,
  },
  select: {
    width: "100%",
    padding: "10px 52px 10px 14px",
    fontSize: 13,
    fontWeight: 600,
    borderRadius: 8,
    border: "1px solid #30363d",
    background: "#0d1117",
    color: "#e6edf3",
    cursor: "pointer",
    appearance: "none",
    WebkitAppearance: "none",
    transition: "border-color 0.15s, box-shadow 0.15s",
    outline: "none",
  },
  selectArrow: {
    position: "absolute",
    right: 12,
    top: "50%",
    transform: "translateY(-50%)",
    color: "#58a6ff",
    fontSize: 14,
    pointerEvents: "none",
  },

  // Error
  errorBox: {
    background: "#3d1f1f",
    border: "1px solid #f78166",
    borderRadius: 8,
    padding: "12px 16px",
    color: "#f78166",
    fontSize: 13,
    marginBottom: 16,
  },

  // Metadata bar
  metaBar: {
    display: "flex",
    flexWrap: "wrap",
    gap: 0,
    background: "#161b22",
    border: "1px solid #21262d",
    borderRadius: 8,
    overflow: "hidden",
    marginBottom: 20,
  },
  metaItem: {
    display: "flex",
    flexDirection: "column",
    padding: "10px 18px",
    borderRight: "1px solid #21262d",
    minWidth: 90,
  },
  metaLabel: {
    fontSize: 10,
    fontWeight: 700,
    color: "#8b949e",
    textTransform: "uppercase",
    letterSpacing: "0.06em",
    marginBottom: 3,
  },
  metaValue: {
    fontSize: 13,
    fontWeight: 600,
    color: "#e6edf3",
  },

  // Slices
  slicesSection: {
    marginTop: 4,
  },
  slicesGrid: {
    display: "grid",
    gridTemplateColumns: "repeat(3, 1fr)",
    gap: 16,
  },
  sliceCard: {
    background: "#161b22",
    border: "1px solid #21262d",
    borderRadius: 10,
    overflow: "hidden",
    display: "flex",
    flexDirection: "column",
  },
  sliceHeader: {
    padding: "10px 14px",
    borderBottom: "1px solid #21262d",
    display: "flex",
    alignItems: "center",
    justifyContent: "space-between",
  },
  axisTag: {
    fontSize: 12,
    fontWeight: 700,
    color: "#58a6ff",
    textTransform: "uppercase",
    letterSpacing: "0.06em",
  },
  imgWrapper: {
    position: "relative",
    background: "#000",
    aspectRatio: "1 / 1",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
  },
  img: {
    width: "100%",
    height: "100%",
    objectFit: "contain",
    display: "block",
  },
  imgOverlay: {
    position: "absolute",
    top: 8,
    right: 8,
    background: "#00000088",
    borderRadius: 4,
    padding: "2px 6px",
  },
  overlayAxis: {
    fontSize: 9,
    fontWeight: 700,
    color: "#ffffff88",
    letterSpacing: "0.1em",
  },
  endpoint: {
    display: "block",
    padding: "8px 14px",
    fontSize: 10,
    color: "#8b949e",
    background: "#0d1117",
    borderTop: "1px solid #21262d",
    wordBreak: "break-all",
    lineHeight: 1.5,
  },

  // Spinner
  spinner: {
    position: "absolute",
    width: 28,
    height: 28,
    border: "3px solid #21262d",
    borderTop: "3px solid #58a6ff",
    borderRadius: "50%",
    animation: "spin 0.8s linear infinite",
    zIndex: 2,
  },
  errorOverlay: {
    position: "absolute",
    fontSize: 12,
    color: "#8b949e",
    zIndex: 2,
  },

  // Empty state
  emptyState: {
    marginTop: 60,
    textAlign: "center",
    color: "#8b949e",
    fontSize: 14,
  },

  // Footer
  footer: {
    borderTop: "1px solid #21262d",
    padding: "14px 32px",
    textAlign: "center",
    fontSize: 11,
    color: "#484f58",
    letterSpacing: "0.04em",
  },
};
