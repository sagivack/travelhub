import Link from "next/link";
import { Suspense } from "react";

import { Logo } from "@/components/layout/logo";
import { NavLink } from "@/components/layout/nav-link";
import { UserMenu } from "@/components/layout/user-menu";
import { Skeleton } from "@/components/ui/skeleton";
import { HOME_PATH } from "@/lib/auth/safe-path";

/** Mise en page commune aux pages protégées. */
export default function AppLayout({ children }: { children: React.ReactNode }) {
  return (
    <>
      <header className="bg-ink text-white">
        <div className="mx-auto flex max-w-5xl flex-wrap items-center gap-x-8 gap-y-2 px-4 py-3 sm:px-6">
          <Link href={HOME_PATH} aria-label="TravelHub, tableau de bord">
            <Logo />
          </Link>
          <nav aria-label="Menu principal" className="order-last flex w-full gap-6 sm:order-none sm:w-auto">
            <NavLink href={HOME_PATH}>Tableau de bord</NavLink>
            <NavLink href="/voyages">Voyages</NavLink>
          </nav>
          <div className="ml-auto">
            <Suspense fallback={<Skeleton className="h-9 w-36 bg-white/15" />}>
              <UserMenu />
            </Suspense>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-5xl px-4 py-8 sm:px-6 sm:py-12">{children}</main>
    </>
  );
}
