export default function ChatFab({ isOpen, hasPendingQuestion, onClick }) {
  return (
    <div style={{ position: "fixed", bottom: 24, right: 24, zIndex: 1002 }}>
      <button
        onClick={onClick}
        title={isOpen ? "Cerrar asistente" : "Abrir asistente MRI"}
        style={{
          position: "relative",
          width: 52, height: 52, borderRadius: "50%",
          background: isOpen ? "#21262d" : "#1f6feb",
          border: isOpen ? "2px solid #30363d" : "none",
          color: "#fff", fontSize: 22,
          cursor: "pointer", boxShadow: "0 4px 16px rgba(0,0,0,0.5)",
          display: "flex", alignItems: "center", justifyContent: "center",
          transition: "all .2s",
        }}
        onMouseEnter={(e) => { e.currentTarget.style.transform = "scale(1.1)"; }}
        onMouseLeave={(e) => { e.currentTarget.style.transform = "scale(1)"; }}
        aria-label={isOpen ? "Cerrar asistente MRI" : "Abrir asistente MRI"}
      >
        {isOpen ? "×" : "🤖"}
        {!isOpen && hasPendingQuestion && (
          <span style={{
            position: "absolute", top: 6, right: 6,
            width: 10, height: 10, borderRadius: "50%",
            background: "#f85149", border: "2px solid #0d1117",
          }} />
        )}
      </button>
    </div>
  );
}
