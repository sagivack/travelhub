import { Logo } from "@/components/layout/logo";

/** Mise en page commune à la connexion et à l'inscription. */
export default function AuthLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="grid min-h-dvh lg:grid-cols-[2fr_3fr]">
      <div className="flex flex-col justify-between gap-10 bg-ink p-6 text-white sm:p-10">
        <Logo className="self-start" />
        <p className="max-w-md text-3xl leading-tight font-extrabold tracking-tight text-balance sm:text-4xl lg:text-5xl">
          Vos étapes, vos activités et votre budget au même endroit.
        </p>
      </div>
      <main className="flex items-start justify-center p-6 sm:p-10 lg:items-center">
        <div className="w-full max-w-md">{children}</div>
      </main>
    </div>
  );
}
