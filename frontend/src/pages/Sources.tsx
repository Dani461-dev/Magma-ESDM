import { useQuery } from "@tanstack/react-query";
import { api } from "../lib/api";
import { PageHeader } from "../components/ui";

const ENDPOINTS = [
  ["Auth", "POST /api/login/stakeholder (server-side)"],
  ["Gunung api", "/api/v2/volcano/list · /list/status · /list/status-date"],
  ["VAR", "/api/v2/volcano/var · /var/{code} · /var/{code}/{noticenumber} · /var/filter"],
  ["Gerakan tanah", "/api/v2/ground-movement · /latest · /filter · /{id}"],
  ["Gempa & tsunami", "/api/v2/earthquake-tsunami · /latest · /filter · /{id}"],
  ["Wilayah", "/api/v2/area/provinces · /{id}/cities · /cities/{id}/districts"],
  ["Dasbor", "/api/v2/geohazard-dashboard/gunung-api · /rektek · /statistics"],
  ["Beranda & rilis", "/api/v2/home/esdm · /api/v2/press-release"],
  ["CAP (publik)", "/api/public/cap/feed · /ven/{uuid} · /vona/{notice} · /vona/latest/{id}"],
  ["Geospasial (publik)", "/api/public/geohazard/my-location · WMS GetMap/GetFeatureInfo/GetLegendGraphic"],
];

export function Sources() {
  const health = useQuery({ queryKey: ["health"], queryFn: api.health, retry: 0 });

  return (
    <div className="stack">
      <PageHeader
        eyebrow="Sumber & kepatuhan"
        title="Tentang data di Lensa"
        description="Semua data kebencanaan berasal dari MAGMA Indonesia, PVMBG. Informasi turunan Lensa diberi label tersendiri."
      />

      <div className="card stack">
        <h2 className="h2">Sumber resmi</h2>
        <div className="stack" style={{ gap: 8 }}>
          <a className="btn sm" href="https://magma.esdm.go.id" target="_blank" rel="noreferrer">
            magma.esdm.go.id
          </a>
          <a className="btn sm" href="https://vsi.esdm.go.id" target="_blank" rel="noreferrer">
            vsi.esdm.go.id (MAGMA Open API v2)
          </a>
        </div>
        <div className="compliance">
          <strong>Sumber: MAGMA Indonesia, PVMBG</strong>
          <span className="disc">
            Aplikasi ini bukan kanal peringatan resmi PVMBG. Status, tingkat aktivitas, potensi,
            dan rekomendasi ditampilkan apa adanya tanpa diubah atau diprediksi ulang.
          </span>
        </div>
      </div>

      <div className="card stack">
        <h2 className="h2">Kepatuhan teknis</h2>
        <ul className="stack" style={{ gap: 8, paddingLeft: 18 }}>
          <li className="small muted">
            Kredensial dan token hanya berada di server (environment variable). Tidak pernah dikirim
            ke aplikasi klien.
          </li>
          <li className="small muted">
            Login sekali lalu token dipakai ulang; batas 1 login sukses/jam dan pembatas internal
            40 permintaan/menit.
          </li>
          <li className="small muted">
            Semua respons di-cache ke SQLite dengan waktu ambil; data kedaluwarsa ditandai, tidak
            ditampilkan sebagai kondisi terkini.
          </li>
          <li className="small muted">
            Teks dari API di-escape/ dijadikan teks sebelum ditampilkan (anti-XSS). Informasi
            turunan (ekstraksi, versi, diff) diberi label "Informasi turunan Lensa".
          </li>
          <li className="small muted">
            Lensa tidak menarik tile WMS secara massal dan tidak menerbitkan ulang CAP.
          </li>
        </ul>
      </div>

      <div className="card stack">
        <h2 className="h2">Endpoint yang dipakai</h2>
        <div className="stack" style={{ gap: 6 }}>
          {ENDPOINTS.map(([label, path]) => (
            <div key={label} className="between" style={{ gap: 10 }}>
              <strong className="small">{label}</strong>
              <span className="tiny mono muted" style={{ textAlign: "right" }}>
                {path}
              </span>
            </div>
          ))}
        </div>
      </div>

      <div className="card stack">
        <h2 className="h2">Status backend</h2>
        {health.isLoading ? (
          <span className="small muted">Memeriksa…</span>
        ) : health.isError ? (
          <span className="small muted">
            Backend belum dapat dihubungi. Pastikan server berjalan dan `VITE_API_BASE_URL`
            diatur.
          </span>
        ) : (
          <dl className="kv">
            <dt>Terhubung</dt>
            <dd>{health.data?.ok ? "Ya" : "Tidak"}</dd>
            <dt>Sumber</dt>
            <dd>{health.data?.source}</dd>
            <dt>Kredensial</dt>
            <dd>
              {String(
                (health.data?.auth as Record<string, unknown> | undefined)?.hasCredentials ?? "Tidak tersedia",
              )}
            </dd>
            <dt>Token valid</dt>
            <dd>
              {String(
                (health.data?.auth as Record<string, unknown> | undefined)?.tokenValid ?? "Tidak tersedia",
              )}
            </dd>
          </dl>
        )}
      </div>

      <p className="tiny muted">
        Dibangun untuk MAGMA API Hackathon 2026. Kode sumber menggunakan komponen open source.
        Penggunaan asisten AI didokumentasikan di repositori.
      </p>
    </div>
  );
}
