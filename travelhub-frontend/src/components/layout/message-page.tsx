import { Logo } from "@/components/layout/logo";

/** Page simple centrée sur un message (introuvable, service indisponible). */
export function MessagePage({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <main className="mx-auto flex min-h-dvh max-w-xl flex-col items-start justify-center gap-5 p-6">
      <Logo />
      <h1 className="text-4xl font-extrabold tracking-tight text-balance">{title}</h1>
      {children}
    </main>
  );
}
