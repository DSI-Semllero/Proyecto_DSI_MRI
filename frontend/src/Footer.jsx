export default function Footer() {
  const year = new Date().getFullYear();
  return (
    <footer style={styles.footer}>
      <div style={styles.inner}>
        <div style={styles.authors}>
          Stivenson Rincón · Manuel Marciales · Jhan Solano · Camila Roa Yañez · Daniel Rodríguez · Santiago Rendón
        </div>
        <div style={styles.advisor}>
          En acompañamiento del <strong>Prof. Antonio José Bravo</strong>
        </div>
        <div style={styles.copy}>
          © {year} Semillero de Investigación DSI — Universidad Simón Bolívar, sede Cúcuta.
          Todos los derechos reservados.
        </div>
      </div>
    </footer>
  );
}

const styles = {
  footer: {
    borderTop: "1px solid #21262d",
    background: "#0d1117",
    padding: "11px 24px",
    marginTop: "auto",
    flexShrink: 0,
  },
  inner: {
    maxWidth: 1100,
    margin: "0 auto",
    display: "flex",
    flexDirection: "column",
    alignItems: "center",
    gap: 3,
    textAlign: "center",
    lineHeight: 1.35,
  },
  authors: {
    fontSize: 12,
    color: "#c9d1d9",
    fontWeight: 600,
    letterSpacing: "0.02em",
  },
  advisor: {
    fontSize: 11,
    color: "#8b949e",
    fontStyle: "italic",
  },
  copy: {
    fontSize: 11,
    color: "#484f58",
    letterSpacing: "0.03em",
    marginTop: 2,
  },
};
