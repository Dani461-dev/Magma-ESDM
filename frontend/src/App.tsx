import { Metode } from "./pages/Metode";
import { CekSop } from "./pages/CekSop";
import { Navigate, Route, Routes, useLocation, useParams } from "react-router-dom";
import { AppLayout } from "./components/Layout";
import { Landing } from "./pages/Landing";
import { Dashboard } from "./pages/Dashboard";
import { Volcanoes } from "./pages/Volcanoes";
import { VolcanoDetail } from "./pages/VolcanoDetail";
import { Reports } from "./pages/Reports";
import { VarReport } from "./pages/VarReport";
import { Jejak } from "./pages/Jejak";
import { Ground } from "./pages/Ground";
import { GroundDetail } from "./pages/GroundDetail";
import { Quakes } from "./pages/Quakes";
import { QuakeDetail } from "./pages/QuakeDetail";
import { RiskMapPage } from "./pages/RiskMapPage";
import { Cap } from "./pages/Cap";
import { CapDetail } from "./pages/CapDetail";
import { Kajian } from "./pages/Kajian";
import { LembarDesa } from "./pages/LembarDesa";
import { AdminOverview } from "./pages/admin/AdminOverview";
import { AdminKesesuaian } from "./pages/admin/AdminKesesuaian";
import { AdminKataTerlarang } from "./pages/admin/AdminKataTerlarang";
import { AdminSnapshot } from "./pages/admin/AdminSnapshot";
import { AdminBpbd } from "./pages/admin/AdminBpbd";
import { TempatSaya } from "./pages/TempatSaya";
import { LaporanBpbd } from "./pages/LaporanBpbd";

/** Tautan lama/cetak (mis. QR "/#/jejak?code=SMR") diarahkan ke /app/..., query tetap. */
function ToApp({ path }: { path: string }) {
  const { search } = useLocation();
  return <Navigate to={`/app/${path}${search}`} replace />;
}

function AdminRedirect() {
  const { sub } = useParams();
  return <Navigate to={`/app/sistem/${sub ?? ""}`} replace />;
}

function NotFound() {
  return <div className="rounded-2xl border border-line bg-white p-10 text-center text-sm text-muted">Halaman tidak ditemukan. <a className="font-semibold text-primary" href="#/app">Kembali ke dasbor</a>.</div>;
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="/app" element={<AppLayout />}>
        <Route index element={<Dashboard />} />
        <Route path="gunung" element={<Volcanoes />} />
        <Route path="gunung/:code" element={<VolcanoDetail />} />
        <Route path="laporan" element={<Reports />} />
        <Route path="laporan/:code/:noticenumber" element={<VarReport />} />
        <Route path="var/:code/:noticenumber" element={<VarReport />} />
        <Route path="jejak" element={<Jejak />} />
        <Route path="gerakan-tanah" element={<Ground />} />
        <Route path="gerakan-tanah/:id" element={<GroundDetail />} />
        <Route path="gempa-tsunami" element={<Quakes />} />
        <Route path="gempa-tsunami/:id" element={<QuakeDetail />} />
        <Route path="peta" element={<RiskMapPage />} />
        <Route path="kajian" element={<Kajian />} />
        <Route path="lembar-desa" element={<LembarDesa />} />
        <Route path="ikuti" element={<TempatSaya />} />
        {/* Fungsi admin: wajib login (token sesi dari /api/admin/masuk). */}
        <Route path="bpbd" element={<AdminBpbd />} />
        <Route path="laporan-bpbd/:id" element={<LaporanBpbd />} />
        <Route path="metode" element={<Metode />} />
        <Route path="cek-sop" element={<CekSop />} />
        <Route path="feed" element={<Cap />} />
        <Route path="feed/:kind/:ref" element={<CapDetail />} />
        <Route path="cap" element={<Cap />} />
        <Route path="cap/:kind/:ref" element={<CapDetail />} />
        <Route path="sumber" element={<Navigate to="/app" replace />} />
        {/* Halaman baca-saja untuk transparansi (bukan fungsi admin; tidak ada aksi yang mengubah data). */}
        <Route path="sistem" element={<AdminOverview />} />
        <Route path="sistem/kesesuaian" element={<AdminKesesuaian />} />
        <Route path="sistem/kata-terlarang" element={<AdminKataTerlarang />} />
        <Route path="sistem/snapshot" element={<AdminSnapshot />} />
        <Route path="admin" element={<Navigate to="/app/sistem" replace />} />
        <Route path="admin/:sub" element={<AdminRedirect />} />
        <Route path="*" element={<NotFound />} />
      </Route>
      {/* legacy redirects */}
      <Route path="/gunung" element={<Navigate to="/app/gunung" replace />} />
      <Route path="/gunung/:code" element={<Navigate to="/app/gunung" replace />} />
      <Route path="/peta" element={<Navigate to="/app/peta" replace />} />
      <Route path="/cap" element={<Navigate to="/app/feed" replace />} />
      <Route path="/sumber" element={<Navigate to="/app" replace />} />
      <Route path="/jejak" element={<ToApp path="jejak" />} />
      <Route path="/lembar-desa" element={<ToApp path="lembar-desa" />} />
      <Route path="*" element={<NotFound />} />
    </Routes>
  );
}
