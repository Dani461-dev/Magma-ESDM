import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, Copy, KeyRound, UserPlus } from "lucide-react";
import { Card, CardBody, SectionTitle, Loading, ErrorBox } from "../../components/ui";
import { admin, SesiBerakhir, type SesiAdmin } from "../../lib/admin";
import { formatWib } from "../../lib/format";

/** Wajib setelah akun dibuat atau di-reset: kata sandi sementara harus diganti sebelum dashboard terbuka. */
export function GantiSandi({ sesi, onSelesai, onBerakhir }: { sesi: SesiAdmin; onSelesai: () => void; onBerakhir: () => void }) {
  const [lama, setLama] = useState("");
  const [baru, setBaru] = useState("");
  const [ulang, setUlang] = useState("");
  const ganti = useMutation({
    mutationFn: () => admin.gantiSandi(lama, baru),
    onSuccess: onSelesai,
    onError: (e) => { if (e instanceof SesiBerakhir) onBerakhir(); },
  });
  const beda = ulang.length > 0 && baru !== ulang;
  return (
    <Card className="max-w-md"><CardBody>
      <SectionTitle title="Buat kata sandi Anda sendiri" sub={`Halo ${sesi.nama}. Kata sandi sementara dari koordinator hanya untuk masuk pertama kali.`} />
      <form className="space-y-3" onSubmit={(e) => { e.preventDefault(); if (!beda) ganti.mutate(); }}>
        <label className="block"><span className="mb-1 block text-xs font-semibold text-muted">Kata sandi sementara</span>
          <input required type="password" autoComplete="current-password" value={lama} onChange={(e) => setLama(e.target.value)} className="w-full rounded-xl border border-line px-3 py-2.5 text-[16px]" /></label>
        <label className="block"><span className="mb-1 block text-xs font-semibold text-muted">Kata sandi baru (minimal 10 karakter)</span>
          <input required minLength={10} type="password" autoComplete="new-password" value={baru} onChange={(e) => setBaru(e.target.value)} className="w-full rounded-xl border border-line px-3 py-2.5 text-[16px]" /></label>
        <label className="block"><span className="mb-1 block text-xs font-semibold text-muted">Ulangi kata sandi baru</span>
          <input required type="password" autoComplete="new-password" value={ulang} onChange={(e) => setUlang(e.target.value)} className="w-full rounded-xl border border-line px-3 py-2.5 text-[16px]" /></label>
        {beda ? <p className="text-[13px] text-[#9A3412]">Kedua kata sandi baru belum sama.</p> : null}
        {ganti.isError ? <p className="text-[13px] text-[#9A3412]">{(ganti.error as Error).message}</p> : null}
        <button className="btn-utama w-full" disabled={ganti.isPending || beda}><KeyRound className="h-4 w-4" />{ganti.isPending ? "Menyimpan…" : "Simpan dan buka dashboard"}</button>
      </form>
    </CardBody></Card>
  );
}

/** Kata sandi sementara hanya tampil sekali; server hanya menyimpan hash-nya. */
function SandiSementara({ username, sandi, onTutup }: { username: string; sandi: string; onTutup: () => void }) {
  const [tersalin, setTersalin] = useState(false);
  return (
    <div className="rounded-xl border border-[#BFD3E8] bg-[#EEF4FB] px-4 py-3 text-[14px] text-tinta" role="status">
      <div>Kata sandi sementara untuk <b>{username}</b>:</div>
      <div className="mt-1 flex flex-wrap items-center gap-2">
        <code className="rounded-lg bg-white px-3 py-1.5 text-[17px] font-bold tracking-wider">{sandi}</code>
        <button type="button" className="btn-kedua !min-h-[40px]" onClick={() => { void navigator.clipboard?.writeText(sandi); setTersalin(true); }}>
          {tersalin ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />}{tersalin ? "Tersalin" : "Salin"}
        </button>
        <button type="button" className="text-sm font-semibold text-primary underline" onClick={onTutup}>Sudah saya catat</button>
      </div>
      <p className="mt-2 text-[12px] text-tinta-2">Berikan kepada pegawai yang bersangkutan lewat jalur yang aman. Kata sandi ini tidak bisa ditampilkan lagi, dan wajib diganti saat masuk pertama.</p>
    </div>
  );
}

export function KelolaPetugas({ sesi, onBerakhir }: { sesi: SesiAdmin; onBerakhir: () => void }) {
  const qc = useQueryClient();
  const tangani = (e: unknown) => { if (e instanceof SesiBerakhir) onBerakhir(); };
  const daftar = useQuery({ queryKey: ["admin-petugas"], queryFn: () => admin.daftarPetugas().catch((e) => { tangani(e); throw e; }) });
  const segarkan = () => { qc.invalidateQueries({ queryKey: ["admin-petugas"] }); qc.invalidateQueries({ queryKey: ["admin-audit"] }); };

  const [nama, setNama] = useState("");
  const [username, setUsername] = useState("");
  const [peran, setPeran] = useState<"petugas" | "koordinator">("petugas");
  const [sandi, setSandi] = useState<{ username: string; sandi: string } | null>(null);

  const tambah = useMutation({
    mutationFn: () => admin.tambahPetugas({ nama: nama.trim(), username: username.trim().toLowerCase(), peran }),
    onSuccess: (r) => { setSandi({ username: r.data.username, sandi: r.data.sandi_sementara }); setNama(""); setUsername(""); setPeran("petugas"); segarkan(); },
    onError: tangani,
  });
  const aktif = useMutation({ mutationFn: (v: { id: number; aktif: boolean }) => admin.aktifPetugas(v.id, v.aktif), onSuccess: segarkan, onError: tangani });
  const reset = useMutation({
    mutationFn: (id: number) => admin.resetSandiPetugas(id),
    onSuccess: (r) => { setSandi({ username: r.data.username, sandi: r.data.sandi_sementara }); segarkan(); },
    onError: tangani,
  });
  const galat = (tambah.error || aktif.error || reset.error) as Error | null;

  return (
    <Card className="xl:col-span-2"><CardBody className="space-y-4">
      <SectionTitle title={`Petugas ${sesi.instansi}`} sub="Semua pegawai di sini memakai satu dashboard. Tiap tindakan tercatat atas nama masing-masing." />
      {sandi ? <SandiSementara username={sandi.username} sandi={sandi.sandi} onTutup={() => setSandi(null)} /> : null}
      {daftar.isLoading ? <Loading /> : daftar.isError ? <ErrorBox error={daftar.error} /> : (
        <ul className="divide-y divide-garis rounded-xl border border-line bg-white">
          {daftar.data!.data.hasil.map((a) => {
            const saya = a.username === sesi.username;
            return (
              <li key={a.id} className="flex flex-wrap items-center justify-between gap-3 px-4 py-3">
                <div className="min-w-0">
                  <div className="font-semibold text-tinta">
                    {a.nama} <span className="font-normal text-muted">@{a.username}</span>
                    {saya ? <span className="ml-2 rounded-full bg-[#EEF4FB] px-2 py-0.5 text-[11px] font-semibold text-primary">Anda</span> : null}
                    {a.peran === "koordinator" ? <span className="ml-2 rounded-full bg-primary px-2 py-0.5 text-[11px] font-semibold text-white">Koordinator</span> : null}
                    {!a.aktif ? <span className="ml-2 rounded-full bg-[#FBEFEA] px-2 py-0.5 text-[11px] font-semibold text-[#9A3412]">Nonaktif</span> : null}
                    {a.aktif && a.wajib_ganti ? <span className="ml-2 rounded-full bg-[#FDF3D7] px-2 py-0.5 text-[11px] font-semibold text-[#7A5B00]">Belum ganti kata sandi</span> : null}
                  </div>
                  <div className="text-[13px] text-muted">{a.terakhir_masuk ? `Terakhir masuk ${formatWib(a.terakhir_masuk)}` : "Belum pernah masuk"}</div>
                </div>
                {saya ? null : (
                  <div className="flex flex-wrap gap-2">
                    <button className="rounded-xl border border-line px-3 py-2 text-sm text-ink hover:bg-[#EFF3F8]" disabled={reset.isPending}
                      onClick={() => { if (window.confirm(`Reset kata sandi ${a.nama}? ${a.nama} akan keluar dari semua perangkat dan harus membuat kata sandi baru.`)) reset.mutate(a.id); }}>Reset kata sandi</button>
                    <button className="rounded-xl border border-line px-3 py-2 text-sm text-ink hover:bg-[#EFF3F8]" disabled={aktif.isPending}
                      onClick={() => aktif.mutate({ id: a.id, aktif: !a.aktif })}>{a.aktif ? "Nonaktifkan" : "Aktifkan lagi"}</button>
                  </div>
                )}
              </li>
            );
          })}
        </ul>
      )}
      <form className="space-y-3 rounded-xl border border-line bg-[#F5F8FB] p-4" onSubmit={(e) => { e.preventDefault(); tambah.mutate(); }}>
        <div className="text-[13px] font-semibold text-tinta">Tambah petugas</div>
        <div className="grid gap-3 md:grid-cols-4">
          <label className="block"><span className="mb-1 block text-xs font-semibold text-muted">Nama</span>
            <input required minLength={2} maxLength={80} value={nama} onChange={(e) => setNama(e.target.value)} placeholder="Nama lengkap" className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-[15px]" /></label>
          <label className="block"><span className="mb-1 block text-xs font-semibold text-muted">Nama pengguna</span>
            <input required pattern="[a-z0-9._]{3,32}" title="3-32 karakter: huruf kecil, angka, titik, garis bawah" value={username} onChange={(e) => setUsername(e.target.value.toLowerCase())} placeholder="mis. siti.aminah" className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-[15px]" /></label>
          <label className="block"><span className="mb-1 block text-xs font-semibold text-muted">Peran</span>
            <select value={peran} onChange={(e) => setPeran(e.target.value as "petugas" | "koordinator")} className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-[15px]">
              <option value="petugas">Petugas (meninjau dan menyetujui)</option>
              <option value="koordinator">Koordinator (juga mengelola akun)</option>
            </select></label>
          <div className="flex items-end"><button className="btn-utama w-full !min-h-[46px]" disabled={tambah.isPending}><UserPlus className="h-4 w-4" />{tambah.isPending ? "Membuat…" : "Buat akun"}</button></div>
        </div>
        <p className="text-[12px] text-muted">Sistem membuat kata sandi sementara. Tidak ada pendaftaran mandiri: akun hanya dibuat oleh koordinator.</p>
      </form>
      {galat ? <p className="text-[13px] text-[#9A3412]">{galat.message}</p> : null}
    </CardBody></Card>
  );
}
