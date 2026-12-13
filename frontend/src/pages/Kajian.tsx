import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Info, Search } from "lucide-react";
import { api } from "../lib/api";
import { formatWib } from "../lib/format";
import { DataMeta } from "../components/Compliance";
import { ZonaTitik } from "../components/ZonaTitik";
import { ErrorBox, Loading, PageHeader, SectionTitle, Empty, Badge, LabelTurunan } from "../components/ui";

function prakiraanLayer(): string {
  const [y, m] = new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Jakarta", year: "numeric", month: "numeric" }).format(new Date()).split("-");
  return `pmbgi:prakiraan_${y}_${Number(m)}`;
}

export function Kajian() {
  const [kabupaten, setKabupaten] = useState("Kabupaten Garut");
  const [titik, setTitik] = useState<{ lat: number; lon: number } | null>(null);
  const [titikLuar, setTitikLuar] = useState<{ lat: number; lon: number; nonce: number } | null>(null);
  const [cari, setCari] = useState("");
  const [cariQ, setCariQ] = useState("");
  const [desaDipilih, setDesaDipilih] = useState<string | null>(null);
  const hasilDesa = useQuery({ queryKey: ["desa", cariQ], queryFn: () => api.desa(cariQ), enabled: cariQ.length >= 3, retry: false });
  const barisDesa: any[] = (hasilDesa.data?.data as any)?.hasil ?? [];
  const RADIUS = 20;

  const daftar = useQuery({ queryKey: ["kajian-kabupaten"], queryFn: api.kajianKabupaten, staleTime: 600_000 });
  const pilihan: any[] = (daftar.data as any)?.data?.kabupaten ?? [];
  const data = useQuery({
    queryKey: ["kajian", kabupaten, titik],
    queryFn: () => api.kajianSekitar(titik?.lat ?? null, titik?.lon ?? null, RADIUS, kabupaten),
    enabled: Boolean(kabupaten || titik),
  });
  const payload: any = (data.data as any)?.data ?? {};
  const items: any[] = Array.isArray(payload.kajian) ? payload.kajian : [];
  const total = payload.jumlah_kajian_tersimpan;
  const cats = Array.isArray(payload.ringkasan_kategori) ? payload.ringkasan_kategori : [];
  const relokasi = items.filter((k) => k.is_relokasi).length;

  const pilihDesa = (r: any) => {
    const cocok = pilihan.find((k: any) => String(k.nama).toLowerCase() === String(r.kabupaten || "").toLowerCase());
    setKabupaten(cocok ? cocok.nama : (r.kabupaten || ""));
    setCariQ("");
    if (r.lat != null && r.lon != null) {
      setTitik({ lat: r.lat, lon: r.lon });
      setTitikLuar({ lat: r.lat, lon: r.lon, nonce: Date.now() });
      setDesaDipilih(`Desa ${r.nama}, Kec. ${r.kecamatan}`);
    } else {
      setTitik(null);
      setDesaDipilih(`Desa ${r.nama}, Kec. ${r.kecamatan} (titik desa belum tersedia; kajian dicari per kabupaten)`);
    }
  };

  return (
    <div className="space-y-5">
      <PageHeader eyebrow="Gerakan tanah" title="Ada Kajian Apa di Sekitar Desa Ini?" description="Pilih kabupaten untuk melihat kajian gerakan tanah PVMBG di sana, atau klik peta untuk melihat zona resmi di satu titik. Kajian dibuat atas permintaan daerah, jadi tidak semua wilayah punya kajian." />

      <section className="panel space-y-3">
        <h2 className="text-[20px] font-bold text-tinta">Cari desa atau kecamatan</h2>
        <form className="flex flex-wrap gap-2" onSubmit={(e) => { e.preventDefault(); setCariQ(cari.trim()); }}>
          <label htmlFor="cari-desa-kajian" className="sr-only">Nama desa</label>
          <input id="cari-desa-kajian" type="search" value={cari} onChange={(e) => setCari(e.target.value)} placeholder="Contoh: Cikajang Garut" className="min-w-0 flex-1 text-[16px]" />
          <button type="submit" className="btn-utama"><Search className="h-4 w-4" />Cari</button>
        </form>
        {cariQ.length >= 3 ? (
          hasilDesa.isLoading ? <Loading label="Mencari desa…" />
          : barisDesa.length === 0 ? <p className="text-[14px] text-tinta-2">Desa "{cariQ}" belum ditemukan. Periksa ejaannya atau tambahkan nama kecamatan.</p>
          : (
            <ul className="divide-y divide-garis rounded-xl border border-line bg-white">
              {barisDesa.slice(0, 8).map((r: any) => (
                <li key={r.kode}>
                  <button type="button" onClick={() => pilihDesa(r)} className="flex min-h-[48px] w-full items-center justify-between gap-3 px-4 py-2 text-left hover:bg-pasir">
                    <span><span className="font-semibold text-tinta">{r.nama}</span> <span className="text-[14px] text-tinta-2">Kec. {r.kecamatan}, {r.kabupaten}</span></span>
                    <span className="shrink-0 text-[12px] text-batu">Pilih</span>
                  </button>
                </li>
              ))}
            </ul>
          )
        ) : desaDipilih ? <p className="text-[14px] text-tinta-2">Dipilih: <b className="text-tinta">{desaDipilih}</b></p> : <p className="text-[14px] text-tinta-2">Atau klik langsung di peta, atau pilih kabupaten di bagian kajian.</p>}
      </section>

      <section className="panel space-y-5">
        <div>
          <span className="eyebrow">Peta resmi PVMBG</span>
          <h2 className="judul-panel mt-2">Zona Resmi di Titik Ini.</h2>
        </div>
        <ZonaTitik
          center={[-7.25, 107.85]}
          zoom={10}
          layers={[{ id: "pmbgi:zkgt_indonesia", label: "Zona kerentanan gerakan tanah" }, { id: prakiraanLayer(), label: "Prakiraan gerakan tanah bulan ini" }]}
          fetcher={(la, lo) => api.zonaResmi(la, lo)}
          resultHint="Kelas zona kerentanan dan prakiraan bulan ini adalah produk resmi PVMBG, dikutip apa adanya. Lensa tidak menyimpulkan aman atau tidak aman."
          onPoint={(la, lo) => { setTitik({ lat: la, lon: lo }); setDesaDipilih(null); }}
          titikLuar={titikLuar}
        />
      </section>

      <section className="panel space-y-5">
        <div>
          <span className="eyebrow">Kajian lapangan</span>
          <h2 className="judul-panel mt-2">Kajian PVMBG di Sekitar Titik.</h2>
        </div>
        <div className="flex flex-wrap items-end gap-3">
          <label className="block w-full max-w-md">
            <div className="mb-1 text-[14px] font-medium text-tinta-2">Kabupaten/kota</div>
            <select className="w-full" value={kabupaten} onChange={(e) => setKabupaten(e.target.value)}>
              <option value="">Semua (hanya dekat titik di peta)</option>
              {pilihan.map((k: any) => <option key={k.nama} value={k.nama}>{k.nama} ({k.jumlah} kajian)</option>)}
              {kabupaten && !pilihan.some((k: any) => k.nama === kabupaten) ? <option value={kabupaten}>{kabupaten} (belum ada kajian tersimpan)</option> : null}
            </select>
          </label>
          {titik ? (
            <button type="button" className="btn-semua" onClick={() => setTitik(null)}>Lepas titik peta</button>
          ) : null}
        </div>
        <p className="text-[14px] text-tinta-2">
          {titik
            ? <>Juga menampilkan kajian dalam {RADIUS} km dari titik yang Anda klik di peta, diurutkan dari yang terdekat.</>
            : <>Klik peta di atas untuk juga mencari kajian di sekitar satu titik.</>}
        </p>

      {data.isLoading ? <Loading /> : data.isError ? <ErrorBox error={data.error} /> : (
        <div className="kartu p-6">
          <SectionTitle title={`${items.length} kajian ditemukan`} sub={[kabupaten || null, titik ? `sekitar titik peta (${RADIUS} km)` : null].filter(Boolean).join(" · ")} right={total != null ? <Badge tone="neutral">{total} kajian di seluruh Indonesia</Badge> : null} />
          {relokasi > 0 ? <p className="mb-4 text-[14px] text-tinta-2"><b>{relokasi}</b> di antaranya kajian kelayakan lahan relokasi (calon lokasi pemindahan warga).</p> : null}

          {payload.pesan && items.length === 0 ? (
            <div className="mb-4 flex items-start gap-2 rounded-xl border border-garis bg-krem px-4 py-3 text-sm text-hutan">
              <Info className="mt-0.5 h-4 w-4 shrink-0" /> <span>{payload.pesan}</span>
            </div>
          ) : null}

          {cats.length > 0 && (
            <div className="mb-4 flex flex-wrap gap-2">
              {cats.map((c: any, i: number) => (
                <span key={i} className="rounded-full bg-hijau-muda px-3 py-1 text-[12px] font-semibold text-hijau-tua">{c.kategori || c.label || JSON.stringify(c)}: {c.jumlah ?? c.count ?? ""}</span>
              ))}
              <span className="text-[12px] text-tinta-2 self-center">(pengelompokan isi rekomendasi oleh Lensa)</span>
            </div>
          )}

          {items.length > 0 ? (
            <div className="overflow-auto">
              <table className="w-full text-sm">
                <thead><tr className="border-b border-line text-left text-[11px] font-bold tracking-normal text-muted">
                  <th className="py-3 pr-3">Lokasi/Kajian</th>{titik ? <th className="py-3 pr-3">Jarak dari titik</th> : null}<th className="py-3 pr-3">Isi rekomendasi</th><th className="py-3 pr-3">Tanggal</th><th className="py-3">Laporan lengkap</th>
                </tr></thead>
                <tbody>
                  {items.map((k: any, i: number) => (
                    <tr key={k.id || i} className="border-b border-garis hover:bg-pasir align-top">
                      <td className="py-3 pr-3">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="font-semibold text-ink">{k.judul || k.lokasi || k.nama || `Kajian #${k.id || i+1}`}</span>
                          {k.is_relokasi ? <Badge tone="amber">Kajian lahan relokasi</Badge> : null}
                        </div>
                        <div className="mt-0.5 text-xs text-muted">{[k.kecamatan, k.kabupaten, k.provinsi].filter(Boolean).join(", ")}</div>
                        {k.deskripsi ? <div className="mt-1 text-xs leading-5 text-muted">{String(k.deskripsi).slice(0,140)}{String(k.deskripsi).length>140?"…":""}</div> : null}
                        {k.rekomendasi ? (
                          <details className="mt-2">
                            <summary className="cursor-pointer text-xs font-semibold text-hijau-tua">Baca rekomendasi PVMBG dari kajian ini</summary>
                            <div className="mt-2 whitespace-pre-wrap rounded-lg border border-line bg-white p-3 text-xs leading-5 text-hutan" data-verbatim="true">{k.rekomendasi}</div>
                          </details>
                        ) : null}
                        {k.id ? <KasusMirip id={String(k.id)} /> : null}
                      </td>
                      {titik ? <td className="py-3 pr-3 text-xs text-muted">{k.jarak_km != null ? `${Number(k.jarak_km).toFixed(1)} km` : "Titik kajian tidak tersedia"}</td> : null}
                      <td className="py-3 pr-3 text-xs text-muted">{Array.isArray(k.kategori) ? k.kategori.join(", ") : k.kategori || "Tidak tersedia"}</td>
                      <td className="py-3 pr-3 text-xs text-muted whitespace-nowrap">{formatWib(k.tanggal || k.local_datetime || k.iso_datetime) || "Tidak tersedia"}</td>
                      <td className="py-3 text-xs">{k.url ? <a className="font-semibold text-hijau-tua underline" href={k.url} target="_blank" rel="noreferrer">Laporan di MAGMA</a> : <span className="text-muted">Tidak tersedia</span>}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : <Empty>Belum ada kajian PVMBG yang tersimpan untuk pilihan ini. Ketiadaan kajian tidak berarti tidak ada bahaya.</Empty>}

          {(data.data as any)?.meta ? <div className="mt-4"><DataMeta meta={(data.data as any).meta} /></div> : null}
        </div>
      )}
      </section>
    </div>
  );
}

/** Tiga kajian serupa di tempat lain; dimuat hanya saat diminta. */
function KasusMirip({ id }: { id: string }) {
  const [buka, setBuka] = useState(false);
  const q = useQuery({ queryKey: ["kasus-mirip", id], queryFn: () => api.kasusMirip(id), enabled: buka, retry: false, staleTime: 600_000 });
  const cases: any[] = (q.data as any)?.data?.kasus_mirip ?? [];
  const kodeMetode: string | undefined = (q.data as any)?.data?.kode_metode;
  return (
    <div className="mt-2">
      <button type="button" className="text-xs font-semibold text-hijau-tua underline underline-offset-2" aria-expanded={buka} onClick={() => setBuka((v) => !v)}>
        {buka ? "Tutup kasus serupa" : "Lihat kasus serupa di tempat lain"}
      </button>
      {buka ? (
        <div className="mt-2 rounded-xl border border-line bg-[#F5F8FB] p-3">
          <div className="mb-2"><LabelTurunan /></div>
          <p className="mb-2 text-[12px] text-tinta-2">
            Kajian dari kabupaten/kota lain yang {kodeMetode === "e5" ? "kejadiannya paling mirip menurut model bahasa" : "isinya paling mirip"}, dipilih otomatis oleh Lensa.
            Rekomendasi di bawah ini dikutip langsung dari PVMBG dan belum tentu berlaku di lokasi ini.
          </p>
          {q.isLoading ? <Loading label="Mencari kasus serupa…" />
            : q.isError ? <div className="text-xs text-muted">Kasus serupa belum bisa dimuat saat ini.</div>
            : cases.length === 0 ? <div className="text-xs text-muted">Belum ada kajian lain yang isinya serupa.</div>
            : (
              <ol className="space-y-2">
                {cases.map((c: any) => (
                  <li key={c.id} className="rounded-lg border border-line bg-white p-3">
                    <div className="text-xs font-semibold text-ink">{c.judul || `Kajian #${c.id}`}</div>
                    <div className="mt-0.5 text-[11px] text-muted">{[c.kabupaten, c.provinsi].filter(Boolean).join(", ")}{c.tanggal ? ` · ${formatWib(c.tanggal)}` : ""}</div>
                    {c.rekomendasi ? (
                      <details className="mt-1">
                        <summary className="cursor-pointer text-[11px] font-semibold text-hijau-tua">Baca rekomendasi PVMBG di sana</summary>
                        <div className="mt-1 whitespace-pre-wrap text-[11px] leading-5 text-hutan" data-verbatim="true">{c.rekomendasi}</div>
                      </details>
                    ) : null}
                    {c.url ? <a className="mt-1 inline-block text-[11px] font-semibold text-hijau-tua underline" href={c.url} target="_blank" rel="noreferrer">Buka di MAGMA</a> : null}
                  </li>
                ))}
              </ol>
            )}
        </div>
      ) : null}
    </div>
  );
}
