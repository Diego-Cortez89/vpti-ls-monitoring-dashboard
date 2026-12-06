import { useEffect, useRef, useState, type ReactNode } from "react";
import { api } from "./api";
import type { LS, Notif, Rev, Summary, User } from "./types";
import { Badge, FIELD_LABEL, SlaPill, STAGE_COLOR, fmt } from "./ui";

type P = { token: string; user: User; open: (id: number) => void; tick: number };

const STAGE_BAR: Record<string, string> = {
  "Pengajuan": "bg-sky-400", "Verifikasi Dokumen": "bg-blue-500", "Verifikasi Fisik": "bg-blue-400",
  "Laporan Lapangan": "bg-indigo-400", "Verifikasi Final": "bg-violet-400", "Menunggu Approval": "bg-orange-400",
  "Revisi": "bg-amber-400", "Terbit": "bg-emerald-400",
};

const GLASS_BASE = "rounded-2xl bg-white/[0.07] backdrop-blur-xl shadow-[0_10px_40px_-12px_rgba(0,0,0,.55)]";
const GLASS = `${GLASS_BASE} ring-1 ring-white/10`;
const FIELD = "w-full rounded-lg bg-white/10 px-3 py-2 text-sm text-white placeholder:text-slate-400 ring-1 ring-white/15 outline-none transition focus:ring-2 focus:ring-sky-400";
const PILL = "inline-flex items-center gap-1.5 rounded-full bg-white/10 px-3 py-1.5 text-xs text-slate-100 ring-1 ring-white/15 backdrop-blur transition-colors hover:bg-white/15 disabled:opacity-70";

const ICON = {
  list: "M4 6h16M4 12h16M4 18h16",
  inbox: "M12 4v11m0 0-4-4m4 4 4-4M4 20h16",
  check: "M5 13l4 4L19 7",
  clock: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18Zm0-13v4l3 2",
  edit: "M4 20h4L19 9l-4-4L4 16v4Z",
  alert: "M12 4 2.5 20h19L12 4Zm0 6v4m0 3v.01",
  search: "m21 21-4.3-4.3M17 10.5a6.5 6.5 0 1 1-13 0 6.5 6.5 0 0 1 13 0Z",
  refresh: "M20 11a8 8 0 0 0-14.9-3M4 5v4h4M4 13a8 8 0 0 0 14.9 3M20 19v-4h-4",
  shield: "M12 3 4 6v6c0 5 3.5 8.5 8 9 4.5-.5 8-4 8-9V6l-8-3Zm-3 9 2 2 4-4",
};

function Icon({ d, className = "h-5 w-5" }: { d: string; className?: string }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" className={className} aria-hidden>
      <path d={d} />
    </svg>
  );
}

/** Angka naik halus ke nilai baru; dilewati bila pengguna memilih reduced motion. */
function useCountUp(target: number, ms = 700, dp = 0) {
  const [v, setV] = useState(0);
  const prev = useRef(0);
  useEffect(() => {
    const from = prev.current;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) { setV(target); prev.current = target; return; }
    const start = performance.now();
    let raf = 0;
    const step = (t: number) => {
      const p = Math.min((t - start) / ms, 1);
      setV(Number((from + (target - from) * (1 - Math.pow(1 - p, 3))).toFixed(dp)));
      if (p < 1) raf = requestAnimationFrame(step); else prev.current = target;
    };
    raf = requestAnimationFrame(step);
    return () => cancelAnimationFrame(raf);
  }, [target, ms, dp]);
  return v;
}

const slaOf = (r: LS) => r.sla as unknown as { status: string; pct: number; elapsed_h: number; limit_h: number } | null;

function LsList({ rows, open, glass = false }: { rows: LS[]; open: (id: number) => void; glass?: boolean }) {
  const card = glass ? GLASS : "bg-white rounded-2xl ring-1 ring-slate-200 shadow-sm";
  const head = glass ? "bg-white/5 text-slate-300 border-b border-white/10" : "bg-slate-50 text-slate-500 border-b border-slate-200";
  const divide = glass ? "divide-white/10" : "divide-slate-100";
  const hover = glass ? "hover:bg-white/10" : "hover:bg-sky-50/60";
  const main = glass ? "text-white" : "text-slate-900";
  const sub = glass ? "text-slate-400" : "text-slate-500";
  const txt = glass ? "text-slate-200" : "text-slate-700";
  const odue = glass ? "text-rose-300" : "text-red-600";
  const obrd = glass ? "border-rose-400" : "border-red-500";
  if (!rows.length)
    return (
      <div className={`${card} py-12 text-center`}>
        <p className={`font-medium ${glass ? "text-slate-100" : "text-slate-700"}`}>Tidak ada data</p>
        <p className={`text-sm mt-1 ${sub}`}>Ubah atau reset filter untuk melihat LS lainnya.</p>
      </div>
    );
  return (
    <>
      <div className={`hidden md:block ${card} overflow-hidden`}>
        <table className="w-full text-sm">
          <thead className={`text-left ${head}`}>
            <tr>{["LS", "Customer", "Tahap", "SLA tahap", "Petugas", "Target"].map(h => <th key={h} className="px-4 py-3 font-medium">{h}</th>)}</tr>
          </thead>
          <tbody className={`divide-y ${divide}`}>
            {rows.map(r => (
              <tr key={r.id} className={`${hover} cursor-pointer transition-colors`} onClick={() => open(r.id)}>
                <td className={`px-4 py-3 border-l-4 ${r.overdue ? obrd : "border-transparent"}`}>
                  <div className={`font-medium ${main}`}>{r.ls_number}</div><div className={`text-xs ${sub}`}>{r.pi_number}</div>
                </td>
                <td className={`px-4 py-3 ${txt}`}>{r.customer}</td>
                <td className="px-4 py-3"><Badge s={r.stage} /></td>
                <td className="px-4 py-3"><SlaPill sla={r.sla} /></td>
                <td className={`px-4 py-3 ${txt}`}>{r.officer}</td>
                <td className={`px-4 py-3 whitespace-nowrap ${r.overdue ? `${odue} font-medium` : txt}`}>{fmt(r.due_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="md:hidden space-y-2">
        {rows.map(r => (
          <div key={r.id} className={`${card} p-3 space-y-1 border-l-4 ${r.overdue ? obrd : "border-transparent"}`} onClick={() => open(r.id)}>
            <div className="flex justify-between"><span className={`font-semibold ${main}`}>{r.ls_number}</span><Badge s={r.stage} /></div>
            <div className={`text-sm ${sub}`}>{r.customer} • {r.pi_number}</div>
            <div className="flex justify-between items-center"><SlaPill sla={r.sla} /><span className={`text-xs ${r.overdue ? odue : sub}`}>Target: {fmt(r.due_at)}</span></div>
          </div>
        ))}
      </div>
    </>
  );
}

function smooth(pts: [number, number][]) {
  if (pts.length < 2) return "";
  let d = `M${pts[0][0]},${pts[0][1]}`;
  for (let i = 1; i < pts.length; i++) {
    const [x0, y0] = pts[i - 1], [x1, y1] = pts[i], cx = (x0 + x1) / 2;
    d += ` C${cx},${y0} ${cx},${y1} ${x1},${y1}`;
  }
  return d;
}

function Spark({ data, color }: { data: number[]; color: string }) {
  if (data.length < 2) return null;
  const W = 100, H = 32, max = Math.max(1, ...data);
  const line = smooth(data.map((v, i) => [(i / (data.length - 1)) * W, 3 + (1 - v / max) * (H - 6)] as [number, number]));
  return (
    <svg viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none" className="h-8 w-full" aria-hidden>
      <path d={`${line} L${W},${H} L0,${H} Z`} fill={color} opacity=".16" />
      <path d={line} fill="none" stroke={color} strokeWidth="1.6" vectorEffect="non-scaling-stroke" />
    </svg>
  );
}

function Panel({ title, hint, right, delay = 0, className = "", children }: {
  title: string; hint?: string; right?: ReactNode; delay?: number; className?: string; children: ReactNode;
}) {
  return (
    <section className={`rise ${GLASS} p-5 ${className}`} style={{ animationDelay: `${delay}ms` }}>
      <div className="mb-4 flex flex-wrap items-start justify-between gap-2">
        <div>
          <h3 className="font-semibold text-white">{title}</h3>
          {hint && <p className="mt-0.5 text-xs text-slate-400">{hint}</p>}
        </div>
        {right}
      </div>
      {children}
    </section>
  );
}

function Loading({ h = "h-28" }: { h?: string }) {
  return <div className={`${h} animate-pulse rounded-xl bg-white/5 motion-reduce:animate-none`} />;
}

function Seg<T extends string | number>({ value, options, onChange }: { value: T; options: { v: T; label: string }[]; onChange: (v: T) => void }) {
  return (
    <div className="inline-flex rounded-lg bg-white/10 p-0.5 text-xs">
      {options.map(o => (
        <button key={String(o.v)} onClick={() => onChange(o.v)}
          className={`rounded-md px-2.5 py-1 transition-colors ${value === o.v ? "bg-white font-medium text-slate-900" : "text-slate-300 hover:text-white"}`}>{o.label}</button>
      ))}
    </div>
  );
}

function KpiCard({ label, value, icon, color, spark, delta, suffix = "", dp = 0, onClick, active, delay = 0 }: {
  label: string; value: number | null; icon: string; color: string; spark?: number[]; delta?: number | null;
  suffix?: string; dp?: number; onClick?: () => void; active?: boolean; delay?: number;
}) {
  const v = useCountUp(value ?? 0, 700, dp);
  return (
    <div
      role={onClick ? "button" : undefined} tabIndex={onClick ? 0 : undefined} onClick={onClick}
      onKeyDown={e => { if (onClick && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); onClick(); } }}
      style={{ animationDelay: `${delay}ms` }}
      className={`rise relative overflow-hidden ${GLASS_BASE} p-4 transition-colors ${active ? "ring-2 ring-sky-400" : "ring-1 ring-white/10"} ${onClick ? "cursor-pointer hover:bg-white/[0.12] focus-visible:outline-2 focus-visible:outline-sky-400" : ""}`}
    >
      <div aria-hidden className="pointer-events-none absolute inset-0" style={{ background: `radial-gradient(160px 80px at 0% 0%, ${color}30, transparent 70%)` }} />
      <div className="relative">
        <div className="flex items-center justify-between gap-2">
          <span className="text-sm leading-tight text-slate-300">{label}</span>
          <span className="grid h-9 w-9 shrink-0 place-items-center rounded-xl" style={{ background: `${color}26`, color }}><Icon d={icon} /></span>
        </div>
        <div className="mt-2 flex items-baseline gap-1">
          <span className="text-3xl font-semibold tabular-nums text-white">{value === null ? "-" : dp ? v.toFixed(dp) : v}</span>
          {value !== null && suffix && <span className="text-sm text-slate-400">{suffix}</span>}
        </div>
        <div className="mt-1 h-4 text-xs">
          {delta !== undefined && delta !== null && (
            <span className={delta >= 0 ? "text-emerald-300" : "text-rose-300"}>{delta >= 0 ? "▲" : "▼"} {Math.abs(delta)}% vs kemarin</span>
          )}
        </div>
        <div className="mt-1 h-8">{spark && <Spark data={spark} color={color} />}</div>
      </div>
    </div>
  );
}

function KpiSkeleton() {
  return (
    <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
      {Array.from({ length: 8 }, (_, i) => (
        <div key={i} className={`${GLASS} h-[148px] animate-pulse p-4 motion-reduce:animate-none`}>
          <div className="h-3 w-24 rounded bg-white/10" /><div className="mt-5 h-8 w-16 rounded bg-white/10" />
        </div>
      ))}
    </div>
  );
}

function TrendChart({ s }: { s: Stats | null }) {
  const [range, setRange] = useState<7 | 14>(14);
  const [show, setShow] = useState({ submitted: true, issued: true });
  const [hover, setHover] = useState<number | null>(null);
  if (!s || s.throughput.length < 2) return <Loading h="h-52" />;
  const data = s.throughput.slice(-range), n = data.length;
  const W = 600, H = 170, top = 12, bottom = 8;
  const vis = (["submitted", "issued"] as const).filter(k => show[k]);
  const max = Math.max(1, ...data.flatMap(t => vis.map(k => t[k])));
  const x = (i: number) => (i / (n - 1)) * W;
  const y = (v: number) => top + (1 - v / max) * (H - top - bottom);
  const line = (k: "submitted" | "issued") => smooth(data.map((t, i) => [x(i), y(t[k])] as [number, number]));
  const area = (k: "submitted" | "issued") => `${line(k)} L${W},${H} L0,${H} Z`;
  const h = hover === null ? null : data[hover];
  const legend = [["submitted", "LS masuk", "#38bdf8"], ["issued", "LS terbit", "#34d399"]] as const;
  return (
    <>
      <div className="mb-3 flex flex-wrap items-center gap-3">
        {legend.map(([k, label, c]) => (
          <button key={k} onClick={() => setShow({ ...show, [k]: !show[k] })} aria-pressed={show[k]}
            className={`flex items-center gap-1.5 text-xs transition-opacity ${show[k] ? "text-slate-200" : "text-slate-500 line-through opacity-70"}`}>
            <span className="h-2 w-2 rounded-full" style={{ background: c }} />{label}
          </button>
        ))}
        <div className="ml-auto"><Seg value={range} options={[{ v: 7, label: "7 hari" }, { v: 14, label: "14 hari" }]} onChange={v => { setRange(v); setHover(null); }} /></div>
      </div>
      <div className="relative h-44"
        onMouseLeave={() => setHover(null)}
        onMouseMove={e => { const r = e.currentTarget.getBoundingClientRect(); setHover(Math.max(0, Math.min(n - 1, Math.round(((e.clientX - r.left) / r.width) * (n - 1))))); }}>
        <svg viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none" className="h-full w-full">
          <defs>
            <linearGradient id="gSub" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#38bdf8" stopOpacity=".35" /><stop offset="1" stopColor="#38bdf8" stopOpacity="0" /></linearGradient>
            <linearGradient id="gIss" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#34d399" stopOpacity=".35" /><stop offset="1" stopColor="#34d399" stopOpacity="0" /></linearGradient>
          </defs>
          {[0, 1, 2, 3].map(i => {
            const gy = top + (i / 3) * (H - top - bottom);
            return <line key={i} x1="0" x2={W} y1={gy} y2={gy} stroke="rgba(255,255,255,.1)" strokeDasharray="4 4" vectorEffect="non-scaling-stroke" />;
          })}
          {show.submitted && <path d={area("submitted")} fill="url(#gSub)" />}
          {show.issued && <path d={area("issued")} fill="url(#gIss)" />}
          {show.submitted && <path d={line("submitted")} fill="none" stroke="#38bdf8" strokeWidth="2" vectorEffect="non-scaling-stroke" />}
          {show.issued && <path d={line("issued")} fill="none" stroke="#34d399" strokeWidth="2" vectorEffect="non-scaling-stroke" />}
        </svg>
        {h && hover !== null && (
          <>
            <div className="pointer-events-none absolute inset-y-0 w-px bg-white/30" style={{ left: `${(hover / (n - 1)) * 100}%` }} />
            {vis.map(k => (
              <span key={k} className="pointer-events-none absolute h-2.5 w-2.5 -translate-x-1/2 -translate-y-1/2 rounded-full ring-2 ring-slate-900"
                style={{ left: `${(hover / (n - 1)) * 100}%`, top: `${(y(h[k]) / H) * 100}%`, background: k === "submitted" ? "#38bdf8" : "#34d399" }} />
            ))}
            <div className="pointer-events-none absolute -top-1 z-10 rounded-lg bg-slate-900/90 px-2.5 py-1.5 text-xs text-white shadow-lg ring-1 ring-white/10"
              style={{ left: `${(hover / (n - 1)) * 100}%`, transform: `translateX(${hover > n * 0.7 ? "-105%" : "8%"})` }}>
              <div className="mb-0.5 text-slate-400">{h.date.slice(8)}/{h.date.slice(5, 7)}</div>
              <div>Masuk <b className="tabular-nums">{h.submitted}</b> • Terbit <b className="tabular-nums">{h.issued}</b></div>
            </div>
          </>
        )}
      </div>
      <div className="mt-1 flex justify-between text-[10px] text-slate-500">{data.map(t => <span key={t.date}>{t.date.slice(8)}</span>)}</div>
    </>
  );
}

function SlaDonut({ ok, warning, breach, issuedOntime, issuedLate, selected, onPick }: {
  ok: number; warning: number; breach: number; issuedOntime: number; issuedLate: number; selected: string; onPick: (s: string) => void;
}) {
  const R = 52, C = 2 * Math.PI * R;
  const segs = [
    { k: "ok", v: ok + issuedOntime, color: "#34d399", label: "Aman", sub: `${ok} aktif • ${issuedOntime} terbit sesuai SLA` },
    { k: "warning", v: warning, color: "#fbbf24", label: "Hampir", sub: "aktif, 80–100% dari batas" },
    { k: "breach", v: breach + issuedLate, color: "#fb7185", label: "Lewat", sub: `${breach} aktif • ${issuedLate} terbit melebihi SLA` },
  ];
  const sum = segs.reduce((a, s) => a + s.v, 0);
  let offset = 0;
  return (
    <div className="flex flex-col items-center gap-4">
      <div className="relative h-40 w-40 shrink-0">
        <svg viewBox="0 0 140 140" className="h-40 w-40 -rotate-90">
          <circle cx="70" cy="70" r={R} fill="none" stroke="rgba(255,255,255,.1)" strokeWidth="14" />
          {segs.map(sg => {
            const len = sum ? (sg.v / sum) * C : 0;
            const el = <circle key={sg.k} cx="70" cy="70" r={R} fill="none" stroke={sg.color} strokeWidth="14"
              strokeDasharray={`${len} ${C - len}`} strokeDashoffset={-offset} className="transition-all duration-700 motion-reduce:transition-none" />;
            offset += len;
            return el;
          })}
        </svg>
        <div className="absolute inset-0 grid place-items-center text-center">
          <div><div className="text-2xl font-semibold tabular-nums text-white">{sum ? `${Math.round((segs[0].v / sum) * 100)}%` : "-"}</div><div className="text-xs text-slate-400">{sum ? "dalam batas" : "belum ada data"}</div></div>
        </div>
      </div>
      <ul className="w-full space-y-1">
        {segs.map(sg => (
          <li key={sg.k}>
            <button onClick={() => onPick(selected === sg.k ? "" : sg.k)}
              className={`flex w-full items-center justify-between gap-3 rounded-lg px-3 py-1.5 text-left text-sm transition-colors hover:bg-white/10 ${selected === sg.k ? "bg-white/10 ring-1 ring-sky-400/60" : ""}`}>
              <span className="min-w-0">
                <span className="flex items-center gap-2 text-slate-100"><span className="h-2.5 w-2.5 shrink-0 rounded-full" style={{ background: sg.color }} />{sg.label}</span>
                <span className="block pl-[18px] text-xs text-slate-400">{sg.sub}</span>
              </span>
              <b className="tabular-nums text-white">{sg.v}</b>
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}

function Pipeline({ stages, selected, onPick }: {
  stages: { stage: string; count: number }[]; selected: string; onPick: (s: string) => void;
}) {
  const [ready, setReady] = useState(false);
  useEffect(() => { const id = requestAnimationFrame(() => setReady(true)); return () => cancelAnimationFrame(id); }, []);
  const max = Math.max(1, ...stages.map(s => s.count));
  return (
    <ul className="space-y-0.5">
      {stages.map(s => {
        const sel = selected === s.stage;
        return (
          <li key={s.stage}>
            <button onClick={() => onPick(sel ? "" : s.stage)}
              className={`flex w-full items-center gap-3 rounded-lg px-2 py-1.5 text-left transition-colors hover:bg-white/10 ${sel ? "bg-white/10 ring-1 ring-sky-400/60" : ""}`}>
              <span className="w-28 shrink-0 truncate text-sm text-slate-200 sm:w-36">{s.stage}</span>
              <span className="relative h-2 flex-1 overflow-hidden rounded-full bg-white/10">
                <span className={`absolute inset-y-0 left-0 rounded-full ${STAGE_BAR[s.stage] ?? "bg-slate-400"} transition-[width] duration-700 ease-out motion-reduce:transition-none`}
                  style={{ width: ready ? `${(s.count / max) * 100}%` : "0%" }} />
              </span>
              <span className="w-6 text-right text-sm font-semibold tabular-nums text-white">{s.count}</span>
            </button>
          </li>
        );
      })}
    </ul>
  );
}

function StagePressure({ stages, selected, onPick }: { stages: SlaOv["stages"]; selected: string; onPick: (s: string) => void }) {
  return (
    <ul className="space-y-0.5">
      {stages.map(s => {
        const tot = s.ok + s.warning + s.breach;
        const sel = selected === s.stage;
        return (
          <li key={s.stage}>
            <button onClick={() => onPick(sel ? "" : s.stage)}
              className={`w-full rounded-lg px-2 py-1.5 text-left transition-colors hover:bg-white/10 ${sel ? "bg-white/10 ring-1 ring-sky-400/60" : ""}`}>
              <span className="flex items-center justify-between gap-2 text-sm">
                <span className="truncate text-slate-200">{s.stage}</span>
                <span className="shrink-0 text-xs text-slate-400">batas {s.limit_h} jam</span>
              </span>
              <span className="mt-1 flex h-2 overflow-hidden rounded-full bg-white/10">
                {tot > 0 && <>
                  <span className="bg-emerald-400" style={{ width: `${(s.ok / tot) * 100}%` }} />
                  <span className="bg-amber-400" style={{ width: `${(s.warning / tot) * 100}%` }} />
                  <span className="bg-rose-400" style={{ width: `${(s.breach / tot) * 100}%` }} />
                </>}
              </span>
              <span className="mt-0.5 block text-[11px] text-slate-400">Aman {s.ok} • Hampir {s.warning} • Lewat {s.breach}</span>
            </button>
          </li>
        );
      })}
    </ul>
  );
}

function OfficerList({ rows, selected, onPick }: { rows: Stats["by_officer"]; selected: string; onPick: (o: string) => void }) {
  if (!rows.length) return <p className="py-6 text-center text-sm text-slate-400">Belum ada data petugas.</p>;
  const max = Math.max(1, ...rows.map(r => r.total));
  return (
    <ul className="space-y-1">
      {rows.map(o => {
        const sel = selected === o.officer;
        const ini = o.officer.split(" ").map(w => w[0]).slice(0, 2).join("").toUpperCase();
        return (
          <li key={o.officer}>
            <button onClick={() => onPick(sel ? "" : o.officer)}
              className={`flex w-full items-center gap-3 rounded-xl px-2 py-1.5 text-left transition-colors hover:bg-white/10 ${sel ? "bg-white/10 ring-1 ring-sky-400/60" : ""}`}>
              <span className="grid h-9 w-9 shrink-0 place-items-center rounded-full bg-gradient-to-br from-sky-400 to-indigo-500 text-xs font-semibold text-white">{ini}</span>
              <span className="min-w-0 flex-1">
                <span className="flex items-baseline justify-between gap-2">
                  <span className="truncate text-sm text-slate-100">{o.officer}</span>
                  <span className="shrink-0 text-xs text-slate-400">{o.issued}/{o.total} terbit</span>
                </span>
                <span className="mt-1 block h-1.5 overflow-hidden rounded-full bg-white/10">
                  <span className="block h-full rounded-full bg-sky-400/40" style={{ width: `${(o.total / max) * 100}%` }}>
                    <span className="block h-full rounded-full bg-emerald-400" style={{ width: `${o.total ? (o.issued / o.total) * 100 : 0}%` }} />
                  </span>
                </span>
              </span>
              {o.breach > 0 && <span className="shrink-0 rounded-full bg-rose-500/20 px-2 py-0.5 text-xs text-rose-300">{o.breach} lewat</span>}
            </button>
          </li>
        );
      })}
    </ul>
  );
}

function CustomerList({ rows, selected, onPick }: { rows: Stats["top_customers"]; selected: string; onPick: (c: string) => void }) {
  if (!rows.length) return <p className="py-6 text-center text-sm text-slate-400">Belum ada data customer.</p>;
  const max = Math.max(1, ...rows.map(r => r.count));
  return (
    <ul className="space-y-1">
      {rows.map(c => {
        const sel = selected === c.customer;
        return (
          <li key={c.customer}>
            <button onClick={() => onPick(sel ? "" : c.customer)}
              className={`w-full rounded-lg px-2 py-1.5 text-left transition-colors hover:bg-white/10 ${sel ? "bg-white/10 ring-1 ring-sky-400/60" : ""}`}>
              <span className="flex items-baseline justify-between gap-2 text-sm"><span className="truncate text-slate-100">{c.customer}</span><b className="tabular-nums text-white">{c.count}</b></span>
              <span className="mt-1 block h-1.5 overflow-hidden rounded-full bg-white/10"><span className="block h-full rounded-full bg-indigo-400" style={{ width: `${(c.count / max) * 100}%` }} /></span>
            </button>
          </li>
        );
      })}
    </ul>
  );
}

function Watchlist({ items, open }: { items: LS[]; open: (id: number) => void }) {
  if (!items.length) return <p className="py-6 text-center text-sm text-slate-400">Tidak ada LS yang hampir atau melewati SLA.</p>;
  return (
    <ul className="space-y-1">
      {items.slice(0, 6).map(r => {
        const s = slaOf(r);
        const breach = s?.status === "breach";
        const pct = s?.pct ?? 0;
        return (
          <li key={r.id}>
            <button onClick={() => open(r.id)} className="w-full rounded-xl px-3 py-2 text-left transition-colors hover:bg-white/10">
              <span className="flex items-center justify-between gap-2">
                <span className="truncate text-sm font-medium text-white">{r.ls_number}<span className="ml-2 font-normal text-slate-400">{r.customer}</span></span>
                <span className={`shrink-0 text-xs font-semibold tabular-nums ${breach ? "text-rose-300" : "text-amber-300"}`}>{pct}%</span>
              </span>
              <span className="mt-1.5 block h-1.5 overflow-hidden rounded-full bg-white/10">
                <span className={`block h-full rounded-full ${breach ? "bg-rose-400" : "bg-amber-400"}`} style={{ width: `${Math.min(pct, 100)}%` }} />
              </span>
              <span className="mt-1 flex justify-between text-xs text-slate-400"><span>{r.stage}</span><span>{s ? `${s.elapsed_h} / ${s.limit_h} jam` : ""}</span></span>
            </button>
          </li>
        );
      })}
    </ul>
  );
}

function Activity({ items, open }: { items: Notif[]; open: (id: number) => void }) {
  const dot: Record<string, string> = { info: "bg-sky-400", warning: "bg-amber-400", danger: "bg-rose-400" };
  if (!items.length) return <p className="py-6 text-center text-sm text-slate-400">Belum ada aktivitas.</p>;
  return (
    <ul className="space-y-0.5">
      {items.slice(0, 6).map(n => (
        <li key={n.id}>
          <button onClick={() => { if (n.ls_id) open(n.ls_id); }}
            className={`flex w-full gap-3 rounded-xl px-3 py-2 text-left transition-colors hover:bg-white/10 ${n.read ? "opacity-60" : ""}`}>
            <span className={`mt-1.5 h-2 w-2 shrink-0 rounded-full ${dot[n.level] ?? "bg-slate-400"}`} />
            <span className="min-w-0"><span className="block text-sm text-slate-100">{n.message}</span><span className="text-xs text-slate-400">{fmt(n.at)}</span></span>
          </button>
        </li>
      ))}
    </ul>
  );
}

export function Dashboard({ token, user, open, tick }: P) {
  const [summary, setSummary] = useState<Summary | null>(null);
  const [stats, setStats] = useState<Stats | null>(null);
  const [slaOv, setSlaOv] = useState<SlaOv | null>(null);
  const [notif, setNotif] = useState<Notif[]>([]);
  const [rows, setRows] = useState<LS[]>([]);
  const [search, setSearch] = useState("");
  const [stage, setStage] = useState("");
  const [today, setToday] = useState(false);
  const [sla, setSla] = useState("");
  const [officer, setOfficer] = useState("");
  const [auto, setAuto] = useState(true);
  const [refresh, setRefresh] = useState(0);
  const [updated, setUpdated] = useState<Date | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");

  useEffect(() => {
    if (!auto) return;
    const t = setInterval(() => { if (!document.hidden) setRefresh(x => x + 1); }, 30000);
    return () => clearInterval(t);
  }, [auto]);

  useEffect(() => {
    let alive = true;
    let timer: ReturnType<typeof setTimeout> | undefined;
    const t0 = Date.now();
    setBusy(true);
    Promise.allSettled([
      api<Summary>("/api/dashboard/summary", token),
      api<Stats>("/api/stats", token),
      api<SlaOv>("/api/sla/overview", token),
      api<{ unread: number; items: Notif[] }>("/api/notifications", token),
    ]).then(([a, b, c, d]) => {
      if (!alive) return;
      if (a.status === "fulfilled") { setSummary(a.value); setUpdated(new Date()); setErr(""); }
      else setErr("Gagal memuat data dashboard. Periksa koneksi ke server atau masuk ulang.");
      if (b.status === "fulfilled") setStats(b.value);
      if (c.status === "fulfilled") setSlaOv(c.value);
      if (d.status === "fulfilled") setNotif(d.value.items);
      timer = setTimeout(() => { if (alive) setBusy(false); }, Math.max(0, 600 - (Date.now() - t0)));
    });
    return () => { alive = false; if (timer) clearTimeout(timer); };
  }, [token, tick, refresh]);

  useEffect(() => {
    const p = new URLSearchParams({ search, stage, today: String(today), sla, officer });
    const t = setTimeout(() => api<LS[]>(`/api/ls?${p}`, token).then(setRows).catch(() => {}), 250);
    return () => clearTimeout(t);
  }, [token, search, stage, today, sla, officer, tick, refresh]);

  const slaLabel: Record<string, string> = { ok: "SLA aman", warning: "SLA hampir", breach: "SLA lewat" };
  const chips = [
    stage && { label: `Tahap: ${stage}`, clear: () => setStage("") },
    sla && { label: slaLabel[sla] ?? sla, clear: () => setSla("") },
    officer && { label: `Petugas: ${officer}`, clear: () => setOfficer("") },
    today && { label: "Hari ini saja", clear: () => setToday(false) },
    search && { label: `Cari: ${search}`, clear: () => setSearch("") },
  ].filter(Boolean) as { label: string; clear: () => void }[];
  const resetAll = () => { setStage(""); setSla(""); setOfficer(""); setToday(false); setSearch(""); };

  const slaS = summary?.sla as unknown as { ok: number; warning: number; breach: number } | undefined;
  const iss = (summary as unknown as { issued?: { ontime: number; late: number } } | null)?.issued;
  const issuedOntime = iss?.ontime ?? 0, issuedLate = iss?.late ?? 0;
  const tp = stats?.throughput ?? [];
  const last = tp[tp.length - 1], prev = tp[tp.length - 2];
  const dlt = (a?: number, b?: number) => (a === undefined || b === undefined || b === 0 ? null : Math.round(((a - b) / b) * 100));
  const firstName = user.full_name.split(" ")[0];

  return (
    <div className="space-y-4 text-slate-100">
      <div className="rise flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="text-sm text-sky-200/80">{new Date().toLocaleDateString("id-ID", { weekday: "long", day: "numeric", month: "long", year: "numeric" })}</p>
          <h2 className="text-2xl font-bold text-white">Halo, {firstName}</h2>
          <p className="text-sm text-slate-400">Ringkasan operasional LS dari data aplikasi yang sedang berjalan</p>
        </div>
        <div className="flex items-center gap-2">
          <span className={`${PILL} hover:bg-white/10`}>
            <span className="relative flex h-2 w-2">
              {auto && <span className="absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75 motion-safe:animate-ping" />}
              <span className={`relative inline-flex h-2 w-2 rounded-full ${auto ? "bg-emerald-400" : "bg-slate-400"}`} />
            </span>
            {auto ? "Live" : "Jeda"}
            {updated && <span className="text-slate-400">• {updated.toLocaleTimeString("id-ID")}</span>}
          </span>
          <button onClick={() => setAuto(!auto)} className={PILL}>{auto ? "Jeda" : "Lanjutkan"}</button>
          <button onClick={() => setRefresh(x => x + 1)} disabled={busy} aria-busy={busy} className={PILL}>
            <Icon d={ICON.refresh} className={`h-3.5 w-3.5 ${busy ? "motion-safe:animate-spin" : ""}`} />{busy ? "Memuat…" : "Segarkan"}
          </button>
        </div>
      </div>

      {err && <div role="alert" className="rounded-xl bg-rose-500/15 px-4 py-2.5 text-sm text-rose-200 ring-1 ring-rose-400/30">{err}</div>}

      {!summary || !slaS ? <KpiSkeleton /> : (
        <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
          <KpiCard label="Total LS" value={summary.total} icon={ICON.list} color="#94a3b8" onClick={resetAll} delay={0} />
          <KpiCard label="Masuk hari ini" value={summary.today} icon={ICON.inbox} color="#38bdf8" spark={tp.map(t => t.submitted)} delta={dlt(last?.submitted, prev?.submitted)}
            onClick={() => setToday(!today)} active={today} delay={50} />
          <KpiCard label="Terbit hari ini" value={summary.issued_today} icon={ICON.check} color="#34d399" spark={tp.map(t => t.issued)} delta={dlt(last?.issued, prev?.issued)} delay={100} />
          <KpiCard label="Menunggu approval" value={summary.pending_approval} icon={ICON.clock} color="#fb923c"
            onClick={() => setStage(stage === "Menunggu Approval" ? "" : "Menunggu Approval")} active={stage === "Menunggu Approval"} delay={150} />
          <KpiCard label="Revisi pending" value={summary.pending_revisions} icon={ICON.edit} color="#fbbf24" delay={200} />
          <KpiCard label="SLA terlampaui" value={slaS.breach + issuedLate} icon={ICON.alert} color="#fb7185"
            onClick={() => setSla(sla === "breach" ? "" : "breach")} active={sla === "breach"} delay={250} />
          <KpiCard label="Rata-rata proses" value={stats ? stats.avg_cycle_hours : null} suffix="jam" dp={1} icon={ICON.clock} color="#a78bfa" delay={300} />
          <KpiCard label="Terbit sesuai SLA" value={stats ? stats.sla_compliance : null} suffix="%" icon={ICON.shield} color="#2dd4bf" delay={350} />
        </div>
      )}

      <div className="grid gap-4 lg:grid-cols-3">
        <Panel title="Tren LS" hint="Masuk dan terbit per hari" className="lg:col-span-2" delay={150}>
          <TrendChart s={stats} />
        </Panel>
        <Panel title="Kepatuhan SLA" hint={slaS ? `${slaS.ok + slaS.warning + slaS.breach + issuedOntime + issuedLate} LS • aktif dan sudah terbit` : undefined} delay={200}>
          {slaS ? <SlaDonut ok={slaS.ok} warning={slaS.warning} breach={slaS.breach} issuedOntime={issuedOntime} issuedLate={issuedLate} selected={sla} onPick={setSla} /> : <Loading h="h-52" />}
        </Panel>
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <Panel title="Alur LS per tahap" hint="Klik tahap untuk memfilter daftar" delay={250}>
          {summary ? <Pipeline stages={summary.stages} selected={stage} onPick={setStage} /> : <Loading h="h-64" />}
        </Panel>
        <Panel title="Tekanan SLA per tahap" hint="Aman, hampir, dan lewat pada LS aktif" delay={300}>
          {slaOv ? <StagePressure stages={slaOv.stages} selected={stage} onPick={setStage} /> : <Loading h="h-64" />}
        </Panel>
        <Panel title="Kinerja petugas" hint="Klik petugas untuk memfilter daftar" delay={350}>
          {stats ? <OfficerList rows={stats.by_officer} selected={officer} onPick={setOfficer} /> : <Loading h="h-64" />}
        </Panel>
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <Panel title="Perlu perhatian" hint={slaOv ? `${slaOv.items.length} LS hampir atau melewati SLA` : undefined} delay={400}>
          {slaOv ? <Watchlist items={slaOv.items} open={open} /> : <Loading h="h-56" />}
        </Panel>
        <Panel title="Aktivitas terbaru" hint="Notifikasi sistem untuk akun Anda" delay={450}>
          <Activity items={notif} open={open} />
        </Panel>
        <Panel title="Top customer" hint="Klik customer untuk mencari LS-nya" delay={500}>
          {stats ? <CustomerList rows={stats.top_customers} selected={search} onPick={setSearch} /> : <Loading h="h-56" />}
        </Panel>
      </div>

      <section className="space-y-3">
        <div className="flex flex-col gap-2 sm:flex-row">
          <div className="relative flex-1">
            <span className="pointer-events-none absolute inset-y-0 left-3 flex items-center text-slate-400"><Icon d={ICON.search} className="h-4 w-4" /></span>
            <input className={`${FIELD} pl-9`} placeholder="Cari LS, PI, atau customer…" value={search} onChange={e => setSearch(e.target.value)} />
          </div>
          <select className={`${FIELD} sm:w-44 [&>option]:text-slate-900`} value={sla} onChange={e => setSla(e.target.value)}>
            <option value="">Semua SLA</option><option value="ok">Aman</option><option value="warning">Hampir</option><option value="breach">Lewat</option>
          </select>
          <button onClick={() => setToday(!today)}
            className={`rounded-lg px-3 py-2 text-sm ring-1 transition-colors ${today ? "bg-sky-500 text-white ring-sky-400" : "bg-white/10 text-slate-100 ring-white/15 hover:bg-white/15"}`}>Hari ini saja</button>
        </div>
        <div className="flex flex-wrap items-center gap-2 text-sm text-slate-300">
          <span>Menampilkan <b className="text-white">{rows.length}</b> LS</span>
          {chips.map(c => (
            <button key={c.label} onClick={c.clear} className="inline-flex items-center gap-1 rounded-full bg-sky-400/15 px-2.5 py-1 text-xs text-sky-200 ring-1 ring-sky-400/30 hover:bg-sky-400/25">{c.label}<span aria-hidden>×</span></button>
          ))}
          {chips.length > 1 && <button onClick={resetAll} className="text-xs text-slate-400 underline hover:text-white">Reset semua</button>}
        </div>
        <LsList rows={rows} open={open} glass />
      </section>
    </div>
  );
}

const BTN = "rounded-lg bg-sky-500 px-3 py-2 text-sm font-medium text-white transition-colors hover:bg-sky-400 disabled:opacity-60";
const BTN_GHOST = "rounded-lg bg-white/10 px-3 py-2 text-sm text-slate-100 ring-1 ring-white/15 transition-colors hover:bg-white/15 disabled:opacity-60";

export function Approvals({ token, user, open, tick }: P) {
  const [ls, setLs] = useState<LS[]>([]);
  const [revs, setRevs] = useState<Rev[]>([]);
  useEffect(() => {
    api<LS[]>("/api/ls?stage=Menunggu%20Approval", token).then(setLs).catch(() => {});
    api<Rev[]>("/api/revisions?status=Diajukan", token).then(setRevs).catch(() => {});
  }, [token, tick]);
  const can = ["supervisor", "admin"].includes(user.role);
  return (
    <div className="space-y-6">
      {!can && <p className="rise rounded-xl bg-amber-400/10 px-4 py-2.5 text-sm text-amber-200 ring-1 ring-amber-400/30">Anda hanya dapat melihat antrian. Persetujuan dilakukan supervisor/admin.</p>}
      <section className="space-y-3">
        <h2 className="text-lg font-semibold text-white">Penerbitan LS menunggu approval <span className="ml-1 text-sm font-normal text-slate-400">({ls.length})</span></h2>
        <LsList rows={ls} open={open} glass />
      </section>
      <section className="space-y-3">
        <h2 className="text-lg font-semibold text-white">Revisi data menunggu persetujuan <span className="ml-1 text-sm font-normal text-slate-400">({revs.length})</span></h2>
        {!revs.length && <div className={`${GLASS} py-10 text-center text-sm text-slate-400`}>Tidak ada revisi pending.</div>}
        <div className="space-y-2">
          {revs.map(r => (
            <div key={r.id} onClick={() => open(r.ls_id)} className={`${GLASS} cursor-pointer p-4 transition-colors hover:bg-white/[0.11]`}>
              <div className="flex justify-between"><b className="text-white">{r.ls_number}</b><span className="text-xs text-slate-400">{fmt(r.requested_at)}</span></div>
              <div className="mt-1 text-sm text-slate-200">{r.customer} • {FIELD_LABEL[r.field] ?? r.field}: <span className="text-slate-400">{r.old}</span> → <b className="text-sky-300">{r.new}</b></div>
              <div className="mt-0.5 text-xs text-slate-400">{r.reason} • oleh {r.requested_by}</div>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}

type SlaOv = { stages: { stage: string; limit_h: number; ok: number; warning: number; breach: number }[]; items: LS[] };
export function SlaPage({ token, user, open, tick }: P) {
  const [d, setD] = useState<SlaOv | null>(null);
  const [msg, setMsg] = useState("");
  const [bad, setBad] = useState(false);
  const load = () => api<SlaOv>("/api/sla/overview", token).then(setD).catch(() => {});
  useEffect(() => { load(); }, [token, tick]);
  const scan = async () => {
    try {
      const r = await api<{ created: number }>("/api/sla/scan", token, { method: "POST" });
      setBad(false); setMsg(`Scan selesai: ${r.created} notifikasi baru`); load();
    } catch (e) { setBad(true); setMsg(`Scan gagal: ${(e as Error).message}`); }
  };
  if (!d) return <Loading h="h-40" />;
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold text-white">Monitoring SLA per tahap</h2>
          <p className="text-sm text-slate-400">Batas jam tiap tahap dan sebaran status LS aktif</p>
        </div>
        {["supervisor", "admin"].includes(user.role) && <button className={BTN_GHOST} onClick={scan}>Scan SLA sekarang</button>}
      </div>
      {msg && <p className={`text-sm ${bad ? "text-rose-300" : "text-emerald-300"}`}>{msg}</p>}
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {d.stages.map((s, i) => {
          const tot = s.ok + s.warning + s.breach || 1;
          return (
            <div key={s.stage} className={`rise ${GLASS} space-y-2 p-4`} style={{ animationDelay: `${i * 50}ms` }}>
              <div className="flex items-center justify-between">
                <span className={`rounded-full px-2 py-0.5 text-xs ${STAGE_COLOR[s.stage]}`}>{s.stage}</span>
                <span className="text-xs text-slate-400">batas {s.limit_h} jam</span>
              </div>
              <div className="flex h-2 overflow-hidden rounded-full bg-white/10">
                <div className="bg-emerald-400" style={{ width: `${(s.ok / tot) * 100}%` }} />
                <div className="bg-amber-400" style={{ width: `${(s.warning / tot) * 100}%` }} />
                <div className="bg-rose-400" style={{ width: `${(s.breach / tot) * 100}%` }} />
              </div>
              <div className="text-xs text-slate-300">Aman {s.ok} • Hampir {s.warning} • Lewat {s.breach}</div>
            </div>
          );
        })}
      </div>
      <h3 className="text-lg font-semibold text-white">LS yang hampir / melewati SLA <span className="ml-1 text-sm font-normal text-slate-400">({d.items.length})</span></h3>
      <LsList rows={d.items} open={open} glass />
    </div>
  );
}

/** Mengunduh berkas dari API yang butuh token, lalu menyimpannya lewat peramban. Mengembalikan nama berkas. */
async function saveFile(url: string, token: string, fallback: string): Promise<string> {
  const r = await fetch(url, { headers: { Authorization: `Bearer ${token}` } });
  if (!r.ok) {
    let msg = `Gagal membuat laporan (kode ${r.status}).`;
    try {
      const j = await r.json();
      if (typeof j.detail === "string") msg = j.detail;
    } catch { /* respons bukan JSON */ }
    throw new Error(msg);
  }
  const name = /filename="?([^";]+)"?/i.exec(r.headers.get("Content-Disposition") ?? "")?.[1] ?? fallback;
  const href = URL.createObjectURL(await r.blob());
  const a = document.createElement("a");
  a.href = href;
  a.download = name;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(href), 4000);
  return name;
}

type Stats = {
  total: number; issued: number; avg_cycle_hours: number; sla_compliance: number | null;
  throughput: { date: string; submitted: number; issued: number }[];
  by_officer: { officer: string; total: number; issued: number; breach: number }[];
  top_customers: { customer: string; count: number }[];
};
export function Reports({ token, tick }: P) {
  const [s, setS] = useState<Stats | null>(null);
  const [stage, setStage] = useState("");
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [err, setErr] = useState("");
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState<"xlsx" | "pdf" | null>(null);
  useEffect(() => { api<Stats>("/api/stats", token).then(setS).catch(() => {}); }, [token, tick]);
  const exp = async (ext: "xlsx" | "pdf") => {
    setErr(""); setNote("");
    if (from && to && from > to) { setErr("Tanggal awal tidak boleh setelah tanggal akhir."); return; }
    const p = new URLSearchParams();
    if (stage) p.set("stage", stage);
    if (from) p.set("date_from", from);
    if (to) p.set("date_to", to);
    setBusy(ext);
    try {
      const name = await saveFile(`/api/export/ls.${ext}?${p}`, token, `laporan-ls.${ext}`);
      setNote(`Laporan berhasil dibuat: ${name}`);
    } catch (e) { setErr((e as Error).message); }
    finally { setBusy(null); }
  };
  const iso = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  const ago = (n: number) => { const d = new Date(); d.setDate(d.getDate() - n); return iso(d); };
  const presets = [
    { label: "Hari ini", apply: () => { setFrom(iso(new Date())); setTo(iso(new Date())); } },
    { label: "7 hari terakhir", apply: () => { setFrom(ago(6)); setTo(iso(new Date())); } },
    { label: "30 hari terakhir", apply: () => { setFrom(ago(29)); setTo(iso(new Date())); } },
    { label: "Bulan ini", apply: () => { const n = new Date(); setFrom(iso(new Date(n.getFullYear(), n.getMonth(), 1))); setTo(iso(n)); } },
  ];
  if (!s) return <Loading h="h-40" />;
  return (
    <div className="space-y-4">
      <div>
        <h2 className="text-lg font-semibold text-white">Laporan</h2>
        <p className="text-sm text-slate-400">Ringkasan kinerja dan ekspor data LS</p>
      </div>
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <KpiCard label="Total LS" value={s.total} icon={ICON.list} color="#94a3b8" />
        <KpiCard label="LS terbit" value={s.issued} icon={ICON.check} color="#34d399" delay={50} />
        <KpiCard label="Rata-rata proses" value={s.avg_cycle_hours} suffix="jam" dp={1} icon={ICON.clock} color="#a78bfa" delay={100} />
        <KpiCard label="Terbit sesuai SLA" value={s.sla_compliance} suffix="%" icon={ICON.shield} color="#2dd4bf" delay={150} />
      </div>
      <Panel title="Tren LS" hint="Masuk dan terbit per hari" delay={150}><TrendChart s={s} /></Panel>
      <div className="grid gap-4 md:grid-cols-2">
        <Panel title="Kinerja petugas" delay={200}>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="text-left text-slate-400"><tr><th className="pb-2 font-medium">Petugas</th><th className="pb-2 font-medium">Total</th><th className="pb-2 font-medium">Terbit</th><th className="pb-2 font-medium">SLA lewat</th></tr></thead>
              <tbody>{s.by_officer.map(o => (
                <tr key={o.officer} className="border-t border-white/10">
                  <td className="py-2 text-slate-100">{o.officer}</td>
                  <td className="tabular-nums text-slate-200">{o.total}</td>
                  <td className="tabular-nums text-slate-200">{o.issued}</td>
                  <td className={`tabular-nums ${o.breach ? "text-rose-300" : "text-slate-300"}`}>{o.breach}</td>
                </tr>
              ))}</tbody>
            </table>
          </div>
        </Panel>
        <Panel title="Top customer" delay={250}>
          {s.top_customers.map(c => (
            <div key={c.customer} className="flex justify-between border-t border-white/10 py-2 text-sm first:border-t-0"><span className="text-slate-100">{c.customer}</span><b className="tabular-nums text-white">{c.count}</b></div>
          ))}
        </Panel>
      </div>
      <Panel title="Ekspor laporan" hint="Unduh data LS sesuai filter sebagai Excel atau PDF" delay={300}>
        <div className="grid gap-2 sm:grid-cols-3">
          <label className="block text-xs text-slate-400">Tahap
            <select className={`${FIELD} mt-1 [&>option]:text-slate-900`} value={stage} onChange={e => setStage(e.target.value)}>
              <option value="">Semua tahap</option>
              {Object.keys(STAGE_COLOR).map(x => <option key={x}>{x}</option>)}
            </select>
          </label>
          <label className="block text-xs text-slate-400">Diajukan dari
            <input type="date" className={`${FIELD} mt-1 [color-scheme:dark]`} value={from} onChange={e => setFrom(e.target.value)} />
          </label>
          <label className="block text-xs text-slate-400">Sampai
            <input type="date" className={`${FIELD} mt-1 [color-scheme:dark]`} value={to} onChange={e => setTo(e.target.value)} />
          </label>
        </div>
        <div className="mt-3 flex flex-wrap items-center gap-2 text-xs">
          <span className="text-slate-400">Pilih cepat:</span>
          {presets.map(p => <button key={p.label} onClick={p.apply} className={PILL}>{p.label}</button>)}
          {(stage || from || to) && <button onClick={() => { setStage(""); setFrom(""); setTo(""); }} className="text-slate-400 underline hover:text-white">Reset</button>}
        </div>
        <div className="mt-4 flex flex-wrap items-center gap-2">
          <button className={BTN} disabled={busy !== null} onClick={() => exp("xlsx")}>{busy === "xlsx" ? "Menyiapkan Excel…" : "Unduh Excel (.xlsx)"}</button>
          <button className={BTN_GHOST} disabled={busy !== null} onClick={() => exp("pdf")}>{busy === "pdf" ? "Menyiapkan PDF…" : "Unduh PDF"}</button>
        </div>
        <p className="mt-2 text-xs text-slate-500">Isi laporan: ringkasan indikator, LS per tahap, kinerja petugas, dan daftar LS lengkap dengan status SLA.</p>
        {note && <p role="status" className="mt-3 text-sm text-emerald-300">{note}</p>}
        {err && <p role="alert" className="mt-3 text-sm text-rose-300">{err}</p>}
      </Panel>
    </div>
  );
}

type Audit = { user: string; action: string; entity: string | null; entity_id: number | null; detail: string | null; at: string };
export function Admin({ token, user }: P) {
  const [users, setUsers] = useState<User[]>([]);
  const [audit, setAudit] = useState<Audit[]>([]);
  const [f, setF] = useState({ username: "", full_name: "", role: "verifikator", password: "" });
  const [err, setErr] = useState("");
  const isAdmin = user.role === "admin";
  const load = () => {
    if (isAdmin) api<User[]>("/api/users", token).then(setUsers).catch(() => {});
    api<Audit[]>("/api/audit?limit=60", token).then(setAudit).catch(() => {});
  };
  useEffect(load, [token]);
  const call = async (fn: () => Promise<unknown>) => {
    setErr("");
    try { await fn(); load(); } catch (e) { setErr((e as Error).message); }
  };
  const patch = (id: number, body: object) => call(() => api(`/api/users/${id}`, token, { method: "PATCH", body }));
  const roles = ["admin", "supervisor", "verifikator", "viewer"];
  return (
    <div className="space-y-5">
      {err && <p role="alert" className="rounded-xl bg-rose-500/15 px-4 py-2.5 text-sm text-rose-200 ring-1 ring-rose-400/30">{err}</p>}
      {isAdmin && (
        <Panel title="Manajemen user" hint="Tambah user, ubah peran, aktif atau nonaktif, dan reset password">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="text-left text-slate-400"><tr><th className="pb-2 font-medium">User</th><th className="pb-2 font-medium">Nama</th><th className="pb-2 font-medium">Role</th><th className="pb-2 font-medium">Aktif</th><th /></tr></thead>
              <tbody>
                {users.map(u => (
                  <tr key={u.id} className="border-t border-white/10">
                    <td className="py-2 text-slate-100">{u.username}</td><td className="text-slate-200">{u.full_name}</td>
                    <td><select className="rounded-md bg-white/10 px-1.5 py-1 text-slate-100 ring-1 ring-white/15 [&>option]:text-slate-900" value={u.role} onChange={e => patch(u.id!, { role: e.target.value })}>
                      {roles.map(r => <option key={r}>{r}</option>)}</select></td>
                    <td><input type="checkbox" className="h-4 w-4 accent-sky-400" checked={!!u.active} onChange={e => patch(u.id!, { active: e.target.checked })} /></td>
                    <td><button className="text-xs text-sky-300 underline hover:text-sky-200" onClick={() => { const p = prompt("Password baru (min. 8, huruf+angka):"); if (p) patch(u.id!, { password: p }); }}>Reset password</button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="mt-4 grid gap-2 sm:grid-cols-5">
            <input className={FIELD} placeholder="username" value={f.username} onChange={e => setF({ ...f, username: e.target.value })} />
            <input className={FIELD} placeholder="Nama lengkap" value={f.full_name} onChange={e => setF({ ...f, full_name: e.target.value })} />
            <select className={`${FIELD} [&>option]:text-slate-900`} value={f.role} onChange={e => setF({ ...f, role: e.target.value })}>{roles.map(r => <option key={r}>{r}</option>)}</select>
            <input className={FIELD} type="password" placeholder="password" value={f.password} onChange={e => setF({ ...f, password: e.target.value })} />
            <button className={BTN} onClick={() => call(async () => { await api("/api/users", token, { method: "POST", body: f }); setF({ ...f, username: "", full_name: "", password: "" }); })}>Tambah user</button>
          </div>
        </Panel>
      )}
      <Panel title="Audit log" hint="60 catatan terakhir">
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead className="text-left text-slate-400"><tr><th className="pb-2 font-medium">Waktu</th><th className="pb-2 font-medium">User</th><th className="pb-2 font-medium">Aksi</th><th className="pb-2 font-medium">Objek</th><th className="pb-2 font-medium">Detail</th></tr></thead>
            <tbody>{audit.map((a, i) => (
              <tr key={i} className="border-t border-white/10">
                <td className="whitespace-nowrap py-2 text-slate-300">{fmt(a.at)}</td><td className="text-slate-200">{a.user}</td><td className="font-medium text-white">{a.action}</td>
                <td className="text-slate-300">{a.entity ? `${a.entity} #${a.entity_id ?? ""}` : "-"}</td><td className="text-slate-400">{a.detail}</td>
              </tr>
            ))}</tbody>
          </table>
        </div>
      </Panel>
    </div>
  );
}
