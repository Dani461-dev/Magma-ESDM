import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { BadgeCheck, BellPlus, Check } from "lucide-react";
import { ambilTinjauan, bacaTempat, cocokkanDesa, ikutiTempat, MAKS_TEMPAT } from "../lib/ikuti";
import { formatDate } from "../lib/format";

/**
 * Tombol "Ikuti tempat ini" dan tanda "Ditinjau BPBD" di Lembar Desa.
 * Titik dicocokkan ke kode desa; koordinat tidak disimpan di server.
 */
export function IkutiTempat({ lat, lon, nama, kabupaten, sorot }: { lat: number; lon: number; nama?: string; kabupaten?: string; sorot?: boolean }) {
  const cocok = useQuery({
    queryKey: ["ikuti-cocokkan", lat, lon, nama, kabupaten],
    queryFn: () => cocokkanDesa({ lat, lon, nama, kabupaten }),
    staleTime: 600_000,
    retry: false,
  });
  const desa = cocok.data?.desa;
  const tinjauan = useQuery({
    queryKey: ["tinjauan", desa?.kode],
    queryFn: () => ambilTinjauan([desa.kode]),
    enabled: Boolean(desa?.kode),
    retry: false,
  });
  const status = desa ? tinjauan.data?.status?.[desa.kode] : null;

  const [diikuti, setDiikuti] = useState(false);
  const [buka, setBuka] = useState(false);
  const [namaSendiri, setNamaSendiri] = useState("");
  const [galat, setGalat] = useState<string | null>(null);

  useEffect(() => {
    const cek = () => setDiikuti(Boolean(desa && bacaTempat().some((t) => t.kode === desa.kode)));
    cek();
    window.addEventListener("lensa-tempat-berubah", cek);
    return () => window.removeEventListener("lensa-tempat-berubah", cek);
  }, [desa]);

  if (cocok.isLoading) return null;
  if (cocok.isError || !desa) {
    return (
      <p className="rounded-xl bg-embun px-4 py-3 text-[13px] leading-5 text-tinta-2 print:hidden">
        Tempat ini belum bisa diikuti karena titiknya belum cocok dengan satu desa di data Lensa. Pilih desa lewat menu provinsi, kabupaten, kecamatan, desa, lalu coba lagi.
      </p>
    );
  }

  const simpan = async () => {
    setGalat(null);
    try {
      await ikutiTempat({
        kode: desa.kode,
        namaSendiri: namaSendiri.trim() || `Desa ${desa.nama}`,
        namaDesa: desa.nama,
        kecamatan: desa.kecamatan,
        kabupaten: desa.kabupaten,
        lat,
        lon,
      });
      setBuka(false);
    } catch (e) {
      setGalat(e instanceof Error ? e.message : "Tempat belum bisa diikuti.");
    }
  };

  return (
    <div className={sorot ? "h-full space-y-2 rounded-2xl border border-[#FDBA74] bg-[#FFF7ED] p-4 print:hidden" : "space-y-2 print:hidden"}>
      {sorot ? <div className="text-[15px] font-extrabold text-tinta">Dapatkan kabar untuk desa ini</div> : null}
      {status ? (
        <div className="inline-flex items-center gap-2 rounded-xl border border-[#BFD3E8] bg-[#EEF4FB] px-3 py-2 text-[14px] text-tinta">
          <BadgeCheck className="h-4 w-4 text-primary" />
          Lembar Desa {desa.nama} telah ditinjau BPBD {String(status.kabupaten || "").replace(/^Kabupaten /, "")}, {formatDate(status.disetujui)}.
        </div>
      ) : null}
      <div className="flex flex-wrap items-center gap-x-3 gap-y-2">
        {diikuti ? (
          <>
            <span className="inline-flex items-center gap-2 rounded-xl border border-line bg-white px-4 py-2.5 text-sm font-semibold text-ink"><Check className="h-4 w-4 text-primary" />Anda mengikuti Desa {desa.nama}</span>
            <Link to="/app/ikuti" className="text-sm font-semibold text-primary underline">Tempat yang saya ikuti</Link>
          </>
        ) : buka ? (
          <form className="flex flex-wrap items-center gap-2" onSubmit={(e) => { e.preventDefault(); void simpan(); }}>
            <label htmlFor="nama-tempat" className="text-sm text-muted">Beri nama tempat ini</label>
            <input id="nama-tempat" value={namaSendiri} maxLength={40} onChange={(e) => setNamaSendiri(e.target.value)} placeholder={`Mis. Rumah, Rumah Ibu (Desa ${desa.nama})`} className="min-w-[220px] rounded-xl border border-line bg-white px-3 py-2.5 text-[16px]" />
            <button type="submit" className="btn-utama">Simpan</button>
            <button type="button" className="btn-kedua" onClick={() => setBuka(false)}>Batal</button>
          </form>
        ) : (
          <button type="button" className={sorot
            ? "inline-flex items-center gap-2 rounded-xl bg-[#FF7A1A] px-5 py-3 text-sm font-bold text-tinta shadow-[0_10px_20px_-10px_rgba(255,122,26,.8)] hover:bg-[#F06A0A]"
            : "inline-flex items-center gap-2 rounded-xl border border-line bg-white px-4 py-2.5 text-sm font-semibold text-ink hover:bg-[#EFF3F8]"} onClick={() => setBuka(true)}>
            <BellPlus className={sorot ? "h-4 w-4" : "h-4 w-4 text-primary"} />Ikuti tempat ini
          </button>
        )}
        {!diikuti ? (
          <span className="text-[12px] text-muted">
            Desa {desa.nama}{desa.cara === "terdekat" ? ` (desa terdekat, ±${desa.jarak_km} km)` : ""}. Anda diberi tahu hanya setelah BPBD meninjau Lembar Desa ini. Maksimal {MAKS_TEMPAT} tempat; daftar dan namanya disimpan di perangkat ini saja.
          </span>
        ) : null}
      </div>
      {galat ? <div className="text-[13px] text-[#9A3412]">{galat}</div> : null}
    </div>
  );
}
