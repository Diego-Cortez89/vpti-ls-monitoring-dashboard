import { useEffect, useState } from "react";
import { api } from "./api";
import DetailModal from "./Detail";
import { Admin, Approvals, Dashboard, Reports, SlaPage } from "./pages";
import type { Notif, User } from "./types";
import { fmt, inputCls } from "./ui";

function Login({ onLogin }: { onLogin: (t: string, u: User) => void }) {
  const [username, setU] = useState("admin");
  const [password, setP] = useState("admin123");
  const [err, setErr] = useState("");
  const submit = async () => {
    const r = await fetch("/api/auth/login", {
      method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: new URLSearchParams({ username, password }),
    });
    if (r.status === 401) return setErr("Username atau password salah");
    if (r.status === 429) return setErr("Terlalu banyak percobaan gagal. Coba lagi dalam 5 menit.");
    if (!r.ok) return setErr(`Server bermasalah (kode ${r.status}). Pastikan backend berjalan.`);
    const d = await r.json();
    onLogin(d.access_token, d.user);
  };
  return (
    <div className="min-h-screen grid place-items-center p-4">
      <div className="w-full max-w-sm bg-white rounded-xl shadow p-6 space-y-3">
        <h1 className="text-xl font-bold">LS Monitoring & Control Center</h1>
        <p className="text-sm text-slate-500">VPTI • Aplikasi internal</p>
        <input className={inputCls} value={username} onChange={e => setU(e.target.value.trim())} placeholder="Username" />
        <input className={inputCls} type="password" value={password} onChange={e => setP(e.target.value)} onKeyDown={e => e.key === "Enter" && submit()} placeholder="Password" />
        {err && <p className="text-sm text-red-600">{err}</p>}
        <button onClick={submit} className="w-full bg-blue-700 text-white rounded py-2 font-medium">Masuk</button>
      </div>
    </div>
  );
}

function Bell({ token, open }: { token: string; open: (id: number) => void }) {
  const [n, setN] = useState<{ unread: number; items: Notif[] }>({ unread: 0, items: [] });
  const [show, setShow] = useState(false);
  const load = () => api<{ unread: number; items: Notif[] }>("/api/notifications", token).then(setN).catch(() => {});
  useEffect(() => { load(); const t = setInterval(load, 30000); return () => clearInterval(t); }, [token]);
  const color = { info: "border-blue-400", warning: "border-amber-400", danger: "border-red-500" } as Record<string, string>;
  return (
    <div className="relative">
      <button onClick={() => { setShow(!show); load(); }} className="relative border rounded px-3 py-1 bg-white text-sm">
        🔔{n.unread > 0 && <span className="absolute -top-2 -right-2 bg-red-600 text-white text-[10px] rounded-full px-1.5">{n.unread}</span>}
      </button>
      {show && (
        <div className="absolute right-0 mt-2 w-80 max-w-[90vw] bg-white rounded-xl shadow-lg border z-30 max-h-96 overflow-auto">
          <div className="flex justify-between px-3 py-2 border-b text-sm">
            <b>Notifikasi</b>
            <button className="text-blue-700 text-xs" onClick={() => api("/api/notifications/read-all", token, { method: "POST" }).then(load)}>Tandai semua dibaca</button>
          </div>
          {!n.items.length && <p className="p-3 text-sm text-slate-400">Tidak ada notifikasi</p>}
          {n.items.map(i => (
            <div key={i.id} className={`px-3 py-2 text-sm border-l-4 border-b cursor-pointer hover:bg-slate-50 ${color[i.level] ?? ""} ${i.read ? "opacity-60" : ""}`}
              onClick={() => { api(`/api/notifications/${i.id}/read`, token, { method: "POST" }).then(load); if (i.ls_id) { open(i.ls_id); setShow(false); } }}>
              <div>{i.message}</div><div className="text-[11px] text-slate-500">{fmt(i.at)}</div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

const TABS = [
  { id: "dash", label: "Dashboard" }, { id: "approve", label: "Persetujuan" }, { id: "sla", label: "SLA" },
  { id: "report", label: "Laporan" }, { id: "admin", label: "Admin & Audit" },
];

export default function App() {
  const [token, setToken] = useState(localStorage.getItem("token") ?? "");
  const [user, setUser] = useState<User | null>(JSON.parse(localStorage.getItem("user") ?? "null"));
  const [tab, setTab] = useState("dash");
  const [detail, setDetail] = useState<number | null>(null);
  const [tick, setTick] = useState(0);

  if (!token || !user)
    return <Login onLogin={(t, u) => { localStorage.setItem("token", t); localStorage.setItem("user", JSON.stringify(u)); setToken(t); setUser(u); }} />;

  const tabs = TABS.filter(t => t.id !== "admin" || ["admin", "supervisor"].includes(user.role));
  const P = { token, user, open: setDetail, tick };
  return (
    <div className="max-w-6xl mx-auto p-3 sm:p-6 space-y-4">
      <header className="flex justify-between items-center gap-2">
        <div>
          <h1 className="text-lg sm:text-2xl font-bold">LS Monitoring & Control Center</h1>
          <p className="text-xs sm:text-sm text-slate-500">{user.full_name} • {user.role}</p>
        </div>
        <div className="flex gap-2">
          <Bell token={token} open={setDetail} />
          <button onClick={() => { localStorage.clear(); location.reload(); }} className="text-sm border rounded px-3 py-1 bg-white">Keluar</button>
        </div>
      </header>
      <nav className="flex gap-2 overflow-x-auto">
        {tabs.map(t => (
          <button key={t.id} onClick={() => setTab(t.id)}
            className={`shrink-0 px-4 py-1.5 rounded-full text-sm ${tab === t.id ? "bg-blue-700 text-white" : "bg-white border text-slate-700"}`}>{t.label}</button>
        ))}
      </nav>
      {tab === "dash" && <Dashboard {...P} />}
      {tab === "approve" && <Approvals {...P} />}
      {tab === "sla" && <SlaPage {...P} />}
      {tab === "report" && <Reports {...P} />}
      {tab === "admin" && <Admin {...P} />}
      {detail !== null && <DetailModal id={detail} token={token} user={user} onClose={() => setDetail(null)} onChanged={() => setTick(x => x + 1)} />}
    </div>
  );
}
