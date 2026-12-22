"use client";

import { useRouter } from "next/navigation";
import { Fragment } from "react";

/**
 * Next.js conserve la saisie des pages quittées. Cette clé change à chaque nouvelle visite,
 * ce qui donne un formulaire neuf, mais garde le brouillon avec « précédent » et « suivant ».
 */
export function FreshOnVisit({ children }: { children: React.ReactNode }) {
  const { bfcacheId } = useRouter();
  return <Fragment key={bfcacheId}>{children}</Fragment>;
}
