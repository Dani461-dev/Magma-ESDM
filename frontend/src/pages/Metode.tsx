import { useQuery } from "@tanstack/react-query";
import { ArrowRight } from "lucide-react";
import { Link } from "react-router-dom";
import { api } from "../lib/api";
import { formatWib } from "../lib/format";
import { PageHeader, LabelTurunan } from "../components/ui";
import { KreditFoto } from "../components/FotoGunung";

const REPO = "https://github.com/Dani461-dev/Magma-ESDM/blob/main/docs/EVALUATION.md";

const UJI = [
  { apa: "Pembaca angka gempa di laporan VAR", hasil: "100 dari 100 kalimat uji terbaca benar di semua kolom", catatan: "Kalimat VAR mengikuti template, jadi angka ini berarti cocok dengan template sekarang. 30 label acak ditinjau manusia: 30 setuju." },
  { apa: "Pembaca jarak dan larangan di teks rekomendasi", hasil: "32 dari 32 jarak terbaca benar pada 24 teks uji; 87 dari 87 sasaran", catatan: "Set uji didominasi pola “radius X km”. Pola sektor per sungai (Merapi) belum ada di set uji." },
  { apa: "Pencarian kasus serupa", hasil: "Uji tim data: BM25 dan e5 setara pada 15 pertanyaan (presisi@3 0,69 vs 0,76, selang keduanya tumpang tindih)", catatan: "Relevansi dinilai dua penilai manusia (kesepakatan kappa 0,76), jadi e5 tidak bisa disebut lebih akurat. Aplikasi memakai e5 untuk 115 kajian yang punya uraian kejadian: vektornya dihitung sekali oleh tim data, jadi server tidak memuat model. Kajian lain memakai pencocokan kata. Hasil dari kabupaten/kota yang sama tidak ditampilkan." },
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
    <div className="space-y-6">
      <PageHeader eyebrow="Cara kerja" title="Metode & Evaluasi." description="Dari mana data Lensa berasal, apa yang kami ubah, dan seberapa sering hasilnya benar." />

      <section className="panel">
        <span className="eyebrow">Alur data</span>
        <h2 className="judul-panel mt-2">Dari MAGMA Sampai ke Desa.</h2>
        <ol className="mt-6 grid gap-4 md:grid-cols-3">
          {[
            ["MAGMA Indonesia (PVMBG)", "Status, laporan VAR, rekomendasi, kajian, dan peta zona diambil lewat API resmi dan disimpan sementara."],
            ["Lensa MAGMA", "Menyusun ulang tampilannya: membandingkan versi, mencocokkan titik ke zona, mencari kajian. Teks resmi tidak diubah."],
            ["Desa, BPBD, pengembang", "Membaca, mencetak, atau menarik feed. Setiap tampilan menyebut sumber dan waktu terbit."],
          ].map(([t, s], i) => (
            <li key={t} className="kartu p-6">
              <div className="flex h-11 w-11 items-center justify-center rounded-full bg-hijau-muda text-[18px] font-extrabold text-hijau-tua">{i + 1}</div>
              <div className="mt-4 text-[17px] font-bold text-tinta">{t}</div>
              <p className="mt-1 text-[15px] leading-[24px] text-tinta-2">{s}</p>
            </li>
          ))}
        </ol>
      </section>

      <section className="panel grid gap-6 md:grid-cols-[minmax(0,320px)_1fr] md:items-center">
        <div className="kartu p-6">
          <div className="text-[14px] font-medium text-tinta-2">Kesesuaian status dengan MAGMA</div>
          <div className="mt-2 text-[56px] font-extrabold leading-none tracking-[-0.02em] text-hijau-tua">{q.isLoading ? "…" : q.isError || !total ? "Belum ada" : `${cocok}/${total}`}</div>
          <div className="mt-2 text-[15px] text-tinta">{q.isLoading ? "Menjalankan uji…" : q.isError || !total ? "Uji belum bisa dijalankan sekarang" : "gunung api statusnya sama persis"}</div>
          {(d.waktu || d.checked_at) && <div className="mt-3 text-[13px] text-tinta-2">Diuji {formatWib(d.waktu || d.checked_at)}</div>}
        </div>
        <div className="text-[16px] leading-[26px] text-tinta-2">
          <span className="eyebrow">Uji langsung</span>
          <h2 className="judul-panel mt-2">Status Selalu Dicocokkan.</h2>
          <p className="mt-3">Setiap kali dijalankan, uji ini mengambil status langsung dari MAGMA lalu membandingkannya dengan status yang tampil di Lensa, gunung per gunung. Target kami selalu semua cocok.</p>
          <p className="mt-2">Kalau status yang tersimpan lebih tua dari 15 menit atau tidak bisa diverifikasi, Lensa menyembunyikan status dan menampilkan “Status tidak dapat diverifikasi”.</p>
          <Link to="/app/sistem/kesesuaian" className="btn-kedua mt-5 !pr-2">Lihat Rincian per Gunung <span className="btn-panah !h-9 !w-9"><ArrowRight className="h-4 w-4" /></span></Link>
        </div>
      </section>

      <section className="panel">
        <span className="eyebrow">Evaluasi</span>
        <div className="mt-2 flex flex-wrap items-center gap-3">
          <h2 className="judul-panel">Seberapa Sering Hasilnya Benar.</h2>
          <LabelTurunan />
        </div>
        <div className="mt-6 grid gap-4 md:grid-cols-2">
          {UJI.map((u) => (
            <div key={u.apa} className="kartu p-6">
              <div className="text-[13px] font-semibold text-hijau">{u.apa}</div>
              <div className="mt-2 text-[18px] font-bold leading-[26px] text-tinta">{u.hasil}</div>
              <p className="mt-2 text-[14px] leading-[22px] text-tinta-2">{u.catatan}</p>
            </div>
          ))}
        </div>
        <p className="mt-4 text-[14px] text-tinta-2">Angka dari uji akhir yang dibekukan dan dijalankan sekali. Rincian, selang kepercayaan, dan batasannya ada di <a className="font-semibold text-hijau-tua underline" href={REPO} target="_blank" rel="noreferrer">docs/EVALUATION.md</a>.</p>
      </section>

      <section className="panel" id="kredit-foto">
        <span className="eyebrow">Kredit foto</span>
        <h2 className="judul-panel mt-2">Dari Mana Foto Gunungnya.</h2>
        <p className="mt-3 max-w-[72ch] text-[15px] leading-[24px] text-tinta-2">
          Foto pengamatan di halaman gunung dan laporan berasal dari laporan aktivitas PVMBG (MAGMA Indonesia), diambil lewat server Lensa dan ditampilkan apa adanya beserta tanggal laporannya.
          Foto pada kartu dan kepala halaman adalah foto ilustrasi berlisensi bebas dari Wikimedia Commons, bukan kondisi terkini. Klik nama pembuat untuk berkas aslinya.
        </p>
        <div className="mt-5"><KreditFoto /></div>
      </section>

      <section className="panel">
        <span className="eyebrow">Batasan</span>
        <h2 className="judul-panel mt-2">Yang Sengaja Tidak Kami Lakukan.</h2>
        <ul className="mt-5 grid gap-3 md:grid-cols-2">
          {TIDAK.map((t) => <li key={t} className="chip-poin !justify-start !rounded-[16px] !text-left"><span aria-hidden className="ikon !bg-[#FDECEA] !text-[#B42318]">✕</span>{t}</li>)}
        </ul>
      </section>
    </div>
  );
}
