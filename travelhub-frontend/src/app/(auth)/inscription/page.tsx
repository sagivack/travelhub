import type { Metadata } from "next";
import Link from "next/link";

import { RegisterForm } from "@/components/auth/register-form";

export const metadata: Metadata = { title: "Créer un compte" };

export default function RegisterPage() {
  return (
    <>
      <h1 className="mb-8 text-3xl font-extrabold tracking-tight">Créer un compte</h1>
      <RegisterForm />
      <p className="mt-8 text-sm">
        Déjà inscrit ?{" "}
        <Link href="/connexion" className="font-semibold underline underline-offset-4">
          Se connecter
        </Link>
      </p>
    </>
  );
}
