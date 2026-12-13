import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "../lib/api";

export type TitikWilayah = { lat: number; lon: number; tingkat: "desa" | "kecamatan" | "kabupaten"; resmi: boolean; catatan: string; desa: string; kecamatan?: string; kabupaten?: string };

type Opsi = { nama: string; kode?: string; ada_titik?: number };

function Pilih({ label, value, onChange, opsi, disabled, memuat, kosong }: {
  label: string; value: string; onChange: (v: string) => void; opsi: Opsi[]; disabled: boolean; memuat: boolean; kosong: string;
}) {
  return (
    <label className="block text-[14px] font-medium text-batu">
      {label}
      <select
        className="mt-1 w-full rounded-[14px] border border-garis bg-white px-3 py-2.5 text-[15px] text-tinta disabled:bg-pasir disabled:text-batu"
        value={value}
        disabled={disabled}
        onChange={(e) => onChange(e.target.value)}
      >
        <option value="">{disabled ? kosong : memuat ? "Memuat…" : `Pilih ${label.toLowerCase()}`}</option>
        {opsi.map((o) => <option key={o.kode || o.nama} value={o.kode || o.nama}>{o.nama}</option>)}
      </select>
    </label>
  );
}

/**
 * Menu bertingkat provinsi, kabupaten/kota, kecamatan, desa. Warga tidak perlu tahu koordinat:
 * setelah desa dipilih, titiknya diminta dari server (titik acuan desa, atau perkiraan OpenStreetMap).
 */
export function PilihWilayah({ onTitik, tombol = "Cek desa ini" }: { onTitik: (t: TitikWilayah) => void; tombol?: string }) {
  const [prov, setProv] = useState("");
  const [kab, setKab] = useState("");
  const [kec, setKec] = useState("");
  const [desa, setDesa] = useState("");
  const [mencari, setMencari] = useState(false);
  const [pesan, setPesan] = useState<string | null>(null);

  const q = (tingkat: string, aktif: boolean, kunci: unknown[], params: Record<string, string>) =>
    useQuery({ queryKey: ["wilayah", tingkat, ...kunci], queryFn: () => api.wilayah({ tingkat, ...params }), enabled: aktif, staleTime: 3_600_000 });
  const qProv = q("provinsi", true, [], {});
  const qKab = q("kabupaten", !!prov, [prov], { provinsi: prov });
  const qKec = q("kecamatan", !!kab, [prov, kab], { provinsi: prov, kabupaten: kab });
  const qDesa = q("desa", !!kec, [prov, kab, kec], { provinsi: prov, kabupaten: kab, kecamatan: kec });
  const opsi = (r: any): Opsi[] => r.data?.data?.pilihan ?? [];

  useEffect(() => { setKab(""); setKec(""); setDesa(""); }, [prov]);
  useEffect(() => { setKec(""); setDesa(""); }, [kab]);
  useEffect(() => { setDesa(""); }, [kec]);

  async function cek() {
    if (!desa) return;
    setMencari(true);
    setPesan(null);
    try {
      const res: any = await api.wilayahTitik(desa);
      const d = res.data;
      if (!d?.ditemukan) { setPesan(d?.pesan || "Titik wilayah ini belum bisa dicari. Klik langsung di peta."); return; }
      onTitik(d as TitikWilayah);
    } catch (e: any) {
      setPesan(e?.message || "Gagal mencari titik wilayah. Coba lagi.");
    } finally {
      setMencari(false);
    }
  }

  return (
    <div className="space-y-3">
      <Pilih label="Provinsi" value={prov} onChange={setProv} opsi={opsi(qProv)} disabled={false} memuat={qProv.isLoading} kosong="" />
      <Pilih label="Kabupaten/Kota" value={kab} onChange={setKab} opsi={opsi(qKab)} disabled={!prov} memuat={qKab.isLoading} kosong="Pilih provinsi dulu" />
      <Pilih label="Kecamatan" value={kec} onChange={setKec} opsi={opsi(qKec)} disabled={!kab} memuat={qKec.isLoading} kosong="Pilih kabupaten dulu" />
      <Pilih label="Desa/Kelurahan" value={desa} onChange={setDesa} opsi={opsi(qDesa)} disabled={!kec} memuat={qDesa.isLoading} kosong="Pilih kecamatan dulu" />
      <button type="button" className="btn-utama w-full" disabled={!desa || mencari} onClick={cek}>{mencari ? "Mencari titik desa…" : tombol}</button>
      {pesan ? <div className="text-[14px] text-hutan">{pesan}</div> : null}
    </div>
  );
}
