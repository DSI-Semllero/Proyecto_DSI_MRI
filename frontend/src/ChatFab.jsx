export default function ChatFab({ isOpen, hasPendingQuestion, onClick }) {
  return (
    <>
      <style>{`
        @keyframes chatfab-halo {
          0%, 100% {
            opacity: 0.4;
            transform: scale(1);
          }
          50% {
            opacity: 0.85;
            transform: scale(1.12);
          }
        }
        .chatfab-wrap {
          position: fixed;
          bottom: max(16px, env(safe-area-inset-bottom, 16px));
          right: max(16px, env(safe-area-inset-right, 16px));
          z-index: 1002;
          display: flex;
          flex-direction: row;
          align-items: center;
          justify-content: flex-end;
          gap: 0;
          pointer-events: none;
        }
        .chatfab-wrap > * {
          pointer-events: auto;
        }
        .chatfab-label {
          display: none;
          align-items: center;
          padding: 10px 14px;
          margin-right: 12px;
          border-radius: 999px;
          background: rgba(22, 27, 34, 0.92);
          border: 1px solid #30363d;
          color: #e6edf3;
          font-size: 13px;
          font-weight: 650;
          letter-spacing: 0.02em;
          white-space: nowrap;
          box-shadow: 0 6px 24px rgba(0, 0, 0, 0.45);
        }
        @media (max-width: 480px) {
          .chatfab-wrap {
            bottom: max(12px, env(safe-area-inset-bottom, 12px));
            right: max(12px, env(safe-area-inset-right, 12px));
          }
        }
        @media (min-width: 1200px) {
          .chatfab-wrap {
            bottom: max(28px, calc((100vw - 1600px) * 0.02 + 24px));
            right: max(28px, calc((100vw - 1600px) * 0.02 + 24px));
            gap: 0;
          }
          .chatfab-label {
            display: inline-flex;
          }
        }
        .chatfab-halo {
          position: absolute;
          inset: -10px;
          border-radius: 50%;
          background: radial-gradient(
            circle,
            rgba(31, 111, 235, 0.45) 0%,
            rgba(31, 111, 235, 0) 72%
          );
          animation: chatfab-halo 2.8s ease-in-out infinite;
          pointer-events: none;
          z-index: 0;
        }
        .chatfab-btn-inner {
          position: relative;
          z-index: 1;
        }
      `}</style>
      <div className="chatfab-wrap">
        {!isOpen && (
          <span className="chatfab-label" aria-hidden>
            Asistente MRI
          </span>
        )}
        <div style={{ position: "relative" }}>
          {!isOpen && <div className="chatfab-halo" aria-hidden />}
          <button
            type="button"
            className="chatfab-btn-inner"
            onClick={onClick}
            title={isOpen ? "Cerrar asistente" : "Abrir asistente MRI"}
            style={{
              width: isOpen ? "clamp(44px, 6vw, 52px)" : "clamp(48px, 7vw, 60px)",
              height: isOpen ? "clamp(44px, 6vw, 52px)" : "clamp(48px, 7vw, 60px)",
              borderRadius: "50%",
              background: isOpen ? "#21262d" : "#1f6feb",
              border: isOpen ? "2px solid #30363d" : "2px solid rgba(255,255,255,0.2)",
              color: "#fff",
              fontSize: isOpen ? 24 : 26,
              cursor: "pointer",
              boxShadow: isOpen
                ? "0 4px 16px rgba(0,0,0,0.5)"
                : "0 6px 24px rgba(31,111,235,0.45), 0 4px 16px rgba(0,0,0,0.45)",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              transition: "transform .2s, box-shadow .2s, width .2s, height .2s",
            }}
            onMouseEnter={(e) => {
              const t = e.currentTarget;
              t.style.transform = "scale(1.08)";
              if (!isOpen)
                t.style.boxShadow =
                  "0 8px 32px rgba(31,111,235,0.55), 0 4px 18px rgba(0,0,0,0.5)";
            }}
            onMouseLeave={(e) => {
              const t = e.currentTarget;
              t.style.transform = "scale(1)";
              if (!isOpen)
                t.style.boxShadow =
                  "0 6px 24px rgba(31,111,235,0.45), 0 4px 16px rgba(0,0,0,0.45)";
            }}
            aria-label={isOpen ? "Cerrar asistente MRI" : "Abrir asistente MRI"}
          >
            {isOpen ? "×" : "🤖"}
            {!isOpen && hasPendingQuestion && (
              <span
                style={{
                  position: "absolute",
                  top: 6,
                  right: 6,
                  width: 11,
                  height: 11,
                  borderRadius: "50%",
                  background: "#f85149",
                  border: "2px solid #0d1117",
                  zIndex: 2,
                }}
              />
            )}
          </button>
        </div>
      </div>
    </>
  );
}
