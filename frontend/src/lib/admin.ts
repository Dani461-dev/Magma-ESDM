import { API_BASE } from "./api";

/**
 * Klien Admin BPBD. Token sesi disimpan di sessionStorage (hilang saat tab ditutup) dan
 * dikirim sebagai header Authorization, bukan cookie, jadi tidak rentan CSRF.
 */
const KUNCI = "lensa.admin.sesi";

export type SesiAdmin = {
  token: string; petugas: string; nama: string; username: string; instansi: string; kabupaten: string;
  peran: "koordinator" | "petugas"; wajib_ganti: boolean; kedaluwarsa: string;
};
export type AkunPetugas = { id: number; username: string; nama: string; peran: "koordinator" | "petugas"; aktif: boolean; wajib_ganti: boolean; terakhir_masuk: string | null };

export function sesiAdmin(): SesiAdmin | null {
  try {
    const s = JSON.parse(sessionStorage.getItem(KUNCI) || "null") as SesiAdmin | null;
    if (!s || new Date(s.kedaluwarsa).getTime() < Date.now()) return null;
    return s;
  } catch {
    return null;
  }
}

function hapusSesi() {
  sessionStorage.removeItem(KUNCI);
}

export class SesiBerakhir extends Error {}

async function panggil<T>(path: string, init: RequestInit = {}): Promise<T> {
  const s = sesiAdmin();
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      Accept: "application/json",
      "Content-Type": "application/json",
      ...(s ? { Authorization: `Bearer ${s.token}` } : {}),
    },
  });
  const body = await res.json().catch(() => null);
  if (res.status === 401 && path !== "/api/admin/masuk") {
    hapusSesi();
    throw new SesiBerakhir((body && body.detail) || "Sesi berakhir. Silakan masuk lagi.");
  }
  if (!res.ok) throw new Error((body && (body.detail || body.message)) || `Permintaan gagal (HTTP ${res.status})`);
  return body as T;
}

export const admin = {
  status: () => panggil<{ data: { aktif: boolean; push_aktif: boolean } }>("/api/admin/status"),
  masuk: async (username: string, password: string) => {
    const r = await panggil<{ data: SesiAdmin }>("/api/admin/masuk", { method: "POST", body: JSON.stringify({ username, password }) });
    sessionStorage.setItem(KUNCI, JSON.stringify(r.data));
    return r.data;
  },
  gantiSandi: async (sandi_lama: string, sandi_baru: string) => {
    await panggil("/api/admin/ganti-sandi", { method: "POST", body: JSON.stringify({ sandi_lama, sandi_baru }) });
    const s = sesiAdmin();
    if (s) sessionStorage.setItem(KUNCI, JSON.stringify({ ...s, wajib_ganti: false }));
  },
  daftarPetugas: () => panggil<{ data: { hasil: AkunPetugas[] } }>("/api/admin/petugas"),
  tambahPetugas: (body: { nama: string; username: string; peran: "petugas" | "koordinator" }) =>
    panggil<{ data: { id: number; username: string; sandi_sementara: string } }>("/api/admin/petugas", { method: "POST", body: JSON.stringify(body) }),
  aktifPetugas: (id: number, aktif: boolean) => panggil<{ data: unknown }>(`/api/admin/petugas/${id}/aktif`, { method: "POST", body: JSON.stringify({ aktif }) }),
  resetSandiPetugas: (id: number) => panggil<{ data: { id: number; username: string; sandi_sementara: string } }>(`/api/admin/petugas/${id}/reset-sandi`, { method: "POST" }),
  keluar: async () => {
    try {
      await panggil("/api/admin/keluar", { method: "POST" });
    } finally {
      hapusSesi();
    }
  },
  tinjauan: () => panggil<{ data: { hasil: any[]; jumlah_langganan_push: number } }>("/api/admin/tinjauan"),
  setujui: (body: { desa_kode: string; catatan?: string; lat?: number; lon?: number }) =>
    panggil<{ data: { tinjauan: any; notifikasi: any; push: { terkirim: number; gagal: number; kedaluwarsa: number; penerima: number } } }>("/api/admin/tinjauan", { method: "POST", body: JSON.stringify(body) }),
  audit: () => panggil<{ data: { hasil: any[] } }>("/api/admin/audit"),
  draf: (status: "menunggu" | "dikirim" | "ditolak" | "semua" = "menunggu") => panggil<{ data: { hasil: any[] } }>(`/api/admin/draf?status=${status}`),
  periksaPerubahan: () => panggil<{ data: { diperiksa: number; draf_baru: number } }>("/api/admin/draf/periksa", { method: "POST" }),
  setujuiDraf: (id: number, body: { catatan_bpbd: string; desa: string[] }) =>
    panggil<{ data: { id: number; isi: string; url: string; jumlah_desa: number; push: { terkirim: number; gagal: number; kedaluwarsa: number; penerima: number } } }>(`/api/admin/draf/${id}/setujui`, { method: "POST", body: JSON.stringify(body) }),
  tolakDraf: (id: number, alasan: string) => panggil<{ data: unknown }>(`/api/admin/draf/${id}/tolak`, { method: "POST", body: JSON.stringify({ alasan }) }),
};
