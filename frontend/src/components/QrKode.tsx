import { useEffect, useState } from "react";
import QRCode from "qrcode";

/** QR ke versi terkini untuk lembar cetak. Dibuat di browser, tanpa layanan luar. */
export function QrKode({ url, ukuran = 96 }: { url: string; ukuran?: number }) {
  const [svg, setSvg] = useState("");
  useEffect(() => {
    let batal = false;
    QRCode.toString(url, { type: "svg", margin: 1, errorCorrectionLevel: "M", color: { dark: "#10263E", light: "#FFFFFF" } })
      .then((s) => { if (!batal) setSvg(s); })
      .catch(() => { if (!batal) setSvg(""); });
    return () => { batal = true; };
  }, [url]);
  return (
    <div className="flex items-start gap-3">
      {svg ? <div role="img" aria-label="Kode QR ke versi terkini lembar ini" style={{ width: ukuran, height: ukuran }} className="shrink-0" dangerouslySetInnerHTML={{ __html: svg }} /> : null}
      <div className="text-[11px] leading-snug text-hutan">
        <div className="font-semibold">Pindai untuk versi terkini</div>
        <div className="mt-1 max-w-[30ch] break-all font-mono text-[10px] text-batu">{url}</div>
      </div>
    </div>
  );
}
