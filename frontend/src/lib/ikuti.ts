import { API_BASE } from "./api";

/**
 * "Ikuti tempat": daftar tempat dan nama buatan warga disimpan di perangkat ini saja.
 * Server hanya menerima kode desa (dan endpoint push kalau notifikasi diizinkan).
 */
export const MAKS_TEMPAT = 5;
const KUNCI = "lensa.tempat-diikuti.v1";
const KUNCI_TERBACA = "lensa.notifikasi-terbaca.v1";

export type TempatDiikuti = {
  kode: string;
  namaSendiri: string;
  namaDesa: string;
  kecamatan?: string | null;
  kabupaten?: string | null;
  lat?: number | null;
  lon?: number | null;
  sejak: string;
};

export function bacaTempat(): TempatDiikuti[] {
  try {
    const isi = JSON.parse(localStorage.getItem(KUNCI) || "[]");
    return Array.isArray(isi) ? isi.slice(0, MAKS_TEMPAT) : [];
  } catch {
    return [];
  }
}

function tulisTempat(daftar: TempatDiikuti[]) {
  localStorage.setItem(KUNCI, JSON.stringify(daftar.slice(0, MAKS_TEMPAT)));
  window.dispatchEvent(new Event("lensa-tempat-berubah"));
}

export function terakhirDibaca(): number {
  return Number(localStorage.getItem(KUNCI_TERBACA) || 0);
}
export function tandaiDibaca(id: number) {
  if (id > terakhirDibaca()) localStorage.setItem(KUNCI_TERBACA, String(id));
}

async function kirim<T>(path: string, data: unknown): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    headers: { Accept: "application/json", "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  const body = await res.json().catch(() => null);
  if (!res.ok) throw new Error((body && (body.detail || body.message)) || `Permintaan gagal (HTTP ${res.status})`);
  return body as T;
}

export async function cocokkanDesa(p: { lat?: number; lon?: number; nama?: string; kabupaten?: string }) {
  const res = await kirim<{ data: { desa: any; pesan?: string } }>("/api/ikuti/cocokkan", p);
  return res.data;
}

export async function ambilTinjauan(kode: string[]) {
  if (!kode.length) return { status: {} as Record<string, any>, riwayat: [] as any[] };
  const res = await fetch(`${API_BASE}/api/tinjauan?desa=${encodeURIComponent(kode.join(","))}`);
  if (!res.ok) throw new Error(`Riwayat belum bisa dimuat (HTTP ${res.status})`);
  return (await res.json()).data as { status: Record<string, any>; riwayat: any[] };
}

// ------------------------------------------------------------------ Web Push
export type StatusPush = "tidak-didukung" | "mati-di-server" | "ditolak" | "belum" | "aktif";

export function pushDidukung(): boolean {
  return typeof window !== "undefined" && window.isSecureContext && "serviceWorker" in navigator && "PushManager" in window && "Notification" in window;
}

async function kunciServer(): Promise<string | null> {
  const res = await fetch(`${API_BASE}/api/push/kunci`);
  if (!res.ok) return null;
  const d = (await res.json()).data;
  return d?.aktif ? d.kunci_publik : null;
}

function keUint8(base64url: string): Uint8Array<ArrayBuffer> {
  const pad = "=".repeat((4 - (base64url.length % 4)) % 4);
  const raw = atob((base64url + pad).replace(/-/g, "+").replace(/_/g, "/"));
  const out = new Uint8Array(new ArrayBuffer(raw.length));
  for (let i = 0; i < raw.length; i++) out[i] = raw.charCodeAt(i);
  return out;
}

async function registrasi(): Promise<ServiceWorkerRegistration> {
  const ada = await navigator.serviceWorker.getRegistration();
  return ada ?? navigator.serviceWorker.register("sw.js");
}

export async function statusPush(): Promise<StatusPush> {
  if (!pushDidukung()) return "tidak-didukung";
  if (Notification.permission === "denied") return "ditolak";
  const reg = await navigator.serviceWorker.getRegistration();
  const sub = reg ? await reg.pushManager.getSubscription() : null;
  if (sub) return "aktif";
  return (await kunciServer()) ? "belum" : "mati-di-server";
}

/** Kirim daftar kode desa terbaru ke server untuk langganan push yang sudah ada. */
async function sinkronkan(sub: PushSubscription, kode: string[]) {
  const json = sub.toJSON();
  await kirim("/api/push/langganan", { endpoint: json.endpoint, keys: json.keys, desa: kode });
}

export async function nyalakanPush(): Promise<StatusPush> {
  if (!pushDidukung()) return "tidak-didukung";
  const kunci = await kunciServer();
  if (!kunci) return "mati-di-server";
  const izin = await Notification.requestPermission();
  if (izin !== "granted") return izin === "denied" ? "ditolak" : "belum";
  const reg = await registrasi();
  await navigator.serviceWorker.ready;
  const sub = (await reg.pushManager.getSubscription()) ?? (await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: keUint8(kunci) }));
  await sinkronkan(sub, bacaTempat().map((t) => t.kode));
  return "aktif";
}

export async function matikanPush(): Promise<void> {
  if (!pushDidukung()) return;
  const reg = await navigator.serviceWorker.getRegistration();
  const sub = reg ? await reg.pushManager.getSubscription() : null;
  if (!sub) return;
  await kirim("/api/push/berhenti", { endpoint: sub.endpoint }).catch(() => undefined);
  await sub.unsubscribe();
}

async function sinkronkanBilaAktif() {
  if (!pushDidukung()) return;
  const reg = await navigator.serviceWorker.getRegistration();
  const sub = reg ? await reg.pushManager.getSubscription() : null;
  if (!sub) return;
  const kode = bacaTempat().map((t) => t.kode);
  if (kode.length) await sinkronkan(sub, kode);
  else await matikanPush();
}

// ----------------------------------------------------------- ubah daftar
export async function ikutiTempat(t: Omit<TempatDiikuti, "sejak">): Promise<TempatDiikuti[]> {
  const daftar = bacaTempat();
  if (daftar.some((x) => x.kode === t.kode)) return daftar;
  if (daftar.length >= MAKS_TEMPAT) throw new Error(`Paling banyak ${MAKS_TEMPAT} tempat. Berhenti mengikuti salah satu dulu.`);
  const baru = [...daftar, { ...t, sejak: new Date().toISOString() }];
  tulisTempat(baru);
  await sinkronkanBilaAktif().catch(() => undefined);
  return baru;
}

export async function berhentiMengikuti(kode: string): Promise<TempatDiikuti[]> {
  const baru = bacaTempat().filter((t) => t.kode !== kode);
  tulisTempat(baru);
  await sinkronkanBilaAktif().catch(() => undefined);
  return baru;
}

export function ubahNama(kode: string, namaSendiri: string) {
  tulisTempat(bacaTempat().map((t) => (t.kode === kode ? { ...t, namaSendiri: namaSendiri.slice(0, 40) || t.namaDesa } : t)));
}
