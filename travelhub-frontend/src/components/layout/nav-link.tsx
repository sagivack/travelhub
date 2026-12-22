"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Suspense } from "react";

/** Lien du menu, souligné quand on se trouve dans sa section. */
export function NavLink(props: { href: string; children: React.ReactNode }) {
  // Sur une route dynamique, l'adresse n'est connue qu'à la requête : d'où Suspense.
  return (
    <Suspense fallback={<StyledLink {...props} active={false} />}>
      <ActiveNavLink {...props} />
    </Suspense>
  );
}

function ActiveNavLink(props: { href: string; children: React.ReactNode }) {
  const pathname = usePathname();
  return <StyledLink {...props} active={pathname === props.href || pathname.startsWith(`${props.href}/`)} />;
}

function StyledLink({ href, active, children }: { href: string; active: boolean; children: React.ReactNode }) {
  return (
    <Link
      href={href}
      aria-current={active ? "page" : undefined}
      className="border-b-3 border-transparent py-1 text-sm font-semibold outline-none hover:border-white/40 focus-visible:ring-[3px] focus-visible:ring-ring aria-[current=page]:border-signal"
    >
      {children}
    </Link>
  );
}
