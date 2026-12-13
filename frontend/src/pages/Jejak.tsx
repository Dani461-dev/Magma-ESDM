import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link, useSearchParams } from "react-router-dom";
import { FileText, ArrowUpRight, ArrowRight, Printer, Rss } from "lucide-react";
import { api, API_BASE } from "../lib/api";
import { ZonaTitik } from "../components/ZonaTitik";
import { formatDate, formatWib } from "../lib/format";
import { DataMeta, DerivedNote, StaleBanner } from "../components/Compliance";
import { Empty, ErrorBox, Loading, PageHeader, Card, CardBody, LevelPill, Badge, Kutipan, LabelTurunan } from "../components/ui";

export function Jejak() {
  const [params, setParams] = useSearchParams();
  const status = useQuery({ queryKey: ["volcano-status"], queryFn: api.volcanoStatus });

  const [code, setCode] = useState(params.get("code") || "");
  const [semua, setSemua] = useState(false);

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
  const tampil = semua ? daftarVersi : daftarVersi.slice(0, 4);

  const onPickCode = (next: string) => {
    setCode(next);
    setSemua(false);
    setParams((p) => { const n = new URLSearchParams(p); if (next) n.set("code", next); else n.delete("code"); return n; }, { replace: true });
  };

  return (
    <div className="space-y-5">
      <PageHeader
        eyebrow={`Apa yang berubah${selected ? ` / ${selected.name}` : ""}`}
        title={selected ? `Gunung ${selected.name}.` : "Apa yang Berubah?"}
        lensa={code || undefined}
        description={selected
          ? <>Status dari MAGMA{selected.statusDate ? `, berlaku sejak ${formatDate(selected.statusDate)}` : ""}. Di bawah ini: teks rekomendasi PVMBG yang berlaku, kalimat yang berubah dari versi sebelumnya, dan zona resmi di sekitar gunung.</>
          : "Riwayat teks rekomendasi PVMBG untuk satu gunung api: versi, kalimat yang berubah, dan zona resmi."}
        actions={selected ? <>
          <span className="rounded-full bg-kartu p-1 shadow-[var(--shadow-lembut)]"><LevelPill level={selected.level} text={selected.statusText} /></span>
          <a href="https://magma.esdm.go.id" target="_blank" rel="noreferrer" className="btn-kedua !pr-2">Lihat di MAGMA <span className="btn-panah !h-9 !w-9"><ArrowUpRight className="h-4 w-4" /></span></a>
        </> : null}
      />

      <Card>
        <CardBody className="space-y-4">
          <label className="block max-w-xl">
            <div className="mb-1 text-[14px] font-semibold text-tinta-2">Pilih gunung api</div>
            <select className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm" value={code} onChange={(e) => onPickCode(e.target.value)}>
              <option value="">{status.isLoading ? "Memuat daftar gunung…" : "Pilih gunung api…"}</option>
              {volcanoes.map((v: any) => (
                <option key={v.code} value={v.code}>{v.name || v.nama || v.code}{v.statusText ? ` · ${v.statusText}` : ""}</option>
              ))}
            </select>
          </label>
          <div className="flex flex-wrap items-center gap-3 text-sm">
            {status.isError ? <span className="text-awas">Gagal memuat daftar gunung: {(status.error as Error)?.message}</span> : null}
          </div>
        </CardBody>
      </Card>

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
                <Kutipan besar atribut={`Dikutip langsung dari laporan PVMBG, ${formatWib(versions[0].tanggal)} WIB${ringkas.berlaku_sejak ? ` · teks ini berlaku sejak ${formatDate(ringkas.berlaku_sejak)}` : ""}`}>
                  {versions[0].rekomendasi || "Rekomendasi tidak tersedia."}
                </Kutipan>
                <div className="kartu h-fit p-6">
                  <LabelTurunan />
                  <h3 className="mt-4 text-[18px] font-bold text-tinta">Ringkasan Isi</h3>
                  <IsiTerstruktur t={versions[0]?.terstruktur} />
                  <p className="mt-4 text-[13px] leading-[20px] text-batu">Dibaca otomatis dari teks di sebelahnya, hanya untuk versi yang berlaku. Bagian yang tidak terbaca dengan yakin tidak ditampilkan. Selalu rujuk kalimat PVMBG di sebelahnya.</p>
                  <Link to={`/app/laporan/${code}/${versions[0].noticenumber}`} className="btn-semua mt-5">Baca Laporan Lengkap <ArrowRight className="h-4 w-4" /></Link>
                </div>
              </div>
            </section>
          ) : null}

          <section className="panel space-y-5">
            <div>
              <span className="eyebrow">Riwayat teks rekomendasi</span>
              <h2 className="judul-panel mt-2">Apa yang Berubah?</h2>
              <p className="mt-2 max-w-[72ch] text-[16px] leading-[26px] text-tinta-2">
                {daftarVersi.length === 0
                  ? "Belum ada riwayat teks rekomendasi untuk gunung ini."
                  : <>Sejak {formatDate(ringkas.dari_tanggal)}, PVMBG memakai <b>{ringkas.jumlah_versi} teks rekomendasi berbeda</b> untuk gunung ini, dihitung dari {Number(ringkas.jumlah_laporan || 0).toLocaleString("id-ID")} laporan. Laporan harian yang teksnya sama tidak dihitung sebagai perubahan.</>}
              </p>
              {riwayat.sumber === "laporan" && daftarVersi.length > 0 ? (
                <p className="mt-2 text-[14px] text-batu">Riwayat panjang gunung ini belum diarsipkan Lensa; yang tampil hanya dari laporan 30 hari terakhir.</p>
              ) : null}
            </div>
            <DerivedNote label="Lensa yang mengelompokkan versi dan menandai kalimat yang berubah. Kalimat rekomendasinya sendiri dikutip langsung dari PVMBG, tanpa diubah." />

            <ol className="space-y-3">
              {tampil.map((v: any) => (
                <li key={v.ke}>
                  <Card className={v.berlaku_sekarang ? "border-hijau" : ""}>
                    <CardBody className="space-y-3">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-[16px] font-bold text-tinta">Versi {v.ke}</span>
                        {v.berlaku_sekarang ? <Badge tone="green">Berlaku sekarang</Badge> : null}
                        {v.dipakai_bergantian ? <Badge tone="neutral">Dipakai bergantian dengan teks lain</Badge> : null}
                      </div>
                      <div className="text-[14px] text-tinta-2">
                        Pertama muncul {formatDate(v.mulai_tanggal)}, terakhir {formatDate(v.sampai_tanggal)} · {Number(v.jumlah_laporan || 0).toLocaleString("id-ID")} laporan
                      </div>
                      {v.celah_sebelum ? <div className="text-[13px] text-batu">Ada laporan sebelum versi ini yang tidak tersimpan di arsip.</div> : null}
                      {v.perubahan ? (
                        (v.perubahan.ditambah?.length || v.perubahan.dihapus?.length) ? (
                          <div className="space-y-2">
                            <div className="text-[13px] font-semibold text-tinta-2">Dibanding versi {v.ke - 1}:</div>
                            {(v.perubahan.ditambah || []).map((t: string, i: number) => (
                              <div key={`a-${i}`} className="rounded-lg border border-[#B7D0E6] bg-beda-tambah px-3 py-2 text-[15px] leading-6 text-hutan resmi-teks"><span className="mr-2 text-[12px] font-bold">Kalimat baru</span>{t}</div>
                            ))}
                            {(v.perubahan.dihapus || []).map((t: string, i: number) => (
                              <div key={`r-${i}`} className="rounded-lg border border-[#EBC79A] bg-beda-hapus px-3 py-2 text-[15px] leading-6 text-hutan resmi-teks"><span className="mr-2 text-[12px] font-bold">Dihapus</span><span className="line-through">{t}</span></div>
                            ))}
                          </div>
                        ) : <div className="text-[14px] text-batu">Perubahannya hanya pada penulisan (tanda baca, spasi, atau huruf besar).</div>
                      ) : <div className="text-[14px] text-batu">Teks tertua yang tercatat.</div>}
                      <details className="rounded-xl border border-line bg-[#F7F9F4]">
                        <summary className="cursor-pointer px-4 py-3 text-sm font-semibold text-tinta">Baca teks lengkap versi ini</summary>
                        <div className="whitespace-pre-wrap border-t border-line px-4 py-4 text-[15px] leading-7 text-hutan" data-verbatim="true">{v.teks}</div>
                        {v.tautan ? <a className="block px-4 pb-4 text-[13px] font-semibold text-tautan underline" href={v.tautan} target="_blank" rel="noreferrer">Buka laporan aslinya di MAGMA</a> : null}
                      </details>
                    </CardBody>
                  </Card>
                </li>
              ))}
            </ol>
            {daftarVersi.length > 4 ? (
              <button type="button" className="btn-semua" onClick={() => setSemua((x) => !x)}>
                {semua ? "Tampilkan 4 versi terbaru saja" : `Tampilkan semua ${daftarVersi.length} versi`}
              </button>
            ) : null}
          </section>
        </div>
      ) : null}

      {selected && Number.isFinite(Number(selected.lat)) ? (
        <section className="panel space-y-4">
          <span className="eyebrow">Cek titik</span>
          <h2 className="judul-panel">Apakah Titik Kami Masuk Zona Resmi?</h2>
          <p className="max-w-[72ch] text-[16px] leading-[26px] text-tinta-2">Masukkan koordinat basecamp, pos jalur, atau lokasi kegiatan. Lensa menampilkan keterangan zona dari peta resmi PVMBG di titik itu, tanpa diubah.</p>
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
              <p className="mt-2 max-w-[60ch] text-[16px] leading-[26px] text-tinta-2">Cetak Lembar Perubahan untuk pemegang SOP, atau baca versi terkini lewat feed terbuka Lensa.</p>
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
