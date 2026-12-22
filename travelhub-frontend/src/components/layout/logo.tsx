import { cn } from "@/lib/utils";

/** Logo inspiré des panneaux d'aéroport : fond jaune, texte noir. */
export function Logo({ className }: { className?: string }) {
  return (
    <span
      className={cn(
        "inline-block rounded-sm bg-signal px-2 py-1 text-lg leading-none font-extrabold tracking-tight text-ink",
        className,
      )}
    >
      TravelHub
    </span>
  );
}
