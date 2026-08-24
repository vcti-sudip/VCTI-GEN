import { useEffect, useRef, useState } from "react";
import type { FormEvent } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import rehypeRaw from "rehype-raw";
import rehypeSanitize from "rehype-sanitize";
import {
  Bot,
  ChevronLeft,
  ChevronRight,
  Check,
  Clipboard,
  Copy,
  Eye,
  FileText,
  FolderOpen,
  Image as ImageIcon,
  LogOut,
  Menu,
  Moon,
  Plus,
  Paperclip,
  RefreshCw,
  Search,
  Send,
  Shield,
  Sparkles,
  Square,
  Sun,
  Trash2,
  Upload,
  User,
  Users,
  X,
} from "lucide-react";
import "./App.css";

const API = import.meta.env.VITE_API_BASE ?? "http://localhost:8000/api";
type UserInfo = {
  id: string;
  email: string;
  display_name: string;
  role: "admin" | "user";
  can_upload: boolean;
};
type Tool = { name: string; args?: Record<string, unknown>; status?: string };
type Msg = {
  id: string;
  role: "user" | "assistant";
  content: string;
  metadata?: { tools_used?: Tool[]; sources?: Source[]; generation_ms?: number };
  pending?: boolean;
  created_at?: string;
};
type Chat = { id: string; title: string; updated_at: string };
type Doc = {
  document_id: string;
  filename: string;
  status: string;
  file_size?: number;
  content_type?: string;
  created_at?: string;
  updated_at?: string;
};
type ImageRef = { id: string; page_number?: number; ocr_text?: string; width?: number; height?: number };
type Source = { source: string; page?: number | string; score?: number; chunk: string; images?: ImageRef[] };
const headers = (token: string, json = true) => ({
  ...(json ? { "Content-Type": "application/json" } : {}),
  Authorization: `Bearer ${token}`,
});
const detail = (data: unknown, fallback: string) =>
  typeof data === "object" && data && "detail" in data
    ? String(data.detail)
    : fallback;
const openingChatTitle = (text: string) => {
  const ignored = new Set([
    "a", "an", "and", "are", "at", "can", "could", "do", "does", "for",
    "how", "i", "in", "is", "it", "me", "of", "on", "please", "tell",
    "the", "to", "was", "what", "when", "where", "which", "who", "why", "you",
  ]);
  const words = text.match(/[A-Za-z0-9]+(?:[-'][A-Za-z0-9]+)?/g) ?? [];
  const selected = words.filter((word) => !ignored.has(word.toLowerCase()));
  return (selected.length ? selected : words)
    .slice(0, 3)
    .map((word) => word[0].toUpperCase() + word.slice(1))
    .join(" ");
};
const bytes = (value?: number) => {
  if (!value) return "—";
  const units = ["B", "KB", "MB", "GB"];
  const power = Math.min(Math.floor(Math.log(value) / Math.log(1024)), units.length - 1);
  return `${(value / 1024 ** power).toFixed(power ? 1 : 0)} ${units[power]}`;
};
const dateLabel = (value?: string) => value ? new Date(value).toLocaleDateString() : "—";

export default function App() {
  const [session, setSession] = useState<{
    token: string;
    user: UserInfo;
  } | null>(() => {
    const v = localStorage.getItem("vcti-session");
    return v ? JSON.parse(v) : null;
  });
  const logout = () => {
    localStorage.removeItem("vcti-session");
    setSession(null);
  };
  return session ? (
    <Workspace {...session} logout={logout} />
  ) : (
    <Landing
      login={(value) => {
        localStorage.setItem("vcti-session", JSON.stringify(value));
        setSession(value);
      }}
    />
  );
}

function Landing({
  login,
}: {
  login: (value: { token: string; user: UserInfo }) => void;
}) {
  const [signup, setSignup] = useState(false),
    [email, setEmail] = useState(""),
    [password, setPassword] = useState(""),
    [name, setName] = useState(""),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const r = await fetch(`${API}/auth/${signup ? "signup" : "login"}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          email,
          password,
          display_name: name || undefined,
        }),
      });
      const data = await r.json();
      if (!r.ok) throw Error(detail(data, "Unable to authenticate"));
      login({ token: data.access_token, user: data.user });
    } catch (x) {
      setError(x instanceof Error ? x.message : "Unable to authenticate");
    } finally {
      setBusy(false);
    }
  }
  return (
    <main className="auth-page">
      <section className="auth-copy">
        <div className="brand-mark">
          <Sparkles size={18} />
        </div>
        <p className="eyebrow">VCTI GEN</p>
        <h1>Knowledge work, made conversational.</h1>
        <p>
          Securely use your documents and live tools in one focused workspace.
        </p>
        <div className="auth-points">
          <span>
            <Check size={15} /> Private chat history
          </span>
          <span>
            <Check size={15} /> Live agent status
          </span>
          <span>
            <Check size={15} /> Document-aware answers
          </span>
        </div>
      </section>
      <section className="auth-card">
        <p className="eyebrow">WELCOME</p>
        <h2>{signup ? "Create your account" : "Sign in to VCTI Gen"}</h2>
        <form onSubmit={submit}>
          {signup && (
            <label>
              Name
              <input
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Your name"
              />
            </label>
          )}
          <label>
            Email
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
          </label>
          <label>
            Password
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              minLength={8}
              required
            />
          </label>
          {error && <p className="form-error">{error}</p>}
          <button className="primary-btn" disabled={busy}>
            {busy ? "Please wait…" : signup ? "Create account" : "Sign in"}
          </button>
        </form>
        <button
          className="text-btn"
          onClick={() => {
            setSignup(!signup);
            setError("");
          }}
        >
          {signup
            ? "Already have an account? Sign in"
            : "Need an account? Sign up"}
        </button>
      </section>
    </main>
  );
}

function Workspace({
  token,
  user,
  logout,
}: {
  token: string;
  user: UserInfo;
  logout: () => void;
}) {
  const [chats, setChats] = useState<Chat[]>([]),
    [active, setActive] = useState<string | null>(null),
    [messages, setMessages] = useState<Msg[]>([]),
    [docs, setDocs] = useState<Doc[]>([]),
    [query, setQuery] = useState(""),
    [search, setSearch] = useState(""),
    [stage, setStage] = useState(""),
    [error, setError] = useState(""),
    [theme, setTheme] = useState<"light" | "dark">(
      () => (localStorage.getItem("vcti-theme") as "light" | "dark") || "light",
    ),
    [online, setOnline] = useState(false),
    [menu, setMenu] = useState(false),
    [sidebarCollapsed, setSidebarCollapsed] = useState(
      () => localStorage.getItem("vcti-sidebar-collapsed") === "true",
    ),
    [recentChatsOpen, setRecentChatsOpen] = useState(() => localStorage.getItem("vcti-recent-chats-open") === "true"),
    [documentsOpen, setDocumentsOpen] = useState(false),
    [contextLoaded, setContextLoaded] = useState(false),
    [dashboard, setDashboard] = useState(false),
    [profileOpen, setProfileOpen] = useState(false),
    [draggingFile, setDraggingFile] = useState(false),
    [imageModal, setImageModal] = useState<{ url: string; label: string } | null>(null),
    [aborter, setAborter] = useState<AbortController | null>(null);
  const end = useRef<HTMLDivElement>(null),
    inputRef = useRef<HTMLTextAreaElement>(null),
    uploadRef = useRef<HTMLInputElement>(null),
    chatsRequest = useRef(0),
    loading = !!aborter;
  const api = (path: string, init: RequestInit = {}) =>
    fetch(`${API}${path}`, {
      ...init,
      headers: {
        ...headers(token, !(init.body instanceof FormData)),
        ...(init.headers || {}),
      },
    });
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem("vcti-theme", theme);
  }, [theme]);
  useEffect(() => {
    localStorage.setItem("vcti-sidebar-collapsed", String(sidebarCollapsed));
  }, [sidebarCollapsed]);
  useEffect(() => {
    end.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, stage]);
  useEffect(() => {
    const saved = localStorage.getItem("vcti-active-chat");
    if (saved) void open(saved);
  }, []);
  useEffect(() => {
    void refresh();
    const i = setInterval(() => void health(), 30_000);
    return () => clearInterval(i);
  }, []);
  useEffect(() => {
    const i = setTimeout(() => void loadChats(), 250);
    return () => clearTimeout(i);
  }, [search]);
  async function health() {
    if (document.visibilityState === "hidden") return;
    try {
      setOnline((await fetch(`${API}/health`)).ok);
    } catch {
      setOnline(false);
    }
  }
  async function refresh() {
    await Promise.all([loadChats(), loadDocs(), health()]);
  }
  async function loadChats(term = search) {
    const requestId = ++chatsRequest.current;
    const r = await api(
      `/conversations${term ? `?search=${encodeURIComponent(term)}` : ""}`,
    );
    if (r.ok && requestId === chatsRequest.current) {
      setChats((await r.json()).conversations || []);
    }
  }
  async function loadDocs() {
    const r = await api("/rag/documents");
    if (r.ok) setDocs((await r.json()).documents || []);
  }
  async function open(id: string) {
    const r = await api(`/conversations/${id}`);
    if (r.ok) {
      const x = await r.json();
      setActive(id);
      localStorage.setItem("vcti-active-chat", id);
      setMessages(x.messages || []);
      setMenu(false);
    }
  }
  async function newChat() {
    const r = await api("/conversations", {
      method: "POST",
      body: JSON.stringify({ title: "New chat" }),
    });
    if (r.ok) {
      const created = await r.json();
      setActive(created.id);
      localStorage.setItem("vcti-active-chat", created.id);
      setMessages([]);
      setSearch("");
      setRecentChatsOpen(true);
      localStorage.setItem("vcti-recent-chats-open", "true");
      setChats((current) => [created, ...current.filter((chat) => chat.id !== created.id)]);
      await loadChats("");
      setMenu(false);
      inputRef.current?.focus();
    }
  }
  async function rename(chat: Chat) {
    const title = prompt("Rename chat", chat.title)?.trim();
    if (title) {
      await api(`/conversations/${chat.id}`, {
        method: "PATCH",
        body: JSON.stringify({ title }),
      });
      await loadChats();
    }
  }
  async function removeChat(id: string) {
    if (!confirm("Delete this chat permanently?")) return;
    const r = await api(`/conversations/${id}`, { method: "DELETE" });
    if (r.ok) {
      if (id === active) {
        setActive(null);
        localStorage.removeItem("vcti-active-chat");
        setMessages([]);
      }
      await loadChats();
    }
  }
  async function upload(file: File) {
    const form = new FormData();
    form.append("file", file);
    const r = await api("/rag/documents", { method: "POST", body: form });
    if (!r.ok)
      setError(detail(await r.json().catch(() => null), "Upload failed"));
    else await loadDocs();
  }
  async function viewDocument(filename: string) {
    const r = await api(`/rag/documents/open/${encodeURIComponent(filename)}`);
    if (!r.ok) return setError("Unable to open document");
    const url = URL.createObjectURL(await r.blob());
    window.open(url, "_blank", "noopener,noreferrer");
    setTimeout(() => URL.revokeObjectURL(url), 60_000);
  }
  async function previewImage(image: ImageRef, label: string) {
    const r = await api(`/rag/images/${image.id}`);
    if (!r.ok) return setError("Unable to load source image");
    const url = URL.createObjectURL(await r.blob());
    setImageModal({ url, label });
  }
  async function deleteDoc(name: string) {
    if (!confirm(`Delete ${name}?`)) return;
    const r = await api(`/rag/documents/${encodeURIComponent(name)}`, {
      method: "DELETE",
    });
    if (!r.ok)
      setError(detail(await r.json().catch(() => null), "Delete failed"));
    else await loadDocs();
  }
  async function send(text = query) {
    const content = text.trim();
    if (!content || loading) return;
    setQuery("");
    setError("");
    setContextLoaded(false);
    if (active) {
      const title = openingChatTitle(content);
      if (title) {
        setChats((current) =>
          current.map((chat) =>
            chat.id === active && chat.title === "New chat" ? { ...chat, title } : chat,
          ),
        );
      }
    }
    const controller = new AbortController();
    setAborter(controller);
    const pending = crypto.randomUUID();
    setMessages((m) => [
      ...m,
      { id: crypto.randomUUID(), role: "user", content },
      { id: pending, role: "assistant", content: "", pending: true },
    ]);
    try {
      const r = await api("/chat/stream", {
        method: "POST",
        body: JSON.stringify({
          query: content,
          conversation_id: active || undefined,
        }),
        signal: controller.signal,
      });
      if (!r.ok || !r.body)
        throw Error(
          detail(await r.json().catch(() => null), "Unable to start agent"),
        );
      const reader = r.body.getReader(),
        decoder = new TextDecoder();
      let buffer = "",
        id = active;
      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const blocks = buffer.split("\n\n");
        buffer = blocks.pop() || "";
        for (const block of blocks) {
          const event = block.match(/^event: (.+)$/m)?.[1],
            raw = block.match(/^data: (.+)$/m)?.[1];
          if (!event || !raw) continue;
          const data = JSON.parse(raw);
          if (event === "conversation") {
            id = data.conversation_id;
            setActive(id);
            if (id) localStorage.setItem("vcti-active-chat", id);
          } else if (event === "memory") {
            setContextLoaded(Boolean(data.loaded));
          } else if (event === "stage") setStage(data.stage);
          else if (event === "token")
            setMessages((m) =>
              m.map((x) =>
                x.id === pending
                  ? { ...x, content: x.content + data.token }
                  : x,
              ),
            );
          else if (event === "complete") {
            setMessages((m) =>
              m.map((x) =>
                x.id === pending
                  ? {
                      ...x,
                      pending: false,
                      metadata: {
                        tools_used: data.tools_used,
                        sources: data.sources,
                        generation_ms: data.generation_ms,
                      },
                    }
                  : x,
              ),
            );
            setStage("Completed");
          } else if (event === "error") throw Error(data.detail);
        }
      }
      await loadChats();
    } catch (x) {
      if ((x as Error).name !== "AbortError") {
        setError(x instanceof Error ? x.message : "Request failed");
        setMessages((m) =>
          m.map((v) =>
            v.id === pending
              ? {
                  ...v,
                  content: "Unable to generate a response.",
                  pending: false,
                }
              : v,
          ),
        );
        await loadChats();
      }
    } finally {
      setAborter(null);
      setTimeout(() => setStage(""), 1000);
      inputRef.current?.focus();
    }
  }
  const exportChat = () => {
    const body = messages
      .map(
        (m) =>
          `## ${m.role === "user" ? user.display_name : "VCTI Agent"}\n\n${m.content}`,
      )
      .join("\n\n");
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([body], { type: "text/markdown" }));
    a.download = "vcti-chat.md";
    a.click();
  };
  const regenerate = () => {
    const last = [...messages].reverse().find((m) => m.role === "user");
    if (last) void send(last.content);
  };
  return (
    <div className="app-shell">
      <header className="topbar">
        <button className="icon-btn mobile-menu" onClick={() => setMenu(true)}>
          <Menu size={18} />
        </button>
        <div className="brand-mark">
          <Sparkles size={16} />
        </div>
        <b className="brand-name">
          VCTI <span>Gen</span>
        </b>
        <span className="workspace-label">Agent workspace</span>
        <div className="topbar-actions">
          <span className={`status ${online ? "online" : ""}`}>
            <i />
            {online ? "Connected" : "Offline"}
          </span>
          <button
            className="icon-btn"
            onClick={() => setTheme(theme === "light" ? "dark" : "light")}
          >
            {theme === "light" ? <Moon size={17} /> : <Sun size={17} />}
          </button>
          <button className="profile-mini" onClick={() => setDashboard(true)}>
            {user.display_name.slice(0, 2).toUpperCase()}
          </button>
        </div>
      </header>
      <div className="workspace">
        <aside className={`sidebar ${menu ? "open" : ""} ${sidebarCollapsed ? "collapsed" : ""}`}>
          <div className="sidebar-head">
            <div>
              <p className="eyebrow">WORKSPACE</p>
              <h2>Knowledge desk</h2>
            </div>
            <button
              className="icon-btn sidebar-toggle"
              aria-label={sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
              onClick={() => setSidebarCollapsed((value) => !value)}
            >
              {sidebarCollapsed ? <ChevronRight size={17} /> : <ChevronLeft size={17} />}
            </button>
            <button
              className="icon-btn close-mobile"
              onClick={() => setMenu(false)}
            >
              <X size={17} />
            </button>
          </div>
          <button className="new-chat" onClick={() => void newChat()} title="New chat">
            <Plus size={17} /> <span>New chat</span>
          </button>
          <div className="chat-search">
            <Search size={14} />
            <input
              placeholder="Search chats"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                if (e.target.value && !recentChatsOpen) {
                  setRecentChatsOpen(true);
                  localStorage.setItem("vcti-recent-chats-open", "true");
                }
              }}
            />
          </div>
          <section className={`side-section conversation-section ${recentChatsOpen ? "expanded" : ""}`}>
            <div className="section-title">
              <button className="documents-trigger" aria-expanded={recentChatsOpen} onClick={() => { const next = !recentChatsOpen; setRecentChatsOpen(next); localStorage.setItem("vcti-recent-chats-open", String(next)); }}>
                Recent chats <span>{chats.length}</span><small>{recentChatsOpen ? "−" : "+"}</small>
              </button>
              <button className="plain-btn section-export" onClick={exportChat} title="Export active chat">
                <Clipboard size={14} />
              </button>
            </div>
            <div className="chat-history-collapse">
              <div className="chat-history-list">
                {chats.map((chat) => (
                  <div
                    className={`conversation ${active === chat.id ? "active" : ""}`}
                    key={chat.id}
                  >
                    <button onClick={() => void open(chat.id)}>
                      <Bot size={15} />
                      <span>
                        <strong>{chat.title}</strong>
                        <small>
                          {new Date(chat.updated_at).toLocaleDateString()}
                        </small>
                      </span>
                    </button>
                    <details>
                      <summary>•••</summary>
                      <button onClick={() => void rename(chat)}>Rename</button>
                      <button onClick={() => void removeChat(chat.id)}>
                        Delete
                      </button>
                    </details>
                  </div>
                ))}
              </div>
            </div>
          </section>
          <section className={`side-section documents-section ${documentsOpen ? "expanded" : ""}`}>
            <div className="section-title documents-toggle" onClick={() => setDocumentsOpen(!documentsOpen)}>
              <button className="documents-trigger" aria-expanded={documentsOpen}>
                Documents <span>{docs.length}</span><small>{documentsOpen ? "−" : "+"}</small>
              </button>
              {(user.role === "admin" || user.can_upload) && (
                <label className="upload-btn">
                  <Upload size={15} />
                  <input
                    type="file"
                    accept=".pdf,.docx,.md,.markdown,.txt,.html,.htm"
                    onChange={(e) =>
                      e.target.files?.[0] && void upload(e.target.files[0])
                    }
                  />
                </label>
              )}
            </div>
            <div className="documents-collapse">
              <div className="documents-list">
                {docs.length ? (
                  docs.map((doc) => (
                    <div className="document-row" key={doc.document_id} title={doc.filename}>
                      <FileText size={16} />
                      <span className="document-details">
                        <strong>{doc.filename}</strong>
                        <small>
                          {doc.filename.split(".").pop()?.toUpperCase()} · {bytes(doc.file_size)} · {dateLabel(doc.created_at)}
                        </small>
                      </span>
                      <span className={`doc-status ${doc.status.toLowerCase()}`}>
                        {doc.status === "indexed" ? (
                          <Check size={12} />
                        ) : (
                          <RefreshCw size={12} className="spin" />
                        )}
                      </span>
                      <button className="view-doc" onClick={() => void viewDocument(doc.filename)} title="Open document">
                        <Eye size={13} />
                      </button>
                      {user.role === "admin" && (
                        <button
                          className="delete-doc"
                          onClick={() => void deleteDoc(doc.filename)}
                        >
                          <Trash2 size={13} />
                        </button>
                      )}
                    </div>
                  ))
                ) : (
                  <div className="empty-docs">
                    <FolderOpen size={20} />
                    No documents yet
                  </div>
                )}
              </div>
            </div>
          </section>
          <div className="sidebar-footer">
            <div className="profile-wrap">
            <button className="profile" onClick={() => setProfileOpen((value) => !value)}>
              <span className="avatar">
                {user.display_name.slice(0, 2).toUpperCase()}
              </span>
              <span>
                <strong>{user.display_name}</strong>
                <small>{user.role}</small>
              </span>
              <ChevronRight className="profile-chevron" size={15} />
            </button>
            {profileOpen && (
              <div className="profile-menu">
                <button onClick={() => setDashboard(true)}><User size={14} /> Account</button>
                <button onClick={() => setTheme(theme === "light" ? "dark" : "light")}><Sun size={14} /> {theme === "light" ? "Dark mode" : "Light mode"}</button>
                <button onClick={logout}><LogOut size={14} /> Logout</button>
              </div>
            )}
            </div>
          </div>
        </aside>
        {menu && <button className="scrim" onClick={() => setMenu(false)} />}
        {dashboard && (
          <Dashboard
            token={token}
            admin={user.role === "admin"}
            close={() => setDashboard(false)}
          />
        )}
        <main className="chat-area">
          <div className="chat-scroll">
            <div className="chat-header">
              <div>
                <p className="eyebrow">
                  {active ? "CONVERSATION" : "NEW CHAT"}
                </p>
                <h1>
                  {messages.length
                    ? chats.find((x) => x.id === active)?.title ||
                      "Conversation"
                    : "How can I help today?"}
                </h1>
              </div>
              <button className="clear-btn" onClick={exportChat}>
                <Clipboard size={15} /> Export
              </button>
            </div>
            <div className="messages">
              {!messages.length && (
                <div className="empty-chat">
                  <Sparkles size={23} />
                  <p>
                    Ask about your documents, request weather, or search the
                    web.
                  </p>
                </div>
              )}
              {messages.length > 160 && <p className="history-window">Showing the most recent 160 messages for performance.</p>}
              {messages.slice(-160).map((m) => (
                <MessageBubble key={m.id} message={m} regenerate={regenerate} previewImage={previewImage} />
              ))}
              {loading && <AgentProgress stage={stage} memoryLoaded={contextLoaded} />}
              {contextLoaded && !loading && <div className="context-loaded"><Check size={13} /> Context Loaded</div>}
              <div ref={end} />
            </div>
          </div>
          <div className="composer-wrap">
            <div className="quick-prompts">
              <button
                onClick={() => void send("What is the weather in Bangalore?")}
              >
                Weather in Bangalore
              </button>
              <button
                onClick={() =>
                  void send(
                    "Search the knowledge base for optical fiber concepts",
                  )
                }
              >
                Search documents
              </button>
              <button
                onClick={() =>
                  void send("Search the web for the latest LangGraph release")
                }
              >
                Latest LangGraph
              </button>
            </div>
            <div className={`composer ${draggingFile ? "dragging" : ""}`} onDragOver={(event) => { event.preventDefault(); setDraggingFile(true); }} onDragLeave={() => setDraggingFile(false)} onDrop={(event) => { event.preventDefault(); setDraggingFile(false); const file = event.dataTransfer.files?.[0]; if (file) void upload(file); }}>
              <input ref={uploadRef} className="visually-hidden" type="file" accept=".pdf,.docx,.md,.markdown,.txt,.html,.htm" onChange={(event) => event.target.files?.[0] && void upload(event.target.files[0])} />
              {(user.role === "admin" || user.can_upload) && <button className="composer-icon" onClick={() => uploadRef.current?.click()} title="Attach document"><Paperclip size={17} /></button>}
              <textarea
                ref={inputRef}
                rows={1}
                value={query}
                onChange={(e) => { setQuery(e.target.value); e.currentTarget.style.height = "auto"; e.currentTarget.style.height = `${Math.min(e.currentTarget.scrollHeight, 160)}px`; }}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !e.shiftKey) {
                    e.preventDefault();
                    void send();
                  }
                }}
                placeholder="Message VCTI Gen…"
              />
              {loading ? (
                <button
                  className="send-btn ready"
                  onClick={() => aborter?.abort()}
                >
                  <Square size={14} />
                </button>
              ) : (
                <button
                  className={`send-btn ${query.trim() ? "ready" : ""}`}
                  disabled={!query.trim()}
                  onClick={() => void send()}
                >
                  <Send size={17} />
                </button>
              )}
            </div>
            <p className="composer-note">
              Enter to send · Shift + Enter for a new line
            </p>
          </div>
        </main>
      </div>
      {error && (
        <div className="toast">
          {error}
          <button onClick={() => setError("")}>
            <X size={14} />
          </button>
        </div>
      )}
      {imageModal && (
        <div className="image-modal" onClick={() => { URL.revokeObjectURL(imageModal.url); setImageModal(null); }}>
          <img src={imageModal.url} alt={imageModal.label} onClick={(event) => event.stopPropagation()} />
          <button aria-label="Close image preview"><X size={18} /></button>
        </div>
      )}
    </div>
  );
}

function MessageBubble({
  message,
  regenerate,
  previewImage,
}: {
  message: Msg;
  regenerate: () => void;
  previewImage: (image: ImageRef, label: string) => void;
}) {
  const [copied, setCopied] = useState(false);
  return (
    <article className={`message-row ${message.role}`}>
      <div className="message-avatar">
        {message.role === "user" ? <User size={15} /> : <Bot size={15} />}
      </div>
      <div className="message-column">
        <div className="message-meta">
          <strong>{message.role === "user" ? "You" : "VCTI Agent"}</strong>
          <span>{message.pending ? "Generating" : message.metadata?.generation_ms ? `${(message.metadata.generation_ms / 1000).toFixed(1)}s · ${message.metadata.tools_used?.length ?? 0} tools` : "Response"}</span>
        </div>
        <div className="message-content">
          {message.content ? (
            <ReactMarkdown
              remarkPlugins={[remarkGfm]}
              rehypePlugins={[rehypeRaw, rehypeSanitize]}
              components={{
                code: ({ className, children, ...props }) => className
                  ? <CodeBlock className={className}>{String(children).replace(/\n$/, "")}</CodeBlock>
                  : <code className={className} {...props}>{children}</code>,
              }}
            >
              {message.content}
            </ReactMarkdown>
          ) : (
            <span className="inline-loader">
              <i />
              <i />
              <i />
            </span>
          )}
        </div>
        {message.metadata?.tools_used?.length ? (
          <div className="tool-badges">
            {message.metadata.tools_used.map((t, i) => (
              <span className="tool-badge" key={`${t.name}-${i}`}>
                <Shield size={11} />
                {toolLabel(t.name)}
              </span>
            ))}
          </div>
        ) : message.role === "assistant" && !message.pending ? <div className="tool-badges"><span className="tool-badge"><Shield size={11} />General Knowledge</span></div> : null}
        {message.metadata?.sources?.length ? (
          <details className="sources-panel">
            <summary>Sources ({message.metadata.sources.length})</summary>
            {message.metadata.sources.map((source, index) => (
              <article className="source-chunk" key={`${source.source}-${index}`}>
                <strong>{source.source}</strong>
                <span>{source.page ? `Page ${source.page}` : "Page unavailable"}{typeof source.score === "number" ? ` · ${(source.score * 100).toFixed(1)}% match` : ""}</span>
                {source.images?.length ? (
                  <div className="source-images">
                    {source.images.map((image) => (
                      <button key={image.id} onClick={() => previewImage(image, `${source.source} page ${image.page_number ?? source.page ?? ""}`)} title="Open extracted document image">
                        <ImageIcon size={14} /> Page {image.page_number ?? source.page ?? ""}
                      </button>
                    ))}
                  </div>
                ) : null}
                <p className="source-chunk-hidden">Retrieved passage available for audit.</p>
              </article>
            ))}
          </details>
        ) : null}
        {message.role === "assistant" && !message.pending && (
          <div className="message-actions">
            <button
              onClick={() => {
                void navigator.clipboard.writeText(message.content);
                setCopied(true);
                setTimeout(() => setCopied(false), 1200);
              }}
            >
              <Clipboard size={13} />
              {copied ? "Copied" : "Copy"}
            </button>
            <button onClick={regenerate}>
              <RefreshCw size={13} />
              Regenerate
            </button>
          </div>
        )}
      </div>
    </article>
  );
}

function CodeBlock({ className, children }: { className?: string; children: string }) {
  const [copied, setCopied] = useState(false);
  return <span className="code-block"><button onClick={() => { void navigator.clipboard.writeText(children); setCopied(true); setTimeout(() => setCopied(false), 1200); }}>{copied ? "Copied" : <><Copy size={12} /> Copy</>}</button><pre><code className={className}>{children}</code></pre></span>;
}

function AgentProgress({ stage, memoryLoaded }: { stage: string; memoryLoaded: boolean }) {
  const steps = ["Loading Memory", "Routing", "Searching Documents", "Searching Web", "Scraping", "Generating Answer"];
  const active = stage.includes("Memory") ? 0 : stage.includes("Routing") ? 1 : stage.includes("Knowledge") ? 2 : stage.includes("Web") ? 3 : stage.includes("Scraping") ? 4 : 5;
  return <div className="agent-progress" aria-live="polite"><span className="thinking-avatar"><Sparkles size={15} /></span><div><strong>{stage || "Preparing agent"}</strong><div className="stage-chips">{steps.map((step, index) => <span className={index < active || (step === "Loading Memory" && memoryLoaded) ? "done" : index === active ? "active" : ""} key={step}>{index < active ? <Check size={11} /> : null}{step}</span>)}</div></div></div>;
}

function toolLabel(name: string) {
  const labels: Record<string, string> = { rag_search: "RAG Search", get_current_weather: "Weather Tool", weather_search: "Weather Tool", search_web: "Web Search", web_search: "Web Search", list_files: "File System", read_file: "File System", filesystem: "File System", scrape_url: "Web Scraper" };
  return labels[name] ?? "General Knowledge";
}

function Dashboard({
  token,
  admin,
  close,
}: {
  token: string;
  admin: boolean;
  close: () => void;
}) {
  const [stats, setStats] = useState<Record<string, number>>({}),
    [users, setUsers] = useState<UserInfo[]>([]);
  useEffect(() => {
    if (!admin) return;
    void (async () => {
      const h = headers(token);
      const [a, b] = await Promise.all([
        fetch(`${API}/admin/stats`, { headers: h }),
        fetch(`${API}/admin/users`, { headers: h }),
      ]);
      if (a.ok) setStats(await a.json());
      if (b.ok) setUsers((await b.json()).users);
    })();
  }, [admin, token]);
  return (
    <div className="drawer-scrim" onClick={close}>
      <aside
        className="settings-drawer dashboard"
        onClick={(e) => e.stopPropagation()}
      >
        <button className="icon-btn drawer-close" onClick={close}>
          <X size={17} />
        </button>
        <p className="eyebrow">{admin ? "ADMIN DASHBOARD" : "PROFILE"}</p>
        <h2>{admin ? "Workspace overview" : "Your workspace"}</h2>
        {admin ? (
          <>
            <div className="stats-grid">
              {Object.entries(stats).map(([k, v]) => (
                <div key={k}>
                  <strong>{v}</strong>
                  <span>{k}</span>
                </div>
              ))}
            </div>
            <h3>
              <Users size={16} /> Users
            </h3>
            {users.map((u) => (
              <div className="dashboard-user" key={u.id}>
                <span className="avatar">
                  {u.display_name.slice(0, 2).toUpperCase()}
                </span>
                <span>
                  <strong>{u.display_name}</strong>
                  <small>{u.email}</small>
                </span>
                <em>{u.role}</em>
              </div>
            ))}
          </>
        ) : (
          <div className="profile-panel">
            <Shield size={24} />
            <p>
              Your conversations are private. Contact an administrator for
              upload permissions.
            </p>
          </div>
        )}
      </aside>
    </div>
  );
}
