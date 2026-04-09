/**
 * DemoApiViewer.jsx
 *
 * Visor de cortes MRI organizado por clase (Normal / Esclerosis Múltiple).
 * Consume GET /api/volumes/{id}/slice?axis=axial|sagital|coronal
 */

import { useEffect, useState, useMemo } from "react";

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
  const src = `${API}/volumes/${volumeId}/slice?axis=${axis}`;
  return (
    <div style={styles.sliceCard}>
      <div style={styles.sliceHeader}>
        <span style={styles.axisTag}>{LABELS_AXIS[axis]}</span>
      </div>
      <div style={styles.imgWrapper}>
        <img src={src} alt={axis} style={styles.img} />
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

  // Filtrar volúmenes según clase + filtros activos
  const filtered = useMemo(() => {
    return allVolumes.filter((v) => {
      if (v.class !== activeClass) return false;
      if (modality && v.modality?.toUpperCase() !== modality.toLowerCase() &&
          v.modality?.toUpperCase() !== modality) return false;
      if (noise !== "" && String(v.noise) !== noise) return false;
      if (rf !== "" && String(v.rf) !== rf) return false;
      return true;
    });
  }, [allVolumes, activeClass, modality, noise, rf]);

  // Auto-seleccionar primer resultado cuando cambian filtros
  useEffect(() => {
    if (filtered.length > 0) {
      setSelectedId(filtered[0].volume_id);
    } else {
      setSelectedId("");
    }
  }, [filtered]);

  const toggle = (val, setter, current) =>
    setter(current === val ? "" : val);

  return (
    <div style={styles.page}>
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

      <main style={styles.main}>
        {/* ── Selector de clase ── */}
        <div style={styles.classSelector}>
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

          {/* Selector manual */}
          <div style={styles.filterDivider} />
          <div style={styles.filterGroup}>
            <span style={styles.filterLabel}>Volumen</span>
            <select
              value={selectedId}
              onChange={(e) => setSelectedId(e.target.value)}
              style={styles.select}
            >
              <option value="">— sin resultados —</option>
              {filtered.map((v) => (
                <option key={v.volume_id} value={v.volume_id}>
                  {v.volume_id}
                </option>
              ))}
            </select>
          </div>
        </div>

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
            <div style={styles.slicesGrid}>
              {AXES.map((axis) => (
                <SlicePanel key={axis} volumeId={selectedId} axis={axis} />
              ))}
            </div>
          </div>
        ) : (
          <div style={styles.emptyState}>
            {filtered.length === 0
              ? "No hay volúmenes con los filtros seleccionados."
              : "Selecciona un volumen para visualizar los cortes."}
          </div>
        )}
      </main>

      <footer style={styles.footer}>
        BrainWeb Simulated Brain Database · Plataforma Interactiva de BrainWeb · Semillero DSI
      </footer>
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
  select: {
    padding: "6px 12px",
    fontSize: 13,
    borderRadius: 6,
    border: "1px solid #30363d",
    background: "#0d1117",
    color: "#e6edf3",
    minWidth: 220,
    cursor: "pointer",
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
