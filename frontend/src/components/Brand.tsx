import { cn } from "../lib/format";

export function BrandMark({ className }: { className?: string }) {
  return (
    <img
      src="./logo.jpeg"
      alt="Lensa MAGMA"
      className={cn("h-10 w-10 rounded-xl border border-[#EADFDB] bg-white object-cover shadow-[0_6px_16px_rgba(31,26,23,.10)]", className)}
      loading="eager"
      decoding="async"
    />
  );
}

export function BrandWordmark({ light = false }: { light?: boolean }) {
  return (
    <div className="leading-none">
      <div className={cn("text-[15px] font-extrabold tracking-[0.12em]", light ? "text-white" : "text-ink")}>LENSA MAGMA</div>
      <div className={cn("mt-1 text-[10px] font-medium tracking-wide", light ? "text-white/75" : "text-muted")}>Membaca info resmi PVMBG</div>
    </div>
  );
}
