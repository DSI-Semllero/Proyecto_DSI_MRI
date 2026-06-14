import { useRef, useEffect, useState } from "react";

export default function ChatPanel({
  variant = "floating",
  isOpen,
  messages,
  currentOptions,
  isLoading,
  onSendMessage,
  onSelectOption,
  onReset,
  onClose,
  onExpand,
}) {
  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);
  const embedded = variant === "embedded";
  const isModal = variant === "modal";
  const [embeddedMinimized, setEmbeddedMinimized] = useState(false);

  useEffect(() => {
    if (!embeddedMinimized && (embedded || isOpen)) messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, embedded, embeddedMinimized, isOpen]);

  if (!embedded && !isModal && !isOpen) return null;

  const handleCloseClick = () => {
    if (embedded) setEmbeddedMinimized(true);
    else onClose();
  };

  if (embedded && embeddedMinimized) {
    return (
      <button
        type="button"
        onClick={() => setEmbeddedMinimized(false)}
        aria-label="Expandir asistente MRI"
        style={{
          width: "100%",
          padding: "10px 14px",
          flexShrink: 0,
          display: "flex",
          alignItems: "center",
          gap: 8,
          background: "#0d1117",
          border: "1px solid #30363d",
          borderRadius: 12,
          color: "#e6edf3",
          cursor: "pointer",
          fontSize: 13,
          fontWeight: 650,
          textAlign: "left",
          fontFamily: "inherit",
        }}
      >
        <span style={{ fontSize: 18 }} aria-hidden>🤖</span>
        <span style={{ flex: 1 }}>Asistente MRI</span>
        <span style={{ color: "#8b949e", fontSize: 11 }}>▸</span>
      </button>
    );
  }

  const rootStyle = (embedded || isModal)
    ? {
        flex: 1,
        minHeight: 0,
        width: "100%",
        display: "flex",
        flexDirection: "column",
        overflow: "hidden",
        background: "#161b22",
        border: "1px solid #30363d",
        borderRadius: 12,
        boxShadow: "none",
      }
    : {
        position: "fixed",
        bottom: "max(84px, env(safe-area-inset-bottom, 84px))",
        right: "max(16px, env(safe-area-inset-right, 24px))",
        zIndex: 1001,
        width: "min(340px, calc(100vw - 32px))",
        height: "min(560px, calc(100svh - 96px))",
        background: "#161b22",
        border: "1px solid #30363d",
        borderRadius: 16,
        boxShadow: "0 8px 32px rgba(0,0,0,0.6)",
        display: "flex",
        flexDirection: "column",
        overflow: "hidden",
      };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      const text = inputRef.current?.value.trim();
      if (text) {
        onSendMessage(text);
        inputRef.current.value = "";
      }
    }
  };

  const handleSendClick = () => {
    const text = inputRef.current?.value.trim();
    if (text) {
      onSendMessage(text);
      inputRef.current.value = "";
    }
  };

  return (
    <div style={rootStyle}>
      {/* Header */}
      <div style={{
        padding: "12px 16px", borderBottom: "1px solid #21262d",
        display: "flex", alignItems: "center", justifyContent: "space-between",
        background: "#0d1117", flexShrink: 0,
      }}>
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <span style={{ fontSize: 18 }}>🤖</span>
          <span style={{ fontSize: 13, fontWeight: 700, color: "#e6edf3" }}>Asistente MRI</span>
        </div>
        <div style={{ display: "flex", gap: 6, alignItems: "center" }}>
          {embedded && onExpand && (
            <button
              onClick={onExpand}
              title="Abrir chat en ventana grande"
              aria-label="Abrir chat en ventana grande"
              style={{
                background: "transparent", border: "none", color: "#8b949e",
                cursor: "pointer", padding: 4, borderRadius: 5,
                display: "flex", alignItems: "center",
              }}
              onMouseEnter={(e) => { e.currentTarget.style.background = "rgba(139,148,158,0.15)"; }}
              onMouseLeave={(e) => { e.currentTarget.style.background = "transparent"; }}
            >
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2">
                <polyline points="15 3 21 3 21 9"/>
                <polyline points="9 21 3 21 3 15"/>
                <line x1="21" y1="3" x2="14" y2="10"/>
                <line x1="3" y1="21" x2="10" y2="14"/>
              </svg>
            </button>
          )}
          {(!embedded || isModal) && (
            <>
              <button
                onClick={onReset}
                title="Nueva conversación"
                aria-label="Nueva conversación"
                style={{
                  background: "none", border: "none", color: "#8b949e",
                  cursor: "pointer", fontSize: 14, padding: "2px 6px",
                  borderRadius: 4, lineHeight: 1,
                }}
              >↺</button>
              <button
                onClick={handleCloseClick}
                aria-label="Cerrar asistente"
                style={{
                  background: "none", border: "none", color: "#8b949e",
                  cursor: "pointer", fontSize: 18, padding: "0 4px",
                  lineHeight: 1,
                }}
              >×</button>
            </>
          )}
        </div>
      </div>

      {/* Messages */}
      <div style={{
        flex: 1, overflowY: "auto", padding: "12px 14px",
        display: "flex", flexDirection: "column", gap: 10,
        minHeight: 0,
      }}>
        {messages.map((msg, i) => (
          <div key={i} style={{
            display: "flex",
            flexDirection: "column",
            alignItems: msg.role === "user" ? "flex-end" : "flex-start",
          }}>
            <div style={{
              maxWidth: "82%",
              background: msg.role === "user" ? "#1f6feb" : "#21262d",
              color: "#e6edf3",
              borderRadius: msg.role === "user" ? "14px 14px 4px 14px" : "14px 14px 14px 4px",
              padding: "8px 12px",
              fontSize: 13,
              lineHeight: 1.5,
            }}>
              {msg.content}
            </div>
            {msg.options && msg.options.length > 0 && (
              <div style={{ display: "flex", flexWrap: "wrap", gap: 8, marginTop: 6 }}>
                {msg.options.map((opt, j) => (
                  <button
                    key={j}
                    onClick={() => onSelectOption(opt)}
                    style={{
                      background: "#1a3a4a", border: "1px solid #4fc3f7",
                      color: "#4fc3f7", borderRadius: 20,
                      padding: "5px 14px", fontSize: 12,
                      cursor: "pointer", transition: "all .15s",
                    }}
                    onMouseEnter={(e) => {
                      e.currentTarget.style.background = "#1f6feb";
                      e.currentTarget.style.borderColor = "#1f6feb";
                      e.currentTarget.style.color = "#fff";
                    }}
                    onMouseLeave={(e) => {
                      e.currentTarget.style.background = "#1a3a4a";
                      e.currentTarget.style.borderColor = "#4fc3f7";
                      e.currentTarget.style.color = "#4fc3f7";
                    }}
                  >
                    {opt}
                  </button>
                ))}
              </div>
            )}
          </div>
        ))}

        {isLoading && (
          <div style={{ display: "flex", justifyContent: "flex-start" }}>
            <div style={{
              background: "#21262d", borderRadius: "14px 14px 14px 4px",
              padding: "10px 14px", display: "flex", gap: 5, alignItems: "center",
            }}>
              {[0, 1, 2].map((i) => (
                <span key={i} style={{
                  width: 7, height: 7, borderRadius: "50%",
                  background: "#4fc3f7",
                  animation: `chatPulse 1.2s ease-in-out ${i * 0.2}s infinite`,
                  display: "inline-block",
                }} />
              ))}
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Input */}
      <div style={{
        padding: "10px 12px", borderTop: "1px solid #21262d",
        display: "flex", gap: 8, alignItems: "center",
        background: "#0d1117", flexShrink: 0,
      }}>
        <input
          ref={inputRef}
          type="text"
          placeholder="Escribe tu pregunta o describe qué quieres ver..."
          disabled={isLoading}
          onKeyDown={handleKeyDown}
          style={{
            flex: 1, background: "#161b22", border: "1px solid #30363d",
            color: "#e6edf3", borderRadius: 20,
            padding: "7px 14px", fontSize: 13, outline: "none",
          }}
        />
        <button
          onClick={handleSendClick}
          disabled={isLoading}
          aria-label="Enviar mensaje"
          style={{
            background: "#1f6feb", border: "none", color: "#fff",
            borderRadius: "50%", width: 44, height: 44,
            cursor: isLoading ? "not-allowed" : "pointer",
            fontSize: 20, display: "flex", alignItems: "center", justifyContent: "center",
            opacity: isLoading ? 0.5 : 1, flexShrink: 0,
          }}
        >→</button>
      </div>

    </div>
  );
}
