import { useRef, useEffect } from "react";

export default function ChatPanel({ isOpen, messages, currentOptions, isLoading, onSendMessage, onSelectOption, onReset, onClose }) {
  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);

  useEffect(() => {
    if (isOpen) messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isOpen]);

  if (!isOpen) return null;

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      const text = e.target.value.trim();
      if (text) {
        onSendMessage(text);
        e.target.value = "";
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
    <div style={{
      position: "fixed", bottom: 84, right: 24, zIndex: 1001,
      width: 340, maxWidth: "calc(100vw - 48px)",
      height: 480, maxHeight: "calc(100vh - 120px)",
      background: "#161b22", border: "1px solid #30363d",
      borderRadius: 16, boxShadow: "0 8px 32px rgba(0,0,0,0.6)",
      display: "flex", flexDirection: "column", overflow: "hidden",
    }}>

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
        <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
          <button
            onClick={onReset}
            title="Nueva conversación"
            style={{
              background: "none", border: "none", color: "#8b949e",
              cursor: "pointer", fontSize: 14, padding: "2px 6px",
              borderRadius: 4, lineHeight: 1,
            }}
          >↺</button>
          <button
            onClick={onClose}
            style={{
              background: "none", border: "none", color: "#8b949e",
              cursor: "pointer", fontSize: 18, padding: "0 4px",
              lineHeight: 1,
            }}
          >×</button>
        </div>
      </div>

      {/* Messages */}
      <div style={{
        flex: 1, overflowY: "auto", padding: "12px 14px",
        display: "flex", flexDirection: "column", gap: 10,
      }}>
        {messages.map((msg, i) => (
          <div key={i} style={{
            display: "flex",
            justifyContent: msg.role === "user" ? "flex-end" : "flex-start",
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
          </div>
        ))}

        {/* Loading indicator */}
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

        {/* Option buttons */}
        {!isLoading && currentOptions.length > 0 && (
          <div style={{ display: "flex", flexWrap: "wrap", gap: 8, marginTop: 4 }}>
            {currentOptions.map((opt, i) => (
              <button
                key={i}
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
          placeholder="Describe qué quieres ver..."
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
          style={{
            background: "#1f6feb", border: "none", color: "#fff",
            borderRadius: "50%", width: 34, height: 34,
            cursor: isLoading ? "not-allowed" : "pointer",
            fontSize: 16, display: "flex", alignItems: "center", justifyContent: "center",
            opacity: isLoading ? 0.5 : 1, flexShrink: 0,
          }}
        >→</button>
      </div>

      <style>{`
        @keyframes chatPulse {
          0%, 80%, 100% { transform: scale(0.7); opacity: 0.5; }
          40% { transform: scale(1); opacity: 1; }
        }
      `}</style>
    </div>
  );
}
