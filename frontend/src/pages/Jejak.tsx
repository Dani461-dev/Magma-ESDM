import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link, useSearchParams } from "react-router-dom";
import { FileText, ArrowUpRight, ArrowRight, Printer, Rss } from "lucide-react";
import { api, API_BASE } from "../lib/api";
import { ZonaTitik } from "../components/ZonaTitik";
import { PemilihGunung } from "../components/PemilihGunung";
import { formatDate, formatWib } from "../lib/format";
import { DataMeta, DerivedNote, StaleBanner } from "../components/Compliance";
import { Empty, ErrorBox, Loading, PageHeader, LevelPill, Kutipan, LabelTurunan } from "../components/ui";

export function Jejak() {
  const [params, setParams] = useSearchParams();
  const status = useQuery({ queryKey: ["volcano-status"], queryFn: api.volcanoStatus });

  const [code, setCode] = useState(params.get("code") || "");

  const volcanoes: any[] = (status.data?.data as any)?.volcanoes ?? (status.data?.data as any)?.gunung ?? [];

  useEffect(() => {
    if (code || volcanoes.length === 0) return;
    const fromQuery = params.get("code");
    const byQuery = fromQuery ? volcanoes.find((v: any) => v.code === fromQuery) : null;
    const picked = byQuery || volcanoes.find((v: any) => Number(v.level ?? v.level_numerik ?? 0) >= 2) || volcanoes[0];
    if (picked?.code) {
      setCode(picked.code);
      setParams((p) => { const n = new URLSearchParams(p); n.set("code", picked.code); return n; }, { replace: true });
    }
  }, [code, volcanoes, params, setParams]);

  const jejak = useQuery({
    queryKey: ["jejak", code],
    queryFn: () => api.jejak(code),
    enabled: Boolean(code),
  });

  const selected = volcanoes.find((v: any) => v.code === code);
  const payload: any = (jejak.data as any)?.data ?? {};
  const versions: any[] = Array.isArray(payload.versions) ? payload.versions : [];
  const riwayat: any = payload.riwayat ?? {};
  const daftarVersi: any[] = Array.isArray(riwayat.versi) ? riwayat.versi : [];
  const ringkas: any = riwayat.ringkasan ?? {};
  // Kesimpulan satu kalimat: perubahan isi (jarak, arah, sungai, sasaran) yang paling baru.
  // Daftar versi diurutkan dari yang terbaru.
  const ubahIsi = daftarVersi.filter((v: any) => (v.perubahan?.ringkasan || []).length > 0);
  const terakhirUbah: any = ubahIsi[0];
  const sekarang: any = daftarVersi.find((v: any) => v.berlaku_sekarang);
  const gabung = (r: string[]) => r.join("; ");

  const onPickCode = (next: string) => {
    setCode(next);
    setParams((p) => { const n = new URLSearchParams(p); if (next) n.set("code", next); else n.delete("code"); return n; }, { replace: true });
  };

  return (
    <div className="space-y-5">
      <PageHeader
        eyebrow={`Apa yang berubah${selected ? ` / ${selected.name}` : ""}`}
        title={selected ? `Gunung ${selected.name}.` : "Apa yang Berubah?"}
        lensa={code || undefined}
        actions={selected ? <>
          <span className="rounded-full bg-kartu p-1 shadow-[var(--shadow-lembut)]"><LevelPill level={selected.level} text={selected.statusText} /></span>
          <a href="https://magma.esdm.go.id" target="_blank" rel="noreferrer" className="btn-kedua !pr-2">Lihat di MAGMA <span className="btn-panah !h-9 !w-9"><ArrowUpRight className="h-4 w-4" /></span></a>
        </> : null}
      />

      <PemilihGunung volcanoes={volcanoes} value={code} onChange={onPickCode} loading={status.isLoading} />

      {!code ? (
        <Empty>Pilih gunung api untuk melihat jejak rekomendasi.</Empty>
      ) : jejak.isLoading ? (
        <Loading label="Mengambil laporan dan menyusun riwayat…" />
      ) : jejak.isError ? (
        <ErrorBox error={jejak.error} />
      ) : jejak.data ? (
        <div className="space-y-4">
          {(jejak.data as any).meta ? <StaleBanner meta={(jejak.data as any).meta} /> : null}
          {(jejak.data as any).meta ? <DataMeta meta={(jejak.data as any).meta} /> : null}

          {versions[0] ? (
            <section className="panel">
              <span className="eyebrow">Rekomendasi yang berlaku</span>
              <h2 className="judul-panel mt-2">Yang Diminta PVMBG Saat Ini.</h2>
              <div className="mt-6 grid gap-5 lg:grid-cols-[minmax(0,1fr)_340px]">
                <Kutipan className="[&_blockquote]:!text-[15px] [&_blockquote]:!leading-[26px]" atribut={`Dikutip langsung dari laporan PVMBG, ${formatWib(versions[0].tanggal)} WIB${ringkas.berlaku_sejak ? ` · teks ini berlaku sejak ${formatDate(ringkas.berlaku_sejak)}` : ""}`}>
                  {versions[0].rekomendasi || "Rekomendasi tidak tersedia."}
                </Kutipan>
                <div className="kartu h-fit p-6">
                  <LabelTurunan />
                  <h3 className="mt-4 text-[18px] font-bold text-tinta">Ringkasan Isi</h3>
                  <IsiTerstruktur t={versions[0]?.terstruktur} />
                  <Link to={`/app/laporan/${code}/${versions[0].noticenumber}`} className="btn-semua mt-5">Baca Laporan Lengkap <ArrowRight className="h-4 w-4" /></Link>
                </div>
              </div>
            </section>
          ) : null}

          <section className="panel space-y-5">
            <div>
              <span className="eyebrow">Perubahan rekomendasi</span>
              <h2 className="judul-panel mt-2">Apa yang Berubah?</h2>
            </div>
            {daftarVersi.length === 0 ? (
              <p className="text-[16px] leading-[26px] text-tinta-2">Belum ada riwayat teks rekomendasi untuk gunung ini.</p>
            ) : (
              <div className="rounded-[20px] bg-embun p-6">
                {terakhirUbah ? (
                  <>
                    <div className="text-[14px] font-semibold text-tinta-2">
                      {terakhirUbah.berlaku_sekarang ? `Sejak ${formatDate(terakhirUbah.mulai_tanggal)}, rekomendasi berubah:` : `Perubahan isi terakhir, ${formatDate(terakhirUbah.mulai_tanggal)}:`}
                    </div>
                    <p className="mt-2 text-[26px] font-extrabold leading-9 text-tinta">{gabung(terakhirUbah.perubahan.ringkasan)}.</p>
                    {!terakhirUbah.berlaku_sekarang && sekarang ? (
                      <p className="mt-3 text-[15px] leading-6 text-tinta-2">Teks diperbarui lagi pada {formatDate(sekarang.mulai_tanggal)}, tetapi jarak, arah, dan sungai yang disebut sama dengan sebelumnya.</p>
                    ) : null}
                  </>
                ) : (
                  <p className="text-[20px] font-bold leading-8 text-tinta">Belum ada perubahan jarak atau arah yang tercatat sejak {formatDate(ringkas.dari_tanggal)}.</p>
                )}
                <p className="mt-4 text-[14px] leading-6 text-batu">
                  Pastikan papan informasi atau SOP Anda memakai angka ini. Teks lengkapnya ada di bagian "Yang Diminta PVMBG Saat Ini" di atas.
                </p>
              </div>
            )}
            <DerivedNote label="Kalimat perubahan dibaca otomatis oleh Lensa dari teks PVMBG, jadi baca juga teks resminya." />
            {riwayat.sumber === "laporan" && daftarVersi.length > 0 ? (
              <p className="text-[14px] text-batu">Untuk gunung ini, Lensa baru menyimpan laporan 30 hari terakhir, jadi perubahan yang lebih lama belum terlihat.</p>
            ) : null}

            {ubahIsi.length > 1 ? (
              <details className="rounded-xl border border-line bg-white">
                <summary className="cursor-pointer px-4 py-3 text-sm font-semibold text-tinta">Perubahan sebelumnya ({ubahIsi.length - 1})</summary>
                <ul className="divide-y divide-line border-t border-line">
                  {ubahIsi.slice(1).map((v: any) => (
                    <li key={v.ke} className="px-4 py-3">
                      <div className="text-[13px] font-semibold text-tinta-2">{formatDate(v.mulai_tanggal)}</div>
                      <div className="text-[16px] font-bold leading-6 text-tinta">{gabung(v.perubahan.ringkasan)}</div>
                    </li>
                  ))}
                </ul>
              </details>
            ) : null}
          </section>
        </div>
      ) : null}

      {selected && Number.isFinite(Number(selected.lat)) ? (
        <section className="panel space-y-4">
          <span className="eyebrow">Cek titik</span>
          <h2 className="judul-panel">Apakah Titik Kami Masuk Zona Resmi?</h2>
          <ZonaTitik
            key={code}
            center={[Number(selected.lat), Number(selected.lon)]}
            zoom={11}
            layers={[{ id: "pmbgi:ga_rek", label: "Zona rekomendasi gunung api" }, { id: "pmbgi:KRB_GA_2023_KSP", label: "Kawasan rawan bencana gunung api" }]}
            fetcher={(la, lo) => api.cekTitik(la, lo)}
            resultHint="Bandingkan dengan teks rekomendasi di atas. Lensa tidak menyimpulkan aman atau tidak aman."
            extra={(d) => d?.gunung_terdekat ? (
              <div className="text-[14px] text-batu">Gunung api terdekat dari titik: <Link className="font-semibold text-tautan underline" to={`/app/jejak?code=${d.gunung_terdekat.kode}`}>{d.gunung_terdekat.nama}</Link>{d.gunung_terdekat.jarak_km != null ? `, ${Number(d.gunung_terdekat.jarak_km).toFixed(1)} km` : ""}.</div>
            ) : null}
          />
        </section>
      ) : null}

      {code ? (
        <section className="panel">
          <div className="flex flex-wrap items-center justify-between gap-5">
            <div>
              <span className="eyebrow">Untuk SOP &amp; sistem</span>
              <h2 className="judul-panel mt-2">Pakai di SOP atau Sistem Anda.</h2>
            </div>
            <div className="flex flex-wrap gap-2">
              <Link to={`/app/cek-sop?code=${code}`} className="btn-utama !pr-2">Cek SOP Anda <span className="panah-cta"><ArrowRight className="h-4 w-4" /></span></Link>
              <Link to={`/app/lembar-desa?tab=perubahan&code=${code}`} className="btn-kedua"><Printer className="h-4 w-4 text-hijau" />Cetak Lembar Perubahan</Link>
              <a href={`${API_BASE}/api/rekomendasi/${code}/terkini.json`} target="_blank" rel="noreferrer" className="pill-btn kedua"><FileText className="h-4 w-4 text-hijau" />Feed JSON</a>
              <a href={`${API_BASE}/feed/perubahan-rekomendasi.atom?kode=${code}`} target="_blank" rel="noreferrer" className="pill-btn kedua"><Rss className="h-4 w-4 text-hijau" />Feed Atom</a>
            </div>
          </div>
        </section>
      ) : null}
    </div>
  );
}

const JENIS_JARAK: Record<string, string> = { radius: "radius", sektoral: "arah", sejauh: "sejauh", jarak: "jarak" };

/** Jarak, arah, sungai, dan sasaran yang terbaca dari teks rekomendasi (dibaca otomatis oleh Lensa). */
function IsiTerstruktur({ t }: { t?: { jarak_km?: any[]; sektor?: string[]; sungai?: string[]; sasaran?: string[] } }) {
  const jarak = (t?.jarak_km || []).filter((j) => Number.isFinite(Number(j?.km)));
  const baris: [string, string][] = [];
  if (jarak.length) baris.push(["Jarak", jarak.map((j) => `${j.km} km${j.sektor ? ` ke ${j.sektor}` : JENIS_JARAK[j.jenis] ? ` (${JENIS_JARAK[j.jenis]})` : ""}`).join(", ")]);
  if (t?.sektor?.length) baris.push(["Arah", t.sektor.join(", ")]);
  if (t?.sungai?.length) baris.push(["Sungai", t.sungai.join(", ")]);
  if (t?.sasaran?.length) baris.push(["Ditujukan untuk", t.sasaran.join(", ")]);
  if (!baris.length) return <p className="mt-3 text-[14px] text-batu">Tidak ada jarak, arah, sungai, atau sasaran yang terbaca dengan yakin.</p>;
  return (
    <dl className="mt-3 space-y-2 text-[14px]">
      {baris.map(([k, v]) => (
        <div key={k} className="flex justify-between gap-3"><dt className="shrink-0 text-batu">{k}</dt><dd className="text-right font-semibold first-letter:uppercase">{v}</dd></div>
      ))}
    </dl>
  );
}
