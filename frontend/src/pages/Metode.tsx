import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { api } from "../lib/api";
import { formatWib } from "../lib/format";
import { PageHeader, LabelTurunan } from "../components/ui";

const REPO = "https://github.com/Dani461-dev/Magma-ESDM/blob/main/docs/EVALUATION.md";

const UJI = [
  { apa: "Pembaca angka gempa di laporan VAR", hasil: "100 dari 100 kalimat uji terbaca benar di semua kolom", catatan: "Kalimat VAR mengikuti template, jadi angka ini berarti cocok dengan template sekarang. 30 label acak ditinjau manusia: 30 setuju." },
  { apa: "Pembaca jarak dan larangan di teks rekomendasi", hasil: "32 dari 32 jarak terbaca benar pada 24 teks uji; 87 dari 87 sasaran", catatan: "Set uji didominasi pola “radius X km”. Pola sektor per sungai (Merapi) belum ada di set uji." },
  { apa: "Pencarian kasus serupa", hasil: "BM25 dan e5 setara pada 15 pertanyaan (presisi@3 0,69 vs 0,76, selang keduanya tumpang tindih)", catatan: "Relevansi dinilai dua penilai manusia, kesepakatan kappa 0,76." },
  { apa: "Kategori tindakan di kajian gerakan tanah", hasil: "108 dari 134 kategori yang diberikan benar; 108 dari 120 label tertangkap", catatan: "Kategori hanya pengelompokan untuk pencarian. Teks kajian selalu ditampilkan utuh." },
  { apa: "Titik desa Garut", hasil: "255 dari 442 desa punya titik", catatan: "187 desa belum punya titik dan ditandai “belum tersedia”, tidak ditebak." },
];

const TIDAK = [
  "Memprediksi letusan, longsor, atau gempa",
  "Memberi skor risiko atau peringkat bahaya",
  "Chatbot yang menjawab pertanyaan keselamatan",
  "Meringkas atau menulis ulang rekomendasi dengan AI",
  "Memodelkan ulang data potensi atau kerentanan",
  "Mengirim peringatan. Peringatan resmi tetap dari PVMBG dan BPBD",
];

export function Metode() {
  const q = useQuery({ queryKey: ["kesesuaian"], queryFn: api.kesesuaian });
  const d = (q.data as any)?.data || {};
  const rows = d.hasil || d.items || d.rows || [];
  const cocok = d.cocok ?? d.matched ?? rows.filter((r: any) => r.cocok || r.match).length;
  const total = d.total ?? rows.length;

  return (
    <div className="space-y-10">
      <PageHeader eyebrow="Cara kerja" title="Metode & evaluasi" description="Dari mana data Lensa berasal, apa yang kami ubah, dan seberapa sering hasilnya benar." />

      <section>
        <h2 className="font-display text-2xl font-bold text-hutan">Alurnya</h2>
        <ol className="mt-4 grid gap-3 md:grid-cols-3">
          {[
            ["MAGMA Indonesia (PVMBG)", "Status, laporan VAR, rekomendasi, kajian, dan peta zona diambil lewat API resmi dan disimpan sementara."],
            ["Lensa MAGMA", "Menyusun ulang tampilannya: membandingkan versi, mencocokkan titik ke zona, mencari kajian. Teks resmi tidak diubah."],
            ["Desa, BPBD, pengembang", "Membaca, mencetak, atau menarik feed. Setiap tampilan menyebut sumber dan waktu terbit."],
          ].map(([t, s], i) => (
            <li key={t} className="rounded-2xl border border-garis bg-kertas p-5">
              <div className="font-display text-3xl font-bold text-pakis">{i + 1}</div>
              <div className="mt-1 font-semibold text-hutan">{t}</div>
              <p className="mt-1 text-sm text-batu">{s}</p>
            </li>
          ))}
        </ol>
      </section>

      <section className="grid gap-4 md:grid-cols-[1fr_2fr]">
        <div className="rounded-2xl bg-hutan p-6 text-krem">
          <div className="text-sm text-krem/80">Kesesuaian status dengan MAGMA</div>
          <div className="mt-2 font-display text-5xl font-bold">{q.isLoading ? "…" : q.isError || !total ? "—" : `${cocok}/${total}`}</div>
          <div className="mt-1 text-sm">{q.isError || (!q.isLoading && !total) ? "Uji belum bisa dijalankan sekarang" : "gunung api statusnya sama persis"}</div>
          {(d.waktu || d.checked_at) && <div className="mt-3 text-xs text-krem/70">Diuji {formatWib(d.waktu || d.checked_at)}</div>}
        </div>
        <div className="rounded-2xl border border-garis bg-kertas p-6 text-sm text-batu">
          <p>Setiap kali dijalankan, uji ini mengambil status langsung dari MAGMA lalu membandingkannya dengan status yang tampil di Lensa, gunung per gunung. Target kami selalu semua cocok.</p>
          <p className="mt-2">Kalau status yang tersimpan lebih tua dari 15 menit atau tidak bisa diverifikasi, Lensa menyembunyikan status dan menampilkan “Status tidak dapat diverifikasi”.</p>
          <Link to="/app/admin/kesesuaian" className="mt-3 inline-block font-semibold text-tautan underline">Lihat rincian per gunung</Link>
        </div>
      </section>

      <section>
        <div className="flex flex-wrap items-center gap-3">
          <h2 className="font-display text-2xl font-bold text-hutan">Seberapa sering hasilnya benar</h2>
          <LabelTurunan />
        </div>
        <div className="mt-4 divide-y divide-garis rounded-2xl border border-garis bg-kertas">
          {UJI.map((u) => (
            <div key={u.apa} className="grid gap-2 p-5 md:grid-cols-[1fr_1.3fr_1.5fr]">
              <div className="font-semibold text-hutan">{u.apa}</div>
              <div className="text-hutan">{u.hasil}</div>
              <div className="text-sm text-batu">{u.catatan}</div>
            </div>
          ))}
        </div>
        <p className="mt-2 text-sm text-batu">Angka dari uji akhir yang dibekukan dan dijalankan sekali. Rincian, selang kepercayaan, dan batasannya ada di <a className="text-tautan underline" href={REPO} target="_blank" rel="noreferrer">docs/EVALUATION.md</a>.</p>
      </section>

      <section className="rounded-2xl bg-krem p-6">
        <h2 className="font-display text-2xl font-bold text-hutan">Yang sengaja tidak kami lakukan</h2>
        <ul className="mt-3 grid gap-2 md:grid-cols-2">
          {TIDAK.map((t) => <li key={t} className="flex gap-2 text-hutan"><span aria-hidden className="text-pakis">✕</span>{t}</li>)}
        </ul>
      </section>
    </div>
  );
}
