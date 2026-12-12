import { cn } from "../lib/format";

/** Logo Lensa MAGMA (public/logo.jpeg). */
export function BrandMark({ className }: { className?: string; light?: boolean }) {
  return (
    <img
      src="./logo.jpeg"
      alt="Lensa MAGMA"
      className={cn("h-10 w-10 shrink-0 rounded-[12px] object-cover", className)}
      loading="eager"
      decoding="async"
    />
  );
}

export function BrandWordmark({ light = false }: { light?: boolean }) {
  return (
    <span className={cn("font-display text-[20px] font-extrabold leading-none tracking-[-0.02em]", light ? "text-krem" : "text-hutan")}>
      Lensa MAGMA
    </span>
  );
}
