import { useEffect, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { Bell, BellOff, BadgeCheck, MapPin, Pencil, Trash2 } from "lucide-react";
import { PageHeader, Card, CardBody, SectionTitle, Empty, Loading, ErrorBox } from "../components/ui";
import { formatDate, formatWib } from "../lib/format";
import {
  ambilTinjauan, bacaTempat, berhentiMengikuti, MAKS_TEMPAT, matikanPush, nyalakanPush,
  statusPush, tandaiDibaca, terakhirDibaca, ubahNama, type StatusPush, type TempatDiikuti,
} from "../lib/ikuti";

const PESAN_PUSH: Record<StatusPush, string> = {
  "tidak-didukung": "Browser atau aplikasi ini tidak mendukung notifikasi. Riwayat di bawah tetap diperbarui setiap Anda membuka halaman ini.",
  "mati-di-server": "Notifikasi belum dinyalakan di server Lensa ini. Riwayat di bawah tetap diperbarui setiap Anda membuka halaman ini.",
  ditolak: "Notifikasi diblokir di pengaturan browser. Izinkan notifikasi untuk situs ini kalau ingin diberi tahu.",
  belum: "Nyalakan notifikasi supaya Anda diberi tahu saat BPBD meninjau Lembar Desa tempat yang Anda ikuti.",
  aktif: "Notifikasi menyala di perangkat ini.",
};

function tautanLembar(t: TempatDiikuti) {
  const p = new URLSearchParams({ nama: `Desa ${t.namaDesa}`, kabupaten: t.kabupaten || "" });
  if (t.lat != null && t.lon != null) { p.set("lat", String(t.lat)); p.set("lon", String(t.lon)); }
  return `/app/lembar-desa?${p}`;
}

export function IsiTempatSaya() {
  const qc = useQueryClient();
  const [tempat, setTempat] = useState<TempatDiikuti[]>(bacaTempat);
  const [push, setPush] = useState<StatusPush | null>(null);
  const [sibuk, setSibuk] = useState(false);
  const [galat, setGalat] = useState<string | null>(null);
  const [ubah, setUbah] = useState<string | null>(null);
  const [namaBaru, setNamaBaru] = useState("");
  const [batasBaca] = useState(terakhirDibaca);

  useEffect(() => {
    const segarkan = () => setTempat(bacaTempat());
    window.addEventListener("lensa-tempat-berubah", segarkan);
    statusPush().then(setPush).catch(() => setPush("tidak-didukung"));
    return () => window.removeEventListener("lensa-tempat-berubah", segarkan);
  }, []);

  const kode = tempat.map((t) => t.kode);
  const tinjauan = useQuery({ queryKey: ["tinjauan", kode.join(",")], queryFn: () => ambilTinjauan(kode), enabled: kode.length > 0, refetchInterval: 120_000 });
  const riwayat: any[] = tinjauan.data?.riwayat ?? [];
  const status: Record<string, any> = tinjauan.data?.status ?? {};

  useEffect(() => { if (riwayat[0]) tandaiDibaca(riwayat[0].id); }, [riwayat]);

  const ubahPush = async (nyala: boolean) => {
    setSibuk(true); setGalat(null);
    try {
      if (nyala) setPush(await nyalakanPush());
      else { await matikanPush(); setPush(await statusPush()); }
    } catch (e) {
      setGalat(e instanceof Error ? e.message : "Pengaturan notifikasi gagal diubah.");
    } finally {
      setSibuk(false);
    }
  };

  const berhenti = async (k: string) => {
    setTempat(await berhentiMengikuti(k));
    qc.invalidateQueries({ queryKey: ["tinjauan"] });
    if (bacaTempat().length === 0) setPush(await statusPush());
  };

  const namaTempat = (k: string) => tempat.find((t) => t.kode === k)?.namaSendiri;

  return (
    <div className="space-y-5">
      <Card><CardBody className="space-y-3">
        <SectionTitle title="Notifikasi" sub="Hanya untuk tempat di daftar ini" />
        <p className="text-[15px] text-tinta-2">{push ? PESAN_PUSH[push] : "Memeriksa dukungan notifikasi…"}</p>
        <div className="flex flex-wrap gap-2">
          {push === "belum" ? <button className="btn-utama" disabled={sibuk || tempat.length === 0} onClick={() => ubahPush(true)}><Bell className="h-4 w-4" />Nyalakan notifikasi</button> : null}
          {push === "aktif" ? <button className="btn-kedua" disabled={sibuk} onClick={() => ubahPush(false)}><BellOff className="h-4 w-4" />Matikan notifikasi</button> : null}
        </div>
        {push === "belum" && tempat.length === 0 ? <p className="text-[13px] text-muted">Ikuti satu tempat dulu dari Lembar Desa.</p> : null}
        {galat ? <p className="text-[13px] text-[#9A3412]">{galat}</p> : null}
        <p className="text-[12px] leading-5 text-muted">Yang dikirim ke server Lensa hanya alamat notifikasi browser ini dan kode desa yang Anda ikuti. Nama yang Anda berikan, nomor HP, dan lokasi Anda tidak dikirim.</p>
      </CardBody></Card>

      <Card><CardBody className="space-y-3">
        <SectionTitle title={`Daftar tempat (${tempat.length}/${MAKS_TEMPAT})`} />
        {tempat.length === 0 ? (
          <Empty>Belum ada tempat. Buka <Link to="/app/lembar-desa" className="font-semibold text-primary underline">Lembar Desa</Link>, cari desa Anda, lalu tekan "Ikuti tempat ini".</Empty>
        ) : (
          <ul className="divide-y divide-garis rounded-xl border border-line bg-white">
            {tempat.map((t) => {
              const s = status[t.kode];
              return (
                <li key={t.kode} className="flex flex-wrap items-center justify-between gap-3 px-4 py-3">
                  <div className="min-w-0">
                    {ubah === t.kode ? (
                      <form className="flex flex-wrap gap-2" onSubmit={(e) => { e.preventDefault(); ubahNama(t.kode, namaBaru.trim()); setUbah(null); }}>
                        <label htmlFor={`nama-${t.kode}`} className="sr-only">Nama tempat</label>
                        <input id={`nama-${t.kode}`} autoFocus value={namaBaru} maxLength={40} onChange={(e) => setNamaBaru(e.target.value)} className="rounded-xl border border-line px-3 py-2 text-[16px]" />
                        <button className="btn-kedua !min-h-[40px]">Simpan</button>
                      </form>
                    ) : (
                      <div className="font-semibold text-tinta">{t.namaSendiri}</div>
                    )}
                    <div className="text-[14px] text-tinta-2"><MapPin className="mr-1 inline h-3.5 w-3.5" />Desa {t.namaDesa}{t.kecamatan ? `, Kec. ${t.kecamatan}` : ""}{t.kabupaten ? `, ${t.kabupaten}` : ""}</div>
                    <div className="mt-1 text-[13px]">
                      {s ? <span className="inline-flex items-center gap-1 text-primary"><BadgeCheck className="h-3.5 w-3.5" />Ditinjau BPBD {formatDate(s.disetujui)}</span> : <span className="text-muted">Belum ada tinjauan BPBD</span>}
                    </div>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <Link to={tautanLembar(t)} className="rounded-xl border border-line px-3 py-2 text-sm font-semibold text-ink hover:bg-[#EFF3F8]">Buka lembar</Link>
                    <button className="rounded-xl border border-line px-3 py-2 text-sm text-ink hover:bg-[#EFF3F8]" onClick={() => { setUbah(t.kode); setNamaBaru(t.namaSendiri); }} aria-label={`Ubah nama ${t.namaSendiri}`}><Pencil className="h-4 w-4" /></button>
                    <button className="inline-flex items-center gap-1 rounded-xl border border-line px-3 py-2 text-sm text-ink hover:bg-[#FBEFEA]" onClick={() => berhenti(t.kode)}><Trash2 className="h-4 w-4" />Berhenti mengikuti</button>
                  </div>
                </li>
              );
            })}
          </ul>
        )}
      </CardBody></Card>

      <Card><CardBody className="space-y-3">
        <SectionTitle title="Riwayat notifikasi" sub="Tersimpan di Lensa, bisa dibaca walau notifikasi browser mati" />
        {kode.length === 0 ? <p className="text-[14px] text-muted">Riwayat muncul setelah Anda mengikuti tempat.</p>
          : tinjauan.isLoading ? <Loading label="Memuat riwayat…" />
          : tinjauan.isError ? <ErrorBox error={tinjauan.error} />
          : riwayat.length === 0 ? <p className="text-[14px] text-muted">Belum ada notifikasi. BPBD belum meninjau Lembar Desa untuk tempat-tempat ini.</p>
          : (
            <ul className="space-y-2">
              {riwayat.map((n) => (
                <li key={n.id} className={`rounded-xl border px-4 py-3 ${n.id > batasBaca ? "border-[#BFD3E8] bg-[#EEF4FB]" : "border-line bg-white"}`}>
                  <div className="flex flex-wrap items-baseline justify-between gap-2">
                    <span className="font-semibold text-tinta">{namaTempat(n.desa_kode) || n.judul}{n.id > batasBaca ? <span className="ml-2 rounded-full bg-primary px-2 py-0.5 text-[11px] font-semibold text-white">Baru</span> : null}</span>
                    <span className="text-[12px] text-muted">{formatWib(n.dibuat)}</span>
                  </div>
                  <p className="mt-1 text-[15px] text-tinta-2">{n.isi}</p>
                  {(() => {
                    const laporan = String(n.url || "").match(/#(\/app\/laporan-bpbd\/\d+)$/);
                    const t = tempat.find((x) => x.kode === n.desa_kode);
                    const ke = laporan ? laporan[1] : t ? tautanLembar(t) : null;
                    return ke ? <Link to={ke} className="mt-1 inline-block text-sm font-semibold text-primary underline">Buka untuk membaca</Link> : null;
                  })()}
                </li>
              ))}
            </ul>
          )}
      </CardBody></Card>
    </div>
  );
}

export function TempatSaya() {
  return (
    <div className="space-y-5">
      <PageHeader
        eyebrow="Ikuti tempat"
        title="Tempat yang Saya Ikuti"
        description={`Ikuti hingga ${MAKS_TEMPAT} tempat yang Anda pedulikan: rumah, tempat kerja, kampung halaman, sekolah anak. Anda diberi tahu hanya setelah petugas BPBD meninjau Lembar Desa tempat itu, tidak otomatis dari data PVMBG.`}
      />
      <IsiTempatSaya />
    </div>
  );
}
