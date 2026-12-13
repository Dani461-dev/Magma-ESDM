import { useEffect, useMemo, useRef, useState } from "react";
import { ChevronDown, Mountain, Search, Star } from "lucide-react";
import { LevelPill } from "./ui";

type Gunung = {
  code?: string;
  kode?: string;
  name?: string;
  nama?: string;
  level?: number | null;
  levelNumeric?: number | null;
  level_numerik?: number | null;
  statusText?: string | null;
  status_teks?: string | null;
  status?: string | null;
  province?: string | null;
  provinsi?: string | null;
  kabupaten?: string | null;
  statusDate?: string | null;
  status_tanggal?: string | null;
};

export function PemilihGunung({
  volcanoes,
  value,
  onChange,
  title = "Pilih gunung api",
  loading = false,
}: {
  volcanoes: Gunung[];
  value: string;
  onChange: (code: string) => void;
  title?: string;
  loading?: boolean;
}) {
  const [q, setQ] = useState("");
  const [prioritas, setPrioritas] = useState(false);
  const [buka, setBuka] = useState(false);
  const akar = useRef<HTMLElement>(null);

  // Tutup kalau klik di luar atau tekan Esc.
  useEffect(() => {
    if (!buka) return;
    const luar = (e: MouseEvent) => { if (akar.current && !akar.current.contains(e.target as Node)) setBuka(false); };
    const esc = (e: KeyboardEvent) => { if (e.key === "Escape") setBuka(false); };
    document.addEventListener("mousedown", luar);
    document.addEventListener("keydown", esc);
    return () => { document.removeEventListener("mousedown", luar); document.removeEventListener("keydown", esc); };
  }, [buka]);

  const daftar = useMemo(() => {
    const term = q.trim().toLowerCase();
    return [...volcanoes]
      .filter((v) => {
        const level = Number(v.level ?? v.levelNumeric ?? v.level_numerik ?? 0);
        if (prioritas && level < 2) return false;
        if (!term) return true;
        return [v.name, v.nama, v.code, v.kode, v.province, v.provinsi, v.kabupaten, v.statusText, v.status_teks]
          .filter(Boolean)
          .some((x) => String(x).toLowerCase().includes(term));
      })
      .sort((a, b) => {
        const la = Number(a.level ?? a.levelNumeric ?? a.level_numerik ?? 0);
        const lb = Number(b.level ?? b.levelNumeric ?? b.level_numerik ?? 0);
        return lb - la || String(a.name || a.nama || "").localeCompare(String(b.name || b.nama || ""), "id");
      });
  }, [volcanoes, q, prioritas]);

  const selected = volcanoes.find((v) => (v.code || v.kode) === value);
  const selectedLevel = Number(selected?.level ?? selected?.levelNumeric ?? selected?.level_numerik ?? 0) || null;
  const selectedCode = selected?.code || selected?.kode || "";
  const prioritasCount = volcanoes.filter((v) => Number(v.level ?? v.levelNumeric ?? v.level_numerik ?? 0) >= 2).length;

  return (
    <section ref={akar} className="relative rounded-[20px] border border-garis bg-kertas p-3 shadow-[var(--shadow-lembut)]">
      <button
        type="button"
        aria-expanded={buka}
        aria-controls="daftar-gunung"
        onClick={() => setBuka((v) => !v)}
        className="flex w-full flex-wrap items-center justify-between gap-3 rounded-[14px] px-3 py-2.5 text-left hover:bg-pasir"
      >
        <span className="inline-flex items-center gap-2 text-[13px] font-bold uppercase tracking-[.08em] text-hijau-tua">
          <Mountain className="h-4 w-4" />{title}
        </span>
        <span className="flex min-w-0 items-center gap-3">
          {selected ? (
            <>
              <span className="truncate text-[16px] font-bold text-tinta">{selected.name || selected.nama || selectedCode}</span>
              <LevelPill level={selectedLevel} text={selected.statusText || selected.status_teks || selected.status || undefined} />
            </>
          ) : (
            <span className="text-[14px] text-batu">{loading ? "Memuat daftar gunung…" : `Klik untuk memilih dari ${volcanoes.length} gunung`}</span>
          )}
          <ChevronDown className={`h-5 w-5 shrink-0 text-batu transition-transform ${buka ? "rotate-180" : ""}`} />
        </span>
      </button>

      {buka ? (
        <div id="daftar-gunung" className="mt-2 border-t border-garis px-2 pb-2 pt-4">
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-batu" />
            <input
              autoFocus
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder="Cari nama, kode, atau wilayah…"
              className="w-full rounded-[12px] border border-garis bg-white py-2.5 pl-9 pr-3 text-[14px] text-tinta outline-none focus:border-hijau"
            />
          </div>

          <div className="mt-2 flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => setPrioritas((v) => !v)}
              className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-[12px] font-semibold transition ${prioritas ? "border-hijau bg-hijau-muda text-hijau-tua" : "border-garis bg-white text-batu hover:bg-pasir"}`}
            >
              <Star className="h-3.5 w-3.5" />Prioritas II+ ({prioritasCount})
            </button>
            <span className="text-[12px] text-batu">{daftar.length} hasil</span>
          </div>

          <ul className="mt-3 max-h-[300px] space-y-1.5 overflow-auto pr-1">
            {!loading && daftar.length === 0 ? <li className="px-3 py-6 text-center text-[13px] text-batu">Tidak ada gunung yang cocok.</li> : null}
            {daftar.map((v) => {
              const code = v.code || v.kode || "";
              const level = Number(v.level ?? v.levelNumeric ?? v.level_numerik ?? 0) || null;
              const aktif = code === value;
              return (
                <li key={code}>
                  <button
                    type="button"
                    onClick={() => { onChange(code); setBuka(false); setQ(""); }}
                    className={`flex w-full items-center justify-between gap-3 rounded-[12px] border px-3 py-2.5 text-left transition ${aktif ? "border-hijau bg-hijau-muda" : "border-transparent bg-white hover:border-garis hover:bg-pasir"}`}
                  >
                    <div className="min-w-0">
                      <div className="truncate text-[14px] font-semibold text-tinta">{v.name || v.nama || code}</div>
                      <div className="mt-0.5 truncate text-[11px] text-batu">{code}{[v.kabupaten, v.province || v.provinsi].filter(Boolean).length ? ` · ${[v.kabupaten, v.province || v.provinsi].filter(Boolean).join(", ")}` : ""}</div>
                    </div>
                    <LevelPill level={level} text={v.statusText || v.status_teks || v.status || undefined} />
                  </button>
                </li>
              );
            })}
          </ul>
        </div>
      ) : null}
    </section>
  );
}
