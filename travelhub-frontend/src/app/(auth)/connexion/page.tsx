import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";

import { LoginForm } from "@/components/auth/login-form";
import { Alert } from "@/components/ui/alert";
import { Skeleton } from "@/components/ui/skeleton";

export const metadata: Metadata = { title: "Connexion" };

type SearchParams = Promise<{ [key: string]: string | string[] | undefined }>;

/** Lit l'URL (?suite, ?expiree, ?inscrit) : connue seulement au moment de la requête. */
async function LoginPanel({ searchParams }: { searchParams: SearchParams }) {
  const { suite, expiree, inscrit } = await searchParams;
  return (
    <div className="space-y-5">
      {expiree && <Alert>Votre session a expiré. Reconnectez-vous pour continuer.</Alert>}
      {inscrit && <Alert>Votre compte est créé. Connectez-vous pour commencer.</Alert>}
      <LoginForm nextPath={typeof suite === "string" ? suite : undefined} />
    </div>
  );
}

export default function LoginPage({ searchParams }: { searchParams: SearchParams }) {
  return (
    <>
      <h1 className="mb-8 text-3xl font-extrabold tracking-tight">Connexion</h1>
      <Suspense fallback={<Skeleton className="h-64" />}>
        <LoginPanel searchParams={searchParams} />
      </Suspense>
      <p className="mt-8 text-sm">
        Pas encore de compte ?{" "}
        <Link href="/inscription" className="font-semibold underline underline-offset-4">
          Créer un compte
        </Link>
      </p>
    </>
  );
}
