import { ExternalLink } from "lucide-react";
import { API_BASE } from "../lib/api";
import { PageHeader } from "../components/ui";

const ENDPOINTS = [
  { m: "GET", p: "/api/rekomendasi/{kode}/terkini.json", d: "Rekomendasi PVMBG yang berlaku untuk satu gunung (contoh kode: SMR), teks apa adanya beserta waktu terbit dan tautan sumber." },
  { m: "GET", p: "/api/rekomendasi/{kode}/sejak?tanggal=YYYY-MM-DD", d: "Cek SOP: rekomendasi yang berlaku pada tanggal SOP, jumlah perubahan sejak itu, tanggal perubahan terakhir, dan perbandingan kata dengan teks terkini. Bisa dipanggil sistem booking untuk mengecek SOP otomatis." },
  { m: "GET", p: "/api/rekomendasi/{kode}", d: "Semua versi rekomendasi satu gunung, untuk membandingkan apa yang berubah." },
  { m: "GET", p: "/feed/perubahan-rekomendasi.atom?kode={kode}", d: "Feed Atom: satu entri setiap kali teks rekomendasi berubah. Bisa dipasang di pembaca RSS atau sistem BPBD." },
  { m: "POST", p: "/api/cek-titik", d: "Kirim {\"lat\": …, \"lon\": …}. Balasan: atribut zona rekomendasi dan KRB resmi di titik itu. Koordinat tidak disimpan." },
  { m: "POST", p: "/api/zona-resmi", d: "Sama seperti cek-titik, untuk zona kerentanan gerakan tanah dan prakiraan bulan ini." },
  { m: "GET", p: "/api/cap/feed", d: "Daftar peringatan CAP (VONA dan VEN) dari MAGMA, apa adanya." },
];

function DokumentasiApi() {
  return (
    <section className="rounded-2xl border border-garis bg-kertas p-6">
      <h2 className="font-display text-2xl font-bold text-hutan">Feed & API</h2>
      <p className="mt-1 max-w-3xl text-sm text-batu">Tarik rekomendasi resmi ke SOP, grup, atau sistem Anda. Semua jawaban menyertakan sumber (MAGMA Indonesia, PVMBG) dan waktu terbit. Tampilkan atribusi itu bila Anda menayangkan ulang. Data ini bukan kanal peringatan.</p>
      <div className="mt-4 divide-y divide-garis">
        {ENDPOINTS.map((e) => (
          <div key={e.p} className="grid gap-1 py-3 md:grid-cols-[minmax(0,1.2fr)_minmax(0,1.5fr)] md:gap-4">
            <code className="break-all text-sm text-hutan"><span className="mr-2 rounded bg-krem px-1.5 py-0.5 text-xs font-bold">{e.m}</span>{e.p}</code>
            <p className="text-sm text-batu">{e.d}</p>
          </div>
        ))}
      </div>
      <div className="mt-4 flex flex-wrap gap-2">
        <a className="pill-btn kedua" href={`${API_BASE}/api/rekomendasi/SMR/terkini.json`} target="_blank" rel="noreferrer">Contoh JSON Semeru</a>
        <a className="pill-btn kedua" href={`${API_BASE}/feed/perubahan-rekomendasi.atom`} target="_blank" rel="noreferrer">Feed Atom semua gunung</a>
        <a className="pill-btn kedua" href={`${API_BASE}/docs`} target="_blank" rel="noreferrer">Dokumentasi OpenAPI</a>
      </div>
    </section>
  );
}
export function Cap() {
  return (
    <div className="space-y-5">
      <PageHeader
        eyebrow="Untuk pengembang"
        title="Feed dan API Lensa"
        description="Sistem lain (BPBD, pengelola wisata, aplikasi) bisa membaca rekomendasi PVMBG yang berlaku dan perubahannya lewat feed terbuka ini. Teks rekomendasi tampil apa adanya."
        actions={<a className="inline-flex items-center gap-2 rounded-xl border border-line bg-white px-4 py-2.5 text-sm font-semibold text-ink hover:bg-[#EFF3F8]" href="https://magma.esdm.go.id" target="_blank" rel="noreferrer"><ExternalLink className="h-4 w-4 text-primary" />Sumber MAGMA</a>}
      />
      <DokumentasiApi />
      <p className="max-w-[72ch] text-[15px] leading-6 text-tinta-2">
        Lensa bukan kanal peringatan. Peringatan resmi (termasuk peringatan abu untuk penerbangan) diterbitkan PVMBG lewat MAGMA Indonesia dan BPBD setempat.
      </p>
    </div>
  );
}
