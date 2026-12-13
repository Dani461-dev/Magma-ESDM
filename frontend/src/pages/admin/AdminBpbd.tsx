import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { BadgeCheck, LogIn, LogOut, Search, ShieldCheck } from "lucide-react";
import { PageHeader, Card, CardBody, SectionTitle, Loading, ErrorBox } from "../../components/ui";
import { api } from "../../lib/api";
import { admin, sesiAdmin, SesiBerakhir, type SesiAdmin } from "../../lib/admin";
import { formatWib } from "../../lib/format";
import { DrafMasuk } from "./DrafMasuk";
import { GantiSandi, KelolaPetugas } from "./AkunPetugas";

const LABEL_AKSI: Record<string, string> = {
  masuk: "Masuk",
  keluar: "Keluar",
  masuk_gagal: "Gagal masuk",
  masuk_ditolak_terkunci: "Masuk ditolak (terlalu banyak percobaan)",
  setujui_lembar: "Menyetujui Lembar Desa",
  setujui_draf: "Menyetujui dan mengirim laporan",
  tolak_draf: "Menolak draf laporan",
  tambah_petugas: "Menambah akun petugas",
  nonaktifkan_petugas: "Menonaktifkan akun petugas",
  aktifkan_petugas: "Mengaktifkan akun petugas",
  reset_sandi_petugas: "Mereset kata sandi petugas",
  ganti_sandi: "Mengganti kata sandi",
  periksa_perubahan: "Memeriksa perubahan PVMBG",
};

export function AdminBpbd() {
  const [sesi, setSesi] = useState<SesiAdmin | null>(sesiAdmin);
  const status = useQuery({ queryKey: ["admin-status"], queryFn: admin.status, retry: false });

  return (
    <div className="space-y-5">
      <PageHeader
        eyebrow="Khusus petugas BPBD"
        title={sesi ? `Dashboard ${sesi.instansi}` : "Tinjauan Lembar Desa"}
        description={sesi
          ? `Masuk sebagai ${sesi.nama}${sesi.peran === "koordinator" ? " (koordinator)" : ""}. Semua pegawai ${sesi.instansi} memakai dashboard yang sama untuk wilayah ${sesi.kabupaten}; setiap tindakan tercatat atas nama masing-masing.`
          : "Petugas BPBD meninjau laporan lalu menyetujuinya. Warga yang mengikuti desa itu diberi tahu. Tidak ada siaran massal, dan setiap tindakan tercatat di log audit."}
        actions={sesi ? (
          <button className="btn-kedua" onClick={async () => { await admin.keluar().catch(() => undefined); setSesi(null); }}><LogOut className="h-4 w-4" />Keluar ({sesi.nama})</button>
        ) : undefined}
      />
      {status.isLoading ? <Loading /> : status.isError ? (
        <Card><CardBody><p className="text-[15px] text-tinta-2">Server Lensa belum memuat fitur Admin BPBD ({(status.error as Error).message}). Pengelola server perlu menjalankan ulang backend dengan kode terbaru.</p></CardBody></Card>
      ) : status.data && !status.data.data.aktif ? (
        <Card><CardBody><p className="text-[15px] text-tinta-2">Admin BPBD belum punya akun di server ini. Pengelola server perlu membuat koordinator pertama dengan <code>python scripts/buat_akun.py</code> (lihat <code>docs/SECURITY.md</code>).</p></CardBody></Card>
      ) : sesi?.wajib_ganti ? (
        <GantiSandi sesi={sesi} onSelesai={() => setSesi(sesiAdmin())} onBerakhir={() => setSesi(null)} />
      ) : sesi ? <Panel sesi={sesi} onBerakhir={() => setSesi(null)} pushAktif={Boolean(status.data?.data.push_aktif)} /> : <FormMasuk onMasuk={setSesi} />}
    </div>
  );
}

function FormMasuk({ onMasuk }: { onMasuk: (s: SesiAdmin) => void }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const masuk = useMutation({ mutationFn: () => admin.masuk(username.trim(), password), onSuccess: onMasuk });
  return (
    <Card className="max-w-md"><CardBody>
      <SectionTitle title="Masuk petugas" sub="Sesi berakhir otomatis setelah 8 jam atau saat tab ditutup" />
      <form className="space-y-3" onSubmit={(e) => { e.preventDefault(); masuk.mutate(); }}>
        <label className="block"><span className="mb-1 block text-xs font-semibold text-muted">Nama pengguna</span>
          <input required autoComplete="username" autoCapitalize="none" value={username} onChange={(e) => setUsername(e.target.value)} className="w-full rounded-xl border border-line px-3 py-2.5 text-[16px]" /></label>
        <label className="block"><span className="mb-1 block text-xs font-semibold text-muted">Kata sandi</span>
          <input required type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} className="w-full rounded-xl border border-line px-3 py-2.5 text-[16px]" /></label>
        <p className="text-[12px] text-muted">Akun dibuat oleh koordinator instansi Anda. Belum punya akun? Hubungi koordinator BPBD Anda.</p>
        {masuk.isError ? <p className="text-[13px] text-[#9A3412]">{(masuk.error as Error).message}</p> : null}
        <button className="btn-utama w-full" disabled={masuk.isPending}><LogIn className="h-4 w-4" />{masuk.isPending ? "Memeriksa…" : "Masuk"}</button>
      </form>
    </CardBody></Card>
  );
}

function Panel({ sesi, onBerakhir, pushAktif }: { sesi: SesiAdmin; onBerakhir: () => void; pushAktif: boolean }) {
  const qc = useQueryClient();
  const tangani = (e: unknown) => { if (e instanceof SesiBerakhir) onBerakhir(); };
  const tinjauan = useQuery({ queryKey: ["admin-tinjauan"], queryFn: () => admin.tinjauan().catch((e) => { tangani(e); throw e; }) });
  const audit = useQuery({ queryKey: ["admin-audit"], queryFn: () => admin.audit().catch((e) => { tangani(e); throw e; }) });

  const [cari, setCari] = useState("");
  const [q, setQ] = useState("");
  const hasil = useQuery({ queryKey: ["desa", q], queryFn: () => api.desa(q), enabled: q.length >= 3, retry: false });
  const baris: any[] = (hasil.data?.data as any)?.hasil ?? [];
  const [desa, setDesa] = useState<any | null>(null);
  const [lat, setLat] = useState("");
  const [lon, setLon] = useState("");
  const [catatan, setCatatan] = useState("");
  const [yakin, setYakin] = useState(false);

  const butuhTitik = desa && (desa.lat == null || desa.lon == null);
  const setujui = useMutation({
    mutationFn: () => admin.setujui({ desa_kode: desa.kode, catatan: catatan || undefined, ...(butuhTitik ? { lat: Number(lat), lon: Number(lon) } : {}) }),
    onSuccess: () => { setYakin(false); setCatatan(""); qc.invalidateQueries({ queryKey: ["admin-tinjauan"] }); qc.invalidateQueries({ queryKey: ["admin-audit"] }); },
    onError: tangani,
  });

  const tautanLembar = desa ? `/app/lembar-desa?${new URLSearchParams({
    ...(butuhTitik ? (lat && lon ? { lat, lon } : {}) : { lat: String(desa.lat), lon: String(desa.lon) }),
    nama: `Desa ${desa.nama}`, kabupaten: desa.kabupaten || "",
  })}` : "";

  return (
    <div className="grid gap-5 xl:grid-cols-2">
      <DrafMasuk onBerakhir={onBerakhir} pushAktif={pushAktif} />
      {sesi.peran === "koordinator" ? <KelolaPetugas sesi={sesi} onBerakhir={onBerakhir} /> : null}
      <Card className="xl:col-span-2"><CardBody className="space-y-4">
        <SectionTitle title="Setujui Lembar Desa" sub={pushAktif ? "Pengikut desa menerima notifikasi push dan riwayat di aplikasi" : "Web Push mati di server: pengikut melihatnya di riwayat aplikasi"} />
        <form className="flex flex-wrap gap-2" onSubmit={(e) => { e.preventDefault(); setQ(cari.trim()); }}>
          <label htmlFor="admin-cari-desa" className="sr-only">Nama desa</label>
          <input id="admin-cari-desa" type="search" value={cari} onChange={(e) => setCari(e.target.value)} placeholder="Nama desa, boleh ditambah kabupaten" className="min-w-0 flex-1 rounded-xl border border-line px-3 py-2.5 text-[16px]" />
          <button className="btn-kedua"><Search className="h-4 w-4" />Cari</button>
        </form>
        {q.length >= 3 && !desa ? (hasil.isLoading ? <Loading label="Mencari desa…" /> : (
          <ul className="divide-y divide-garis rounded-xl border border-line">
            {baris.slice(0, 8).map((r) => (
              <li key={r.kode}><button type="button" className="flex w-full justify-between gap-3 px-4 py-2.5 text-left hover:bg-pasir" onClick={() => { setDesa(r); setYakin(false); setujui.reset(); }}>
                <span><span className="font-semibold">{r.nama}</span> <span className="text-[14px] text-tinta-2">Kec. {r.kecamatan}, {r.kabupaten}</span></span>
                <span className="font-mono text-[12px] text-muted">{r.kode}</span>
              </button></li>
            ))}
            {baris.length === 0 ? <li className="px-4 py-2.5 text-[14px] text-muted">Desa tidak ditemukan.</li> : null}
          </ul>
        )) : null}

        {desa ? (
          <div className="space-y-3 rounded-xl border border-line bg-[#F5F8FB] p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div><div className="font-semibold text-tinta">Desa {desa.nama}</div><div className="text-[14px] text-tinta-2">Kec. {desa.kecamatan}, {desa.kabupaten} · <span className="font-mono">{desa.kode}</span></div></div>
              <button type="button" className="text-sm text-primary underline" onClick={() => { setDesa(null); setYakin(false); }}>Ganti desa</button>
            </div>
            {butuhTitik ? (
              <div className="grid grid-cols-2 gap-2">
                <p className="col-span-2 text-[13px] text-tinta-2">Desa ini belum punya titik acuan di data Lensa. Isi titik yang lembarnya Anda tinjau.</p>
                <input value={lat} onChange={(e) => setLat(e.target.value)} placeholder="Lintang" inputMode="decimal" aria-label="Lintang" className="rounded-xl border border-line px-3 py-2 font-mono text-[15px]" />
                <input value={lon} onChange={(e) => setLon(e.target.value)} placeholder="Bujur" inputMode="decimal" aria-label="Bujur" className="rounded-xl border border-line px-3 py-2 font-mono text-[15px]" />
              </div>
            ) : null}
            <Link to={tautanLembar} target="_blank" className="inline-block text-sm font-semibold text-primary underline">Buka Lembar Desa untuk ditinjau (tab baru)</Link>
            <label className="block"><span className="mb-1 block text-xs font-semibold text-muted">Catatan tinjauan (opsional, tampil untuk warga)</span>
              <textarea value={catatan} maxLength={500} onChange={(e) => setCatatan(e.target.value)} rows={2} placeholder="Mis. Sudah dibacakan di rapat desa 12 Desember." className="w-full rounded-xl border border-line px-3 py-2 text-[15px]" /></label>
            <label className="flex items-start gap-2 text-[14px] text-tinta">
              <input type="checkbox" checked={yakin} onChange={(e) => setYakin(e.target.checked)} className="mt-1" />
              Saya sudah membaca Lembar Desa ini dan menyetujuinya untuk diberitahukan kepada warga yang mengikuti Desa {desa.nama}.
            </label>
            <button className="btn-utama" disabled={!yakin || setujui.isPending || (butuhTitik && (!lat || !lon))} onClick={() => setujui.mutate()}><ShieldCheck className="h-4 w-4" />{setujui.isPending ? "Menyimpan…" : "Setujui dan beri tahu pengikut"}</button>
            {setujui.isError ? <p className="text-[13px] text-[#9A3412]">{(setujui.error as Error).message}</p> : null}
            {setujui.data ? (
              <div className="rounded-xl border border-[#BFD3E8] bg-[#EEF4FB] px-4 py-3 text-[14px] text-tinta">
                <BadgeCheck className="mr-1 inline h-4 w-4 text-primary" />Tersimpan. "{setujui.data.data.notifikasi.isi}"
                <div className="mt-1 text-[13px] text-tinta-2">Push: {setujui.data.data.push.terkirim} terkirim dari {setujui.data.data.push.penerima} perangkat{setujui.data.data.push.gagal ? `, ${setujui.data.data.push.gagal} gagal` : ""}{setujui.data.data.push.kedaluwarsa ? `, ${setujui.data.data.push.kedaluwarsa} langganan kedaluwarsa dihapus` : ""}.</div>
              </div>
            ) : null}
          </div>
        ) : null}
      </CardBody></Card>

      <Card><CardBody>
        <SectionTitle title="Tinjauan terbaru" sub={tinjauan.data ? `${tinjauan.data.data.jumlah_langganan_push} perangkat berlangganan push` : undefined} />
        {tinjauan.isLoading ? <Loading /> : tinjauan.isError ? <ErrorBox error={tinjauan.error} /> : (
          <ul className="space-y-2 text-[14px]">
            {tinjauan.data!.data.hasil.length === 0 ? <li className="text-muted">Belum ada lembar yang disetujui.</li> : null}
            {tinjauan.data!.data.hasil.map((t) => (
              <li key={t.id} className="border-b border-[#ECF0F5] pb-2 last:border-0">
                <div className="font-semibold text-tinta">Desa {t.desa_nama} <span className="font-normal text-tinta-2">· {t.kabupaten}</span></div>
                <div className="text-[13px] text-muted">{formatWib(t.disetujui)} · oleh {t.petugas}</div>
                {t.catatan ? <div className="text-[13px] text-tinta-2">{t.catatan}</div> : null}
              </li>
            ))}
          </ul>
        )}
      </CardBody></Card>

      <LogAudit hasil={audit.data?.data.hasil} memuat={audit.isLoading} galat={audit.isError ? audit.error : null} />
    </div>
  );
}

const AKSI_SESI = new Set(["masuk", "keluar", "masuk_gagal", "masuk_ditolak_terkunci"]);

/** Log audit: tindakan atas laporan. Catatan masuk/keluar tetap disimpan server, tidak ditampilkan. */
function LogAudit({ hasil, memuat, galat }: { hasil?: any[]; memuat: boolean; galat: unknown }) {
  const tab = "tindakan" as "tindakan" | "sesi";
  const baris = (hasil ?? []).filter((a) => !AKSI_SESI.has(a.aksi));
  return (
    <Card><CardBody>
      <SectionTitle title="Log audit" sub="Tindakan atas laporan. Tidak bisa diubah atau dihapus dari aplikasi." />
      {memuat ? <Loading /> : galat ? <ErrorBox error={galat} /> : baris.length === 0 ? (
        <p className="text-[14px] text-muted">{tab === "tindakan" ? "Belum ada laporan yang disetujui atau ditolak." : "Belum ada catatan masuk."}</p>
      ) : (
        <ul className="max-h-[420px] space-y-2 overflow-y-auto text-[13px]">
          {baris.map((a) => {
            const d = a.detail || {};
            const idDraf = String(a.sasaran || "").startsWith("draf:") ? String(a.sasaran).slice(5) : null;
            return (
              <li key={a.id} className="border-b border-[#ECF0F5] pb-2 last:border-0">
                <div className="flex flex-wrap justify-between gap-2">
                  <span className={a.aksi.startsWith("masuk_") || a.aksi === "tolak_draf" ? "font-semibold text-[#9A3412]" : "font-semibold text-tinta"}>{LABEL_AKSI[a.aksi] || a.aksi}</span>
                  <span className="text-muted">{formatWib(a.waktu_iso)}</span>
                </div>
                <div className="text-tinta-2">{a.petugas || "Tanpa nama"}{tab === "sesi" ? ` · ${a.ip}` : ""}</div>
                {d.judul ? <div className="text-tinta">{d.judul}{d.jumlah_desa ? ` · dikirim ke pengikut ${d.jumlah_desa} desa` : ""}</div> : null}
                {d.username ? <div className="text-tinta">Akun {d.nama} (@{d.username}){d.peran ? `, ${d.peran}` : ""}</div> : null}
                {d.desa ? <div className="text-tinta">Lembar Desa {d.desa}{d.kabupaten ? `, ${d.kabupaten}` : ""}</div> : null}
                {d.alasan ? <div className="text-tinta-2">Alasan: {d.alasan}</div> : null}
                {d.catatan ? <div className="text-tinta-2">Catatan: {d.catatan}</div> : null}
                {d.push && d.push.penerima ? <div className="text-muted">Push: {d.push.terkirim} dari {d.push.penerima} perangkat</div> : null}
                {a.aksi === "periksa_perubahan" ? <div className="text-muted">{d.draf_baru ?? 0} draf baru dari {d.diperiksa ?? 0} perubahan</div> : null}
                {idDraf && a.aksi === "setujui_draf" ? <Link to={`/app/laporan-bpbd/${idDraf}`} target="_blank" className="font-semibold text-primary underline">Lihat laporan</Link> : null}
              </li>
            );
          })}
        </ul>
      )}
    </CardBody></Card>
  );
}
