import { useEffect, useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useSearchParams } from "react-router-dom";
import { Printer, MapPinned, Crosshair, FileText, History, AlertTriangle, Phone, ExternalLink } from "lucide-react";
import { api } from "../lib/api";
import { formatWib } from "../lib/format";
import { DataMeta } from "../components/Compliance";
import { PageHeader, Card, CardBody, Badge, Empty, Loading, ErrorBox } from "../components/ui";

type Tab = "titik" | "perubahan";

type PointInput = {
  lat: number;
  lon: number;
  nama: string;
  kabupaten: string;
  radiusKajian: number;
  radiusFasilitas: number;
};

export function LembarDesa() {
  const statusList = useQuery({ queryKey: ["volcano-status"], queryFn: api.volcanoStatus });
  const volcanoes: any[] = (statusList.data?.data as any)?.volcanoes ?? (statusList.data?.data as any)?.gunung ?? [];

  const [params] = useSearchParams();
  const [tab, setTab] = useState<Tab>(params.get("tab") === "perubahan" ? "perubahan" : "titik");
  const [code, setCode] = useState(params.get("code") || "SMR");
  const [nama, setNama] = useState(params.get("nama") || "");
  const [kabupaten, setKabupaten] = useState(params.get("kabupaten") || "");
  const [lat, setLat] = useState(params.get("lat") || "");
  const [lon, setLon] = useState(params.get("lon") || "");
  const [radiusKajian, setRadiusKajian] = useState(10);
  const [radiusFasilitas, setRadiusFasilitas] = useState(5);
  const [point, setPoint] = useState<PointInput | null>(() => {
    const pLat = Number(params.get("lat")); const pLon = Number(params.get("lon"));
    if (!params.get("lat") || !params.get("lon") || !Number.isFinite(pLat) || !Number.isFinite(pLon)) return null;
    return { lat: pLat, lon: pLon, nama: params.get("nama") || "Titik dipilih", kabupaten: params.get("kabupaten") || "", radiusKajian: 10, radiusFasilitas: 5 };
  });
  const [inputNote, setInputNote] = useState<string | null>(null);
  const [kabTouched, setKabTouched] = useState(false);

  const selected = useMemo(() => volcanoes.find((v) => v.code === code), [volcanoes, code]);
  const nLat = Number(lat);
  const nLon = Number(lon);
  const coordsValid = lat.trim() !== "" && lon.trim() !== "" && Number.isFinite(nLat) && Number.isFinite(nLon) && nLat >= -90 && nLat <= 90 && nLon >= -180 && nLon <= 180;

  const geo = useQuery({
    queryKey: ["lembar-geo", coordsValid ? nLat : null, coordsValid ? nLon : null],
    queryFn: () => api.myLocation(nLat, nLon),
    enabled: coordsValid,
    staleTime: 300_000,
    retry: false,
  });

  useEffect(() => {
    if (kabTouched || !geo.data) return;
    const inner: any = (geo.data as any)?.data?.data ?? (geo.data as any)?.data;
    const kab = inner?.kab_kota;
    if (typeof kab === "string" && kab.trim()) setKabupaten(kab.trim());
  }, [geo.data, kabTouched]);

  const makePoint = (): PointInput | null => {
    if (!Number.isFinite(nLat) || !Number.isFinite(nLon)) { setInputNote("Isi lintang dan bujur yang valid."); return null; }
    if (nLat < -90 || nLat > 90 || nLon < -180 || nLon > 180) { setInputNote("Lintang/bujur di luar rentang yang sah."); return null; }
    setInputNote(null);
    return { lat: nLat, lon: nLon, nama: nama || "Titik dipilih", kabupaten, radiusKajian, radiusFasilitas };
  };

  useEffect(() => {
    if (!coordsValid) return;
    const timer = setTimeout(() => {
      const next = { lat: nLat, lon: nLon, nama: nama || "Titik dipilih", kabupaten, radiusKajian, radiusFasilitas };
      setPoint(next);
    }, 900);
    return () => clearTimeout(timer);
  }, [coordsValid, nLat, nLon, nama, kabupaten, radiusKajian, radiusFasilitas]);

  const applyVolcano = (nextCode: string) => {
    setCode(nextCode);
    const v = volcanoes.find((item) => item.code === nextCode);
    if (!v) return;
    if (typeof v.lat === "number") setLat(String(v.lat));
    if (typeof v.lon === "number") setLon(String(v.lon));
    setKabupaten(v.kabupaten || "");
    setKabTouched(false);
    setNama((prev) => prev || `Sekitar Gunung ${v.name || v.nama || nextCode}`);
    setInputNote(null);
  };

  const useMyLocation = () => {
    setInputNote(null);
    if (!navigator.geolocation) { setInputNote("Perangkat/browser tidak mendukung geolokasi."); return; }
    navigator.geolocation.getCurrentPosition(
      (pos) => { setLat(String(pos.coords.latitude)); setLon(String(pos.coords.longitude)); },
      () => setInputNote("Izin lokasi ditolak atau lokasi tidak tersedia."),
      { enableHighAccuracy: true, timeout: 10000 },
    );
  };

  const build = () => {
    const next = makePoint();
    if (next) setPoint(next);
  };

  const lembar = useQuery({
    queryKey: ["lembar-desa", point?.lat, point?.lon, point?.nama, point?.kabupaten, point?.radiusKajian, point?.radiusFasilitas],
    queryFn: () => api.lembarDesa({ lat: point!.lat, lon: point!.lon, nama: point!.nama, kabupaten: point!.kabupaten, radius_kajian_km: point!.radiusKajian, radius_fasilitas_km: point!.radiusFasilitas }),
    enabled: Boolean(point),
    retry: 0,
  });

  const perubahan = useQuery({
    queryKey: ["lembar-perubahan", code],
    queryFn: () => api.lembarPerubahan(code),
    enabled: tab === "perubahan" && Boolean(code),
    retry: 0,
  });

  const d: any = (lembar.data as any)?.data;
  const zona = d?.zona_resmi || {};
  const lapisan: any[] = zona.lapisan || [];
  const gunung = d?.gunung_api_terdekat || {};
  const daftarGunung: any[] = gunung.daftar || [];
  const kajian = d?.kajian_sekitar || {};
  const hasilKajian: any[] = kajian.hasil || [];
  const fas = d?.fasilitas || {};
  const perJenis: any[] = fas.per_jenis || [];
  const kontak = d?.kontak_bpbd || {};
  const tindakan = d?.jenis_tindakan_terbanyak || {};
  const kategori: any[] = tindakan.kategori || [];
  const kalimat: string[] = d?.kalimat_wajib || [];

  return (
    <div className="space-y-5">
      <PageHeader
        eyebrow="Lembar Desa"
        title="Lembar Siap Cetak"
        description="Lembar berbasis titik (adaptasi data-science): zona resmi, gunung terdekat, kajian, fasilitas, dan kontak BPBD. Kutipan PVMBG ditampilkan verbatim. Lembar disusun otomatis setelah lokasi valid; tombol Susun lembar tetap tersedia."
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <button className="inline-flex items-center gap-2 rounded-xl border border-line bg-white px-4 py-2.5 text-sm font-semibold text-ink hover:bg-[#F2F5EE]" onClick={useMyLocation}><Crosshair className="h-4 w-4 text-primary" />Lokasi saya</button>
            <button className="inline-flex items-center gap-2 rounded-xl bg-primary px-4 py-2.5 text-sm font-semibold text-white hover:bg-primary-dark" onClick={() => window.print()}><Printer className="h-4 w-4" />Cetak / PDF</button>
          </div>
        }
      />

      <div className="flex flex-wrap gap-2 rounded-2xl border border-line bg-white p-2 shadow-[0_1px_2px_rgba(14,59,46,.04)] print:hidden">
        {([
          ["titik", "Lembar Titik", MapPinned],
          ["perubahan", "Lembar Perubahan", History],
        ] as const).map(([id, label, Icon]) => (
          <button key={id} onClick={() => setTab(id)} className={`inline-flex items-center gap-2 rounded-xl px-4 py-2.5 text-sm font-semibold transition ${tab === id ? "bg-primary text-white shadow-[0_6px_16px_rgba(14,59,46,.2)]" : "text-muted hover:bg-[#F2F5EE] hover:text-ink"}`}>
            <Icon className="h-4 w-4" />{label}
          </button>
        ))}
      </div>

      {tab === "titik" ? (
        <>
          <Card className="print:hidden">
            <CardBody className="space-y-4">
              <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
                <label className="block">
                  <div className="mb-1 text-xs font-semibold text-muted">Gunung (isi cepat)</div>
                  <select className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm" value={code} onChange={(e) => applyVolcano(e.target.value)}>
                    {volcanoes.map((v) => <option key={v.code} value={v.code}>{v.name || v.nama} ({v.code})</option>)}
                    {volcanoes.length === 0 ? <option value={code}>{code}</option> : null}
                  </select>
                </label>
                <label className="block">
                  <div className="mb-1 text-xs font-semibold text-muted">Nama lokasi</div>
                  <input value={nama} onChange={(e) => setNama(e.target.value)} placeholder="Contoh: Balai Desa …" className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm" />
                </label>
                <label className="block">
                  <div className="mb-1 text-xs font-semibold text-muted">Kabupaten/kota</div>
                  <input value={kabupaten} onChange={(e) => { setKabupaten(e.target.value); setKabTouched(true); }} placeholder="Contoh: Sleman" className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm" />
                </label>
                <div className="grid grid-cols-2 gap-3">
                  <label className="block">
                    <div className="mb-1 text-xs font-semibold text-muted">Lintang</div>
                    <input value={lat} onChange={(e) => setLat(e.target.value)} inputMode="decimal" className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm font-mono" />
                  </label>
                  <label className="block">
                    <div className="mb-1 text-xs font-semibold text-muted">Bujur</div>
                    <input value={lon} onChange={(e) => setLon(e.target.value)} inputMode="decimal" className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm font-mono" />
                  </label>
                </div>
              </div>
              <div className="grid gap-3 md:grid-cols-3">
                <label className="block">
                  <div className="mb-1 text-xs font-semibold text-muted">Radius kajian (km)</div>
                  <input type="number" min={1} max={100} value={radiusKajian} onChange={(e) => setRadiusKajian(Number(e.target.value))} className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm" />
                </label>
                <label className="block">
                  <div className="mb-1 text-xs font-semibold text-muted">Radius fasilitas (km)</div>
                  <input type="number" min={1} max={50} value={radiusFasilitas} onChange={(e) => setRadiusFasilitas(Number(e.target.value))} className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm" />
                </label>
                <div className="flex items-end">
                  <button onClick={build} className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-primary px-4 py-2.5 text-sm font-semibold text-white hover:bg-primary-dark"><FileText className="h-4 w-4" />Susun lembar</button>
                </div>
              </div>
              {selected ? <div className="text-xs text-muted">Status gunung terpilih (verbatim): <span className="font-semibold text-ink">{selected.statusText || selected.status || "Tidak tersedia"}</span></div> : null}
              <div className="text-[11px] text-muted">Kabupaten terisi otomatis dari koordinat bila belum diubah manual. Lembar diperbarui otomatis sekitar 1 detik setelah input berubah.</div>
              {inputNote ? <div className="rounded-xl border border-garis bg-krem px-4 py-3 text-sm text-hutan">{inputNote}</div> : null}
            </CardBody>
          </Card>

          {!point ? (
            <Empty>Isi lokasi (atau pilih gunung) lalu tekan “Susun lembar”. Lembar mengikuti panduan Lembar Desa v3.5.</Empty>
          ) : lembar.isLoading ? <Loading label="Menyusun lembar…" /> : lembar.isError ? <ErrorBox error={lembar.error} /> : d ? (
            <div className="space-y-4">
              {lembar.data?.meta ? <DataMeta meta={lembar.data.meta as any} /> : null}

              <div className="rounded-2xl border border-[#C3CEC0] bg-white p-6 shadow-[0_1px_2px_rgba(14,59,46,.04)] print:border-[#999] print:shadow-none">
                <div className="flex flex-wrap items-start justify-between gap-4 border-b-2 border-[#0E3B2E] pb-4">
                  <div>
                    <div className="text-[11px] font-bold tracking-normal text-primary">Lensa MAGMA</div>
                    <h2 className="mt-1 text-2xl font-extrabold tracking-tight text-ink">LEMBAR DESA — INFORMASI TITIK</h2>
                    <p className="mt-1 text-sm text-muted">Untuk dibacakan/ditempel. Bukan kanal peringatan resmi PVMBG.</p>
                  </div>
                  <div className="rounded-xl border border-[#D5DDD3] bg-[#F2F5EE] px-4 py-3 text-right text-xs">
                    <div className="font-semibold text-ink">Sumber: MAGMA PVMBG</div>
                    <div className="mt-1 text-muted">Dicetak: {formatWib(d.tanggal_cetak)}</div>
                    <div className="mt-1 font-mono text-[10px] text-muted">{Number(d.lat).toFixed(5)}, {Number(d.lon).toFixed(5)}</div>
                    {d.tautan_versi_terkini ? <div className="mt-2 max-w-[34ch] break-all font-mono text-[10px] text-hutan">Versi terkini: {d.tautan_versi_terkini}</div> : null}
                  </div>
                </div>

                <div className="mt-5 grid gap-4 md:grid-cols-3">
                  <div className="rounded-xl border border-line bg-[#F7F9F4] p-4">
                    <div className="text-[10px] font-bold tracking-normal text-muted">LOKASI</div>
                    <div className="mt-1 text-lg font-bold text-ink">{d.nama || "Titik dipilih"}</div>
                    <div className="mt-1 text-sm text-muted">{kabupaten || "Kabupaten tidak diisi"}</div>
                    <div className="mt-2 text-[11px] text-muted">Radius kajian {d.radius_kajian_km} km · fasilitas {fas.radius_km ?? "-"} km</div>
                  </div>
                  <div className="rounded-xl border border-line bg-[#F7F9F4] p-4 md:col-span-2">
                    <div className="text-[10px] font-bold tracking-normal text-muted">Zona resmi (PVMBG, apa adanya)</div>
                    {lapisan.length === 0 ? <div className="mt-2 text-sm text-muted">Tidak ada atribut zona.</div> : (
                      <div className="mt-2 space-y-3">
                        {lapisan.map((l: any) => (
                          <div key={l.lapisan}>
                            <div className="text-xs font-semibold text-ink">{l.nama_lapisan}</div>
                            {l.status === "ada" ? (
                              <div className="mt-1 flex flex-wrap gap-2">
                                {l.zona.map((z: any, i: number) => (
                                  <div key={i} className="rounded-lg border border-line bg-white px-2.5 py-1.5 text-[11px]">
                                    {z.tampil?.length ? z.tampil.map((t: any) => <span key={t.label} className="mr-2"><span className="text-muted">{t.label}:</span> <span className="font-semibold text-ink">{String(t.nilai)}</span></span>) : <span className="text-muted">Atribut kosong</span>}
                                  </div>
                                ))}
                              </div>
                            ) : l.status === "tidak_dapat_diperiksa" ? (
                              <div className="mt-1 text-[11px] text-batu">Tidak dapat diperiksa{l.alasan ? ` (${l.alasan})` : ""} — lihat MAGMA.</div>
                            ) : <div className="mt-1 text-[11px] text-muted">Tidak ada zona pada titik ini.</div>}
                          </div>
                        ))}
                      </div>
                    )}
                    <div className="mt-3 text-[10px] leading-4 text-muted">{zona.catatan}</div>
                  </div>
                </div>

                <div className="mt-5">
                  <div className="text-[10px] font-bold tracking-normal text-muted">Gunung api terdekat & rekomendasi (verbatim)</div>
                  {daftarGunung.length === 0 ? <div className="mt-2 text-sm text-muted">Tidak ada gunung api terpantau dalam radius {gunung.radius_km ?? 50} km.</div> : (
                    <div className="mt-2 space-y-3">
                      {daftarGunung.map((g: any) => (
                        <div key={g.kode} className="rounded-xl border border-[#D5DDD3] bg-[#F7F9F4] p-4">
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <div>
                              <div className="text-base font-bold text-ink">{g.nama} <span className="font-mono text-xs text-muted">({g.kode})</span></div>
                              <div className="text-[11px] text-muted">Jarak lurus {Number(g.jarak_km).toFixed(1)} km · {g.status_teks || "Status tidak tersedia"} · {g.status_tanggal || "Tanggal tidak tersedia"}</div>
                            </div>
                            <Badge tone="neutral">Rekomendasi resmi</Badge>
                          </div>
                          <div className="mt-3 whitespace-pre-wrap rounded-lg border border-line bg-white p-3 text-[13px] leading-6 text-[#0E3B2E]">{g.rekomendasi || "Rekomendasi tidak tersedia. Rujuk magma.esdm.go.id."}</div>
                          <div className="mt-2 text-[10px] text-muted">Noticenumber: {g.noticenumber || "-"} · Teks ditampilkan apa adanya (tidak diubah).</div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                <div className="mt-5 grid gap-4 md:grid-cols-2">
                  <div className="rounded-xl border border-line bg-[#F7F9F4] p-4">
                    <div className="text-[10px] font-bold tracking-normal text-muted">Kajian PVMBG sekitar</div>
                    {hasilKajian.length === 0 ? <div className="mt-2 text-sm text-muted">{kajian.label_kosong || "Tidak ada kajian di sekitar titik."}</div> : (
                      <div className="mt-2 space-y-2">
                        {hasilKajian.slice(0, 6).map((k: any) => (
                          <div key={k.id} className="rounded-lg border border-line bg-white p-3">
                            <div className="text-sm font-semibold text-ink">{k.judul}</div>
                            <div className="mt-1 text-[11px] text-muted">{k.tanggal || "-"} · {Number(k.jarak_km).toFixed(1)} km · {[k.kecamatan, k.kabupaten_kota].filter(Boolean).join(", ")}</div>
                            {k.rekomendasi_tampil ? <div className="mt-1 text-[11px] text-muted">{k.rekomendasi_catatan}</div> : null}
                          </div>
                        ))}
                      </div>
                    )}
                  </div>

                  <div className="rounded-xl border border-line bg-[#F7F9F4] p-4">
                    <div className="text-[10px] font-bold tracking-normal text-muted">Fasilitas penting terdekat</div>
                    {perJenis.length === 0 ? <div className="mt-2 text-sm text-muted">Tidak ada fasilitas dalam radius {fas.radius_km ?? "-"} km.</div> : (
                      <div className="mt-2 space-y-2">
                        {perJenis.map((j: any) => (
                          <div key={j.jenis} className="rounded-lg border border-line bg-white p-3">
                            <div className="text-xs font-bold capitalize text-ink">{j.nama_jenis} <span className="font-normal text-muted">({j.total_dalam_radius} dalam radius)</span></div>
                            <div className="mt-1 flex flex-wrap gap-1.5">
                              {j.hasil.map((h: any) => <span key={h.id} className="rounded-full bg-surface-dim px-2 py-0.5 text-[11px] text-ink">{h.nama || "Tanpa nama"} · {Number(h.jarak_km).toFixed(1)} km</span>)}
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                    <div className="mt-2 text-[10px] leading-4 text-muted">{fas.label} {fas.lisensi}</div>
                  </div>
                </div>

                <div className="mt-5 grid gap-4 md:grid-cols-2">
                  <div className="rounded-xl border border-line bg-[#F7F9F4] p-4">
                    <div className="text-[10px] font-bold tracking-normal text-muted">Kontak BPBD</div>
                    {kontak.status === "ada" ? (
                      <div className="mt-2 text-sm">
                        <div className="font-semibold text-ink">{kontak.nama}</div>
                        <div className="mt-1 inline-flex items-center gap-1.5 text-muted"><Phone className="h-3.5 w-3.5" />{kontak.telepon}</div>
                        {kontak.sumber_url ? <a className="mt-1 flex items-center gap-1 text-[11px] font-semibold text-primary hover:underline" href={kontak.sumber_url} target="_blank" rel="noreferrer">Sumber resmi <ExternalLink className="h-3 w-3" /></a> : null}
                      </div>
                    ) : <div className="mt-2 text-sm text-muted">Kontak BPBD belum diisi untuk kabupaten ini. Hubungi jalur resmi setempat.</div>}
                  </div>
                  <div className="rounded-xl border border-line bg-[#F7F9F4] p-4">
                    <div className="text-[10px] font-bold tracking-normal text-muted">Tindakan terbanyak (turunan)</div>
                    {kategori.length === 0 ? <div className="mt-2 text-sm text-muted">Belum tersedia.</div> : (
                      <div className="mt-2 flex flex-wrap gap-1.5">
                        {kategori.slice(0, 6).map((k: any) => <span key={k.kategori} className="rounded-full bg-surface-dim px-2.5 py-1 text-[11px] text-ink">{k.kategori} · {k.jumlah}/{k.dari}</span>)}
                      </div>
                    )}
                  </div>
                </div>

                <div className="mt-5 rounded-xl border border-garis bg-krem p-4 text-sm text-hutan">
                  <div className="flex items-center gap-2 font-bold"><AlertTriangle className="h-4 w-4" />Peringatan penting</div>
                  <p className="mt-1 leading-6">Dokumen ini bukan kanal peringatan resmi PVMBG. Untuk keputusan evakuasi/darurat, selalu rujuk magma.esdm.go.id dan instruksi resmi BPBD/PVMBG.</p>
                  <div className="mt-2 text-[11px]">{kalimat.join(" ")}</div>
                </div>
                <div className="mt-3 text-[10px] text-muted">{d.privasi}</div>
              </div>
            </div>
          ) : null}
        </>
      ) : (
        <>
          <Card className="print:hidden">
            <CardBody className="space-y-3">
              <div className="grid gap-3 md:grid-cols-2">
                <label className="block">
                  <div className="mb-1 text-xs font-semibold text-muted">Gunung api</div>
                  <select className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm" value={code} onChange={(e) => setCode(e.target.value)}>
                    {volcanoes.map((v) => <option key={v.code} value={v.code}>{v.name || v.nama} ({v.code})</option>)}
                    {volcanoes.length === 0 ? <option value={code}>{code}</option> : null}
                  </select>
                </label>
                <div className="flex items-end">
                  <button onClick={() => perubahan.refetch()} className="inline-flex items-center gap-2 rounded-xl border border-line bg-white px-4 py-2.5 text-sm font-semibold text-ink hover:bg-[#F2F5EE]"><History className="h-4 w-4 text-primary" />Muat ulang</button>
                </div>
              </div>
              <div className="text-xs text-muted">Membandingkan versi rekomendasi terbaru dengan versi sebelumnya (turunan Lensa).</div>
            </CardBody>
          </Card>

          {perubahan.isLoading ? <Loading label="Menyusun lembar perubahan…" /> : perubahan.isError ? <ErrorBox error={perubahan.error} /> : (() => {
            const p: any = (perubahan.data as any)?.data;
            if (!p) return null;
            if (p.status !== "ada") return <Empty>{p.catatan || "Riwayat rekomendasi belum tersedia."}</Empty>;
            const baru = p.baru || {};
            const lama = p.lama;
            const diff = p.perubahan_teks || {};
            return (
              <div className="space-y-4">
                {perubahan.data?.meta ? <DataMeta meta={perubahan.data.meta as any} /> : null}
                <div className="rounded-2xl border border-[#C3CEC0] bg-white p-6 shadow-[0_1px_2px_rgba(14,59,46,.04)] print:border-[#999] print:shadow-none">
                  <div className="flex flex-wrap items-start justify-between gap-4 border-b-2 border-[#0E3B2E] pb-4">
                    <div>
                      <div className="text-[11px] font-bold tracking-normal text-primary">Lensa MAGMA</div>
                      <h2 className="mt-1 text-2xl font-extrabold tracking-tight text-ink">Lembar perubahan rekomendasi</h2>
                      <p className="mt-1 text-sm text-muted">{p.nama_gunung || code} · {p.jumlah_versi} versi tercatat</p>
                    </div>
                    <div className="rounded-xl border border-[#D5DDD3] bg-[#F2F5EE] px-4 py-3 text-right text-xs">
                      <div className="font-semibold text-ink">Sumber: MAGMA PVMBG</div>
                      <div className="mt-1 text-muted">Dicetak: {formatWib(p.tanggal_cetak)}</div>
                      {p.tautan_versi_terkini ? <div className="mt-2 max-w-[34ch] break-all font-mono text-[10px] text-hutan">Versi terkini: {p.tautan_versi_terkini}</div> : null}
                    </div>
                  </div>

                  <div className="mt-5 space-y-3">
                    <div className="rounded-xl border border-[#D5DDD3] bg-[#F7F9F4] p-4">
                      <div className="flex flex-wrap items-center gap-2">
                        <Badge tone="red">Terbaru</Badge>
                        <span className="font-mono text-xs text-muted">{baru.noticenumber || "-"}</span>
                        <span className="text-xs text-muted">{baru.tanggal || "-"}</span>
                      </div>
                      <div className="mt-3 whitespace-pre-wrap rounded-lg border border-line bg-white p-3 text-[13px] leading-6 text-[#0E3B2E]">{baru.teks_verbatim || "Rekomendasi tidak tersedia."}</div>
                    </div>

                    {lama ? (
                      <div className="rounded-xl border border-line bg-[#F7F9F4] p-4">
                        <div className="flex flex-wrap items-center gap-2">
                          <Badge tone="neutral">Sebelumnya</Badge>
                          <span className="font-mono text-xs text-muted">{lama.noticenumber || "-"}</span>
                          <span className="text-xs text-muted">{lama.tanggal || "-"}</span>
                        </div>
                        <div className="mt-3 whitespace-pre-wrap rounded-lg border border-line bg-white p-3 text-[13px] leading-6 text-[#1F3D33]">{lama.teks_verbatim || "Rekomendasi tidak tersedia."}</div>
                      </div>
                    ) : null}

                    <div className="rounded-xl border border-line bg-[#F7F9F4] p-4">
                      <div className="text-[10px] font-bold tracking-normal text-muted">Perubahan teks (turunan)</div>
                      {diff.changed ? (
                        <div className="mt-2 space-y-2">
                          {(diff.addedSentences || []).map((s: string, i: number) => <div key={`a-${i}`} className="rounded-lg border border-[#B7D0E6] bg-beda-tambah px-3 py-2 text-sm font-bold text-hutan resmi-teks"><span className="mr-2 font-mono font-bold">+</span>{s}</div>)}
                          {(diff.removedSentences || []).map((s: string, i: number) => <div key={`r-${i}`} className="rounded-lg border border-[#EBC79A] bg-beda-hapus px-3 py-2 text-sm text-hutan line-through resmi-teks"><span className="mr-2 font-mono font-bold">-</span>{s}</div>)}
                        </div>
                      ) : <div className="mt-2 text-sm text-muted">Tidak ada perubahan teks dibanding versi sebelumnya.</div>}
                      <div className="mt-2 text-[10px] text-muted">Kemiripan: {Math.round((diff.similarity ?? 1) * 100)}%</div>
                    </div>
                  </div>

                  <div className="mt-5 rounded-xl border border-garis bg-krem p-4 text-sm text-hutan">
                    <div className="flex items-center gap-2 font-bold"><AlertTriangle className="h-4 w-4" />Peringatan penting</div>
                    <div className="mt-1 leading-6">{(p.kalimat_wajib || []).join(" ")}</div>
                  </div>
                </div>
              </div>
            );
          })()}
        </>
      )}
    </div>
  );
}