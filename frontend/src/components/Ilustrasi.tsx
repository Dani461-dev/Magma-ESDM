import { useState, type ReactNode } from "react";

/**
 * Ilustrasi dari frontend/public/ilustrasi/. Kalau file belum ada atau gagal dimuat,
 * komponen menampilkan `cadangan` (ilustrasi SVG buatan kode), jadi tata letak tidak pecah.
 */
export const ILUSTRASI = {
  heroLensa: "./ilustrasi/hero-lensa.png",
  lanskap: ["./ilustrasi/lanskap-1.png", "./ilustrasi/lanskap-2.png", "./ilustrasi/lanskap-3.png", "./ilustrasi/lanskap-4.png", "./ilustrasi/lanskap-5.png"],
  desa: "./ilustrasi/desa.png",
  ikonLacak: "./ilustrasi/ikon-lacak.png",
  ikonTitik: "./ilustrasi/ikon-titik.png",
  ikonKajian: "./ilustrasi/ikon-kajian.png",
  ikonCetak: "./ilustrasi/ikon-cetak.png",
};

export function lanskapUntuk(kode: string) {
  let h = 0;
  for (const c of kode) h = (h * 31 + c.charCodeAt(0)) | 0;
  return ILUSTRASI.lanskap[Math.abs(h) % ILUSTRASI.lanskap.length];
}

export function Ilustrasi({ src, alt = "", className, cadangan }: { src: string; alt?: string; className?: string; cadangan: ReactNode }) {
  const [gagal, setGagal] = useState(false);
  if (gagal) return <>{cadangan}</>;
  return <img src={src} alt={alt} className={className} loading="lazy" decoding="async" onError={() => setGagal(true)} />;
}

const PUNCAK = [
  "M0 150 L60 90 L95 110 L150 22 L205 110 L240 90 L300 150 Z",
  "M0 150 L70 80 L110 60 L190 58 L230 80 L300 150 Z",
  "M0 150 L50 110 L110 50 L140 70 L170 40 L230 100 L300 150 Z",
  "M0 150 L90 70 L150 46 L210 70 L300 150 Z",
];

/** Lanskap gunung SVG: cadangan selama file ilustrasi belum tersedia. */
export function LanskapSvg({ seed, kontur = true }: { seed: string; kontur?: boolean }) {
  let h = 0;
  for (const c of seed) h = (h * 31 + c.charCodeAt(0)) | 0;
  h = Math.abs(h);
  const langit = ["#DDEFE4", "#E6F1F4", "#EEF0DD", "#E4F3EA"][h % 4];
  return (
    <svg viewBox="0 0 300 225" className="h-full w-full" aria-hidden="true" preserveAspectRatio="xMidYMid slice">
      <rect width="300" height="225" fill={langit} />
      <circle cx={60 + (h % 180)} cy="46" r="16" fill="#FFFFFF" opacity=".8" />
      <g transform="translate(0 40)"><path d={PUNCAK[h % PUNCAK.length]} fill="#5E9C78" /></g>
      {kontur ? <g fill="none" stroke="#13573A" strokeOpacity=".25" strokeWidth="1.2"><path d="M40 170 C100 150 200 150 260 170" /><path d="M70 150 C120 135 180 135 230 150" /></g> : null}
      <path d="M0 192 C60 172 120 187 180 177 S270 172 300 182 L300 225 L0 225 Z" fill="#3F7F5C" />
      <path d="M0 210 C80 198 160 206 300 198 L300 225 L0 225 Z" fill="#2F6A4B" />
      <path d="M120 225 C140 205 150 200 175 190" stroke="#9CC8DE" strokeWidth="5" fill="none" opacity=".8" />
    </svg>
  );
}
