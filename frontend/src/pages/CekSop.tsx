import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link, useSearchParams } from "react-router-dom";
import { Printer } from "lucide-react";
import { api, API_BASE } from "../lib/api";
import { DataMeta } from "../components/Compliance";
import { Kutipan, LabelTurunan, Loading, PageHeader } from "../components/ui";
import { QrKode } from "../components/QrKode";

function tgl(t?: string | null) {
  if (!t) return "";
  const d = new Date(`${t.slice(0, 10)}T00:00:00+07:00`);
  return Number.isNaN(d.getTime()) ? t : d.toLocaleDateString("id-ID", { day: "numeric", month: "long", year: "numeric", timeZone: "Asia/Jakarta" });
}

function hariIni() {
  return new Date().toLocaleDateString("en-CA", { timeZone: "Asia/Jakarta" });
}

type Op = { op: "sama" | "hapus" | "tambah"; teks: string };

function DiffKata({ ops }: { ops: Op[] }) {
  return (
    <p className="resmi-teks whitespace-pre-line text-[17px] leading-[30px] text-hutan" data-verbatim="true">
      {ops.map((o, i) => (
        <span key={i}>
          {o.op === "sama" ? o.teks
            : o.op === "hapus" ? <del className="rounded bg-beda-hapus px-1 text-hutan">{o.teks}</del>
            : <ins className="rounded bg-beda-tambah px-1 font-bold text-hutan no-underline">{o.teks}</ins>}{" "}
        </span>
      ))}
    </p>
  );
}

export function CekSop() {
  const [params, setParams] = useSearchParams();
  const code = (params.get("code") || "").toUpperCase();
  const tanggal = params.get("tanggal") || "";
  const km = params.get("km") || "";
  const [form, setForm] = useState({ code, tanggal, km });
  const [semua, setSemua] = useState(false);

  const arsip = useQuery({ queryKey: ["arsip-versi"], queryFn: api.arsipVersi, staleTime: 3_600_000 });
  const status = useQuery({ queryKey: ["volcano-status"], queryFn: api.volcanoStatus, staleTime: 60_000 });
  const namaOf = (k: string) => ((status.data?.data as any)?.volcanoes ?? []).find((v: any) => v.code === k)?.name || k;
  const daftar = arsip.data?.data ?? [];

  const hasilQ = useQuery({
    queryKey: ["cek-sop", code, tanggal],
    queryFn: () => api.cekSop(code, tanggal),
    enabled: Boolean(code && tanggal),
    retry: false,
  });
  const h: any = hasilQ.data?.data;
  const nama = namaOf(code);
  const kembali = useMemo(() => (h?.perubahan ?? []).filter((p: any) => p.sama_dengan_versi != null).length, [h]);
  const urlIni = `${typeof window !== "undefined" ? window.location.origin + window.location.pathname : ""}#/app/cek-sop?${new URLSearchParams({ code, tanggal, ...(km ? { km } : {}) })}`;
  const urlApi = `${API_BASE}/api/rekomendasi/${code}/sejak?tanggal=${tanggal}`;
  const perubahan: any[] = h?.perubahan ?? [];
  const tampil = semua ? [...perubahan].reverse() : [...perubahan].reverse().slice(0, 8);
  const terpilih = daftar.find((d) => d.kode === form.code);

  return (
    <div className="space-y-8">
      <PageHeader
        eyebrow="Cek SOP"
        title="Apa yang sudah diubah PVMBG sejak SOP Anda disahkan?"
        description="Masukkan gunung dan tanggal SOP Anda. Lensa mencari rekomendasi yang berlaku pada tanggal itu, lalu menghitung perubahan teksnya sampai sekarang."
      />

      <form
        className="grid gap-4 rounded-[20px] border border-garis bg-kertas p-6 print:hidden md:grid-cols-[1.3fr_1fr_0.8fr_auto] md:items-end"
        onSubmit={(e) => {
          e.preventDefault();
          if (!form.code || !form.tanggal) return;
          setSemua(false);
          setParams({ code: form.code, tanggal: form.tanggal, ...(form.km.trim() ? { km: form.km.trim() } : {}) });
        }}
      >
        <label className="grid gap-1.5 text-sm font-semibold text-hutan">
          Gunung api
          <select required value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value })} className="min-h-[48px] !rounded-[12px] !text-[16px]">
            <option value="">{arsip.isLoading ? "Memuat daftar…" : "Pilih gunung…"}</option>
            {daftar.map((d) => <option key={d.kode} value={d.kode}>{namaOf(d.kode)}</option>)}
          </select>
        </label>
        <label className="grid gap-1.5 text-sm font-semibold text-hutan">
          Tanggal SOP disahkan
          <input required type="date" max={hariIni()} min={terpilih?.mulai} value={form.tanggal} onChange={(e) => setForm({ ...form, tanggal: e.target.value })} className="min-h-[48px] !rounded-[12px] !text-[16px]" />
        </label>
        <label className="grid gap-1.5 text-sm font-semibold text-hutan">
          Jarak di SOP (opsional)
          <input type="text" placeholder="misalnya 3 km" value={form.km} onChange={(e) => setForm({ ...form, km: e.target.value })} className="min-h-[48px] !rounded-[12px] !text-[16px]" />
        </label>
        <button type="submit" className="pill-btn terang min-h-[48px]" disabled={!form.code || !form.tanggal}>Cek SOP</button>
        <p className="text-[13px] text-batu md:col-span-4">
          {arsip.isError ? "Daftar gunung belum bisa dimuat. Coba lagi dalam beberapa menit."
            : terpilih ? `Arsip versi ${namaOf(terpilih.kode)} tercatat dari ${tgl(terpilih.mulai)} sampai ${tgl(terpilih.sampai)}.`
            : daftar.length ? `Saat ini tersedia untuk ${daftar.length} gunung api yang arsip versinya sudah disusun.` : null}
        </p>
      </form>

      {!code || !tanggal ? (
        <div className="rounded-[20px] border border-dashed border-garis bg-kertas p-6 text-batu print:hidden">
          Hasilnya muncul di sini: teks rekomendasi saat SOP Anda disahkan, berapa kali teks itu berubah sejak itu, dan perbandingan katanya dengan teks terkini.
        </div>
      ) : hasilQ.isLoading ? <Loading label="Mencari versi rekomendasi…" />
      : hasilQ.isError ? (
        <div className="rounded-[20px] border border-garis bg-krem p-6 text-hutan">
          <div className="font-semibold">Cek SOP belum bisa ditampilkan</div>
          <p className="mt-1 text-batu">{(hasilQ.error as Error).message}. Pilih gunung lain atau periksa tanggalnya.</p>
        </div>
      ) : h ? (
        <article className="space-y-8 rounded-[20px] border border-garis bg-kertas p-6 sm:p-8 print:border-0 print:p-0">
          <header className="flex flex-wrap items-start justify-between gap-6 border-b border-hutan pb-6">
            <div>
              <div className="text-sm font-semibold text-lumut">Lembar perubahan sejak SOP</div>
              <h2 className="mt-1 font-display text-[32px] font-bold leading-[38px] text-hutan">{nama}</h2>
              <div className="mt-1 text-batu">Tanggal SOP: {tgl(h.tanggal_sop)}{km ? ` · Jarak di SOP: ${km}` : ""}</div>
            </div>
            <div className="hidden print:block">
              <div className="mb-2 text-right text-[11px] text-batu">Dicetak {new Date().toLocaleString("id-ID", { dateStyle: "long", timeStyle: "short", timeZone: "Asia/Jakarta" })} WIB</div>
              <QrKode url={urlIni} ukuran={84} />
            </div>
          </header>

          <section className="space-y-3 text-[19px] leading-[31px] text-hutan">
            {h.berlaku_saat_sop ? (
              <p>
                Pada <b>{tgl(h.tanggal_sop)}</b>, rekomendasi PVMBG yang berlaku untuk {nama} adalah teks yang mulai dipakai <b>{tgl(h.berlaku_saat_sop.mulai_tanggal)}</b> dan tercatat dipakai sampai {tgl(h.berlaku_saat_sop.terakhir_tanggal)}.
              </p>
            ) : null}
            {h.jumlah_perubahan == null ? null : h.jumlah_perubahan === 0 ? (
              <p>Sejak tanggal itu, teks rekomendasi <b>tidak berubah</b> dalam arsip Lensa (tercatat sampai {tgl(h.arsip.sampai)}).</p>
            ) : (
              <p>
                Sejak tanggal itu, teks rekomendasi telah berubah <b>{h.jumlah_perubahan} kali</b>. Perubahan terakhir terbit <b>{tgl(h.perubahan_terakhir)}</b>.
                {kembali ? ` ${kembali} di antaranya kembali ke teks yang pernah dipakai sebelumnya.` : ""}
                {h.teks_sama_dengan_terkini ? " Teks terkini sama persis dengan teks saat SOP Anda disahkan." : ""}
              </p>
            )}
            {h.catatan_arsip ? <p className="rounded-[12px] bg-krem px-4 py-3 text-[15px] leading-[24px]">{h.catatan_arsip}</p> : null}
          </section>

          {h.berlaku_saat_sop && !h.teks_sama_dengan_terkini ? (
            <section>
              <div className="flex flex-wrap items-center gap-3">
                <h3 className="text-[22px] font-bold text-hutan">Apa yang berbeda dari teks di SOP Anda</h3>
                <LabelTurunan>Lensa yang menandai bedanya; kata-katanya dari PVMBG</LabelTurunan>
              </div>
              <div className="mt-2 flex flex-wrap gap-4 text-[13px] text-batu">
                <span><del className="rounded bg-beda-hapus px-1">dicoret</del> ada saat SOP, sudah tidak ada</span>
                <span><ins className="rounded bg-beda-tambah px-1 font-bold no-underline">tebal</ins> baru di teks terkini</span>
              </div>
              <div className="mt-4 rounded-[16px] bg-embun p-5"><DiffKata ops={h.diff} /></div>
            </section>
          ) : null}

          {km ? (
            <section className="rounded-[16px] border border-garis p-5 text-hutan">
              <div>Angka di SOP Anda: <b>{km}</b></div>
              <div className="mt-1">Angka jarak di rekomendasi terkini: <b>{h.jarak_terkini.length ? h.jarak_terkini.join(", ") : "tidak ada angka jarak yang terbaca"}</b></div>
              <div className="mt-3"><LabelTurunan>Angka jarak dibaca otomatis oleh Lensa, bukan informasi resmi PVMBG</LabelTurunan></div>
            </section>
          ) : null}

          {h.teks_sama_dengan_terkini || !h.berlaku_saat_sop ? (
            <section>
              <h3 className="mb-3 text-[22px] font-bold text-hutan">
                {h.berlaku_saat_sop ? "Rekomendasi yang berlaku sekarang (sama dengan saat SOP Anda)" : "Rekomendasi yang berlaku sekarang"}
              </h3>
              <Kutipan atribut={`Dikutip langsung dari PVMBG · tercatat ${tgl(h.terkini.terakhir_tanggal)}`} href={h.terkini.url_sumber}>
                {h.terkini.teks}
              </Kutipan>
            </section>
          ) : (
            <details className="rounded-[16px] border border-garis bg-kertas print:hidden">
              <summary className="cursor-pointer px-5 py-4 font-semibold text-hutan">Baca rekomendasi lengkap: yang berlaku sekarang dan saat SOP Anda</summary>
              <div className="space-y-5 border-t border-garis p-5">
                <Kutipan atribut={`Berlaku sekarang · dikutip langsung dari PVMBG · tercatat ${tgl(h.terkini.terakhir_tanggal)}`} href={h.terkini.url_sumber}>
                  {h.terkini.teks}
                </Kutipan>
                <Kutipan atribut={`Berlaku saat SOP Anda disahkan · dikutip langsung dari PVMBG · mulai ${tgl(h.berlaku_saat_sop.mulai_tanggal)}`} href={h.berlaku_saat_sop.url_sumber}>
                  {h.berlaku_saat_sop.teks}
                </Kutipan>
              </div>
            </details>
          )}

          {perubahan.length ? (
            <section className="print:break-before-page">
              <h3 className="text-[22px] font-bold text-hutan">Tanggal perubahan sejak SOP</h3>
              <ol className="mt-3 divide-y divide-garis border-y border-garis">
                {tampil.map((p) => (
                  <li key={`${p.versi_ke}-${p.mulai_tanggal}`} className="flex flex-wrap items-baseline justify-between gap-2 py-2.5 text-[15px]">
                    <span className="text-hutan">{tgl(p.mulai_tanggal)}{p.sama_dengan_versi != null ? " · kembali ke teks yang pernah dipakai" : ""}</span>
                    {p.url_sumber ? <a className="font-semibold text-tautan underline underline-offset-4 print:hidden" href={p.url_sumber} target="_blank" rel="noreferrer">Laporan di MAGMA</a> : null}
                  </li>
                ))}
              </ol>
              {perubahan.length > 8 ? (
                <button type="button" className="mt-3 font-semibold text-tautan underline underline-offset-4 print:hidden" onClick={() => setSemua(!semua)}>
                  {semua ? "Tampilkan 8 terbaru saja" : `Tampilkan semua ${perubahan.length} perubahan`}
                </button>
              ) : null}
            </section>
          ) : null}

          <div className="flex flex-wrap gap-3 print:hidden">
            <button type="button" className="pill-btn terang" onClick={() => window.print()}><Printer className="h-4 w-4" />Cetak Lembar Perubahan sejak SOP Anda</button>
            <Link className="pill-btn kedua" to={`/app/jejak?code=${code}`}>Lihat laporan terbaru</Link>
          </div>

          <details className="rounded-[16px] bg-embun p-4 text-[13px] text-batu print:hidden">
            <summary className="cursor-pointer font-semibold">Untuk pengembang: cek SOP otomatis dari sistem lain</summary>
            <code className="mt-2 block break-all text-hutan">GET {urlApi}</code>
          </details>

          {hasilQ.data?.meta ? <DataMeta meta={hasilQ.data.meta as any} /> : null}
        </article>
      ) : null}
    </div>
  );
}
