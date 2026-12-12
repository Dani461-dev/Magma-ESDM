import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { ArrowRight, ShieldCheck, MapPinned, GitCompareArrows, FileText, Radio, AlertTriangle, Mountain } from "lucide-react";
import { api } from "../lib/api";
import { BrandMark, BrandWordmark } from "../components/Brand";
import { levelColor, levelName } from "../lib/format";

export function Landing() {
  const status = useQuery({ queryKey: ["volcano-status"], queryFn: api.volcanoStatus, staleTime: 60_000 });
  const payload: any = (status.data as any)?.data ?? {};
  const summary: any[] = payload.summary ?? payload.ringkasan ?? [];
  const volcanoes: any[] = payload.volcanoes ?? payload.gunung ?? [];
  const counts = [4, 3, 2, 1].map((lvl) => ({ level: lvl, count: summary.find((s: any) => Number(s.level) === lvl)?.jumlah ?? volcanoes.filter((v: any) => Number(v.level ?? v.level_numerik) === lvl).length }));

  return (
    <div className="min-h-screen bg-[#FAFAF8] text-[#1F1A17]">
      <header className="sticky top-0 z-30 border-b border-[#EAE7E5]/80 bg-white/90 backdrop-blur">
        <div className="mx-auto flex max-w-[1280px] items-center justify-between px-5 py-3 sm:px-8">
          <a href="#/" className="flex items-center gap-3"><BrandMark /><BrandWordmark /></a>
          <nav className="hidden items-center gap-7 text-sm font-semibold text-[#5C5551] md:flex">
            <a className="hover:text-[#D83A2F]" href="#fitur">Fitur</a>
            <a className="hover:text-[#D83A2F]" href="#alur">Cara Kerja</a>
            <a className="hover:text-[#D83A2F]" href="#bukti">Bukti Kasus</a>
            <a className="hover:text-[#D83A2F]" href="#status">Status</a>
          </nav>
          <Link to="/app" className="inline-flex items-center gap-2 rounded-xl bg-[#D83A2F] px-4 py-2.5 text-sm font-semibold text-white shadow-[0_8px_20px_rgba(216,58,47,.22)] hover:bg-[#B92E25]">
            Buka Dashboard <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      </header>

      <section className="relative overflow-hidden border-b border-[#F0DEDB] bg-[radial-gradient(900px_420px_at_75%_10%,rgba(216,58,47,.12),transparent_60%),linear-gradient(180deg,#FFFFFF_0%,#FFF9F8_100%)]">
        <div className="mx-auto grid max-w-[1280px] gap-10 px-5 py-16 sm:px-8 lg:grid-cols-2 lg:items-center lg:py-24">
          <div>
            <span className="inline-flex items-center gap-2 rounded-full border border-[#F2D7D4] bg-[#FDEBE9] px-3 py-1 text-[11px] font-bold tracking-[.14em] text-[#D83A2F]">
              <span className="h-1.5 w-1.5 rounded-full bg-[#D83A2F]" /> LENSA MAGMA · HACKATHON 2026
            </span>
            <h1 className="mt-6 text-4xl font-extrabold leading-[1.08] tracking-[-.035em] text-[#1F1A17] sm:text-6xl">
              Rekomendasi<br />sebagai <span className="text-[#D83A2F]">data.</span>
            </h1>
            <p className="mt-5 max-w-xl text-base leading-8 text-[#5C5551]">
              Lensa MAGMA mengubah rekomendasi resmi PVMBG dari teks panjang menjadi data yang
              <span className="font-semibold text-[#1F1A17]"> dilacak perubahannya</span>, <span className="font-semibold text-[#1F1A17]">dicari berdasarkan lokasi</span>, dan <span className="font-semibold text-[#1F1A17]">dibaca sistem lain</span> — tanpa mengubah isi resminya.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-3">
              <Link to="/app" className="inline-flex items-center gap-2 rounded-xl bg-[#D83A2F] px-5 py-3 text-sm font-semibold text-white shadow-[0_8px_20px_rgba(216,58,47,.22)] hover:bg-[#B92E25]">
                Buka Dashboard <ArrowRight className="h-4 w-4" />
              </Link>
              <Link to="/app/peta" className="inline-flex items-center gap-2 rounded-xl border border-[#E2CDCA] bg-white px-5 py-3 text-sm font-semibold text-[#1F1A17] hover:bg-[#FFF7F6]">
                <MapPinned className="h-4 w-4 text-[#D83A2F]" /> Cek Lokasi Saya
              </Link>
            </div>
            <div className="mt-8 flex flex-wrap items-center gap-x-5 gap-y-2 text-xs text-[#6B6560]">
              <span className="inline-flex items-center gap-1.5"><ShieldCheck className="h-4 w-4 text-[#D83A2F]" />Sumber: MAGMA Indonesia, PVMBG</span>
              <span>Verbatim, bukan kanal peringatan resmi</span>
            </div>
          </div>

          <div className="relative">
            <div className="rounded-3xl border border-[#ECDDD9] bg-white p-5 shadow-[0_20px_60px_rgba(31,26,23,.08)]">
              <div className="flex items-center justify-between">
                <div>
                  <div className="text-[11px] font-bold tracking-[.14em] text-[#D83A2F]">STATUS LIVE</div>
                  <div className="mt-1 text-lg font-bold text-[#1F1A17]">Gunung Api Indonesia</div>
                </div>
                <span className="rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-[11px] font-bold text-emerald-700">● DATA RESMI</span>
              </div>
              <div className="mt-5 grid grid-cols-4 gap-3">
                {counts.map((c) => (
                  <div key={c.level} className="rounded-2xl border border-[#EFECEA] bg-[#FCFCFA] p-4 text-center">
                    <div className="mx-auto mb-2 h-2.5 w-2.5 rounded-full" style={{ background: levelColor(c.level) }} />
                    <div className="text-2xl font-extrabold text-[#1F1A17]">{status.isLoading ? "…" : c.count}</div>
                    <div className="mt-1 text-[11px] font-semibold text-[#6B6560]">{levelName(c.level)}</div>
                  </div>
                ))}
              </div>
              <div className="mt-4 rounded-2xl border border-[#F0DEDB] bg-[#FFF9F8] p-4">
                <div className="flex items-center gap-2 text-xs font-bold text-[#D83A2F]"><GitCompareArrows className="h-4 w-4" /> Contoh: Jejak Perubahan Rekomendasi</div>
                <div className="mt-3 space-y-2 text-xs">
                  <div className="rounded-lg bg-white px-3 py-2 text-[#6B6560]"><span className="mr-2 font-mono text-red-600">−</span>Radius bahaya 3 km dari puncak.</div>
                  <div className="rounded-lg bg-[#F0FAF5] px-3 py-2 text-[#166534]"><span className="mr-2 font-mono">+</span>Radius bahaya 5 km ke sektor tenggara-barat daya.</div>
                </div>
                <div className="mt-2 text-[10px] text-[#8A8480]">*Ilustrasi tampilan diff. Data asli verbatim dari MAGMA PVMBG.</div>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section id="status" className="border-b border-[#EAE7E5] bg-white">
        <div className="mx-auto grid max-w-[1280px] grid-cols-2 gap-6 px-5 py-8 sm:px-8 md:grid-cols-4">
          {[{v: volcanoes.length || "69+", l:"Gunung api terpantau"}, {v:"Verbatim", l:"Rekomendasi apa adanya"}, {v:"Diff", l:"Jejak perubahan terlacak"}, {v:"Lokal", l:"Cek titik & lembar desa"}].map((s)=> (
            <div key={s.l}><div className="text-2xl font-extrabold text-[#D83A2F]">{s.v}</div><div className="mt-1 text-sm text-[#6B6560]">{s.l}</div></div>
          ))}
        </div>
      </section>

      <section id="fitur" className="mx-auto max-w-[1280px] px-5 py-20 sm:px-8">
        <div className="max-w-2xl">
          <span className="text-[11px] font-bold tracking-[.16em] text-[#D83A2F]">FITUR INTI</span>
          <h2 className="mt-3 text-3xl font-extrabold tracking-tight text-[#1F1A17]">Dari teks panjang jadi keputusan yang jelas.</h2>
          <p className="mt-3 leading-7 text-[#6B6560]">Semua status dan rekomendasi tetap verbatim dari PVMBG. Lensa menambah cara baca, lacak, dan cari.</p>
        </div>
        <div className="mt-10 grid gap-5 md:grid-cols-2 xl:grid-cols-4">
          {[
            { icon: GitCompareArrows, t: "Jejak Rekomendasi", d: "Bandingkan versi rekomendasi dari waktu ke waktu. Lihat apa yang ditambah/dihapus." },
            { icon: MapPinned, t: "Peta & Cek Titik", d: "Cek posisi terhadap zona resmi/KRB. Hasil menampilkan rujukan sumber resmi." },
            { icon: FileText, t: "Kajian Sekitar", d: "Temukan kajian dan kasus mirip di sekitar lokasi/desa yang dipilih." },
            { icon: FileText, t: "Lembar Desa", d: "Ringkasan siap cetak untuk perangkat desa: status, rekomendasi verbatim, sumber, waktu." },
          ].map((f) => (
            <div key={f.t} className="rounded-2xl border border-[#EAE7E5] bg-white p-6 shadow-[0_1px_2px_rgba(31,26,23,.04)] hover:border-[#E6D6D3] hover:shadow-[0_8px_24px_rgba(31,26,23,.06)] transition">
              <div className="grid h-11 w-11 place-items-center rounded-xl bg-[#FDEBE9] text-[#D83A2F]"><f.icon className="h-5 w-5" /></div>
              <h3 className="mt-4 text-base font-bold text-[#1F1A17]">{f.t}</h3>
              <p className="mt-2 text-sm leading-6 text-[#6B6560]">{f.d}</p>
            </div>
          ))}
        </div>
      </section>

      <section id="alur" className="border-y border-[#EAE7E5] bg-white">
        <div className="mx-auto max-w-[1280px] px-5 py-20 sm:px-8">
          <span className="text-[11px] font-bold tracking-[.16em] text-[#D83A2F]">CARA KERJA</span>
          <h2 className="mt-3 text-3xl font-extrabold tracking-tight text-[#1F1A17]">Rantai dampak ke ketangguhan masyarakat</h2>
          <div className="mt-10 grid gap-5 lg:grid-cols-3">
            {[
              { a:"BPBD / Pemda", b:"Keputusan relokasi ke lahan yang sudah dikaji", icon: ShieldCheck },
              { a:"Pengelola wisata", b:"SOP memuat larangan PVMBG terbaru", icon: Mountain },
              { a:"Perangkat desa / Destana", b:"Lembar Desa dibacakan & ditempel", icon: Radio },
            ].map((x) => (
              <div key={x.a} className="rounded-2xl border border-[#EAE7E5] bg-[#FCFCFA] p-6">
                <div className="flex items-center gap-3"><div className="grid h-10 w-10 place-items-center rounded-xl bg-[#D83A2F] text-white"><x.icon className="h-5 w-5" /></div><div className="font-bold text-[#1F1A17]">{x.a}</div></div>
                <div className="mt-4 flex items-center gap-2 text-sm text-[#6B6560]"><ArrowRight className="h-4 w-4 text-[#D83A2F]" />{x.b}</div>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section id="bukti" className="mx-auto max-w-[1280px] px-5 py-20 sm:px-8">
        <span className="text-[11px] font-bold tracking-[.16em] text-[#D83A2F]">BUKTI KASUS</span>
        <h2 className="mt-3 text-3xl font-extrabold tracking-tight text-[#1F1A17]">Kenapa jejak rekomendasi penting</h2>
        <div className="mt-10 grid gap-5 md:grid-cols-3">
          {[
            { t:"Marapi 2023", p:"Larangan 3 km tidak masuk SOP pendakian.", s:"Jejak Rekomendasi + Lembar Perubahan + feed.", bad:true },
            { t:"Raung 2015", p:"Rekomendasi 3 km vs rencana daerah 20 km.", s:"Angka resmi terkini + riwayat perubahan terbaca.", bad:true },
            { t:"Garut / Cianjur / Bandung Barat", p:"Pemda kehilangan jejak kajian gerakan tanah.", s:"Peta Kajian Sekitar + kasus mirip + Lembar Desa.", bad:false },
          ].map((c) => (
            <div key={c.t} className="rounded-2xl border border-[#EAE7E5] bg-white p-6">
              <div className="flex items-center gap-2 text-sm font-bold text-[#1F1A17]">{c.bad ? <AlertTriangle className="h-4 w-4 text-amber-600" /> : <MapPinned className="h-4 w-4 text-[#D83A2F]" />}{c.t}</div>
              <p className="mt-3 text-sm leading-6 text-[#6B6560]"><span className="font-semibold text-[#1F1A17]">Masalah:</span> {c.p}</p>
              <p className="mt-2 text-sm leading-6 text-[#6B6560]"><span className="font-semibold text-[#059669]">Lensa:</span> {c.s}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="border-t border-[#F0DEDB] bg-[linear-gradient(180deg,#FFF7F6_0%,#FFFFFF_100%)]">
        <div className="mx-auto flex max-w-[1280px] flex-col items-start justify-between gap-6 px-5 py-14 sm:px-8 md:flex-row md:items-center">
          <div>
            <h2 className="text-2xl font-extrabold tracking-tight text-[#1F1A17]">Baca data resmi. Lacak perubahannya.</h2>
            <p className="mt-2 text-sm text-[#6B6560]">Bukan kanal peringatan resmi PVMBG. Selalu rujuk magma.esdm.go.id.</p>
          </div>
          <Link to="/app" className="inline-flex items-center gap-2 rounded-xl bg-[#D83A2F] px-5 py-3 text-sm font-semibold text-white hover:bg-[#B92E25]">
            Masuk ke Dashboard <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      </section>

      <footer className="border-t border-[#EAE7E5] bg-white">
        <div className="mx-auto flex max-w-[1280px] flex-col justify-between gap-4 px-5 py-8 text-sm text-[#6B6560] sm:px-8 md:flex-row">
          <div className="space-y-2">
            <div className="flex items-center gap-3"><BrandMark className="h-9 w-9" /><span className="font-bold text-[#1F1A17]">LENSA MAGMA</span></div>
            <p className="max-w-xl text-xs leading-6"><span className="font-semibold text-[#D83A2F]">Sumber: MAGMA Indonesia, PVMBG.</span> Aplikasi ini bukan kanal peringatan resmi PVMBG. Selalu rujuk <a className="underline" href="https://magma.esdm.go.id" target="_blank" rel="noreferrer">magma.esdm.go.id</a>.</p>
          </div>
          <div className="text-xs leading-6">Informasi turunan Lensa (ekstraksi, diff, kategori) <br />bukan informasi resmi PVMBG.</div>
        </div>
      </footer>
    </div>
  );
}
