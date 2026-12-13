import { useState, type ReactNode } from "react";
import { useQuery } from "@tanstack/react-query";
import { Camera } from "lucide-react";
import { api, API_BASE } from "../lib/api";
import { FOTO_GUNUNG, fotoGunung } from "../lib/fotoGunung";
import { cn, formatDate } from "../lib/format";
import { Ilustrasi, LanskapSvg, lanskapUntuk } from "./Ilustrasi";

/**
 * Foto lanskap berlisensi bebas (Wikimedia Commons) untuk kartu dan kepala halaman.
 * Gunung tanpa foto memakai ilustrasi. Kredit pembuat dan lisensi selalu terlihat.
 */
export function FotoLanskap({ kode, className, kredit = "atas" }: { kode: string; className?: string; kredit?: "atas" | "bawah" | "tidak" }) {
  const f = fotoGunung(kode);
  const [gagal, setGagal] = useState(false);
  if (!f || gagal) {
    return <Ilustrasi src={lanskapUntuk(kode)} className={cn("h-full w-full object-cover", className)} cadangan={<LanskapSvg seed={kode} />} />;
  }
  const teksKredit = `Foto: ${f.pembuat} · ${f.lisensi}`;
  return (
    <>
      <img src={f.src} alt="" title={`${teksKredit}. Foto ilustrasi, bukan kondisi terkini.`} className={cn("h-full w-full object-cover", className)} style={f.posisi ? { objectPosition: f.posisi } : undefined} loading="lazy" decoding="async" onError={() => setGagal(true)} />
      {kredit !== "tidak" ? (
        // Teks, bukan tautan: foto sering berada di dalam kartu yang sudah berupa tautan.
        // Tautan ke berkas sumber dan lisensi ada di halaman Cara Kerja (KreditFoto).
        <span
          className={cn(
            "pointer-events-none absolute right-1.5 max-w-[calc(100%-12px)] truncate rounded-full bg-black/45 px-2 py-0.5 text-[10px] leading-4 text-white/90 backdrop-blur-sm",
            kredit === "atas" ? "top-1.5" : "bottom-1.5",
          )}
        >
          {teksKredit}
        </span>
      ) : null}
    </>
  );
}

/**
 * Foto pengamatan visual terbaru dari laporan VAR PVMBG, lewat proxy Lensa.
 * Tidak tampil bila laporan terakhir tidak memuat foto.
 */
export function FotoPengamatan({ kode, className, judul }: { kode: string; className?: string; judul?: ReactNode }) {
  const info = useQuery({ queryKey: ["foto-pengamatan", kode], queryFn: () => api.fotoPengamatanInfo(kode), retry: false, staleTime: 600_000, enabled: Boolean(kode) });
  const [gagal, setGagal] = useState(false);
  const d: any = (info.data as any)?.data;
  if (info.isLoading) return <div className={cn("animate-pulse rounded-[20px] bg-hijau-muda", className)} style={{ aspectRatio: "16 / 9" }} aria-label="Memuat foto pengamatan" />;
  if (!d?.gambar || gagal) return null;
  return (
    <figure className={cn("overflow-hidden rounded-[20px] border border-garis bg-kertas", className)}>
      {judul ? <div className="px-4 pt-3 text-[13px] font-semibold text-tinta">{judul}</div> : null}
      <img src={`${API_BASE}${d.gambar}`} alt={`Foto pengamatan visual ${d.nama || kode} dari laporan PVMBG`} className="mt-2 block w-full bg-[#0F172A] object-contain" style={{ aspectRatio: "16 / 9" }} loading="lazy" onError={() => setGagal(true)} />
      <figcaption className="flex items-start gap-2 px-4 py-3 text-[12px] leading-5 text-batu">
        <Camera className="mt-0.5 h-3.5 w-3.5 shrink-0 text-hijau" />
        <span>Foto pengamatan PVMBG dari laporan {d.waktu_laporan ? formatDate(d.waktu_laporan) : "terakhir"}{d.noticenumber ? ` (nomor ${d.noticenumber})` : ""}. Sumber: MAGMA Indonesia, PVMBG. Kondisi bisa sudah berubah; cek MAGMA untuk laporan terbaru.</span>
      </figcaption>
    </figure>
  );
}

/** Daftar atribusi semua foto lanskap, dengan tautan ke berkas sumber dan lisensinya. */
export function KreditFoto() {
  return (
    <ul className="grid gap-x-6 gap-y-1.5 text-[13px] leading-5 text-tinta-2 sm:grid-cols-2">
      {Object.entries(FOTO_GUNUNG).map(([kode, f]) => (
        <li key={kode}>
          <span className="font-semibold text-tinta">{kode}</span>{" · "}
          <a className="underline underline-offset-2 hover:text-hijau-tua" href={f.sumber} target="_blank" rel="noreferrer">{f.pembuat}</a>{" · "}
          {f.lisensiUrl ? <a className="underline underline-offset-2 hover:text-hijau-tua" href={f.lisensiUrl} target="_blank" rel="noreferrer">{f.lisensi}</a> : f.lisensi}
        </li>
      ))}
    </ul>
  );
}

/** URL foto pengamatan lewat proxy Lensa (untuk popup peta). */
export function urlFotoPengamatan(kode: string): string {
  return `${API_BASE}/api/foto-pengamatan/${encodeURIComponent(kode)}`;
}
