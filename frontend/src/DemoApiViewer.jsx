/**
 * DemoApiViewer.jsx — Demo sencillo
 *
 * Consume la API real y muestra las imágenes con <img src="...">.
 * Sin nifti-reader-js, sin canvas, sin descompresión en el cliente.
 * La API hace todo el trabajo pesado y devuelve un PNG listo.
 *
 * Endpoint usado: GET /api/volumes/{id}/slice?axis=axial&index=90
 */

import { useEffect, useState } from "react";

const API = "/api";

export default function DemoApiViewer() {
  const [volumes, setVolumes] = useState([]);
  const [selectedId, setSelectedId] = useState("");
  const [error, setError] = useState(null);

  // Cargar la lista de volúmenes al montar
  useEffect(() => {
    fetch(`${API}/volumes?page_size=200`)
      .then((r) => r.json())
      .then((data) => setVolumes(data.items))
      .catch((err) => setError(err.message));
  }, []);

  return (
    <div style={styles.page}>
      <h1 style={styles.title}>Demo: API → Imagen</h1>
      <p style={styles.sub}>
        La API convierte el volumen MRI a PNG y el frontend solo hace{" "}
        <code>&lt;img src=&quot;/api/volumes/.../slice&quot;&gt;</code>
      </p>

      {/* Selector */}
      <select
        value={selectedId}
        onChange={(e) => setSelectedId(e.target.value)}
        style={styles.select}
      >
        <option value="">-- Seleccionar volumen --</option>
        {volumes.map((v) => (
          <option key={v.volume_id} value={v.volume_id}>
            {v.volume_id}
          </option>
        ))}
      </select>

      {error && <p style={{ color: "red" }}>{error}</p>}

      {/* Imágenes: 3 planos, puro <img> */}
      {selectedId && (
        <>
          <p style={styles.endpoint}>
            Endpoints consumidos:
          </p>

          <div style={styles.grid}>
            {["axial", "sagital", "coronal"].map((axis) => {
              const src = `${API}/volumes/${selectedId}/slice?axis=${axis}`;
              return (
                <div key={axis} style={styles.card}>
                  <p style={styles.label}>{axis}</p>
                  <img src={src} alt={axis} style={styles.img} />
                  <code style={styles.code}>GET {src}</code>
                </div>
              );
            })}
          </div>
        </>
      )}
    </div>
  );
}

const styles = {
  page: {
    minHeight: "100vh",
    background: "#1a1a2e",
    color: "#eee",
    fontFamily: "system-ui, sans-serif",
    display: "flex",
    flexDirection: "column",
    alignItems: "center",
    padding: 24,
  },
  title: { margin: "0 0 4px", fontSize: 28 },
  sub: { color: "#9ca3af", fontSize: 14, marginBottom: 20, textAlign: "center" },
  select: {
    padding: "10px 16px",
    fontSize: 15,
    borderRadius: 6,
    border: "1px solid #444",
    background: "#2e303a",
    color: "#eee",
    width: 340,
  },
  endpoint: { marginTop: 20, fontSize: 13, color: "#6b7280" },
  grid: {
    display: "flex",
    gap: 24,
    marginTop: 16,
    flexWrap: "wrap",
    justifyContent: "center",
  },
  card: {
    display: "flex",
    flexDirection: "column",
    alignItems: "center",
  },
  label: { fontWeight: "bold", margin: "0 0 8px", fontSize: 16 },
  img: {
    width: 240,
    height: 240,
    border: "2px solid #444",
    borderRadius: 4,
    background: "#000",
  },
  code: {
    marginTop: 8,
    fontSize: 11,
    color: "#6b7280",
    background: "#2e303a",
    padding: "4px 8px",
    borderRadius: 4,
    maxWidth: 300,
    wordBreak: "break-all",
  },
};
