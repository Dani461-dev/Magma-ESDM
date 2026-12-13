import { MessageCircle } from "lucide-react";

/**
 * Membuka WhatsApp dengan pesan yang sudah terisi. Pengguna sendiri yang memilih penerima dan menekan kirim:
 * Lensa tidak mengirim pesan, tidak memakai API berbayar, dan tidak menyimpan nomor.
 */
export function BagikanWhatsApp({ pesan, catatan, sorot }: { pesan: string; catatan?: string; sorot?: boolean }) {
  const href = `https://wa.me/?text=${encodeURIComponent(pesan)}`;
  return (
    <div className={sorot ? "flex h-full flex-col items-start gap-2 rounded-2xl border border-[#86EFAC] bg-[#F0FDF4] p-4 print:hidden" : "flex flex-wrap items-center gap-x-3 gap-y-1 print:hidden"}>
      {sorot ? <div className="text-[15px] font-extrabold text-tinta">Kabari keluarga dan tetangga</div> : null}
      <a
        href={href}
        target="_blank"
        rel="noreferrer"
        className={sorot
          ? "inline-flex items-center gap-2 rounded-xl bg-[#15803D] px-5 py-3 text-sm font-bold text-white shadow-[0_10px_20px_-10px_rgba(21,128,61,.7)] hover:bg-[#166534]"
          : "inline-flex items-center gap-2 rounded-xl border border-line bg-white px-4 py-2.5 text-sm font-semibold text-ink hover:bg-[#EFF6FF]"}
      >
        <MessageCircle className={sorot ? "h-4 w-4" : "h-4 w-4 text-primary"} />
        Bagikan ke WhatsApp
      </a>
      <span className="text-[12px] text-muted">
        {catatan || "Anda sendiri yang memilih grup atau orang penerimanya. Lensa tidak mengirim pesan dan tidak menyimpan nomor."}
      </span>
    </div>
  );
}

export const PENUTUP_PESAN =
  "Sumber: MAGMA Indonesia, PVMBG. Lensa MAGMA bukan kanal peringatan resmi PVMBG. Informasi terkini: https://magma.esdm.go.id";
