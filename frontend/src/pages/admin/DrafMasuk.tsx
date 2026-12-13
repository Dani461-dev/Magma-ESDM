import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { BadgeCheck, ChevronDown, Inbox, RefreshCw, Search, Send, X } from "lucide-react";
import { Card, CardBody, SectionTitle, Loading, ErrorBox } from "../../components/ui";
import { api } from "../../lib/api";
import { admin, sesiAdmin, SesiBerakhir } from "../../lib/admin";
import { formatDate, formatWib } from "../../lib/format";

type DesaPilih = { kode: string; nama: string; kecamatan?: string; kabupaten?: string; alasan?: string };

/**
 * Kotak masuk draf otomatis. Sistem menyusun draf saat data PVMBG berubah;
 * tidak ada yang terkirim sebelum petugas menulis Catatan BPBD dan menyetujuinya.
 */
export function DrafMasuk({ onBerakhir, pushAktif }: { onBerakhir: () => void; pushAktif: boolean }) {
  const qc = useQueryClient();
  const tangani = (e: unknown) => { if (e instanceof SesiBerakhir) onBerakhir(); };
  const draf = useQuery({ queryKey: ["admin-draf"], queryFn: () => admin.draf().catch((e) => { tangani(e); throw e; }), refetchInterval: 60_000 });
  const periksa = useMutation({
    mutationFn: admin.periksaPerubahan,
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["admin-draf"] }); qc.invalidateQueries({ queryKey: ["admin-audit"] }); },
    onError: tangani,
  });
  const [buka, setBuka] = useState<number | null>(null);
  const daftar: any[] = draf.data?.data.hasil ?? [];

  return (
    <Card className="xl:col-span-2"><CardBody className="space-y-4">
      <SectionTitle
        title={`Menunggu tinjauan${daftar.length ? ` (${daftar.length})` : ""}`}
        sub="Disusun otomatis saat rekomendasi atau status PVMBG berubah. Tidak ada yang terkirim sebelum Anda setujui."
        right={<button className="btn-kedua !min-h-[44px]" disabled={periksa.isPending} onClick={() => periksa.mutate()}><RefreshCw className={`h-4 w-4 ${periksa.isPending ? "animate-spin" : ""}`} />Periksa perubahan sekarang</button>}
      />
      {periksa.data ? <p className="text-[13px] text-tinta-2">Diperiksa: {periksa.data.data.diperiksa} perubahan, {periksa.data.data.draf_baru} draf baru.</p> : null}
      {draf.isLoading ? <Loading /> : draf.isError ? <ErrorBox error={draf.error} /> : daftar.length === 0 ? (
        <div className="flex items-center gap-3 rounded-xl border border-line bg-[#F5F8FB] px-4 py-4 text-[14px] text-tinta-2"><Inbox className="h-5 w-5 text-muted" />Tidak ada draf yang menunggu. Draf baru muncul di sini saat data PVMBG berubah.</div>
      ) : (
        <ul className="space-y-3">
          {daftar.map((d) => (
            <li key={d.id} className="rounded-xl border border-line bg-white">
              <button type="button" className="flex w-full items-start justify-between gap-3 px-4 py-3 text-left" onClick={() => setBuka(buka === d.id ? null : d.id)} aria-expanded={buka === d.id}>
                <span>
                  <span className={`mr-2 rounded-full px-2 py-0.5 text-[11px] font-semibold ${d.jenis === "status" ? "bg-[#FDECD9] text-[#9A3412]" : "bg-[#EEF4FB] text-primary"}`}>{d.jenis === "status" ? "Status" : "Rekomendasi"}</span>
                  <span className="font-semibold text-tinta">{d.judul}</span>
                  <span className="block text-[13px] text-muted">Berlaku sejak {formatDate(d.tanggal_sumber)} · {d.desa.length} desa diusulkan · draf dibuat {formatWib(d.dibuat)}</span>
                </span>
                <ChevronDown className={`mt-1 h-4 w-4 shrink-0 transition-transform ${buka === d.id ? "rotate-180" : ""}`} />
              </button>
              {buka === d.id ? <FormDraf draf={d} pushAktif={pushAktif} onSelesai={() => { setBuka(null); qc.invalidateQueries({ queryKey: ["admin-draf"] }); qc.invalidateQueries({ queryKey: ["admin-audit"] }); }} tangani={tangani} /> : null}
            </li>
          ))}
        </ul>
      )}
    </CardBody></Card>
  );
}

function FormDraf({ draf, pushAktif, onSelesai, tangani }: { draf: any; pushAktif: boolean; onSelesai: () => void; tangani: (e: unknown) => void }) {
  const [desa, setDesa] = useState<DesaPilih[]>(draf.desa);
  const [dipilih, setDipilih] = useState<Set<string>>(() => new Set(draf.desa.map((x: DesaPilih) => x.kode)));
  const [cari, setCari] = useState("");
  const [q, setQ] = useState("");
  const hasil = useQuery({ queryKey: ["desa", q], queryFn: () => api.desa(q), enabled: q.length >= 3, retry: false });
  const baris: any[] = (hasil.data?.data as any)?.hasil ?? [];
  const instansi = sesiAdmin()?.instansi || "BPBD";
  const [catatan, setCatatan] = useState("");
  const [yakin, setYakin] = useState(false);
  const [tolak, setTolak] = useState(false);
  const [alasan, setAlasan] = useState("");

  const tambah = (r: any) => {
    if (!desa.some((x) => x.kode === r.kode)) setDesa([...desa, { kode: r.kode, nama: r.nama, kecamatan: r.kecamatan, kabupaten: r.kabupaten, alasan: "ditambahkan petugas" }]);
    setDipilih(new Set([...dipilih, r.kode]));
    setQ(""); setCari("");
  };
  const ubahPilih = (kode: string) => { const s = new Set(dipilih); if (s.has(kode)) s.delete(kode); else s.add(kode); setDipilih(s); };

  const setujui = useMutation({
    mutationFn: () => admin.setujuiDraf(draf.id, { catatan_bpbd: catatan.trim(), desa: [...dipilih] }),
    onError: tangani,
  });
  const tolakM = useMutation({ mutationFn: () => admin.tolakDraf(draf.id, alasan.trim()), onSuccess: onSelesai, onError: tangani });

  if (setujui.data) {
    const h = setujui.data.data;
    return (
      <div className="space-y-2 border-t border-line px-4 py-4 text-[14px]">
        <p className="text-tinta"><BadgeCheck className="mr-1 inline h-4 w-4 text-primary" />Terkirim ke pengikut {h.jumlah_desa} desa. Push: {h.push.terkirim} perangkat{h.push.gagal ? `, ${h.push.gagal} gagal` : ""}. Riwayat di aplikasi sudah diperbarui.</p>
        <p className="text-tinta-2">"{h.isi}"</p>
        <div className="flex flex-wrap gap-3">
          <Link to={`/app/laporan-bpbd/${h.id}`} target="_blank" className="font-semibold text-primary underline">Lihat laporan publik</Link>
          <button className="font-semibold text-primary underline" onClick={onSelesai}>Tutup</button>
        </div>
        <p className="text-[12px] text-muted">Untuk kepala desa, rumah sakit, atau grup resmi: buka laporan publik lalu tekan "Bagikan ke WhatsApp".</p>
      </div>
    );
  }

  const bisaKirim = yakin && dipilih.size > 0 && catatan.trim().length >= 10 && !setujui.isPending;

  return (
    <div className="space-y-4 border-t border-line px-4 py-4">
      <div className="grid gap-3 lg:grid-cols-2">
        <div className="rounded-xl border border-line bg-[#F5F8FB] p-3">
          <div className="text-[11px] font-bold text-muted">KUTIPAN PVMBG (TERBARU, APA ADANYA)</div>
          <p className="mt-1 whitespace-pre-line text-[14px] leading-6 text-tinta">{draf.kutipan_pvmbg}</p>
        </div>
        <div className="rounded-xl border border-line bg-white p-3">
          <div className="text-[11px] font-bold text-muted">SEBELUMNYA</div>
          <p className="mt-1 whitespace-pre-line text-[13px] leading-6 text-tinta-2">{draf.kutipan_lama}</p>
        </div>
      </div>
      {draf.ringkasan?.length ? (
        <div className="text-[13px] text-tinta-2">
          <span className="font-semibold text-tinta">Yang berubah</span> <span className="text-muted">(informasi turunan Lensa)</span>
          <ul className="mt-1 list-disc space-y-0.5 pl-5">{draf.ringkasan.map((r: string, i: number) => <li key={i}>{r}</li>)}</ul>
        </div>
      ) : null}

      <div>
        <div className="text-[13px] font-semibold text-tinta">Desa yang diberi tahu ({dipilih.size})</div>
        <p className="text-[12px] text-muted">Hanya warga, kepala desa, atau fasilitas yang mengikuti desa ini yang menerima notifikasi.</p>
        {desa.length === 0 ? <p className="mt-2 text-[13px] text-tinta-2">Belum ada desa usulan (desa di sekitar gunung ini belum punya titik di data Lensa). Tambahkan lewat pencarian.</p> : (
          <ul className="mt-2 grid max-h-[220px] gap-1 overflow-y-auto sm:grid-cols-2">
            {desa.map((x) => (
              <li key={x.kode}><label className="flex items-start gap-2 rounded-lg px-2 py-1 text-[13px] hover:bg-pasir">
                <input type="checkbox" checked={dipilih.has(x.kode)} onChange={() => ubahPilih(x.kode)} className="mt-0.5" />
                <span><span className="font-semibold text-tinta">{x.nama}</span> <span className="text-muted">{x.kecamatan ? `Kec. ${x.kecamatan} · ` : ""}{x.alasan}</span></span>
              </label></li>
            ))}
          </ul>
        )}
        <form className="mt-2 flex flex-wrap gap-2" onSubmit={(e) => { e.preventDefault(); setQ(cari.trim()); }}>
          <label htmlFor={`tambah-desa-${draf.id}`} className="sr-only">Tambah desa</label>
          <input id={`tambah-desa-${draf.id}`} value={cari} onChange={(e) => setCari(e.target.value)} placeholder="Tambah desa: nama desa, boleh dengan kabupaten" className="min-w-0 flex-1 rounded-xl border border-line px-3 py-2 text-[15px]" />
          <button className="btn-kedua !min-h-[40px]"><Search className="h-4 w-4" />Cari</button>
        </form>
        {q.length >= 3 ? (hasil.isLoading ? <Loading label="Mencari…" /> : (
          <ul className="mt-1 divide-y divide-garis rounded-xl border border-line">
            {baris.slice(0, 6).map((r) => <li key={r.kode}><button type="button" className="w-full px-3 py-2 text-left text-[13px] hover:bg-pasir" onClick={() => tambah(r)}><b>{r.nama}</b> · Kec. {r.kecamatan}, {r.kabupaten}</button></li>)}
            {baris.length === 0 ? <li className="px-3 py-2 text-[13px] text-muted">Desa tidak ditemukan.</li> : null}
          </ul>
        )) : null}
      </div>

      <label className="block"><span className="mb-1 block text-xs font-semibold text-muted">Catatan {instansi} untuk warga (wajib)</span>
        <textarea value={catatan} maxLength={1500} rows={4} onChange={(e) => setCatatan(e.target.value)} placeholder="Arahan BPBD: titik kumpul yang sudah ditetapkan BPBD, posko dan nomor kontak, jalur yang ditutup, apa yang perlu disiapkan warga." className="w-full rounded-xl border border-line px-3 py-2 text-[15px]" /></label>
      <p className="text-[12px] text-muted">Catatan tampil dengan label "Catatan {instansi}", terpisah dari kutipan PVMBG. Lensa tidak menambah atau mengubah isinya. Hanya desa di wilayah {sesiAdmin()?.kabupaten || "instansi Anda"} yang bisa dipilih.</p>

      <label className="flex items-start gap-2 text-[14px] text-tinta">
        <input type="checkbox" checked={yakin} onChange={(e) => setYakin(e.target.checked)} className="mt-1" />
        Saya sudah membaca kutipan PVMBG di atas dan menyetujui laporan ini dikirim ke pengikut {dipilih.size} desa yang dipilih.
      </label>
      <div className="flex flex-wrap items-center gap-2">
        <button className="btn-utama" disabled={!bisaKirim} onClick={() => setujui.mutate()}><Send className="h-4 w-4" />{setujui.isPending ? "Mengirim…" : "Setujui dan kirim"}</button>
        <button className="btn-kedua" onClick={() => setTolak(!tolak)}><X className="h-4 w-4" />Tolak</button>
        {!pushAktif ? <span className="text-[12px] text-muted">Web Push mati di server: pengikut melihatnya di riwayat aplikasi.</span> : null}
      </div>
      {setujui.isError ? <p className="text-[13px] text-[#9A3412]">{(setujui.error as Error).message}</p> : null}
      {tolak ? (
        <form className="flex flex-wrap gap-2" onSubmit={(e) => { e.preventDefault(); tolakM.mutate(); }}>
          <input value={alasan} onChange={(e) => setAlasan(e.target.value)} minLength={3} maxLength={500} required placeholder="Alasan menolak (tercatat di log audit)" aria-label="Alasan menolak" className="min-w-0 flex-1 rounded-xl border border-line px-3 py-2 text-[15px]" />
          <button className="btn-kedua !min-h-[40px]" disabled={tolakM.isPending}>Tolak draf</button>
        </form>
      ) : null}
    </div>
  );
}
