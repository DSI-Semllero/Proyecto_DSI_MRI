import { useEffect, useRef, useState } from "react";
import * as nifti from "nifti-reader-js";

async function loadVolume(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error("Error al descargar volumen");
  let buffer = await response.arrayBuffer();

  if (nifti.isCompressed(buffer)) {
    buffer = nifti.decompress(buffer);
  }

  if (!nifti.isNIFTI(buffer)) throw new Error("Archivo no válido");

  const header = nifti.readHeader(buffer);
  const image = nifti.readImage(header, buffer);

  return {
    data: new Float32Array(image),
    dimX: header.dims[1],
    dimY: header.dims[2],
    dimZ: header.dims[3],
  };
}

function getAxialSlice(volume, z) {
  const { data, dimX, dimY } = volume;
  const pixels = new Float32Array(dimX * dimY);

  for (let y = 0; y < dimY; y++) {
    const yFlipped = dimY - 1 - y;
    for (let x = 0; x < dimX; x++) {
      pixels[y * dimX + x] = data[z * dimX * dimY + yFlipped * dimX + x];
    }
  }

  return { pixels, width: dimX, height: dimY };
}

function getSagittalSlice(volume, x) {
  const { data, dimX, dimY, dimZ } = volume;
  const pixels = new Float32Array(dimZ * dimY);

  for (let z = 0; z < dimZ; z++) {
    const zFlipped = dimZ - 1 - z;
    for (let y = 0; y < dimY; y++) {
      pixels[zFlipped * dimY + y] = data[z * dimX * dimY + y * dimX + x];
    }
  }

  // width = dimY (izquierda-derecha), height = dimZ (arriba-abajo)
  return { pixels, width: dimY, height: dimZ };
}

function getCoronalSlice(volume, y) {
  const { data, dimX, dimY, dimZ } = volume;
  const pixels = new Float32Array(dimZ * dimX);

  for (let z = 0; z < dimZ; z++) {
    const zFlipped = dimZ - 1 - z;
    for (let x = 0; x < dimX; x++) {
      pixels[zFlipped * dimX + x] = data[z * dimX * dimY + y * dimX + x];
    }
  }

  return { pixels, width: dimX, height: dimZ };
}

// Normalización por percentil 2-98 para evitar que el fondo aplaste el contraste
function normalize(pixels) {
  const sorted = Float32Array.from(pixels).sort();
  const p2 = sorted[Math.floor(sorted.length * 0.02)];
  const p98 = sorted[Math.floor(sorted.length * 0.98)];
  const range = p98 - p2 || 1;

  const out = new Uint8ClampedArray(pixels.length);
  for (let i = 0; i < pixels.length; i++) {
    out[i] = Math.min(255, Math.max(0, ((pixels[i] - p2) / range) * 255));
  }

  return out;
}

function SliceCanvas({ slice, label }) {
  const canvasRef = useRef(null);

  useEffect(() => {
    if (!slice || !canvasRef.current) return;

    const canvas = canvasRef.current;
    const ctx = canvas.getContext("2d");
    const { pixels, width, height } = slice;

    canvas.width = width;
    canvas.height = height;

    const norm = normalize(pixels);
    const img = ctx.createImageData(width, height);

    for (let i = 0; i < norm.length; i++) {
      img.data[i * 4] = norm[i];
      img.data[i * 4 + 1] = norm[i];
      img.data[i * 4 + 2] = norm[i];
      img.data[i * 4 + 3] = 255;
    }

    ctx.putImageData(img, 0, 0);
  }, [slice]);

  return (
    <div style={{ display: "flex", flexDirection: "column", alignItems: "center" }}>
      <p style={{ margin: "0 0 6px", fontWeight: "bold" }}>{label}</p>
      <canvas
        ref={canvasRef}
        style={{
          width: 220,
          height: 220,
          border: "1px solid #555",
          background: "#000",
          imageRendering: "pixelated",
        }}
      />
    </div>
  );
}

export default function VolumeViewer({ url }) {
  const [volume, setVolume] = useState(null);
  const [error, setError] = useState(null);
  const [axialIdx, setAxialIdx] = useState(0);
  const [sagIdx, setSagIdx] = useState(0);
  const [corIdx, setCorIdx] = useState(0);

  useEffect(() => {
    if (!url) return;

    loadVolume(url)
      .then((vol) => {
        setVolume(vol);
        setAxialIdx(Math.floor(vol.dimZ / 2));
        setSagIdx(Math.floor(vol.dimX / 2));
        setCorIdx(Math.floor(vol.dimY / 2));
      })
      .catch((err) => setError(err.message));
  }, [url]);

  if (!url) return <p>Sin URL de volumen.</p>;
  if (error) return <p style={{ color: "red" }}>Error: {error}</p>;
  if (!volume) return <p>Cargando volumen...</p>;

  return (
    <div style={{ padding: 20, fontFamily: "sans-serif", color: "#eee", background: "#1a1a1a", minHeight: "100vh" }}>
      <h2 style={{ textAlign: "center" }}>MRI Viewer</h2>

      <div style={{ display: "flex", gap: 30, justifyContent: "center", flexWrap: "wrap" }}>

        <div>
          <SliceCanvas slice={getAxialSlice(volume, axialIdx)} label="Axial" />
          <input
            type="range" min={0} max={volume.dimZ - 1} value={axialIdx}
            onChange={(e) => setAxialIdx(Number(e.target.value))}
            style={{ width: "100%", marginTop: 8 }}
          />
          <p style={{ textAlign: "center", fontSize: 12, margin: 0 }}>
            Slice {axialIdx} / {volume.dimZ - 1}
          </p>
        </div>

        <div>
          <SliceCanvas slice={getSagittalSlice(volume, sagIdx)} label="Sagital" />
          <input
            type="range" min={0} max={volume.dimX - 1} value={sagIdx}
            onChange={(e) => setSagIdx(Number(e.target.value))}
            style={{ width: "100%", marginTop: 8 }}
          />
          <p style={{ textAlign: "center", fontSize: 12, margin: 0 }}>
            Slice {sagIdx} / {volume.dimX - 1}
          </p>
        </div>

        <div>
          <SliceCanvas slice={getCoronalSlice(volume, corIdx)} label="Coronal" />
          <input
            type="range" min={0} max={volume.dimY - 1} value={corIdx}
            onChange={(e) => setCorIdx(Number(e.target.value))}
            style={{ width: "100%", marginTop: 8 }}
          />
          <p style={{ textAlign: "center", fontSize: 12, margin: 0 }}>
            Slice {corIdx} / {volume.dimY - 1}
          </p>
        </div>

      </div>
    </div>
  );
}