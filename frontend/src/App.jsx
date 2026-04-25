import VolumeViewer from "./MRIViewer";
import DemoApiViewer from "./DemoApiViewer";
import SliceViewer3D from "./SliceViewer3D";

function LandingPage() {
  return (
    <div style={landing.page}>
      <div style={landing.hero}>
        <div style={{ fontSize: 48, marginBottom: 12 }}>🧠</div>
        <h1 style={landing.title}>Plataforma Interactiva de BrainWeb</h1>
        <p style={landing.subtitle}>Visualización de volúmenes MRI simulados — Base de Datos BrainWeb SBD</p>
      </div>

      <div style={landing.cards}>
        {/* Card Visor 3D */}
        <a href="/viewer" style={{ textDecoration: "none" }}>
          <div style={landing.card}>
            <div style={{ ...landing.cardPreview, borderColor: "#1f6feb" }}>
              <div style={landing.previewArt}>
                <span style={{ color: "#4fc3f7", fontSize: 11, fontFamily: "monospace" }}>AXIAL</span>
                <div style={{ display: "flex", gap: 4, alignItems: "center", margin: "6px 0" }}>
                  <div style={{ width: 50, height: 50, background: "#1a2a3a", border: "1px solid #1f6feb", borderRadius: 4, display: "flex", alignItems: "center", justifyContent: "center", color: "#4fc3f7", fontSize: 18 }}>⬛</div>
                  <div style={{ display: "flex", flexDirection: "column", gap: 3 }}>
                    <div style={{ width: 50, height: 22, background: "#1a3a2a", border: "1px solid #238636", borderRadius: 3 }} />
                    <div style={{ width: 50, height: 22, background: "#3a2a1a", border: "1px solid #9e6a03", borderRadius: 3 }} />
                  </div>
                </div>
                <span style={{ color: "#484f58", fontSize: 10 }}>↻ zoom · rotación libre</span>
              </div>
            </div>
            <div style={landing.cardBody}>
              <h2 style={{ ...landing.cardTitle, color: "#58a6ff" }}>Visor 3D Ortogonal</h2>
              <p style={landing.cardDesc}>Planos axial, sagital y coronal en escena 3D interactiva. Navegá entre cortes con sliders y rotá el modelo libremente.</p>
              <div style={{ ...landing.cardBtn, background: "#1f3a5f", color: "#58a6ff", border: "1px solid #1f6feb" }}>Abrir Visor 3D →</div>
            </div>
          </div>
        </a>

        {/* Card Demo */}
        <a href="/demo" style={{ textDecoration: "none" }}>
          <div style={landing.card}>
            <div style={{ ...landing.cardPreview, borderColor: "#238636" }}>
              <div style={landing.previewArt}>
                <div style={{ display: "flex", gap: 6, justifyContent: "center" }}>
                  {["AX", "SA", "CO"].map((l) => (
                    <div key={l} style={{ width: 44, height: 44, background: "#162016", border: "1px solid #238636", borderRadius: 4, display: "flex", alignItems: "center", justifyContent: "center", color: "#3fb950", fontSize: 10, fontWeight: 700 }}>{l}</div>
                  ))}
                </div>
                <span style={{ color: "#484f58", fontSize: 10, marginTop: 8, display: "block" }}>filtros · modalidad · ruido · RF</span>
              </div>
            </div>
            <div style={landing.cardBody}>
              <h2 style={{ ...landing.cardTitle, color: "#3fb950" }}>Explorador de Volúmenes</h2>
              <p style={landing.cardDesc}>Filtrá por modalidad (T1/T2/DP), nivel de ruido y no uniformidad RF. Vista de los 3 cortes PNG con metadata completa.</p>
              <div style={{ ...landing.cardBtn, background: "#1a2f1a", color: "#3fb950", border: "1px solid #238636" }}>Explorar Volúmenes →</div>
            </div>
          </div>
        </a>
      </div>

      <footer style={landing.footer}>
        BrainWeb Simulated Brain Database · Semillero DSI · Universidad Simón Bolívar
      </footer>
    </div>
  );
}

const landing = {
  page: { minHeight: "100vh", background: "#0d1117", color: "#e6edf3", fontFamily: "'Inter','Segoe UI',system-ui,sans-serif", display: "flex", flexDirection: "column", alignItems: "center" },
  hero: { textAlign: "center", padding: "60px 32px 32px" },
  title: { margin: "0 0 8px", fontSize: 28, fontWeight: 800, color: "#e6edf3", letterSpacing: "-0.02em" },
  subtitle: { margin: 0, fontSize: 14, color: "#8b949e", maxWidth: 500 },
  cards: { display: "flex", gap: 24, padding: "0 32px 48px", flexWrap: "wrap", justifyContent: "center", maxWidth: 900, width: "100%" },
  card: { flex: "1 1 320px", background: "#161b22", border: "1px solid #30363d", borderRadius: 12, overflow: "hidden", cursor: "pointer", transition: "border-color 0.15s, transform 0.15s", maxWidth: 400 },
  cardPreview: { background: "#0d1117", borderBottom: "1px solid #21262d", padding: 24, display: "flex", alignItems: "center", justifyContent: "center", minHeight: 120 },
  previewArt: { display: "flex", flexDirection: "column", alignItems: "center" },
  cardBody: { padding: "20px 24px" },
  cardTitle: { margin: "0 0 8px", fontSize: 17, fontWeight: 700 },
  cardDesc: { margin: "0 0 16px", fontSize: 13, color: "#8b949e", lineHeight: 1.6 },
  cardBtn: { display: "block", textAlign: "center", padding: "8px 16px", borderRadius: 6, fontSize: 13, fontWeight: 600 },
  footer: { marginTop: "auto", padding: "16px 32px", fontSize: 11, color: "#484f58", textAlign: "center" },
};

function App() {
  const path = window.location.pathname;
  if (path === "/demo") return <DemoApiViewer />;
  if (path === "/viewer") return <SliceViewer3D />;
  if (path === "/") return <LandingPage />;
  // fallback: viewer original de Jhan (NIfTI local)
  return <VolumeViewer url="https://niivue.github.io/niivue-demo-images/mni152.nii.gz" />;
}

export default App;
