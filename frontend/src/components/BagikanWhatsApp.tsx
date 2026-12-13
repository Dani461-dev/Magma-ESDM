import { MessageCircle } from "lucide-react";

/**
 * Membuka WhatsApp dengan pesan yang sudah terisi. Pengguna sendiri yang memilih penerima dan menekan kirim:
 * Lensa tidak mengirim pesan, tidak memakai API berbayar, dan tidak menyimpan nomor.
 */
export function BagikanWhatsApp({ pesan, catatan }: { pesan: string; catatan?: string }) {
  const href = `https://wa.me/?text=${encodeURIComponent(pesan)}`;
  return (
    <div className="flex flex-wrap items-center gap-x-3 gap-y-1 print:hidden">
      <a
        href={href}
        target="_blank"
        rel="noreferrer"
        className="inline-flex items-center gap-2 rounded-xl border border-line bg-white px-4 py-2.5 text-sm font-semibold text-ink hover:bg-[#F2F5EE]"
      >
        <MessageCircle className="h-4 w-4 text-primary" />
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
