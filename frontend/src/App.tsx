import { useEffect, useState } from "react";
import { api } from "./api";
import DetailModal from "./Detail";
import { Admin, Approvals, Dashboard, Reports, SlaPage } from "./pages";
import type { Notif, User } from "./types";
import { fmt } from "./ui";

const STAGES = ["Pengajuan", "Verifikasi Dokumen", "Verifikasi Fisik", "Laporan Lapangan", "Verifikasi Final", "Menunggu Approval", "Terbit"];

const FIELD = "w-full rounded-lg bg-white/10 px-3 py-2.5 text-sm text-white placeholder:text-slate-400 ring-1 ring-white/15 outline-none transition focus:ring-2 focus:ring-sky-400";

/** Bola cahaya latar yang sama untuk login dan seluruh halaman aplikasi. */
function Orbs() {
  return (
    <>
      <div aria-hidden className="orb -z-10" style={{ left: "-6rem", top: "6rem", width: "28rem", height: "28rem", background: "#38bdf8" }} />
      <div aria-hidden className="orb -z-10" style={{ right: "-8rem", top: "30%", width: "32rem", height: "32rem", background: "#6366f1", animationDelay: "-8s" }} />
      <div aria-hidden className="orb -z-10" style={{ left: "30%", bottom: "-10rem", width: "30rem", height: "30rem", background: "#14b8a6", animationDelay: "-14s" }} />
    </>
  );
}

/** Jalur tahapan LS sebagai motif latar login. Dekoratif saja. */
function StageTrack() {
  const x = (i: number) => 60 + i * 180;
  return (
    <div aria-hidden className="pointer-events-none absolute inset-x-0 bottom-10 hidden md:block px-6">
      <svg viewBox="0 0 1200 120" className="mx-auto w-full max-w-5xl">
        <line className="track-line" x1={x(0)} y1="50" x2={x(6)} y2="50" stroke="rgba(148,197,235,.35)" strokeWidth="2" />
        {STAGES.map((s, i) => (
          <g key={s}>
            {i === 6 && <circle cx={x(i)} cy="50" r="15" fill="rgba(56,189,248,.16)" />}
            <circle cx={x(i)} cy="50" r="7" fill={i === 6 ? "#38bdf8" : "#0c1f33"} stroke={i === 6 ? "#38bdf8" : "rgba(148,197,235,.55)"} strokeWidth="2" />
            <text x={x(i)} y="88" textAnchor="middle" fontSize="13" fill="rgba(203,225,245,.45)">{s}</text>
          </g>
        ))}
      </svg>
    </div>
  );
}

function Login({ onLogin }: { onLogin: (t: string, u: User) => void }) {
  const [username, setU] = useState("");
  const [password, setP] = useState("");
  const [showPw, setShowPw] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");

  const submit = async () => {
    if (busy) return;
    if (!username || !password) return setErr("Isi username dan password");
    setBusy(true);
    setErr("");
    try {
      const r = await fetch("/api/auth/login", {
        method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: new URLSearchParams({ username, password }),
      });
      if (r.status === 401) return setErr("Username atau password salah");
      if (r.status === 429) return setErr("Terlalu banyak percobaan gagal. Coba lagi dalam 5 menit.");
      if (!r.ok) return setErr(`Server bermasalah (kode ${r.status}). Pastikan backend berjalan.`);
      const d = await r.json();
      onLogin(d.access_token, d.user);
    } catch {
      setErr("Tidak dapat terhubung ke server. Pastikan backend berjalan.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="dash-bg relative isolate grid min-h-screen place-items-center overflow-hidden p-4">
      <Orbs />
      <StageTrack />
      <div className="rise relative w-full max-w-sm space-y-4 rounded-2xl bg-white/[0.07] p-7 shadow-[0_10px_40px_-12px_rgba(0,0,0,.55)] ring-1 ring-white/10 backdrop-blur-xl">
        <div className="flex items-center gap-3">
          <div className="grid h-11 w-11 place-items-center rounded-xl bg-white/10 text-sm font-bold tracking-wide text-sky-300 ring-1 ring-white/15">LS</div>
          <div>
            <h1 className="text-lg font-bold leading-tight text-white">LS Monitoring & Control Center</h1>
            <p className="text-sm text-slate-400">VPTI • Aplikasi internal</p>
          </div>
        </div>
        <div className="space-y-3 pt-1">
          <input className={FIELD} value={username} autoFocus autoComplete="username"
            onChange={e => setU(e.target.value.trim())} onKeyDown={e => e.key === "Enter" && submit()} placeholder="Username" />
          <div className="relative">
            <input className={`${FIELD} pr-24`} type={showPw ? "text" : "password"} value={password} autoComplete="current-password"
              onChange={e => setP(e.target.value)} onKeyDown={e => e.key === "Enter" && submit()} placeholder="Password" />
            <button type="button" onClick={() => setShowPw(!showPw)}
              className="absolute inset-y-0 right-3 text-xs font-medium text-slate-300 hover:text-white">
              {showPw ? "Sembunyikan" : "Tampilkan"}
            </button>
          </div>
        </div>
        {err && <p role="alert" className="text-sm text-rose-300">{err}</p>}
        <button onClick={submit} disabled={busy}
          className="w-full rounded-lg bg-sky-500 py-2.5 font-medium text-white transition-colors hover:bg-sky-400 disabled:opacity-60">
          {busy ? "Memeriksa…" : "Masuk"}
        </button>
        <p className="text-center text-xs text-slate-500">Akses hanya untuk pengguna terdaftar</p>
      </div>
    </div>
  );
}

type IconName = "grid" | "check" | "clock" | "chart" | "shield" | "bell" | "logout" | "menu" | "collapse";

function Icon({ name, className = "h-5 w-5" }: { name: IconName; className?: string }) {
  const common = { fill: "none", stroke: "currentColor", strokeWidth: 1.8, strokeLinecap: "round" as const, strokeLinejoin: "round" as const };
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true" className={className} {...common}>
      {name === "grid" && <><rect x="3.5" y="3.5" width="7" height="7" rx="1.4" /><rect x="13.5" y="3.5" width="7" height="7" rx="1.4" /><rect x="3.5" y="13.5" width="7" height="7" rx="1.4" /><rect x="13.5" y="13.5" width="7" height="7" rx="1.4" /></>}
      {name === "check" && <><path d="M8 5.5h11a2 2 0 0 1 2 2v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-11a2 2 0 0 1 2-2h1" /><path d="m7.5 12.5 3 3 6-6" /><path d="M8 3.5h8" /></>}
      {name === "clock" && <><circle cx="12" cy="12" r="8.7" /><path d="M12 7v5l3.3 2" /></>}
      {name === "chart" && <><path d="M4 20V10" /><path d="M10 20V4" /><path d="M16 20v-7" /><path d="M22 20H2" /></>}
      {name === "shield" && <><path d="M12 3 20 6v5.5c0 5-3.4 8-8 9.8-4.6-1.8-8-4.8-8-9.8V6l8-3Z" /><path d="m8.5 12 2.2 2.2 4.8-4.8" /></>}
      {name === "bell" && <><path d="M18 9a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9" /><path d="M10 21h4" /></>}
      {name === "logout" && <><path d="M10 17l5-5-5-5" /><path d="M15 12H3" /><path d="M12 3h6a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-6" /></>}
      {name === "menu" && <><path d="M4 6h16M4 12h16M4 18h16" /></>}
      {name === "collapse" && <><rect x="3" y="4" width="18" height="16" rx="2" /><path d="M9 4v16M14 9l-3 3 3 3" /></>}
    </svg>
  );
}

function Bell({ token, open }: { token: string; open: (id: number) => void }) {
  const [n, setN] = useState<{ unread: number; items: Notif[] }>({ unread: 0, items: [] });
  const [show, setShow] = useState(false);
  const load = () => api<{ unread: number; items: Notif[] }>("/api/notifications", token).then(setN).catch(() => {});
  useEffect(() => { load(); const t = setInterval(load, 30000); return () => clearInterval(t); }, [token]);
  const color = { info: "border-sky-400", warning: "border-amber-400", danger: "border-rose-400" } as Record<string, string>;
  return (
    <div className="relative">
      <button onClick={() => { setShow(!show); load(); }} className="relative rounded-lg border border-white/20 bg-white/10 px-3 py-1 text-sm transition-colors hover:bg-white/20">
        <Icon name="bell" className="h-4 w-4" />{n.unread > 0 && <span className="absolute -top-2 -right-2 rounded-full bg-rose-500 px-1.5 text-[10px] text-white">{n.unread}</span>}
      </button>
      {show && (
        <div className="absolute right-0 z-30 mt-2 max-h-96 w-80 max-w-[90vw] overflow-auto rounded-xl bg-slate-900/90 text-slate-100 shadow-2xl ring-1 ring-white/10 backdrop-blur-xl">
          <div className="flex justify-between border-b border-white/10 px-3 py-2 text-sm">
            <b>Notifikasi</b>
            <button className="text-xs text-sky-300 hover:text-sky-200" onClick={() => api("/api/notifications/read-all", token, { method: "POST" }).then(load)}>Tandai semua dibaca</button>
          </div>
          {!n.items.length && <p className="p-3 text-sm text-slate-400">Tidak ada notifikasi</p>}
          {n.items.map(i => (
            <div key={i.id} className={`cursor-pointer border-b border-l-4 border-b-white/10 px-3 py-2 text-sm transition-colors hover:bg-white/10 ${color[i.level] ?? "border-l-transparent"} ${i.read ? "opacity-60" : ""}`}
              onClick={() => { api(`/api/notifications/${i.id}/read`, token, { method: "POST" }).then(load); if (i.ls_id) { open(i.ls_id); setShow(false); } }}>
              <div>{i.message}</div><div className="text-[11px] text-slate-400">{fmt(i.at)}</div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

const NAV_GROUPS: { label: string; items: { id: string; label: string; description: string; icon: IconName }[] }[] = [
  {
    label: "OVERVIEW",
    items: [{ id: "dash", label: "Dashboard", description: "Ringkasan monitoring LS", icon: "grid" }],
  },
  {
    label: "OPERASIONAL",
    items: [
      { id: "approve", label: "Persetujuan", description: "Review dan approval LS", icon: "check" },
      { id: "sla", label: "Monitoring SLA", description: "Kontrol target waktu", icon: "clock" },
    ],
  },
  {
    label: "ANALISIS",
    items: [{ id: "report", label: "Laporan", description: "Rekap dan laporan penerbitan", icon: "chart" }],
  },
  {
    label: "SISTEM",
    items: [{ id: "admin", label: "Admin & Audit", description: "Administrasi dan audit sistem", icon: "shield" }],
  },
];

const PAGE_META: Record<string, { title: string; description: string }> = {
  dash: { title: "Dashboard", description: "Ringkasan aktivitas dan penerbitan Laporan Surveyor" },
  approve: { title: "Persetujuan", description: "Pemeriksaan dan persetujuan proses Laporan Surveyor" },
  sla: { title: "Monitoring SLA", description: "Pemantauan waktu penyelesaian setiap tahapan" },
  report: { title: "Laporan", description: "Rekapitulasi dan pelaporan penerbitan LS" },
  admin: { title: "Admin & Audit", description: "Pengelolaan administrasi dan aktivitas sistem" },
};

function roleLabel(role: string) {
  const labels: Record<string, string> = {
    admin: "Administrator",
    supervisor: "Supervisor",
    verifikator: "Verifikator",
    viewer: "Viewer",
  };
  return labels[role] ?? role;
}

export default function App() {
  const [token, setToken] = useState(localStorage.getItem("token") ?? "");
  const [user, setUser] = useState<User | null>(JSON.parse(localStorage.getItem("user") ?? "null"));
  const [tab, setTab] = useState("dash");
  const [detail, setDetail] = useState<number | null>(null);
  const [tick, setTick] = useState(0);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);

  if (!token || !user)
    return <Login onLogin={(t, u) => { localStorage.setItem("token", t); localStorage.setItem("user", JSON.stringify(u)); setToken(t); setUser(u); }} />;

  const canAdmin = ["admin", "supervisor"].includes(user.role);
  const page = PAGE_META[tab] ?? PAGE_META.dash;
  const avatar = user.full_name.split(" ").filter(Boolean).slice(0, 2).map(part => part[0]).join("").toUpperCase() || "LS";
  const P = { token, user, open: setDetail, tick };

  const selectTab = (id: string) => {
    setTab(id);
    setSidebarOpen(false);
  };

  const logout = () => {
    localStorage.removeItem("token");
    localStorage.removeItem("user");
    location.reload();
  };

  return (
    <div className="dash-bg relative isolate flex min-h-screen w-full">
      <Orbs />

      {sidebarOpen && (
        <button
          type="button"
          aria-label="Tutup navigasi"
          onClick={() => setSidebarOpen(false)}
          className="fixed inset-0 z-30 bg-black/60 backdrop-blur-[2px] md:hidden"
        />
      )}

      <aside className={`fixed inset-y-0 left-0 z-40 flex w-[258px] shrink-0 flex-col border-r border-white/[0.07] bg-[#090d12]/95 text-slate-300 shadow-2xl backdrop-blur-2xl transition-all duration-200 md:sticky md:top-0 md:h-screen md:translate-x-0 ${sidebarOpen ? "translate-x-0" : "-translate-x-full"} ${sidebarCollapsed ? "md:w-[76px]" : "md:w-[258px]"}`}>
        <div className="flex h-[76px] shrink-0 items-center justify-between border-b border-white/[0.07] px-4">
          <div className="flex min-w-0 items-center gap-3">
            <div className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-emerald-500 text-sm font-extrabold tracking-tight text-[#06130d] shadow-lg shadow-emerald-500/20">
              LS
            </div>
            <div className={sidebarCollapsed ? "md:hidden" : "min-w-0"}>
              <div className="truncate text-sm font-bold tracking-wide text-white">VPTI LS</div>
              <div className="mt-0.5 text-[10px] font-medium uppercase tracking-[0.18em] text-slate-500">Monitoring system</div>
            </div>
          </div>
          <button
            type="button"
            onClick={() => setSidebarCollapsed(value => !value)}
            aria-label={sidebarCollapsed ? "Perluas navigasi" : "Ciutkan navigasi"}
            title={sidebarCollapsed ? "Perluas navigasi" : "Ciutkan navigasi"}
            className="hidden rounded-lg p-2 text-slate-500 transition hover:bg-white/[0.07] hover:text-white md:inline-flex"
          >
            <Icon name="collapse" className="h-4 w-4" />
          </button>
          <button
            type="button"
            onClick={() => setSidebarOpen(false)}
            aria-label="Tutup navigasi"
            className="rounded-lg p-2 text-slate-400 hover:bg-white/[0.07] hover:text-white md:hidden"
          >
            <span className="text-lg leading-none">×</span>
          </button>
        </div>

        <nav aria-label="Navigasi utama" className="min-h-0 flex-1 space-y-5 overflow-y-auto px-3 py-5">
          {NAV_GROUPS.map(group => {
            const items = group.items.filter(item => item.id !== "admin" || canAdmin);
            if (!items.length) return null;
            return (
              <section key={group.label}>
                <div className={`mb-2 px-3 text-[10px] font-semibold tracking-[0.2em] text-slate-600 ${sidebarCollapsed ? "md:hidden" : ""}`}>
                  {group.label}
                </div>
                <div className="space-y-1">
                  {items.map(item => {
                    const active = tab === item.id;
                    return (
                      <button
                        key={item.id}
                        type="button"
                        title={sidebarCollapsed ? item.label : undefined}
                        onClick={() => selectTab(item.id)}
                        className={`group relative flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left text-[13px] font-medium transition-all duration-150 ${sidebarCollapsed ? "md:justify-center md:px-2" : ""} ${active ? "bg-emerald-500/[0.13] text-emerald-300 ring-1 ring-inset ring-emerald-400/[0.12]" : "text-slate-400 hover:bg-white/[0.055] hover:text-slate-100"}`}
                      >
                        {active && <span className="absolute bottom-2 left-0 top-2 w-[3px] rounded-r-full bg-emerald-400" />}
                        <Icon name={item.icon} className={`h-[17px] w-[17px] shrink-0 ${active ? "text-emerald-400" : "text-slate-500 group-hover:text-slate-300"}`} />
                        <span className={sidebarCollapsed ? "md:hidden" : "min-w-0 flex-1 truncate"}>{item.label}</span>
                        {active && !sidebarCollapsed && <span className="h-1.5 w-1.5 shrink-0 rounded-full bg-emerald-400 shadow-[0_0_8px_rgba(52,211,153,.7)]" />}
                        <span className="sr-only">{item.description}</span>
                      </button>
                    );
                  })}
                </div>
              </section>
            );
          })}
        </nav>

        <div className="shrink-0 border-t border-white/[0.07] p-3">
          <div className={`flex items-center gap-3 rounded-xl px-2 py-2 ${sidebarCollapsed ? "md:justify-center md:px-0" : ""}`}>
            <div className="grid h-9 w-9 shrink-0 place-items-center rounded-full bg-emerald-500 text-xs font-bold text-[#062016] ring-2 ring-emerald-400/15">
              {avatar}
            </div>
            <div className={`min-w-0 flex-1 ${sidebarCollapsed ? "md:hidden" : ""}`}>
              <div className="truncate text-xs font-semibold text-slate-100">{user.full_name}</div>
              <div className="mt-0.5 truncate text-[10px] text-slate-500">{roleLabel(user.role)}</div>
            </div>
            <button
              type="button"
              onClick={logout}
              title="Keluar"
              aria-label="Keluar"
              className={`rounded-lg p-2 text-slate-500 transition hover:bg-rose-500/10 hover:text-rose-300 ${sidebarCollapsed ? "md:hidden" : ""}`}
            >
              <Icon name="logout" className="h-4 w-4" />
            </button>
          </div>
          {sidebarCollapsed && (
            <button type="button" onClick={logout} title="Keluar" aria-label="Keluar" className="mt-1 hidden w-full justify-center rounded-lg p-2 text-slate-500 hover:bg-rose-500/10 hover:text-rose-300 md:flex">
              <Icon name="logout" className="h-4 w-4" />
            </button>
          )}
          <div className={`px-2 pb-1 pt-2 text-[9px] uppercase tracking-[0.16em] text-slate-700 ${sidebarCollapsed ? "md:hidden" : ""}`}>
            VPTI • LS Monitoring
          </div>
        </div>
      </aside>

      <div className="relative z-0 flex min-h-screen min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 border-b border-white/[0.07] bg-[#0b1119]/75 backdrop-blur-xl">
          <div className="flex min-h-[76px] items-center justify-between gap-3 px-4 sm:px-6 lg:px-8">
            <div className="flex min-w-0 items-center gap-3">
              <button
                type="button"
                onClick={() => setSidebarOpen(true)}
                aria-label="Buka navigasi"
                className="rounded-lg border border-white/10 bg-white/[0.04] p-2 text-slate-300 hover:bg-white/[0.08] md:hidden"
              >
                <Icon name="menu" className="h-5 w-5" />
              </button>
              <div className="min-w-0">
                <div className="flex items-center gap-2">
                  <h1 className="truncate text-base font-semibold tracking-tight text-white sm:text-lg">{page.title}</h1>
                  <span className="hidden rounded-full border border-emerald-400/15 bg-emerald-400/[0.08] px-2 py-0.5 text-[9px] font-semibold uppercase tracking-wider text-emerald-300 sm:inline-flex">Live workspace</span>
                </div>
                <p className="mt-1 hidden truncate text-xs text-slate-500 sm:block">{page.description}</p>
              </div>
            </div>
            <div className="flex shrink-0 items-center gap-2 sm:gap-3">
              <Bell token={token} open={setDetail} />
              <div className="hidden h-8 w-px bg-white/10 sm:block" />
              <div className="hidden text-right sm:block">
                <div className="max-w-[150px] truncate text-xs font-medium text-slate-200">{user.full_name}</div>
                <div className="mt-0.5 text-[10px] text-slate-500">{roleLabel(user.role)}</div>
              </div>
              <div className="grid h-8 w-8 place-items-center rounded-full bg-emerald-500 text-[10px] font-bold text-[#062016] sm:hidden">{avatar}</div>
            </div>
          </div>
        </header>

        <main className="mx-auto w-full max-w-[1480px] flex-1 space-y-4 p-3 text-slate-100 sm:p-5 lg:p-7">
          {tab === "dash" && <Dashboard {...P} />}
          {tab === "approve" && <Approvals {...P} />}
          {tab === "sla" && <SlaPage {...P} />}
          {tab === "report" && <Reports {...P} />}
          {tab === "admin" && canAdmin && <Admin {...P} />}
        </main>
        <footer className="border-t border-white/[0.05] px-5 py-3 text-center text-[10px] text-slate-600">
          VPTI LS Monitoring • Internal Operations Dashboard
        </footer>
      </div>

      {detail !== null && <DetailModal id={detail} token={token} user={user} onClose={() => setDetail(null)} onChanged={() => setTick(x => x + 1)} />}
    </div>
  );
}
