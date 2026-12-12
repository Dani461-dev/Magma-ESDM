import { NavLink, Outlet, useLocation } from "react-router-dom";
import {
  LayoutDashboard, Mountain, GitCompareArrows, MapPinned, BookOpenText,
  FileText, Radio, Landmark, Menu, X
} from "lucide-react";
import { useState } from "react";
import { BrandMark, BrandWordmark } from "./Brand";
import { cn } from "../lib/format";
import { useQuery } from "@tanstack/react-query";
import { api } from "../lib/api";

const MAIN = [
  { to: "/app", label: "Dasbor", icon: LayoutDashboard, end: true },
  { to: "/app/gunung", label: "Gunung Api", icon: Mountain },
  { to: "/app/jejak", label: "Jejak Rekomendasi", icon: GitCompareArrows },
  { to: "/app/peta", label: "Peta & Cek Titik", icon: MapPinned },
  { to: "/app/kajian", label: "Kajian Sekitar", icon: BookOpenText },
  { to: "/app/lembar-desa", label: "Lembar Desa", icon: FileText },
  { to: "/app/feed", label: "Feed / CAP", icon: Radio },
  { to: "/app/laporan", label: "Laporan VAR", icon: Landmark },
];

function NavItem({ to, label, icon: Icon, end }: { to: string; label: string; icon: any; end?: boolean }) {
  return (
    <NavLink to={to} end={end} className={({ isActive }) => cn(
      "group flex items-center gap-3 rounded-xl px-3 py-2.5 text-[13px] font-semibold transition",
      isActive ? "bg-primary-soft text-primary" : "text-[#5C5551] hover:bg-[#FAF7F6] hover:text-ink"
    )}>
      {({ isActive }) => (<><Icon className={cn("h-4.5 w-4.5", isActive ? "text-primary" : "text-[#8A8480] group-hover:text-primary")} />{label}</>)}
    </NavLink>
  );
}

export function AppLayout() {
  const [open, setOpen] = useState(false);
  const loc = useLocation();
  const health = useQuery({ queryKey: ["health"], queryFn: api.health, staleTime: 30_000 });
  const modeRaw = (health.data?.status?.mode || health.data?.mode || "") as string;
  const mode = modeRaw === "live" ? "" : modeRaw;
  const modeStyle = mode === "beku" ? "bg-red-50 text-red-700 border-red-200" : mode === "cache" ? "bg-amber-50 text-amber-700 border-amber-200" : "bg-emerald-50 text-emerald-700 border-emerald-200";
  const title = MAIN.find((n) => (n.end ? loc.pathname === n.to : loc.pathname.startsWith(n.to)))?.label || "Lensa MAGMA";

  return (
    <div className="min-h-screen bg-bg text-ink">
      <div className="flex min-h-screen">
        <aside className={cn("fixed inset-y-0 left-0 z-40 w-[270px] border-r border-line bg-white px-4 py-5 transition-transform lg:translate-x-0", open ? "translate-x-0" : "-translate-x-full")}>
          <div className="flex items-center justify-between">
            <a href="#/" className="flex items-center gap-3">
              <BrandMark />
              <BrandWordmark />
            </a>
            <button className="rounded-lg p-2 text-muted hover:bg-surface-dim lg:hidden" onClick={() => setOpen(false)} aria-label="Tutup menu"><X className="h-5 w-5" /></button>
          </div>

          <div className="mt-8 space-y-6">
            <div>
              <div className="mb-2 px-3 text-[10px] font-bold tracking-[0.18em] text-[#9A948F]">UTAMA</div>
              <nav className="space-y-1" onClick={() => setOpen(false)}>
                {MAIN.map((item) => <NavItem key={item.to} {...item} />)}
              </nav>
            </div>
          </div>

        </aside>
        {open ? <div className="fixed inset-0 z-30 bg-black/20 lg:hidden" onClick={() => setOpen(false)} /> : null}

        <div className="flex min-w-0 flex-1 flex-col lg:pl-[270px]">
          <header className="sticky top-0 z-20 border-b border-line bg-white/90 backdrop-blur">
            <div className="flex items-center justify-between gap-4 px-4 py-3 sm:px-6">
              <div className="flex items-center gap-3">
                <button className="rounded-lg border border-line p-2 text-muted hover:bg-surface-dim lg:hidden" onClick={() => setOpen(true)} aria-label="Buka menu"><Menu className="h-5 w-5" /></button>
                <div>
                  <div className="text-[11px] font-semibold uppercase tracking-[0.14em] text-primary">Lensa MAGMA</div>
                  <div className="text-sm font-bold text-ink">{title}</div>
                </div>
              </div>
              <div className="flex items-center gap-3">
                <div className="hidden text-right md:block">
                  <div className="text-[11px] text-muted">Sumber: MAGMA Indonesia, PVMBG</div>
                  <div className="text-[11px] font-medium text-[#9A4A44]">Bukan kanal peringatan resmi PVMBG</div>
                </div>
                {mode ? (
                  <span className={cn("inline-flex items-center gap-2 rounded-full border px-3 py-1.5 text-[11px] font-bold uppercase", modeStyle)}>
                    <span className={cn("h-2 w-2 rounded-full", mode === "beku" ? "bg-red-500" : mode === "cache" ? "bg-amber-500" : "bg-emerald-500")} />
                    {mode}
                  </span>
                ) : null}
              </div>
            </div>
          </header>

          <main className="flex-1 px-4 py-6 sm:px-6 lg:px-8">
            <div className="mx-auto max-w-[1520px]">
              <Outlet />
            </div>
          </main>

          <footer className="border-t border-line bg-white px-4 py-4 text-xs text-muted sm:px-6">
            <div className="mx-auto flex max-w-[1520px] flex-wrap items-center justify-between gap-3">
              <span><span className="font-semibold text-primary">Sumber: MAGMA Indonesia, PVMBG</span> · Aplikasi ini bukan kanal peringatan resmi PVMBG.</span>
              <span className="inline-flex items-center gap-2"><span className="rounded-md bg-amber-50 px-2 py-1 font-medium text-amber-800">Informasi turunan Lensa, bukan informasi resmi PVMBG</span></span>
            </div>
          </footer>
        </div>
      </div>
    </div>
  );
}
