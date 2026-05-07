import { useState, useEffect, useRef } from "react";
import "./App.css";

const API_BASE = "http://127.0.0.1:8000";

function UserIcon() {
  return (
    <svg
      className="chat-avatar-icon"
      viewBox="0 0 24 24"
      fill="currentColor"
      aria-hidden
    >
      <path d="M12 12c2.21 0 4-1.79 4-4s-1.79-4-4-4-4 1.79-4 4 1.79 4 4 4zm0 2c-2.67 0-8 1.34-8 4v2h16v-2c0-2.66-5.33-4-8-4z" />
    </svg>
  );
}

function AssistantIcon() {
  return (
    <svg
      className="chat-avatar-icon chat-avatar-icon--bot"
      viewBox="0 0 24 24"
      fill="currentColor"
      aria-hidden
    >
      <path d="M20 2H4c-1.1 0-2 .9-2 2v18l4-4h14c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2zm0 14H5.17L4 17.17V4h16v12zM7 9h10v2H7zm0-3h7v2H7z" />
    </svg>
  );
}

function SendIcon() {
  return (
    <svg
      viewBox="0 0 24 24"
      width="20"
      height="20"
      fill="currentColor"
      aria-hidden
    >
      <path d="M2.01 21L23 12 2.01 3 2 10l15 2-15 2z" />
    </svg>
  );
}

function PaperclipIcon() {
  return (
    <svg
      viewBox="0 0 24 24"
      width="20"
      height="20"
      fill="currentColor"
      aria-hidden
    >
      <path d="M16.5 6v11.5c0 2.21-1.79 4-4 4s-4-1.79-4-4V5a2.5 2.5 0 0 1 5 0v10.5c0 .55-.45 1-1 1s-1-.45-1-1V6H10v9.5a2.5 2.5 0 0 0 5 0V5a4 4 0 0 0-8 0v12.5c0 3.04 2.46 5.5 5.5 5.5s5.5-2.46 5.5-5.5V6h-1.5z" />
    </svg>
  );
}

export default function App() {
  const [query, setQuery] = useState("");
  const [messages, setMessages] = useState([]);
  const [streaming] = useState(false);
  const [uploadStatus, setUploadStatus] = useState(null);
  const bottomRef = useRef(null);
  const fileInputRef = useRef(null);
  const [uploadedFile, setUploadedFile] = useState(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const sendMessage = async () => {
    const newMessages = [...messages, { role: "user", text: query }];

    // 1. Add user message
    setMessages(newMessages);

    // 2. Add typing indicator (THIS IS STEP 3)
    setMessages([...newMessages, { role: "ai", text: "..." }]);

    setQuery("");

    const response = await fetch(
      `http://127.0.0.1:8000/chat?q=${encodeURIComponent(query)}`,
    );

    const reader = response.body.getReader();
    const decoder = new TextDecoder("utf-8");

    let aiText = "";

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      const chunk = decoder.decode(value);

      const lines = chunk.split("\n");

      for (let line of lines) {
        if (line.startsWith("data:")) {
          const content = line.replace("data:", "").trimStart();

          if (
            aiText.length > 0 &&
            !aiText.endsWith(" ") &&
            !content.startsWith("'") &&
            !content.startsWith(",") &&
            !content.startsWith(".")
          ) {
            aiText += " ";
          }

          aiText += content;

          setMessages((prev) => {
            const updated = [...prev];
            updated[updated.length - 1] = { role: "ai", text: aiText };
            return updated;
          });
        }
      }
    }
  };

  const onKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  const onFileChange = async (e) => {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;

    setUploadStatus("uploading");
    try {
      const formData = new FormData();
      formData.append("file", file);
      const res = await fetch(`${API_BASE}/upload`, {
        method: "POST",
        body: formData,
      });
      if (!res.ok) throw new Error(res.statusText);
      setUploadStatus("ok");
      setUploadedFile(file.name);
      setTimeout(() => setUploadStatus(null), 3200);
    } catch {
      setUploadStatus("error");
      setTimeout(() => setUploadStatus(null), 4000);
    }
  };

  return (
    <div className="chat-app">
      <header className="chat-header">
        <div className="chat-header-inner">
          <div className="chat-brand">
            <span className="chat-brand-mark" aria-hidden />
            <div>
              <h1 className="chat-title">Knowledge assistant</h1>
              <p className="chat-subtitle">
                RAG · ask questions about your documents
              </p>
            </div>
          </div>
          {uploadStatus && (
            <span
              className={`chat-toast chat-toast--${uploadStatus === "uploading" ? "info" : uploadStatus === "ok" ? "success" : "error"}`}
              role="status"
            >
              {uploadStatus === "uploading" && "Uploading…"}
              {uploadStatus === "ok" && "Document added to the index."}
              {uploadStatus === "error" && "Upload failed. Try again."}
            </span>
          )}
          {uploadedFile && (
            <div className="chat-file-indicator">
              📄 {uploadedFile} loaded
            </div>
          )}
          <button onClick={() => setUploadedFile(null)}>
            Clear
          </button>
        </div>
      </header>

      <main className="chat-main">
        <div className="chat-scroll">
          {messages.length === 0 ? (
            <div className="chat-empty">
              <h2 className="chat-empty-heading">What do you want to know?</h2>
              <p className="chat-empty-hint">
                Upload a file from the toolbar below, then ask questions
                grounded in your content. Answers stream in as they are
                generated.
              </p>
            </div>
          ) : (
            <div className="chat-messages">
              {messages.map((msg, i) => {
                const isUser = msg.role === "user";
                const isThinking =
                  msg.role === "ai" &&
                  streaming &&
                  i === messages.length - 1 &&
                  !msg.text;
                return (
                  <div
                    key={i}
                    className={`chat-row chat-row--${isUser ? "user" : "assistant"}`}
                  >
                    <div className="chat-row-inner">
                      <div
                        className={`chat-avatar chat-avatar--${isUser ? "user" : "bot"}`}
                      >
                        {isUser ? <UserIcon /> : <AssistantIcon />}
                      </div>
                      <div className="chat-bubble-wrap">
                        {isThinking ? (
                          <div className="chat-thinking" aria-live="polite">
                            <span />
                            <span />
                            <span />
                          </div>
                        ) : (
                          <div
                            className={`chat-bubble ${isUser ? "chat-bubble--user" : ""} ${msg.error ? "chat-bubble--error" : ""}`}
                          >
                            {msg.text || "…"}
                          </div>
                        )}
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
          <div ref={bottomRef} className="chat-scroll-anchor" />
        </div>
      </main>

      <footer className="chat-footer">
        <div className="chat-composer-wrap">
          <div className="chat-composer">
            <input
              ref={fileInputRef}
              type="file"
              className="chat-file-input"
              onChange={onFileChange}
              accept=".pdf,.txt,.md,.doc,.docx,.csv"
            />
            <button
              type="button"
              className="chat-icon-btn"
              onClick={() => fileInputRef.current?.click()}
              disabled={streaming}
              title="Upload document"
              aria-label="Upload document"
            >
              <PaperclipIcon />
            </button>
            <textarea
              className="chat-input"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={onKeyDown}
              placeholder="Message…"
              rows={1}
              disabled={streaming}
              onInput={(e) => {
                const el = e.target;
                el.style.height = "auto";
                el.style.height = `${Math.min(el.scrollHeight, 200)}px`;
              }}
            />
            <button
              type="button"
              className="chat-send"
              onClick={sendMessage}
              disabled={streaming || !query.trim()}
              title="Send"
              aria-label="Send message"
            >
              <SendIcon />
            </button>
          </div>
          <p className="chat-disclaimer">
            Replies may be inaccurate. Verify important information against your
            sources.
          </p>
        </div>
      </footer>
    </div>
  );
}
